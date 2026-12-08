# Fix S5 round-2 findings

general · anthropic/claude-sonnet-5-5 · 2026-12-07 13:55 UTC · parent: 15-continuing-a-stalled-plan-from-prior-session.md

**User**

> You are a subagent spawned by another session.
> You are the Sonnet builder for `receipts`, with fresh context. Fix four small review findings on slice S5, in new commits, and report. Never push.
>
> Repository: `~/projects/proxify-hackathon-2026` (Python 3.13, uv). HEAD is `d1d0c69`. Read `AGENTS.md`, `docs/conventions.md` and `.claude/skills/check/SKILL.md` first. Read the specs as committed at HEAD, especially evidence §1 (records) and §3 (helpers and test tables).
>
> **Working overnight.** Don't run `git config`, `git -c`, `git reset`, `git clean` or `git push`. Don't touch any path outside the repository, `/tmp` included. Each of these asks the sleeping owner and stalls the night.
>
> **Rules.** Never amend, rebase or reset. Never edit, stage or commit anything under `docs/` or `.worklog/`; stage only your own files, by path. Use conventional commits, each ending with `Decision: D1`. A failing test lands in the same commit as its fix. Every module and test file stays at 200 lines or fewer. Before each commit, run the whole `check` skill, gates and guards:
> - `uv run --locked ruff format .`
> - `uv run --locked ruff check --fix .`
> - `uv run --locked mypy`
> - `uv run --locked pytest`
> - `GITHUB_ACTIONS=true uv run --locked pytest`
> - the guards for Python only, secrets, personal data and the denylist
> - `uv run --quiet --script scripts/githooks/commit_msg.py --range d1d0c69..HEAD`, after committing
>
> **The findings**
> 1. In `src/receipts/evidence/detectors/sqltext.py`, `_plain` (about line 67) and `_declared` (about line 75) don't start with a verb. Rename them, for example `_find_plain_assignments` and `_list_declared_names`, and update every caller.
> 2. In `src/receipts/evidence/_diff.py`, about line 10, the record boundary accepts a sha of 40 to 64 hex digits. Evidence §1 now says 40 or 64. Change the pattern to `(?:[0-9a-f]{40}|[0-9a-f]{64})` and add a `test_diff.py` case with a record whose sha has 64 digits. Write the failing test first.
> 3. Evidence §3 gives a table `path` as a third column for a detector whose paths aren't the default. Three tables leave it out: `test_infra.py::test_non_root`, `test_databases.py::test_driver_in_python` and `test_sql.py::test_index_in_python`. Add the column, with each case's real path, such as a Dockerfile path for `docker.non_root`.
> 4. These tests are still named after the helpers' old names; rename each after the new helper name:
>    - `tests/evidence/detectors/test_syntax.py`, about lines 41, 63, 105 and 148 (`import_nodes`, `dotted`, `decorators`, `route_calls`);
>    - `test_syntax_nodes.py`, about lines 18, 29, 50, 60, 79, 97, 105 and 123 (`own_nodes`, `parameters`, `annotated`, `definition`, `statement`, `status_code`);
>    - `test_syntax_scope.py`, about lines 7 and 39 (`scoped`).
>
> Report in under 25 lines: each commit (sha, subject), the final line of every gate and guard, and anything you stopped on.

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git status --short | head; git log --oneline | head -3; cat .claude/skills/check/SKILL.md; sed -n 1,80p docs/conventions.md
```

```
1184a15 docs(specs): allow SHA-256 commit ids and list build_context's export
3468e34 ci: add a manual workflow that proves the API key works
8f827da docs(specs): rewrap the evals workflow paragraph and match build_context
---
name: check
description: Use before every commit, when asked to validate work, or when /check is run. Runs the gates CI runs (lock, format, lint, types, tests, and the tests as CI runs them) with safe auto-fixes, then the hackathon guards (Python only, no secrets or personal data, the commit rules, work log under 200 lines), and reports a verdict.
---

# /check

"Is this ready to commit?" Run every gate from the repository root, fix what is safe to fix, and
report every result in one run. Never stop at the first failure.

## 1. Python gates

