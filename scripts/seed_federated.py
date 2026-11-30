"""
Siembra los candidatos del BRIEFING de autenticación federada: uno con LinkedIn vinculado
(`li-sub-alex-001`) y otro sin vincular. Idempotente: no pisa cuentas ni vínculos existentes.

La contraseña de desarrollo se lee de `CANDIDATE_SEED_PASSWORD`; nunca se escribe en el repositorio.

    CANDIDATE_SEED_PASSWORD="<contraseña de desarrollo>" \
        uv run --project services/api python scripts/seed_federated.py

Escribe en `services/api/data/users.json` y `profiles.json` (versionados): no commitear esos cambios.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))
sys.path.insert(0, str(ROOT / "scripts"))

from _cli import fail  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    argparse.ArgumentParser(description=__doc__.split("\n\n")[0]).parse_args(argv)
    password = os.environ.get("CANDIDATE_SEED_PASSWORD", "")
    if len(password) < 8:
        return fail("Define CANDIDATE_SEED_PASSWORD (mínimo 8 caracteres).")

    from federated import seeding

    result = seeding.seed_candidates(password)
    print(f"candidatos: {result['created']} creados, {result['skipped']} ya existían")
    print(f"vínculos: {result['linked']} creados")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
