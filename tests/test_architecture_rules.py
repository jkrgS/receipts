"""Proves the import-table checker on small hand-written packages."""

from pathlib import Path

import pytest

from tests.layering import find_violations
from tests.packages import write_package


@pytest.mark.parametrize(
    ("name", "source", "message"),
    [
        pytest.param(
            "errors.py",
            "from receipts.domain import gap",
            "errors imports the domain layer",
            id="errors-imports-domain",
        ),
        pytest.param(
            "errors.py",
            "import pydantic",
            "errors imports the third-party package pydantic",
            id="errors-imports-third-party",
        ),
        pytest.param(
            "settings.py",
            "from receipts.domain import gap",
            "settings imports the domain layer",
            id="settings-imports-domain",
        ),
        pytest.param(
            "evidence/git.py",
            "from receipts.catalog import loader",
            "evidence imports the catalog",
            id="evidence-imports-catalog",
        ),
        pytest.param(
            "evidence/git.py",
            "from receipts.store import db",
            "evidence imports the store layer",
            id="evidence-imports-store",
        ),
        pytest.param(
            "evidence/git.py",
            "from receipts import examiner",
            "evidence imports the examiner",
            id="evidence-imports-examiner",
        ),
        pytest.param(
            "store/db.py",
            "import typer",
            "store imports the UI package typer",
            id="store-imports-typer",
        ),
        pytest.param(
            "__main__.py",
            "import pydantic",
            "__main__ imports the third-party package pydantic",
            id="main-imports-third-party",
        ),
        pytest.param(
            "domain/gap.py",
            "import pydantic",
            "domain imports the third-party package pydantic",
            id="domain-imports-third-party",
        ),
        pytest.param(
            "domain/gap.py",
            "from receipts.settings import Settings",
            "domain imports the settings",
            id="domain-imports-settings-module",
        ),
        pytest.param(
            "domain/gap.py",
            "from receipts import settings",
            "domain imports the settings layer",
            id="domain-imports-settings-from-root",
        ),
        pytest.param(
            "domain/gap.py",
            "from ..store import Store",
            "domain imports the store layer",
            id="domain-relative-import-of-store",
        ),
        pytest.param(
            "settings.py",
            "import typer",
            "settings imports the UI package typer",
            id="settings-imports-typer",
        ),
        pytest.param(
            "catalog/loader.py",
            "from receipts.store.store import Store",
            "imports the store",
            id="catalog-imports-store-submodule",
        ),
        pytest.param(
            "catalog/loader.py",
            "from receipts.settings import Settings",
            "imports the settings",
            id="catalog-imports-settings",
        ),
        pytest.param(
            "catalog/loader.py",
            "import rich.table",
            "catalog imports the UI package rich",
            id="catalog-imports-rich",
        ),
        pytest.param(
            "evidence/git.py",
            "def run():\n    import click",
            "evidence imports the UI package",
            id="evidence-nested-import-of-click",
        ),
        pytest.param(
            "store/db.py",
            "from ..examiner import service",
            "store imports the examiner layer",
            id="store-relative-import-of-examiner",
        ),
        pytest.param(
            "examiner/service.py",
            "from receipts import catalog",
            "examiner imports the catalog",
            id="examiner-imports-catalog",
        ),
        pytest.param(
            "examiner/service.py",
            "from receipts.store import db",
            "examiner imports the store",
            id="examiner-imports-store",
        ),
        pytest.param(
            "examiner/service.py",
            "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from receipts.cli import app",
            "examiner imports the cli layer",
            id="examiner-type-checking-import-of-cli",
        ),
        pytest.param(
            "service/profiles.py",
            "import typer",
            "service imports the UI package typer",
            id="service-imports-typer",
        ),
        pytest.param(
            "service/profiles.py",
            "from receipts.cli import app",
            "service imports the cli layer",
            id="service-imports-cli",
        ),
        pytest.param(
            "cli/render.py",
            "from receipts.store import Store",
            "cli imports the store layer",
            id="cli-imports-store",
        ),
        pytest.param(
            "cli/render.py",
            "from receipts.evidence import git",
            "cli imports the evidence layer",
            id="cli-imports-evidence",
        ),
        pytest.param(
            "__main__.py",
            "from receipts.service import hooks",
            "__main__ imports the service",
            id="main-imports-service",
        ),
        pytest.param(
            "__init__.py",
            "import pydantic",
            "receipts imports the third-party package pydantic",
            id="root-imports-third-party",
        ),
        pytest.param(
            "__init__.py",
            "from receipts import errors",
            "receipts imports the errors layer",
            id="root-imports-errors",
        ),
    ],
)
def test_each_rule_catches_a_module_that_breaks_it(
    tmp_path: Path, name: str, source: str, message: str
) -> None:
    root = write_package(tmp_path, {"errors.py": "", "settings.py": "", name: source})

    found = find_violations(root)

    assert len(found) == 1
    assert message in found[0]
    assert found[0].startswith(f"{name}:")
