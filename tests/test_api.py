from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from server.config import ServerConfig


@pytest.fixture()
def test_config() -> ServerConfig:
    return ServerConfig(
        habits=["exercise", "reading"],
        email_to="test@example.com",
        email_send_hour=21,
        auth_token="test-token",
        server_url="https://example.com",
        smtp_host="smtp.gmail.com",
        smtp_port=587,
        smtp_user="user",
        smtp_password="pass",
    )


@pytest.fixture()
def client(tmp_path: Path, test_config: ServerConfig) -> TestClient:
    from server.app import create_app

    app = create_app(config=test_config, db_path=tmp_path / "test.db")
    return TestClient(app)


def test_get_log_page(client: TestClient) -> None:
    response = client.get("/log/2026-04-01?token=test-token")
    assert response.status_code == 200
    assert "exercise" in response.text
    assert "reading" in response.text


def test_get_log_page_bad_token(client: TestClient) -> None:
    response = client.get("/log/2026-04-01?token=wrong")
    assert response.status_code == 403


def test_post_log(client: TestClient) -> None:
    response = client.post(
        "/log/2026-04-01?token=test-token",
        data={"exercise": "on"},
        follow_redirects=False,
    )
    assert response.status_code == 303

    data_response = client.get("/data?token=test-token")
    data = data_response.json()
    assert data["entries"]["2026-04-01"]["exercise"] is True
    assert data["entries"]["2026-04-01"]["reading"] is False


def test_get_data(client: TestClient) -> None:
    client.post("/log/2026-04-01?token=test-token", data={"exercise": "on", "reading": "on"})

    response = client.get("/data?token=test-token")
    assert response.status_code == 200
    data = response.json()
    assert data["habits"] == ["exercise", "reading"]
    assert "2026-04-01" in data["entries"]


def test_get_data_bad_token(client: TestClient) -> None:
    response = client.get("/data?token=wrong")
    assert response.status_code == 403


def test_log_page_prepopulates(client: TestClient) -> None:
    client.post("/log/2026-04-01?token=test-token", data={"exercise": "on"})
    response = client.get("/log/2026-04-01?token=test-token")
    assert response.status_code == 200
    assert "checked" in response.text