| Gate | Command | When it fails |
|---|---|---|
| lock | `uv sync --locked` | `pyproject.toml` changed: run `uv lock`, run the gate again, and say `uv.lock` must be committed |
| format | `uv run --locked ruff format --check .` | run `uv run --locked ruff format .`, then check again |
| lint | `uv run --locked ruff check .` | run `uv run --locked ruff check --fix .`, check again, and fix the rest by hand; never `--unsafe-fixes` |
| types | `uv run --locked mypy` | fix the code; a `# type: ignore[code]` needs a reason |
| tests | `uv run --locked pytest` | fix the code or the test, whichever the spec says is wrong |
| tests as CI | `GITHUB_ACTIONS=true uv run --locked pytest` | Typer forces color in CI: compare output as plain text (`docs/conventions.md`) |

## 2. Hackathon guards

These hold from the first commit. Each command prints locations only, never the matched text, so a
secret or a private name can't leak into the session log. Each guard passes when it prints
nothing, except the commit rules, which print how many commits they checked.

```

… 146 more lines

→ `grep`

```
pattern: _plain|_declared
path: ~/projects/proxify-hackathon-2026
include: *.py
```

```
Found 5 matches
~/projects/proxify-hackathon-2026/src/receipts/evidence/detectors/sqltext.py:
  Line 56:         id(target): _read_string(value) for node in nodes for target, value in _plain(node)

  Line 62:             for name in _declared(node):

  Line 67: def _plain(node: ast.AST) -> Iterator[tuple[ast.Name, ast.expr]]:

  Line 75: def _declared(node: ast.AST) -> list[str]:


~/projects/proxify-hackathon-2026/tests/service/test_planning_gap.py:
  Line 161: def test_reset_alone_returns_the_plain_gap(session: Session, stored_maya: Profile) -> None:
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/evidence/_diff.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/evidence/_diff.py, lines 1-74
1: """Parsing `git log -p` output into commits and the lines each one added."""
2: 
3: import ast
4: import re
5: from collections.abc import Iterator
6: from dataclasses import dataclass
7: from datetime import datetime
8: 
9: # A record starts at a separator that a sha follows, so a stray separator in a diff line is text.
10: _RECORD = re.compile(r"\x1e(?=[0-9a-f]{40,64}\x1f)")
11: _HUNK = re.compile(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")
12: 
13: 
14: @dataclass(frozen=True, slots=True)
15: class Commit:
16:     """A commit's id, time and subject; the author is never read."""
17: 
18:     sha: str
19:     committed_at: datetime
20:     subject: str
21: 
22: 
23: @dataclass(frozen=True, slots=True)
24: class FileChange:
25:     """A file a commit changed, with the 1-based lines it added or changed."""
26: 
27:     commit: Commit
28:     path: str
29:     added: frozenset[int]
```

… 45 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git log --oneline | grep -n d1d0c69; git status --short; cat tests/evidence/test_diff.py | head -60; wc -l tests/evidence/test_diff.py; sed -n 50,90p src/receipts/evidence/detectors/sqltext.py
```

```
from datetime import UTC, datetime

import pytest

from receipts.evidence._diff import parse_log
from receipts.evidence.git import Commit

SHA = "a" * 40


def record(body: str, sha: str = SHA) -> str:
    return f"\x1e{sha}\x1f2026-12-07T10:00:00+00:00\x1fsubject\n\n{body}"


def parse(output: str) -> list[tuple[str, list[int]]]:
    return [
        (change.path, sorted(change.added))
        for _, changes in parse_log(output)
        for change in changes
    ]


def test_an_empty_output_has_no_commits() -> None:
    assert list(parse_log("")) == []


def test_a_record_gives_the_commit_and_its_files() -> None:
    body = (
        "diff --git a/x.py b/x.py\nindex 1..2 100644\n--- a/x.py\n+++ b/x.py\n"
        "@@ -3 +3,2 @@\n+a\n+b\n"
```

… 72 more lines

→ `grep`

```
pattern: ^## |^### |third column|`path`
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
```

```
Found 9 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md:
  Line 13: ## 1. Reading git (`evidence/git.py`)

  Line 129: ## 2. Detector framework (`evidence/detectors/`)

  Line 255: ## 3. Detectors, v1

  Line 399: parametrized table of `(source, expected_symbols)`, with `path` as a third column for a detector

  Line 404: ## 4. Redaction (`evidence/redact.py`)

  Line 435: ## 5. Matching requirements (`evidence/match.py`)

  Line 458: ## 6. Verify (`service/scanning.py`, `service/verifying.py`)

  Line 564: - It returns `None` for no remote, another host, any other path shape, or a commit hit (`path`

  Line 572: ## 7. Post-commit hook (`service/hooks.py`, E1)
```

**User**

> A correction: HEAD is `1184a15`, not `d1d0c69`, which doesn't exist. Read the specs at `1184a15`, and run the commit-rules check as `--range 1184a15..HEAD`.

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git rev-parse --short HEAD; git status --short; sed -n 395,403p docs/specs/2026-12-06-receipts-evidence.md; sed -n 60,92p tests/evidence/test_diff.py; grep -n "def test_non_root" -B22 -A12 tests/evidence/detectors/test_infra.py
```

```
1184a15
| `pandas.merge` | S7 | in a file that imports `pandas`: a call of `merge(…)` |

Every detector has a positive and a negative case in `tests/evidence/detectors/`, in one test
file per module, split as `test_<module>_<aspect>.py` where the 200-line limit needs it. Each is a
parametrized table of `(source, expected_symbols)`, with `path` as a third column for a detector
whose paths aren't the default. The `fastapi.request_model`
table includes a model imported relatively, one imported from a third-party package, and a
negative case `db: Annotated[Session, Depends(get_session)]`.

        pytest.param('+++ "b/a\\tb.py"', "a\tb.py", id="quoted-escape"),
        pytest.param("+++ /dev/null", None, id="deleted-file"),
        pytest.param('+++ "b/broken\\xzz.py"', None, id="undecodable-quoted-path"),
        pytest.param('+++ "b/unterminated', None, id="unterminated-quote"),
        pytest.param("+++ c/other.py", None, id="unexpected-prefix"),
    ],
)
def test_the_plus_header_names_the_file(plus_line: str, expected: str | None) -> None:
    body = f"diff --git a/x b/x\n--- a/x\n{plus_line}\n@@ -0,0 +1 @@\n+one\n"

    assert parse(record(body)) == ([(expected, [1])] if expected else [])


