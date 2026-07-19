from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_user_id, get_db
from app.schemas import (
    ChangePasswordRequest,
    FirebaseLoginRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
    SendVerificationEmailRequest,
    TokenResponse,
    UserResponse,
    UserUpdateRequest,
    VerifyEmailRequest,
)
from app.services import AuthService

router = APIRouter()


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, session: AsyncSession = Depends(get_db)) -> TokenResponse:
    svc = AuthService(session)
    _, access_token, refresh_token = await svc.register(
        email=body.email,
        password=body.password,
        first_name=body.first_name,
        last_name=body.last_name,
    )
    await session.commit()
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, session: AsyncSession = Depends(get_db)) -> TokenResponse:
    from app.core.redis import clear_login_attempts
    svc = AuthService(session)
    _, access_token, refresh_token = await svc.login(email=body.email, password=body.password)
    await session.commit()
    await clear_login_attempts("global")
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/firebase", response_model=TokenResponse)
async def firebase_login(body: FirebaseLoginRequest, session: AsyncSession = Depends(get_db)) -> TokenResponse:
    from app.core.firebase import verify_firebase_token

    decoded = await verify_firebase_token(body.id_token)
    if decoded is None:
        raise HTTPException(status_code=401, detail="Invalid Firebase token")

    uid = decoded.get("uid", "")
    email = decoded.get("email", "")
    name = decoded.get("name", "")
    picture = decoded.get("picture", "")
    first_name = ""
    last_name = ""
    if name and " " in name:
        parts = name.rsplit(" ", 1)
        first_name = parts[0]
        last_name = parts[1]
    elif name:
        first_name = name

    svc = AuthService(session)
    _, access_token, refresh_token = await svc.firebase_login(
        firebase_uid=uid,
        email=email,
        first_name=first_name,
        last_name=last_name,
        avatar_url=picture or None,
    )
    await session.commit()
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, session: AsyncSession = Depends(get_db)) -> TokenResponse:
    svc = AuthService(session)
    access_token, refresh_token = await svc.refresh(body.refresh_token)
    await session.commit()
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/logout", response_model=MessageResponse)
async def logout(
    body: RefreshRequest,
    session: AsyncSession = Depends(get_db),
    _: int = Depends(get_current_user_id),
) -> MessageResponse:
    svc = AuthService(session)
    try:
        await svc.revoke_refresh_token(body.refresh_token)
        await session.commit()
    except Exception:
        pass
    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=UserResponse)
async def get_me(
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_db),
) -> UserResponse:
    svc = AuthService(session)
    user = await svc.get_user_by_id(user_id)
    return UserResponse.model_validate(user)


@router.patch("/me", response_model=UserResponse)
async def update_me(
    body: UserUpdateRequest,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_db),
) -> UserResponse:
    from app.models import User
    from app.repositories import BaseRepository

    repo = BaseRepository(User, session)
    user = await repo.update(user_id, **body.model_dump(exclude_none=True))
    await session.commit()
    return UserResponse.model_validate(user)


@router.post("/change-password", response_model=MessageResponse)
async def change_password(
    body: ChangePasswordRequest,
    user_id: int = Depends(get_current_user_id),
    session: AsyncSession = Depends(get_db),
) -> MessageResponse:
    from app.core.exceptions import UnauthorizedException
    from app.core.security import hash_password, verify_password
    from app.models import User
    from app.repositories import BaseRepository

    repo = BaseRepository(User, session)
    user = await repo.get(user_id)
    if not verify_password(body.current_password, user.password_hash):
        raise UnauthorizedException("Current password is incorrect")
    await repo.update(user_id, password_hash=hash_password(body.new_password))
    await session.commit()
    return MessageResponse(message="Password changed successfully")


@router.post("/send-verification", response_model=MessageResponse)
async def send_verification(
    body: SendVerificationEmailRequest,
    session: AsyncSession = Depends(get_db),
) -> MessageResponse:
    svc = AuthService(session)
    user = await svc.user_repo.get_by(email=body.email)
    if user is None:
        return MessageResponse(message="If the email exists, a verification link has been sent")
    await svc.send_verification_email(user.id)
    await session.commit()
    return MessageResponse(message="If the email exists, a verification link has been sent")


@router.post("/verify-email", response_model=MessageResponse)
async def verify_email(
    body: VerifyEmailRequest,
    session: AsyncSession = Depends(get_db),
) -> MessageResponse:
    svc = AuthService(session)
    await svc.verify_email(body.token)
    await session.commit()
    return MessageResponse(message="Email verified successfully")


@router.post("/forgot-password", response_model=MessageResponse)
async def forgot_password(
    body: ForgotPasswordRequest,
    session: AsyncSession = Depends(get_db),
) -> MessageResponse:
    svc = AuthService(session)
    await svc.forgot_password(body.email)
    await session.commit()
    return MessageResponse(message="If the email exists, a password reset link has been sent")


@router.post("/reset-password", response_model=MessageResponse)
async def reset_password(
    body: ResetPasswordRequest,
    session: AsyncSession = Depends(get_db),
) -> MessageResponse:
    svc = AuthService(session)
    await svc.reset_password(body.token, body.new_password)
    await session.commit()
    return MessageResponse(message="Password reset successfully")
