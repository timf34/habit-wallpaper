import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

_CREATE_USERS_TABLE = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    token TEXT UNIQUE NOT NULL,
    habits TEXT NOT NULL,
    created_at TEXT NOT NULL
)
"""

_CREATE_ENTRIES_TABLE = """
CREATE TABLE IF NOT EXISTS entries (
    user_id INTEGER NOT NULL REFERENCES users(id),
    date TEXT NOT NULL,
    habit TEXT NOT NULL,
    done BOOLEAN NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, date, habit)
)
"""

_UPSERT = """
INSERT INTO entries (user_id, date, habit, done) VALUES (?, ?, ?, ?)
ON CONFLICT (user_id, date, habit) DO UPDATE SET done = excluded.done
"""


def init_db(path: Path) -> sqlite3.Connection:
    """Initialize the SQLite database and return a connection.

    Creates both the ``users`` and ``entries`` tables if they do not
    already exist, enables WAL journal mode, and turns on foreign key
    enforcement.

    Args:
        path: Path to the SQLite database file.

    Returns:
        An open database connection with both tables created.
    """
    conn = sqlite3.connect(str(path), check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute(_CREATE_USERS_TABLE)
    conn.execute(_CREATE_ENTRIES_TABLE)
    conn.commit()
    return conn


def migrate_single_user(
    conn: sqlite3.Connection,
    email: str,
    token: str,
    habits: list[str],
) -> None:
    """Migrate an old single-user database to the multi-user schema.

    Detects the old schema by checking whether the ``entries`` table
    lacks a ``user_id`` column.  If so, creates the ``users`` table,
    inserts a single user, rebuilds the ``entries`` table with the new
    schema, and copies existing rows under that user.

    This is a no-op if the database is already migrated or freshly
    created with the new schema.

    Args:
        conn: Database connection.
        email: Email address for the migrated user.
        token: API token for the migrated user.
        habits: List of habit names for the migrated user.
    """
    cursor = conn.execute("PRAGMA table_info(entries)")
    columns = {row[1] for row in cursor.fetchall()}

    if "user_id" in columns:
        return  # already migrated or fresh DB

    # Old schema detected -- migrate
    conn.execute(_CREATE_USERS_TABLE)
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO users (email, token, habits, created_at) VALUES (?, ?, ?, ?)",
        (email, token, json.dumps(habits), now),
    )
    user_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    conn.execute(
        """
        CREATE TABLE entries_new (
            user_id INTEGER NOT NULL REFERENCES users(id),
            date TEXT NOT NULL,
            habit TEXT NOT NULL,
            done BOOLEAN NOT NULL DEFAULT 0,
            PRIMARY KEY (user_id, date, habit)
        )
        """
    )
    conn.execute(
        "INSERT INTO entries_new (user_id, date, habit, done) "
        "SELECT ?, date, habit, done FROM entries",
        (user_id,),
    )
    conn.execute("DROP TABLE entries")
    conn.execute("ALTER TABLE entries_new RENAME TO entries")
    conn.commit()


def create_user(
    conn: sqlite3.Connection,
    email: str,
    token: str,
    habits: list[str],
) -> int:
    """Create a new user and return their ID.

    Args:
        conn: Database connection.
        email: Unique email address for the user.
        token: Unique API token for the user.
        habits: List of habit names tracked by this user.

    Returns:
        The auto-generated integer ID of the new user.

    Raises:
        ValueError: If a user with the given email already exists.
    """
    try:
        conn.execute(
            "INSERT INTO users (email, token, habits, created_at) VALUES (?, ?, ?, ?)",
            (email, token, json.dumps(habits), datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"duplicate email: {email}") from exc

    row = conn.execute("SELECT last_insert_rowid()").fetchone()
    return row[0]


def update_user_habits(conn: sqlite3.Connection, user_id: int, habits: list[str]) -> None:
    """Update a user's habit list.

    Args:
        conn: Database connection.
        user_id: The user's ID.
        habits: New list of habit names.
    """
    conn.execute(
        "UPDATE users SET habits = ? WHERE id = ?",
        (json.dumps(habits), user_id),
    )
    conn.commit()


def get_user_by_token(conn: sqlite3.Connection, token: str) -> dict | None:
    """Look up a user by their API token.

    Args:
        conn: Database connection.
        token: The token to search for.

    Returns:
        A dict with keys ``id``, ``email``, ``token``, ``habits``
        (as a list), and ``created_at``; or ``None`` if no user
        matches.
    """
    cursor = conn.execute(
        "SELECT id, email, token, habits, created_at FROM users WHERE token = ?",
        (token,),
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return {
        "id": row[0],
        "email": row[1],
        "token": row[2],
        "habits": json.loads(row[3]),
        "created_at": row[4],
    }


def get_all_users(conn: sqlite3.Connection) -> list[dict]:
    """Return all users in the database.

    Args:
        conn: Database connection.

    Returns:
        A list of dicts, each with keys ``id``, ``email``, ``token``,
        ``habits`` (as a list), and ``created_at``.
    """
    cursor = conn.execute(
        "SELECT id, email, token, habits, created_at FROM users"
    )
    return [
        {
            "id": row[0],
            "email": row[1],
            "token": row[2],
            "habits": json.loads(row[3]),
            "created_at": row[4],
        }
        for row in cursor.fetchall()
    ]


def count_users(conn: sqlite3.Connection) -> int:
    """Count the total number of registered users.

    Args:
        conn: Database connection.

    Returns:
        The number of users.
    """
    cursor = conn.execute("SELECT COUNT(*) FROM users")
    row = cursor.fetchone()
    return row[0] if row else 0


def upsert_entry(
    conn: sqlite3.Connection,
    user_id: int,
    date: str,
    habit: str,
    *,
    done: bool,
) -> None:
    """Insert or update a habit entry for a given user and date.

    Args:
        conn: Database connection.
        user_id: ID of the user who owns this entry.
        date: Date string in YYYY-MM-DD format.
        habit: Habit name.
        done: Whether the habit was completed.
    """
    conn.execute(_UPSERT, (user_id, date, habit, done))
    conn.commit()


def get_entries_for_date(
    conn: sqlite3.Connection, user_id: int, date: str
) -> dict[str, bool]:
    """Get all habit entries for a specific user and date.

    Args:
        conn: Database connection.
        user_id: ID of the user.
        date: Date string in YYYY-MM-DD format.

    Returns:
        Dict mapping habit name to done status.
    """
    cursor = conn.execute(
        "SELECT habit, done FROM entries WHERE user_id = ? AND date = ?",
        (user_id, date),
    )
    return {row[0]: bool(row[1]) for row in cursor.fetchall()}


def get_entries_for_year(
    conn: sqlite3.Connection, user_id: int, year: int
) -> dict[str, dict[str, bool]]:
    """Get all habit entries for a given user and year.

    Args:
        conn: Database connection.
        user_id: ID of the user.
        year: The year to query.

    Returns:
        Dict mapping date strings to dicts of habit -> done status.
    """
    prefix = f"{year}-"
    cursor = conn.execute(
        "SELECT date, habit, done FROM entries WHERE user_id = ? AND date LIKE ?",
        (user_id, f"{prefix}%"),
    )
    result: dict[str, dict[str, bool]] = {}
    for date, habit, done in cursor.fetchall():
        if date not in result:
            result[date] = {}
        result[date][habit] = bool(done)
    return result
