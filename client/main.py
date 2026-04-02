import tempfile
from pathlib import Path

from client.config import ClientConfig, load_client_config
from client.fetch import fetch_habit_data
from client.platform_wallpaper import set_wallpaper
from client.render import render_wallpaper


def run(config: ClientConfig) -> None:
    """Fetch habit data, render wallpaper, and set it as desktop background.

    Args:
        config: Client configuration.
    """
    data = fetch_habit_data(config)
    image = render_wallpaper(
        background_path=Path(config.background_image),
        habits=data.habits,
        entries=data.entries,
        panel_position=config.panel_position,
        panel_margin=config.panel_margin,
    )
    output_path = Path(tempfile.gettempdir()) / "habit_wallpaper.png"
    image.save(output_path, "PNG")
    set_wallpaper(output_path)


def main() -> None:
    """Entry point for the habit-wallpaper command."""
    config_path = Path("config.json")
    if not config_path.exists():
        home_config = Path.home() / ".habit-wallpaper" / "config.json"
        if home_config.exists():
            config_path = home_config
        else:
            print(f"Config not found at {config_path} or {home_config}")
            print("Copy config.example.json to one of these locations and edit it.")
            return
    config = load_client_config(config_path)
    run(config)


if __name__ == "__main__":
    main()
