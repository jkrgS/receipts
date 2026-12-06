"""The version stamp of the packaged catalog: a hash of its TOML files; private to `catalog`."""

import hashlib
from collections.abc import Iterator
from importlib.resources.abc import Traversable


def _toml_files(directory: Traversable, prefix: str = "") -> Iterator[tuple[str, Traversable]]:
    for entry in directory.iterdir():
        if entry.is_dir():
            yield from _toml_files(entry, f"{prefix}{entry.name}/")
        elif entry.name.endswith(".toml"):
            yield f"{prefix}{entry.name}", entry


def hash_toml_files(directory: Traversable) -> str:
    """Hash every TOML file under `directory` by its POSIX path, sorted as full paths."""
    digest = hashlib.sha256()
    for path, entry in sorted(_toml_files(directory), key=lambda item: item[0]):
        digest.update(path.encode() + b"\0" + entry.read_bytes() + b"\0")
    return digest.hexdigest()
