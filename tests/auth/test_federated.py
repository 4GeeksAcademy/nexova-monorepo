"""
Autenticación federada con LinkedIn (solo candidatos).

LinkedIn se sustituye por el proveedor simulado (`code=mock:<sub>`); los vínculos, la
auditoría y los usuarios viven en `tmp_path`.
"""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from conftest import DEFAULT_PASSWORD

REDIRECT = "http://localhost:3000/auth/callback/linkedin"
UNKNOWN_SUB = "li-sub-unknown-999"
ALEX = "candidate.linked@nexova.example"
JORDAN = "candidate.unlinked@nexova.example"
STATUS = "/profiles/me/federated"


@pytest.fixture(autouse=True)
def federated_state(tmp_path, monkeypatch):
    from federated import audit, state, store

    monkeypatch.setattr(store, "DB_PATH", tmp_path / "federated" / "identities.json")
    monkeypatch.setattr(audit, "LOG_PATH", tmp_path / "federated" / "audit.jsonl")
    monkeypatch.setenv("LINKEDIN_MOCK", "true")
    monkeypatch.setenv("OAUTH_REDIRECT_URI", REDIRECT)
    state.clear()
    yield
    state.clear()


@pytest.fixture()
def api():
    from federated import router as federated
    from routes import auth, profiles, users

    app = FastAPI()
    for router in (auth.router, users.router, profiles.router, *federated.routers):
        app.include_router(router)
    return TestClient(app)


@pytest.fixture()
def seeded():
    from federated import seeding

    seeding.seed_candidates(DEFAULT_PASSWORD)


def user_of(email):
    from routes import users

    return users.get_user_by_email(email)


def events(name=None):
    from federated import audit

    return [e for e in reversed(audit.read(1000)) if name is None or e["event"] == name]


def counts():
    """Filas de usuarios y perfiles: el login federado no puede cambiarlas."""
    from routes import profiles, users

    totals = []
    for module in (users, profiles):
        db, table = module._get_table()
        try:
            totals.append(len(table.all()))
        finally:
            db.close()
    return tuple(totals)


def start(api, intent="login", headers=None, redirect_uri=REDIRECT):
    path = "/auth/linkedin/login/start" if intent == "login" else f"{STATUS}/linkedin/start"
    return api.post(path, json={"redirect_uri": redirect_uri}, headers=headers)


def callback(api, flow, sub, intent="login", headers=None, **overrides):
    path = "/auth/linkedin/login/callback" if intent == "login" else f"{STATUS}/linkedin/callback"
    body = {
        "code": f"mock:{sub}",
        "state": flow["state"],
        "browser_token": flow["browser_token"],
        "redirect_uri": REDIRECT,
        **overrides,
    }
    return api.post(path, json=body, headers=headers)


def federated_login(api, sub):
    return callback(api, start(api).json(), sub)


def link(api, headers, sub):
    return callback(api, start(api, "link", headers).json(), sub, "link", headers)


# --- Alta y seed --------------------------------------------------------------


def test_candidate_register_marks_the_account_and_public_register_does_not(api):
    body = {"email": "cand@example.com", "password": DEFAULT_PASSWORD}
    assert api.post("/auth/candidates/register", json=body).status_code == 201
    assert api.post("/auth/register", json={**body, "email": "otro@example.com"}).status_code == 201
    assert user_of("cand@example.com").audience == "candidate"
    assert user_of("otro@example.com").audience is None


def test_register_cannot_self_declare_audience(api):
    api.post("/auth/register", json={"email": "x@example.com", "password": DEFAULT_PASSWORD, "audience": "candidate"})
    assert user_of("x@example.com").audience is None


def test_seed_is_idempotent_and_matches_the_briefing(seeded):
    from federated import seeding, store

    assert seeding.seed_candidates(DEFAULT_PASSWORD) == {"created": 0, "skipped": 2, "linked": 0}
    assert [i.provider_user_id for i in store.list_for_user(user_of(ALEX).id)] == ["li-sub-alex-001"]
    assert store.list_for_user(user_of(JORDAN).id) == []


# --- Login federado -----------------------------------------------------------


def test_unlinked_identity_is_rejected_and_creates_nothing(api, seeded):
    before = counts()
    response = federated_login(api, UNKNOWN_SUB)

    assert response.status_code == 403
    assert "Regístrate primero" in response.json()["detail"]
    assert "access_token" not in response.json()
    assert counts() == before
    [event] = events("federated_login_rejected")
    assert event["user_id"] is None
    assert (event["provider"], event["provider_user_id"]) == ("linkedin", UNKNOWN_SUB)
    assert event["timestamp"]


