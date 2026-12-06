"""A helper the architecture tests share: write a small receipts package to disk."""

import textwrap
from pathlib import Path


def write_package(root: Path, files: dict[str, str]) -> Path:
    """Write a small receipts package under `root` and return its folder."""
    package = root / "receipts"
    for name, source in {"__init__.py": "", **files}.items():
        target = package / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(textwrap.dedent(source), encoding="utf-8")
    return package
