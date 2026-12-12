import logging
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import OperationalError

from app import config
from app.exceptions import DomainError
from app.routers import auth, events, me, reports, rewards, stats, users, volunteers

logging.basicConfig(
    level=config.LOG_LEVEL,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("ecopulse")

BASE = Path(__file__).resolve().parent
FRONTEND = BASE.parent / "frontend"  # ../frontend (backend пен frontend бөлек папкада)

app = FastAPI(
    title="EcoPulse API",
    description=("Environmental reports, volunteers and events "
                 "(REST API + PostgreSQL + JWT authentication)."),
    version="5.0.0",
)

# ---------- Debug: әр сұранысқа ID + уақыт логы ----------
@app.middleware("http")
async def request_log(request: Request, call_next):
    """Әр сұранысты логтайды: method, path, status, ms. X-Request-ID жауапқа қосылады,
    сонда фронтендтегі қатені сервер логымен оңай сәйкестендіруге болады."""
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    request.state.request_id = request_id
    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:  # өңделмеген қате -> 500 JSON (стек тек логта)
        log.exception("Unhandled error id=%s %s %s",
                      request_id, request.method, request.url.path)
        response = JSONResponse(
            status_code=500,
            content={"detail": "Internal server error.", "request_id": request_id})
    ms = (time.perf_counter() - start) * 1000
    log.info("%s %s -> %s (%.1f ms) id=%s", request.method, request.url.path,
             response.status_code, ms, request_id)
    response.headers["X-Request-ID"] = request_id
    return response


# ---------- CORS: фронтенд басқа доменде деплой болғанда керек ----------
# Соңғы қосылған middleware = ең сыртқы -> 500 жауаптарында да CORS header болады
# (әйтпесе браузер нақты қатенің орнына "CORS error" көрсетеді).
# Токен cookie-де емес, Authorization header-де -> allow_credentials қажет емес.
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_origin_regex=config.CORS_ORIGIN_REGEX,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)


app.include_router(stats.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(volunteers.router)
app.include_router(reports.router)
app.include_router(events.router)
app.include_router(me.router)
app.include_router(rewards.router)


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    """Service-тен келген домендік қателерді JSON + дұрыс HTTP кодқа айналдырады."""
    headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
    return JSONResponse(status_code=exc.status_code,
                        content={"detail": exc.message}, headers=headers)


@app.exception_handler(OperationalError)
async def db_unavailable_handler(request: Request, exc: OperationalError):
    """PostgreSQL қолжетімсіз (ұйықтап тұр / URL қате) -> 503, стек трейс клиентке шықпайды."""
    log.error("Database unavailable: %s", exc.orig if hasattr(exc, "orig") else exc)
    return JSONResponse(status_code=503,
                        content={"detail": "Database is temporarily unavailable. "
                                           "Please try again in a moment."})


# ---------- Фронтенд (бір доменде деплой болса) ----------
# API route-тары жоғарыда тіркелген, сондықтан олар бірінші тексеріледі; қалғанын
# ../frontend папкасы береді (index.html, style.css, app.js ...).
if config.SERVE_FRONTEND and (FRONTEND / "index.html").exists():
    app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="frontend")
else:
    @app.get("/", include_in_schema=False)
    def index():
        return {"name": "EcoPulse API", "docs": "/docs", "health": "/api/health"}