def test_a_plus_line_in_a_hunk_is_not_a_file_header() -> None:
    body = "diff --git a/x.py b/x.py\n--- a/x.py\n+++ b/x.py\n@@ -0,0 +1,2 @@\n+one\n+++ b/y.py\n"

    assert parse(record(body)) == [("x.py", [1, 2])]


def test_a_separator_inside_a_diff_line_does_not_split_the_record() -> None:
```

… 52 more lines

→ `grep`

```
pattern: def test_driver_in_python|def test_index_in_python
path: ~/projects/proxify-hackathon-2026/tests
```

```
Found 2 matches
~/projects/proxify-hackathon-2026/tests/evidence/detectors/test_databases.py:
  Line 28: def test_driver_in_python(source: str, expected: list[str]) -> None:


~/projects/proxify-hackathon-2026/tests/evidence/detectors/test_sql.py:
  Line 52: def test_index_in_python(source: str, expected: list[str]) -> None:
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026/tests/evidence/detectors && sed -n 1,30p test_databases.py; sed -n 1,56p test_sql.py; sed -n 1,20p test_infra.py; wc -l test_*.py; grep -n "^def test_\|^from\|^import" test_syntax.py test_syntax_nodes.py test_syntax_scope.py; grep -n "^def \|^async def " ../../../src/receipts/evidence/detectors/syntax*.py
```

```
import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("import psycopg2\n", ["<module>"], id="psycopg2"),
        pytest.param("import psycopg\n", ["<module>"], id="psycopg"),
        pytest.param("import psycopg2.extras\n", ["<module>"], id="submodule"),
        pytest.param("import asyncpg\n", ["<module>"], id="asyncpg"),
        pytest.param("from psycopg import connect\n", ["<module>"], id="from-import"),
        pytest.param("from asyncpg.pool import Pool\n", ["<module>"], id="from-submodule"),
        pytest.param("def f():\n    import psycopg\n", ["f"], id="import-in-a-function"),
        pytest.param('URL = "postgresql://u:p@h/db"\n', ["<module>"], id="postgresql-url"),
        pytest.param('URL = "postgresql+psycopg://u@h/db"\n', ["<module>"], id="driver-url"),
        pytest.param('URL = "postgres://u@h/db"\n', ["<module>"], id="postgres-url"),
        pytest.param('def f(u):\n    return f"postgresql://{u}@h/db"\n', ["f"], id="f-string-url"),
        pytest.param("import sqlite3\n", [], id="sqlite"),
        pytest.param("import psycopg_pool\n", [], id="longer-module-name"),
        pytest.param("from .psycopg import x\n", [], id="relative-import"),
        pytest.param('URL = "mysql://u@h/db"\n', [], id="another-database"),
        pytest.param('NOTE = "see postgresql://h/db"\n', [], id="url-not-at-the-start"),
        pytest.param("# import psycopg2\n", [], id="comment"),
    ],
)
def test_driver_in_python(source: str, expected: list[str]) -> None:
    assert find_symbols("postgresql.driver", "app/db.py", source) == expected

