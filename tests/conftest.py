import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from jose import jwt


def make_token(secret: str = "test-secret-key-long-enough-32ch", days: int = 7) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": "test-user-id", "iat": now, "exp": now + timedelta(days=days)},
        secret,
        algorithm="HS256",
    )


@pytest.fixture
def mock_settings(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("DATABASE_URL", "postgresql://test:test@localhost/test")
    monkeypatch.setenv("JWT_SECRET", "test-secret-key-long-enough-32ch")


@pytest.fixture
def client(mock_settings):
    with patch("app.database.pool"), \
         patch("app.database.checkpointer"), \
         patch("app.agent.agent.agent"):
        from app.main import app
        with TestClient(app, raise_server_exceptions=False) as c:
            yield c


@pytest.fixture
def auth_headers():
    token = make_token()
    return {"Authorization": f"Bearer {token}"}
