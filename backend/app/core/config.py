from typing import Optional

from pydantic import model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "Auction Platform"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/auction_platform"
    DATABASE_SYNC_URL: Optional[str] = None

    SECRET_KEY: str = "change-me-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    ALGORITHM: str = "HS256"

    @model_validator(mode="after")
    def _validate_secret_key(self) -> "Settings":
        if not self.DEBUG and self.SECRET_KEY == "change-me-in-production":
            raise ValueError(
                "SECRET_KEY is still the default insecure value. "
                "Set a strong random SECRET_KEY in your .env file."
            )
        if not self.DEBUG and len(self.SECRET_KEY) < 32:
            raise ValueError(
                f"SECRET_KEY must be at least 32 characters in production "
                f"(got {len(self.SECRET_KEY)})"
            )
        return self

    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # S3 / storage — supports both AWS_* and S3_* env var names
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "us-east-1"
    AWS_S3_BUCKET: Optional[str] = None
    S3_ENDPOINT_URL: Optional[str] = None
    USE_LOCAL_STORAGE: bool = True
    LOCAL_STORAGE_PATH: str = "uploads"

    @property
    def s3_access_key_id(self) -> Optional[str]:
        return self.AWS_ACCESS_KEY_ID

    @property
    def s3_secret_access_key(self) -> Optional[str]:
        return self.AWS_SECRET_ACCESS_KEY

    @property
    def s3_region(self) -> str:
        return self.AWS_REGION

    @property
    def s3_bucket(self) -> Optional[str]:
        return self.AWS_S3_BUCKET

    STRIPE_SECRET_KEY: Optional[str] = None
    STRIPE_WEBHOOK_SECRET: Optional[str] = None

    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAIL_FROM: Optional[str] = None

    FRONTEND_URL: str = "http://localhost:3000"

    RATE_LIMIT_PER_MINUTE: int = 60

    FIREBASE_CREDENTIALS_PATH: Optional[str] = None
    FIREBASE_DATABASE_URL: Optional[str] = None

    REDIS_URL: str = "redis://redis:6379/0"
    SENTRY_DSN: Optional[str] = None
    SENTRY_ENVIRONMENT: str = "production"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "case_sensitive": True}


settings = Settings()
