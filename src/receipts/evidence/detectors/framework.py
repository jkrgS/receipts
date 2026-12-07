"""The detector types, their registry, and the decorator that fills it."""

import ast
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from fnmatch import fnmatchcase


@dataclass(frozen=True, slots=True)
class Match:
    """Lines a detector found, 1-based and inclusive, and the symbol they belong to."""

    line_start: int
    line_end: int
    symbol: str


@dataclass(frozen=True, slots=True)
class FileContext:
    """A file as detectors read it; `tree` is None for any file that isn't parsed Python."""

    path: str
    text: str
    lines: tuple[str, ...]
    tree: ast.Module | None


type Finder = Callable[[FileContext], Iterator[Match]]


def get_file_name(path: str) -> str:
    """Return the last part of a `/`-separated path."""
    return path.rpartition("/")[2]


@dataclass(frozen=True, slots=True)
class Detector:
    """A pattern a learner's code can show, and the files it looks in."""

    id: str
    description: str
    paths: tuple[str, ...]
    find: Finder

    def applies_to(self, path: str) -> bool:
        """Return whether a glob matches the whole path or its last part, case included."""
        name = get_file_name(path)
        return any(fnmatchcase(path, glob) or fnmatchcase(name, glob) for glob in self.paths)


REGISTRY: dict[str, Detector] = {}


def detector(
    id: str, *, description: str, paths: str | tuple[str, ...] = "*.py"
) -> Callable[[Finder], Finder]:
    """Register the decorated finder under `id`, and return it unchanged."""

    def register(find: Finder) -> Finder:
        if id in REGISTRY:
            raise ValueError(f"detector {id!r} is registered twice")
        globs = (paths,) if isinstance(paths, str) else paths
        REGISTRY[id] = Detector(id, description, globs, find)
        return find

    return register
