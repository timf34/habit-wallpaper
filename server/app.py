import secrets
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from server.config import ServerConfig, load_config
from server.dashboard import build_heatmap_grid, build_month_labels, compute_streak
from server.db import (
    count_users,
    create_user,
    get_entries_for_date,
    get_entries_for_year,
    get_user_by_token,
    init_db,
    migrate_single_user,
    update_user_habits,
    upsert_entry,
)
from server.rate_limit import RateLimiter

_TEMPLATES_DIR = Path(__file__).parent / "templates"


def _validate_date(date_str: str) -> None:
    """Validate that a date string is in YYYY-MM-DD format.

    Args:
        date_str: The date string to validate.

    Raises:
        HTTPException: If the date format is invalid.
    """
    try:
        datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.")


def _get_user_or_403(conn, token: str) -> dict:
    """Look up a user by token or raise 403.

    Args:
        conn: Database connection.
        token: Auth token from query parameter.

    Returns:
        User dict.

    Raises:
        HTTPException: If the token is invalid.
    """
    user = get_user_by_token(conn, token)
    if user is None:
        raise HTTPException(status_code=403, detail="Forbidden")
    return user


def create_app(
    config: ServerConfig | None = None,
    db_path: Path | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application.

    Args:
        config: Server configuration. If None, loads from config.json in cwd.
        db_path: Path to SQLite database. Defaults to habits.db in cwd.

    Returns:
        Configured FastAPI application.
    """
    if config is None:
        config = load_config(Path("config.json"))
    if db_path is None:
        db_path = Path("habits.db")

    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger

    from server.email import send_all_daily_emails

    conn = init_db(db_path)

    # Run migration if old single-user data exists
    if config.migrate_token:
        migrate_single_user(
            conn,
            email=config.migrate_email,
            token=config.migrate_token,
            habits=config.migrate_habits,
        )

    scheduler = BackgroundScheduler()
    scheduler.add_job(
        send_all_daily_emails,
        trigger=CronTrigger(hour=config.email_send_hour, minute=0),
        args=[config, conn],
        id="daily_email",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        scheduler.start()
        yield
        scheduler.shutdown()

    app = FastAPI(lifespan=lifespan)
    templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))
    signup_limiter = RateLimiter(max_requests=3, window_seconds=3600)

    # --- Signup ---

    @app.get("/signup", response_class=HTMLResponse)
    async def get_signup(request: Request) -> HTMLResponse:
        """Serve the signup form."""
        user_count = count_users(conn)
        is_full = user_count >= 100
        return templates.TemplateResponse(
            request, "signup.html",
            {"user_count": user_count, "is_full": is_full},
        )

    @app.post("/signup", response_model=None)
    async def post_signup(request: Request) -> HTMLResponse | RedirectResponse:
        """Process signup form submission."""
        client_ip = request.client.host if request.client else "unknown"
        if not signup_limiter.is_allowed(client_ip):
            raise HTTPException(status_code=429, detail="Too many signups. Try again later.")

        user_count = count_users(conn)
        if user_count >= 100:
            return templates.TemplateResponse(
                request,
                "signup.html",
                {"error": "We've reached our free tier limit (100 users). Thanks for your interest!",
                 "user_count": user_count, "is_full": True},
            )

        form = await request.form()
        email = str(form.get("email", "")).strip()
        habits_raw = str(form.get("habits", "")).strip()

        if not email or not habits_raw:
            return templates.TemplateResponse(
                request,
                "signup.html",
                {"error": "Email and habits are required.",
                 "email_value": email, "habits_value": habits_raw,
                 "user_count": user_count, "is_full": False},
            )

        habits = [h.strip() for h in habits_raw.split(",") if h.strip()]
        if not habits:
            return templates.TemplateResponse(
                request,
                "signup.html",
                {"error": "Enter at least one habit.",
                 "email_value": email, "habits_value": habits_raw,
                 "user_count": user_count, "is_full": False},
            )

        token = secrets.token_urlsafe(32)
        try:
            create_user(conn, email=email, token=token, habits=habits)
        except ValueError:
            return templates.TemplateResponse(
                request,
                "signup.html",
                {"error": "That email is already registered.",
                 "email_value": email, "habits_value": habits_raw,
                 "user_count": user_count, "is_full": False},
            )

        return RedirectResponse(url=f"/welcome?token={token}", status_code=303)

    # --- Welcome ---

    @app.get("/welcome", response_class=HTMLResponse)
    async def get_welcome(request: Request, token: str = Query()) -> HTMLResponse:
        """Show the post-signup welcome page with token and instructions."""
        user = _get_user_or_403(conn, token)
        today = date.today().isoformat()
        return templates.TemplateResponse(
            request,
            "welcome.html",
            {"email": user["email"], "token": token,
             "today": today, "server_url": config.server_url},
        )

    # --- Settings ---

    @app.get("/settings", response_class=HTMLResponse)
    async def get_settings(request: Request, token: str = Query()) -> HTMLResponse:
        """Show the settings page for editing habits."""
        user = _get_user_or_403(conn, token)
        habits_str = ", ".join(user["habits"])
        return templates.TemplateResponse(
            request,
            "settings.html",
            {"token": token, "habits_value": habits_str},
        )

    @app.post("/settings", response_model=None)
    async def post_settings(request: Request, token: str = Query()) -> HTMLResponse | RedirectResponse:
        """Update user habits."""
        user = _get_user_or_403(conn, token)
        form = await request.form()
        habits_raw = str(form.get("habits", "")).strip()
        habits = [h.strip() for h in habits_raw.split(",") if h.strip()]
        if not habits:
            return templates.TemplateResponse(
                request,
                "settings.html",
                {"token": token, "habits_value": habits_raw,
                 "error": "Enter at least one habit."},
            )
        update_user_habits(conn, user["id"], habits)
        return RedirectResponse(url=f"/dashboard?token={token}", status_code=303)

    # --- Dashboard ---

    @app.get("/dashboard", response_class=HTMLResponse)
    async def get_dashboard(request: Request, token: str = Query()) -> HTMLResponse:
        """Show the user's habit dashboard with heatmaps and streaks."""
        user = _get_user_or_403(conn, token)
        current_year = datetime.now().year
        entries = get_entries_for_year(conn, user["id"], current_year)

        habits_data = []
        for habit in user["habits"]:
            grid = build_heatmap_grid(habit, entries, current_year)
            streak = compute_streak(habit, entries)
            habits_data.append((habit, grid, streak))

        month_labels = build_month_labels(current_year)
        today = date.today().isoformat()

        return templates.TemplateResponse(
            request,
            "dashboard.html",
            {"email": user["email"], "token": token, "today": today,
             "habits_data": habits_data, "month_labels": month_labels},
        )

    # --- Log (existing, updated for multi-user) ---

    @app.get("/log/{date}", response_class=HTMLResponse)
    async def get_log(request: Request, date: str, token: str = Query()) -> HTMLResponse:
        """Serve the habit logging form for a given date."""
        user = _get_user_or_403(conn, token)
        _validate_date(date)
        existing = get_entries_for_date(conn, user["id"], date)
        return templates.TemplateResponse(
            request,
            "log.html",
            {"date": date, "habits": user["habits"],
             "existing": existing, "token": token},
        )

    @app.post("/log/{date}")
    async def post_log(request: Request, date: str, token: str = Query()) -> RedirectResponse:
        """Process the habit logging form submission."""
        user = _get_user_or_403(conn, token)
        _validate_date(date)
        form_data = await request.form()
        for habit in user["habits"]:
            done = habit in form_data
            upsert_entry(conn, user["id"], date, habit, done=done)
        return RedirectResponse(url=f"/success?token={token}", status_code=303)

    # --- Success ---

    @app.get("/success", response_class=HTMLResponse)
    async def success(request: Request, token: str = Query()) -> HTMLResponse:
        """Show the success page after logging habits."""
        _get_user_or_403(conn, token)
        return templates.TemplateResponse(request, "success.html")

    # --- Data API ---

    @app.get("/data", response_class=JSONResponse)
    async def get_data(token: str = Query()) -> JSONResponse:
        """Return habit data for the current year as JSON."""
        user = _get_user_or_403(conn, token)
        current_year = datetime.now().year
        entries = get_entries_for_year(conn, user["id"], current_year)
        return JSONResponse(content={"habits": user["habits"], "entries": entries})

    return app


def main() -> None:
    """Run the server using uvicorn."""
    import uvicorn

    uvicorn.run("server.app:create_app", factory=True, host="0.0.0.0", port=8000)
