
import pytest

from app.services.auth_service import (
    authenticate_user,
    create_access_token,
    create_refresh_token,
    hash_password,
    register_user,
    verify_password,
)
from app.tests.test_unit.conftest import mock_result


class TestAuthService:
    def test_hash_and_verify_password(self):
        hashed = hash_password("my_password")
        assert hashed != "my_password"
        assert verify_password("my_password", hashed)
        assert not verify_password("wrong_password", hashed)

    def test_create_access_token(self):
        token, jti = create_access_token("user-id-123")
        assert token
        assert jti
        assert len(token.split(".")) == 3

    def test_create_refresh_token(self):
        token, jti = create_refresh_token("user-id-123")
        assert token
        assert jti
        assert len(token.split(".")) == 3

    async def test_register_user_success(self, mock_db):
        from app.models.user import User
        mock_db.execute.return_value = mock_result(None)
        user = await register_user(mock_db, "testuser", "test@test.com", "password123", "Test User")
        assert isinstance(user, User)
        assert user.username == "testuser"
        assert verify_password("password123", user.hashed_password)

    async def test_register_duplicate_raises(self, mock_db):
        from app.models.user import User
        existing = User(username="dup", email="dup@test.com", hashed_password="hash", full_name="Dup")
        mock_db.execute.return_value = mock_result(existing)
        with pytest.raises(ValueError, match="Username or email already exists"):
            await register_user(mock_db, "dup", "dup@test.com", "pass", "Dup")

    async def test_authenticate_user_success(self, mock_db):
        from app.models.user import User
        hashed = hash_password("secret123")
        user = User(username="authuser", email="auth@test.com", hashed_password=hashed, full_name="Auth")
        mock_db.execute.return_value = mock_result(user)
        result = await authenticate_user(mock_db, "auth@test.com", "secret123")
        assert result.username == "authuser"

    async def test_authenticate_user_wrong_password(self, mock_db):
        from app.models.user import User
        hashed = hash_password("realpass")
        user = User(username="u", email="u@t.com", hashed_password=hashed, full_name="U")
        mock_db.execute.return_value = mock_result(user)
        with pytest.raises(ValueError, match="Invalid email or password"):
            await authenticate_user(mock_db, "u@t.com", "wrongpass")

    async def test_authenticate_user_not_found(self, mock_db):
        mock_db.execute.return_value = mock_result(None)
        with pytest.raises(ValueError, match="Invalid email or password"):
            await authenticate_user(mock_db, "nobody@test.com", "pass")
