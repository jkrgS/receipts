# Add the conventions test

general · anthropic/claude-sonnet-5-5 · 2026-12-06 21:53 UTC · parent: 01-hackathon-go-beyond-your-stack.md

**User**

> You are a subagent spawned by another session.
> Add one test module to the git repository at `~/projects/proxify-hackathon-2026`, a Python 3.13 hackathon entry called "receipts". Judges score idiomatic Python and read the git history, and that history is permanent. You are a subagent with fresh context, and you can't ask questions: wherever a rule below says to stop, stop and put it in your final report.
>
> ## Read first
>
> `AGENTS.md`, `docs/conventions.md` (especially "Markdown" and "Code style"), architecture spec `docs/specs/2026-12-06-receipts-architecture.md` §7, and the existing helpers `tests/layering.py`, `tests/test_architecture.py` and `tests/githooks/test_hooks.py` for this repo's style. Run `git status --short --branch`. The tree must be clean at `faded47`, 29 commits ahead of `origin/main`; stop and report if it isn't.
>
> ## What to build
>
> The owner's rule D9 says conventions that a tool can check get checked by a test. Two rules qualify.
>
> **1. `tests/conventions.py`**, a helper module that pytest doesn't collect, like `tests/layering.py`:
>
> ```python
> MAX_WIDTH = 100
> MAX_LINES = 200
>
> def find_wide_lines(path: str, text: str) -> list[str]
>     """Return `<path>:<line> (<width>)` for every prose line wider than MAX_WIDTH."""
>
> def find_long_modules(files: Mapping[str, str]) -> list[str]
>     """Return `<path> (<n> lines)` for every text with more than MAX_LINES lines."""
> ```
>
> `find_wide_lines` measures `len(line)` on each line of `text.splitlines()`, numbered from 1. It skips:
> - **Frontmatter.** When the first line is exactly `---`, everything up to and including the next line that is exactly `---`.
> - **Fenced code.** A line whose stripped text starts with three or more backticks, or three or more tildes, opens a fence. The fence closes at the next line whose stripped text consists only of that character, repeated at least as many times as in the opening, as CommonMark has it. So a line like ```` ```text ```` inside a backtick fence does not close it. Both fence lines and everything between them are skipped. Fences may be indented, as they are inside list items.
> - **Tables:** lines whose stripped text starts with `|`.
> - **Headings:** lines whose stripped text matches `#{1,6}(\s|$)`.
> - **Work log commit lists:** lines starting with `- **Commits:**`, only when `path` is `.worklog/README.md`.
>
> `find_long_modules` counts lines with `len(text.splitlines())`. Both functions return their findings in input order.
>
> **2. `tests/test_conventions.py`**:
> - **Self-tests** on hand-written inputs, as tables in `pytest.mark.parametrize`. A prose line of 101 characters is reported with its line number and width; one of exactly 100 is not. A 101-character line is not reported in each exempt place: a table row, a heading, inside a backtick fence, inside a tilde fence, inside an indented fence in a list item, in frontmatter. A long line after ```` ```text ```` inside a backtick fence is still skipped. A long line right after a fence closes is reported. A `- **Commits:**` line is exempt in `.worklog/README.md` and reported under any other path. Then a module of 200 lines passes, and one of 201 is reported.
> - **Repo tests.** Every Markdown file this repository tracks or would track (`git ls-files -co --exclude-standard -z -- '*.md'`, run in the repo root) has no wide lines, except files under `docs/challenge/` (the starter kit, kept as it came) and symlinks (`CLAUDE.md` links to `AGENTS.md`, which is checked anyway). Every such `*.py` file has 200 lines or fewer. Skip paths that are no longer on disk. Each test asserts that its list of findings is empty, so one failure shows every finding. Skip with a reason when the repo root has no `.git`, as `tests/githooks/test_hooks.py` does.
>
> ## Rules
>
> - **Test-first.** Write each self-test, watch it fail, then make it pass.
> - **Mutation-check every rule**: frontmatter, both fence kinds, the closing-fence rule, tables, headings, the work-log exemption and its path condition, and both boundaries (100/101 and 200/201). Break each rule in the helper, run the tests, confirm at least one fails, and restore. Then run `git diff` to confirm the code is back exactly as it was. Report a table: rule, mutation, the test that failed.
> - **If the repo tests find real violations, stop and report them. Don't edit any Markdown to make them pass.** The planner believes there are none.
> - **Quality bar.** Idiomatic Python 3.13, full annotations, clean under `mypy --strict` and ruff. Use `pathlib`, and `subprocess.run` with an argument list. Write one-line docstrings and no dead code. Each file must be 200 lines or fewer.
> - **Lint as you go.** opencode formats each `.py` file you edit. After each file, run `uv run ruff check --fix <file>` and fix what remains.
> - **Paths.** You may edit only `tests/conventions.py`, `tests/test_conventions.py` and one line of `docs/plans/2026-12-06-receipts-build.md`. The planner is editing `docs/specs/` and other docs in parallel. If they show up in `git status`, ignore them and never stage them. Stage files by name, never `git add -A` or `git add .`.
> - **Commit** once, as `test: check Markdown width and module length`, with a short body and the trailer `Decision: D9`. In the same commit, tick the plan's S2 box that starts with "`tests/test_conventions.py`" (change `- [ ]` to `- [x]` on that line only). Before committing, run all six gates in `.claude/skills/check/SKILL.md` (lock, format, lint, types, tests, and `GITHUB_ACTIONS=true uv run --locked pytest`) and its guards. Commit only when all of them pass. The commit-msg hook checks the message; never bypass it.
> - **Safety.** Keep every command inside the repository. Never push, amend, rebase, reset, or run `git config`. Never print environment variables.
>
> ## Report (under 30 lines)
>
> The commit (short hash and subject), the test count before and after, each gate's result, both files' line counts, the mutation table, and anything you deviated from or disagree with, with the reason.

→ `shell`

```
command: git status --short --branch; git log --oneline -1; git rev-list --count origin/main..HEAD
workdir: ~/projects/proxify-hackathon-2026
```

```
## main...origin/main [ahead 29]
faded47 docs(specs): wrap prose at 100 characters and match what S2 built
29
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/conventions.md
```

````
Read file ~/projects/proxify-hackathon-2026/docs/conventions.md, lines 1-84
1: # Conventions
2: 
3: ## Git
4: 
5: - **One branch, `main`.** Commits stay small, and pushes follow each slice once the owner approves.
6: - **History is never rewritten.** That means no rebase, squash, amend, force-push, `filter-branch`
7:   or `filter-repo`. This is a hackathon rule: judges trace decisions through the history.
8:   `.githooks/pre-push` rejects non-fast-forward pushes, and the agent permissions
9:   (`opencode.jsonc`, `.claude/settings.json`) deny the commands themselves.
10: - **Conventional commits:** `type(scope): description`, imperative, with the scope optional. The
11:   whole first line is at most 72 characters, and a body follows a blank line.
12:   - Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`, `build`, `perf`.
13:   - Scopes: `cli`, `service`, `domain`, `catalog`, `evidence`, `examiner`, `store`, `data`, `agent`,
14:     `ci`, `deps`, `docs`, `specs`, `plan`, `worklog`, `settings`, `githooks`.
15: - **Decision trailers.** A commit that carries out a decision ends with one `Decision: Dn` line per
16:   decision. `Dn` must already exist in `.worklog/README.md` in that same commit: log it first or
17:   together, never after. `.githooks/commit-msg` checks this.
18: - **No AI attribution (no "Generated with …" line) and no `Co-authored-by` trailers.** How agents
19:   were used is recorded in the work log's "Agent's role" field.
20: - **Identity.** This repo commits with the GitHub noreply address, set in the local git config.
21: - **Hooks.** After cloning, run `git config core.hooksPath .githooks` once.
22: 
23: ## Work log entry
24: 
25: The `decision` skill writes this block into `.worklog/README.md` for each decision. Keep it to
26: about 12 lines: the whole log must stay under 200 lines.
27: 
28: ```markdown
29: ### Dn. Imperative title
````

… 55 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/layering.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/layering.py, lines 1-117
1: """The import table of architecture spec §2, and a checker that reads modules with `ast`."""
2: 
3: import ast
4: import sys
5: from collections.abc import Iterator
6: from dataclasses import dataclass
7: from enum import Enum, auto
8: from pathlib import Path
9: 
10: UI_PACKAGES = frozenset({"typer", "rich", "click"})
11: 
12: 
13: class ThirdParty(Enum):
14:     """Which third-party packages a layer may import."""
15: 
16:     NONE = auto()
17:     NOT_UI = auto()
18:     ANY = auto()
19: 
20: 
21: @dataclass(frozen=True, slots=True)
22: class Rule:
23:     """What one layer may import besides the standard library and itself."""
24: 
25:     first_party: frozenset[str]
26:     third_party: ThirdParty
27: 
28: 
29: def _make_rule(third_party: ThirdParty, *layers: str) -> Rule:
```

