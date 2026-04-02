from pathlib import Path

from server.db import get_entries_for_date, get_entries_for_year, init_db, upsert_entry


def test_init_db_creates_table(tmp_path: Path) -> None:
    db_path = tmp_path / "test.db"
    conn = init_db(db_path)
    cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='entries'")
    assert cursor.fetchone() is not None
    conn.close()


def test_upsert_and_read_entries(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "test.db")
    upsert_entry(conn, "2026-04-01", "exercise", done=True)
    upsert_entry(conn, "2026-04-01", "reading", done=False)

    entries = get_entries_for_date(conn, "2026-04-01")
    assert entries == {"exercise": True, "reading": False}
    conn.close()


def test_upsert_overwrites(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "test.db")
    upsert_entry(conn, "2026-04-01", "exercise", done=True)
    upsert_entry(conn, "2026-04-01", "exercise", done=False)

    entries = get_entries_for_date(conn, "2026-04-01")
    assert entries == {"exercise": False}
    conn.close()


def test_get_entries_for_year(tmp_path: Path) -> None:
    conn = init_db(tmp_path / "test.db")
    upsert_entry(conn, "2026-01-15", "exercise", done=True)
    upsert_entry(conn, "2026-03-20", "exercise", done=True)
    upsert_entry(conn, "2025-12-31", "exercise", done=True)

    entries = get_entries_for_year(conn, 2026)
    assert "2026-01-15" in entries
    assert "2026-03-20" in entries
    assert "2025-12-31" not in entries
    conn.close()
