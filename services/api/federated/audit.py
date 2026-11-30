"""
Auditoría de la autenticación federada: JSONL append-only (una línea por evento).

A diferencia de la telemetría, aquí no se silencian errores: si el evento no puede escribirse,
la operación que lo origina falla. Nunca contiene códigos, tokens ni secretos.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Literal

LOG_PATH = Path(__file__).resolve().parent.parent / "data" / "federated" / "audit.jsonl"

Event = Literal["federated_link", "federated_unlink", "federated_login_success", "federated_login_rejected"]

_lock = Lock()


def record(event: Event, *, user_id: str | None, provider: str, provider_user_id: str, reason: str | None = None) -> None:
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "user_id": user_id,
        "provider": provider,
        "provider_user_id": provider_user_id,
        "reason": reason,
    }
    with _lock:
        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with LOG_PATH.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read(limit: int = 200) -> list[dict[str, Any]]:
    """Los eventos más recientes primero."""
    with _lock:
        if not LOG_PATH.exists():
            return []
        lines = LOG_PATH.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in reversed(lines[-limit:]) if line.strip()]
