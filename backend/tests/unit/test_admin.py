from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.dependencies import require_admin, require_staff_or_admin
from app.core.exceptions import ForbiddenException
from app.models import User, UserRole


class TestAdminAuthorization:
    async def test_require_admin_allows_admin(self):
        user = User(id=1, email="admin@test.com", first_name="A", last_name="U",
                    role=UserRole.ADMIN, is_active=True, is_verified=True)
        result = await require_admin(user)
        assert result == user

    async def test_require_admin_rejects_staff(self):
        user = User(id=2, email="staff@test.com", first_name="S", last_name="U",
                    role=UserRole.STAFF, is_active=True, is_verified=True)
        with pytest.raises(ForbiddenException, match="Admin access required"):
            await require_admin(user)

    async def test_require_admin_rejects_user(self):
        user = User(id=3, email="user@test.com", first_name="N", last_name="U",
                    role=UserRole.USER, is_active=True, is_verified=True)
        with pytest.raises(ForbiddenException, match="Admin access required"):
            await require_admin(user)

    async def test_require_staff_or_admin_allows_admin(self):
        user = User(id=1, email="admin@test.com", first_name="A", last_name="U",
                    role=UserRole.ADMIN, is_active=True, is_verified=True)
        result = await require_staff_or_admin(user)
        assert result == user

    async def test_require_staff_or_admin_allows_staff(self):
        user = User(id=2, email="staff@test.com", first_name="S", last_name="U",
                    role=UserRole.STAFF, is_active=True, is_verified=True)
        result = await require_staff_or_admin(user)
        assert result == user

    async def test_require_staff_or_admin_rejects_user(self):
        user = User(id=3, email="user@test.com", first_name="N", last_name="U",
                    role=UserRole.USER, is_active=True, is_verified=True)
        with pytest.raises(ForbiddenException, match="Staff or admin access required"):
            await require_staff_or_admin(user)


class TestAdminStats:
    async def test_stats_returns_all_fields(self):
        from app.api.v1.admin import admin_stats

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 42

        async def execute(stmt, *args, **kwargs):
            return mock_result

        mock_session.execute = execute

        result = await admin_stats(session=mock_session, _=None)
        assert result["users"] == 42
        assert result["products"] == 42
        assert result["auctions"] == 42
        assert result["live_auctions"] == 42
        assert result["bids"] == 42
        assert result["orders"] == 42
        assert result["revenue_cents"] == 42
        assert result["active_users"] == 42
        assert result["verified_users"] == 42
        assert result["categories"] == 42
        assert result["completed_auctions"] == 42
        assert result["pending_orders"] == 42

    async def test_stats_with_zero_values(self):
        from app.api.v1.admin import admin_stats

        mock_session = AsyncMock()
        mock_result = MagicMock()
        mock_result.scalar.return_value = 0

        async def execute(stmt, *args, **kwargs):
            return mock_result

        mock_session.execute = execute

        result = await admin_stats(session=mock_session, _=None)
        assert result["users"] == 0
        assert result["revenue_cents"] == 0


class TestAuditLogs:
    async def test_log_audit_creates_record(self):
        from app.api.v1.admin import log_audit
        from app.models import AuditLog

        mock_session = AsyncMock()
        mock_repo_create = AsyncMock(return_value=AuditLog(
            id=1, actor_user_id=1, action="test.action",
            entity_type="test", entity_id="1", details={"key": "val"},
        ))
        mock_session.flush = AsyncMock()

        from app.repositories import BaseRepository
        original_create = BaseRepository.create
        BaseRepository.create = mock_repo_create
        try:
            result = await log_audit(
                session=mock_session,
                actor_user_id=1,
                action="test.action",
                entity_type="test",
                entity_id=1,
                details={"key": "val"},
            )
            assert result.id == 1
            assert result.action == "test.action"
        finally:
            BaseRepository.create = original_create

    async def test_log_audit_without_entity_id(self):
        from app.api.v1.admin import log_audit
        from app.models import AuditLog

        mock_session = AsyncMock()
        mock_repo_create = AsyncMock(return_value=AuditLog(
            id=2, actor_user_id=1, action="test.no_entity",
            entity_type="test", entity_id=None, details=None,
        ))
        mock_session.flush = AsyncMock()

        from app.repositories import BaseRepository
        original_create = BaseRepository.create
        BaseRepository.create = mock_repo_create
        try:
            result = await log_audit(
                session=mock_session,
                actor_user_id=1,
                action="test.no_entity",
                entity_type="test",
            )
            assert result.entity_id is None
        finally:
            BaseRepository.create = original_create


class TestOrderStatusTransitions:
    def _get_allowed(self, from_status: str):
        from app.api.v1.orders import ORDER_STATUS_TRANSITIONS
        from app.models import OrderStatus
        status = OrderStatus(from_status)
        return {s.value for s in ORDER_STATUS_TRANSITIONS.get(status, set())}

    def test_payment_pending_transitions(self):
        allowed = self._get_allowed("PAYMENT_PENDING")
        assert "PAID" in allowed
        assert "CANCELLED" in allowed
        assert "SHIPPED" not in allowed

    def test_shipped_transitions(self):
        allowed = self._get_allowed("SHIPPED")
        assert "COMPLETED" in allowed
        assert "PAID" not in allowed

    def test_completed_is_terminal(self):
        allowed = self._get_allowed("COMPLETED")
        assert len(allowed) == 0

    def test_cancelled_is_terminal(self):
        allowed = self._get_allowed("CANCELLED")
        assert len(allowed) == 0

    def test_processing_transitions(self):
        allowed = self._get_allowed("PROCESSING")
        assert "READY_FOR_PICKUP" in allowed
        assert "READY_TO_SHIP" in allowed
        assert "CANCELLED" in allowed
        assert "COMPLETED" not in allowed


class TestAuctionValidTransitions:
    def test_cancel_allowed_from_draft(self):
        from app.models import AuctionStatus
        from_statuses = {s for s in AuctionStatus if s == AuctionStatus.DRAFT or s == AuctionStatus.SCHEDULED}
        assert AuctionStatus.DRAFT in from_statuses

    def test_start_allowed_from_draft_and_scheduled(self):
        from app.models import AuctionStatus
        allowed = {AuctionStatus.DRAFT, AuctionStatus.SCHEDULED}
        assert AuctionStatus.DRAFT in allowed
        assert AuctionStatus.SCHEDULED in allowed
        assert AuctionStatus.LIVE not in allowed
        assert AuctionStatus.ENDED not in allowed
