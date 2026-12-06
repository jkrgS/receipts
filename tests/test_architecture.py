"""Holds the real package to the import table, and the checker to its own word."""

from pathlib import Path

from tests.layering import find_violations
from tests.packages import write_package

SRC = Path(__file__).parents[1] / "src" / "receipts"


def test_the_real_package_follows_the_import_table() -> None:
    assert find_violations(SRC) == []


def test_a_layer_without_a_row_is_reported(tmp_path: Path) -> None:
    root = write_package(tmp_path, {"newlayer/__init__.py": "", "stray.py": ""})

    assert find_violations(root) == [
        "newlayer/__init__.py: layer newlayer has no row in the import table",
        "stray.py: layer stray has no row in the import table",
    ]


def test_every_break_is_reported_at_once(tmp_path: Path) -> None:
    root = write_package(
        tmp_path,
        {
            "domain/gap.py": "import pydantic\nimport typer",
            "catalog/loader.py": "from receipts.store import Store",
        },
    )

    assert len(find_violations(root)) == 3
