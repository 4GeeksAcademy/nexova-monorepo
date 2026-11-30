"""
`state` de OAuth: aleatorio, de un solo uso y con caducidad.

Cada `state` queda ligado a la intención (vincular o entrar), al `redirect_uri` usado, al
navegador que inició el flujo (`browser_token`, que viaja en una cookie HttpOnly) y, al
vincular, al usuario autenticado. Así un callback ajeno no puede vincular la identidad de un
atacante a la cuenta de la víctima ni abrirle una sesión que no pidió (CSRF / fijación).

En memoria y con hashes: basta para un proceso de uvicorn, como `rate_limit.py`.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from threading import Lock
from typing import Literal

Intent = Literal["link", "login"]
TTL_SECONDS = 600
MAX_PENDING = 10_000


@dataclass(frozen=True)
class _Pending:
    intent: Intent
    redirect_uri: str
    browser_hash: str
    user_id: str | None
    expires_at: float


_pending: dict[str, _Pending] = {}
_lock = Lock()
clock = time.monotonic


def _hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def issue(intent: Intent, redirect_uri: str, user_id: str | None = None) -> tuple[str, str]:
    """Devuelve `(state, browser_token)`."""
    state, browser_token = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with _lock:
        now = clock()
        for key in [k for k, p in _pending.items() if p.expires_at <= now]:
            del _pending[key]
        while len(_pending) >= MAX_PENDING:
            del _pending[next(iter(_pending))]
        _pending[_hash(state)] = _Pending(intent, redirect_uri, _hash(browser_token), user_id, now + TTL_SECONDS)
    return state, browser_token


def consume(state: str, *, intent: Intent, redirect_uri: str, browser_token: str, user_id: str | None = None) -> bool:
    """Gasta el `state` (válido o no el resto) y dice si todo coincide con lo emitido."""
    with _lock:
        pending = _pending.pop(_hash(state), None)
    return (
        pending is not None
        and pending.expires_at > clock()
        and pending.intent == intent
        and pending.redirect_uri == redirect_uri
        and pending.user_id == user_id
        and hmac.compare_digest(pending.browser_hash, _hash(browser_token))
    )


def clear() -> None:
    with _lock:
        _pending.clear()
