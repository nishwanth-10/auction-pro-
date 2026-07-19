from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.core.exceptions import NotFoundException
from app.models import Product, ProductImage, User, UserRole
from app.services.storage import validate_image


class TestValidateImage:
    async def test_jpeg_detected(self):
        data = b"\xff\xd8\xff" + b"\x00" * 100
        content_type, ext = validate_image(data)
        assert content_type == "image/jpeg"
        assert ext == ".jpg"

    async def test_png_detected(self):
        data = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100
        content_type, ext = validate_image(data)
        assert content_type == "image/png"
        assert ext == ".png"

    async def test_webp_detected(self):
        data = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 100
        content_type, ext = validate_image(data)
        assert content_type == "image/webp"
        assert ext == ".webp"

    async def test_invalid_type_rejected(self):
        with pytest.raises(ValueError, match="Unsupported image type"):
            validate_image(b"not an image")

    async def test_oversized_file_rejected(self):
        data = b"\xff\xd8\xff" + b"\x00" * (6 * 1024 * 1024)
        with pytest.raises(ValueError, match="File too large"):
            validate_image(data)


class MockS3Client:
    def __init__(self):
        self.objects = {}
        self.put_calls = []
        self.delete_calls = []
        self.fail_put = False

    def put_object(self, **kwargs):
        self.put_calls.append(kwargs)
        if self.fail_put:
            raise Exception("S3 put failed")
        self.objects[kwargs["Key"]] = kwargs.get("Body")

    def delete_object(self, **kwargs):
        self.delete_calls.append(kwargs)
        self.objects.pop(kwargs["Key"], None)

    def generate_presigned_url(self, *args, **kwargs):
        return f"https://presigned/{kwargs.get('Params', {}).get('Key', '')}"


class TestStorageService:
    @patch("app.services.storage.settings")
    async def test_upload_s3_success(self, mock_settings):
        mock_settings.s3_access_key_id = "test"
        mock_settings.s3_secret_access_key = "test"
        mock_settings.s3_bucket = "test-bucket"
        mock_settings.s3_region = "us-east-1"
        mock_settings.S3_ENDPOINT_URL = None
        mock_settings.USE_LOCAL_STORAGE = False
        mock_settings.LOCAL_STORAGE_PATH = "uploads"

        mock_client = MockS3Client()
        from app.services.storage import StorageService
        svc = StorageService()
        svc._s3 = mock_client

        data = b"\xff\xd8\xff" + b"\x00" * 100
        storage_key, url, content_type = svc.upload(data, product_id=42)

        assert storage_key.startswith("products/42/")
        assert storage_key.endswith(".jpg")
        assert "test-bucket" in url
        assert content_type == "image/jpeg"
        assert len(mock_client.put_calls) == 1
        assert mock_client.put_calls[0]["Bucket"] == "test-bucket"

    @patch("app.services.storage.settings")
    async def test_delete_s3_success(self, mock_settings):
        mock_settings.s3_access_key_id = "test"
        mock_settings.s3_secret_access_key = "test"
        mock_settings.s3_bucket = "test-bucket"
        mock_settings.s3_region = "us-east-1"
        mock_settings.S3_ENDPOINT_URL = None

        mock_client = MockS3Client()
        mock_client.objects["products/42/test.jpg"] = b"data"
        from app.services.storage import StorageService
        svc = StorageService()
        svc._s3 = mock_client

        svc.delete("products/42/test.jpg")
        assert "products/42/test.jpg" not in mock_client.objects
        assert len(mock_client.delete_calls) == 1

    @patch("app.services.storage.settings")
    async def test_generate_download_url(self, mock_settings):
        mock_settings.s3_access_key_id = "test"
        mock_settings.s3_secret_access_key = "test"
        mock_settings.s3_bucket = "test-bucket"
        mock_settings.s3_region = "us-east-1"
        mock_settings.S3_ENDPOINT_URL = None

        mock_client = MockS3Client()
        from app.services.storage import StorageService
        svc = StorageService()
        svc._s3 = mock_client

        url = svc.generate_download_url("products/42/test.jpg")
        assert url.startswith("https://presigned/")


