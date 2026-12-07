import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param("db/session.py", "import psycopg2\n", ["<module>"], id="psycopg2"),
        pytest.param("app/db.py", "import psycopg\n", ["<module>"], id="psycopg"),
        pytest.param("app/db.py", "import psycopg2.extras\n", ["<module>"], id="submodule"),
        pytest.param("migrations_helper.py", "import asyncpg\n", ["<module>"], id="asyncpg"),
        pytest.param("app/db.py", "from psycopg import connect\n", ["<module>"], id="from-import"),
        pytest.param(
            "app/db.py", "from asyncpg.pool import Pool\n", ["<module>"], id="from-submodule"
        ),
        pytest.param(
            "app/db.py", "def f():\n    import psycopg\n", ["f"], id="import-in-a-function"
        ),
        pytest.param(
            "app/db.py", 'URL = "postgresql://u:p@h/db"\n', ["<module>"], id="postgresql-url"
        ),
        pytest.param(
            "app/db.py", 'URL = "postgresql+psycopg://u@h/db"\n', ["<module>"], id="driver-url"
        ),
        pytest.param("app/db.py", 'URL = "postgres://u@h/db"\n', ["<module>"], id="postgres-url"),
        pytest.param(
            "app/db.py",
            'def f(u):\n    return f"postgresql://{u}@h/db"\n',
            ["f"],
            id="f-string-url",
        ),
        pytest.param("app/db.py", "import sqlite3\n", [], id="sqlite"),
        pytest.param("app/db.py", "import psycopg_pool\n", [], id="longer-module-name"),
        pytest.param("app/db.py", "from .psycopg import x\n", [], id="relative-import"),
        pytest.param("app/db.py", 'URL = "mysql://u@h/db"\n', [], id="another-database"),
        pytest.param(
            "app/db.py", 'NOTE = "see postgresql://h/db"\n', [], id="url-not-at-the-start"
        ),
        pytest.param("app/db.py", "# import psycopg2\n", [], id="comment"),
    ],
)
def test_driver_in_python(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("postgresql.driver", path, source) == expected


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            "docker-compose.yml",
            "services:\n  db:\n    image: postgres:16\n",
            ["docker-compose.yml"],
            id="image",
        ),
        pytest.param(
            "compose.yaml",
            "services:\n  db:\n    image: postgres\n",
            ["compose.yaml"],
            id="compose-yaml",
        ),
        pytest.param(
            "compose.yml",
            'services:\n  db:\n    image: "postgres:16"\n',
            ["compose.yml"],
            id="double-quotes",
        ),
        pytest.param(
            "compose.yml",
            "services:\n  db:\n    image: 'postgres:16'\n",
            ["compose.yml"],
            id="single-quotes",
        ),
        pytest.param(
            "infra/docker-compose.yml",
            "services:\n  db:\n    image: postgresql:15\n",
            ["infra/docker-compose.yml"],
            id="in-a-folder",
        ),
        pytest.param(
            "compose.yml", "services:\n  cache:\n    image: redis:7\n", [], id="another-image"
        ),
        pytest.param(
            "compose.yml",
            "services:\n  db:\n    image: bitnami/postgresql\n",
            [],
            id="registry-prefix",
        ),
        pytest.param("compose.yml", "services:\n  db:\n    # image: postgres\n", [], id="comment"),
        pytest.param("compose.yml", "services:\n  db:\n    build: .\n", [], id="no-image"),
        pytest.param("ci.yml", "image: postgres\n", [], id="not-a-compose-file"),
    ],
)
def test_driver_image_in_a_compose_file(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("postgresql.driver", path, source) == expected


def test_a_compose_image_matches_its_line() -> None:
    source = "services:\n  db:\n    image: postgres:16\n    ports: []\n"

    assert find_spans("postgresql.driver", "compose.yml", source) == [(3, 3)]


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            "migrations/0001_init.py", "x = 1\n", ["migrations/0001_init.py"], id="root-folder"
        ),
        pytest.param(
            "app/migrations/0001.py", "x = 1\n", ["app/migrations/0001.py"], id="nested-folder"
        ),
        pytest.param(
            "alembic/versions/ab12_add.py",
            "x = 1\n",
            ["alembic/versions/ab12_add.py"],
            id="alembic",
        ),
        pytest.param(
            "app/alembic/versions/ab12.py",
            "x = 1\n",
            ["app/alembic/versions/ab12.py"],
            id="nested-alembic",
        ),
        pytest.param(
            "db/migrations/002.sql", "SELECT 1;\n", ["db/migrations/002.sql"], id="sql-file"
        ),
        pytest.param("migrations/__init__.py", "x = 1\n", [], id="init-file"),
        pytest.param("app/migrations/__init__.py", "x = 1\n", [], id="nested-init-file"),
        pytest.param("migrations/0001.py", "", [], id="empty-file"),
        pytest.param("src/migration/0001.py", "x = 1\n", [], id="singular-folder"),
        pytest.param("migrations_old/0001.py", "x = 1\n", [], id="longer-folder-name"),
        pytest.param("app/models.py", "x = 1\n", [], id="not-a-migration"),
        pytest.param("alembic/env.py", "x = 1\n", [], id="alembic-outside-versions"),
    ],
)
def test_migration(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("postgresql.migration", path, source) == expected


def test_a_migration_matches_the_whole_file() -> None:
    assert find_spans("postgresql.migration", "migrations/1.py", "a = 1\nb = 2\nc = 3\n") == [
        (1, 3)
    ]
