import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class ClientConfig:
    """Client configuration for wallpaper rendering."""

    server_url: str
    auth_token: str
    background_image: str
    panel_position: str = "bottom-right"
    panel_margin: int = 40


def load_client_config(path: Path) -> ClientConfig:
    """Load client configuration from a JSON file.

    Args:
        path: Path to the config.json file.

    Returns:
        Parsed ClientConfig.

    Raises:
        FileNotFoundError: If the config file does not exist.
    """
    data = json.loads(path.read_text())
    return ClientConfig(
        server_url=data["server_url"],
        auth_token=data["auth_token"],
        background_image=data["background_image"],
        panel_position=data.get("panel_position", "bottom-right"),
        panel_margin=data.get("panel_margin", 40),
    )
