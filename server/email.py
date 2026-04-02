import logging
import smtplib
from datetime import date
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from server.config import ServerConfig

logger = logging.getLogger(__name__)


def send_daily_email(config: ServerConfig) -> None:
    """Send the daily habit logging email.

    Args:
        config: Server configuration with SMTP and habit settings.
    """
    today = date.today().isoformat()
    log_url = f"{config.server_url}/log/{today}?token={config.auth_token}"

    msg = MIMEMultipart("alternative")
    msg["Subject"] = "How was today?"
    msg["From"] = config.smtp_user
    msg["To"] = config.email_to

    text_body = f"Log your habits for {today}:\n\n{log_url}"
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

    msg.attach(MIMEText(text_body, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        with smtplib.SMTP(config.smtp_host, config.smtp_port) as server:
            server.starttls()
            server.login(config.smtp_user, config.smtp_password)
            server.send_message(msg)
    except (smtplib.SMTPException, OSError) as e:
        logger.error("Failed to send daily email: %s", e)
