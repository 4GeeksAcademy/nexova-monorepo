"""
Nexova — API centralizada (FastAPI)

Un único backend para toda la empresa. Cada dominio de negocio se monta
como un router independiente (ver `app/routers/`); este proyecto añade el
dominio `incidents` (análisis de tickets de soporte).

Ejecución local:
    cd services/api
    pip install -r requirements.txt
    pip install -e ../../packages/incidents-analyzer   # lógica compartida
    uvicorn app.main:app --reload --port 8000
"""

from __future__ import annotations

import asyncio
import logging
import os
import sys
import time
from functools import partial
from typing import Any

# --- Hacer importable el paquete compartido sin necesidad de `pip install` ---
try:
    import incidents_analyzer  # noqa: F401
except ImportError:
    _here = os.path.dirname(os.path.abspath(__file__))
    _shared_pkg = os.path.join(_here, "..", "..", "..", "packages", "incidents-analyzer")
    sys.path.insert(0, os.path.abspath(_shared_pkg))

import random

from fastapi import FastAPI, Request
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from agent import router as agent
from agent.graph import get_agent_graph
from app.routers import incidents
from chat import router as chat
from database import create_db_and_tables
from federated import router as federated
from http_security import allowed_origins, docs_enabled, security_headers
from knowledge import router as knowledge
from models import HealthResponse
from rbac import router as rbac
from reporting import router as reporting
from rfp import router as rfp
from routers import inventory
from routes import auth, profiles, suppliers, telemetry, users
from routes.telemetry import log_telemetry_event
from tasks import router as tasks

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api.timing")

# El gestor de incidencias necesita `packages/shared` (en Docker, montado en
# /packages/shared). Si falta, la API arranca igual sin ese router en vez de caerse.
try:
    from incident_manager import router as incident_manager
except ImportError:
    incident_manager = None
    logging.getLogger("api.startup").warning(
        "Gestor de incidencias desactivado: no se pudo importar `nexova_shared` (packages/shared)."
    )

# Muestreo de api_request_completed (respuestas 2xx/3xx) — 100% en local para
# poder verlo en la verificación manual; se baja en producción vía env var.
API_TELEMETRY_SAMPLE_RATE = float(os.environ.get("API_TELEMETRY_SAMPLE_RATE", "1.0"))

# Rutas de creación de órdenes cuyos 422 de validación Pydantic (que nunca
# llegan al handler de la ruta) deben emitir inbound/outbound_order_rejected.
_ORDER_VALIDATION_TELEMETRY = {
    "/inventory/orders/inbound": "inbound_order_rejected",
    "/inventory/orders/outbound": "outbound_order_rejected",
}

# La propia ingesta y el reporte de telemetría no emiten api_request_*: cada lote
# guardado (o cada consulta del reporte) generaría otra fila sobre sí mismo. El
# stream SSE de RFPs (`/rfp/events`) tampoco: es una conexión larga, no una petición.
_TELEMETRY_EXCLUDED_ROUTES = frozenset({"/telemetry/events", "/telemetry/report", "/rfp/events"})


def _emit_telemetry_in_background(event_type: str, **kwargs: Any) -> None:
    """Persiste el evento en el threadpool sin esperar al insert.

    Desde código async, `log_telemetry_event` (insert síncrono en Supabase)
    bloquearía el event loop y sumaría su latencia a cada respuesta. Nunca
    lanza, así que no hace falta recoger el resultado del future.
    """
    asyncio.get_running_loop().run_in_executor(
        None, partial(log_telemetry_event, event_type, **kwargs)
    )

_DOCS = docs_enabled()
app = FastAPI(
    title="Nexova API",
    description="API centralizada de Nexova — soporte, operaciones y más.",
    version="0.1.0",
    # Auditoría OWASP (A05): sin documentación pública en producción (ENABLE_API_DOCS=false).
    docs_url="/docs" if _DOCS else None,
    redoc_url="/redoc" if _DOCS else None,
    openapi_url="/openapi.json" if _DOCS else None,
)


