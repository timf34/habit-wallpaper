import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class ServerConfig:
    """Server configuration loaded from config.json.

    Server-global settings only. Per-user data lives in the database.
    """

    server_url: str
    resend_api_key: str
    email_send_hour: int
    email_from: str = "habits@habits.timfarrelly.com"

    # Legacy per-user fields — used once for migration, then ignored.
    migrate_habits: list[str] = field(default_factory=list)
    migrate_email: str = ""
    migrate_token: str = ""


def load_config(path: Path) -> ServerConfig:
    """Load configuration from a JSON file.

    Accepts both the new server-only format and the old format with
    per-user fields (habits, email_to, auth_token) for migration.

    Args:
        path: Path to the config.json file.

    Returns:
        Parsed ServerConfig.

    Raises:
        FileNotFoundError: If the config file does not exist.
    """
    data = json.loads(path.read_text())

    # Map legacy field names to migration fields
    migrate_habits = data.pop("habits", [])
    migrate_email = data.pop("email_to", "")
    migrate_token = data.pop("auth_token", "")

    # Remove any other legacy/client fields
    for key in [
        "smtp_host", "smtp_port", "smtp_user", "smtp_password",
        "background_image", "panel_position", "panel_margin",
    ]:
        data.pop(key, None)

    return ServerConfig(
        **data,
        migrate_habits=migrate_habits,
        migrate_email=migrate_email,
        migrate_token=migrate_token,
    )
