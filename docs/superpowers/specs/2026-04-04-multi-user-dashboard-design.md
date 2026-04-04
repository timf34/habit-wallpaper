# Multi-User Support & Web Dashboard

**Date:** 2026-04-04
**Status:** Approved

## Overview

Add multi-user support to habit-wallpaper so friends can sign up and use the hosted instance at habits.timfarrelly.com without deploying their own server. Users who only want the web experience (daily email + dashboard) need zero local setup. The wallpaper client remains an optional power-user feature.

## Goals

- Open signup flow for new users (email + custom habits)
- Per-user web dashboard with GitHub-style heatmaps and streak counts
- Minimal changes to existing single-user code paths
- Maintain the project as a clean open-source repo others can self-host

## Auth Model

Token-per-user. Each user gets a unique `secrets.token_urlsafe(32)` at signup. All endpoints authenticated via `?token=XXX` query parameter. No passwords, sessions, or cookies. Constant-time token comparison (existing `hmac.compare_digest` pattern).

## Database Schema

### New `users` table

```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT UNIQUE NOT NULL,
    token TEXT UNIQUE NOT NULL,
    habits TEXT NOT NULL,  -- JSON array e.g. '["exercise","reading"]'
    created_at TEXT NOT NULL  -- ISO 8601 timestamp
);
```

### Modified `entries` table

```sql
CREATE TABLE entries (
    user_id INTEGER NOT NULL REFERENCES users(id),
    date TEXT NOT NULL,
    habit TEXT NOT NULL,
    done BOOLEAN NOT NULL DEFAULT 0,
    PRIMARY KEY (user_id, date, habit)
);
```

### Migration

On first run with the new schema, `init_db()` detects the old schema (no `user_id` column) and:

1. Creates the `users` table
2. Reads the existing `auth_token` from config (passed as a migration parameter)
3. Inserts the existing user as user #1 with that token, habits from config, and email from config
4. Recreates the `entries` table with `user_id`, migrating all existing rows to user #1

## Server Config Changes

`config.json` slims down to server-global settings only:

```json
{
    "server_url": "https://habits.timfarrelly.com",
    "resend_api_key": "re_...",
    "email_from": "habits@habits.timfarrelly.com",
    "email_send_hour": 20
}
```

Per-user fields (`habits`, `email_to`, `auth_token`) move to the `users` table.

`ServerConfig` dataclass updated to remove per-user fields. A helper function or the DB layer resolves user context from the token.

## Client Config

Unchanged. The client config has `server_url`, `auth_token`, `background_image`, `panel_position`, `panel_margin`. The `/data` endpoint returns the user's habits and entries based on their token.

## Endpoints

| Endpoint | Method | Auth | Description |
|---|---|---|---|
| `/signup` | GET | None | Signup form page |
| `/signup` | POST | Rate limited | Create account, redirect to welcome page |
| `/welcome` | GET | Token | One-time page showing token, dashboard link, setup instructions |
| `/dashboard` | GET | Token | Heatmap grids + current streaks per habit |
| `/log/{date}` | GET | Token | Habit logging form (existing, modified for multi-user) |
| `/log/{date}` | POST | Token | Submit habit log (existing, modified for multi-user) |
| `/data` | GET | Token | JSON API for wallpaper client (existing, modified for multi-user) |
| `/success` | GET | Token | Post-log confirmation (existing, unchanged) |

## Signup Flow

1. User visits `/signup`
2. Enters email and comma-separated habit names
3. Server validates input, checks rate limit, checks email uniqueness
4. Creates user with generated token, stores habits as JSON array
5. Redirects to `/welcome?token=XXX`

### Rate Limiting

- IP-based, signup endpoint only
- Max 3 signups per IP per hour
- In-memory dict (resets on server restart)
- Returns 429 with friendly message if exceeded

## Welcome Page (`/welcome?token=XXX`)

Displayed once after signup. Shows:

1. "You're signed up!" confirmation
2. The user's token with a copy button
3. Link to their dashboard (`/dashboard?token=XXX`)
4. Link to today's log page
5. Brief wallpaper client setup instructions (clone https://github.com/timf34/habit-wallpaper, create `~/.habit-wallpaper/config.json` with token + server URL + background image path, set up scheduled task)

## Web Dashboard (`/dashboard?token=XXX`)

Single page showing:

- Header with "Habit Wallpaper" and user's email
- One GitHub-style heatmap grid per habit (53 weeks x 7 days, current year)
- Current streak count next to each habit name
- Month labels along the bottom of each grid
- Quick link to today's log page at the top
- Dark theme matching existing log.html style
- Pure HTML/CSS rendering (colored div cells in CSS grid)

Color scheme matches the wallpaper renderer: green (#4ade80) for done, near-transparent for empty.

## Email Scheduler Changes

The daily email job (APScheduler) changes from sending to one configured email to:

1. Query all users from the DB
2. For each user, send an email with their personal token in the log link
3. Log failures per-user but continue sending to remaining users
4. No changes to email template content

Resend free tier: 3,000 emails/month (supports ~100 users at 1 email/day).

## Templates

### New templates

- `signup.html` — email input, comma-separated habits input, privacy disclaimer, submit button
- `welcome.html` — token display, dashboard link, wallpaper setup instructions
- `dashboard.html` — heatmap grids, streak counts, log link

### Modified templates

- `log.html` — no structural changes, just receives user-specific data from the updated endpoint

### Existing (unchanged)

- `success.html`

## Privacy Disclaimer (on signup page)

> "This is a hobby project. Your data (email and habit names) is stored on a personal server. Don't use sensitive information as habit names. The operator can see all data."

## Error Handling

- Duplicate email on signup: friendly error message on the form
- Invalid/expired token: 403 as today
- Rate limit exceeded: 429 with "Too many signups, try again later"
- Email send failure: log and continue to next user

## Testing

- Existing tests updated for multi-user DB schema (pass user_id)
- New tests for: signup (success, duplicate email, rate limit), welcome page, dashboard rendering, multi-user data isolation (user A can't see user B's data)
