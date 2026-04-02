import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ServerConfig:
    """Server configuration loaded from config.json."""

    habits: list[str]
    email_to: str
    email_send_hour: int
    auth_token: str
    server_url: str
    resend_api_key: str
    email_from: str = "habits@habits.timfarrelly.com"

    # Legacy SMTP fields (ignored, kept for config compatibility)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""

    # Client-only fields (present in shared config, ignored by server)
    background_image: str = ""
    panel_position: str = "bottom-right"
    panel_margin: int = 40


def load_config(path: Path) -> ServerConfig:
    """Load configuration from a JSON file.

    Args:
        path: Path to the config.json file.

    Returns:
        Parsed ServerConfig.

    Raises:
        FileNotFoundError: If the config file does not exist.
    """
    data = json.loads(path.read_text())
    return ServerConfig(**data)
