import sqlite3
from pathlib import Path

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS entries (
    date TEXT NOT NULL,
    habit TEXT NOT NULL,
    done BOOLEAN NOT NULL DEFAULT 0,
    PRIMARY KEY (date, habit)
)
"""

_UPSERT = """
INSERT INTO entries (date, habit, done) VALUES (?, ?, ?)
ON CONFLICT (date, habit) DO UPDATE SET done = excluded.done
"""


def init_db(path: Path) -> sqlite3.Connection:
    """Initialize the SQLite database and return a connection.

    Args:
        path: Path to the SQLite database file.

    Returns:
        An open database connection with the entries table created.
    """
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute(_CREATE_TABLE)
    conn.commit()
    return conn


def upsert_entry(conn: sqlite3.Connection, date: str, habit: str, *, done: bool) -> None:
    """Insert or update a habit entry for a given date.

    Args:
        conn: Database connection.
        date: Date string in YYYY-MM-DD format.
        habit: Habit name.
        done: Whether the habit was completed.
    """
    conn.execute(_UPSERT, (date, habit, done))
    conn.commit()


def get_entries_for_date(conn: sqlite3.Connection, date: str) -> dict[str, bool]:
    """Get all habit entries for a specific date.

    Args:
        conn: Database connection.
        date: Date string in YYYY-MM-DD format.

    Returns:
        Dict mapping habit name to done status.
    """
    cursor = conn.execute("SELECT habit, done FROM entries WHERE date = ?", (date,))
    return {row[0]: bool(row[1]) for row in cursor.fetchall()}


def get_entries_for_year(conn: sqlite3.Connection, year: int) -> dict[str, dict[str, bool]]:
    """Get all habit entries for a given year.

    Args:
        conn: Database connection.
        year: The year to query.

    Returns:
        Dict mapping date strings to dicts of habit -> done status.
    """
    prefix = f"{year}-"
    cursor = conn.execute(
        "SELECT date, habit, done FROM entries WHERE date LIKE ?",
        (f"{prefix}%",),
    )
    result: dict[str, dict[str, bool]] = {}
    for date, habit, done in cursor.fetchall():
        if date not in result:
            result[date] = {}
        result[date][habit] = bool(done)
    return result
