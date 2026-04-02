# Habit Wallpaper

<p align="center">
  <img src="assets/image.png" width="600" />
</p>

Track daily habits with a GitHub-style heatmap rendered directly on your desktop wallpaper.

A daily email sends you a link. Click it, check the habits you completed, and your wallpaper updates automatically with a glassmorphism overlay showing your progress.

![Habit Wallpaper](https://img.shields.io/badge/python-3.12+-blue) ![License](https://img.shields.io/badge/license-MIT-green)

## How It Works

1. A server sends you a daily email with a link
2. You click the link and check off your completed habits
3. A local client fetches your data and renders a heatmap onto your wallpaper
4. Your desktop background updates with your progress

Works on **Windows**, **macOS**, and **Linux** (GNOME).

## Architecture

```
 Your Laptop                          Your VPS
 ┌─────────────────┐                  ┌─────────────────────┐
 │  Client          │  ── GET /data ─> │  FastAPI Server      │
 │  (Pillow render) │ <── JSON ──────  │  (SQLite + Resend)   │
 │  Set wallpaper   │                  │  Sends daily email   │
 └─────────────────┘                  └─────────────────────┘
```

## Setup

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager
- A VPS (e.g., DigitalOcean droplet) for the server
- A domain name pointed at your VPS
- A [Resend](https://resend.com) account with a verified domain

### Server

1. Clone this repo onto your VPS:

   ```bash
   git clone https://github.com/timf34/habit-wallpaper.git
   cd habit-wallpaper
   ```

2. Install dependencies:

   ```bash
   uv sync --extra server
   ```

3. Create your config:

   ```bash
   cp config.example.json config.json
   ```

   Edit `config.json` with your settings (see [Configuration](#configuration) below).

4. Generate a random auth token:

   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```

5. Set up nginx with HTTPS:

   ```bash
   sudo cp deploy/nginx-habits /etc/nginx/sites-available/habits
   sudo ln -s /etc/nginx/sites-available/habits /etc/nginx/sites-enabled/
   # Edit /etc/nginx/sites-available/habits - set your domain
   sudo nginx -t && sudo systemctl reload nginx
   sudo certbot --nginx -d habits.yourdomain.com
   ```

6. Set up the systemd service:

   ```bash
   sudo cp deploy/habit-wallpaper.service /etc/systemd/system/
   # Edit the service file - set the correct paths for your installation
   sudo systemctl enable --now habit-wallpaper
   ```

### Client (Your Laptop)

1. Clone this repo:

   ```bash
   git clone https://github.com/timf34/habit-wallpaper.git
   cd habit-wallpaper
   ```

2. Install client dependencies:

   ```bash
   uv sync --extra client
   ```

3. Create your config:

   ```bash
   mkdir -p ~/.habit-wallpaper
   cp config.example.json ~/.habit-wallpaper/config.json
   ```

   Edit `~/.habit-wallpaper/config.json` with your server URL, auth token, and background image path.

4. Test it:

   ```bash
   uv run python -m client.main
   ```

5. Set up automatic updates:

   **Windows** (Task Scheduler):
   ```cmd
   schtasks /create /tn "HabitWallpaper" /tr "cmd /c cd /d C:\path\to\habit-wallpaper && .venv\Scripts\python.exe -m client.main" /sc minute /mo 30 /f
   ```

   **macOS** (launchd):

   Create `~/Library/LaunchAgents/com.habit-wallpaper.plist`:
   ```xml
   <?xml version="1.0" encoding="UTF-8"?>
   <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
   <plist version="1.0">
   <dict>
       <key>Label</key>
       <string>com.habit-wallpaper</string>
       <key>ProgramArguments</key>
       <array>
           <string>/bin/bash</string>
           <string>-c</string>
           <string>cd /path/to/habit-wallpaper && .venv/bin/python -m client.main</string>
       </array>
       <key>StartInterval</key>
       <integer>1800</integer>
       <key>RunAtLoad</key>
       <true/>
   </dict>
   </plist>
   ```

   Then load it:
   ```bash
   launchctl load ~/Library/LaunchAgents/com.habit-wallpaper.plist
   ```

   **Linux** (cron):
   ```bash
   crontab -e
   # Add: */30 * * * * cd /path/to/habit-wallpaper && .venv/bin/python -m client.main
   ```

## Configuration

Edit `config.json` -- all fields:

| Field | Description |
|---|---|
| `habits` | List of habit names (any strings you want) |
| `email_to` | Your email address (where daily emails are sent) |
| `email_send_hour` | Hour (0-23, UTC) to send the daily email |
| `auth_token` | Secret token for API auth (generate a random one) |
| `server_url` | Your server's URL (e.g., `https://habits.yourdomain.com`) |
| `resend_api_key` | Your [Resend](https://resend.com) API key |
| `email_from` | Sender email on your verified domain (e.g., `habits@yourdomain.com`) |
| `background_image` | Path to your wallpaper background photo |
| `panel_position` | Panel placement: `top-right`, `top-left`, `bottom-right`, `bottom-left` |
| `panel_margin` | Pixels from screen edge (default: `40`) |

## Adding a Habit

Add the habit name to the `habits` list in your server's `config.json` and restart the service. The email form and wallpaper will automatically include it.

