import json
from pathlib import Path

from server.config import ServerConfig, load_config


def test_load_config_from_file(tmp_path: Path) -> None:
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "habits": ["exercise", "reading"],
                "email_to": "test@example.com",
                "email_send_hour": 21,
                "auth_token": "test-token",
                "server_url": "https://example.com",
                "smtp_host": "smtp.gmail.com",
                "smtp_port": 587,
                "smtp_user": "user",
                "smtp_password": "pass",
                "background_image": "/tmp/bg.jpg",
                "panel_position": "bottom-right",
                "panel_margin": 40,
            }
        )
    )
    config = load_config(config_path)
    assert isinstance(config, ServerConfig)
    assert config.habits == ["exercise", "reading"]
    assert config.email_to == "test@example.com"
    assert config.auth_token == "test-token"


def test_load_config_missing_file() -> None:
    try:
        load_config(Path("/nonexistent/config.json"))
        assert False, "Should have raised"
    except FileNotFoundError:
        pass
