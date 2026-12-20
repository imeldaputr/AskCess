from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models.resource import Resource
from app.models.resource_permission import ResourcePermission


@pytest.fixture(scope="module")
def catalog_client():
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        catalog = [
            ("Support Dashboard", True, ("Read",)),
            ("Engineering Dashboard", True, ("Edit",)),
            ("Archived Dashboard", False, ("Read",)),
            ("Duplicate Dashboard", True, ("Read",)),
            ("duplicate dashboard", True, ()),
            ("Empty Dashboard", True, ()),
        ]
        for name, active, permissions in catalog:
            resource = Resource(name=name, description="Test catalog entry", is_active=active)
            db.add(resource)
            db.flush()
            db.add_all(
                ResourcePermission(
                    resource_id=resource.id,
                    name=permission,
                    description="Test permission",
                    risk_level="LOW",
                )
                for permission in permissions
            )
        db.commit()

    def override_get_db():
        with Session(engine) as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()


def request_catalog_proposal(client, name, permission):
    expiration = (datetime.now(UTC).date() + timedelta(days=7)).isoformat()
    return client.post(
        "/demo/requests/interpret/catalog",
        json={"text": f"I need {permission} access to {name} for a review until {expiration}"},
    )


def test_catalog_returns_the_stored_resource_and_permission(catalog_client):
    response = request_catalog_proposal(catalog_client, "support dashboard", "read")

    assert response.status_code == 200
    assert response.json()["status"] == "proposal"
    assert response.json()["resource"] == "Support Dashboard"
    assert response.json()["permission"] == "Read"


@pytest.mark.parametrize(
    ("name", "permission", "question_fragment"),
    [
        ("Archived Dashboard", "read", "active resource"),
        ("Duplicate Dashboard", "read", "More than one"),
        ("Support Dashboard", "edit", "Read"),
        ("Empty Dashboard", "read", "no catalog permissions"),
    ],
)
def test_catalog_requires_clarification(catalog_client, name, permission, question_fragment):
    response = request_catalog_proposal(catalog_client, name, permission)

    assert response.status_code == 200
    assert response.json()["status"] == "clarification"
    assert question_fragment in response.json()["question"]
