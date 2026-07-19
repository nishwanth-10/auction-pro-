from unittest.mock import AsyncMock, MagicMock

from fastapi import Depends, FastAPI
from httpx import ASGITransport, AsyncClient
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.dependencies import get_current_user, get_db, require_admin
from app.core.exceptions import AppException
from app.models import User, UserRole


def _add_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppException)
    async def _app_exc(request: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


class TestAdminStatsEndpoint:
    async def test_unauthenticated_rejected(self):
        app = FastAPI()
        from app.api.v1.admin import router
        app.include_router(router, prefix="/api/v1/admin")
        _add_error_handlers(app)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/admin/stats")
        assert response.status_code == 401

    async def test_normal_user_rejected(self):
        app = FastAPI()
        from app.api.v1.admin import router
        app.include_router(router, prefix="/api/v1/admin")
        _add_error_handlers(app)

        async def fake_db():
            yield None

        async def fake_normal_user():
            return User(
                id=3, email="user@test.com", first_name="N", last_name="U",
                role=UserRole.USER, is_active=True, is_verified=True,
            )

        async def fake_admin_req(user=Depends(fake_normal_user)):
            if user.role != UserRole.ADMIN:
                from app.core.exceptions import ForbiddenException
                raise ForbiddenException("Admin access required")
            return user

        app.dependency_overrides[get_db] = fake_db
        app.dependency_overrides[get_current_user] = fake_normal_user
        app.dependency_overrides[require_admin] = fake_admin_req

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/admin/stats")
        assert response.status_code == 403

    async def test_admin_can_access(self):
        app = FastAPI()
        from app.api.v1.admin import router
        app.include_router(router, prefix="/api/v1/admin")
        _add_error_handlers(app)

        async def fake_db():
            session = AsyncMock()
            session.__aenter__ = AsyncMock(return_value=session)
            session.__aexit__ = AsyncMock()
            mock_result = MagicMock()
            mock_result.scalar.return_value = 5
            session.execute = AsyncMock(return_value=mock_result)
            yield session

        async def fake_admin():
            return User(
                id=1, email="admin@test.com", first_name="A", last_name="U",
                role=UserRole.ADMIN, is_active=True, is_verified=True,
            )

        app.dependency_overrides[get_db] = fake_db
        app.dependency_overrides[get_current_user] = fake_admin
        app.dependency_overrides[require_admin] = fake_admin

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/admin/stats")
        assert response.status_code == 200
        data = response.json()
        assert data["users"] == 5
        assert data["products"] == 5

    async def test_stats_returns_all_required_fields(self):
        app = FastAPI()
        from app.api.v1.admin import router
        app.include_router(router, prefix="/api/v1/admin")
        _add_error_handlers(app)

        async def fake_db():
            session = AsyncMock()
            session.__aenter__ = AsyncMock(return_value=session)
            session.__aexit__ = AsyncMock()
            mock_result = MagicMock()
            mock_result.scalar.return_value = 10
            session.execute = AsyncMock(return_value=mock_result)
            yield session

        async def fake_admin():
            return User(
                id=1, email="admin@test.com", first_name="A", last_name="U",
                role=UserRole.ADMIN, is_active=True, is_verified=True,
            )

        app.dependency_overrides[get_db] = fake_db
        app.dependency_overrides[get_current_user] = fake_admin
        app.dependency_overrides[require_admin] = fake_admin

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/admin/stats")
        assert response.status_code == 200
        data = response.json()
        expected_keys = {"users", "active_users", "verified_users", "products", "categories",
                         "auctions", "live_auctions", "completed_auctions", "bids",
                         "orders", "pending_orders", "revenue_cents"}
        assert expected_keys.issubset(data.keys())


class TestAuditLogsEndpoint:
    async def test_audit_logs_require_admin(self):
        app = FastAPI()
        from app.api.v1.admin import router
        app.include_router(router, prefix="/api/v1/admin")
        _add_error_handlers(app)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/admin/audit-logs")
        assert response.status_code == 401

    async def test_audit_logs_return_paginated(self):
        from datetime import datetime, timezone

        from app.api.v1.admin import router
        from app.models import AuditLog

        app = FastAPI()
        app.include_router(router, prefix="/api/v1/admin")
        _add_error_handlers(app)

        log = AuditLog(
            id=1, actor_user_id=1, action="user.updated",
            entity_type="user", entity_id="3",
            details={"role": "STAFF"},
            created_at=datetime.now(timezone.utc),
        )

        async def fake_db():
            session = AsyncMock()
            session.__aenter__ = AsyncMock(return_value=session)
            session.__aexit__ = AsyncMock()
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = [log]
            mock_result.scalar.return_value = 1
            session.execute = AsyncMock(return_value=mock_result)
            yield session

        async def fake_admin():
            return User(
                id=1, email="admin@test.com", first_name="A", last_name="U",
                role=UserRole.ADMIN, is_active=True, is_verified=True,
            )

        app.dependency_overrides[get_db] = fake_db
        app.dependency_overrides[get_current_user] = fake_admin
        app.dependency_overrides[require_admin] = fake_admin

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/admin/audit-logs")
        assert response.status_code == 200
        data = response.json()
        assert "items" in data
        assert "total" in data
        assert data["items"][0]["action"] == "user.updated"


class TestUsersEndpoint:
    async def test_list_users_requires_admin(self):
        app = FastAPI()
        from app.api.v1.users import router
        app.include_router(router, prefix="/api/v1/users")
        _add_error_handlers(app)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            response = await client.get("/api/v1/users")
        assert response.status_code == 401