… 88 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/githooks/test_hooks.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/githooks/test_hooks.py, lines 1-121
1: """The shims and scripts working together, run by git itself in temporary repositories."""
2: 
3: import shutil
4: import subprocess
5: from pathlib import Path
6: 
7: import pytest
8: 
9: from tests.conftest import TempRepo
10: 
11: ROOT = Path(__file__).parents[2]
12: WORKLOG_FILES = {".worklog/README.md": "### D1. First decision\n"}
13: 
14: 
15: @pytest.mark.parametrize(
16:     ("hook", "script"), [("commit-msg", "commit_msg.py"), ("pre-push", "pre_push.py")]
17: )
18: def test_each_shim_is_a_two_liner_committed_as_executable(hook: str, script: str) -> None:
19:     shim = ROOT / ".githooks" / hook
20: 
21:     assert shim.read_text() == (
22:         f'#!/bin/sh\nexec uv run --quiet --script scripts/githooks/{script} "$@"\n'
23:     )
24:     if not (ROOT / ".git").exists():
25:         pytest.skip("not a git checkout (an sdist or an exported tree), so there is no index")
26:     staged = subprocess.run(
27:         ["git", "ls-files", "--stage", "--", str(shim)],
28:         cwd=ROOT,
29:         check=True,
```

… 92 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/test_architecture.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/test_architecture.py, lines 1-125
1: """Holds the real package to the import table, and the checker to its own word."""
2: 
3: import textwrap
4: from pathlib import Path
5: 
6: import pytest
7: 
8: from tests.layering import find_violations
9: 
10: SRC = Path(__file__).parents[1] / "src" / "receipts"
11: 
12: 
13: def _write_package(root: Path, files: dict[str, str]) -> Path:
14:     package = root / "receipts"
15:     for name, source in {"__init__.py": "", **files}.items():
16:         target = package / name
17:         target.parent.mkdir(parents=True, exist_ok=True)
18:         target.write_text(textwrap.dedent(source))
19:     return package
20: 
21: 
22: def test_the_real_package_follows_the_import_table() -> None:
23:     assert find_violations(SRC) == []
24: 
25: 
26: @pytest.mark.parametrize(
27:     ("name", "source", "message"),
28:     [
29:         ("errors.py", "from receipts.domain import gap", "errors imports the domain layer"),
```

… 96 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.claude/skills/check/SKILL.md
```

```
Read file ~/projects/proxify-hackathon-2026/.claude/skills/check/SKILL.md, lines 1-93
1: ---
2: name: check
3: description: Use before every commit, when asked to validate work, or when /check is run. Runs the gates CI runs (lock, format, lint, types, tests, and the tests as CI runs them) with safe auto-fixes, then the hackathon guards (Python only, no secrets or personal data, the commit rules, work log under 200 lines), and reports a verdict.
4: ---
5: 
6: # /check
7: 
8: "Is this ready to commit?" Run every gate from the repository root, fix what is safe to fix, and
9: report every result in one run. Never stop at the first failure.
10: 
11: ## 1. Python gates
12: 
13: | Gate | Command | When it fails |
14: |---|---|---|
15: | lock | `uv sync --locked` | `pyproject.toml` changed: run `uv lock`, run the gate again, and say `uv.lock` must be committed |
16: | format | `uv run --locked ruff format --check .` | run `uv run --locked ruff format .`, then check again |
17: | lint | `uv run --locked ruff check .` | run `uv run --locked ruff check --fix .`, check again, and fix the rest by hand; never `--unsafe-fixes` |
18: | types | `uv run --locked mypy` | fix the code; a `# type: ignore[code]` needs a reason |
19: | tests | `uv run --locked pytest` | fix the code or the test, whichever the spec says is wrong |
20: | tests as CI | `GITHUB_ACTIONS=true uv run --locked pytest` | Typer forces color in CI: compare output as plain text (`docs/conventions.md`) |
21: 
22: ## 2. Hackathon guards
23: 
24: These hold from the first commit. Each command prints locations only, never the matched text, so a
25: secret or a private name can't leak into the session log. Each guard passes when it prints
26: nothing, except the commit rules, which print how many commits they checked.
27: 
28: **Python only.** An entry built in another stack is discarded.
29: 
```

… 64 more lines

→ `grep`

```
pattern: test_conventions
path: ~/projects/proxify-hackathon-2026/docs
```

```
Found 3 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md:
  Line 321: - `tests/test_conventions.py` checks the two rules of `docs/conventions.md` that a tool can: the


~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md:
  Line 105: - [ ] `tests/test_conventions.py` (architecture §7, D9): Markdown prose at 100 characters or fewer,

  Line 258:     The planner wrapped all prose at 100 characters, and `tests/test_conventions.py` keeps it so,
```

→ `grep`

```
pattern: ^### D9\b
path: ~/projects/proxify-hackathon-2026/.worklog/README.md
```

```
Found 1 matches
~/projects/proxify-hackathon-2026/.worklog/README.md:
  Line 141: ### D9. Fix every finding before a slice closes, and let tools enforce it
```

→ `shell`

```
command: uv run --locked pytest -q 2>&1 | tail -3; ls tests; sed -n 1,40p tests/conftest.py; git config core.hooksPath
workdir: ~/projects/proxify-hackathon-2026
```

```
........................................................................ [ 78%]
........................................................................ [ 97%]
.........                                                                [100%]
__init__.py
__pycache__
catalog
conftest.py
domain
githooks
layering.py
recording.py
test_architecture.py
test_cli.py
test_conftest.py
test_errors.py
test_settings.py
"""Shared fixtures: an isolated git repository, the packaged data, and an LLM without network."""

import os
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import pytest
from pydantic_ai import models

from receipts.catalog.loader import load_catalog, load_graph
from receipts.domain.catalog import Catalog
from receipts.domain.profile import Profile, SkillLevel
```

… 27 more lines

→ `shell`

```
command: uv run --locked pytest -q 2>&1 | grep -E "passed|failed"; sed -n 100,110p docs/plans/2026-12-06-receipts-build.md; sed -n 315,330p docs/specs/2026-12-06-receipts-architecture.md
workdir: ~/projects/proxify-hackathon-2026
```

```
  steps yet) and `UnknownGoalError`; `domain/gap.py`; the `graph`, `catalog` and `maya` fixtures