```

… 150 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sed -i '' 's/\b_plain\b/_find_plain_assignments/g; s/\b_declared\b/_list_declared_names/g' src/receipts/evidence/detectors/sqltext.py && uv run --locked ruff format src && git diff --stat && grep -n "_find_plain\|_list_declared" src/receipts/evidence/detectors/sqltext.py
cat >> tests/evidence/test_diff.py <<'EOF'


def test_a_sha256_commit_id_is_a_record() -> None:
    sha = "c" * 64
    body = "diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -0,0 +1 @@\n+one\n"

    commits = [(commit.sha, len(changes)) for commit, changes in parse_log(record(body, sha))]

    assert commits == [(sha, 1)]


@pytest.mark.parametrize("length", [39, 41, 63, 65])
def test_a_hex_run_of_another_length_is_not_a_record(length: int) -> None:
    assert list(parse_log(record("", "d" * length))) == []
EOF
uv run --locked pytest tests/evidence/test_diff.py -q 2>&1 | tail -8
```

```
60 files left unchanged
E         
E         Left contains one more item: (Commit(sha='ddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd', committed_at=datetime.datetime(2026, 12, 7, 10, 0, tzinfo=datetime.timezone.utc), subject='subject'), [])
E         Use -v to get more diff

tests/evidence/test_diff.py:106: AssertionError
=========================== short test summary info ============================
FAILED tests/evidence/test_diff.py::test_a_hex_run_of_another_length_is_not_a_record[41]
FAILED tests/evidence/test_diff.py::test_a_hex_run_of_another_length_is_not_a_record[63]
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git status --short; grep -n "_find_plain\|_list_declared\|_plain\|_declared" src/receipts/evidence/detectors/sqltext.py
```

```
 M tests/evidence/test_diff.py
56:        id(target): _read_string(value) for node in nodes for target, value in _plain(node)
62:            for name in _declared(node):
67:def _plain(node: ast.AST) -> Iterator[tuple[ast.Name, ast.expr]]:
75:def _declared(node: ast.AST) -> list[str]:
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && perl -pi -e 's/\b_plain\b/_find_plain_assignments/g; s/\b_declared\b/_list_declared_names/g' src/receipts/evidence/detectors/sqltext.py && uv run --locked ruff format src && git diff --stat -- src && sed -i '' 's/{40,64}/{40}|[0-9a-f]{64}/' src/receipts/evidence/_diff.py; sed -n 10p src/receipts/evidence/_diff.py
```

```
1 file reformatted, 59 files left unchanged
 src/receipts/evidence/detectors/sqltext.py | 10 ++++++----
 1 file changed, 6 insertions(+), 4 deletions(-)
_RECORD = re.compile(r"\x1e(?=[0-9a-f]{40}|[0-9a-f]{64}\x1f)")
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/evidence/_diff.py
oldString: (?=[0-9a-f]{40}|[0-9a-f]{64}\x1f)
newString: (?=(?:[0-9a-f]{40}|[0-9a-f]{64})\x1f)
```

```
Edited src/receipts/evidence/_diff.py (1 replacement)
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat > /dev/null <<'EOF'
EOF
gates() { uv sync --locked 2>&1 | tail -1; uv run --locked ruff format . | tail -1; uv run --locked ruff check --fix . | tail -1; uv run --locked mypy | tail -1; uv run --locked pytest -q 2>&1 | tail -1; GITHUB_ACTIONS=true uv run --locked pytest -q 2>&1 | tail -1; echo "py-only:"; git ls-files -co --exclude-standard | grep -E '\.(js|mjs|cjs|jsx|ts|tsx|php|go|rb|java|kts?|rs|exs?|cs|swift|dart)$|(^|/)(package\.json|composer\.json|go\.mod|Cargo\.toml)$'; echo "secrets:"; git grep --untracked -n -I -E 'sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' | cut -d: -f1,2; echo "personal:"; git grep --untracked -n -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/' | grep -v -E '@example\.(com|org|net)|git@github\.com' | cut -d: -f1,2; echo "denylist:"; f="$(git rev-parse --git-common-dir)/info/denylist"; [ ! -s "$f" ] || git grep --untracked -l -i -I -F -f "$f"; echo "worklog: $(wc -l < .worklog/README.md)"; }
git stash list >/dev/null; gates; wc -l src/receipts/evidence/detectors/sqltext.py src/receipts/evidence/_diff.py tests/evidence/test_diff.py
```

