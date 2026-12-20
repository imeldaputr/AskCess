from datetime import UTC, date, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.interpretation import Clarification
from app.services import interpretation_service


DEMO_URL = "/demo/requests/interpret"


def test_demo_returns_validated_proposal():
    expiration = (datetime.now(UTC).date() + timedelta(days=7)).isoformat()
    with TestClient(app) as client:
        response = client.post(
            DEMO_URL,
            json={"text": f"I need READ access to finance database for an audit until {expiration}."},
        )

    assert response.status_code == 200
    assert response.json() == {
        "status": "proposal",
        "mode": "mock",
        "resource": "Finance Database",
        "permission": "read",
        "purpose": "an audit",
        "expires_on": expiration,
    }


@pytest.mark.parametrize(
    "sentence",
    [
        "I need access to Finance Database",
        "I need read access to Unknown Database for an audit until 2027-01-20",
        "I need edit access to Finance Database for an audit until 2027-01-20",
        "I need read access to Finance Database for an audit until 2027-01-10",
        "I need read access to Finance Database for an audit until 2027-02-10",
        "I need read access to Finance Database for an audit until 2027-01-99",
    ],
)
def test_incomplete_or_unusable_extraction_requires_clarification(sentence):
    result = interpretation_service.interpret(sentence, today=date(2027, 1, 10))

    assert isinstance(result, Clarification)
    assert result.question


def test_invalid_mock_output_does_not_leak_details(monkeypatch):
    monkeypatch.setattr(
        interpretation_service, "extract_with_mock", lambda _: {"purpose": "private text"}
    )
    with TestClient(app) as client:
        response = client.post(DEMO_URL, json={"text": "test input"})

    assert response.status_code == 502
    assert response.json() == {"detail": "Invalid interpretation output."}


@pytest.mark.parametrize("text", ["   ", "a" * 1001])
def test_demo_rejects_empty_or_oversized_input(text):
    with TestClient(app) as client:
        response = client.post(DEMO_URL, json={"text": text})

    assert response.status_code == 422
