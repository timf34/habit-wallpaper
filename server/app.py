import hmac
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from server.config import ServerConfig, load_config
from server.db import get_entries_for_date, get_entries_for_year, init_db, upsert_entry

_TEMPLATES_DIR = Path(__file__).parent / "templates"


def _check_token(token: str, expected: str) -> None:
    """Verify the auth token using constant-time comparison.

    Args:
        token: The token provided in the request.
        expected: The expected token from configuration.

    Raises:
        HTTPException: If the token does not match.
    """
    if not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=403, detail="Forbidden")


def create_app(config: ServerConfig, db_path: Path) -> FastAPI:
    """Create and configure the FastAPI application.

    Args:
        config: Server configuration.
        db_path: Path to the SQLite database file.

    Returns:
        Configured FastAPI application.
    """
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger

    from server.email import send_daily_email

    scheduler = BackgroundScheduler()
    scheduler.add_job(
        send_daily_email,
        trigger=CronTrigger(hour=config.email_send_hour, minute=0),
        args=[config],
        id="daily_email",
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        """Manage scheduler lifecycle."""
        scheduler.start()
        yield
        scheduler.shutdown()

    app = FastAPI(lifespan=lifespan)
    templates = Jinja2Templates(directory=str(_TEMPLATES_DIR))
    conn = init_db(db_path)

    @app.get("/log/{date}", response_class=HTMLResponse)
    async def get_log(request: Request, date: str, token: str = Query()) -> HTMLResponse:
        """Serve the habit logging form for a given date."""
        _check_token(token, config.auth_token)
        existing = get_entries_for_date(conn, date)
        return templates.TemplateResponse(
            request,
            "log.html",
            {
                "date": date,
                "habits": config.habits,
                "existing": existing,
                "token": token,
            },
        )

    @app.post("/log/{date}")
    async def post_log(request: Request, date: str, token: str = Query()) -> RedirectResponse:
        """Process the habit logging form submission."""
        _check_token(token, config.auth_token)
        form_data = await request.form()
        for habit in config.habits:
            done = habit in form_data
            upsert_entry(conn, date, habit, done=done)
        return RedirectResponse(
            url=f"/success?token={token}",
            status_code=303,
        )

    @app.get("/success", response_class=HTMLResponse)
    async def success(request: Request, token: str = Query()) -> HTMLResponse:
        """Show the success page after logging habits."""
        _check_token(token, config.auth_token)
        return templates.TemplateResponse(request, "success.html")

    @app.get("/data", response_class=JSONResponse)
    async def get_data(token: str = Query()) -> JSONResponse:
        """Return habit data for the current year as JSON."""
        _check_token(token, config.auth_token)
        current_year = datetime.now().year
        entries = get_entries_for_year(conn, current_year)
        return JSONResponse(
            content={
                "habits": config.habits,
                "entries": entries,
            }
        )

    return app


def main() -> None:
    """Run the server using uvicorn."""
    import uvicorn

    config = load_config(Path("config.json"))
    app = create_app(config, db_path=Path("habits.db"))
    uvicorn.run(app, host="0.0.0.0", port=8000)