- [x] Tests for `Catalog.goal` (stack prefix, skill name, key, title, alias, unknown goal, unknown
  stack skill) and the gap: Maya's golden gap, the Kubernetes and GitHub Actions overrides, the
  removed-prerequisite warning, a prerequisite raising a goal's target, transitive prerequisites,
  and transfer selection (levels 3 to 5, the 0.6 cap, ties, levels below 3)
- [ ] `tests/test_conventions.py` (architecture §7, D9): Markdown prose at 100 characters or fewer,
  and every Python file at 200 lines or fewer
- [ ] Done when the four gates pass, also under `GITHUB_ACTIONS=true`, the review approves, and CI
  is green after the owner pushes

### S3 Path and progress (day 4 midday, about 2.5 h). `Decision: D2`, `Decision: D5`
- No network: `pydantic_ai.models.ALLOW_MODEL_REQUESTS = False` is set in `conftest.py`. LLM
  behaviour is tested with `FunctionModel`.
- CLI flows run through `typer.testing.CliRunner`, with `RECEIPTS_HOME` set to `tmp_path`.
- `tests/test_architecture.py` enforces §2. `tests/catalog/test_catalog.py` checks that every
  detector the catalog names exists in the registry, and that `data/skills.json` equals
  `/skills.json` byte for byte when the repo root is present.
