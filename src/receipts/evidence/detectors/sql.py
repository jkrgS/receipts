"""Detectors for SQL, whether it sits in a `.sql` file or in Python code."""

import ast
import re
from collections.abc import Iterator
from typing import TypeGuard

from receipts.evidence.detectors.framework import FileContext, Match, detector
from receipts.evidence.detectors.sqltext import match_sql_calls, match_sql_texts
from receipts.evidence.detectors.syntax import (
    match_calls,
    match_statement,
    order_matches,
    walk_scoped,
)

_INDEX = re.compile(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\b", re.IGNORECASE)
_SCHEMA = re.compile(r"\bCREATE\s+TABLE\b", re.IGNORECASE)
_JOIN = re.compile(r"\bJOIN\b", re.IGNORECASE)
_QUERY = re.compile(r"^\s*(?:SELECT|INSERT|UPDATE|DELETE|WITH)\b", re.IGNORECASE)
_TRANSACTION = re.compile(r"\b(?:BEGIN|COMMIT)\b", re.IGNORECASE)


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


@detector("sql.schema", description="a CREATE TABLE statement", paths=("*.py", "*.sql"))
def find_schemas(context: FileContext) -> Iterator[Match]:
    """Match `CREATE TABLE` in SQL text."""
    yield from match_sql_texts(context, _SCHEMA)


@detector("sql.join", description="a query that joins tables", paths=("*.py", "*.sql"))
def find_joins(context: FileContext) -> Iterator[Match]:
    """Match `JOIN` in SQL text."""
    yield from match_sql_texts(context, _JOIN)


@detector(
    "sql.parameterized_query", description="a query that passes its parameters apart from its text"
)
def find_parameterized_queries(context: FileContext) -> Iterator[Match]:
    """Match an `execute` or `executemany` call of a query that passes parameters."""
    if context.tree is not None:
        yield from match_sql_calls(context.tree, _is_parameterized_query)


def _is_parameterized_query(call: ast.Call, text: str) -> bool:
    return (
        _calls_method(call, "execute", "executemany")
        and _QUERY.match(text) is not None
        and (len(call.args) > 1 or any(keyword.arg == "parameters" for keyword in call.keywords))
    )


@detector(
    "sql.transaction",
    description="a transaction: a with block, a commit or BEGIN",
    paths=("*.py", "*.sql"),
)
def find_transactions(context: FileContext) -> Iterator[Match]:
    """Match a `with <name>:` block around `execute`, a `commit` call, or `BEGIN` or `COMMIT`."""
    matches = list(match_sql_texts(context, _TRANSACTION))
    if context.tree is not None:
        matches.extend(
            match_statement(node, scope)
            for node, scope in walk_scoped(context.tree)
            if _calls_method(node, "commit") or _is_guarded_execute(node)
        )
    yield from order_matches(matches)


def _is_guarded_execute(node: ast.AST) -> TypeGuard[ast.With | ast.AsyncWith]:
    return (
        isinstance(node, ast.With | ast.AsyncWith)
        and any(isinstance(item.context_expr, ast.Name) for item in node.items)
        and any(_calls_method(inner, "execute") for stmt in node.body for inner in ast.walk(stmt))
    )


def _calls_method(node: ast.AST, *names: str) -> TypeGuard[ast.Call]:
    return (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in names
    )
