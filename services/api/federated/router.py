"""
Autenticación federada con LinkedIn. Vinculación y login comparten proveedor, no lógica.

Login federado (público; nunca crea cuentas):
- POST /auth/linkedin/login/start
- POST /auth/linkedin/login/callback

Vinculación (solo un candidato con sesión, desde su perfil):
- GET    /profiles/me/federated
- POST   /profiles/me/federated/linkedin/start
- POST   /profiles/me/federated/linkedin/callback
- DELETE /profiles/me/federated/linkedin

Auditoría (solo admin):
- GET /auth/federated/audit
"""

from __future__ import annotations

from authz import require_admin
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from models import Token, User
from rate_limit import client_ip, federated_requests, security_logger
from routes.users import get_user_by_id
from security import create_access_token, get_current_user

from federated import audit, linkedin, store
from federated import state as oauth_state
from federated.eligibility import is_candidate
from federated.schemas import AuditEntry, CallbackRequest, FederatedStatus, LinkedProvider, StartRequest, StartResponse

PROVIDER = linkedin.PROVIDER

NOT_CANDIDATE_DETAIL = "La vinculación con LinkedIn solo está disponible para cuentas de candidato."
NOT_LINKED_DETAIL = (
    "Esta cuenta de LinkedIn no está vinculada a ningún candidato de Nexova. "
    "Regístrate primero y vincula LinkedIn desde tu perfil."
)
INVALID_STATE_DETAIL = "La solicitud de LinkedIn no es válida o ha caducado. Vuelve a intentarlo."
BAD_REDIRECT_DETAIL = "Dirección de retorno no permitida."
PROVIDER_ERROR_DETAIL = "No se pudo completar la conexión con LinkedIn. Vuelve a intentarlo."
NOT_CONFIGURED_DETAIL = "El acceso con LinkedIn no está disponible en este momento."
IDENTITY_TAKEN_DETAIL = "Esta cuenta de LinkedIn ya está vinculada a otra cuenta."
ALREADY_LINKED_DETAIL = "Tu cuenta ya tiene otro LinkedIn vinculado. Desvincúlalo antes de añadir otro."
NO_PASSWORD_DETAIL = (
    "LinkedIn es tu único método de acceso. Crea una contraseña antes de desvincularlo."
)

login_router = APIRouter(prefix="/auth/linkedin/login", tags=["federated"])
profile_router = APIRouter(prefix="/profiles/me/federated", tags=["federated"])
audit_router = APIRouter(prefix="/auth/federated", tags=["federated"])
routers = (login_router, profile_router, audit_router)


def require_candidate(current_user: User = Depends(get_current_user)) -> User:
    if not is_candidate(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=NOT_CANDIDATE_DETAIL)
    return current_user


def _limit(request: Request) -> None:
    key = f"federated:{client_ip(request)}"
    federated_requests.check(key)
    federated_requests.hit(key)


def _require_allowed_redirect(redirect_uri: str) -> None:
    if redirect_uri not in linkedin.allowed_redirect_uris():
        security_logger.warning("federated_redirect_uri_rejected")
        raise HTTPException(status_code=400, detail=BAD_REDIRECT_DETAIL)


def _start(intent: oauth_state.Intent, redirect_uri: str, user_id: str | None = None) -> StartResponse:
    _require_allowed_redirect(redirect_uri)
    if not linkedin.is_configured():
        raise HTTPException(status_code=503, detail=NOT_CONFIGURED_DETAIL)
    state, browser_token = oauth_state.issue(intent, redirect_uri, user_id)
    return StartResponse(
        authorization_url=linkedin.authorization_url(state, redirect_uri), state=state, browser_token=browser_token
    )


def _identity_from_callback(
    intent: oauth_state.Intent, payload: CallbackRequest, user_id: str | None = None
) -> linkedin.ExternalIdentity:
    """Valida `redirect_uri` y `state` antes de hablar con el proveedor."""
    _require_allowed_redirect(payload.redirect_uri)
    if not oauth_state.consume(
        payload.state,
        intent=intent,
        redirect_uri=payload.redirect_uri,
        browser_token=payload.browser_token,
        user_id=user_id,
    ):
        security_logger.warning("federated_state_rejected intent=%s", intent)
        raise HTTPException(status_code=400, detail=INVALID_STATE_DETAIL)
    try:
        return linkedin.fetch_identity(payload.code, payload.redirect_uri)
    except linkedin.LinkedInError:
        raise HTTPException(status_code=502, detail=PROVIDER_ERROR_DETAIL) from None