```
Checked 42 packages in 1ms
209 files left unchanged
All checks passed!
Success: no issues found in 198 source files
........................                                                 [100%]
........................                                                 [100%]
py-only:
secrets:
personal:
denylist:
worklog:      195
      92 src/receipts/evidence/detectors/sqltext.py
      74 src/receipts/evidence/_diff.py
     106 tests/evidence/test_diff.py
     272 total
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add src/receipts/evidence/detectors/sqltext.py && git commit -q -F - <<'EOF'
refactor(evidence): start the sqltext helper names with a verb

Decision: D1
EOF
git add src/receipts/evidence/_diff.py tests/evidence/test_diff.py && git commit -q -F - <<'EOF'
fix(evidence): accept only 40 or 64 hex digits as a commit id

A record boundary matched 41 to 63 digits too, so a diff line holding
a separator and a long hex run could split a record.

Decision: D1
EOF
git log --oneline -3; git status --short
```

```
ede90fa fix(evidence): accept only 40 or 64 hex digits as a commit id
56e7b51 refactor(evidence): start the sqltext helper names with a verb
1184a15 docs(specs): allow SHA-256 commit ids and list build_context's export
 M docs/plans/2026-12-06-receipts-build.md
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026/tests/evidence/detectors && perl -pi -e 's/def test_non_root\(source: str, expected: list\[str\]\) -> None:/def test_non_root(path: str, source: str, expected: list[str]) -> None:/; s/find_symbols\("docker.non_root", "Dockerfile", source\)/find_symbols("docker.non_root", path, source)/' test_infra.py
perl -pi -e 's/def test_driver_in_python\(source/def test_driver_in_python(path: str, source/; s/find_symbols\("postgresql.driver", "app\/db.py", source\)/find_symbols("postgresql.driver", path, source)/' test_databases.py
perl -pi -e 's/def test_index_in_python\(source/def test_index_in_python(path: str, source/; s/find_symbols\("sql.index", "app\/db.py", source\)/find_symbols("sql.index", path, source)/' test_sql.py
git diff --stat .; sed -n 57,60p test_infra.py
```

```
 tests/evidence/detectors/test_databases.py | 4 ++--
 tests/evidence/detectors/test_infra.py     | 4 ++--
 tests/evidence/detectors/test_sql.py       | 4 ++--
 3 files changed, 6 insertions(+), 6 deletions(-)
@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("FROM a\nUSER app\n", ["Dockerfile"], id="named-user"),
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026/tests/evidence/detectors && uv run --locked python -I - <<'EOF'
import re
from pathlib import Path

for name, path, func in [
    ("test_infra.py", "Dockerfile", "test_non_root"),
    ("test_databases.py", "app/db.py", "test_driver_in_python"),
    ("test_sql.py", "app/db.py", "test_index_in_python"),
]:
    file = Path(name)
    text = file.read_text()
    end = text.index(f"def {func}(")
    start = text.rindex("@pytest.mark.parametrize(", 0, end)
    block = text[start:end]
    block = block.replace('("source", "expected")', '("path", "source", "expected")', 1)
    block = re.sub(r"pytest\.param\(\s*", f'pytest.param("{path}", ', block)
    file.write_text(text[:start] + block + text[end:])
EOF
cd ../../.. && uv run --locked ruff format tests/evidence/detectors && git diff tests/evidence/detectors/test_sql.py | head -40; wc -l tests/evidence/detectors/test_{infra,databases,sql}.py
```