- `tests/test_conventions.py` checks the two rules of `docs/conventions.md` that a tool can: the
  Markdown line width, and that every Python module is 200 lines or fewer.

## 8. Tooling

Don't run `uv init`: the repository already has its README and git. Write `pyproject.toml` as below,
then run `uv add typer rich pydantic "pydantic-ai-slim[anthropic]" platformdirs` and
`uv add --dev pytest pytest-cov mypy ruff`. They fill in the two empty lists with lower bounds at
the newest versions, and create `uv.lock`. `.python-version` holds `3.13`.

```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/test_conventions.py
content: """Holds the repository to the conventions a tool can check, and the checkers to their own word."""

import subprocess
from pathlib import Path

import pytest

from tests.conventions import MAX_LINES, MAX_WIDTH, find_long_modules, find_wide_lines

ROOT = Path(__file__).parents[1]
STARTER_KIT = "docs/challenge/"
LONG = "a" * (MAX_WIDTH + 1)
EXACT = "a" * MAX_WIDTH
WORKLOG = ".worklog/README.md"
COMMITS = f"- **Commits:** {LONG}"


def _list_files(pattern: str) -> list[str]:
    """List the files git tracks or would track that match, skipping those gone from disk."""
    if not (ROOT / ".git").exists():
… 80 more lines
```

```
Created file successfully: tests/test_conventions.py
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/conventions.py
content: """Checkers for the two rules of `docs/conventions.md` that a tool can verify."""

from collections.abc import Mapping

MAX_WIDTH = 100
MAX_LINES = 200


def find_wide_lines(path: str, text: str) -> list[str]:
    """Return `<path>:<line> (<width>)` for every prose line wider than MAX_WIDTH."""
    return []


def find_long_modules(files: Mapping[str, str]) -> list[str]:
    """Return `<path> (<n> lines)` for every text with more than MAX_LINES lines."""
    return []
```

```
Created file successfully: tests/conventions.py
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/test_conventions.py
oldString:     [(WORKLOG, []), ("docs/log.md", ["docs/log.md:1 (111)"])],
newString:     [(WORKLOG, []), ("docs/log.md", [f"docs/log.md:1 ({len(COMMITS)})"])],
```

```
Edited tests/test_conventions.py (1 replacement)
```

→ `shell`

```
command: uv run --locked pytest tests/test_conventions.py -q 2>&1 | tail -40
workdir: ~/projects/proxify-hackathon-2026
```