def test_matching_email_does_not_grant_access(api, monkeypatch, seeded):
    """El vínculo es por `sub`: que LinkedIn traiga el email de una cuenta existente no basta."""
    from federated import linkedin, store

    monkeypatch.setattr(
        linkedin, "fetch_identity", lambda code, uri: linkedin.ExternalIdentity(UNKNOWN_SUB, JORDAN)
    )
    before = counts()
    assert federated_login(api, UNKNOWN_SUB).status_code == 403
    assert counts() == before
    assert store.list_for_user(user_of(JORDAN).id) == []


def test_linked_candidate_gets_the_same_session_as_password_login(api, seeded, login):
    from security import decode_token_claims

    response = federated_login(api, "li-sub-alex-001")
    assert response.status_code == 200
    federated = decode_token_claims(response.json()["access_token"])
    traditional = decode_token_claims(login(ALEX).json()["access_token"])

    assert federated.keys() == traditional.keys()
    assert federated["sub"] == traditional["sub"] == user_of(ALEX).id
    assert abs((federated["exp"] - federated["iat"]) - (traditional["exp"] - traditional["iat"])) <= 1
    [event] = events("federated_login_success")
    assert event["user_id"] == user_of(ALEX).id


@pytest.mark.parametrize(
    "change",
    [{"is_active": False}, {"password_changed_at": "2999-01-01T00:00:00+00:00"}],
    ids=["desactivada", "contraseña_cambiada"],
)
def test_federated_session_is_revoked_like_a_traditional_one(api, seeded, set_user_field, change):
    token = federated_login(api, "li-sub-alex-001").json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert api.get("/auth/me", headers=headers).status_code == 200
    set_user_field(user_of(ALEX).id, **change)
    assert api.get("/auth/me", headers=headers).status_code == 401


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ({"is_active": False}, "inactive_user"),
        ({"role": "employee"}, "not_candidate"),
        ({"client_company": "RetailMax Corp"}, "not_candidate"),
    ],
)
def test_linked_account_that_is_no_longer_eligible_is_rejected(api, seeded, set_user_field, change, reason):
    set_user_field(user_of(ALEX).id, **change)
    assert federated_login(api, "li-sub-alex-001").status_code == 403
    [event] = events("federated_login_rejected")
    assert (event["reason"], event["user_id"]) == (reason, user_of(ALEX).id)


# --- Vinculación --------------------------------------------------------------


def test_linking_requires_an_authenticated_candidate(api, register, auth_header):
    for path in (f"{STATUS}/linkedin/start", f"{STATUS}/linkedin/callback"):
        assert api.post(path, json={}).status_code == 401
    assert api.get(STATUS).status_code == 401
    assert api.delete(f"{STATUS}/linkedin").status_code == 401

    register("cliente@example.com")  # cuenta externa que no es candidato
    headers = auth_header("cliente@example.com")
    assert start(api, "link", headers).status_code == 403
    assert api.get(STATUS, headers=headers).status_code == 403


def test_staff_cannot_link(api, seeded, set_user_field, auth_header):
    set_user_field(user_of(JORDAN).id, role="admin")
    assert start(api, "link", auth_header(JORDAN)).status_code == 403


def test_link_from_profile_then_login(api, seeded, auth_header):
    headers = auth_header(JORDAN)
    response = link(api, headers, "li-sub-jordan-002")

    assert response.status_code == 200
    assert [p["provider"] for p in response.json()["providers"]] == ["linkedin"]
    assert federated_login(api, "li-sub-jordan-002").status_code == 200
    [event] = events("federated_link")
    assert (event["user_id"], event["provider_user_id"]) == (user_of(JORDAN).id, "li-sub-jordan-002")


def test_stored_link_has_only_the_briefing_fields(api, seeded, auth_header):
    from federated import store

    link(api, auth_header(JORDAN), "li-sub-jordan-002")
    rows = json.loads(store.DB_PATH.read_text())["identities"].values()
    for row in rows:
        assert set(row) == {"user_id", "provider", "provider_user_id", "email_at_link_time", "linked_at"}


def test_identity_cannot_belong_to_two_accounts(api, seeded, auth_header):
    from federated import store

    response = link(api, auth_header(JORDAN), "li-sub-alex-001")
    assert response.status_code == 409
    assert store.find_by_identity("linkedin", "li-sub-alex-001").user_id == user_of(ALEX).id
    assert store.list_for_user(user_of(JORDAN).id) == []


def test_concurrent_links_of_one_identity_have_a_single_winner():
    from federated import store

    def attempt(n):
        try:
            store.link(user_id=f"user-{n}", provider="linkedin", provider_user_id="shared", email="a@b.example")
            return True
        except store.IdentityTakenError:
            return False

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(attempt, range(16)))
    assert results.count(True) == 1


def test_one_linkedin_per_account_and_relinking_is_a_noop(api, seeded, auth_header):
    headers = auth_header(ALEX)
    assert link(api, headers, "li-sub-alex-001").status_code == 200
    assert link(api, headers, "li-sub-alex-other").status_code == 409
    assert events("federated_link") == []


