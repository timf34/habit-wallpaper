import platform
import subprocess
from pathlib import Path


def set_wallpaper(image_path: Path) -> None:
    """Set the desktop wallpaper to the given image.

    Supports Windows, macOS, and Linux (GNOME).

    Args:
        image_path: Absolute path to the wallpaper image file.

    Raises:
        RuntimeError: If the current platform is not supported.
    """
    system = platform.system()
    abs_path = str(image_path.resolve())

    if system == "Windows":
        import ctypes

        ctypes.windll.user32.SystemParametersInfoW(20, 0, abs_path, 3)  # type: ignore[attr-defined]
    elif system == "Darwin":
        script = (
            'tell application "System Events" to tell every desktop '
            f'to set picture to POSIX file "{abs_path}"'
        )
        subprocess.run(["osascript", "-e", script], check=True)
    elif system == "Linux":
        uri = f"file://{abs_path}"
        subprocess.run(
            ["gsettings", "set", "org.gnome.desktop.background", "picture-uri", uri],
            check=True,
        )
        subprocess.run(
            ["gsettings", "set", "org.gnome.desktop.background", "picture-uri-dark", uri],
            check=False,
        )
    else:
        raise RuntimeError(f"Unsupported platform: {system}")
