"""Proves the import-table checker accepts every import the table allows."""

from pathlib import Path

import pytest

from tests.layering import find_violations
from tests.packages import write_package


@pytest.mark.parametrize(
    ("name", "source"),
    [
        pytest.param(
            "domain/gap.py",
            "import json\nfrom collections import abc\nfrom receipts.errors import E",
            id="domain-stdlib-and-errors",
        ),
        pytest.param(
            "domain/path.py",
            "from . import gap\nfrom .gap import Gap\nfrom receipts.domain import gap",
            id="domain-relative-imports",
        ),
        pytest.param(
            "domain/gap.py",
            "from receipts import __version__\nimport receipts",
            id="domain-imports-root",
        ),
        pytest.param(
            "domain/gap.py", "from __future__ import annotations", id="domain-future-import"
        ),
        pytest.param(
            "catalog/loader.py",
            "import pydantic\nfrom receipts.domain.skills import Skill",
            id="catalog-pydantic-and-domain",
        ),
        pytest.param(
            "evidence/git.py",
            "import subprocess\nfrom receipts import errors",
            id="evidence-subprocess",
        ),
        pytest.param(
            "examiner/service.py",
            "import pydantic_ai\nfrom receipts.settings import Settings",
            id="examiner-pydantic-ai-and-settings",
        ),
        pytest.param(
            "service/planning.py",
            "import platformdirs\nfrom receipts.store import Store",
            id="service-platformdirs-and-store",
        ),
        pytest.param(
            "service/planning.py",
            "from receipts import catalog, evidence, examiner, store",
            id="service-every-sibling-layer",
        ),
        pytest.param(
            "cli/render.py",
            "import typer\nfrom rich.table import Table\nfrom receipts.service import x",
            id="cli-typer-and-rich",
        ),
        pytest.param("__main__.py", "from receipts.cli import app", id="main-imports-cli"),
        pytest.param(
            "__init__.py", "from importlib.metadata import version", id="root-importlib-metadata"
        ),
    ],
)
def test_allowed_imports_pass(tmp_path: Path, name: str, source: str) -> None:
    root = write_package(tmp_path, {"errors.py": "", "settings.py": "", name: source})

    assert find_violations(root) == []
