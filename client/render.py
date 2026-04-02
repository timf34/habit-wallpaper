import platform
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Grid constants
CELL_SIZE = 5
CELL_GAP = 1
CELL_STEP = CELL_SIZE + CELL_GAP
ROWS_PER_HABIT = 7  # days of week
COLS = 53  # weeks in a year
GRID_WIDTH = COLS * CELL_STEP - CELL_GAP
GRID_HEIGHT = ROWS_PER_HABIT * CELL_STEP - CELL_GAP

# Panel constants
PADDING = 24
LABEL_WIDTH = 90
STREAK_WIDTH = 70
HABIT_SPACING = 16
MONTH_LABEL_HEIGHT = 16
PANEL_BORDER_RADIUS = 20

# Colors (RGBA tuples)
COLOR_EMPTY = (255, 255, 255, 15)
COLOR_DONE = (74, 222, 128, 217)
COLOR_PANEL_BG = (255, 255, 255, 30)
COLOR_PANEL_BORDER = (255, 255, 255, 51)
COLOR_TEXT = (255, 255, 255, 200)
COLOR_TEXT_DIM = (255, 255, 255, 100)
COLOR_TEXT_FAINT = (255, 255, 255, 60)


def _get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Get a system font, falling back to default if none found.

    Args:
        size: Font size in points.

    Returns:
        A loaded font instance.
    """
    system = platform.system()
    candidates: dict[str, list[str]] = {
        "Windows": [
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ],
        "Darwin": [
            "/System/Library/Fonts/Helvetica.ttc",
            "/Library/Fonts/Arial.ttf",
        ],
        "Linux": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
        ],
    }
    for path in candidates.get(system, []):
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def compute_streaks(
    habits: list[str],
    entries: dict[str, dict[str, bool]],
    *,
    today: date | None = None,
) -> dict[str, int]:
    """Compute current streak for each habit counting backwards from today.

    Args:
        habits: List of habit names.
        entries: Dict mapping date strings to habit -> done dicts.
        today: Override for today's date (for testing).

    Returns:
        Dict mapping habit name to current streak count.
    """
    if today is None:
        today = date.today()
    result: dict[str, int] = {}
    for habit in habits:
        streak = 0
        day = today
        while True:
            day_str = day.isoformat()
            day_entries = entries.get(day_str, {})
            if day_entries.get(habit):
                streak += 1
                day -= timedelta(days=1)
            else:
                break
        result[habit] = streak
    return result


def _get_year_grid(
    habit: str,
    entries: dict[str, dict[str, bool]],
    year: int,
) -> list[list[bool | None]]:
    """Build a 7xN grid of habit completion for the year.

    Returns a list of 7 rows, each containing up to 53 values.
    None means the cell is outside the year. True/False = done/not done.

    Args:
        habit: The habit name to build the grid for.
        entries: Dict mapping date strings to habit -> done dicts.
        year: The year to build the grid for.

    Returns:
        A 7-row grid where each row is a day of the week.
    """
    jan1 = date(year, 1, 1)
    dec31 = date(year, 12, 31)
    start_weekday = jan1.weekday()  # 0=Monday

    grid: list[list[bool | None]] = [[] for _ in range(7)]

    # Pad the first week with None for days before Jan 1
    for row_idx in range(start_weekday):
        grid[row_idx].append(None)

    day = jan1
    while day <= dec31:
        row_idx = day.weekday()
        day_str = day.isoformat()
        done = entries.get(day_str, {}).get(habit, False)
        grid[row_idx].append(done)
        day += timedelta(days=1)

    # Pad to make all rows same length
    max_cols = max(len(r) for r in grid)
    for r in grid:
        while len(r) < max_cols:
            r.append(None)

    return grid


def _month_label_positions(year: int) -> list[tuple[int, str]]:
    """Get x-offsets for month labels.

    Args:
        year: The year to compute month positions for.

    Returns:
        List of (column_index, month_abbreviation) tuples.
    """
    jan1 = date(year, 1, 1)
    start_weekday = jan1.weekday()
    labels: list[tuple[int, str]] = []
    months = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
    ]
    for month_idx in range(12):
        month_num = month_idx + 1
        first_of_month = date(year, month_num, 1)
        day_of_year = (first_of_month - jan1).days
        col = (day_of_year + start_weekday) // 7
        labels.append((col, months[month_idx]))
    return labels


def render_wallpaper(
    background_path: Path,
    habits: list[str],
    entries: dict[str, dict[str, bool]],
    panel_position: str = "bottom-right",
    panel_margin: int = 40,
) -> Image.Image:
    """Render the wallpaper with glassmorphism habit heatmap panel.

    Args:
        background_path: Path to the background image file.
        habits: List of habit names.
        entries: Dict mapping date strings to habit -> done dicts.
        panel_position: Where to place the panel (only "bottom-right" supported).
        panel_margin: Margin from screen edge in pixels.

    Returns:
        The composed wallpaper as a PIL Image.
    """
    year = date.today().year
    bg = Image.open(background_path).convert("RGBA")
    w, h = bg.size

    font_label = _get_font(12)
    font_streak = _get_font(10)
    font_title = _get_font(16)
    font_month = _get_font(9)

    # Calculate panel dimensions
    content_width = LABEL_WIDTH + GRID_WIDTH + STREAK_WIDTH
    panel_w = content_width + PADDING * 2
    num_habits = len(habits)
    content_height = (
        30  # title + year row
        + num_habits * (GRID_HEIGHT + HABIT_SPACING)
        + MONTH_LABEL_HEIGHT
    )
    panel_h = content_height + PADDING * 2

    # Panel position
    if panel_position == "bottom-right":
        panel_x = w - panel_w - panel_margin
        panel_y = h - panel_h - panel_margin
    else:
        panel_x = w - panel_w - panel_margin
        panel_y = h - panel_h - panel_margin

    # Extract and blur the region behind the panel for glassmorphism
    panel_region = bg.crop((panel_x, panel_y, panel_x + panel_w, panel_y + panel_h))
    blurred = panel_region.filter(ImageFilter.GaussianBlur(radius=20))

    # Create panel overlay with semi-transparent background
    overlay = Image.new("RGBA", (panel_w, panel_h), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)

    # Draw rounded rectangle background
    overlay_draw.rounded_rectangle(
        [0, 0, panel_w - 1, panel_h - 1],
        radius=PANEL_BORDER_RADIUS,
        fill=COLOR_PANEL_BG,
        outline=COLOR_PANEL_BORDER,
        width=1,
    )

    # Composite: blurred background + overlay
    panel_img = Image.new("RGBA", (panel_w, panel_h), (0, 0, 0, 0))
    mask = Image.new("L", (panel_w, panel_h), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle(
        [0, 0, panel_w - 1, panel_h - 1],
        radius=PANEL_BORDER_RADIUS,
        fill=255,
    )
    panel_img.paste(blurred, mask=mask)
    panel_img = Image.alpha_composite(panel_img, overlay)

    draw = ImageDraw.Draw(panel_img)

    # Title
    draw.text((PADDING, PADDING), "Daily Habits", fill=COLOR_TEXT, font=font_title)
    draw.text(
        (panel_w - PADDING - 30, PADDING + 3),
        str(year),
        fill=COLOR_TEXT_FAINT,
        font=font_month,
    )

    streaks = compute_streaks(habits, entries, today=date.today())

    # Draw each habit row
    y_offset = PADDING + 30
    for habit in habits:
        grid = _get_year_grid(habit, entries, year)

        # Habit label
        draw.text(
            (PADDING, y_offset + GRID_HEIGHT // 2 - 6),
            habit,
            fill=COLOR_TEXT_DIM,
            font=font_label,
        )

        # Streak count
        streak_text = f"{streaks[habit]}d streak"
        draw.text(
            (PADDING + LABEL_WIDTH + GRID_WIDTH + 8, y_offset + GRID_HEIGHT // 2 - 5),
            streak_text,
            fill=COLOR_TEXT_FAINT,
            font=font_streak,
        )

        # Heatmap grid
        grid_x_start = PADDING + LABEL_WIDTH
        for row_idx, grid_row in enumerate(grid):
            for col_idx, val in enumerate(grid_row):
                if val is None:
                    continue
                x = grid_x_start + col_idx * CELL_STEP
                y = y_offset + row_idx * CELL_STEP
                color = COLOR_DONE if val else COLOR_EMPTY
                draw.rectangle(
                    [x, y, x + CELL_SIZE - 1, y + CELL_SIZE - 1], fill=color
                )

        y_offset += GRID_HEIGHT + HABIT_SPACING

    # Month labels
    month_labels = _month_label_positions(year)
    grid_x_start = PADDING + LABEL_WIDTH
    for col, label in month_labels:
        x = grid_x_start + col * CELL_STEP
        draw.text((x, y_offset), label, fill=COLOR_TEXT_FAINT, font=font_month)

    # Paste panel onto background
    result = bg.copy()
    result.paste(panel_img, (panel_x, panel_y), panel_img)

    return result.convert("RGB")
