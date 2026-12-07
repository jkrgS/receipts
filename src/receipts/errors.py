"""The error every layer raises for a problem the user can fix, and how paths are shown."""

from pathlib import Path


class ReceiptsError(Exception):
    """A failure with a message for the user and an optional hint at how to fix it."""

    def __init__(self, message: str, hint: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint


def format_path(path: Path) -> str:
    """Return the path with the home directory shown as `~`, so no screen shows a user name."""
    home = Path.home()
    if path.is_relative_to(home):
        return str(Path("~", path.relative_to(home)))
    return str(path)


def mask_home(text: str) -> str:
    """Return the text with every home directory path replaced by `~`."""
    return text.replace(str(Path.home()), "~")
