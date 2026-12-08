"""SQL text in Python code: the strings that `execute`-style calls run."""

import ast
import re
from collections.abc import Callable, Iterator

from receipts.evidence.detectors.bindings import Resolver, walk_bound
from receipts.evidence.detectors.files import match_lines
from receipts.evidence.detectors.framework import FileContext, Match
from receipts.evidence.detectors.syntax import match_statement, order_matches, walk_scoped

_SQL_METHODS = frozenset({"execute", "executemany", "executescript"})


def find_sql_texts(tree: ast.Module) -> Iterator[tuple[ast.Call, str]]:
    """Yield each `execute`-style call whose first argument is SQL text, with that text."""
    for node, resolve in walk_bound(tree, _read_string):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in _SQL_METHODS
            and node.args
            and (text := _read_text(node.args[0], resolve)) is not None
        ):
            yield node, text


def match_sql_calls(tree: ast.Module, accept: Callable[[ast.Call, str], bool]) -> Iterator[Match]:
    """Yield a match for each call running SQL text that `accept` takes, given call and text."""
    scopes = {id(node): scope for node, scope in walk_scoped(tree)}
    yield from order_matches(
        match_statement(call, scopes[id(call)])
        for call, text in find_sql_texts(tree)
        if accept(call, text)
    )


def match_sql_texts(context: FileContext, pattern: re.Pattern[str]) -> Iterator[Match]:
    """Yield a match for each `.sql` line, or call running SQL text, that holds the pattern."""
    if context.path.endswith(".sql"):
        yield from match_lines(context, pattern)
    elif context.tree is not None:
        yield from match_sql_calls(context.tree, lambda _, text: pattern.search(text) is not None)


def _read_text(argument: ast.expr, resolve: Resolver[str]) -> str | None:
    """Return the string an argument is, or a name that is bound once to a string constant."""
    if isinstance(argument, ast.Name):
        return resolve(argument.id)
    return _read_string(argument)


def _read_string(node: ast.expr | None) -> str | None:
    """Return the text of a string constant, or None for any other node."""
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None