GENERIC_SERVER_ERROR = "Ha ocurrido un error inesperado. Inténtalo de nuevo más tarde."


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Última red: una excepción no controlada responde 500 con JSON limpio.

    El detalle (tipo y traza) queda en el log del servidor; al cliente nunca llegan
    la traza, el texto de la excepción, rutas internas ni cadenas de conexión.
    """
    logger.error(
        "Error no controlado en %s %s (%s)", request.method, request.url.path, type(exc).__name__, exc_info=exc
    )
    return JSONResponse(status_code=500, content={"detail": GENERIC_SERVER_ERROR})


@app.exception_handler(RequestValidationError)
async def order_validation_telemetry_handler(request: Request, exc: RequestValidationError):
    event_type = _ORDER_VALIDATION_TELEMETRY.get(request.url.path)
    if event_type is not None:
        body = exc.body if isinstance(exc.body, dict) else {}
        _emit_telemetry_in_background(
            event_type,
            source="backend",
            session_id=None,
            user_id=None,
            request_id=None,
            properties={
                "office": body.get("office"),
                "product_id": body.get("asset_id"),
                "rejection_reason": "validation_error",
            }
            if event_type == "inbound_order_rejected"
            else {
                "office": body.get("office"),
                "product_id": body.get("asset_id"),
                "requested_quantity": body.get("quantity"),
                "rejection_reason": "validation_error",
            },
        )
    return await request_validation_exception_handler(request, exc)


@app.middleware("http")
async def timing_middleware(request: Request, call_next):
    start = time.perf_counter()
    emit_telemetry = request.url.path not in _TELEMETRY_EXCLUDED_ROUTES
    try:
        response = await call_next(request)
    except Exception as exc:
        duration = (time.perf_counter() - start) * 1000
        logger.info(f"{request.method} {request.url.path} → 500 | {duration:.1f}ms")
        if not emit_telemetry:
            raise
        _emit_telemetry_in_background(
            "api_request_failed",
            source="backend",
            session_id=None,
            user_id=None,
            request_id=None,
            properties={
                "method": request.method,
                "route": request.url.path,
                "status_code": 500,
                "error_type": type(exc).__name__,
            },
        )
        raise

    duration = (time.perf_counter() - start) * 1000  # ms

    logger.info(
        f"{request.method} {request.url.path} → {response.status_code} | {duration:.1f}ms"
    )

    if not emit_telemetry:
        return response

    route_template = request.scope.get("route")
    route_path = route_template.path if route_template is not None else request.url.path

    if response.status_code >= 500:
        _emit_telemetry_in_background(
            "api_request_failed",
            source="backend",
            session_id=None,
            user_id=None,
            request_id=None,
            properties={
                "method": request.method,
                "route": route_path,
                "status_code": response.status_code,
                "error_type": "HTTPException",
            },
        )
    elif random.random() < API_TELEMETRY_SAMPLE_RATE:
        _emit_telemetry_in_background(
            "api_request_completed",
            source="backend",
            session_id=None,
            user_id=None,
            request_id=None,
            properties={
                "method": request.method,
                "route": route_path,
                "status_code": response.status_code,
                "duration_ms": round(duration, 1),
            },
        )

    return response


@app.on_event("startup")
def on_startup() -> None:
    create_db_and_tables()
    # Compila el grafo del agente al arrancar: un error estructural tumba el
    # arranque con AgentGraphBuildError en vez de aparecer en la primera petición.
    get_agent_graph()

# Orígenes permitidos para el frontend (Next.js en desarrollo).
# En producción, sustituir por el dominio real del backoffice. Nunca `*`.
ALLOWED_ORIGINS = allowed_origins()

app.middleware("http")(security_headers)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Last-Event-ID"],
)

app.include_router(auth.router)
app.include_router(users.router)
for _rbac_router in rbac.routers:
    app.include_router(_rbac_router)
app.include_router(profiles.router)
for _federated_router in federated.routers:
    app.include_router(_federated_router)
app.include_router(incidents.router)
if incident_manager is not None:
    app.include_router(incident_manager.router)
app.include_router(suppliers.router)
app.include_router(inventory.router)
app.include_router(telemetry.router)
app.include_router(reporting.router)
app.include_router(rfp.router)
app.include_router(knowledge.router)
app.include_router(agent.router)
app.include_router(chat.router)
app.include_router(tasks.router)


@app.get("/api/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(status="ok")
