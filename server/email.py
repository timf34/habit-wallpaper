import logging
from datetime import date

import httpx

from server.config import ServerConfig

logger = logging.getLogger(__name__)


def send_daily_email(config: ServerConfig) -> None:
    """Send the daily habit logging email via Resend.

    Args:
        config: Server configuration with Resend API key and email settings.
    """
    today = date.today().isoformat()
    log_url = f"{config.server_url}/log/{today}?token={config.auth_token}"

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
                "to": [config.email_to],
                "subject": "How was today?",
                "html": html_body,
            },
            timeout=30,
        )
        response.raise_for_status()
    except (httpx.HTTPError, OSError) as e:
        logger.error("Failed to send daily email: %s", e)
