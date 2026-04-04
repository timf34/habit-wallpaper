import json
from pathlib import Path

from server.config import ServerConfig, load_config


def test_load_config_from_file(tmp_path: Path) -> None:
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "server_url": "https://example.com",
                "resend_api_key": "re_test_key",
                "email_from": "habits@example.com",
                "email_send_hour": 21,
            }
        )
    )
    config = load_config(config_path)
    assert isinstance(config, ServerConfig)
    assert config.server_url == "https://example.com"
    assert config.email_send_hour == 21
    assert config.resend_api_key == "re_test_key"


def test_load_config_missing_file() -> None:
    try:
        load_config(Path("/nonexistent/config.json"))
        assert False, "Should have raised"
    except FileNotFoundError:
        pass


def test_load_config_with_migration_fields(tmp_path: Path) -> None:
    """Config files may contain legacy per-user fields. They should be accepted."""
    config_path = tmp_path / "config.json"
    config_path.write_text(
        json.dumps(
            {
                "server_url": "https://example.com",
                "resend_api_key": "re_test_key",
                "email_from": "habits@example.com",
                "email_send_hour": 21,
                "habits": ["exercise"],
                "email_to": "user@example.com",
                "auth_token": "old-token",
            }
        )
    )
    config = load_config(config_path)
    assert config.server_url == "https://example.com"
    assert config.migrate_habits == ["exercise"]
    assert config.migrate_email == "user@example.com"
    assert config.migrate_token == "old-token"
