import json
import logging
import time
import uuid
from collections import defaultdict
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from redis import Redis
from app.core.config import settings
from app.core.database import engine
from app.core.errors import AppError
from app.api.routes.auth import router as auth_router

logging.basicConfig(level=logging.INFO, format="%(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logger = logging.getLogger("leadradar")
app = FastAPI(title="LeadRadar AI", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
app.include_router(auth_router, prefix="/api/v1")
local_limits = defaultdict(list)


@app.exception_handler(AppError)
async def app_error(_, exc):
    return JSONResponse(
        {"error": {"code": exc.code, "message": exc.message}}, status_code=exc.status
    )


@app.exception_handler(RequestValidationError)
async def validation_error(_, exc):
    return JSONResponse(
        {
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "Проверьте заполнение полей",
                "fields": [
                    {"path": ".".join(map(str, e["loc"])), "message": e["msg"]}
                    for e in exc.errors()
                ],
            }
        },
        status_code=422,
    )


@app.exception_handler(IntegrityError)
async def conflict(_, exc):
    return JSONResponse(
        {
            "error": {
                "code": "CONFLICT",
                "message": "Запись уже существует или связана с другими данными",
            }
        },
        status_code=409,
    )


@app.exception_handler(Exception)
async def unexpected(_, exc):
    logger.error(json.dumps({"event": "unhandled_error", "error_type": type(exc).__name__}))
    return JSONResponse(
        {"error": {"code": "INTERNAL_ERROR", "message": "Внутренняя ошибка сервера"}},
        status_code=500,
    )


@app.middleware("http")
async def request_context(request: Request, call_next):
    rid = str(uuid.uuid4())
    if request.url.path.startswith("/api/"):
        limit = 20 if request.url.path.endswith(("/login", "/register")) else settings.rate_limit
        key = f"limit:{request.client.host}:{'auth' if limit == 20 else 'api'}:{int(time.time() // 60)}"
        try:
            redis = Redis.from_url(
                settings.redis_url, socket_connect_timeout=0.2, socket_timeout=0.2
            )
            with redis.pipeline() as pipe:
                count, _ = pipe.incr(key).expire(key, 70).execute()
        except Exception:
            if settings.app_env == "production":
                return JSONResponse(
                    {"error": {"code": "UNAVAILABLE", "message": "Сервис временно недоступен"}},
                    status_code=503,
                )
            current = time.time()
            for old in list(local_limits):
                if not local_limits[old] or local_limits[old][-1] < current - 60:
                    del local_limits[old]
            local_limits[key].append(current)
            count = len(local_limits[key])
        if count > limit:
            return JSONResponse(
                {
                    "error": {
                        "code": "RATE_LIMIT",
                        "message": "Слишком много запросов. Повторите через минуту",
                    }
                },
                status_code=429,
                headers={"Retry-After": "60"},
            )
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    response.headers["X-Content-Type-Options"] = "nosniff"
    logger.info(
        json.dumps(
            {
                "event": "request",
                "request_id": rid,
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "user_id": getattr(request.state, "user_id", None),
                "workspace_id": request.query_params.get("workspace_id"),
                "project_id": request.query_params.get("project_id"),
            }
        )
    )
    return response


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    checks = {"backend": True, "database": False, "redis": False}
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            checks["database"] = True
        checks["redis"] = Redis.from_url(
            settings.redis_url, socket_connect_timeout=1, socket_timeout=1
        ).ping()
    except Exception:
        pass
    return JSONResponse(checks, status_code=200 if all(checks.values()) else 503)


from app.api.routes.core import router as core_router

app.include_router(core_router, prefix="/api/v1")

from app.api.routes.jobs import router as jobs_router

app.include_router(jobs_router, prefix="/api/v1")

from app.api.routes.leads import router as leads_router
from app.api.routes.dashboard import router as dashboard_router

app.include_router(leads_router, prefix="/api/v1")
app.include_router(dashboard_router, prefix="/api/v1")

from app.api.routes.integrations import router as integrations_router

app.include_router(integrations_router, prefix="/api/v1")