# --- Login federado -----------------------------------------------------------


@login_router.post("/start", response_model=StartResponse)
def start_login(payload: StartRequest, request: Request) -> StartResponse:
    _limit(request)
    return _start("login", payload.redirect_uri)


@login_router.post("/callback", response_model=Token)
def complete_login(payload: CallbackRequest, request: Request) -> Token:
    """Solo abre sesión en una cuenta ya vinculada. Se busca por (`provider`, `sub`), nunca
    por email, y no se escribe nada en usuarios ni perfiles."""
    _limit(request)
    external = _identity_from_callback("login", payload)
    linked = store.find_by_identity(PROVIDER, external.sub)
    user = get_user_by_id(linked.user_id) if linked else None

    reason = None
    if user is None:
        reason = "not_linked"
    elif not user.is_active:
        reason = "inactive_user"
    elif not is_candidate(user):
        reason = "not_candidate"
    if reason is not None:
        audit.record(
            "federated_login_rejected",
            user_id=user.id if user else None,
            provider=PROVIDER,
            provider_user_id=external.sub,
            reason=reason,
        )
        # Mismo mensaje en los tres casos: no revela el estado de ninguna cuenta.
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=NOT_LINKED_DETAIL)

    audit.record("federated_login_success", user_id=user.id, provider=PROVIDER, provider_user_id=external.sub)
    # La misma sesión que el login tradicional: expiración y revocación idénticas.
    return Token(access_token=create_access_token(user_id=user.id))


# --- Vinculación desde el perfil ----------------------------------------------


def _status_for(user: User) -> FederatedStatus:
    return FederatedStatus(
        has_password=user.hashed_password is not None,
        providers=[
            LinkedProvider.model_validate(identity.model_dump()) for identity in store.list_for_user(user.id)
        ],
    )


@profile_router.get("", response_model=FederatedStatus)
def get_status(current_user: User = Depends(require_candidate)) -> FederatedStatus:
    return _status_for(current_user)


@profile_router.post("/linkedin/start", response_model=StartResponse)
def start_link(
    payload: StartRequest, request: Request, current_user: User = Depends(require_candidate)
) -> StartResponse:
    _limit(request)
    return _start("link", payload.redirect_uri, current_user.id)


@profile_router.post("/linkedin/callback", response_model=FederatedStatus)
def complete_link(
    payload: CallbackRequest, request: Request, current_user: User = Depends(require_candidate)
) -> FederatedStatus:
    _limit(request)
    external = _identity_from_callback("link", payload, current_user.id)
    try:
        _, created = store.link(
            user_id=current_user.id, provider=PROVIDER, provider_user_id=external.sub, email=external.email
        )
    except store.IdentityTakenError:
        raise HTTPException(status_code=409, detail=IDENTITY_TAKEN_DETAIL) from None
    except store.ProviderAlreadyLinkedError:
        raise HTTPException(status_code=409, detail=ALREADY_LINKED_DETAIL) from None
    if created:
        try:
            audit.record("federated_link", user_id=current_user.id, provider=PROVIDER, provider_user_id=external.sub)
        except OSError:
            store.unlink(current_user.id, PROVIDER)  # sin rastro auditable no hay vínculo
            raise
    return _status_for(current_user)


@profile_router.delete("/linkedin", response_model=FederatedStatus)
def unlink_provider(current_user: User = Depends(require_candidate)) -> FederatedStatus:
    identities = store.list_for_user(current_user.id)
    target = next((i for i in identities if i.provider == PROVIDER), None)
    if target is None:
        raise HTTPException(status_code=404, detail="No tienes LinkedIn vinculado.")
    if current_user.hashed_password is None and len(identities) == 1:
        raise HTTPException(status_code=409, detail=NO_PASSWORD_DETAIL)
    # Se audita antes de borrar: si no se puede registrar, el vínculo se conserva.
    audit.record(
        "federated_unlink", user_id=current_user.id, provider=PROVIDER, provider_user_id=target.provider_user_id
    )
    store.unlink(current_user.id, PROVIDER)
    return _status_for(current_user)


# --- Auditoría ----------------------------------------------------------------


@audit_router.get("/audit", response_model=list[AuditEntry])
def read_audit(
    limit: int = Query(default=200, ge=1, le=1000), current_user: User = Depends(require_admin)
) -> list[AuditEntry]:
    return [AuditEntry.model_validate(entry) for entry in audit.read(limit)]
