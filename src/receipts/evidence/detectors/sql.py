"""Detectors for SQL, whether it sits in a `.sql` file or in Python code."""

import re
from collections.abc import Iterator

from receipts.evidence.detectors.files import match_lines
from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.sqltext import find_sql_texts
from receipts.evidence.detectors.syntax import (
    match_calls,
    match_statement,
    order_matches,
    walk_scoped,
)

_INDEX = re.compile(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\b", re.IGNORECASE)


@detector(
    "sql.index",
    description="a CREATE INDEX statement or an index definition",
    paths=("*.py", "*.sql"),
)
def find_indexes(context: FileContext) -> Iterator[Match]:
    """Match `CREATE INDEX` SQL text, or a call of `create_index(…)` or `Index(…)`."""
    if context.path.endswith(".sql"):
        yield from match_lines(context, _INDEX)
        return
    if context.tree is None:
        return
    scopes = {id(node): scope for node, scope in walk_scoped(context.tree)}
    matches = [
        match_statement(call, scopes[id(call)])
        for call, text in find_sql_texts(context.tree)
        if _INDEX.search(text)
    ]
    matches.extend(match_calls(context.tree, "create_index", "Index"))
    yield from order_matches(matches)
