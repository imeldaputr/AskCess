from datetime import UTC, datetime, time, timedelta
from hashlib import sha256
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select, update
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.models.access_request import AccessRequest
from app.models.interpretation import Interpretation
from app.models.resource import Resource
from app.models.resource_permission import ResourcePermission
from app.models.user import User
from app.models.user_session import UserSession
from app.routers.auth import SESSION_COOKIE


ORIGIN = "https://demo.example.test"
AUTH = "/api/v1/auth"
INTERPRET = "/api/v1/requests/interpret"
CONFIRM = "/api/v1/requests"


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


def test_interpretation_saves_catalog_ids_and_session_owner(auth_client):
    client, engine = auth_client
    with Session(engine) as db:
        resource = Resource(name="Support Dashboard", description="Synthetic resource")
        db.add(resource)
        db.flush()
        permission = ResourcePermission(
            resource_id=resource.id, name="Read", description="Read only", risk_level="LOW"
        )
        db.add(permission)
        db.flush()
        resource_id, permission_id = resource.id, permission.id
        db.commit()
    login_response = login(client)
    assert login_response.status_code == 200
    requester_id = login_response.json()["id"]
    expires_on = (datetime.now(UTC).date() + timedelta(days=7)).isoformat()

    response = client.post(
        INTERPRET,
        json={"text": f"I need read access to Support Dashboard for testing until {expires_on}"},
        headers={"Origin": ORIGIN},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "proposal"
    assert data["resource"] == {"id": resource_id, "name": "Support Dashboard"}
    assert data["permission"] == {"id": str(permission_id), "name": "Read"}
    assert data["requested_expires_at"] == expires_on
    with Session(engine) as db:
        proposal = db.get(Interpretation, UUID(data["interpretation_id"]))
        assert proposal is not None
        assert proposal.requester_id == requester_id
        assert proposal.resource_id == resource_id
        assert proposal.permission_id == permission_id
        assert proposal.purpose == "testing"
        assert proposal.provider == "mock"
        assert proposal.prompt_version == "sentence-template-v1"
        assert proposal.requested_expires_on.isoformat() == expires_on
        assert proposal.confirmation_expires_at - proposal.created_at == timedelta(minutes=15)
        assert datetime.fromisoformat(data["confirmation_expires_at"]) == (
            proposal.confirmation_expires_at.replace(tzinfo=UTC)
        )


def test_anonymous_or_untrusted_origin_cannot_save_interpretations(auth_client):
    client, engine = auth_client
    body = {"text": "I need access"}
    assert client.post(INTERPRET, json=body, headers={"Origin": ORIGIN}).status_code == 401
    assert login(client).status_code == 200
    assert client.post(INTERPRET, json=body).status_code == 403
    with Session(engine) as db:
        assert db.scalar(select(Interpretation.id)) is None


def test_clarification_and_client_supplied_requester_do_not_write(auth_client):
    client, engine = auth_client
    assert login(client).status_code == 200
    headers = {"Origin": ORIGIN}
    body = {"text": "I need access"}

    response = client.post(INTERPRET, json=body, headers=headers)
    assert response.status_code == 200
    assert response.json()["status"] == "clarification"
    assert "interpretation_id" not in response.json()
    assert client.post(INTERPRET, json={**body, "requester_id": 999}, headers=headers).status_code == 422
    with Session(engine) as db:
        assert db.scalar(select(Interpretation.id)) is None


@pytest.fixture
def confirmable_proposal(auth_client):
    client, engine = auth_client
    with Session(engine) as db:
        resource = Resource(name="Support Dashboard", description="Synthetic resource")
        db.add(resource)
        db.flush()
        db.add(
            ResourcePermission(
                resource_id=resource.id, name="Read", description="Read only", risk_level="LOW"
            )
        )
        db.commit()
    login_response = login(client)
    assert login_response.status_code == 200
    requester_id = login_response.json()["id"]
    expires_on = datetime.now(settings.business_timezone).date() + timedelta(days=7)
    response = client.post(
        INTERPRET,
        json={"text": f"I need read access to Support Dashboard for testing until {expires_on}"},
        headers={"Origin": ORIGIN},
    )
    assert response.status_code == 200
    proposal = response.json()
    return {
        "interpretation_id": proposal["interpretation_id"],
        "resource_id": proposal["resource"]["id"],
        "permission_id": proposal["permission"]["id"],
        "purpose": proposal["purpose"],
        "requested_expires_at": proposal["requested_expires_at"],
    }, requester_id, expires_on


def confirm(client, body):
    return client.post(CONFIRM, json=body, headers={"Origin": ORIGIN})


def test_confirmation_creates_exactly_one_pending_request(auth_client, monkeypatch, confirmable_proposal):
    client, engine = auth_client
    body, requester_id, expires_on = confirmable_proposal
    business_timezone = ZoneInfo("Europe/Berlin")
    monkeypatch.setattr(settings, "business_timezone", business_timezone)
    expected_expiry = datetime.combine(
        expires_on + timedelta(days=1), time.min, tzinfo=business_timezone
    ).astimezone(UTC)

    response = confirm(client, body)

    assert response.status_code == 201
    result = response.json()
    assert result["status"] == "PENDING_POLICY"
    assert datetime.fromisoformat(result["requested_expires_at"]) == expected_expiry
    assert confirm(client, body).status_code == 409
    with Session(engine) as db:
        request = db.scalars(select(AccessRequest)).one()
        proposal = db.get(Interpretation, UUID(body["interpretation_id"]))
        assert proposal is not None
        assert proposal.consumed_at is not None
        assert request.id == UUID(result["id"])
        assert request.status == "PENDING_POLICY"
        assert request.interpretation_id == proposal.id
        assert request.requester_id == requester_id
        assert request.resource_id == body["resource_id"]
        assert request.permission_id == UUID(body["permission_id"])
        assert request.purpose == body["purpose"]
        assert request.requested_expires_at.replace(tzinfo=UTC) == expected_expiry


@pytest.mark.parametrize(
    ("change", "expected_status"),
    [("different owner", 404), ("expired", 410), ("detail changed", 409), ("inactive resource", 409)],
)
def test_invalid_confirmation_does_not_consume_proposal(
    auth_client, confirmable_proposal, change, expected_status
):
    client, engine = auth_client
    body, _, _ = confirmable_proposal
    with Session(engine) as db:
        proposal = db.get(Interpretation, UUID(body["interpretation_id"]))
        assert proposal is not None
        if change == "different owner":
            proposal.requester_id = db.scalars(
                select(User.id).where(User.email == "other@demo.example.test")
            ).one()
        elif change == "expired":
            proposal.confirmation_expires_at = datetime.now(UTC) - timedelta(seconds=1)
        elif change == "detail changed":
            body["purpose"] = "different purpose"
        elif change == "inactive resource":
            resource = db.get(Resource, proposal.resource_id)
            assert resource is not None
            resource.is_active = False
        db.commit()

    assert confirm(client, body).status_code == expected_status
    with Session(engine) as db:
        assert db.scalar(select(AccessRequest.id)) is None
        proposal = db.get(Interpretation, UUID(body["interpretation_id"]))
        assert proposal is not None
        assert proposal.consumed_at is None


def test_failed_insert_leaves_proposal_available_for_retry(auth_client, confirmable_proposal):
    client, engine = auth_client
    body, _, _ = confirmable_proposal

    def fail_insert(mapper, connection, target):
        raise RuntimeError("Simulated request insert failure")

    event.listen(AccessRequest, "before_insert", fail_insert)
    try:
        with pytest.raises(RuntimeError, match="Simulated request insert failure"):
            confirm(client, body)
    finally:
        event.remove(AccessRequest, "before_insert", fail_insert)

    with Session(engine) as db:
        assert db.scalar(select(AccessRequest.id)) is None
        proposal = db.get(Interpretation, UUID(body["interpretation_id"]))
        assert proposal is not None
        assert proposal.consumed_at is None
    assert confirm(client, body).status_code == 201
