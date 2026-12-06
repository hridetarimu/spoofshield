import pytest

from fastapi.testclient import TestClient
from src.main import app
from src import database


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(
        database,
        "DB_PATH",
        tmp_path / "api_test.db"
    )

    with TestClient(app) as test_client:
        yield test_client


def create_message(client):
    response = client.post(
        "/api/analyze",
        json={
            "sender": "2025550101",
            "message": "Verify your account."
        }
    )

    assert response.status_code == 201
    return response.json()


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_analyze_low_risk(client):
    response = client.post(
        "/api/analyze",
        json={
            "sender": "2025550199",
            "message": "See you tomorrow!"
        }
    )

    assert response.status_code == 201
    assert response.json()["risk_level"] == "LOW"


def test_analyze_high_risk(client):
    message = create_message(client)

    assert message["risk_level"] == "HIGH"
    assert message["folder"] == "spam"


def test_analyze_medium_risk(client):
    response = client.post(
        "/api/analyze",
        json={
            "sender": "2025550199",
            "message": (
                "Visit https://account-verify.example"
            )
        }
    )

    assert response.status_code == 201
    assert response.json()["risk_level"] == "MEDIUM"
    assert response.json()["folder"] == "inbox"


def test_empty_message(client):
    response = client.post(
        "/api/analyze",
        json={
            "sender": "2025550199",
            "message": ""
        }
    )

    assert response.status_code == 422


def test_get_messages(client):
    create_message(client)

    response = client.get(
        "/api/messages?folder=spam"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_message_details(client):
    message = create_message(client)

    response = client.get(
        f"/api/messages/{message['id']}"
    )

    assert response.status_code == 200


def test_report_message(client):
    message = create_message(client)

    response = client.post(
        f"/api/messages/{message['id']}/report",
        json={"reason": "Possible scam"}
    )

    assert response.status_code == 201
    assert response.json()["status"] == "pending"

    reports = client.get("/api/reports").json()
    assert len(reports) == 1


def test_unflag_message(client):
    message = create_message(client)

    response = client.post(
        f"/api/messages/{message['id']}/unflag"
    )

    assert response.status_code == 200
    assert response.json()["data"]["folder"] == "inbox"
    assert response.json()["data"]["flagged"] is False


def test_missing_message(client):
    response = client.get("/api/messages/999")

    assert response.status_code == 404


def test_update_settings(client):
    response = client.put(
        "/api/settings/notifications",
        json={"value": "false"}
    )

    assert response.status_code == 200

    settings = client.get("/api/settings").json()
    assert settings["notifications"] == "false"


def test_invalid_setting(client):
    response = client.put(
        "/api/settings/filtering",
        json={"value": "invalid"}
    )

    assert response.status_code == 400


def test_filtering_off(client):
    client.put(
        "/api/settings/filtering",
        json={"value": "off"}
    )

    message = create_message(client)

    assert message["risk_level"] == "HIGH"
    assert message["folder"] == "inbox"
    assert message["flagged"] is False


def test_statistics(client):
    create_message(client)

    response = client.get("/api/statistics")

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert response.json()["high"] == 1
    assert response.json()["spam"] == 1
