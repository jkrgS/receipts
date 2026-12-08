"""The binding rule detectors share to follow a name to the one value it holds."""

import ast
from collections import defaultdict
from collections.abc import Callable, Iterator
from functools import partial

from receipts.evidence.detectors.scopes import (
    NESTED,
    walk_nodes,
    walk_own_nodes,
)
from receipts.evidence.detectors.syntax import (
    Definition,
)

type Reader[T] = Callable[[ast.expr], T | None]
type Resolver[T] = Callable[[str], T | None]
type Bindings[T] = dict[str, list[T | None]]


def walk_bound[T](tree: ast.Module, read: Reader[T]) -> Iterator[tuple[ast.AST, Resolver[T]]]:
    """Yield each node of a scope's own body with a resolver from a name to its read value."""
    yield from _walk_scope(tree, read, None)


def _walk_scope[T](
    scope: ast.Module | Definition | ast.Lambda, read: Reader[T], outer: Resolver[T] | None
) -> Iterator[tuple[ast.AST, Resolver[T]]]:
    """Yield a scope's own nodes, then each nested scope's, resolving names as Python does."""
    own: Resolver[T] = partial(_resolve, _collect_bindings(scope, read), outer)
    around = outer if isinstance(scope, ast.ClassDef) else own
    for node in _walk_with_outside(scope):
        yield node, own
        if isinstance(node, NESTED):
            yield from _walk_scope(node, read, around)


def _walk_with_outside(scope: ast.Module | Definition | ast.Lambda) -> Iterator[ast.AST]:
    """Yield a scope's own nodes, and after each nested scope the parts read in this one."""
    for node in walk_own_nodes(scope):
        yield node
        if isinstance(node, NESTED):
            yield from _walk_outside_parts(node)


def _walk_outside_parts(node: Definition | ast.Lambda) -> Iterator[ast.AST]:
    """Yield the nodes of what Python reads in the scope around a definition."""
    for inner in walk_nodes(_list_outside_parts(node)):
        yield inner
        if isinstance(inner, NESTED):
            yield from _walk_outside_parts(inner)


def _list_outside_parts(node: Definition | ast.Lambda) -> list[ast.expr]:
    """Return what Python reads in the scope around a definition: decorators, defaults, bases."""
    if isinstance(node, ast.ClassDef):
        return [*node.decorator_list, *node.bases, *(keyword.value for keyword in node.keywords)]
    defaults = [
        *node.args.defaults,
        *(value for value in node.args.kw_defaults if value is not None),
    ]
    return defaults if isinstance(node, ast.Lambda) else [*node.decorator_list, *defaults]


def _resolve[T](bindings: Bindings[T], outer: Resolver[T] | None, name: str) -> T | None:
    """Return a name's value if the scope binds it once, else ask the scope around it, if any."""
    values = bindings.get(name)
    if values is None:
        return outer(name) if outer is not None else None
    return values[0] if len(values) == 1 else None


def _collect_bindings[T](
    scope: ast.Module | Definition | ast.Lambda, read: Reader[T]
) -> Bindings[T]:
    """Map each name a scope binds to its bindings: a value `read` makes, or None for any other."""
    bound: defaultdict[str, list[T | None]] = defaultdict(list)
    if not isinstance(scope, ast.Module | ast.ClassDef):
        for name in _list_parameters(scope.args):
            bound[name].append(None)
    nodes = list(_walk_with_outside(scope))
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


def _list_parameters(args: ast.arguments) -> list[str]:
    """Return the names of every parameter of a function or lambda."""
    every = (*args.posonlyargs, *args.args, *args.kwonlyargs, args.vararg, args.kwarg)
    return [arg.arg for arg in every if arg is not None]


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
