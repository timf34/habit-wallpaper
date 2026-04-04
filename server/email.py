import logging
import sqlite3
from datetime import date

import httpx

from server.config import ServerConfig
from server.db import get_all_users

logger = logging.getLogger(__name__)


def _send_email(
    config: ServerConfig,
    to_email: str,
    token: str,
) -> None:
    """Send a daily habit logging email to one user via Resend.

    Args:
        config: Server configuration with Resend API key.
        to_email: Recipient email address.
        token: The user's auth token for the log link.
    """
    today = date.today().isoformat()
    log_url = f"{config.server_url}/log/{today}?token={token}"

    html_body = f"""\
<html>
<body style="font-family: -apple-system, sans-serif; background: #0d1117; padding: 40px;">
  <div style="max-width: 400px; margin: 0 auto; background: #161b22; border: 1px solid #30363d;
              border-radius: 12px; padding: 32px; text-align: center;">
    <h2 style="color: #e6edf3; margin-bottom: 8px;">How was today?</h2>
    <p style="color: #8b949e; margin-bottom: 24px;">{today}</p>
    <a href="{log_url}"
       style="display: inline-block; padding: 12px 32px; background: #238636; color: white;
              text-decoration: none; border-radius: 8px; font-size: 16px;">
      Log your habits
    </a>
  </div>
</body>
</html>"""

    try:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {config.resend_api_key}"},
            json={
                "from": config.email_from,
                "to": [to_email],
                "subject": "How was today?",
                "html": html_body,
            },
            timeout=30,
        )
        response.raise_for_status()
    except (httpx.HTTPError, OSError) as e:
        logger.error("Failed to send email to %s: %s", to_email, e)


def send_all_daily_emails(config: ServerConfig, conn: sqlite3.Connection) -> None:
    """Send daily emails to all registered users.

    Args:
        config: Server configuration.
        conn: Database connection.
    """
    users = get_all_users(conn)
    for user in users:
        _send_email(config, to_email=user["email"], token=user["token"])
