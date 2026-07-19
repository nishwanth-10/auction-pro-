from unittest.mock import AsyncMock, MagicMock

import pytest

from app.core.exceptions import BadRequestException, ConflictException, NotFoundException, UnauthorizedException
from app.models import User
from app.services import AuthService


@pytest.fixture
def auth_service(mock_session: AsyncMock) -> AuthService:
    return AuthService(mock_session)


@pytest.fixture
def sample_user() -> User:
    user = User(
        id=1,
        email="test@example.com",
        password_hash="$argon2id$v=19$m=65536,t=3,p=4$hashed",
        first_name="Test",
        last_name="User",
        is_active=True,
        is_verified=False,
        role="USER",
    )
    return user


class TestRegister:
    async def test_register_success(self, auth_service: AuthService, mock_session: AsyncMock):
        mock_session.execute = AsyncMock()
        mock_session.execute.return_value.scalar_one_or_none = AsyncMock(return_value=None)

        auth_service.user_repo.get_by = AsyncMock(return_value=None)
        auth_service.user_repo.create = AsyncMock(
            return_value=User(
                id=1,
                email="new@example.com",
                first_name="New",
                last_name="User",
            )
        )

        user, access_token, refresh_token = await auth_service.register(
            email="new@example.com",
            password="StrongPass1",
            first_name="New",
            last_name="User",
        )

        assert user.id == 1
        assert user.email == "new@example.com"
        assert access_token is not None
        assert refresh_token is not None

    async def test_register_duplicate_email(self, auth_service: AuthService):
        auth_service.user_repo.get_by = AsyncMock(
            return_value=User(id=1, email="existing@example.com")
        )

        with pytest.raises(ConflictException, match="Email is already registered"):
            await auth_service.register(
                email="existing@example.com",
                password="StrongPass1",
                first_name="Test",
                last_name="User",
            )


class TestLogin:
    async def test_login_success(self, auth_service: AuthService, sample_user: User):
        auth_service.user_repo.get_by = AsyncMock(return_value=sample_user)

        from app.core.security import hash_password

        sample_user.password_hash = hash_password("StrongPass1")

        user, access_token, refresh_token = await auth_service.login(
            email="test@example.com", password="StrongPass1"
        )

        assert user.id == 1
        assert access_token is not None
        assert refresh_token is not None

    async def test_login_invalid_email(self, auth_service: AuthService):
        auth_service.user_repo.get_by = AsyncMock(return_value=None)

        with pytest.raises(UnauthorizedException, match="Invalid email or password"):
            await auth_service.login(email="wrong@example.com", password="StrongPass1")

    async def test_login_inactive_user(self, auth_service: AuthService, sample_user: User):
        sample_user.is_active = False
        auth_service.user_repo.get_by = AsyncMock(return_value=sample_user)

        with pytest.raises(UnauthorizedException, match="Account is deactivated"):
            await auth_service.login(email="test@example.com", password="StrongPass1")

    async def test_login_firebase_user(self, auth_service: AuthService, sample_user: User):
        sample_user.password_hash = None
        auth_service.user_repo.get_by = AsyncMock(return_value=sample_user)

        with pytest.raises(UnauthorizedException, match="Use Google/GitHub sign-in"):
            await auth_service.login(email="test@example.com", password="StrongPass1")

    async def test_login_wrong_password(self, auth_service: AuthService, sample_user: User):
        from app.core.security import hash_password

        sample_user.password_hash = hash_password("CorrectPass1")
        auth_service.user_repo.get_by = AsyncMock(return_value=sample_user)

        with pytest.raises(UnauthorizedException, match="Invalid email or password"):
            await auth_service.login(email="test@example.com", password="WrongPass1")


class TestRefresh:
    async def test_refresh_success(self, auth_service: AuthService, sample_user: User):
        from app.core.security import create_refresh_token

        auth_service.user_repo.get = AsyncMock(return_value=sample_user)
        refresh_token = create_refresh_token(subject="1")

        mock_stored = MagicMock()
        mock_stored.is_revoked = False
        mock_stored.revoked_at = None

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_stored

        auth_service.token_repo.session.execute = AsyncMock(return_value=mock_result)
        auth_service.token_repo.create = AsyncMock()

        new_access, new_refresh = await auth_service.refresh(refresh_token)

        assert new_access is not None
        assert new_refresh is not None
        assert mock_stored.is_revoked is True

    async def test_refresh_invalid_token(self, auth_service: AuthService):
        with pytest.raises(UnauthorizedException, match="Invalid or expired refresh token"):
            await auth_service.refresh("invalid-token")

    async def test_refresh_inactive_user(self, auth_service: AuthService, sample_user: User):
        from app.core.security import create_refresh_token

        sample_user.is_active = False
        auth_service.user_repo.get = AsyncMock(return_value=sample_user)
        refresh_token = create_refresh_token(subject="1")

        with pytest.raises(UnauthorizedException, match="User not found or inactive"):
            await auth_service.refresh(refresh_token)

    async def test_refresh_access_token_rejected(self, auth_service: AuthService):
        from app.core.security import create_access_token

        access_token = create_access_token(subject="1")

        with pytest.raises(UnauthorizedException, match="Invalid or expired refresh token"):
            await auth_service.refresh(access_token)


