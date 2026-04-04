# Habit Wallpaper

<p align="center">
  <img src="assets/image.png" width="600" />
</p>

Track daily habits with a GitHub-style heatmap rendered directly on your desktop wallpaper.

A daily email sends you a link. Click it, check the habits you completed, and your wallpaper updates automatically with a glassmorphism overlay showing your progress.

![Habit Wallpaper](https://img.shields.io/badge/python-3.12+-blue) ![License](https://img.shields.io/badge/license-MIT-green)

## How It Works

1. Sign up at your server's `/signup` page (or self-host your own)
2. Get a daily email with a link to log your habits
3. View your progress on the web dashboard at `/dashboard`
4. Optionally, set up the local client to render the heatmap on your desktop wallpaper

Works on **Windows**, **macOS**, and **Linux** (GNOME).

## Quick Start (Using Someone's Server)

If someone is already hosting this for you:

1. Sign up at their `/signup` page
2. Save your token from the welcome page
3. You'll start getting daily emails — that's it!

For the optional desktop wallpaper, see [Client Setup](#client-your-laptop) below.

## Self-Hosting

### Prerequisites

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) package manager
- A VPS (e.g., DigitalOcean droplet)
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

4. Set up nginx with HTTPS:

   ```bash
   sudo cp deploy/nginx-habits /etc/nginx/sites-available/habits
   sudo ln -s /etc/nginx/sites-available/habits /etc/nginx/sites-enabled/
   # Edit /etc/nginx/sites-available/habits - set your domain
   sudo nginx -t && sudo systemctl reload nginx
   sudo certbot --nginx -d habits.yourdomain.com
   ```

5. Set up the systemd service:

   ```bash
   sudo cp deploy/habit-wallpaper.service /etc/systemd/system/
   # Edit the service file - set the correct paths for your installation
   sudo systemctl enable --now habit-wallpaper
   ```

6. Visit `https://habits.yourdomain.com/signup` to create your account.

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
   ```

   Create `~/.habit-wallpaper/config.json`:
   ```json
   {
     "server_url": "https://habits.yourdomain.com",
     "auth_token": "your-token-from-signup",
     "background_image": "/path/to/your/photo.jpg",
     "panel_position": "top-right",
     "panel_margin": 40
   }
   ```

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

### Server Config (`config.json`)

| Field | Description |
|---|---|
| `server_url` | Your server's URL (e.g., `https://habits.yourdomain.com`) |
| `resend_api_key` | Your [Resend](https://resend.com) API key |
| `email_from` | Sender email on your verified domain (e.g., `habits@yourdomain.com`) |
| `email_send_hour` | Hour (0-23, UTC) to send the daily email |

### Client Config (`~/.habit-wallpaper/config.json`)

| Field | Description |
|---|---|
| `server_url` | Your server's URL |
| `auth_token` | Your personal token (from signup) |
| `background_image` | Path to your wallpaper background photo |
| `panel_position` | Panel placement: `top-right`, `top-left`, `bottom-right`, `bottom-left` |
| `panel_margin` | Pixels from screen edge (default: `40`) |

## Multi-User

The server supports multiple users out of the box. Anyone can sign up at `/signup` with their email and a comma-separated list of habits. Each user gets:

- A unique auth token
- Daily emails with a personal log link
- A web dashboard at `/dashboard` with heatmaps and streak counts
- Optional desktop wallpaper via the local client

Signup is rate-limited (3 per IP per hour). A privacy disclaimer is shown at signup.

## License

MIT
