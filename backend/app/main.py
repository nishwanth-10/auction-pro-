import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from contextvars import ContextVar
import logging

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from jose import JWTError
from sqlalchemy import text

import app.models  # noqa: F401 - ensure models are registered with Base metadata
from app.api.v1.addresses import router as addresses_router
from app.api.v1.admin import router as admin_router
from app.api.v1.auctions import router as auctions_router
from app.api.v1.auth import router as auth_router
from app.api.v1.categories import router as categories_router
from app.api.v1.notifications import router as notifications_router
from app.api.v1.orders import router as orders_router
from app.api.v1.payments import router as payments_router
from app.api.v1.bids import router as bids_router
from app.api.v1.products import router as products_router
from app.api.v1.users import router as users_router
from app.core.config import settings
from app.core.exceptions import AppException
from app.core.rate_limit import register_rate_limit_middleware
from app.core.security import decode_token
from app.core.redis import close_redis, get_redis
from app.core.sentry import setup_sentry
from app.database.session import async_session_factory
from app.logging_config import get_request_id, setup_logging
from app.services.scheduler import run_auction_scheduler
from app.websocket.manager import manager

request_id_var: ContextVar[str] = ContextVar("request_id", default="")

class RequestIDFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get()
        return True


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    setup_logging()
    setup_sentry()
    logging.getLogger().addFilter(RequestIDFilter())
    logging.info("Application startup", extra={"struct": True})
    async with async_session_factory() as session:
        try:
            await session.execute(text("SELECT 1"))
        except Exception as e:
            logging.error("Database connection failed at startup", extra={"error": str(e), "struct": True})
    task = asyncio.create_task(run_auction_scheduler())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    await close_redis()
    logging.info("Application shutdown", extra={"struct": True})


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan,
    redirect_slashes=False,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_rate_limit_middleware(app)

import os
uploads_dir = settings.LOCAL_STORAGE_PATH
os.makedirs(uploads_dir, exist_ok=True)
app.mount(f"/{uploads_dir}", StaticFiles(directory=uploads_dir), name="uploads")


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    rid = get_request_id()
    request_id_var.set(rid)
    response = await call_next(request)
    response.headers["X-Request-ID"] = rid
    return response


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message, "details": exc.details},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    if settings.DEBUG:
        raise exc
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(users_router, prefix="/api/v1/users", tags=["Users"])
app.include_router(categories_router, prefix="/api/v1/categories", tags=["Categories"])
app.include_router(notifications_router, prefix="/api/v1/notifications", tags=["Notifications"])
app.include_router(products_router, prefix="/api/v1/products", tags=["Products"])
app.include_router(auctions_router, prefix="/api/v1/auctions", tags=["Auctions"])
app.include_router(orders_router, prefix="/api/v1/orders", tags=["Orders"])
app.include_router(payments_router, prefix="/api/v1/payments", tags=["Payments"])
app.include_router(addresses_router, prefix="/api/v1/addresses", tags=["Addresses"])
app.include_router(bids_router, prefix="/api/v1/bids", tags=["Bids"])
app.include_router(admin_router, prefix="/api/v1/admin", tags=["Admin"])


@app.websocket("/ws/auction/{auction_id}")
async def auction_websocket(websocket: WebSocket, auction_id: int):
    token = websocket.query_params.get("token", "")
    if not token:
        await websocket.close(code=4001)
        return
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        token_type = payload.get("type")
        if user_id is None or token_type != "access":
            await websocket.close(code=4001)
            return
    except JWTError:
        await websocket.close(code=4001)
        return

    auction_room = str(auction_id)
    user_room = f"user:{user_id}"
    await manager.connect(auction_room, websocket)
    await manager.connect(user_room, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")
            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect(auction_room, websocket)
        manager.disconnect(user_room, websocket)
    except Exception:
        manager.disconnect(auction_room, websocket)
        manager.disconnect(user_room, websocket)


@app.get("/health/live")
async def liveness():
    return {"status": "alive"}


@app.get("/health/docker")
async def docker_health():
    db_ok = False
    try:
        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        pass
    if not db_ok:
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=503, content={"status": "unhealthy", "database": "unreachable"})
    return {"status": "healthy", "database": "ok"}


@app.get("/health/ready")
async def readiness():
    db_ok = False
    redis_ok = False
    try:
        async with async_session_factory() as session:
            await session.execute(text("SELECT 1"))
        db_ok = True
    except Exception as e:
        logging.error("Readiness check: database not reachable", extra={"error": str(e), "struct": True})

    try:
        r = await get_redis()
        await r.ping()
        redis_ok = True
    except Exception as e:
        logging.warning("Readiness check: redis not reachable", extra={"error": str(e), "struct": True})

    if not db_ok:
        from fastapi.responses import JSONResponse
        return JSONResponse(
            status_code=503,
            content={"status": "unavailable", "database": "unreachable", "redis": "ok" if redis_ok else "unreachable"},
        )

    return {"status": "ready", "database": "ok", "redis": "ok" if redis_ok else "unreachable"}
