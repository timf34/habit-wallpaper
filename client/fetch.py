from dataclasses import dataclass

import httpx

from client.config import ClientConfig


@dataclass
class HabitData:
    """Habit data fetched from the server."""

    habits: list[str]
    entries: dict[str, dict[str, bool]]


def fetch_habit_data(config: ClientConfig) -> HabitData:
    """Fetch habit data from the server API.

    Args:
        config: Client configuration with server URL and auth token.

    Returns:
        HabitData with habits list and entries dict.

    Raises:
        httpx.HTTPStatusError: If the server returns an error.
    """
    url = f"{config.server_url}/data"
    response = httpx.get(url, params={"token": config.auth_token}, timeout=30)
    response.raise_for_status()
    data = response.json()
    return HabitData(habits=data["habits"], entries=data["entries"])
