from datetime import UTC, datetime, timedelta
from hashlib import sha256

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, update
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models.user import User
from app.models.user_session import UserSession
from app.routers.auth import SESSION_COOKIE


ORIGIN = "https://demo.example.test"
AUTH = "/api/v1/auth"


@pytest.fixture
def auth_client(monkeypatch):
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add_all(
            [
                User(email="alice@demo.example.test", full_name="Alice (Demo)"),
                User(email="other@demo.example.test", full_name="Other User"),
            ]
        )
        db.commit()

    def override_get_db():
        with Session(engine) as db:
            yield db

    monkeypatch.setattr(settings, "demo_auth_origin", ORIGIN)
    monkeypatch.setattr(settings, "demo_cookie_secure", True)
    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)
    try:
        with TestClient(app, base_url=ORIGIN) as client:
            yield client, engine
    finally:
        engine.dispose()


def login(client, account="alice"):
    return client.post(f"{AUTH}/demo-login", json={"account": account}, headers={"Origin": ORIGIN})


def test_login_identifies_user_and_logout_revokes_token(auth_client):
    client, engine = auth_client
    assert client.get(f"{AUTH}/me").status_code == 401

    response = login(client)
    assert response.status_code == 200
    assert response.json()["full_name"] == "Alice (Demo)"
    assert response.json()["roles"] == ["EMPLOYEE"]
    cookie = response.headers["set-cookie"]
    assert all(flag in cookie for flag in ("HttpOnly", "Secure", "SameSite=lax"))
    token = response.cookies[SESSION_COOKIE]
    with Session(engine) as db:
        assert db.scalar(select(UserSession.token_hash)) == sha256(token.encode()).hexdigest()

    assert client.get(f"{AUTH}/me").json() == response.json()
    logout = client.post(f"{AUTH}/logout", headers={"Origin": ORIGIN})
    assert logout.status_code == 204
    assert client.get(f"{AUTH}/me").status_code == 401
    assert client.get(f"{AUTH}/me", headers={"Cookie": f"{SESSION_COOKIE}={token}"}).status_code == 401


def test_login_cannot_select_an_arbitrary_user(auth_client):
    client, engine = auth_client
    with Session(engine) as db:
        other_id = db.scalar(select(User.id).where(User.email == "other@demo.example.test"))
    assert login(client, "other@demo.example.test").status_code == 401
    assert client.post(
        f"{AUTH}/demo-login",
        json={"account": "alice", "user_id": other_id},
        headers={"Origin": ORIGIN},
    ).status_code == 422


@pytest.mark.parametrize("origin", [None, "null", "https://other.example.test"])
def test_state_changing_routes_require_the_configured_origin(auth_client, origin):
    client, _ = auth_client
    headers = {} if origin is None else {"Origin": origin}
    assert client.post(f"{AUTH}/demo-login", json={"account": "alice"}, headers=headers).status_code == 403
    assert login(client).status_code == 200
    assert client.post(f"{AUTH}/logout", headers=headers).status_code == 403
    assert client.get(f"{AUTH}/me").status_code == 200


def test_expired_session_is_rejected(auth_client):
    client, engine = auth_client
    assert login(client).status_code == 200
    with Session(engine) as db:
        db.execute(update(UserSession).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
        db.commit()

    assert client.get(f"{AUTH}/me").status_code == 401


@pytest.mark.parametrize("changes", [{"is_active": False}, {"is_admin": True}])
def test_account_changes_invalidate_demo_access(auth_client, changes):
    client, engine = auth_client
    assert login(client).status_code == 200
    with Session(engine) as db:
        db.execute(update(User).where(User.email == "alice@demo.example.test").values(**changes))
        db.commit()

    assert client.get(f"{AUTH}/me").status_code == 401
    assert login(client).status_code == 401


def test_login_rotates_the_session_token(auth_client):
    client, _ = auth_client
    old_token = login(client).cookies[SESSION_COOKIE]
    new_token = login(client).cookies[SESSION_COOKIE]
    assert new_token != old_token
    assert client.get(f"{AUTH}/me").status_code == 200
    assert client.get(f"{AUTH}/me", headers={"Cookie": f"{SESSION_COOKIE}={old_token}"}).status_code == 401
