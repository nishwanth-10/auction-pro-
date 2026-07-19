from httpx import AsyncClient


class TestAuthAPI:
    async def test_register_validation(self, async_client: AsyncClient):
        response = await async_client.post("/api/v1/auth/register", json={})
        assert response.status_code == 422

    async def test_register_weak_password(self, async_client: AsyncClient):
        response = await async_client.post(
            "/api/v1/auth/register",
            json={
                "email": "test@example.com",
                "password": "short",
                "first_name": "Test",
                "last_name": "User",
            },
        )
        assert response.status_code == 422

    async def test_login_validation(self, async_client: AsyncClient):
        response = await async_client.post("/api/v1/auth/login", json={})
        assert response.status_code == 422

    async def test_refresh_validation(self, async_client: AsyncClient):
        response = await async_client.post("/api/v1/auth/refresh", json={})
        assert response.status_code == 422

    async def test_refresh_invalid_token(self, async_client: AsyncClient):
        response = await async_client.post(
            "/api/v1/auth/refresh",
            json={"refresh_token": "invalid-token"},
        )
        assert response.status_code == 401

    async def test_verify_email_validation(self, async_client: AsyncClient):
        response = await async_client.post("/api/v1/auth/verify-email", json={})
        assert response.status_code == 422

    async def test_verify_email_invalid_token(self, async_client: AsyncClient):
        response = await async_client.post(
            "/api/v1/auth/verify-email",
            json={"token": "invalid"},
        )
        assert response.status_code == 400

    async def test_forgot_password_validation(self, async_client: AsyncClient):
        response = await async_client.post("/api/v1/auth/forgot-password", json={})
        assert response.status_code == 422

    async def test_forgot_password_nonexistent_email(self, async_client: AsyncClient):
        response = await async_client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "nonexistent@example.com"},
        )
        assert response.status_code == 200

    async def test_reset_password_validation(self, async_client: AsyncClient):
        response = await async_client.post("/api/v1/auth/reset-password", json={})
        assert response.status_code == 422

    async def test_reset_password_invalid_token(self, async_client: AsyncClient):
        response = await async_client.post(
            "/api/v1/auth/reset-password",
            json={"token": "invalid", "new_password": "NewStrongPass1"},
        )
        assert response.status_code == 400

    async def test_change_password_no_auth(self, async_client: AsyncClient):
        response = await async_client.post(
            "/api/v1/auth/change-password",
            json={"current_password": "old", "new_password": "NewStrongPass1"},
        )
        assert response.status_code == 401

    async def test_get_me_no_auth(self, async_client: AsyncClient):
        response = await async_client.get("/api/v1/auth/me")
        assert response.status_code == 401

    async def test_update_me_no_auth(self, async_client: AsyncClient):
        response = await async_client.patch("/api/v1/auth/me", json={"first_name": "New"})
        assert response.status_code == 401

    async def test_firebase_login_validation(self, async_client: AsyncClient):
        response = await async_client.post("/api/v1/auth/firebase", json={})
        assert response.status_code == 422

    async def test_send_verification_validation(self, async_client: AsyncClient):
        response = await async_client.post("/api/v1/auth/send-verification", json={})
        assert response.status_code == 422


class TestHealth:
    async def test_health_live(self, async_client: AsyncClient):
        response = await async_client.get("/health/live")
        assert response.status_code in (200, 404)

    async def test_health_ready(self, async_client: AsyncClient):
        response = await async_client.get("/health/ready")
        assert response.status_code in (200, 404)
