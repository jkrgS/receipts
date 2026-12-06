"""Enforces the import table of architecture spec §2 by reading every module with `ast`."""

import ast
import sys
import textwrap
from collections.abc import Iterator
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path

import pytest

SRC = Path(__file__).parents[1] / "src" / "receipts"
UI_PACKAGES = frozenset({"typer", "rich", "click"})


class ThirdParty(Enum):
    """Which third-party packages a layer may import."""

    NONE = auto()
    NOT_UI = auto()
    ANY = auto()


@dataclass(frozen=True, slots=True)
class Rule:
    """What one layer may import besides the standard library and itself."""

    first_party: frozenset[str]
    third_party: ThirdParty


def _rule(third_party: ThirdParty, *layers: str) -> Rule:
    return Rule(frozenset(layers), third_party)


DOMAIN_FACING = ("domain", "errors")
RULES = {
    "errors": _rule(ThirdParty.NONE),
    "settings": _rule(ThirdParty.NOT_UI, "errors"),
    "domain": _rule(ThirdParty.NONE, "errors"),
    "catalog": _rule(ThirdParty.NOT_UI, *DOMAIN_FACING),
    "evidence": _rule(ThirdParty.NOT_UI, *DOMAIN_FACING),
    "store": _rule(ThirdParty.NOT_UI, *DOMAIN_FACING),
    "examiner": _rule(ThirdParty.NOT_UI, *DOMAIN_FACING, "settings"),
    "service": _rule(
        ThirdParty.NOT_UI, *DOMAIN_FACING, "settings", "catalog", "evidence", "examiner", "store"
    ),
    "cli": _rule(ThirdParty.ANY, "service", "domain", "errors", "settings"),
    "receipts": _rule(ThirdParty.NONE),
    "__main__": _rule(ThirdParty.NONE, "cli"),
}


def _layers(root: Path) -> set[str]:
    return {
        path.stem if path.suffix == ".py" else path.name
        for path in root.iterdir()
        if path.suffix == ".py" or (path / "__init__.py").exists()
    } - {"__init__"}


def _layer_of(root: Path, path: Path) -> str:
    first, *rest = path.relative_to(root).parts
    if rest:
        return first
    return "receipts" if first == "__init__.py" else path.stem


def _imports(tree: ast.AST, package: list[str], layers: set[str]) -> Iterator[tuple[int, str]]:
    """Yield the line and dotted name of every module the tree imports, nested imports included."""
    for node in ast.walk(tree):
        match node:
            case ast.Import(names=names):
                for alias in names:
                    yield node.lineno, alias.name
            case ast.ImportFrom(module=module, names=names, level=level):
                base = package[: len(package) - level + 1] if level else []
                resolved = ".".join([*base, *(module.split(".") if module else [])])
                if resolved != "receipts":
                    yield node.lineno, resolved
                    continue
                for alias in names:
                    yield (
                        node.lineno,
                        f"receipts.{alias.name}" if alias.name in layers else resolved,
                    )


def _breach(layer: str, rule: Rule, target: str) -> str | None:
    head, *rest = target.split(".")
    if head == "receipts":
        if rest and rest[0] != layer and rest[0] not in rule.first_party:
            return f"imports the {rest[0]} layer"
        return None
    if head in sys.stdlib_module_names:
        return None
    match rule.third_party:
        case ThirdParty.NONE:
            return f"imports the third-party package {head}"
        case ThirdParty.NOT_UI if head in UI_PACKAGES:
            return f"imports the UI package {head}"
    return None


def violations(root: Path) -> list[str]:
    """Return every import under `root` (the receipts package) that the layering forbids."""
    layers = _layers(root) | RULES.keys()
    found: list[str] = []
    for path in sorted(root.rglob("*.py")):
        layer = _layer_of(root, path)
        where = path.relative_to(root)
        if (rule := RULES.get(layer)) is None:
            found.append(f"{where}: layer {layer} has no row in the import table")
            continue
        package = ["receipts", *where.parts[:-1]]
        tree = ast.parse(path.read_text(), filename=str(path))
        for lineno, target in _imports(tree, package, layers):
            if (breach := _breach(layer, rule, target)) is not None:
                found.append(f"{where}:{lineno}: {layer} {breach}")
    return found


def _write(root: Path, files: dict[str, str]) -> Path:
    package = root / "receipts"
    for name, source in {"__init__.py": "", **files}.items():
        target = package / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(textwrap.dedent(source))
    return package


def test_the_real_package_follows_the_import_table() -> None:
    assert violations(SRC) == []


@pytest.mark.parametrize(
    ("name", "source", "message"),
    [
        ("errors.py", "from receipts.domain import gap", "errors imports the domain layer"),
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
    root = _write(tmp_path, {"errors.py": "", "settings.py": "", name: source})

    found = violations(root)

    assert len(found) == 1
    assert message in found[0]
    assert found[0].startswith(f"{name}:")


def test_a_layer_without_a_row_is_reported(tmp_path: Path) -> None:
    root = _write(tmp_path, {"newlayer/__init__.py": "", "stray.py": ""})

    assert violations(root) == [
        "newlayer/__init__.py: layer newlayer has no row in the import table",
        "stray.py: layer stray has no row in the import table",
    ]


def test_every_break_is_reported_at_once(tmp_path: Path) -> None:
    root = _write(
        tmp_path,
        {
            "domain/gap.py": "import pydantic\nimport typer",
            "catalog/loader.py": "from receipts.store import Store",
        },
    )

    assert len(violations(root)) == 3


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
    root = _write(tmp_path, {"errors.py": "", "settings.py": "", name: source})

    assert violations(root) == []