class TestUploadProductImage:
    async def test_upload_success(self):
        from datetime import datetime, timezone
        mock_session = AsyncMock()
        mock_session.get.return_value = Product(id=1, title="Test", slug="test")

        result_proxy = MagicMock()
        result_proxy.scalars.return_value.first.return_value = None
        mock_session.execute = AsyncMock(return_value=result_proxy)

        mock_image = ProductImage(
            id=1, product_id=1,
            storage_key="products/1/test.jpg",
            url="https://example.com/test.jpg",
            sort_order=0,
            created_at=datetime.now(timezone.utc),
        )

        with patch("app.repositories.BaseRepository.create", AsyncMock(return_value=mock_image)):
            with patch("app.services.storage.storage_service.upload") as mock_upload:
                mock_upload.return_value = ("products/1/test.jpg", "https://example.com/test.jpg", "image/jpeg")
                with patch("app.api.v1.admin.log_audit", AsyncMock()):
                    from fastapi import UploadFile

                    from app.api.v1.products import upload_product_image

                    mock_file = MagicMock(spec=UploadFile)
                    mock_file.filename = "test.jpg"
                    mock_file.read = AsyncMock(return_value=b"\xff\xd8\xff" + b"\x00" * 100)

                    admin = User(id=1, email="a@t.com", first_name="A", last_name="U",
                                 role=UserRole.ADMIN, is_active=True, is_verified=True)

                    result = await upload_product_image(1, mock_file, session=mock_session, admin=admin)

                    assert result.id == 1
                    assert result.url == "https://example.com/test.jpg"
                    assert result.sort_order == 0

    async def test_upload_cleanup_on_db_failure(self):
        mock_session = AsyncMock()
        mock_session.get.return_value = Product(id=1, title="Test", slug="test")

        result_proxy = MagicMock()
        result_proxy.scalars.return_value.first.return_value = None
        mock_session.execute = AsyncMock(return_value=result_proxy)
        mock_session.commit.side_effect = Exception("DB commit failed")

        mock_image = ProductImage(
            id=2, product_id=1,
            storage_key="products/1/cleanup.jpg",
            url="https://example.com/cleanup.jpg",
            sort_order=0,
        )

        with patch("app.repositories.BaseRepository.create", AsyncMock(return_value=mock_image)):
            with patch("app.services.storage.storage_service.upload") as mock_upload:
                mock_upload.return_value = ("products/1/cleanup.jpg", "https://example.com/cleanup.jpg", "image/jpeg")
                with patch("app.services.storage.storage_service.delete") as mock_delete:
                    from fastapi import UploadFile

                    from app.api.v1.products import upload_product_image

                    mock_file = MagicMock(spec=UploadFile)
                    mock_file.filename = "test.jpg"
                    mock_file.read = AsyncMock(return_value=b"\xff\xd8\xff" + b"\x00" * 100)

                    admin = User(id=1, email="a@t.com", first_name="A", last_name="U",
                                 role=UserRole.ADMIN, is_active=True, is_verified=True)

                    with pytest.raises(Exception, match="DB commit failed"):
                        await upload_product_image(1, mock_file, session=mock_session, admin=admin)

                    mock_delete.assert_called_once_with("products/1/cleanup.jpg")


class TestDeleteProductImage:
    async def test_delete_success(self):
        mock_session = AsyncMock()
        mock_image = ProductImage(
            id=1, product_id=1,
            storage_key="products/1/test.jpg",
            url="https://example.com/test.jpg",
            sort_order=0,
        )

        with patch("app.repositories.BaseRepository.get", AsyncMock(return_value=mock_image)):
            with patch("app.repositories.BaseRepository.delete", AsyncMock()):
                with patch("app.services.storage.storage_service.delete") as mock_s3_delete:
                    with patch("app.api.v1.admin.log_audit", AsyncMock()):
                        from app.api.v1.products import delete_product_image

                        admin = User(id=1, email="a@t.com", first_name="A", last_name="U",
                                     role=UserRole.ADMIN, is_active=True, is_verified=True)

                        result = await delete_product_image(1, 1, session=mock_session, admin=admin)
                        assert result.message == "Image deleted"
                        mock_s3_delete.assert_called_once_with("products/1/test.jpg")

    async def test_delete_wrong_product(self):
        mock_session = AsyncMock()
        mock_image = ProductImage(
            id=1, product_id=2,
            storage_key="products/2/test.jpg",
            url="https://example.com/test.jpg",
            sort_order=0,
        )

        with patch("app.repositories.BaseRepository.get", AsyncMock(return_value=mock_image)):
            from app.api.v1.products import delete_product_image

            admin = User(id=1, email="a@t.com", first_name="A", last_name="U",
                         role=UserRole.ADMIN, is_active=True, is_verified=True)

            with pytest.raises(NotFoundException):
                await delete_product_image(1, 1, session=mock_session, admin=admin)

    async def test_delete_missing_image(self):
        mock_session = AsyncMock()

        with patch("app.repositories.BaseRepository.get", AsyncMock(return_value=None)):
            from app.api.v1.products import delete_product_image

            admin = User(id=1, email="a@t.com", first_name="A", last_name="U",
                         role=UserRole.ADMIN, is_active=True, is_verified=True)

            with pytest.raises(NotFoundException):
                await delete_product_image(1, 999, session=mock_session, admin=admin)
