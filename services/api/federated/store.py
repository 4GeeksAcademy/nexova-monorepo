"""
Vínculos usuario ↔ proveedor externo (TinyDB, como los usuarios).

Se guarda el vínculo, nunca la sesión del proveedor: no hay campos para tokens. Un usuario
puede tener cero, uno o varios proveedores (uno por proveedor) y una identidad externa
(`provider` + `provider_user_id`) pertenece como mucho a una cuenta. TinyDB no tiene
restricciones únicas: `_lock` hace atómico «comprobar e insertar» (un proceso de uvicorn).
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from threading import RLock

from pydantic import BaseModel
from tinydb import Query, TinyDB

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "federated" / "identities.json"
TABLE_NAME = "identities"

_lock = RLock()


class FederatedIdentity(BaseModel):
    user_id: str
    provider: str
    provider_user_id: str
    email_at_link_time: str
    linked_at: datetime


class IdentityTakenError(Exception):
    """La identidad externa ya está vinculada a otra cuenta."""


class ProviderAlreadyLinkedError(Exception):
    """La cuenta ya tiene otra identidad de ese proveedor."""


def _get_table() -> tuple[TinyDB, object]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = TinyDB(DB_PATH)
    return db, db.table(TABLE_NAME)


def find_by_identity(provider: str, provider_user_id: str) -> FederatedIdentity | None:
    with _lock:
        db, table = _get_table()
        try:
            row = Query()
            doc = table.get((row.provider == provider) & (row.provider_user_id == provider_user_id))
            return FederatedIdentity.model_validate(doc) if doc else None
        finally:
            db.close()


def list_for_user(user_id: str) -> list[FederatedIdentity]:
    with _lock:
        db, table = _get_table()
        try:
            return [FederatedIdentity.model_validate(d) for d in table.search(Query().user_id == user_id)]
        finally:
            db.close()


def link(*, user_id: str, provider: str, provider_user_id: str, email: str) -> tuple[FederatedIdentity, bool]:
    """Vincula y devuelve `(vínculo, creado)`; repetir el mismo vínculo no crea otra fila."""
    with _lock:
        owner = find_by_identity(provider, provider_user_id)
        if owner is not None:
            if owner.user_id != user_id:
                raise IdentityTakenError
            return owner, False
        if any(i.provider == provider for i in list_for_user(user_id)):
            raise ProviderAlreadyLinkedError

        identity = FederatedIdentity(
            user_id=user_id,
            provider=provider,
            provider_user_id=provider_user_id,
            email_at_link_time=email,
            linked_at=datetime.now(timezone.utc),
        )
        db, table = _get_table()
        try:
            table.insert(identity.model_dump(mode="json"))
        finally:
            db.close()
        return identity, True


def unlink(user_id: str, provider: str) -> FederatedIdentity | None:
    """Elimina el vínculo y lo devuelve, o `None` si no existía."""
    with _lock:
        identity = next((i for i in list_for_user(user_id) if i.provider == provider), None)
        if identity is None:
            return None
        db, table = _get_table()
        try:
            row = Query()
            table.remove((row.user_id == user_id) & (row.provider == provider))
        finally:
            db.close()
        return identity


def delete_for_user(user_id: str) -> None:
    with _lock:
        db, table = _get_table()
        try:
            table.remove(Query().user_id == user_id)
        finally:
            db.close()
