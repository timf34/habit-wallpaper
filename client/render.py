import platform
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Base dimensions (designed for 1920px width). Scaled at render time.
BASE_WIDTH = 1920
ROWS_PER_HABIT = 7  # days of week
COLS = 53  # weeks in a year

# Base values at 1x scale (multiplied by PANEL_SCALE for final size)
PANEL_SCALE = 1.3  # overall panel size multiplier
_BASE_CELL_SIZE = 5
_BASE_CELL_GAP = 1
_BASE_PADDING = 24
_BASE_LABEL_WIDTH = 90
_BASE_STREAK_WIDTH = 70
_BASE_HABIT_SPACING = 16
_BASE_MONTH_LABEL_HEIGHT = 16
_BASE_PANEL_BORDER_RADIUS = 20
_BASE_TITLE_HEIGHT = 30
_BASE_BLUR_RADIUS = 20
_BASE_TASKBAR_HEIGHT = 48  # Windows taskbar height at 1x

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

    # Scale all dimensions based on image width relative to 1920px baseline
    scale = (w / BASE_WIDTH) * PANEL_SCALE
    cell_size = round(_BASE_CELL_SIZE * scale)
    cell_gap = max(1, round(_BASE_CELL_GAP * scale))
    cell_step = cell_size + cell_gap
    grid_width = COLS * cell_step - cell_gap
    grid_height = ROWS_PER_HABIT * cell_step - cell_gap
    padding = round(_BASE_PADDING * scale)
    label_width = round(_BASE_LABEL_WIDTH * scale)
    streak_width = round(_BASE_STREAK_WIDTH * scale)
    habit_spacing = round(_BASE_HABIT_SPACING * scale)
    month_label_height = round(_BASE_MONTH_LABEL_HEIGHT * scale)
    border_radius = round(_BASE_PANEL_BORDER_RADIUS * scale)
    title_height = round(_BASE_TITLE_HEIGHT * scale)
    blur_radius = round(_BASE_BLUR_RADIUS * scale)
    scaled_margin = round(panel_margin * scale)

    font_label = _get_font(round(12 * scale))
    font_streak = _get_font(round(10 * scale))
    font_title = _get_font(round(16 * scale))
    font_month = _get_font(round(9 * scale))

    # Calculate panel dimensions
    content_width = label_width + grid_width + streak_width
    panel_w = content_width + padding * 2
    num_habits = len(habits)
    content_height = (
        title_height
        + num_habits * (grid_height + habit_spacing)
        + month_label_height
    )
    panel_h = content_height + padding * 2

    # Panel position (only bottom-right supported currently)
    # Account for taskbar height so panel sits above it
    taskbar_height = round(_BASE_TASKBAR_HEIGHT * (w / BASE_WIDTH))
    panel_x = w - panel_w - scaled_margin
    panel_y = h - panel_h - scaled_margin - taskbar_height

    # Extract and blur the region behind the panel for glassmorphism
    panel_region = bg.crop((panel_x, panel_y, panel_x + panel_w, panel_y + panel_h))
    blurred = panel_region.filter(ImageFilter.GaussianBlur(radius=blur_radius))

    # Create panel overlay with semi-transparent background
    overlay = Image.new("RGBA", (panel_w, panel_h), (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)

    # Draw rounded rectangle background
    overlay_draw.rounded_rectangle(
        [0, 0, panel_w - 1, panel_h - 1],
        radius=border_radius,
        fill=COLOR_PANEL_BG,
        outline=COLOR_PANEL_BORDER,
        width=max(1, round(scale)),
    )

    # Composite: blurred background + overlay
    panel_img = Image.new("RGBA", (panel_w, panel_h), (0, 0, 0, 0))
    mask = Image.new("L", (panel_w, panel_h), 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle(
        [0, 0, panel_w - 1, panel_h - 1],
        radius=border_radius,
        fill=255,
    )
    panel_img.paste(blurred, mask=mask)
    panel_img = Image.alpha_composite(panel_img, overlay)

    draw = ImageDraw.Draw(panel_img)

    # Title
    draw.text((padding, padding), "Daily Habits", fill=COLOR_TEXT, font=font_title)
    draw.text(
        (panel_w - padding - round(30 * scale), padding + round(3 * scale)),
        str(year),
        fill=COLOR_TEXT_FAINT,
        font=font_month,
    )

    streaks = compute_streaks(habits, entries, today=date.today())

    # Draw each habit row
    y_offset = padding + title_height
    for habit in habits:
        grid = _get_year_grid(habit, entries, year)

        # Habit label
        draw.text(
            (padding, y_offset + grid_height // 2 - round(6 * scale)),
            habit,
            fill=COLOR_TEXT_DIM,
            font=font_label,
        )

        # Streak count
        streak_text = f"{streaks[habit]}d streak"
        draw.text(
            (
                padding + label_width + grid_width + round(8 * scale),
                y_offset + grid_height // 2 - round(5 * scale),
            ),
            streak_text,
            fill=COLOR_TEXT_FAINT,
            font=font_streak,
        )

        # Heatmap grid
        grid_x_start = padding + label_width
        for row_idx, grid_row in enumerate(grid):
            for col_idx, val in enumerate(grid_row):
                if val is None:
                    continue
                x = grid_x_start + col_idx * cell_step
                y = y_offset + row_idx * cell_step
                color = COLOR_DONE if val else COLOR_EMPTY
                draw.rectangle(
                    [x, y, x + cell_size - 1, y + cell_size - 1], fill=color
                )

        y_offset += grid_height + habit_spacing

    # Month labels
    month_labels = _month_label_positions(year)
    grid_x_start = padding + label_width
    for col, label in month_labels:
        x = grid_x_start + col * cell_step
        draw.text((x, y_offset), label, fill=COLOR_TEXT_FAINT, font=font_month)

    # Paste panel onto background
    result = bg.copy()
    result.paste(panel_img, (panel_x, panel_y), panel_img)

    return result.convert("RGB")
