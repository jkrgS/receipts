"""Detectors for databases: PostgreSQL drivers, images and migrations."""

import ast
import re
from collections.abc import Iterator

from receipts.evidence.detectors.files import line_matches, whole_file
from receipts.evidence.detectors.framework import FileContext, Match, detector, file_name
from receipts.evidence.detectors.syntax import import_nodes, ordered, scoped, statement

_DRIVERS = ("psycopg", "psycopg2", "asyncpg")
_URL_PREFIXES = ("postgresql://", "postgresql+", "postgres://")
_IMAGE = re.compile(r"""^\s*image:\s*["']?postgres""")


@detector(
    "postgresql.driver",
    description="a PostgreSQL driver import, URL or image",
    paths=("*.py", "compose.y*ml", "docker-compose.y*ml"),
)
def find_drivers(context: FileContext) -> Iterator[Match]:
    if not context.path.endswith(".py"):
        yield from line_matches(context, _IMAGE)
        return
    if context.tree is None:
        return
    imported = {id(node) for node in import_nodes(context.tree, *_DRIVERS)}
    yield from ordered(
        statement(node, scope)
        for node, scope in scoped(context.tree)
        if isinstance(node, ast.Import | ast.ImportFrom | ast.Constant)
        and (id(node) in imported or _is_postgres_url(node))
    )


def _is_postgres_url(node: ast.AST) -> bool:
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
    if file_name(context.path) != "__init__.py":
        yield from whole_file(context)
