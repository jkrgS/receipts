"""Holds the real package to the import table, and the checker to its own word."""

import textwrap
from pathlib import Path

import pytest

from tests.layering import find_violations

SRC = Path(__file__).parents[1] / "src" / "receipts"


def _write_package(root: Path, files: dict[str, str]) -> Path:
    package = root / "receipts"
    for name, source in {"__init__.py": "", **files}.items():
        target = package / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(textwrap.dedent(source))
    return package


def test_the_real_package_follows_the_import_table() -> None:
    assert find_violations(SRC) == []


@pytest.mark.parametrize(
    ("name", "source", "message"),
    [
        ("errors.py", "from receipts.domain import gap", "errors imports the domain layer"),
        ("errors.py", "import pydantic", "errors imports the third-party package pydantic"),
        ("settings.py", "from receipts.domain import gap", "settings imports the domain layer"),
        ("evidence/git.py", "from receipts.catalog import loader", "evidence imports the catalog"),
        ("evidence/git.py", "from receipts.store import db", "evidence imports the store layer"),
        ("evidence/git.py", "from receipts import examiner", "evidence imports the examiner"),
        ("store/db.py", "import typer", "store imports the UI package typer"),
        ("__main__.py", "import pydantic", "__main__ imports the third-party package pydantic"),
        ("domain/gap.py", "import pydantic", "domain imports the third-party package pydantic"),
        ("domain/gap.py", "from receipts.settings import Settings", "domain imports the settings"),
        ("domain/gap.py", "from receipts import settings", "domain imports the settings layer"),
        ("domain/gap.py", "from ..store import Store", "domain imports the store layer"),
        ("settings.py", "import typer", "settings imports the UI package typer"),
        ("catalog/loader.py", "from receipts.store.store import Store", "imports the store"),
        ("catalog/loader.py", "from receipts.settings import Settings", "imports the settings"),
        ("catalog/loader.py", "import rich.table", "catalog imports the UI package rich"),
        ("evidence/git.py", "def run():\n    import click", "evidence imports the UI package"),
        ("store/db.py", "from ..examiner import service", "store imports the examiner layer"),
        ("examiner/service.py", "from receipts import catalog", "examiner imports the catalog"),
        ("examiner/service.py", "from receipts.store import db", "examiner imports the store"),
        (
            "examiner/service.py",
            "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from receipts.cli import app",
            "examiner imports the cli layer",
        ),
        ("service/profiles.py", "import typer", "service imports the UI package typer"),
        ("service/profiles.py", "from receipts.cli import app", "service imports the cli layer"),
        ("cli/render.py", "from receipts.store import Store", "cli imports the store layer"),
        ("cli/render.py", "from receipts.evidence import git", "cli imports the evidence layer"),
        ("__main__.py", "from receipts.service import hooks", "__main__ imports the service"),
        ("__init__.py", "import pydantic", "receipts imports the third-party package pydantic"),
        ("__init__.py", "from receipts import errors", "receipts imports the errors layer"),
    ],
)
def test_each_rule_catches_a_module_that_breaks_it(
    tmp_path: Path, name: str, source: str, message: str
) -> None:
    root = _write_package(tmp_path, {"errors.py": "", "settings.py": "", name: source})

    found = find_violations(root)

    assert len(found) == 1
    assert message in found[0]
    assert found[0].startswith(f"{name}:")


def test_a_layer_without_a_row_is_reported(tmp_path: Path) -> None:
    root = _write_package(tmp_path, {"newlayer/__init__.py": "", "stray.py": ""})

    assert find_violations(root) == [
        "newlayer/__init__.py: layer newlayer has no row in the import table",
        "stray.py: layer stray has no row in the import table",
    ]


def test_every_break_is_reported_at_once(tmp_path: Path) -> None:
    root = _write_package(
        tmp_path,
        {
            "domain/gap.py": "import pydantic\nimport typer",
            "catalog/loader.py": "from receipts.store import Store",
        },
    )

    assert len(find_violations(root)) == 3


@pytest.mark.parametrize(
    ("name", "source"),
    [
        (
            "domain/gap.py",
            "import json\nfrom collections import abc\nfrom receipts.errors import E",
        ),
        (
            "domain/path.py",
            "from . import gap\nfrom .gap import Gap\nfrom receipts.domain import gap",
        ),
        ("domain/gap.py", "from receipts import __version__\nimport receipts"),
        ("domain/gap.py", "from __future__ import annotations"),
        ("catalog/loader.py", "import pydantic\nfrom receipts.domain.skills import Skill"),
        ("evidence/git.py", "import subprocess\nfrom receipts import errors"),
        ("examiner/service.py", "import pydantic_ai\nfrom receipts.settings import Settings"),
        ("service/planning.py", "import platformdirs\nfrom receipts.store import Store"),
        ("service/planning.py", "from receipts import catalog, evidence, examiner, store"),
        (
            "cli/render.py",
            "import typer\nfrom rich.table import Table\nfrom receipts.service import x",
        ),
        ("__main__.py", "from receipts.cli import app"),
        ("__init__.py", "from importlib.metadata import version"),
    ],
)
def test_allowed_imports_pass(tmp_path: Path, name: str, source: str) -> None:
    root = _write_package(tmp_path, {"errors.py": "", "settings.py": "", name: source})

    assert find_violations(root) == []
