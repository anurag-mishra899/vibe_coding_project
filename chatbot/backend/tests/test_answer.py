import json
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.config import get_settings
from app.llm import AzureOpenAILLM, LLMNotConfiguredError
from app.database import init_db, reset_engine, session_context
from app.services.chat import ChatService
from app.services.auth import create_user, get_user_by_username


def _make_client() -> TestClient:
    get_settings.cache_clear()
    return TestClient(create_app())


def test_llm_answer_success(monkeypatch):
    _setup_db(monkeypatch)
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "key")
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://example.openai.azure.com/")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "deployment")
    monkeypatch.setenv("AZURE_OPENAI_API_VERSION", "2024-02-01")

    monkeypatch.setattr(
        AzureOpenAILLM,
        "generate_response",
        lambda self, question: "Finance response",
    )

    username = "demo"
    password = "secret123"
    _ensure_user(username, password)

    client = _make_client()
    token = _login(client, username, password)
    headers = {"Authorization": f"Bearer {token}"}

    session_resp = client.post("/sessions", json={"title": "Test Chat"}, headers=headers)
    assert session_resp.status_code == 201
    session_id = session_resp.json()["id"]

    response = client.post(
        f"/sessions/{session_id}/messages",
        json={"question": "How do I build a budget?"},
        headers=headers,
    )
    assert response.status_code == 200
    events = [
        json.loads(line.decode() if isinstance(line, bytes) else line)
        for line in response.iter_lines()
        if line
    ]
    assert events[0]["type"] == "status"
    token_events = [event for event in events if event["type"] == "token"]
    assert any("Finance response" in event["value"] for event in token_events)
    complete_event = next(event for event in events if event["type"] == "complete")
    assert (
        complete_event["message"]["content"] == "Finance response"
    )

    history = client.get(f"/sessions/{session_id}/messages", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 2


def test_llm_missing_credentials_returns_fallback(monkeypatch):
    _setup_db(monkeypatch)
    monkeypatch.delenv("AZURE_OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_ENDPOINT", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_DEPLOYMENT", raising=False)
    username = "demo"
    password = "secret123"
    _ensure_user(username, password)

    client = _make_client()
    token = _login(client, username, password)
    headers = {"Authorization": f"Bearer {token}"}
    session_resp = client.post("/sessions", json={}, headers=headers)
    session_id = session_resp.json()["id"]

    response = client.post(
        f"/sessions/{session_id}/messages",
        json={"question": "How do I save money?"},
        headers=headers,
    )
    assert response.status_code == 200
    events = [
        json.loads(line.decode() if isinstance(line, bytes) else line)
        for line in response.iter_lines()
        if line
    ]
    complete_event = next(event for event in events if event["type"] == "complete")
    assert "try again later" in complete_event["message"]["content"].lower()


def test_chat_service_raises_without_credentials(monkeypatch):
    monkeypatch.delenv("AZURE_OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_ENDPOINT", raising=False)
    monkeypatch.delenv("AZURE_OPENAI_DEPLOYMENT", raising=False)
    get_settings.cache_clear()

    service = ChatService()
    with pytest.raises(LLMNotConfiguredError):
        service.answer("Test")


def test_sessions_require_auth(monkeypatch):
    _setup_db(monkeypatch)
    client = _make_client()
    response = client.get("/sessions")
    assert response.status_code == 401


def _setup_db(monkeypatch) -> None:
    db_url = f"sqlite:///./test_{uuid4().hex}.db"
    monkeypatch.setenv("DATABASE_URL", db_url)
    reset_engine()
    get_settings.cache_clear()
    init_db()


def _ensure_user(username: str, password: str) -> None:
    with session_context() as session:
        existing = get_user_by_username(session, username)
        if existing:
            existing.password_hash = password
            session.add(existing)
            session.commit()
        else:
            create_user(session, username=username, password=password)


def _login(client: TestClient, username: str, password: str) -> str:
    response = client.post(
        "/auth/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200
    return response.json()["token"]["access_token"]


def test_login_flow(monkeypatch):
    _setup_db(monkeypatch)
    username = "demo"
    password = "secret123"
    _ensure_user(username, password)

    client = _make_client()

    token = _login(client, username, password)
    assert token
    headers = {"Authorization": f"Bearer {token}"}
    profile_resp = client.get("/users/me", headers=headers)
    assert profile_resp.status_code == 200

    patch_resp = client.patch(
        "/users/me",
        json={"full_name": "Demo User"},
        headers=headers,
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["full_name"] == "Demo User"

    logout_resp = client.post("/auth/logout", headers=headers)
    assert logout_resp.status_code == 204


def test_login_fails_with_bad_credentials(monkeypatch):
    _setup_db(monkeypatch)
    username = "demo"
    password = "secret123"
    _ensure_user(username, password)

    client = _make_client()
    response = client.post("/auth/login", json={"username": username, "password": "wrong"})
    assert response.status_code == 401


def test_signup_creates_user(monkeypatch):
    _setup_db(monkeypatch)
    client = _make_client()

    payload = {
        "username": "newuser",
        "password": "Pa55word!",
        "full_name": "New User",
        "email": "new.user@example.com",
    }
    response = client.post("/auth/signup", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["username"] == payload["username"]

    login_response = client.post(
        "/auth/login", json={"username": payload["username"], "password": payload["password"]}
    )
    assert login_response.status_code == 200