```
3 files reformatted, 21 files left unchanged
diff --git a/tests/evidence/detectors/test_sql.py b/tests/evidence/detectors/test_sql.py
index 13949fe..a9401ad 100644
--- a/tests/evidence/detectors/test_sql.py
+++ b/tests/evidence/detectors/test_sql.py
@@ -4,53 +4,78 @@ from tests.evidence.detectors.cases import find_spans, find_symbols
 
 
 @pytest.mark.parametrize(
-    ("source", "expected"),
+    ("path", "source", "expected"),
     [
-        pytest.param('conn.execute("CREATE INDEX ix ON t (a)")\n', ["<module>"], id="create-index"),
         pytest.param(
-            'conn.execute("create unique index ix on t (a)")\n', ["<module>"], id="unique"
+            "app/db.py",
+            'conn.execute("CREATE INDEX ix ON t (a)")\n',
+            ["<module>"],
+            id="create-index",
+        ),
+        pytest.param(
+            "app/db.py",
+            'conn.execute("create unique index ix on t (a)")\n',
+            ["<module>"],
+            id="unique",
         ),
         pytest.param(
+            "app/db.py",
             'def f(c):\n    c.execute("""\n  CREATE\n  INDEX ix ON t (a)""")\n',
             ["f"],
```

… 15 more lines

Now finding 4 renames.

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026/tests/evidence/detectors && perl -pi -e 's/def test_import_nodes_/def test_find_import_nodes_/; s/def test_dotted\(/def test_format_dotted(/; s/def test_decorators_name_/def test_list_decorators_name_/; s/def test_route_calls_are_/def test_list_route_calls_are_/' test_syntax.py
perl -pi -e 's/def test_own_nodes_/def test_walk_own_nodes_/; s/def test_parameters_pair/def test_list_parameters_pair/; s/def test_annotated\(/def test_split_annotated(/; s/def test_annotated_of_/def test_split_annotated_of_/; s/def test_definition_/def test_match_definition_/; s/def test_statement_/def test_match_statement_/; s/def test_status_code\(/def test_get_status_code(/' test_syntax_nodes.py
perl -pi -e 's/def test_scoped_/def test_walk_scoped_/' test_syntax_scope.py
cd ../../..; git diff -U0 tests/evidence/detectors/test_syntax*.py | grep '^[+-]def'; uv run --locked ruff format tests | tail -1
```

```
-def test_import_nodes_gives_the_statements_of_any_listed_module() -> None:
+def test_find_import_nodes_gives_the_statements_of_any_listed_module() -> None:
-def test_dotted(source: str, expected: str) -> None:
+def test_format_dotted(source: str, expected: str) -> None:
-def test_decorators_name_what_a_called_decorator_calls() -> None:
+def test_list_decorators_name_what_a_called_decorator_calls() -> None:
-def test_route_calls_are_the_decorators_that_call_a_verb() -> None:
+def test_list_route_calls_are_the_decorators_that_call_a_verb() -> None:
-def test_own_nodes_never_enters_a_nested_function_class_or_lambda() -> None:
+def test_walk_own_nodes_never_enters_a_nested_function_class_or_lambda() -> None:
-def test_parameters_pair_each_one_with_its_default() -> None:
+def test_list_parameters_pair_each_one_with_its_default() -> None:
-def test_annotated(source: str, base: str, metadata: list[str]) -> None:
+def test_split_annotated(source: str, base: str, metadata: list[str]) -> None:
-def test_annotated_of_no_annotation_is_nothing() -> None:
+def test_split_annotated_of_no_annotation_is_nothing() -> None:
-def test_definition_starts_at_the_first_decorator_and_is_named_after_the_function() -> None:
+def test_match_definition_starts_at_the_first_decorator_and_is_named_after_the_function() -> None:
-def test_definition_without_decorators_starts_at_its_own_line() -> None:
+def test_match_definition_without_decorators_starts_at_its_own_line() -> None:
-def test_statement_spans_the_node_and_takes_the_given_scope() -> None:
+def test_match_statement_spans_the_node_and_takes_the_given_scope() -> None:
-def test_status_code(source: str, expected: str | None) -> None:
+def test_get_status_code(source: str, expected: str | None) -> None:
-def test_scoped_names_the_nearest_function_or_class_around_every_node() -> None:
+def test_walk_scoped_names_the_nearest_function_or_class_around_every_node() -> None:
-def test_scoped_gives_a_definition_the_scope_around_it_and_visits_in_source_order() -> None:
+def test_walk_scoped_gives_a_definition_the_scope_around_it_and_visits_in_source_order() -> None:
134 files left unchanged
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && uv sync --locked 2>&1 | tail -1; uv run --locked ruff format . | tail -1; uv run --locked ruff check --fix . | tail -1; uv run --locked mypy | tail -1; uv run --locked pytest 2>&1 | tail -1; echo "rc=$?"; GITHUB_ACTIONS=true uv run --locked pytest 2>&1 | tail -1; git ls-files -co --exclude-standard | grep -E '\.(js|mjs|cjs|jsx|ts|tsx|php|go|rb|java|kts?|rs|exs?|cs|swift|dart)$|(^|/)(package\.json|composer\.json|go\.mod|Cargo\.toml)$'; git grep --untracked -n -I -E 'sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' | cut -d: -f1,2; git grep --untracked -n -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/' | grep -v -E '@example\.(com|org|net)|git@github\.com' | cut -d: -f1,2; f="$(git rev-parse --git-common-dir)/info/denylist"; [ ! -s "$f" ] || git grep --untracked -l -i -I -F -f "$f"; wc -l < .worklog/README.md; git status --short
```

```
Checked 42 packages in 1ms
209 files left unchanged
All checks passed!
Success: no issues found in 198 source files
1536 passed in 24.48s
rc=0
1536 passed in 24.74s
     196
 M tests/evidence/detectors/test_databases.py
 M tests/evidence/detectors/test_infra.py
 M tests/evidence/detectors/test_sql.py
 M tests/evidence/detectors/test_syntax.py
 M tests/evidence/detectors/test_syntax_nodes.py
 M tests/evidence/detectors/test_syntax_scope.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add tests/evidence/detectors/test_{databases,infra,sql}.py && git commit -q -F - <<'EOF'