```
        ("path", "expected"),
        [(WORKLOG, []), ("docs/log.md", [f"docs/log.md:1 ({len(COMMITS)})"])],
        ids=["work-log", "other-file"],
    )
    def test_commit_lists_are_exempt_only_in_the_work_log(path: str, expected: list[str]) -> None:
>       assert find_wide_lines(path, COMMITS) == expected
E       AssertionError: assert [] == ['docs/log.md:1 (116)']
E         
E         Right contains one more item: 'docs/log.md:1 (116)'
E         Use -v to get more diff

tests/test_conventions.py:89: AssertionError
______________ test_a_module_is_reported_above_the_line_cap_only _______________

    def test_a_module_is_reported_above_the_line_cap_only() -> None:
        files = {
            "at_cap.py": "x\n" * MAX_LINES,
            "over_cap.py": "x\n" * (MAX_LINES + 1),
            "empty.py": "",
            "also_over.py": "x\n" * (MAX_LINES + 50),
        }
    
>       assert find_long_modules(files) == ["over_cap.py (201 lines)", "also_over.py (250 lines)"]
E       AssertionError: assert [] == ['over_cap.py... (250 lines)']
E         
E         Right contains 2 more items, first extra item: 'over_cap.py (201 lines)'
E         Use -v to get more diff

tests/test_conventions.py:100: AssertionError
=========================== short test summary info ============================
```

… 10 more lines

Red as expected. Implement.

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/conventions.py
content: """Checkers for the two rules of `docs/conventions.md` that a tool can verify."""

import re
from collections.abc import Mapping

MAX_WIDTH = 100
MAX_LINES = 200
WORKLOG = ".worklog/README.md"
COMMITS_PREFIX = "- **Commits:**"
FENCE = re.compile(r"`{3,}|~{3,}")
HEADING = re.compile(r"#{1,6}(\s|$)")


def _count_frontmatter(lines: list[str]) -> int:
    """Return how many leading lines are frontmatter, the closing `---` included."""
    if lines[:1] != ["---"]:
        return 0
    return next((number for number, line in enumerate(lines[1:], 2) if line == "---"), len(lines))


