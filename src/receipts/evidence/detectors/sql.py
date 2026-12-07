"""Detectors for SQL, whether it sits in a `.sql` file or in Python code."""

import re
from collections.abc import Iterator

from receipts.evidence.detectors.files import line_matches
from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.sqltext import sql_texts
from receipts.evidence.detectors.syntax import call_matches, ordered, scoped, statement

_INDEX = re.compile(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\b", re.IGNORECASE)


@detector(
    "sql.index",
    description="a CREATE INDEX statement or an index definition",
    paths=("*.py", "*.sql"),
)
def find_indexes(context: FileContext) -> Iterator[Match]:
    if context.path.endswith(".sql"):
        yield from line_matches(context, _INDEX)
        return
    if context.tree is None:
        return
    scopes = {id(node): scope for node, scope in scoped(context.tree)}
    matches = [
        statement(call, scopes[id(call)])
        for call, text in sql_texts(context.tree)
        if _INDEX.search(text)
    ]
    matches.extend(call_matches(context.tree, "create_index", "Index"))
    yield from ordered(matches)