test(evidence): give three detector tables a path column

Decision: D1
EOF
git add tests/evidence/detectors/test_syntax.py tests/evidence/detectors/test_syntax_nodes.py tests/evidence/detectors/test_syntax_scope.py && git commit -q -F - <<'EOF'
test(evidence): name the syntax tests after the renamed helpers

Decision: D1
EOF
git log --oneline 1184a15..HEAD; git status --short; uv run --quiet --script scripts/githooks/commit_msg.py --range 1184a15..HEAD; wc -l tests/evidence/detectors/test_*.py | sort -n | tail -2
```

```
f1c6014 test(evidence): name the syntax tests after the renamed helpers
cbf8504 test(evidence): give three detector tables a path column
a95d98c docs(plan): keep the plan to the build and its engineering choices
ede90fa fix(evidence): accept only 40 or 64 hex digits as a commit id
56e7b51 refactor(evidence): start the sqltext helper names with a verb
commit-msg: checked 5 commits
     170 tests/evidence/detectors/test_fastapi_params.py
    2150 total
```

All four findings are fixed in four new commits on top of `1184a15`. Nothing was pushed, and every gate and guard passed.

Commits:
- `56e7b51` refactor(evidence): start the sqltext helper names with a verb. `_plain` is now `_find_plain_assignments` and `_declared` is now `_list_declared_names`.
- `ede90fa` fix(evidence): accept only 40 or 64 hex digits as a commit id. The pattern is now `(?:[0-9a-f]{40}|[0-9a-f]{64})`. I added a 64-digit record case and a case for hex runs of 39, 41, 63 and 65 digits. The 41 and 63 cases failed before the fix.
- `cbf8504` test(evidence): give three detector tables a path column. `test_non_root` uses `Dockerfile`; `test_driver_in_python` and `test_index_in_python` use `app/db.py`.
- `f1c6014` test(evidence): name the syntax tests after the renamed helpers. This covers all 13 tests across `test_syntax.py`, `test_syntax_nodes.py` and `test_syntax_scope.py`.

All commits carry `Decision: D1`.

Gate results, from the last run before commits 3 and 4:
- lock: `Checked 42 packages in 1ms`
- format: `209 files left unchanged`
- lint: `All checks passed!`
- types: `Success: no issues found in 198 source files`
- tests: `1536 passed in 24.48s`
- tests as CI: `1536 passed in 24.74s`
- Python only, secrets, personal data, private names: all printed nothing.
- work log: 196 lines
- commit rules: `commit-msg: checked 5 commits` for `--range 1184a15..HEAD`. The fifth is `a95d98c`, a docs commit that isn't mine.

Not run as written:
- **Gate timing:** I ran the gates on the working tree with all my edits present, before commits 3 and 4. I did not run them again between the two test commits. I ran the commit-rules check once, after the last commit.
- **Docs edit:** `docs/plans/2026-12-06-receipts-build.md` showed as modified mid-run, then landed as `a95d98c`. I did not touch it.

I stopped on nothing.
