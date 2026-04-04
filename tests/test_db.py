from pathlib import Path

import pytest

from server.db import (
    create_user,
    get_all_users,
    get_entries_for_date,
    get_entries_for_year,
    get_user_by_token,
    init_db,
    upsert_entry,
)


def test_init_db_creates_tables(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "test.db")
    cursor = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    )
    tables = {row[0] for row in cursor.fetchall()}
    assert "users" in tables
    assert "entries" in tables
    conn.close()


def test_create_and_get_user(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "test.db")
    uid = create_user(conn, "alice@example.com", "tok-alice", ["exercise", "reading"])

    user = get_user_by_token(conn, "tok-alice")
    assert user is not None
    assert user["id"] == uid
    assert user["email"] == "alice@example.com"
    assert user["token"] == "tok-alice"
    assert user["habits"] == ["exercise", "reading"]
    assert isinstance(user["created_at"], str)
    conn.close()


def test_get_user_by_token_not_found(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "test.db")
    assert get_user_by_token(conn, "nonexistent") is None
    conn.close()


def test_create_user_duplicate_email(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "test.db")
    create_user(conn, "bob@example.com", "tok-bob", ["sleep"])

    with pytest.raises(ValueError, match="duplicate"):
        create_user(conn, "bob@example.com", "tok-bob2", ["sleep"])
    conn.close()


def test_get_all_users(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "test.db")
    create_user(conn, "alice@example.com", "tok-alice", ["exercise"])
    create_user(conn, "bob@example.com", "tok-bob", ["reading"])

    users = get_all_users(conn)
    assert len(users) == 2
    emails = {u["email"] for u in users}
    assert emails == {"alice@example.com", "bob@example.com"}
    conn.close()


def test_upsert_and_read_entries_multi_user(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "test.db")
    uid_a = create_user(conn, "alice@example.com", "tok-alice", ["exercise"])
    uid_b = create_user(conn, "bob@example.com", "tok-bob", ["exercise"])

    upsert_entry(conn, uid_a, "2026-04-01", "exercise", done=True)
    upsert_entry(conn, uid_b, "2026-04-01", "exercise", done=False)

    entries_a = get_entries_for_date(conn, uid_a, "2026-04-01")
    entries_b = get_entries_for_date(conn, uid_b, "2026-04-01")

    assert entries_a == {"exercise": True}
    assert entries_b == {"exercise": False}
    conn.close()


def test_upsert_overwrites(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "test.db")
    uid = create_user(conn, "alice@example.com", "tok-alice", ["exercise"])

    upsert_entry(conn, uid, "2026-04-01", "exercise", done=True)
    upsert_entry(conn, uid, "2026-04-01", "exercise", done=False)

    entries = get_entries_for_date(conn, uid, "2026-04-01")
    assert entries == {"exercise": False}
    conn.close()


def test_entries_for_year_multi_user(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "test.db")
    uid_a = create_user(conn, "alice@example.com", "tok-alice", ["exercise"])
    uid_b = create_user(conn, "bob@example.com", "tok-bob", ["exercise"])

    upsert_entry(conn, uid_a, "2026-01-15", "exercise", done=True)
    upsert_entry(conn, uid_a, "2026-03-20", "exercise", done=True)
    upsert_entry(conn, uid_a, "2025-12-31", "exercise", done=True)
    upsert_entry(conn, uid_b, "2026-01-15", "exercise", done=False)

    entries_a = get_entries_for_year(conn, uid_a, 2026)
    assert "2026-01-15" in entries_a
    assert "2026-03-20" in entries_a
    assert "2025-12-31" not in entries_a

    entries_b = get_entries_for_year(conn, uid_b, 2026)
    assert "2026-01-15" in entries_b
    assert len(entries_b) == 1
    conn.close()
