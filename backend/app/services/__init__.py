import hashlib
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import BadRequestException, ConflictException, NotFoundException, UnauthorizedException
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models import RefreshToken, User
from app.repositories import BaseRepository
from app.services.email import render_reset_password_template, render_verify_email_template, send_email


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


class AuthService:
    def __init__(self, session: AsyncSession):
        self.user_repo = BaseRepository(User, session)
        self.token_repo = BaseRepository(RefreshToken, session)

    async def register(
        self, email: str, password: str, first_name: str, last_name: str
    ) -> tuple[User, str, str]:
        existing = await self.user_repo.get_by(email=email)
        if existing:
            raise ConflictException("Email is already registered")

        user = await self.user_repo.create(
            email=email,
            password_hash=hash_password(password),
            first_name=first_name,
            last_name=last_name,
        )
        access_token = create_access_token(subject=str(user.id))
        refresh_token = create_refresh_token(subject=str(user.id))
        await self._store_refresh_token(user.id, refresh_token)
        return user, access_token, refresh_token

    async def login(self, email: str, password: str) -> tuple[User, str, str]:
        user = await self.user_repo.get_by(email=email)
        if user is None:
            raise UnauthorizedException("Invalid email or password")
        if not user.is_active:
            raise UnauthorizedException("Account is deactivated")
        if user.password_hash is None:
            raise UnauthorizedException("Use Google/GitHub sign-in")
        if not verify_password(password, user.password_hash):
            raise UnauthorizedException("Invalid email or password")

        access_token = create_access_token(subject=str(user.id))
        refresh_token = create_refresh_token(subject=str(user.id))
        await self._store_refresh_token(user.id, refresh_token)
        return user, access_token, refresh_token

    async def refresh(self, refresh_token: str) -> tuple[str, str]:
        try:
            payload = decode_token(refresh_token)
            if payload.get("type") != "refresh":
                raise UnauthorizedException("Invalid token type")
            user_id = int(payload["sub"])
        except Exception:
            raise UnauthorizedException("Invalid or expired refresh token")

        user = await self.user_repo.get(user_id)
        if user is None or not user.is_active:
            raise UnauthorizedException("User not found or inactive")

        # Validate token hash exists and not revoked
        token_hash = _hash_token(refresh_token)
        stmt = select(RefreshToken).where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.user_id == user_id,
            RefreshToken.is_revoked == False,  # noqa: E712
        )
        result = await self.token_repo.session.execute(stmt)
        stored = result.scalar_one_or_none()
        if stored is None:
            # Token reuse detected — revoke all tokens for this user
            await self._revoke_all_user_tokens(user_id)
            raise UnauthorizedException("Token has been revoked")

        # Rotate: revoke old, issue new
        stored.is_revoked = True
        stored.revoked_at = datetime.now(timezone.utc)

        new_access = create_access_token(subject=str(user.id))
        new_refresh = create_refresh_token(subject=str(user.id))
        await self._store_refresh_token(user_id, new_refresh)
        return new_access, new_refresh

    async def revoke_refresh_token(self, refresh_token: str) -> None:
        token_hash = _hash_token(refresh_token)
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        result = await self.token_repo.session.execute(stmt)
        stored = result.scalar_one_or_none()
        if stored:
            stored.is_revoked = True
            stored.revoked_at = datetime.now(timezone.utc)

    async def revoke_all_user_tokens(self, user_id: int) -> None:
        await self._revoke_all_user_tokens(user_id)

    async def _store_refresh_token(self, user_id: int, token: str) -> None:
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        await self.token_repo.create(
            user_id=user_id,
            token_hash=_hash_token(token),
            expires_at=expires_at,
        )

    async def _revoke_all_user_tokens(self, user_id: int) -> None:
        stmt = select(RefreshToken).where(
            RefreshToken.user_id == user_id,
            RefreshToken.is_revoked == False,  # noqa: E712
        )
        result = await self.token_repo.session.execute(stmt)
        now = datetime.now(timezone.utc)
        for t in result.scalars().all():
            t.is_revoked = True
            t.revoked_at = now

    async def get_user_by_id(self, user_id: int) -> User | None:
        return await self.user_repo.get(user_id)

    async def firebase_login(
        self, firebase_uid: str, email: str, first_name: str, last_name: str, avatar_url: str | None = None
    ) -> tuple[User, str, str]:
        user = await self.user_repo.get_by(firebase_uid=firebase_uid)
        if user is None:
            existing = await self.user_repo.get_by(email=email)
            if existing:
                existing.firebase_uid = firebase_uid
                if avatar_url:
                    existing.avatar_url = avatar_url
                user = existing
            else:
                user = await self.user_repo.create(
                    email=email,
                    firebase_uid=firebase_uid,
                    first_name=first_name or email.split("@")[0],
                    last_name=last_name or "",
                    avatar_url=avatar_url,
                    is_verified=True,
                    password_hash=None,
                )
        else:
            if avatar_url:
                user.avatar_url = avatar_url
            if not user.is_verified:
                user.is_verified = True

        access_token = create_access_token(subject=str(user.id))
        refresh_token = create_refresh_token(subject=str(user.id))
        await self._store_refresh_token(user.id, refresh_token)
        return user, access_token, refresh_token

    async def send_verification_email(self, user_id: int) -> str:
        user = await self.user_repo.get(user_id)
        if user is None:
            raise NotFoundException("User", user_id)
        if user.is_verified:
            raise BadRequestException("Email is already verified")

        token = create_access_token(
            subject=str(user.id),
            expires_delta=timedelta(hours=24),
        )
        token = f"ev_{token}"

        verify_url = f"{settings.FRONTEND_URL}/auth/verify-email?token={token}"
        send_email(
            to=user.email,
            subject="Verify your email address",
            html_body=render_verify_email_template(verify_url),
            text_body=f"Verify your email: {verify_url}",
        )
        return token

    async def verify_email(self, token: str) -> User:
        if not token.startswith("ev_"):
            raise BadRequestException("Invalid verification token")
        raw = token[3:]
        try:
            payload = decode_token(raw)
            if payload.get("type") != "access":
                raise BadRequestException("Invalid verification token")
            user_id = int(payload["sub"])
        except Exception:
            raise BadRequestException("Invalid or expired verification token")

        user = await self.user_repo.get(user_id)
        if user is None:
            raise NotFoundException("User", user_id)
        if user.is_verified:
            return user

        user.is_verified = True
        return user

    async def forgot_password(self, email: str) -> None:
        user = await self.user_repo.get_by(email=email)
        if user is None:
            return

        token = create_access_token(
            subject=str(user.id),
            expires_delta=timedelta(hours=1),
        )
        token = f"pr_{token}"

        reset_url = f"{settings.FRONTEND_URL}/auth/reset-password?token={token}"
        send_email(
            to=user.email,
            subject="Reset your password",
            html_body=render_reset_password_template(reset_url),
            text_body=f"Reset your password: {reset_url}",
        )

    async def reset_password(self, token: str, new_password: str) -> User:
        if not token.startswith("pr_"):
            raise BadRequestException("Invalid reset token")
        raw = token[3:]
        try:
            payload = decode_token(raw)
            if payload.get("type") != "access":
                raise BadRequestException("Invalid reset token")
            user_id = int(payload["sub"])
        except Exception:
            raise BadRequestException("Invalid or expired reset token")

        user = await self.user_repo.get(user_id)
        if user is None:
            raise NotFoundException("User", user_id)

        user.password_hash = hash_password(new_password)
        return user
