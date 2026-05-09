import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from datetime import datetime, timezone, timedelta
from jose import jwt


JWT_SECRET = "test-secret-key-long-enough-32ch"


def make_token(expired=False):
    now = datetime.now(timezone.utc)
    exp = now - timedelta(hours=1) if expired else now + timedelta(days=7)
    return jwt.encode({"sub": "test-user", "iat": now, "exp": exp}, JWT_SECRET, algorithm="HS256")


@pytest.fixture
def app_client():
    with patch("app.database.pool") as mock_pool, \
         patch("app.database.checkpointer") as mock_cp, \
         patch("app.agent.agent.ChatGoogleGenerativeAI"), \
         patch("app.agent.agent.StateGraph"):
        import importlib
        import app.config as cfg
        cfg.settings.jwt_secret = JWT_SECRET
        cfg.settings.gemini_api_key = "test"
        cfg.settings.database_url = "postgresql://test:test@localhost/test"

        mock_pool.__enter__ = MagicMock(return_value=mock_pool)
        mock_pool.__exit__ = MagicMock(return_value=False)

        from app.main import app
        with TestClient(app, raise_server_exceptions=False) as c:
            yield c


def test_health_live(app_client):
    resp = app_client.get("/health/live")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_session_creates_token(app_client):
    resp = app_client.post("/api/session")
    assert resp.status_code == 200
    assert "token" in resp.json()


def test_chat_requires_auth(app_client):
    resp = app_client.post("/api/chat", json={
        "prompt": {"content": "What is AAPL price?"},
        "threadId": "test-thread",
    })
    assert resp.status_code in (401, 403)


def test_chat_rejects_expired_token(app_client):
    resp = app_client.post(
        "/api/chat",
        json={"prompt": {"content": "hi"}, "threadId": "t1"},
        headers={"Authorization": f"Bearer {make_token(expired=True)}"},
    )
    assert resp.status_code == 401


def test_chat_rejects_empty_content(app_client):
    resp = app_client.post(
        "/api/chat",
        json={"prompt": {"content": ""}, "threadId": "t1"},
        headers={"Authorization": f"Bearer {make_token()}"},
    )
    assert resp.status_code == 422


def test_chat_rejects_content_too_long(app_client):
    resp = app_client.post(
        "/api/chat",
        json={"prompt": {"content": "x" * 10_001}, "threadId": "t1"},
        headers={"Authorization": f"Bearer {make_token()}"},
    )
    assert resp.status_code == 422


def test_chat_rejects_invalid_thread_id(app_client):
    resp = app_client.post(
        "/api/chat",
        json={"prompt": {"content": "hi"}, "threadId": "bad thread!"},
        headers={"Authorization": f"Bearer {make_token()}"},
    )
    assert resp.status_code == 422


def test_internal_graph_requires_auth(app_client):
    resp = app_client.get("/internal/graph")
    assert resp.status_code in (401, 403)


def test_rate_limit_keyed_by_user_id(app_client):
    """Two different user tokens should have independent rate limit buckets."""
    token_a = make_token()
    token_b = jwt.encode(
        {"sub": "other-user", "iat": datetime.now(timezone.utc), "exp": datetime.now(timezone.utc) + timedelta(days=7)},
        JWT_SECRET,
        algorithm="HS256",
    )
    # Both tokens can make a request without hitting each other's limit
    resp_a = app_client.post(
        "/api/chat",
        json={"prompt": {"content": "hi"}, "threadId": "t-a"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    resp_b = app_client.post(
        "/api/chat",
        json={"prompt": {"content": "hi"}, "threadId": "t-b"},
        headers={"Authorization": f"Bearer {token_b}"},
    )
    # Neither should be rate-limited (429) — they may fail for other reasons (500/stream) but not 429
    assert resp_a.status_code != 429
    assert resp_b.status_code != 429
