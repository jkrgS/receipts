"""AST helpers that several detector families share."""

import ast
from collections.abc import Iterable, Iterator, Sequence
from typing import TypeGuard

from receipts.evidence.detectors.framework import Match

HTTP_VERBS = frozenset({"get", "post", "put", "patch", "delete"})
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
SCOPES = (*FUNCTIONS, ast.ClassDef)
NESTED = (*SCOPES, ast.Lambda)

type Function = ast.FunctionDef | ast.AsyncFunctionDef
type Definition = Function | ast.ClassDef
type Scope = ast.Module | Definition | ast.Lambda | ast.With | ast.AsyncWith


def find_import_nodes(tree: ast.Module, *modules: str) -> Iterator[ast.Import | ast.ImportFrom]:
    """Yield each absolute import of one of the modules, or of a module inside one of them."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names = [node.module]
        else:
            continue
        if any(name == mod or name.startswith(f"{mod}.") for name in names for mod in modules):
            yield node


def imports(tree: ast.Module, *modules: str) -> bool:
    """Return whether the file imports one of the modules, or a module inside one."""
    return next(find_import_nodes(tree, *modules), None) is not None


def format_dotted(node: ast.AST) -> str:
    """Return a name, an attribute or a call's callee as `a.b.c`, or "" for anything else."""
    if isinstance(node, ast.Call):
        node = node.func
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return ""
    return ".".join([node.id, *reversed(parts)])


def matches_name(name: str, *names: str) -> bool:
    """Return whether the dotted name is one of the names, or ends in `.` and one of them."""
    return any(name == wanted or name.endswith(f".{wanted}") for wanted in names)


def is_named(node: ast.AST, *names: str) -> bool:
    """Return whether the node's dotted name `matches_name` one of the names."""
    return matches_name(format_dotted(node), *names)


def is_call_of(node: ast.AST, *names: str) -> bool:
    """Return whether the node is a call whose callee `is_named` one of the names."""
    return isinstance(node, ast.Call) and is_named(node, *names)


def calls_method(node: ast.AST, *names: str) -> TypeGuard[ast.Call]:
    """Return whether the node calls an attribute named one of the names, as in `x.name(…)`."""
    return isinstance(node, ast.Call) and getattr(node.func, "attr", None) in names


def get_receiver(call: ast.Call) -> ast.expr | None:
    """Return what a method call is made on, such as `x` for `x.run()`, or None."""
    return call.func.value if isinstance(call.func, ast.Attribute) else None


def list_decorators(node: Definition) -> list[str]:
    """Return the dotted names of a definition's decorators; a called one names its callee."""
    return [format_dotted(decorator) for decorator in node.decorator_list]


def get_route_verb(call: ast.Call) -> str:
    """Return the attribute a call invokes, such as `get` for `@app.get("/")`, or ""."""
    return call.func.attr if isinstance(call.func, ast.Attribute) else ""


def list_route_calls(function: Function) -> list[ast.Call]:
    """Return the decorator calls of a function that invoke an HTTP verb's method."""
    return [
        decorator for decorator in function.decorator_list if calls_method(decorator, *HTTP_VERBS)
    ]


def find_routes(tree: ast.Module) -> Iterator[Function]:
    """Yield each function with a decorator that calls an HTTP verb's method."""
    for node in ast.walk(tree):
        if isinstance(node, FUNCTIONS) and list_route_calls(node):
            yield node


def walk_scoped(tree: ast.Module) -> Iterator[tuple[ast.AST, str]]:
    """Yield every node in source order with its nearest function or class, or `<module>`."""
    stack: list[tuple[ast.AST, str]] = [(tree, "<module>")]
    while stack:
        node, scope = stack.pop()
        yield node, scope
        inner = node.name if isinstance(node, SCOPES) else scope
        stack.extend((child, inner) for child in reversed(list(ast.iter_child_nodes(node))))


def map_scopes(tree: ast.Module) -> dict[int, str]:
    """Map the id of every node to its nearest function or class, or `<module>`."""
    return {id(node): scope for node, scope in walk_scoped(tree)}


def walk_own_nodes(scope: Scope) -> Iterator[ast.AST]:
    """Yield the nodes of a body, never entering a nested function, class or lambda."""
    return walk_nodes(scope.body if isinstance(scope.body, list) else [scope.body])


def walk_nodes(roots: Sequence[ast.AST]) -> Iterator[ast.AST]:
    """Yield the roots and the nodes under them, never entering a nested scope or lambda."""
    stack = list(reversed(roots))
    while stack:
        node = stack.pop()
        yield node
        if not isinstance(node, NESTED):
            stack.extend(reversed(list(ast.iter_child_nodes(node))))


def get_status_code(call: ast.Call) -> ast.expr | None:
    """Return a call's status code: its first argument, else its `status_code` keyword."""
    if call.args:
        return call.args[0]
    return next((keyword.value for keyword in call.keywords if keyword.arg == "status_code"), None)


def list_parameters(function: Function) -> list[tuple[ast.arg, ast.expr | None]]:
    """Return each positional and keyword-only parameter with its default, or None."""
    args = function.args
    positional = [*args.posonlyargs, *args.args]
    defaults: list[ast.expr | None] = [None] * (len(positional) - len(args.defaults))
    defaults.extend(args.defaults)
    return [
        *zip(positional, defaults, strict=True),
        *zip(args.kwonlyargs, args.kw_defaults, strict=True),
    ]


def split_annotated(annotation: ast.expr | None) -> tuple[ast.expr | None, list[ast.expr]]:
    """Split `Annotated[X, …]` into X and its metadata; any other annotation is its own X."""
    if (
        isinstance(annotation, ast.Subscript)
        and is_named(annotation.value, "Annotated")
        and isinstance(annotation.slice, ast.Tuple)
        and annotation.slice.elts
    ):
        first, *metadata = annotation.slice.elts
        return first, metadata
    return annotation, []


def holds_depends(annotation: ast.expr | None) -> bool:
    """Return whether an `Annotated[…]` annotation has a `Depends(…)` call in its metadata."""
    return any(
        is_call_of(node, "Depends")
        for item in split_annotated(annotation)[1]
        for node in ast.walk(item)
    )


def match_definition(node: Definition) -> Match:
    """Match a function or class from its first decorator to its end, named after it."""
    first = min([node.lineno, *(decorator.lineno for decorator in node.decorator_list)])
    return Match(first, node.end_lineno or node.lineno, node.name)


def match_statement(node: ast.stmt | ast.expr, scope: str) -> Match:
    """Match a statement or an expression, named after the scope that holds it."""
    return Match(node.lineno, node.end_lineno or node.lineno, scope)


def match_imports(tree: ast.Module, *modules: str) -> Iterator[Match]:
    """Yield a match for each import of one of the modules, named after the scope around it."""
    scopes = map_scopes(tree)
    yield from order_matches(
        match_statement(node, scopes[id(node)]) for node in find_import_nodes(tree, *modules)
    )


def match_calls(tree: ast.Module, *names: str) -> Iterator[Match]:
    """Yield a match for each call whose callee is one of the names."""
    yield from order_matches(
        match_statement(node, scope)
        for node, scope in walk_scoped(tree)
        if isinstance(node, ast.Call) and is_named(node, *names)
    )


def order_matches(matches: Iterable[Match]) -> Iterator[Match]:
    """Yield the matches by first line, then last line."""
    yield from sorted(matches, key=lambda match: (match.line_start, match.line_end))
