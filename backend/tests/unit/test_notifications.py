from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models import Notification


class TestNotificationService:
    @patch("app.services.notification.settings")
    @patch("app.services.notification.send_email")
    async def test_create_notification_db_only(self, mock_send, mock_settings):
        from app.services.notification import create_notification

        mock_session = AsyncMock()
        mock_settings.FRONTEND_URL = "http://localhost:3000"

        expected_notification = Notification(
            id=1, user_id=1, type="test", title="Test", message="Hello", is_read=False,
            created_at=datetime.now(timezone.utc),
        )

        with patch("app.repositories.BaseRepository.create", AsyncMock(return_value=expected_notification)):
            result = await create_notification(
                session=mock_session,
                user_id=1,
                type="test",
                title="Test",
                message="Hello",
            )

        assert result.id == 1
        assert result.type == "test"
        assert result.title == "Test"
        assert result.message == "Hello"
        mock_session.flush.assert_called_once()
        mock_send.assert_not_called()

    @patch("app.services.notification.settings")
    @patch("app.services.notification.send_email")
    async def test_create_notification_with_email(self, mock_send, mock_settings):
        from app.services.notification import create_notification

        mock_session = AsyncMock()
        mock_settings.FRONTEND_URL = "http://localhost:3000"

        expected_notification = Notification(
            id=2, user_id=1, type="outbid", title="Outbid!", message="You've been outbid",
            is_read=False, created_at=datetime.now(timezone.utc),
        )

        with patch("app.repositories.BaseRepository.create", AsyncMock(return_value=expected_notification)):
            result = await create_notification(
                session=mock_session,
                user_id=1,
                type="outbid",
                title="Outbid!",
                message="You've been outbid",
                email_to="user@test.com",
                email_subject="Outbid!",
                email_html="<html>outbid</html>",
            )

        assert result.type == "outbid"
        mock_send.assert_called_once_with(
            to="user@test.com",
            subject="Outbid!",
            html_body="<html>outbid</html>",
        )

    @patch("app.services.notification.settings")
    @patch("app.services.notification.send_email")
    async def test_notify_outbid(self, mock_send, mock_settings):
        from app.services.notification import notify_outbid

        mock_session = AsyncMock()
        mock_settings.FRONTEND_URL = "http://localhost:3000"

        expected = Notification(id=1, user_id=1, type="outbid", title="You've been outbid!",
                                message="", is_read=False, created_at=datetime.now(timezone.utc))

        with patch("app.services.notification.create_notification", AsyncMock(return_value=expected)) as mock_create:
            result = await notify_outbid(
                session=mock_session,
                user_id=1, email="u@t.com", auction_id=1,
                auction_title="Test Auction", new_amount=2000, user_name="User",
            )

        assert result.type == "outbid"
        mock_create.assert_awaited_once()

    @patch("app.services.notification.settings")
    @patch("app.services.notification.send_email")
    async def test_notify_auction_won(self, mock_send, mock_settings):
        from app.services.notification import notify_auction_won

        mock_session = AsyncMock()
        mock_settings.FRONTEND_URL = "http://localhost:3000"

        expected = Notification(id=1, user_id=1, type="auction_won", title="You won the auction!",
                                message="", is_read=False, created_at=datetime.now(timezone.utc))

        with patch("app.services.notification.create_notification", AsyncMock(return_value=expected)) as mock_create:
            result = await notify_auction_won(
                session=mock_session,
                user_id=1, email="u@t.com", auction_id=1,
                auction_title="Test", amount=5000, user_name="User",
            )

        assert result.type == "auction_won"
        mock_create.assert_awaited_once()

    @patch("app.services.notification.settings")
    @patch("app.services.notification.send_email")
    async def test_notify_payment_received(self, mock_send, mock_settings):
        from app.services.notification import notify_payment_received

        mock_session = AsyncMock()
        mock_settings.FRONTEND_URL = "http://localhost:3000"

        expected = Notification(id=1, user_id=1, type="payment_received", title="Payment received",
                                message="", is_read=False, created_at=datetime.now(timezone.utc))

        with patch("app.services.notification.create_notification", AsyncMock(return_value=expected)) as mock_create:
            result = await notify_payment_received(
                session=mock_session,
                user_id=1, email="u@t.com", order_id=1, amount=5000, user_name="User",
            )

        assert result.type == "payment_received"
        mock_create.assert_awaited_once()

    @patch("app.services.notification.settings")
    @patch("app.services.notification.send_email")
    async def test_notify_shipping_update(self, mock_send, mock_settings):
        from app.services.notification import notify_shipping_update

        mock_session = AsyncMock()
        mock_settings.FRONTEND_URL = "http://localhost:3000"

        expected = Notification(id=1, user_id=1, type="shipping_update", title="Shipping update",
                                message="", is_read=False, created_at=datetime.now(timezone.utc))

        with patch("app.services.notification.create_notification", AsyncMock(return_value=expected)) as mock_create:
            result = await notify_shipping_update(
                session=mock_session,
                user_id=1, email="u@t.com", order_id=1, status="SHIPPED",
                tracking="TRACK123", user_name="User",
            )

        assert result.type == "shipping_update"
        mock_create.assert_awaited_once()

    @patch("app.services.notification.settings")
    @patch("app.services.notification.send_email")
    async def test_notify_pickup_ready(self, mock_send, mock_settings):
        from app.services.notification import notify_pickup_ready

        mock_session = AsyncMock()
        mock_settings.FRONTEND_URL = "http://localhost:3000"

        expected = Notification(id=1, user_id=1, type="pickup_ready", title="Ready for pickup!",
                                message="", is_read=False, created_at=datetime.now(timezone.utc))

        with patch("app.services.notification.create_notification", AsyncMock(return_value=expected)) as mock_create:
            result = await notify_pickup_ready(
                session=mock_session,
                user_id=1, email="u@t.com", order_id=1,
                location_name="Warehouse", user_name="User",
            )

        assert result.type == "pickup_ready"
        mock_create.assert_awaited_once()