def test_model_allows_several_providers_per_user():
    from federated import store

    for provider in ("linkedin", "otro"):
        store.link(user_id="u1", provider=provider, provider_user_id="s", email="a@b.example")
    assert len(store.list_for_user("u1")) == 2


def test_link_is_rolled_back_if_it_cannot_be_audited(api, seeded, auth_header, monkeypatch):
    from federated import audit, store

    headers = auth_header(JORDAN)
    flow = start(api, "link", headers).json()

    def broken(*args, **kwargs):
        raise OSError("disco lleno")

    monkeypatch.setattr(audit, "record", broken)
    with pytest.raises(OSError):
        callback(api, flow, "li-sub-jordan-002", "link", headers)
    assert store.list_for_user(user_of(JORDAN).id) == []


# --- state y redirect_uri -----------------------------------------------------


@pytest.mark.parametrize(
    "override",
    [{"state": "inventado"}, {"browser_token": "otro-navegador"}],
    ids=["state_falso", "otro_navegador"],
)
def test_forged_state_is_rejected(api, seeded, override):
    response = callback(api, start(api).json(), "li-sub-alex-001", **override)
    assert response.status_code == 400
    assert events() == []


@pytest.mark.parametrize("missing", ["state", "browser_token", "redirect_uri"])
def test_callback_requires_state_and_redirect_uri(api, missing):
    flow = start(api).json()
    body = {"code": "mock:x", "state": flow["state"], "browser_token": flow["browser_token"], "redirect_uri": REDIRECT}
    del body[missing]
    assert api.post("/auth/linkedin/login/callback", json=body).status_code == 422


def test_state_is_single_use(api, seeded):
    flow = start(api).json()
    assert callback(api, flow, "li-sub-alex-001").status_code == 200
    assert callback(api, flow, "li-sub-alex-001").status_code == 400


def test_state_expires(api, seeded, monkeypatch):
    from federated import state

    now = [1000.0]
    monkeypatch.setattr(state, "clock", lambda: now[0])
    flow = start(api).json()
    now[0] += state.TTL_SECONDS
    assert callback(api, flow, "li-sub-alex-001").status_code == 400


def test_state_is_bound_to_its_intent(api, seeded, auth_header):
    headers = auth_header(JORDAN)
    login_flow = start(api).json()
    assert callback(api, login_flow, "li-sub-jordan-002", "link", headers).status_code == 400
    link_flow = start(api, "link", headers).json()
    assert callback(api, link_flow, "li-sub-alex-001").status_code == 400


def test_link_state_is_bound_to_the_user_who_started_it(api, seeded, auth_header):
    """CSRF de vinculación: el `state` de Jordan no sirve con la sesión de Alex."""
    from federated import store

    flow = start(api, "link", auth_header(JORDAN)).json()
    response = callback(api, flow, "li-sub-attacker", "link", auth_header(ALEX))
    assert response.status_code == 400
    assert store.find_by_identity("linkedin", "li-sub-attacker") is None


@pytest.mark.parametrize(
    "uri",
    [
        "https://evil.example/auth/callback/linkedin",
        REDIRECT + "/",
        REDIRECT + "?next=//evil.example",
    ],
)
def test_redirect_uri_outside_the_allowlist_is_rejected(api, seeded, uri):
    assert start(api, redirect_uri=uri).status_code == 400
    flow = start(api).json()
    assert callback(api, flow, "li-sub-alex-001", redirect_uri=uri).status_code == 400


def test_callback_redirect_uri_must_match_the_one_used_at_start(api, seeded, monkeypatch):
    other = "http://localhost:3005/auth/callback/linkedin"
    monkeypatch.setenv("OAUTH_REDIRECT_URI", f"{REDIRECT},{other}")
    flow = start(api).json()
    assert callback(api, flow, "li-sub-alex-001", redirect_uri=other).status_code == 400


# --- Desvinculación -----------------------------------------------------------


def test_unlink_with_password_then_federated_login_is_rejected(api, seeded, auth_header):
    headers = auth_header(ALEX)
    response = api.delete(f"{STATUS}/linkedin", headers=headers)

    assert response.status_code == 200
    assert response.json() == {"has_password": True, "providers": []}
    assert federated_login(api, "li-sub-alex-001").status_code == 403
    [event] = events("federated_unlink")
    assert (event["user_id"], event["provider_user_id"]) == (user_of(ALEX).id, "li-sub-alex-001")
    assert api.delete(f"{STATUS}/linkedin", headers=headers).status_code == 404


