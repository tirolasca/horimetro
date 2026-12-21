import json
import logging
import time
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from . import settings
from .database import SessionLocal
from .routers import analytics, audit_log, auth, exports, imports, people, projects, time_entries, users
from .services import accounts

logging.basicConfig(level=settings.LOG_LEVEL, format="%(message)s")
log = logging.getLogger("horimetro")


def _log(event: str, **fields) -> None:
    log.info(json.dumps({"event": event, **fields}, ensure_ascii=False, default=str))


@asynccontextmanager
async def lifespan(_: FastAPI):
    with SessionLocal() as db:
        if accounts.bootstrap_admin(db, settings.BOOTSTRAP_ORG_NAME, settings.BOOTSTRAP_ADMIN_EMAIL,
                                    settings.BOOTSTRAP_ADMIN_PASSWORD):
            _log("bootstrap_admin_created", email=settings.BOOTSTRAP_ADMIN_EMAIL)
    yield


app = FastAPI(title="Horímetro", version="2.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type", "Authorization", "X-Request-ID"],
)


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log.exception(json.dumps({"event": "unhandled_error", "request_id": request_id, "path": request.url.path}))
        return JSONResponse({"detail": "Erro interno do servidor", "request_id": request_id}, status_code=500)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    _log("request", request_id=request_id, method=request.method, path=request.url.path,
         status=response.status_code, ms=round((time.perf_counter() - started) * 1000, 1))
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    problems = [f"{'.'.join(str(p) for p in e['loc'] if p != 'query')}: {e['msg']}" for e in exc.errors()]
    return JSONResponse({"detail": "Parâmetros inválidos: " + "; ".join(problems)}, status_code=422)


for module in (auth, users, projects, people, time_entries, imports, analytics, exports, audit_log):
    app.include_router(module.router)


@app.get("/health", tags=["ops"])
def health():
    """Liveness + verificação do banco (usado pelo healthcheck do Docker)."""
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ok", "version": app.version}
