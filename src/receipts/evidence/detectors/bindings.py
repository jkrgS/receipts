"""The binding rule detectors share to follow a name to the one value it holds."""

import ast
from collections import defaultdict
from collections.abc import Callable, Iterator
from functools import partial

from receipts.evidence.detectors.syntax import FUNCTIONS, Function, walk_own_nodes

type Reader[T] = Callable[[ast.expr], T | None]
type Resolver[T] = Callable[[str], T | None]
type Bindings[T] = dict[str, list[T | None]]


def walk_bound[T](tree: ast.Module, read: Reader[T]) -> Iterator[tuple[ast.AST, Resolver[T]]]:
    """Yield each node of a scope's own body with a resolver from a name to its read value."""
    module = _collect_bindings(tree, read)
    functions = (node for node in ast.walk(tree) if isinstance(node, FUNCTIONS))
    for scope in (tree, *functions):
        local = module if scope is tree else _collect_bindings(scope, read)
        resolve: Resolver[T] = partial(_resolve, local, module)
        for node in walk_own_nodes(scope):
            yield node, resolve


def _resolve[T](local: Bindings[T], module: Bindings[T], name: str) -> T | None:
    """Return the value of a name bound once: the function's binding if any, else the module's."""
    values = local.get(name) or module.get(name) or []
    return values[0] if len(values) == 1 else None


def _collect_bindings[T](scope: ast.Module | Function, read: Reader[T]) -> Bindings[T]:
    """Map each name a scope binds to its bindings: a value `read` makes, or None for any other."""
    bound: defaultdict[str, list[T | None]] = defaultdict(list)
    if not isinstance(scope, ast.Module):
        args = scope.args
        for arg in (*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg):
            if arg is not None:
                bound[arg.arg].append(None)
    nodes = list(walk_own_nodes(scope))
    values = {
        id(target): read(value) for node in nodes for target, value in _find_plain_assignments(node)
    }
    for node in nodes:
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            bound[node.id].append(values.get(id(node)))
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
