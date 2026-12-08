"""Read the three lists in git's info folder: the denylist, the keep list and the cut list."""

from pathlib import Path


class ListError(Exception):
    """A list is missing or can't be read; the message names it, not its folder."""


def read_list(path: Path) -> list[str]:
    """Read a list's lines; raise ListError for a file that is missing or can't be read."""
    try:
        return path.read_text("utf-8").splitlines()
    except FileNotFoundError as error:
        raise ListError(
            f"there is no {path.name} in git's info folder: create it, empty if it holds nothing"
        ) from error
    except (OSError, UnicodeDecodeError) as error:
        raise ListError(f"cannot read {path.name} ({type(error).__name__})") from error


def read_ids(path: Path) -> frozenset[str]:
    """Read a keep or cut list: one id per line, a `#` starting a note to the line's end."""
    return frozenset(filter(None, (line.partition("#")[0].strip() for line in read_list(path))))


def read_denylist(path: Path) -> tuple[str, ...]:
    """Read the denylist: one name per line, as the check skill reads it, blank lines skipped."""
    return tuple(filter(None, (line.strip() for line in read_list(path))))
