"""Detectors for SQL, whether it sits in a `.sql` file or in Python code."""

import re
from collections.abc import Iterator

from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.sqltext import match_sql_texts
from receipts.evidence.detectors.syntax import match_calls, order_matches

_INDEX = re.compile(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\b", re.IGNORECASE)


@detector(
    "sql.index",
    description="a CREATE INDEX statement or an index definition",
    paths=("*.py", "*.sql"),
)
def find_indexes(context: FileContext) -> Iterator[Match]:
    """Match `CREATE INDEX` SQL text, or a call of `create_index(…)` or `Index(…)`."""
    matches = list(match_sql_texts(context, _INDEX))
    if context.tree is not None:
        matches.extend(match_calls(context.tree, "create_index", "Index"))
    yield from order_matches(matches)