… 31 more lines
```

```
Wrote file successfully: tests/conventions.py
```

→ `shell`

```
command: uv run --locked pytest tests/test_conventions.py -q 2>&1 | tail -30; uv run --locked ruff check --fix tests/conventions.py tests/test_conventions.py; uv run --locked ruff format --check tests; uv run --locked mypy 2>&1 | tail -5
workdir: ~/projects/proxify-hackathon-2026
```

```
...........................                                              [100%]
All checks passed!
33 files already formatted
Success: no issues found in 56 source files
```

→ `shell`

```
command: cp tests/conventions.py tests/conventions.py.orig
cat > /dev/null <<'EOF'
EOF
python3 -I - <<'PY'
import subprocess, pathlib
p = pathlib.Path("tests/conventions.py")
orig = pathlib.Path("tests/conventions.py.orig").read_text()
muts = [
 ("frontmatter", "skip nothing", "    skipped = _count_frontmatter(lines)", "    skipped = 0"),
 ("frontmatter", "no first-line condition", 'if lines[:1] != ["---"]:', 'if False:'),
 ("frontmatter", "closing line excluded", "enumerate(lines[1:], 2)", "enumerate(lines[1:], 1)"),
 ("backtick fence", "only tilde fences", r'FENCE = re.compile(r"`{3,}|~{3,}")', r'FENCE = re.compile(r"~{3,}")'),
 ("tilde fence", "only backtick fences", r'FENCE = re.compile(r"`{3,}|~{3,}")', r'FENCE = re.compile(r"`{3,}")'),
 ("fence min 3", "two chars open", r'FENCE = re.compile(r"`{3,}|~{3,}")', r'FENCE = re.compile(r"`{2,}|~{2,}")'),
 ("indented fence", "no strip on opening", "FENCE.match(stripped)", "FENCE.match(line)"),
 ("closing: length", "any length closes", "len(stripped) >= len(fence) and not", "not"),
 ("closing: only fence char", "any text closes", "and not stripped.strip(fence[0])", ""),
 ("closing: same char", "either char closes", "not stripped.strip(fence[0])", "not stripped.strip('`~')"),
 ("closing: indent", "no strip on closing", "_closes(stripped, fence)", "_closes(line, fence)"),
 ("closing: closes at all", "never closes", "                fence = \"\"\n", "                pass\n"),
… 25 more lines
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
frontmatter | skip nothing | rc=1 | FAILED tests/test_conventions.py::test_every_markdown_file_wraps_its_prose - ...
frontmatter | no first-line condition | rc=1 | FAILED tests/test_conventions.py::test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[wide-line]
frontmatter | closing line excluded | rc=0 | NONE
backtick fence | only tilde fences | rc=1 | FAILED tests/test_conventions.py::test_every_markdown_file_wraps_its_prose - ...
tilde fence | only backtick fences | rc=1 | FAILED tests/test_conventions.py::test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[tilde-fence]
fence min 3 | two chars open | rc=0 | NONE
indented fence | no strip on opening | rc=1 | FAILED tests/test_conventions.py::test_every_markdown_file_wraps_its_prose - ...
closing: length | any length closes | rc=1 | FAILED tests/test_conventions.py::test_every_markdown_file_wraps_its_prose - ...
closing: only fence char | any text closes | rc=1 | FAILED tests/test_conventions.py::test_every_markdown_file_wraps_its_prose - ...
closing: same char | either char closes | rc=1 | FAILED tests/test_conventions.py::test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[other-fence-does-not-close]
closing: indent | no strip on closing | rc=0 | NONE
closing: closes at all | never closes | rc=1 | FAILED tests/test_conventions.py::test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[after-closed-fence]
tables | no table exemption | rc=1 | FAILED tests/test_conventions.py::test_every_markdown_file_wraps_its_prose - ...
tables | no strip | rc=1 | FAILED tests/test_conventions.py::test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[indented-table-row]
headings | no heading exemption | rc=1 | FAILED tests/test_conventions.py::test_every_markdown_file_wraps_its_prose - ...
headings | no whitespace needed | rc=1 | FAILED tests/test_conventions.py::test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[hash-without-space]
headings | up to 7 hashes | rc=1 | FAILED tests/test_conventions.py::test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[seven-hashes]
work log | no exemption | rc=1 | FAILED tests/test_conventions.py::test_every_markdown_file_wraps_its_prose - ...
work log path | any path exempt | rc=1 | FAILED tests/test_conventions.py::test_commit_lists_are_exempt_only_in_the_work_log[other-file]
work log prefix | any line exempt in log | rc=0 | NONE
width boundary | >= 100 | rc=1 | FAILED tests/test_conventions.py::test_every_markdown_file_wraps_its_prose - ...
width boundary | > 101 | rc=1 | FAILED tests/test_conventions.py::test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[wide-line]
lines boundary | >= 200 | rc=1 | FAILED tests/test_conventions.py::test_a_module_is_reported_above_the_line_cap_only
lines boundary | > 201 | rc=1 | FAILED tests/test_conventions.py::test_a_module_is_reported_above_the_line_cap_only
line numbers | from 0 | rc=1 | FAILED tests/test_conventions.py::test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[wide-line]
restored
```

→ `shell`

````
command: python3 -I - <<'PY'
import pathlib
p = pathlib.Path("tests/test_conventions.py")
s = p.read_text()
old = '''        pytest.param(f"- item\\n\\n  ```\\n  {LONG}\\n  ```\\n", [], id="indented-fence"),
'''
new = '''        pytest.param(
            f"- item\\n\\n  ```\\n  {LONG}\\n  ```\\n  {LONG}\\n",
            ["a.md:6 (103)"],
            id="indented-fence-closes-when-indented",
        ),
        pytest.param(f"- item\\n\\n  ```\\n  {LONG}\\n  ```\\n", [], id="indented-fence"),
        pytest.param(f"``\\n{LONG}\\n``\\n", ["a.md:2 (101)"], id="two-backticks-do-not-open"),
'''
assert s.count(old) == 1
s = s.replace(old, new)
old2 = '''    [(WORKLOG, []), ("docs/log.md", [f"docs/log.md:1 ({len(COMMITS)})"])],
    ids=["work-log", "other-file"],
)
def test_commit_lists_are_exempt_only_in_the_work_log(path: str, expected: list[str]) -> None:
… 16 more lines
workdir: ~/projects/proxify-hackathon-2026
````

```
1 file left unchanged
All checks passed!
..............................                                           [100%]
```

→ `shell`

```
command: python3 -I - <<'PY'
import subprocess, pathlib
p = pathlib.Path("tests/conventions.py")
orig = pathlib.Path("tests/conventions.py.orig").read_text()
F = r'FENCE = re.compile(r"`{3,}|~{3,}")'
muts = [
 ("frontmatter", "skip none", "    skipped = _count_frontmatter(lines)", "    skipped = 0"),
 ("frontmatter", "no first-line check", 'if lines[:1] != ["---"]:', 'if False:'),
 ("frontmatter", "skip one line too many", "enumerate(lines[1:], 2)", "enumerate(lines[1:], 3)"),
 ("frontmatter", "closing `---` ignored", 'if line == "---"', 'if line == "----"'),
 ("backtick fence", "tildes only", F, r'FENCE = re.compile(r"~{3,}")'),
 ("tilde fence", "backticks only", F, r'FENCE = re.compile(r"`{3,}")'),
 ("fence open length", "two chars open", F, r'FENCE = re.compile(r"`{2,}|~{2,}")'),
 ("indented fence", "no strip on opening", "FENCE.match(stripped)", "FENCE.match(line)"),
 ("closing", "any length closes", "len(stripped) >= len(fence) and not", "not"),
 ("closing", "any text closes", "and not stripped.strip(fence[0])", ""),
 ("closing", "either char closes", "not stripped.strip(fence[0])", "not stripped.strip('`~')"),
 ("closing", "no strip (indented)", "_closes(stripped, fence)", "_closes(line, fence)"),
 ("closing", "never closes", "                fence = \"\"\n", "                pass\n"),
 ("tables", "no exemption", 'stripped.startswith("|")', 'False'),
… 22 more lines
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
frontmatter | skip none | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[frontmatter] (+0)
frontmatter | no first-line check | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[wide-line] (+9)
frontmatter | skip one line too many | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[after-frontmatter] (+0)
frontmatter | closing `---` ignored | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[after-frontmatter] (+0)
backtick fence | tildes only | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[backtick-fence] (+5)
tilde fence | backticks only | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[tilde-fence] (+0)
fence open length | two chars open | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[two-backticks-do-not-open] (+0)
indented fence | no strip on opening | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[indented-fence-closes-when-in (+1)
closing | any length closes | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[shorter-fence-does-not-close] (+0)
closing | any text closes | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[indented-fence-closes-when-in (+6)
closing | either char closes | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[other-fence-does-not-close] (+1)
closing | no strip (indented) | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[indented-fence-closes-when-in (+0)
closing | never closes | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[indented-fence-closes-when-in (+2)
tables | no exemption | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[table-row] (+1)
tables | no strip | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[indented-table-row] (+0)
headings | no exemption | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[heading] (+1)
headings | no whitespace needed | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[hash-without-space] (+1)
headings | 7 hashes allowed | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[seven-hashes] (+0)
work log | no exemption | test_commit_lists_are_exempt_only_in_the_work_log[work-log] (+0)
work log | path ignored | test_commit_lists_are_exempt_only_in_the_work_log[other-file] (+0)
work log | whole file exempt | test_the_work_log_keeps_the_width_rule_for_every_other_line (+0)
width 100/101 | >= 100 | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[in-order] (+1)
width 100/101 | > 101 | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[wide-line] (+6)
lines 200/201 | >= 200 | test_a_module_is_reported_above_the_line_cap_only (+0)
lines 200/201 | > 201 | test_a_module_is_reported_above_the_line_cap_only (+0)
line numbers | from 0 | test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest[wide-line] (+11)
restored
```

→ `shell`

```
command: rm tests/conventions.py.orig
sed -i '' 's/^- \[ \] `tests\/test_conventions.py`/- [x] `tests\/test_conventions.py`/' docs/plans/2026-12-06-receipts-build.md
git diff -- docs/plans/2026-12-06-receipts-build.md | grep '^[+-]' ; git status --short
wc -l tests/conventions.py tests/test_conventions.py
uv sync --locked 2>&1 | tail -2; echo lock=$?
uv run --locked ruff format --check . ; uv run --locked ruff check . ; uv run --locked mypy | tail -2
uv run --locked pytest -q 2>&1 | tail -2
GITHUB_ACTIONS=true uv run --locked pytest -q 2>&1 | tail -2
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
--- a/docs/plans/2026-12-06-receipts-build.md
+++ b/docs/plans/2026-12-06-receipts-build.md
-- [ ] `tests/test_conventions.py` (architecture §7, D9): Markdown prose at 100 characters or fewer,
+- [x] `tests/test_conventions.py` (architecture §7, D9): Markdown prose at 100 characters or fewer,
 M docs/plans/2026-12-06-receipts-build.md
?? tests/conventions.py
?? tests/test_conventions.py
      51 tests/conventions.py
     110 tests/test_conventions.py
     161 total
Resolved 44 packages in 7ms
Checked 42 packages in 1ms
lock=0
67 files already formatted
All checks passed!
Success: no issues found in 56 source files
........................................................................ [ 90%]
.......................................                                  [100%]
........................................................................ [ 90%]
.......................................                                  [100%]
```

→ `shell`

```
command: uv run --locked pytest 2>&1 | tail -1; git stash -u -q -- tests/conventions.py tests/test_conventions.py 2>&1 | tail -1; uv run --locked pytest 2>&1 | tail -1; git stash pop -q; git status --short
git ls-files -co --exclude-standard | grep -E '\.(js|mjs|cjs|jsx|ts|tsx|php|go|rb|java|kts?|rs|exs?|cs|swift|dart)$|(^|/)(package\.json|composer\.json|go\.mod|Cargo\.toml)$'
git grep --untracked -n -I -E 'sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' | cut -d: -f1,2
git grep --untracked -n -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/' | grep -v -E '@example\.(com|org|net)|git@github\.com' | cut -d: -f1,2
f="$(git rev-parse --git-common-dir)/info/denylist"; [ ! -s "$f" ] || git grep --untracked -l -i -I -F -f "$f"
r=HEAD; git rev-parse -q --verify origin/main >/dev/null && r=origin/main..HEAD
uv run --quiet --script scripts/githooks/commit_msg.py --range "$r"
wc -l < .worklog/README.md
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
399 passed in 9.51s
369 passed in 9.28s
Already up to date.
 M docs/plans/2026-12-06-receipts-build.md
?? tests/conventions.py
?? tests/test_conventions.py
commit-msg: checked 29 commits
     156
```

→ `shell`

```
command: git stash list; git add tests/conventions.py tests/test_conventions.py docs/plans/2026-12-06-receipts-build.md && git commit -q -F - <<'EOF'
test: check Markdown width and module length

Hold the two conventions a tool can check to a test: Markdown prose
wraps at 100 characters, and every Python file stays within 200 lines.
The checkers live in tests/conventions.py and are tested on
hand-written inputs, including every exemption of the width rule.

Decision: D9
EOF
git log --oneline -1; git status --short
workdir: ~/projects/proxify-hackathon-2026
```

```
b2e4c7b test: check Markdown width and module length
```

Committed `b2e4c7b test: check Markdown width and module length`. Tree is clean afterwards.

- **Tests:** 369 before, 399 after, which is +30. The repo tests found no violations, and I edited no Markdown.
- **Gates:**
  - lock: pass
  - format: pass
  - lint: pass
  - types: pass (56 files)
  - tests: pass (399)
  - tests as CI: pass (399)
  - Python-only, secrets, personal data, private names guards: nothing found (the denylist file is absent or empty)
  - commit rules: pass (29 commits)
  - work log: 156 lines
- **Files:** `tests/conventions.py` is 51 lines and `tests/test_conventions.py` is 110. The plan's S2 box is ticked on that one line.

**Mutations.** I ran each against the 30 tests, with the two repo tests deselected, so every failure below comes from a self-test. I restored the helper and confirmed it matched the saved copy.

| Rule | Mutation | Failing test |
|---|---|---|
| frontmatter | skip none | `frontmatter` |
| frontmatter | no first-line check | `wide-line` and 9 more |
| frontmatter | skip one line too many | `after-frontmatter` |
| frontmatter | closing `---` ignored | `after-frontmatter` |
| backtick fence | tildes only | `backtick-fence` and 5 more |
| tilde fence | backticks only | `tilde-fence` |
| fence opening length | two chars open | `two-backticks-do-not-open` |
| indented fence | no strip on opening | `indented-fence-closes-when-indented` and 1 more |
| closing | any length closes | `shorter-fence-does-not-close` |
| closing | any text closes | `indented-fence-closes-when-indented` and 6 more |
| closing | either char closes | `other-fence-does-not-close` and 1 more |
| closing | no strip on closing line | `indented-fence-closes-when-indented` |
| closing | never closes | `indented-fence-closes-when-indented` and 2 more |
| tables | no exemption | `table-row` and 1 more |
| tables | no strip | `indented-table-row` |
| headings | no exemption | `heading` and 1 more |
| headings | no whitespace needed | `hash-without-space` and 1 more |
| headings | 7 hashes allowed | `seven-hashes` |
| work log | no exemption | `test_commit_lists_are_exempt_only_in_the_work_log[work-log]` |
| work log | path ignored | `test_commit_lists_are_exempt_only_in_the_work_log[other-file]` |
| work log | whole file exempt | `test_the_work_log_keeps_the_width_rule_for_every_other_line` |
| width 100/101 | `>=` | `in-order` (it contains an exactly-100 line) |
| width 100/101 | `> MAX + 1` | `wide-line` and 6 more |
| lines 200/201 | `>=` | `test_a_module_is_reported_above_the_line_cap_only` |
| lines 200/201 | `> MAX + 1` | `test_a_module_is_reported_above_the_line_cap_only` |
| line numbers | start from 0 | `wide-line` and 11 more |

- **Survivors fixed:** my first pass left four mutants alive:
  - two-backtick openers
  - an unstripped closing fence
  - a whole-file work-log exemption
  - an off-by-one closing `---`

  The first three got new cases (the fourth was equivalent), and all four now fail a self-test. Their mutants are the rows for `fence opening length`, `no strip on closing line`, `whole file exempt` and `skip one line too many` in the table.
- **Equivalent mutant:** dropping one from the frontmatter line count changes nothing observable. It only makes the closing `---` get treated as prose, and that line is 3 characters wide.
- **Deviation:** to measure the test count before, I stashed my two untracked files for a moment and popped them back. The stash list was empty afterwards.
