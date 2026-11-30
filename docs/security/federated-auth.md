# Autenticación federada con LinkedIn (portal de candidatos)

Regla del CTO: **el login federado no crea cuentas**. Solo entra en una cuenta que ya existe y
cuyo titular vinculó LinkedIn desde su perfil. Proveedor único: `linkedin`. Solo candidatos;
el staff y las cuentas de cliente quedan fuera.

## 1. Flujos

Comparten proveedor, no lógica: rutas, `state` (con intención) y comprobaciones distintas.

### Vinculación (candidato con sesión)

```mermaid
sequenceDiagram
    participant N as Navegador (perfil)
    participant P as Proxy del portal
    participant A as API
    participant L as LinkedIn
    N->>P: POST linkedin/link/start (Bearer)
    P->>A: POST /profiles/me/federated/linkedin/start
    A-->>P: authorization_url, state, browser_token
    P-->>N: URL + cookie HttpOnly con browser_token
    N->>L: consentimiento
    L-->>N: /auth/callback/linkedin?code&state
    N->>P: POST linkedin/link/callback (Bearer + cookie)
    P->>A: code, state, redirect_uri, browser_token
    A->>A: redirect_uri permitido, state de un uso, mismo navegador y usuario
    A->>L: code por token, luego userinfo (el token se descarta)
    A->>A: sub libre: guarda vínculo y federated_link (si es de otra cuenta, 409)
```

### Login federado (sin sesión)

```mermaid
sequenceDiagram
    participant N as Navegador (login)
    participant P as Proxy del portal
    participant A as API
    participant L as LinkedIn
    N->>P: POST linkedin/login/start
    P-->>N: URL + cookie HttpOnly
    N->>L: consentimiento
    L-->>N: /auth/callback/linkedin?code&state
    N->>P: POST linkedin/login/callback (cookie)
    P->>A: code, state, redirect_uri, browser_token
    A->>L: code por sub
    alt (linkedin, sub) vinculado a un candidato activo
        A-->>N: JWT igual que el login tradicional + federated_login_success
    else
        A-->>N: 403 «Regístrate primero» + federated_login_rejected (no escribe usuarios ni perfiles)
    end
```

La cuenta se busca **solo** por (`provider`, `provider_user_id`), nunca por email.

## 2. Datos

`services/api/data/federated/identities.json` (fuera de git):

| Campo | Regla |
|---|---|
| `user_id` | requerido; solo candidato |
| `provider` | `linkedin` |
| `provider_user_id` | `sub` de LinkedIn; único junto con `provider` |
| `email_at_link_time` | copia en el momento de vincular |
| `linked_at` | fecha del sistema (UTC) |

Un usuario puede tener cero, uno o varios proveedores (uno por proveedor). No se guardan tokens
ni credenciales de LinkedIn. En `User`: `audience="candidate"` (lo pone
`POST /auth/candidates/register`) y `hashed_password` opcional (`null` = sin contraseña).

## 3. Controles

| Riesgo | Control |
|---|---|
| Alta de cuentas por un tercero | El login federado solo lee usuarios |
| CSRF / fijación de sesión | `state` aleatorio, de un uso, 10 min, ligado a intención, `redirect_uri`, cookie HttpOnly y (al vincular) usuario |
| Redirección abierta | Lista blanca exacta `OAUTH_REDIRECT_URI`, validada al iniciar y en el callback |
| Identidad compartida | Comprobar e insertar bajo bloqueo; segunda cuenta → 409 |
| Quedarse sin acceso | Sin contraseña no se puede desvincular (409 en API, aviso y botón desactivado en la UI) |
| Sesión distinta | Mismo `create_access_token` / `get_current_user`: misma expiración y revocación |
| Cuenta promovida a staff | Elegibilidad evaluada en cada vinculación y cada login |
| Fuerza bruta | `AUTH_MAX_FEDERATED_REQUESTS` (600 por IP y ventana) |

Desvincular no cierra las sesiones ya abiertas (igual que el resto de la API, se revocan al
cambiar la contraseña o desactivar la cuenta).

## 4. Auditoría

`services/api/data/federated/audit.jsonl`, una línea por evento, solo se añade. Lectura:
`GET /auth/federated/audit` (admin). Campos: `timestamp`, `event`, `user_id` (null si no hay
cuenta), `provider`, `provider_user_id`, `reason`.

Eventos: `federated_link`, `federated_unlink`, `federated_login_success`,
`federated_login_rejected` (`not_linked`, `inactive_user`, `not_candidate`). Si un evento de
vinculación o desvinculación no se puede escribir, la operación no se aplica. Un `state` o
`redirect_uri` inválido va al log `nexova.security` (no hay identidad que auditar).

## 5. Configuración

1. En LinkedIn Developers, crear una app y añadir «Sign In with LinkedIn using OpenID Connect».
2. Registrar el redirect URL `http://localhost:3000/auth/callback/linkedin` (o el del entorno).
3. En `.env`: `LINKEDIN_CLIENT_ID`, `LINKEDIN_CLIENT_SECRET`, `OAUTH_REDIRECT_URI`,
   `CANDIDATE_PORTAL_URL`.

**Sin credenciales (desarrollo):** `LINKEDIN_MOCK=true` (lo activa `docker-compose.dev.yml`)
muestra `/dev/linkedin-mock`. Permite presentarse como cualquier `sub`; la API solo lo acepta
si todos los `redirect_uri` son de localhost. Nunca activarlo en un entorno expuesto.

**Seed:** `CANDIDATE_SEED_PASSWORD=… uv run --project services/api python scripts/seed_federated.py`.

## 6. Evidencia del rechazo

Prueba: `tests/auth/test_federated.py::test_unlinked_identity_is_rejected_and_creates_nothing`.

Prueba manual (30-11-2026, API y portal locales, proveedor simulado) con `li-sub-unknown-999`:
la pantalla mostró «Esta cuenta de LinkedIn no está vinculada a ningún candidato de Nexova.
Regístrate primero y vincula LinkedIn desde tu perfil.», el número de usuarios siguió en 2 y la
auditoría registró `federated_login_rejected` con `user_id` null y motivo `not_linked`.

## 7. Limitaciones

- **No probado contra LinkedIn real** (sin app todavía); el canje de código se prueba con un
  transporte HTTP simulado.
- `state` y límites en memoria, y vínculos en TinyDB: válidos para un proceso de uvicorn.
