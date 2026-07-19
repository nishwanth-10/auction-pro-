from typing import Any

from app.core.config import settings

_firebase_app = None


def get_firebase_app():
    global _firebase_app
    if _firebase_app is not None:
        return _firebase_app
    if not settings.FIREBASE_CREDENTIALS_PATH:
        return None
    import firebase_admin
    from firebase_admin import credentials
    cred = credentials.Certificate(settings.FIREBASE_CREDENTIALS_PATH)
    _firebase_app = firebase_admin.initialize_app(cred, {
        "databaseURL": settings.FIREBASE_DATABASE_URL or "",
    })
    return _firebase_app


async def verify_firebase_token(id_token: str) -> dict[str, Any] | None:
    app = get_firebase_app()
    if app is None:
        return None
    try:
        from firebase_admin import auth
        decoded = auth.verify_id_token(id_token, app=app)
        return decoded
    except Exception:
        return None
