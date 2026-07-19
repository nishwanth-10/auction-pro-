import uuid
from pathlib import Path
from typing import Optional

from app.core.config import settings

ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
}
MAX_FILE_SIZE = 5 * 1024 * 1024


def validate_image(data: bytes) -> tuple[str, str]:
    content_type: Optional[str] = None
    if data.startswith(b"\xff\xd8\xff"):
        content_type = "image/jpeg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        content_type = "image/png"
    elif data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        content_type = "image/webp"

    if content_type is None:
        raise ValueError("Unsupported image type. Allowed: JPEG, PNG, WebP")
    if len(data) > MAX_FILE_SIZE:
        raise ValueError(f"File too large. Maximum is {MAX_FILE_SIZE // (1024 * 1024)} MB")

    ext = ALLOWED_CONTENT_TYPES[content_type]
    return content_type, ext


class StorageService:
    def __init__(self):
        self._s3 = None

    @property
    def _client(self):
        if self._s3 is not None:
            return self._s3
        import boto3

        kwargs = {
            "aws_access_key_id": settings.s3_access_key_id,
            "aws_secret_access_key": settings.s3_secret_access_key,
            "region_name": settings.s3_region,
        }
        if settings.S3_ENDPOINT_URL:
            kwargs["endpoint_url"] = settings.S3_ENDPOINT_URL
        self._s3 = boto3.client("s3", **kwargs)
        return self._s3

    def _use_s3(self) -> bool:
        return bool(settings.s3_access_key_id and settings.s3_secret_access_key and settings.s3_bucket)

    def _local_path(self, storage_key: str) -> Path:
        return Path(settings.LOCAL_STORAGE_PATH) / storage_key

    def _public_url(self, storage_key: str) -> str:
        if self._use_s3() and settings.s3_bucket:
            return f"https://{settings.s3_bucket}.s3.{settings.s3_region}.amazonaws.com/{storage_key}"
        return f"/uploads/{storage_key}"

    def upload(self, data: bytes, product_id: int) -> tuple[str, str, str]:
        content_type, ext = validate_image(data)
        storage_key = f"products/{product_id}/{uuid.uuid4().hex}{ext}"

        if self._use_s3():
            bucket = settings.s3_bucket
            self._client.put_object(
                Bucket=bucket,
                Key=storage_key,
                Body=data,
                ContentType=content_type,
            )
        else:
            local = self._local_path(storage_key)
            local.parent.mkdir(parents=True, exist_ok=True)
            local.write_bytes(data)

        url = self._public_url(storage_key)
        return storage_key, url, content_type

    def delete(self, storage_key: str) -> None:
        if self._use_s3():
            try:
                bucket = settings.s3_bucket
                self._client.delete_object(Bucket=bucket, Key=storage_key)
            except self._client.exceptions.NoSuchKey:
                pass
        else:
            local = self._local_path(storage_key)
            if local.exists():
                local.unlink()

    def generate_download_url(self, storage_key: str, expires_in: int = 3600) -> str:
        if self._use_s3():
            return self._client.generate_presigned_url(
                "get_object",
                Params={"Bucket": settings.s3_bucket, "Key": storage_key},
                ExpiresIn=expires_in,
            )
        return self._public_url(storage_key)

    def generate_upload_url(self, storage_key: str, content_type: str, expires_in: int = 3600) -> str:
        if self._use_s3():
            return self._client.generate_presigned_url(
                "put_object",
                Params={"Bucket": settings.s3_bucket, "Key": storage_key, "ContentType": content_type},
                ExpiresIn=expires_in,
            )
        return ""


storage_service = StorageService()
