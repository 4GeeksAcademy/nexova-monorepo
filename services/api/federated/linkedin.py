"""
Cliente de LinkedIn (OAuth 2.0 / OpenID Connect).

El access token solo vive durante la llamada a `/v2/userinfo`: no se devuelve, no se guarda y
no se registra. Los errores llevan un texto propio, nunca el del proveedor ni secretos.

Proveedor simulado (solo desarrollo): `LINKEDIN_MOCK=true` y todos los `redirect_uri`
permitidos en localhost. Acepta `code=mock:<sub>`; con él, cualquiera puede presentarse como
cualquier `sub`, por eso está desactivado por defecto y no funciona en un dominio público.
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from urllib.parse import urlencode, urlsplit

import httpx

logger = logging.getLogger(__name__)

PROVIDER = "linkedin"
AUTHORIZE_URL = "https://www.linkedin.com/oauth/v2/authorization"
TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
USERINFO_URL = "https://api.linkedin.com/v2/userinfo"
SCOPES = "openid profile email"
DEFAULT_REDIRECT_URI = "http://localhost:3000/auth/callback/linkedin"
MOCK_PREFIX = "mock:"
_LOCAL_HOSTS = {"localhost", "127.0.0.1"}
TIMEOUT_SECONDS = 10.0


class LinkedInError(Exception):
    """No se pudo obtener la identidad del proveedor."""


@dataclass(frozen=True)
class ExternalIdentity:
    sub: str
    email: str


def allowed_redirect_uris() -> list[str]:
    """Lista blanca de `OAUTH_REDIRECT_URI` (una o varias separadas por coma), comparación exacta."""
    raw = os.environ.get("OAUTH_REDIRECT_URI") or DEFAULT_REDIRECT_URI
    return [uri.strip() for uri in raw.split(",") if uri.strip()]


def mock_enabled() -> bool:
    if os.environ.get("LINKEDIN_MOCK", "").strip().lower() != "true":
        return False
    return all(urlsplit(uri).hostname in _LOCAL_HOSTS for uri in allowed_redirect_uris())


def _credentials() -> tuple[str, str]:
    return os.environ.get("LINKEDIN_CLIENT_ID", "").strip(), os.environ.get("LINKEDIN_CLIENT_SECRET", "").strip()


def is_configured() -> bool:
    return mock_enabled() or all(_credentials())


def authorization_url(state: str, redirect_uri: str) -> str:
    if mock_enabled():
        parts = urlsplit(redirect_uri)
        query = urlencode({"state": state, "redirect_uri": redirect_uri})
        return f"{parts.scheme}://{parts.netloc}/dev/linkedin-mock?{query}"
    client_id, _ = _credentials()
    query = urlencode(
        {
            "response_type": "code",
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "state": state,
            "scope": SCOPES,
        }
    )
    return f"{AUTHORIZE_URL}?{query}"


def fetch_identity(code: str, redirect_uri: str) -> ExternalIdentity:
    """Canjea el código y devuelve la identidad (`sub`, email)."""
    if mock_enabled():
        sub = code.removeprefix(MOCK_PREFIX).strip()
        if not code.startswith(MOCK_PREFIX) or not sub:
            raise LinkedInError("Código simulado no válido.")
        return ExternalIdentity(sub=sub, email=f"{sub}@linkedin.mock.example")

    client_id, client_secret = _credentials()
    try:
        with httpx.Client(timeout=TIMEOUT_SECONDS) as client:
            token_response = client.post(
                TOKEN_URL,
                data={
                    "grant_type": "authorization_code",
                    "code": code,
                    "redirect_uri": redirect_uri,
                    "client_id": client_id,
                    "client_secret": client_secret,
                },
            )
            token_response.raise_for_status()
            access_token = token_response.json()["access_token"]
            info_response = client.get(USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"})
            info_response.raise_for_status()
            info = info_response.json()
        sub = str(info["sub"]).strip()
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
        logger.warning("LinkedIn no devolvió una identidad (%s)", type(exc).__name__)
        raise LinkedInError("LinkedIn no devolvió una identidad.") from None
    if not sub:
        raise LinkedInError("LinkedIn no devolvió una identidad.")
    return ExternalIdentity(sub=sub, email=str(info.get("email") or ""))
