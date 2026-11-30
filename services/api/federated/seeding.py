"""Datos de seed del BRIEFING (idempotente). Los usa `scripts/seed_federated.py` y las pruebas."""

from __future__ import annotations

from typing import Final

from models import Role
from routes.users import create_user_record, get_user_by_email

from federated import store
from federated.eligibility import CANDIDATE_AUDIENCE

USERS_SEED: Final[list[dict[str, object]]] = [
    {
        "email": "candidate.linked@nexova.example",
        "name": "Alex Rivera",
        "linked_providers": [{"provider": "linkedin", "provider_user_id": "li-sub-alex-001"}],
    },
    {"email": "candidate.unlinked@nexova.example", "name": "Jordan Lee", "linked_providers": []},
]


def seed_candidates(password: str) -> dict[str, int]:
    created = skipped = linked = 0
    for seed in USERS_SEED:
        email = str(seed["email"])
        user = get_user_by_email(email)
        if user is None:
            user = create_user_record(
                email=email,
                password=password,
                role=Role.USER.value,
                department_id=None,
                name=str(seed["name"]),
                audience=CANDIDATE_AUDIENCE,
            )
            created += 1
        else:
            skipped += 1
        for provider in seed["linked_providers"]:  # type: ignore[attr-defined]
            # Una cuenta preexistente que no sea de candidato no recibe vínculos.
            if user.audience != CANDIDATE_AUDIENCE:
                continue
            _, is_new = store.link(
                user_id=user.id,
                provider=provider["provider"],
                provider_user_id=provider["provider_user_id"],
                email=email,
            )
            linked += int(is_new)
    return {"created": created, "skipped": skipped, "linked": linked}
