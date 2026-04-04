from datetime import date, timedelta


def compute_streak(habit: str, entries: dict[str, dict[str, bool]]) -> int:
    """Compute the current streak for a habit.

    Counts consecutive days ending at today (or yesterday if today not logged).

    Args:
        habit: The habit name.
        entries: Year entries dict mapping date -> {habit: done}.

    Returns:
        Number of consecutive days.
    """
    today = date.today()
    streak = 0
    day = today
    while True:
        day_str = day.isoformat()
        if day_str in entries and entries[day_str].get(habit):
            streak += 1
            day -= timedelta(days=1)
        else:
            break
    return streak


def build_heatmap_grid(
    habit: str,
    entries: dict[str, dict[str, bool]],
    year: int,
) -> list[str]:
    """Build a flat list of CSS class names for a 53x7 heatmap grid.

    Grid is column-major (each column is a week, top-to-bottom = Mon-Sun).
    Cells are: 'cell-done', 'cell-empty', or 'cell-future'.

    Args:
        habit: The habit name.
        entries: Year entries dict mapping date -> {habit: done}.
        year: The year to render.

    Returns:
        List of 371 CSS class strings (53 columns x 7 rows).
    """
    today = date.today()
    jan1 = date(year, 1, 1)
    start_weekday = jan1.weekday()

    grid: list[str] = []
    for week in range(53):
        for day_of_week in range(7):
            day_offset = week * 7 + day_of_week - start_weekday
            day = jan1 + timedelta(days=day_offset)
            if day.year != year or day > today:
                grid.append("cell-future")
            else:
                day_str = day.isoformat()
                if day_str in entries and entries[day_str].get(habit):
                    grid.append("cell-done")
                else:
                    grid.append("cell-empty")
    return grid


def build_month_labels(year: int) -> list[str]:
    """Build month labels aligned to the 53-column heatmap grid.

    Args:
        year: The year to render.

    Returns:
        List of 53 strings. Each is a month abbreviation or empty string.
    """
    jan1 = date(year, 1, 1)
    start_weekday = jan1.weekday()
    labels: list[str] = []
    last_month = -1
    for week in range(53):
        day_offset = week * 7 - start_weekday
        day = jan1 + timedelta(days=day_offset)
        if day.year == year and day.month != last_month:
            labels.append(day.strftime("%b"))
            last_month = day.month
        else:
            labels.append("")
    return labels
