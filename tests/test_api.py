from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from server.config import ServerConfig
from server.dashboard import build_heatmap_grid, build_month_labels, compute_streak
from server.db import create_user, init_db


@pytest.fixture()
def test_config() -> ServerConfig:
    return ServerConfig(
        server_url="https://example.com",
        resend_api_key="re_test_key",
        email_from="habits@example.com",
        email_send_hour=21,
    )


@pytest.fixture()
def db_conn(tmp_path: Path):
    conn = init_db(tmp_path / "test.db")
    yield conn
    conn.close()


@pytest.fixture()
def client(tmp_path: Path, test_config: ServerConfig, db_conn) -> TestClient:
    from server.app import create_app

    app = create_app(config=test_config, db_path=tmp_path / "test.db")
    return TestClient(app)


@pytest.fixture()
def user_token(db_conn) -> str:
    create_user(
        db_conn, email="test@example.com", token="test-token",
        habits=["exercise", "reading"],
    )
    return "test-token"


# --- Signup tests ---


def test_signup_page(client: TestClient) -> None:
    response = client.get("/signup")
    assert response.status_code == 200
    assert "Sign up" in response.text


def test_signup_creates_user(client: TestClient) -> None:
    response = client.post(
        "/signup",
        data={"email": "new@example.com", "habits": "exercise, reading"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert "/welcome" in response.headers["location"]


def test_signup_duplicate_email(client: TestClient, user_token: str) -> None:
    response = client.post(
        "/signup",
        data={"email": "test@example.com", "habits": "exercise"},
    )
    assert response.status_code == 200
    assert "already registered" in response.text.lower()


# --- Existing endpoint tests (updated for multi-user) ---


def test_get_log_page(client: TestClient, user_token: str) -> None:
    response = client.get("/log/2026-04-01?token=test-token")
    assert response.status_code == 200
    assert "exercise" in response.text
    assert "reading" in response.text


def test_get_log_page_bad_token(client: TestClient) -> None:
    response = client.get("/log/2026-04-01?token=wrong")
    assert response.status_code == 403


def test_post_log(client: TestClient, user_token: str) -> None:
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


def test_get_data(client: TestClient, user_token: str) -> None:
    client.post(
        "/log/2026-04-01?token=test-token",
        data={"exercise": "on", "reading": "on"},
    )
    response = client.get("/data?token=test-token")
    assert response.status_code == 200
    data = response.json()
    assert data["habits"] == ["exercise", "reading"]
    assert "2026-04-01" in data["entries"]


def test_get_data_bad_token(client: TestClient) -> None:
    response = client.get("/data?token=wrong")
    assert response.status_code == 403


def test_log_page_prepopulates(client: TestClient, user_token: str) -> None:
    client.post("/log/2026-04-01?token=test-token", data={"exercise": "on"})
    response = client.get("/log/2026-04-01?token=test-token")
    assert response.status_code == 200
    assert "checked" in response.text


# --- Dashboard tests ---


def test_dashboard_page(client: TestClient, user_token: str) -> None:
    response = client.get("/dashboard?token=test-token")
    assert response.status_code == 200
    assert "exercise" in response.text
    assert "reading" in response.text


def test_dashboard_bad_token(client: TestClient) -> None:
    response = client.get("/dashboard?token=wrong")
    assert response.status_code == 403


# --- Data isolation test ---


def test_users_cannot_see_each_other_data(
    client: TestClient, db_conn, user_token: str,
) -> None:
    create_user(
        db_conn, email="other@example.com", token="other-token",
        habits=["coding"],
    )
    client.post("/log/2026-04-01?token=test-token", data={"exercise": "on"})
    client.post("/log/2026-04-01?token=other-token", data={"coding": "on"})

    data_a = client.get("/data?token=test-token").json()
    data_b = client.get("/data?token=other-token").json()

    assert "exercise" in data_a["entries"].get("2026-04-01", {})
    assert "coding" not in data_a["entries"].get("2026-04-01", {})
    assert "coding" in data_b["entries"].get("2026-04-01", {})
    assert "exercise" not in data_b["entries"].get("2026-04-01", {})


# --- Dashboard helper tests ---


def test_compute_streak_current() -> None:
    today = date.today().isoformat()
    entries = {today: {"exercise": True}}
    assert compute_streak("exercise", entries) >= 1


def test_compute_streak_zero() -> None:
    assert compute_streak("exercise", {}) == 0


def test_build_heatmap_grid_length() -> None:
    grid = build_heatmap_grid("exercise", {}, 2026)
    assert len(grid) == 53 * 7


def test_build_month_labels_length() -> None:
    labels = build_month_labels(2026)
    assert len(labels) == 53