def test_cannot_unlink_the_only_access_method_until_a_password_exists(
    api, seeded, set_user_field, outbox, monkeypatch
):
    from routes import auth

    # El correo de un candidato lleva `base_url` (portal de candidatos).
    monkeypatch.setattr(
        auth, "send_password_reset_email", lambda email, token, base_url=None: outbox.append((token, base_url))
    )
    set_user_field(user_of(ALEX).id, hashed_password=None)
    token = federated_login(api, "li-sub-alex-001").json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    assert api.get(STATUS, headers=headers).json()["has_password"] is False
    assert api.delete(f"{STATUS}/linkedin", headers=headers).status_code == 409
    assert events("federated_unlink") == []
    change = api.post(
        "/auth/change-password",
        json={"current_password": "loquesea1", "new_password": "Otra-secreta-1"},
        headers=headers,
    )
    assert change.status_code == 400
    assert api.post("/auth/login", json={"email": ALEX, "password": "loquesea1"}).status_code == 401

    api.post("/auth/forgot-password", json={"email": ALEX})
    [(reset_token, base_url)] = outbox
    assert base_url.endswith("/candidate")
    api.post("/auth/reset-password", json={"token": reset_token, "new_password": "Otra-secreta-1"})
    new = api.post("/auth/login", json={"email": ALEX, "password": "Otra-secreta-1"}).json()["access_token"]
    assert api.delete(f"{STATUS}/linkedin", headers={"Authorization": f"Bearer {new}"}).status_code == 200


def test_deleting_a_user_removes_its_links(api, seeded, set_user_field, auth_header):
    from federated import store

    set_user_field(user_of(JORDAN).id, role="admin")
    alex_id = user_of(ALEX).id
    assert api.delete(f"/users/{alex_id}", headers=auth_header(JORDAN)).status_code == 200
    assert store.list_for_user(alex_id) == []


# --- Auditoría y proveedor ----------------------------------------------------


def test_audit_is_admin_only(api, seeded, set_user_field, auth_header):
    federated_login(api, UNKNOWN_SUB)
    assert api.get("/auth/federated/audit").status_code == 401
    assert api.get("/auth/federated/audit", headers=auth_header(ALEX)).status_code == 403
    set_user_field(user_of(JORDAN).id, role="admin")
    body = api.get("/auth/federated/audit", headers=auth_header(JORDAN)).json()
    assert body[0]["event"] == "federated_login_rejected"


def test_mock_is_off_by_default_and_on_public_domains(api, monkeypatch):
    from federated import linkedin

    monkeypatch.delenv("LINKEDIN_MOCK")
    monkeypatch.delenv("LINKEDIN_CLIENT_ID", raising=False)
    assert not linkedin.mock_enabled()
    assert start(api).status_code == 503

    monkeypatch.setenv("LINKEDIN_MOCK", "true")
    monkeypatch.setenv("OAUTH_REDIRECT_URI", "https://jobs.nexova.example/auth/callback/linkedin")
    assert not linkedin.mock_enabled()


def test_real_provider_exchanges_the_code_and_discards_the_token(api, seeded, auth_header, monkeypatch, tmp_path):
    import httpx
    from federated import linkedin

    monkeypatch.setenv("LINKEDIN_MOCK", "false")
    monkeypatch.setenv("LINKEDIN_CLIENT_ID", "client-id")
    monkeypatch.setenv("LINKEDIN_CLIENT_SECRET", "client-secret")
    seen = []

    def handler(request):
        seen.append(request)
        if str(request.url) == linkedin.TOKEN_URL:
            return httpx.Response(200, json={"access_token": "token-de-linkedin", "refresh_token": "refresco"})
        assert request.headers["authorization"] == "Bearer token-de-linkedin"
        return httpx.Response(200, json={"sub": "li-real-1", "email": "j@linkedin.example"})

    real_client = httpx.Client
    monkeypatch.setattr(
        linkedin.httpx, "Client", lambda **kw: real_client(transport=httpx.MockTransport(handler), **kw)
    )
    headers = auth_header(JORDAN)
    flow = start(api, "link", headers).json()
    assert flow["authorization_url"].startswith(linkedin.AUTHORIZE_URL)
    assert "client-secret" not in flow["authorization_url"]
    assert callback(api, flow, "x", "link", headers, code="codigo-real").status_code == 200

    assert [str(r.url) for r in seen] == [linkedin.TOKEN_URL, linkedin.USERINFO_URL]
    stored = "".join(p.read_text(errors="ignore") for p in tmp_path.rglob("*") if p.is_file())
    for secret in ("token-de-linkedin", "refresco", "codigo-real", "client-secret"):
        assert secret not in stored


def test_provider_failure_returns_a_clean_502(api, monkeypatch):
    from federated import linkedin

    def fail(code, uri):
        raise linkedin.LinkedInError("detalle interno")

    monkeypatch.setattr(linkedin, "fetch_identity", fail)
    response = federated_login(api, "x")
    assert response.status_code == 502
    assert "detalle interno" not in response.text
