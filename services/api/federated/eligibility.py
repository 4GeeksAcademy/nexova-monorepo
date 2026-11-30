"""Quién puede usar la autenticación federada: candidatos; nunca staff ni cuentas de cliente."""

from __future__ import annotations

from typing import Final

from models import Role, User

CANDIDATE_AUDIENCE: Final = "candidate"


def is_candidate(user: User) -> bool:
    """Se evalúa en cada vinculación y en cada login: si un admin promueve la cuenta a staff
    o le asigna una empresa cliente, deja de poder usar el proveedor externo."""
    return (
        user.audience == CANDIDATE_AUDIENCE
        and user.role == Role.USER.value
        and not user.client_company
    )