class TestSendVerificationEmail:
    async def test_send_verified_user(self, auth_service: AuthService, sample_user: User):
        sample_user.is_verified = True
        auth_service.user_repo.get = AsyncMock(return_value=sample_user)

        with pytest.raises(BadRequestException, match="Email is already verified"):
            await auth_service.send_verification_email(1)

    async def test_send_nonexistent_user(self, auth_service: AuthService):
        auth_service.user_repo.get = AsyncMock(return_value=None)

        with pytest.raises(NotFoundException, match="User"):
            await auth_service.send_verification_email(999)


class TestVerifyEmail:
    async def test_verify_success(self, auth_service: AuthService, sample_user: User):
        from app.core.security import create_access_token

        token = "ev_" + create_access_token(subject="1", expires_delta=None)
        auth_service.user_repo.get = AsyncMock(return_value=sample_user)

        user = await auth_service.verify_email(token)

        assert user.is_verified is True

    async def test_verify_invalid_prefix(self, auth_service: AuthService):
        with pytest.raises(BadRequestException, match="Invalid verification token"):
            await auth_service.verify_email("bad_token")

    async def test_verify_already_verified(self, auth_service: AuthService, sample_user: User):
        from app.core.security import create_access_token

        sample_user.is_verified = True
        token = "ev_" + create_access_token(subject="1", expires_delta=None)
        auth_service.user_repo.get = AsyncMock(return_value=sample_user)

        user = await auth_service.verify_email(token)
        assert user.is_verified is True


class TestForgotPassword:
    async def test_forgot_password_nonexistent_email(self, auth_service: AuthService):
        auth_service.user_repo.get_by = AsyncMock(return_value=None)

        result = await auth_service.forgot_password(email="nonexistent@example.com")
        assert result is None

    async def test_forgot_password_existing_email(self, auth_service: AuthService, sample_user: User):
        auth_service.user_repo.get_by = AsyncMock(return_value=sample_user)

        result = await auth_service.forgot_password(email="test@example.com")
        assert result is None


class TestResetPassword:
    async def test_reset_success(self, auth_service: AuthService, sample_user: User):
        from app.core.security import create_access_token

        token = "pr_" + create_access_token(subject="1", expires_delta=None)
        auth_service.user_repo.get = AsyncMock(return_value=sample_user)

        user = await auth_service.reset_password(token, "NewStrongPass1")

        from app.core.security import verify_password

        assert verify_password("NewStrongPass1", user.password_hash)

    async def test_reset_invalid_prefix(self, auth_service: AuthService):
        with pytest.raises(BadRequestException, match="Invalid reset token"):
            await auth_service.reset_password("bad_token", "NewStrongPass1")

    async def test_reset_nonexistent_user(self, auth_service: AuthService):
        from app.core.security import create_access_token

        token = "pr_" + create_access_token(subject="999", expires_delta=None)
        auth_service.user_repo.get = AsyncMock(return_value=None)

        with pytest.raises(NotFoundException, match="User"):
            await auth_service.reset_password(token, "NewStrongPass1")


class TestFirebaseLogin:
    async def test_firebase_login_new_user(self, auth_service: AuthService, mock_session: AsyncMock):
        auth_service.user_repo.get_by = AsyncMock(side_effect=[None, None])
        auth_service.user_repo.create = AsyncMock(
            return_value=User(
                id=2,
                email="firebase@example.com",
                firebase_uid="fb123",
                first_name="Fire",
                last_name="User",
                is_verified=True,
            )
        )

        user, access_token, refresh_token = await auth_service.firebase_login(
            firebase_uid="fb123",
            email="firebase@example.com",
            first_name="Fire",
            last_name="User",
        )

        assert user.id == 2
        assert user.is_verified is True
        assert access_token is not None
        assert refresh_token is not None

    async def test_firebase_login_existing_user(self, auth_service: AuthService, sample_user: User):
        sample_user.firebase_uid = "fb123"
        sample_user.is_verified = False
        auth_service.user_repo.get_by = AsyncMock(return_value=sample_user)

        user, access_token, refresh_token = await auth_service.firebase_login(
            firebase_uid="fb123",
            email="test@example.com",
            first_name="Test",
            last_name="User",
        )

        assert user.is_verified is True
        assert access_token is not None
        assert refresh_token is not None
