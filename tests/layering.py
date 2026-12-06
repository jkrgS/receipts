"""The import table of architecture spec §2, and a checker that reads modules with `ast`."""

import ast
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from enum import Enum, auto
from pathlib import Path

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


def _make_rule(third_party: ThirdParty, *layers: str) -> Rule:
    """Build the rule for a layer from its third-party policy and first-party layers."""
    return Rule(frozenset(layers), third_party)


DOMAIN_FACING = ("domain", "errors")
RULES = {
    "errors": _make_rule(ThirdParty.NONE),
    "settings": _make_rule(ThirdParty.NOT_UI, "errors"),
    "domain": _make_rule(ThirdParty.NONE, "errors"),
    "catalog": _make_rule(ThirdParty.NOT_UI, *DOMAIN_FACING),
    "evidence": _make_rule(ThirdParty.NOT_UI, *DOMAIN_FACING),
    "store": _make_rule(ThirdParty.NOT_UI, *DOMAIN_FACING),
    "examiner": _make_rule(ThirdParty.NOT_UI, *DOMAIN_FACING, "settings"),
    "service": _make_rule(
        ThirdParty.NOT_UI, *DOMAIN_FACING, "settings", "catalog", "evidence", "examiner", "store"
    ),
    "cli": _make_rule(ThirdParty.ANY, "service", "domain", "errors", "settings"),
    "receipts": _make_rule(ThirdParty.NONE),
    "__main__": _make_rule(ThirdParty.NONE, "cli"),
}


def _list_layers(root: Path) -> set[str]:
    """Return the name of every module and package directly under `root`."""
    return {
        path.stem if path.suffix == ".py" else path.name
        for path in root.iterdir()
        if path.suffix == ".py" or (path / "__init__.py").exists()
    } - {"__init__"}


def _find_layer(root: Path, path: Path) -> str:
    """Return the layer a module belongs to: its top folder, or its own name at the root."""
    first, *rest = path.relative_to(root).parts
    if rest:
        return first
    return "receipts" if first == "__init__.py" else path.stem


def _read_imports(tree: ast.AST, package: list[str], layers: set[str]) -> Iterator[tuple[int, str]]:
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


def _find_breach(layer: str, rule: Rule, target: str) -> str | None:
    """Describe how importing `target` breaks the layer's rule, or return None."""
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


def find_violations(root: Path) -> list[str]:
    """Return every import under `root` (the receipts package) that the layering forbids."""
    layers = _list_layers(root) | RULES.keys()
    found: list[str] = []
    for path in sorted(root.rglob("*.py")):
        layer = _find_layer(root, path)
        where = path.relative_to(root)
        if (rule := RULES.get(layer)) is None:
            found.append(f"{where}: layer {layer} has no row in the import table")
            continue
        package = ["receipts", *where.parts[:-1]]
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for lineno, target in _read_imports(tree, package, layers):
            if (breach := _find_breach(layer, rule, target)) is not None:
                found.append(f"{where}:{lineno}: {layer} {breach}")
    return found
