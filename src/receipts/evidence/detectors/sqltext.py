"""SQL text in Python code: the strings that `execute`-style calls run."""

import ast
from collections import defaultdict
from collections.abc import Iterator

from receipts.evidence.detectors.syntax import FUNCTIONS, Function, walk_own_nodes

_SQL_METHODS = frozenset({"execute", "executemany", "executescript"})


def find_sql_texts(tree: ast.Module) -> Iterator[tuple[ast.Call, str]]:
    """Yield each `execute`-style call whose first argument is SQL text, with that text."""
    module = _collect_bindings(tree)
    functions = (node for node in ast.walk(tree) if isinstance(node, FUNCTIONS))
    for scope in (tree, *functions):
        local = module if scope is tree else _collect_bindings(scope)
        for node in walk_own_nodes(scope):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in _SQL_METHODS
                and node.args
                and (text := _resolve_text(node.args[0], local, module)) is not None
            ):
                yield node, text


def _resolve_text(
    argument: ast.expr,
    local: dict[str, list[str | None]],
    module: dict[str, list[str | None]],
) -> str | None:
    """Return the string an argument is, or a name that is bound once to a string constant."""
    if not isinstance(argument, ast.Name):
        return _read_string(argument)
    values = local.get(argument.id) or module.get(argument.id) or []
    return values[0] if len(values) == 1 else None


def _read_string(node: ast.expr | None) -> str | None:
    """Return the text of a string constant, or None for any other node."""
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _collect_bindings(scope: ast.Module | Function) -> dict[str, list[str | None]]:
    """Map each name a scope binds to its bindings: a string constant, or None for any other."""
    bound: defaultdict[str, list[str | None]] = defaultdict(list)
    if not isinstance(scope, ast.Module):
        args = scope.args
        for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg):
            if arg is not None:
                bound[arg.arg].append(None)
    nodes = list(walk_own_nodes(scope))
    constants = {
        id(target): _read_string(value)
        for node in nodes
        for target, value in _find_plain_assignments(node)
    }
    for node in nodes:
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            bound[node.id].append(constants.get(id(node)))
        else:
            for name in _list_declared_names(node):
                bound[name].append(None)
    return dict(bound)


def _find_plain_assignments(node: ast.AST) -> Iterator[tuple[ast.Name, ast.expr]]:
    """Yield each name an assignment gives its value as a whole: `a = b = v` and `a: T = v`."""
    if isinstance(node, ast.Assign):
        yield from ((target, node.value) for target in node.targets if isinstance(target, ast.Name))
    elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value:
        yield node.target, node.value


def _list_declared_names(node: ast.AST) -> list[str]:
    """Return the names a node binds without a `Name` in a store context."""
    match node:
        case ast.Import(names=aliases) | ast.ImportFrom(names=aliases):
            return [
                (alias.asname or alias.name).split(".")[0] for alias in aliases if alias.name != "*"
            ]
        case ast.FunctionDef(name=name) | ast.AsyncFunctionDef(name=name) | ast.ClassDef(name=name):
            return [name]
        case ast.ExceptHandler(name=str() as name) | ast.MatchAs(name=str() as name):
            return [name]
        case ast.MatchStar(name=str() as name) | ast.MatchMapping(rest=str() as name):
            return [name]
        case ast.Global(names=names) | ast.Nonlocal(names=names):
            return names
    return []
