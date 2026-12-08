"""Detectors for databases: PostgreSQL drivers, images and migrations."""

import ast
import re
from collections.abc import Iterator
from typing import TypeGuard

from receipts.evidence.detectors.files import COMPOSE_FILES, match_lines, match_whole_file
from receipts.evidence.detectors.framework import FileContext, Match, detector, get_file_name
from receipts.evidence.detectors.scopes import (
    walk_scoped,
)
from receipts.evidence.detectors.syntax import (
    match_calls,
    match_imports,
    match_statement,
    order_matches,
)

_DRIVERS = ("psycopg", "psycopg2", "asyncpg")
_URL_PREFIXES = ("postgresql://", "postgresql+", "postgres://")
_IMAGE = re.compile(r"""^\s*image:\s*["']?postgres""")


@detector(
    "postgresql.driver",
    description="a PostgreSQL driver import, URL or image",
    paths=("*.py", *COMPOSE_FILES),
)
def find_drivers(context: FileContext) -> Iterator[Match]:
    """Match a PostgreSQL driver import or URL in Python, or a postgres image in Compose."""
    if not context.path.endswith(".py"):
        yield from match_lines(context, _IMAGE)
        return
    if context.tree is None:
        return
    urls = (
        match_statement(node, scope)
        for node, scope in walk_scoped(context.tree)
        if _is_postgres_url(node)
    )
    yield from order_matches([*match_imports(context.tree, *_DRIVERS), *urls])


def _is_postgres_url(node: ast.AST) -> TypeGuard[ast.Constant]:
    return (
        isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and node.value.startswith(_URL_PREFIXES)
    )


@detector(
    "postgresql.migration",
    description="a database migration file",
    paths=("migrations/*", "*/migrations/*", "alembic/versions/*", "*/alembic/versions/*"),
)
def find_migrations(context: FileContext) -> Iterator[Match]:
    """Match the whole of a migration file other than `__init__.py`."""
    if get_file_name(context.path) != "__init__.py":
        yield from match_whole_file(context)


@detector("sqlite.connect", description="a connection to a SQLite database")
def find_sqlite_connections(context: FileContext) -> Iterator[Match]:
    """Match a call of `sqlite3.connect(…)`."""
    if context.tree is not None:
        yield from match_calls(context.tree, "sqlite3.connect")
