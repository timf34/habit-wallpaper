from datetime import date
from pathlib import Path

from PIL import Image

from client.render import compute_streaks, render_wallpaper


def _make_bg(tmp_path: Path, width: int = 1920, height: int = 1080) -> Path:
    img = Image.new("RGB", (width, height), color=(30, 60, 90))
    path = tmp_path / "bg.jpg"
    img.save(path)
    return path


def test_render_produces_image(tmp_path: Path) -> None:
    bg = _make_bg(tmp_path)
    habits = ["exercise", "reading"]
    entries: dict[str, dict[str, bool]] = {
        "2026-04-01": {"exercise": True, "reading": False},
    }
    result = render_wallpaper(
        background_path=bg,
        habits=habits,
        entries=entries,
        panel_position="bottom-right",
        panel_margin=40,
    )
    assert isinstance(result, Image.Image)
    assert result.size == (1920, 1080)


def test_render_with_no_entries(tmp_path: Path) -> None:
    bg = _make_bg(tmp_path)
    result = render_wallpaper(
        background_path=bg,
        habits=["exercise"],
        entries={},
        panel_position="bottom-right",
        panel_margin=40,
    )
    assert isinstance(result, Image.Image)


def test_compute_streaks() -> None:
    entries = {
        "2026-04-02": {"exercise": True},
        "2026-04-01": {"exercise": True},
        "2026-03-31": {"exercise": True},
        "2026-03-30": {"exercise": False},
    }
    streaks = compute_streaks(["exercise"], entries, today=date(2026, 4, 2))
    assert streaks["exercise"] == 3


def test_compute_streaks_broken() -> None:
    entries = {
        "2026-04-02": {"exercise": True},
        "2026-04-01": {"exercise": False},
        "2026-03-31": {"exercise": True},
    }
    streaks = compute_streaks(["exercise"], entries, today=date(2026, 4, 2))
    assert streaks["exercise"] == 1
