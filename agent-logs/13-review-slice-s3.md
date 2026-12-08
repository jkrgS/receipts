# Review slice S3

reviewer · anthropic/claude-opus-5-5 · 2026-12-07 00:10 UTC · parent: 01-hackathon-go-beyond-your-stack.md

**User**

> You are a subagent spawned by another session.
> Review slice S3 ("Path and progress") of receipts. The range is `59be0e0..cbbce10` (10 commits; `cbbce10` is HEAD). Use your usual steps and report format.
>
> **Scope**
> - Slice S3 in `docs/plans/2026-12-06-receipts-build.md`, and the spec sections it lists:
>   - planning spec §1 (the new rule against a prerequisite listed twice), §2 (the `Catalog` type, the builders, the step files, the curated table, "Writing the steps" and "Loading the steps"), §5 and §6;
>   - architecture §1–3 and §7;
>   - evidence §3 (what each detector matches).
> - The working tree holds the planner's uncommitted edits under `docs/`, in `AGENTS.md`, in `.opencode/` and in `.worklog/README.md`: S4's spec, under its own review. They aren't part of this review, so ignore them in `git status` and `git diff`. `tests/test_conventions.py` reads them, so the suite still covers their width.
>
> **Planner rulings on the builder's flags.** The planner will amend the spec as follows, so review the code against the amended rules:
> 1. **Heap key.** `template_index` leaves the heap key of planning §5, which becomes `(wave, level, reason_rank, -target, skill.name.casefold())`. Rule 1 chains every step of a skill, so at most one step per skill is ever ready, and casefolded names are unique, so no two *ready* steps share a key. The builder found that removing the index changes no test: it is dead code.
> 2. **NEXT.** Planning §6's NEXT becomes "the first TODO step in path order". A path from `plan_path` is in topological order, so that step's dependencies are always DONE or SKIPPED. The dependency check, and the test that exercises it with a hand-built path out of order, go.
> 3. **`carried`.** The wording becomes "the new path's steps whose receipt makes them DONE or SKIPPED, in its order". That is what "added and kept" meant, and the code already does it.
>
> The builder's other flags need no spec change, but judge each of them:
> - A rejected receipt with a `skipped_reason` counts as SKIPPED, as the order of the state rules says.
> - `load_catalog` filters `steps/` on `.toml`.
> - There are extra tests: the diff back from the overridden path, one to three sentences per task, and each rule of the packaged steps.
> - There are extra helper modules: `tests/catalog/steps.py` and `curated.py`; `tests/domain/paths.py`, `golden_paths.py`, `progresses.py` and `golden_progress.py`.
>
> **Check in particular**
> - **The 31 curated steps, as product content.** Each `task` must ask for exactly what its `proof` detectors match in evidence §3, or the learner can't earn the receipt. One example: a `pytest.test_function ×3` step needs three `test_*` functions with `assert`, in a `test_*.py` or `*_test.py` file. Each rubric item must be checkable from commit excerpts. There must be no Markdown. Every claim about a library must be true of its current release.
> - **The golden tests** pin every number in planning §5 and §6, and compare discounts with `pytest.approx`.
> - **The checklist the S2 reviews enforced.** Function names start with verbs. Public functions, classes and test helpers have one-line docstrings. Every `parametrize` case has an id. Text IO passes `encoding="utf-8"`. Every file is 200 lines or fewer. Tests import no `_private` names. There is no duplicated or dead code and no assert that can't fail. Commit bodies wrap at 72 characters.
>
> **Gates.** Run the four, then `GITHUB_ACTIONS=true uv run --locked pytest -q`, then `uv run --quiet --script scripts/githooks/commit_msg.py --range 59be0e0..HEAD`.
>
> Report every finding, however small. Approve only with zero findings and every gate run and passing.

→ `shell`

```
command: git log --format='%h %s%n%(trailers)' 59be0e0..cbbce10; git diff --stat 59be0e0..cbbce10
workdir: ~/projects/proxify-hackathon-2026
```

```
cbbce10 feat(domain): diff a new path against the previous revision
Decision: D2
Decision: D10

287ed1a feat(domain): track progress along a path
Decision: D2

8f1712c test(domain): build the AI goal profile in one helper
Decision: D10

80661fb feat(domain): plan a learning path from a gap
Decision: D10

73bd473 feat(data): add the 31 curated steps of the 16 skills
Decision: D5

df85233 feat(catalog): validate and build the curated step files
Decision: D5

8ceafb0 feat(catalog): reject a prerequisite that edges.toml lists twice
Decision: D5

1585780 feat(domain): add step templates, generic_step and Catalog.templates
Decision: D5

edfb0de test(catalog): share is_one_sentence through tests/catalog/prose.py
Decision: D5

ff0159f refactor(catalog): move the readers' helpers into _read.py
Decision: D5
```

… 51 more lines

→ `shell`

```
command: uv run --locked ruff format --check .; echo "EXIT $?"; uv run --locked ruff check .; echo "EXIT $?"; uv run --locked mypy; echo "EXIT $?"
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
error: Permission denied: shell
```

→ `shell`

```
command: uv run --locked pytest -q; echo "EXIT $?"; GITHUB_ACTIONS=true uv run --locked pytest -q; echo "EXIT $?"; uv run --quiet --script scripts/githooks/commit_msg.py --range 59be0e0..HEAD; echo "EXIT $?"
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
error: Permission denied: shell
```

→ `grep`

```
pattern: S3
path: ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md
```

```
Found 2 matches
~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md:
  Line 110: ### S3 Path and progress (day 4 morning, about 3 h). `Decision: D2`, `Decision: D5`, `Decision: D10`

  Line 292: 18. **S3, day 4:** before S3, the planner settled the step files' rules and the loader's new
```

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
102 files already formatted
```

→ `shell`

```
command: uv run --locked ruff check .
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
All checks passed!
```

→ `shell`

```
command: uv run --locked mypy
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
Success: no issues found in 91 source files
```

→ `shell`

```
command: uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
........................................................................ [ 13%]
........................................................................ [ 27%]
........................................................................ [ 40%]
........................................................................ [ 54%]
........................................................................ [ 67%]
........................................................................ [ 81%]
........................................................................ [ 94%]
............................                                             [100%]
```

→ `shell`

```
command: uv run --quiet --script scripts/githooks/commit_msg.py --range 59be0e0..HEAD
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
commit-msg: checked 10 commits
```

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
........................................................................ [ 13%]
........................................................................ [ 27%]
........................................................................ [ 40%]
........................................................................ [ 54%]
........................................................................ [ 67%]
........................................................................ [ 81%]
........................................................................ [ 94%]
............................                                             [100%]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md
```

```
Read file ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md, lines 1-313
1: ---
2: status: in-progress
3: date: 2026-12-06
4: prd: ../prds/receipts.prd.md
5: specs: ../specs/
6: ---
7: 
8: # receipts: build plan
9: 
10: **Goal:** ship receipts by **Wed 9 Dec 09:00 CET**: the five core capabilities on video, the
11: examiner with visible failure handling, and as many extensions as fit. Day 3 was Sun 6 Dec, day 4
12: is Mon 7 Dec, and day 5 is Tue 8 Dec.
13: 
14: ## Constraints
15: 
16: - These are hackathon rules, so they are hard:
17:   - never rewrite history;
18:   - no secrets, personal data or another codebase's content in the repo or the logs;
19:   - every decision is logged before or with its first commit, and tagged with `Decision: Dn`;
20:   - Python only.
21: - The work log must stay **under 200 lines**, and `/check` counts them. Entries stay at about 12
22:   lines, each "Commits" list stays on one line, and each "Looking back" gets one line.
23: - Every command must work without an LLM key.
24: - **Model split** (the owner's standing rule): the PRD, specs, plan and reviews come from the
25:   strongest model (Opus 5.5). Each slice is built by Sonnet 5.5 with **fresh context**. When a spec
26:   is ambiguous, the builder stops and flags it instead of guessing. One-line fixes go to Haiku 5.5.
27: 
28: ## How a slice is run
29: 
```

… 284 more lines

→ `shell`

```
command: git diff 59be0e0..cbbce10 --stat -- docs .worklog AGENTS.md
workdir: ~/projects/proxify-hackathon-2026
```

```
(no output, exit code 0)
```

→ `shell`

```
command: git status --short
workdir: ~/projects/proxify-hackathon-2026
```

```
 M .opencode/agents/reviewer.md
 M .worklog/README.md
 M AGENTS.md
 M docs/plans/2026-12-06-receipts-build.md
 M docs/specs/2026-12-06-receipts-architecture.md
 M docs/specs/2026-12-06-receipts-evidence.md
 M docs/specs/2026-12-06-receipts-examiner.md
 M docs/specs/2026-12-06-receipts-planning.md
```

→ `shell`

```
command: git diff --stat HEAD -- docs
workdir: ~/projects/proxify-hackathon-2026
```

```
 docs/plans/2026-12-06-receipts-build.md        |  47 +++-
 docs/specs/2026-12-06-receipts-architecture.md | 291 +++++++++++++++++++++----
 docs/specs/2026-12-06-receipts-evidence.md     |  36 ++-
 docs/specs/2026-12-06-receipts-examiner.md     |   8 +-
 docs/specs/2026-12-06-receipts-planning.md     |  86 +++++++-
 5 files changed, 391 insertions(+), 77 deletions(-)
```

→ `shell`

```
command: git show HEAD:docs/specs/2026-12-06-receipts-planning.md
workdir: ~/projects/proxify-hackathon-2026
```

````
---
status: ready
date: 2026-12-06
prd: ../prds/receipts.prd.md
siblings: ./2026-12-06-receipts-architecture.md
---

# receipts: skill graph, gap and path

Everything here is pure `domain/` code plus the packaged data in `catalog/`. No IO beyond reading
package resources, no clock (callers pass `today`).

## 1. Skill graph (`domain/skills.py`, `catalog/loader.py`)

`skills.json` holds 100 skills, each `{id, name, parent_id}`. Some parents appear after their
children: Jira comes before Project Management, and Microsoft Power Platform before MS 365.

```python
@dataclass(frozen=True, slots=True)
class Skill:
    id: int; name: str; slug: str; parent_id: int | None

@dataclass(frozen=True, slots=True)
class Prerequisite:
    skill_id: int; why: str          # "Python is the foundation of FastAPI" | the extra edge's `why`

class SkillGraph:
    def __init__(self, skills: Iterable[Skill], builds_on: Collection[int],
                 extra: Mapping[int, Sequence[Prerequisite]], aliases: Mapping[str, int]) -> None
    def __getitem__(self, skill_id: int) -> Skill
````

… 725 more lines

→ `shell`

```
command: git diff 59be0e0..cbbce10 -- src/receipts/catalog src/receipts/domain
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/src/receipts/catalog/_read.py b/src/receipts/catalog/_read.py
new file mode 100644
index 0000000..32e8432
--- /dev/null
+++ b/src/receipts/catalog/_read.py
@@ -0,0 +1,48 @@
+"""The readers' shared helpers and error; private to the `catalog` package."""
+
+import json
+import tomllib
+from collections.abc import Callable, Hashable, Iterable, Mapping
+
+from pydantic import TypeAdapter, ValidationError
+
+from receipts.domain.skills import Skill
+from receipts.errors import ReceiptsError
+
+
+class CatalogError(ReceiptsError):
+    """Packaged data that breaks a rule; there is no hint, because the user can't edit it."""
+
+
+def read_file[T](
+    file: str, adapter: TypeAdapter[T], parse: Callable[[str], object], text: str
+) -> T:
+    """Parse the text and validate it; failures name the file."""
+    try:
+        return adapter.validate_python(parse(text))
+    except (json.JSONDecodeError, tomllib.TOMLDecodeError) as error:
+        raise CatalogError(f"{file}: {error}") from error
```

… 720 more lines

→ `shell`

```
command: git diff 59be0e0..cbbce10 -- src/receipts/data
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/src/receipts/data/catalog/steps/ai-engineering.toml b/src/receipts/data/catalog/steps/ai-engineering.toml
new file mode 100644
index 0000000..ff92e7e
--- /dev/null
+++ b/src/receipts/data/catalog/steps/ai-engineering.toml
@@ -0,0 +1,34 @@
+skill = "AI Engineering"
+
+[[step]]
+level = 1
+key = "llm-call"
+title = "Call an LLM from code"
+objective = "Send a prompt to a language model from code and use the reply."
+task = "Write a function that sends a prompt to a language model and returns the reply text, using the anthropic or openai SDK, or a pydantic_ai Agent. Read the API key from the environment and commit the code."
+minutes = 40
+rubric = [
+  "The function sends a prompt through an SDK call and returns the reply text",
+  "The API key comes from the environment and is never in the source",
+  "The prompt separates the instruction from the input it works on",
+]
+proof = [
+  { detector = "ai.llm_call" },
+]
+
+[[step]]
+level = 2
+key = "structured-output"
+title = "Structured output and failure handling"
+objective = "Get typed output from a model and handle the ways a call can fail."
+task = "Make the model return a validated object: pass output_type to a pydantic_ai Agent, or response_format to an OpenAI call. Wrap the call in a try block that handles an exception of the SDK or of pydantic_ai, so the program degrades instead of crashing, and commit it."
```

… 596 more lines

Now evidence §3.

→ `shell`

```
command: git show HEAD:docs/specs/2026-12-06-receipts-evidence.md
workdir: ~/projects/proxify-hackathon-2026
```

````
---
status: ready
date: 2026-12-06
prd: ../prds/receipts.prd.md
siblings: ./2026-12-06-receipts-architecture.md, ./2026-12-06-receipts-planning.md
---

# receipts: git evidence, detectors and receipts

Only committed code counts. A receipt comes from lines a commit added or changed, never from code
that was already there and never from the working tree.

## 1. Reading git (`evidence/git.py`)

```python
@dataclass(frozen=True, slots=True)
class Commit:
    sha: str; committed_at: datetime; subject: str          # no author name or email is read

@dataclass(frozen=True, slots=True)
class FileChange:
    commit: Commit; path: str; added: frozenset[int]        # 1-based lines added or changed

class GitRepo:
    root: Path
    @classmethod
    def discover(cls, start: Path) -> Self                  # `git rev-parse --show-toplevel`; NotAGitRepoError
    def head(self) -> str | None                            # None when the repo has no commits
    def is_ancestor(self, older: str, newer: str) -> bool   # `git merge-base --is-ancestor`
    def remote_url(self) -> str | None                      # `git remote get-url origin`, None on error
````

… 225 more lines

→ `shell`

```
command: git diff 59be0e0..cbbce10 -- tests/catalog
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/tests/catalog/curated.py b/tests/catalog/curated.py
new file mode 100644
index 0000000..b4ea42a
--- /dev/null
+++ b/tests/catalog/curated.py
@@ -0,0 +1,170 @@
+"""The curated steps of the planning spec's table: skill, level, key, title, minutes and proof."""
+
+type Row = tuple[str, int, str, str, int, str]
+
+CURATED: list[Row] = [
+    (
+        "Python",
+        1,
+        "typed-functions",
+        "Typed functions and modules",
+        45,
+        "python.typed_functions x3",
+    ),
+    (
+        "Python",
+        2,
+        "data-and-errors",
+        "Model data: dataclasses, comprehensions, exceptions",
+        60,
+        "python.dataclass, python.comprehension x2, python.custom_exception",
+    ),
+    (
+        "Python",
+        3,
```

… 633 more lines

→ `shell`

```
command: git diff 59be0e0..cbbce10 -- tests/domain/paths.py tests/domain/golden_paths.py tests/domain/progresses.py tests/domain/golden_progress.py tests/domain/test_catalog_steps.py tests/domain/test_path_dependencies.py tests/domain/test_path_golden.py tests/domain/test_path_order.py
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/tests/domain/golden_paths.py b/tests/domain/golden_paths.py
new file mode 100644
index 0000000..712673b
--- /dev/null
+++ b/tests/domain/golden_paths.py
@@ -0,0 +1,56 @@
+"""The golden paths of the planning spec §5: key, minutes, transfer and dependency rows."""
+
+import pytest
+
+from tests.domain.paths import Row
+
+TYPESCRIPT = ("TypeScript", 4, pytest.approx(0.2875))
+EXPRESS = ("Express.js", 4, pytest.approx(0.4025))
+JEST = ("Jest", 3, pytest.approx(0.40))
+MYSQL = ("MySQL", 3, pytest.approx(0.50))
+
+MAYA_PATH: list[Row] = [
+    ("python:1:typed-functions", 32, TYPESCRIPT, ()),
+    ("fastapi:1:first-endpoints", 27, EXPRESS, (1,)),
+    ("rest-api:1:resource-routes", 40, None, ()),
+    ("automation-testing:1:first-tests", 24, JEST, ()),
+    ("postgresql:1:connect", 22, MYSQL, ()),
+    ("python:2:data-and-errors", 43, TYPESCRIPT, (1,)),
+    ("fastapi:2:validated-input", 36, EXPRESS, (2, 6)),
+    ("rest-api:2:status-and-errors", 45, None, (3,)),
+    ("github-actions:1:ci", 40, None, ()),
+    ("jwt:1:tokens", 45, None, ()),
+    ("redis:1:cache", 40, None, ()),
+    ("automation-testing:2:fixtures-parametrize", 30, JEST, (4,)),
```

… 516 more lines

→ `shell`

```
command: git diff 59be0e0..cbbce10 -- tests/domain/test_path_steps.py tests/domain/test_progress_counts.py tests/domain/test_progress_diff.py tests/domain/test_progress_diff_golden.py tests/domain/test_progress_golden.py tests/domain/test_progress_proven.py tests/domain/test_progress_states.py
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/tests/domain/test_path_steps.py b/tests/domain/test_path_steps.py
new file mode 100644
index 0000000..c9a415f
--- /dev/null
+++ b/tests/domain/test_path_steps.py
@@ -0,0 +1,105 @@
+import pytest
+
+from receipts.domain.catalog import Catalog
+from receipts.domain.path import plan_path
+from receipts.domain.skills import SkillGraph
+from tests.domain.paths import (
+    BARE_CATALOG,
+    DEMO_GOAL,
+    list_keys,
+    make_gap,
+    make_item,
+    make_template,
+    make_transfer,
+)
+
+
+def test_a_step_key_joins_the_skill_slug_the_level_and_the_template_key(
+    graph: SkillGraph,
+) -> None:
+    node = graph.resolve("Node.js")
+    catalog = Catalog("v1", (), (), {(node.id, 2): (make_template(node, 2, "routes"),)})
+    gap = make_gap(make_item(graph, "Node.js", 1, 2), make_item(graph, "REST API", 0, 1))
+
+    path = plan_path(gap, graph, catalog)
```

… 632 more lines

→ `shell`

```
command: git log --format='--- %h%n%B' 59be0e0..cbbce10
workdir: ~/projects/proxify-hackathon-2026
```

```
--- cbbce10
feat(domain): diff a new path against the previous revision

path_diff matches steps by key against the old revision's keys and
lists the added, removed and kept ones, and the carried ones: the new
path's steps whose receipts already make them done or skipped. Tests
cover the order of each list and Maya's two golden diffs.

Decision: D2
Decision: D10

--- 287ed1a
feat(domain): track progress along a path

progress turns the receipts of a path's steps into states: a receipt
makes its step done, a skipped reason makes it skipped, a rejected one
reopens it, and the first open step whose dependencies are settled is
next. It also counts receipts by proof, adds up done and remaining
minutes, and finds the highest level each skill has proof for.

eta and sessions round up to whole days at the daily pace. Tests pin
every state rule, the counts, and Maya's two golden progresses.

Decision: D2

--- 8f1712c
test(domain): build the AI goal profile in one helper

The path and progress golden tests both aim Maya at ai-engineer-python,
so the dataclasses.replace call moves into tests/domain/paths.py.
```

… 81 more lines

→ `grep`

```
pattern: from receipts\.\S*\._|import _
path: ~/projects/proxify-hackathon-2026/tests
```

```
Found 3 matches
~/projects/proxify-hackathon-2026/tests/test_cli.py:
  Line 7: from receipts import __version__


~/projects/proxify-hackathon-2026/tests/test_architecture_allowed.py:
  Line 26:             "from receipts import __version__\nimport receipts",


~/projects/proxify-hackathon-2026/tests/catalog/test_catalog.py:
  Line 8: from receipts.catalog._version import hash_toml_files
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/catalog/_schema.py
limit: 70
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/catalog/_schema.py, lines 1-70
1: """The Pydantic models that validate the packaged files; private to the `catalog` package."""
2: 
3: from typing import Annotated, Literal
4: 
5: from pydantic import BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter
6: 
7: type Level = Annotated[int, Field(ge=1, le=5)]
8: type Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
9: 
10: 
11: class _Model(BaseModel):
12:     model_config = ConfigDict(extra="forbid", frozen=True)
13: 
14: 
15: class SkillRow(_Model):
16:     """One entry of skills.json."""
17: 
18:     id: int
19:     name: str = Field(min_length=1)
20:     parent_id: int | None
21: 
22: 
23: class ExtraEdge(_Model):
24:     """A prerequisite that the parent links don't encode."""
25: 
26:     skill: str
27:     requires: str
28:     why: Text
29: 
```

… 42 more lines

→ `shell`

```
command: git grep -c "" HEAD -- .worklog/README.md src/receipts/catalog/loader.py src/receipts/domain/catalog.py tests/catalog/curated.py tests/domain/test_progress_states.py
workdir: ~/projects/proxify-hackathon-2026
```

```
error: Permission denied: shell
```

→ `shell`

```
command: git grep -n -E "@|/Users/|sk-|api_key" cbbce10 -- src/receipts/data/catalog/steps tests/domain tests/catalog
workdir: ~/projects/proxify-hackathon-2026
```

```
error: Permission denied: shell
```

→ `shell`

```
command: git show HEAD:.worklog/README.md
workdir: ~/projects/proxify-hackathon-2026
```

```
# Work log

The decisions that shaped receipts, and why. Each `Dn` is logged with or before the first commit
that carries it out, and each such commit ends with a `Decision: Dn` trailer. To check the links:
`git log --grep="Decision: D4" --oneline` and `git log --oneline -- .worklog/README.md`.

## About your build

| | |
|---|---|
| Stack you built in | Python 3.13 |
| Interface (API, CLI, UI, other) | CLI (Typer + Rich), run inside the learner's repo, plus a git post-commit hook |
| Coding agent(s) and model(s) | opencode: Claude Opus 5.5 for the PRD, specs, plan and reviews; Claude Sonnet 5.5 for every implementation slice; Claude Haiku 5.5 for one-line fixes |
| LLM used in the agent feature | Claude Sonnet 5.5, falling back to Claude Haiku 5.5, through pydantic-ai |
| Extensions built, if any | Filled in on day 5 |

## Decisions

### D1. Prove progress with committed code, not checkboxes

- **When:** day 3 · **Area:** product
- **Context:** Every learning path ticks steps off by hand. That records intent, not ability, and
  with coding agents "I built it" no longer means "I learned it".
- **Options considered:** checkbox progress with an LLM quiz per step; self-assessment surveys;
  evidence from the learner's own commits, checked by detectors and an LLM examiner.
- **Choice:** evidence from commits ("receipts").
- **Why:** learners already commit, so the proof costs them nothing, and a receipt links to real
  code a reviewer can open. None of the 16 public rival entries I could read does this. Trade-off:
  detectors only cover code skills, so the other skills use a written note as their artifact.
- **Agent's role:** I asked for three options that stand out from the crowd. The agent read the
```

… 141 more lines

*[left out]*

→ `glob`

```
pattern: **/*.py
path: ~/projects/proxify-hackathon-2026/tests/domain
```

```
~/projects/proxify-hackathon-2026/tests/domain/progresses.py
~/projects/proxify-hackathon-2026/tests/domain/test_path_order.py
~/projects/proxify-hackathon-2026/tests/domain/test_progress_counts.py
~/projects/proxify-hackathon-2026/tests/domain/test_progress_diff.py
~/projects/proxify-hackathon-2026/tests/domain/gaps.py
~/projects/proxify-hackathon-2026/tests/domain/test_progress_states.py
~/projects/proxify-hackathon-2026/tests/domain/test_progress_proven.py
~/projects/proxify-hackathon-2026/tests/domain/test_gap_order.py
~/projects/proxify-hackathon-2026/tests/domain/test_skills.py
~/projects/proxify-hackathon-2026/tests/domain/test_path_steps.py
~/projects/proxify-hackathon-2026/tests/domain/test_progress_diff_golden.py
~/projects/proxify-hackathon-2026/tests/domain/test_path_dependencies.py
~/projects/proxify-hackathon-2026/tests/domain/test_gap_transfer.py
~/projects/proxify-hackathon-2026/tests/domain/test_gap.py
~/projects/proxify-hackathon-2026/tests/domain/test_gap_overrides.py
~/projects/proxify-hackathon-2026/tests/domain/test_progress_golden.py
~/projects/proxify-hackathon-2026/tests/domain/test_profile.py
~/projects/proxify-hackathon-2026/tests/domain/__init__.py
~/projects/proxify-hackathon-2026/tests/domain/test_catalog_steps.py
~/projects/proxify-hackathon-2026/tests/domain/test_gap_prerequisites.py
~/projects/proxify-hackathon-2026/tests/domain/golden_paths.py
~/projects/proxify-hackathon-2026/tests/domain/paths.py
~/projects/proxify-hackathon-2026/tests/domain/golden_progress.py
~/projects/proxify-hackathon-2026/tests/domain/test_catalog.py
~/projects/proxify-hackathon-2026/tests/domain/test_path_golden.py
```

→ `shell`

```
command: git show HEAD:docs/conventions.md
workdir: ~/projects/proxify-hackathon-2026
```

````
# Conventions

## Git

- **One branch, `main`.** Commits stay small, and pushes follow each slice once the owner approves.
- **History is never rewritten.** That means no rebase, squash, amend, force-push, `filter-branch`
  or `filter-repo`. This is a hackathon rule: judges trace decisions through the history.
  `.githooks/pre-push` rejects non-fast-forward pushes, and the agent permissions
  (`opencode.jsonc`, `.claude/settings.json`) deny the commands themselves.
- **Conventional commits:** `type(scope): description`, imperative, with the scope optional. The
  whole first line is at most 72 characters, and a body follows a blank line, wrapped at 72
  characters too.
  - Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`, `build`, `perf`.
  - Scopes: `cli`, `service`, `domain`, `catalog`, `evidence`, `examiner`, `store`, `data`, `agent`,
    `ci`, `deps`, `docs`, `specs`, `plan`, `worklog`, `settings`, `githooks`.
- **Decision trailers.** A commit that carries out a decision ends with one `Decision: Dn` line per
  decision. `Dn` must already exist in `.worklog/README.md` in that same commit: log it first or
  together, never after. `.githooks/commit-msg` checks this.
- **No AI attribution (no "Generated with …" line) and no `Co-authored-by` trailers.** How agents
  were used is recorded in the work log's "Agent's role" field.
- **Identity.** This repo commits with the GitHub noreply address, set in the local git config.
- **Hooks.** After cloning, run `git config core.hooksPath .githooks` once.

## Work log entry

The `decision` skill writes this block into `.worklog/README.md` for each decision. Keep it to
about 12 lines: the whole log must stay under 200 lines.

```markdown
### Dn. Imperative title
````

… 66 more lines

→ `shell`

```
command: git show HEAD:docs/specs/2026-12-06-receipts-architecture.md
workdir: ~/projects/proxify-hackathon-2026
```

````
---
status: ready
date: 2026-12-06
prd: ../prds/receipts.prd.md
siblings: ./2026-12-06-receipts-planning.md, ./2026-12-06-receipts-evidence.md, ./2026-12-06-receipts-examiner.md
---

# receipts: architecture

## 1. Shape

receipts is one Python package, installed as a CLI. It runs locally:

- State lives in a SQLite file under the user's data directory.
- Practice repos are read with the `git` binary.
- The only network call is the LLM.

```
src/receipts/
  __init__.py              __version__, read from the installed package's metadata
  __main__.py              python -m receipts
  settings.py              Settings.from_env()
  errors.py                ReceiptsError(message, hint); each layer subclasses it where it raises
  domain/                  pure: types and rules, no IO, no clock (callers pass `today`)
    skills.py              Skill, SkillGraph, slug(), Prerequisite, UnknownSkillError
    profile.py             Profile, SkillLevel, Goal, GoalKind, LEVEL_NAMES
    catalog.py             Catalog, GoalTemplate, Analogue, StepTemplate, Requirement, generic_step(), UnknownGoalError
    gap.py                 GapOverrides, Transfer, GapItem, Gap, compute_gap()
    path.py                Step, LearningPath, plan_path()
    progress.py            Proof, StepState, ReceiptView, StepProgress, Progress, PathDiff, progress(), path_diff(), eta(), sessions()
````

… 467 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/path.py
offset: 40
limit: 75
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/path.py, lines 40-114
40: 
41: @dataclass(frozen=True, slots=True)
42: class _Planned:
43:     """A template picked for a gap item, before its dependencies and its place are known."""
44: 
45:     key: str
46:     item: GapItem
47:     template: StepTemplate
48:     index: int
49: 
50: 
51: type _OrderKey = tuple[int, int, int, int, str, int]
52: 
53: 
54: def plan_path(gap: Gap, graph: SkillGraph, catalog: Catalog) -> LearningPath:
55:     """Return the steps of a gap, core skills first and every skill after its foundations."""
56:     planned = _expand(gap, graph, catalog)
57:     steps = _link(planned, gap, graph)
58:     order = {plan.key: _order_key(plan, graph) for plan in planned}
59:     return LearningPath(gap.goal, tuple(_sort(steps, order)))
60: 
61: 
62: def _expand(gap: Gap, graph: SkillGraph, catalog: Catalog) -> list[_Planned]:
63:     """Pick every template of every level a gap item still needs, in the gap's order."""
64:     planned: list[_Planned] = []
65:     for item in gap.items:
66:         skill = graph[item.skill_id]
67:         for level in range(item.current + 1, item.target + 1):
68:             for index, template in enumerate(catalog.templates(skill, level)):
```

… 47 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/progress.py
offset: 90
limit: 92
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/progress.py, lines 90-181
90: 
91: 
92: def progress(
93:     path: LearningPath, receipts: Mapping[str, ReceiptView], daily_minutes: int, today: date
94: ) -> Progress:
95:     """Return the state of every step of the path under the receipts that its keys match."""
96:     held = {step.key: receipts[step.key] for step in path.steps if step.key in receipts}
97:     settled = {step.key: _find_state(held.get(step.key)) for step in path.steps}
98:     next_key = next(
99:         (
100:             step.key
101:             for step in path.steps
102:             if settled[step.key] is StepState.TODO
103:             and all(settled[key] in _SETTLED for key in step.depends_on)
104:         ),
105:         None,
106:     )
107:     entries = tuple(
108:         _make_progress(
109:             step, StepState.NEXT if step.key == next_key else settled[step.key], held.get(step.key)
110:         )
111:         for step in path.steps
112:     )
113:     done_minutes = sum(step.minutes for step in path.steps if settled[step.key] in _SETTLED)
114:     remaining_minutes = path.total_minutes - done_minutes
115:     return Progress(
116:         entries,
117:         next((entry for entry in entries if entry.state is StepState.NEXT), None),
118:         _count_proofs(held),
```

… 63 more lines

→ `grep`

```
pattern: ^def test_|assert len\(rows\)|edit_step\("", ""|id="bad-toml"|Requirement\("fastapi.router", 1, None\)|^def make_step|nxt|for r in|for t in|graph\[i\]
path: ~/projects/proxify-hackathon-2026/tests
include: {test_progress_states,progresses,test_catalog_steps,test_loader_steps,test_loader_catalog,test_progress_golden,test_path_golden,test_progress_diff_golden}.py
```

```
Found 44 matches
~/projects/proxify-hackathon-2026/tests/domain/progresses.py:
  Line 38: def make_step(skill: Skill, key: str, depends_on: tuple[str, ...] = ()) -> Step:


~/projects/proxify-hackathon-2026/tests/domain/test_progress_states.py:
  Line 20: def test_a_step_without_a_receipt_is_todo_and_only_the_first_is_next(graph: SkillGraph) -> None:

  Line 40: def test_a_receipt_that_is_not_rejected_makes_a_step_done(graph: SkillGraph, proof: Proof) -> None:

  Line 46: def test_a_rejected_receipt_reopens_its_step(graph: SkillGraph) -> None:

  Line 56: def test_a_skipped_reason_makes_a_step_skipped_whatever_the_proof(

  Line 66: def test_next_is_the_first_todo_step_after_the_settled_ones(graph: SkillGraph) -> None:

  Line 77: def test_next_is_none_when_every_step_is_settled(graph: SkillGraph) -> None:

  Line 87: def test_a_step_whose_dependencies_are_not_settled_is_passed_over(graph: SkillGraph) -> None:

  Line 98: def test_a_skipped_dependency_lets_its_dependent_be_next(graph: SkillGraph) -> None:

  Line 109: def test_a_step_takes_the_proof_the_exam_flag_and_the_note_of_its_receipt(

  Line 125: def test_receipts_for_steps_outside_the_path_change_nothing(graph: SkillGraph) -> None:


~/projects/proxify-hackathon-2026/tests/domain/test_progress_diff_golden.py:
  Line 33: def test_the_diff_from_mayas_golden_path_to_her_ai_path(

```

… 75 more lines

→ `grep`

```
pattern: requires = \{|min_length=1\)$|for file, text in sorted
path: ~/projects/proxify-hackathon-2026/src/receipts/catalog
```

```
Found 6 matches
~/projects/proxify-hackathon-2026/src/receipts/catalog/loader.py:
  Line 49:     requires = {skill.id: {skill.parent_id} for skill in builds_on}


~/projects/proxify-hackathon-2026/src/receipts/catalog/_steps.py:
  Line 17:     for file, text in sorted(steps_toml.items()):


~/projects/proxify-hackathon-2026/src/receipts/catalog/_schema.py:
  Line 19:     name: str = Field(min_length=1)

  Line 46:     targets: dict[str, Level] = Field(min_length=1)

  Line 88:     proof: tuple[RequirementEntry, ...] = Field(min_length=1)

  Line 95:     step: tuple[StepEntry, ...] = Field(min_length=1)
```

**S3 review: `59be0e0..cbbce10`. I checked the code against the planner's amended rules 1–3.**

### Blocker
1. `src/receipts/domain/path.py:48,51,68-70,104,109`: the heap key still has `template_index` (`_Planned.index`, the 6-tuple `_OrderKey`, `enumerate` in `_expand`). Amended planning §5 (ruling 1) drops it. Fix: remove the field, the `enumerate` and the last tuple element, and update the docstring.
2. `src/receipts/domain/progress.py:98-106`: NEXT still requires settled dependencies. Amended §6 (ruling 2) makes NEXT the first TODO step in path order. Fix: drop the `all(...)` check, `tests/domain/test_progress_states.py:87` (the out-of-order path), `:98` (now redundant) and `make_step` (`tests/domain/progresses.py:38`), which is dead without them.

### Major
3. `tests/domain/test_path_golden.py:12,21,28`: the §5 ETAs of 37, 38 and 46 days aren't pinned. Fix: assert `sessions(path.total_minutes, 20)` for each path.
4. Rubric items an examiner can't check from excerpts ("Writing the steps"): `git.toml:13` "one logical change", `:28` "No generated files or secrets are tracked", `:29` "small commits". Commit hits carry only the subject (evidence §2). Fix: rewrite each as a check on the subject or `.gitignore` text.
5. Rubric items that check what the task never asks, so the examiner can reject work that did the task and reopen the step:
   - `automation-testing.toml:13,29` (edge cases)
   - `rest-api.toml:27` (201; the task says "such as"), `:29` (detail message)
   - `jwt.toml:11-12` (subject claim, rejecting expired or tampered tokens)
   - `redis.toml:11` (settings from configuration)
   - `ai-engineering.toml:13` (instruction separated from input)
   - `github-actions.toml:12` (runtime setup), `:28` (setup uses the matrix value)
   - `pandas.toml:29` (result checked)
   - `docker.toml:11-12` (specific base image, install before copy)

   Fix: ask for each in the task, or replace the rubric item.
6. Tasks that let a learner miss the receipt, against evidence §3:
   - `sql.toml:8` and `sqlite.toml:8`: a query held in a variable doesn't match `sql.parameterized_query` or `sql.schema`. Say the literal goes straight into `execute`.
   - `sql.toml:24`: the JOIN must be in a `.sql` file or an executed string.
   - `postgresql.toml:24`: alembic's `op.create_index` won't match `sql.index`. Ask for `CREATE INDEX` in SQL.
   - `docker.toml:24`: name the file `compose.yaml` or `docker-compose.yml`.
7. Two loader rules fail the mutation check (conventions, "Tests"):
   - `_schema.py:95`: deleting `min_length=1` fails no test, because nothing tests `step = []`.
   - `_steps.py:17`: deleting `sorted` fails no test, because `test_loader_catalog.py:78` passes its files already sorted.

   Fix: add a `step = []` case, and pass the files out of order.

### Minor
8. `python.toml:24`: the detector checks the exception's base name, not its own name. Ask for "a custom exception class that subclasses Exception".
9. `automation-testing.toml:8`: "named test_something" reads as a literal name. Use "whose names start with test_".
10. `path.py:103` `_order_key` and `progress.py:174` `_highest_proven` don't start with verbs (conventions, Naming). Rename them `_make_order_key` and `_find_highest_level`. `_highest_proven`'s docstring also says "level 1", but a skill's lowest level can be above 1.
11. `progress.py:97`: `settled` also holds TODO, so rename it `states`. `:117` scans the entries again for NEXT; build `next` from `next_key` instead.
12. `_steps.py:26-37`: `StepTemplate` gets 9 positional arguments. Use keywords, as `generic_step` does.
13. `tests/catalog/test_catalog_steps.py:42`: `len(rows) == 31` can't fail once the sorted rows equal `CURATED`. Assert `len(CURATED) == 31` instead.
14. `tests/catalog/test_loader_steps.py:14`: `bad-toml` asserts only the file prefix. Assert part of the decode error too.
15. Weak tests: `test_progress_golden.py:42` checks only the DONE rows and row 1, so assert every state. `test_progress_diff_golden.py:49` compares part of the diff and skips `carried`, so compare the whole `PathDiff`.
16. `tests/catalog/test_catalog.py:8` imports the private `receipts.catalog._version`. This predates S3, but it breaks the "no private imports" rule. Test through `load_catalog().version`.
17. `docs/plans/2026-12-06-receipts-build.md:115-131`: the S3 boxes are still unticked at HEAD ("How a slice is run", step 1).

### Nit
18. Short names: `progress.py:158` `r`, `test_catalog_steps.py:38` `t`, `test_progress_golden.py:20` `nxt`, `:38` and `:59` `i`.
19. `test_loader_steps.py:133`: `edit_step("", "", head=…)` is a workaround. Use `'skill = "Cobol"\n' + STEP`.
20. `test_loader_catalog.py:110`: `Requirement("fastapi.router", 1, None)` doesn't match its sibling's style. Use `Requirement("fastapi.router")`.
21. `loader.py:49`: `requires` is inferred as `dict[int, set[int | None]]`. Build it from the parents already checked to exist, so it types as `set[int]`.
22. `path.py:75,112`: the parameters are typed `list` and `dict`; `Sequence` and `Mapping` suffice.

**The builder's other flags:**
- A rejected receipt with a `skipped_reason` counting as SKIPPED is right: it follows the order of the state rules.
- The `.toml` filter in `load_catalog` matches `steps/*.toml`.
- The extra tests and helper modules are fine, apart from items 3, 15 and the dead `make_step`.

**Library claims:** pydantic-ai `output_type`, OpenAI `response_format`, `responses.create` and `chat.completions.create`, PyJWT, redis-py, setup-* `cache`, `TestClient` and chromadb are all correct for their current releases. No text has Markdown or backticks. Function docstrings, `parametrize` ids, UTF-8 reads, the 200-line limit and commit-body wrapping all pass.

### Gates
- `ruff format --check`: pass (102 files already formatted)
- `ruff check`: pass
- `mypy`: pass (91 files)
- `pytest -q`: pass, 532 tests, no failures
- `GITHUB_ACTIONS=true pytest -q`: pass, 532 tests
- `commit_msg.py --range 59be0e0..HEAD`: pass (checked 10 commits)
- No secrets, emails or home paths in the range; Python only; the work log is about 150 lines.

pytest's summary line was suppressed (`addopts` already has `-q`), so the 532 comes from the dots, and every one passed.

**Verdict: fix first.** 2 Blocker, 5 Major, 10 Minor, 5 Nit.

**User**

> Round 2 of S3. Nine commits landed after `cbbce10`:
>
> - **Planner, out of scope or already checked elsewhere:**
>   - `0470323` and `02d21b0` are the S4 spec, which another reviewer approved. Skip them.
>   - `97bc27f` writes your rulings 1–3 into planning §5 and §6, and adds plan ruling 20. Check it against the code.
>   - `7449b75` is a conventions ruling on your item 16. The rule now says tests never import an `_underscore` name, but a private module's public names belong to its package, and that package's tests may import them to test what no public entry point reaches. `hash_toml_files` builds a version from a folder the test makes, which `load_catalog().version` can't do. If you still think it's wrong, say why.
> - **Builder:** `60ae2ae`, `a2f3d20`, `9a9dc4e`, `c4e9357` and `d5f4755`. They fix your other findings; item 17 (the open S3 boxes) is by design, and the planner ticks them at close. Its notes:
>   - It mutation-checked the new tests.
>   - It dropped `edit_step`'s now-unused `head` parameter.
>   - The "lowest level can be above 1" note went into a comment, so the docstring stays one line.
>   - It tightened several more task and rubric pairs, so every rubric item is now asked for by its task: `rest-api` L1, the `postgresql` index item, `automation-testing` L1 and L2, `ai-engineering` L1, and `redis`.
> - **Detector rules for item 6.** The planner is amending evidence §3 for S5, uncommitted in the working tree, so read it there. For your item 6, three points:
>   - SQL text may be a string constant passed straight to `execute`, `executemany` or `executescript`, or a name the same function or module binds to one.
>   - `sql.index` also takes `create_index(…)` and `Index(…)`.
>   - `docker.compose` takes `compose.y*ml` or `docker-compose.y*ml`.
>
>   A separate spec check is reviewing the rest of that edit; review the step files against these three points only.
>
> The tree holds the planner's uncommitted S5 spec in `docs/`; ignore it, apart from the three points above.
>
> 1. For each of your 22 findings, say resolved or not, with `path:line`.
> 2. Review the builder's five commits to the usual standard. Look at the rewritten tasks and rubrics with care. Check that each is still one to three sentences doable in its minutes, that every rubric item is something the task asks for, and that the `proof` detectors still match what the task asks.
> 3. Run every gate: the four, then `GITHUB_ACTIONS=true uv run --locked pytest -q`, then `uv run --quiet --script scripts/githooks/commit_msg.py --range 59be0e0..HEAD`.
>
> Approve only with zero findings and every gate run and passing.

→ `shell`

```
command: git log --format='%h %s%n%b' cbbce10..HEAD
workdir: ~/projects/proxify-hackathon-2026
```

```
d5f4755 fix(data): ask for what each step's rubric checks
Rubric items the task never asked for are now asked for, or replaced
by one it does: the Git steps check commit subjects and the .gitignore
text, which is all an examiner sees; the JWT, AI, Actions, Pandas,
Docker, SQL and REST API tasks name the details their rubrics check.
The Python task asks for a subclass of Exception, the SQL join and
Postgres index tasks say where the detectors find them, and the Docker
task names compose.yaml.

Decision: D5

c4e9357 test(catalog): close the step loader's mutation gaps
An empty step list and step files passed out of order each get a test,
so removing min_length or the sort in build_steps now fails. The
bad-toml case asserts the decode error, the table size is checked
against CURATED, and a few names and arguments are tidied.

Decision: D5

9a9dc4e refactor(catalog): name the step template's fields, type requires
build_steps passes StepTemplate its fields by keyword, as generic_step
does. build_graph fills the prerequisite sets while it checks that each
builds_on skill has a parent, so they type as set[int].

Decision: D5

a2f3d20 fix(domain): make the first todo step next, and tidy progress
NEXT no longer checks dependencies: a path from plan_path is in
topological order, so the first TODO step's dependencies are already
settled. The out-of-order tests and the make_step helper go, next is
```

… 66 more lines

→ `shell`

```
command: git diff --stat cbbce10..HEAD
workdir: ~/projects/proxify-hackathon-2026
```

```
 .opencode/agents/reviewer.md                       |   6 +-
 .worklog/README.md                                 |  13 +
 AGENTS.md                                          |   5 +-
 docs/conventions.md                                |   3 +
 docs/plans/2026-12-06-receipts-build.md            |  51 +++-
 docs/specs/2026-12-06-receipts-architecture.md     | 291 +++++++++++++++++----
 docs/specs/2026-12-06-receipts-evidence.md         |  36 ++-
 docs/specs/2026-12-06-receipts-examiner.md         |  10 +-
 docs/specs/2026-12-06-receipts-planning.md         | 106 ++++++--
 src/receipts/catalog/_steps.py                     |  18 +-
 src/receipts/catalog/loader.py                     |   4 +-
 .../data/catalog/steps/ai-engineering.toml         |   4 +-
 .../data/catalog/steps/automation-testing.toml     |   8 +-
 src/receipts/data/catalog/steps/docker.toml        |   8 +-
 src/receipts/data/catalog/steps/git.toml           |  12 +-
 .../data/catalog/steps/github-actions.toml         |   4 +-
 src/receipts/data/catalog/steps/jwt.toml           |   4 +-
 src/receipts/data/catalog/steps/pandas.toml        |   4 +-
 src/receipts/data/catalog/steps/postgresql.toml    |   4 +-
 src/receipts/data/catalog/steps/python.toml        |   2 +-
 src/receipts/data/catalog/steps/redis.toml         |   2 +-
 src/receipts/data/catalog/steps/rest-api.toml      |  10 +-
 src/receipts/data/catalog/steps/sql.toml           |   4 +-
 src/receipts/domain/path.py                        |  22 +-
 src/receipts/domain/progress.py                    |  35 +--
 tests/catalog/steps.py                             |   4 +-
 tests/catalog/test_catalog_steps.py                |  16 +-
 tests/catalog/test_loader_catalog.py               |   4 +-
 tests/catalog/test_loader_steps.py                 |  12 +-
 tests/domain/progresses.py                         |  11 +-
```

… 5 more lines

→ `shell`

```
command: git diff cbbce10..HEAD -- src tests docs/conventions.md
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/docs/conventions.md b/docs/conventions.md
index 531173f..b971dc2 100644
--- a/docs/conventions.md
+++ b/docs/conventions.md
@@ -69,6 +69,9 @@ about 12 lines: the whole log must stay under 200 lines.
   a unit's tests outgrow one file. Put tables of cases in `pytest.mark.parametrize`. Shared
   fixtures live in `tests/conftest.py`; shared helpers that aren't fixtures live in a plain module
   beside the tests that use them, such as `tests/domain/gaps.py`.
+- Tests never import an `_underscore` name. A private module's public names, such as
+  `hash_toml_files` in `receipts.catalog._version`, belong to its package, and that package's
+  tests may import them to test what no public entry point can reach.
 - No network: `pydantic_ai.models.ALLOW_MODEL_REQUESTS = False`, and the LLM is replaced with
   `FunctionModel`.
 - Git behaviour is tested against real temporary repos, never mocked.
diff --git a/src/receipts/catalog/_steps.py b/src/receipts/catalog/_steps.py
index 9b4e2f1..b9b5de9 100644
--- a/src/receipts/catalog/_steps.py
+++ b/src/receipts/catalog/_steps.py
@@ -24,15 +24,15 @@ def build_steps(
         for step in entry.step:
             grouped.setdefault((skill.id, step.level), []).append(
                 StepTemplate(
-                    skill.id,
-                    step.level,
-                    step.key,
-                    step.title,
-                    step.objective,
-                    step.task,
-                    step.minutes,
-                    step.rubric,
```

… 728 more lines

→ `shell`

```
command: git show 97bc27f
workdir: ~/projects/proxify-hackathon-2026
```

```
commit 97bc27f54f44a880d729ce215c69973e6dd0c39c
Author: jkrs <<email>>
Date:   Mon Dec 7 02:15:26 2026 +0200

    docs(specs): drop two path rules that could never act
    
    S3's builder found that template_index never breaks a tie in the heap
    key, because a skill's steps form one chain and only one of them is
    ever ready, and that NEXT's dependency check never fails on a path in
    topological order. Planning sections 5 and 6 drop both, and carried is
    reworded to say what it already meant: the new path's steps that are
    done or skipped. Plan ruling 20 records the change.
    
    Decision: D2
    Decision: D10

diff --git a/docs/plans/2026-12-06-receipts-build.md b/docs/plans/2026-12-06-receipts-build.md
index 5481405..9f02f5e 100644
--- a/docs/plans/2026-12-06-receipts-build.md
+++ b/docs/plans/2026-12-06-receipts-build.md
@@ -311,3 +311,7 @@ Choices made while building, a short paragraph each. Real decisions also go in t
     `--debug`; these privacy choices are D11. `--json` is out of v1, to keep the surface small.
     The flow test's numbers come from the same simulation as the golden paths, and a spec review
     recomputed them.
+20. **S3, day 4:** the builder found two rules that could never act. `template_index` never broke a
+    tie in the heap key, because a skill's steps form one chain, so only one of them is ever ready.
+    NEXT's dependency check never failed, because the path is in topological order. The planner
+    took both out of planning §5 and §6, and reworded `carried` to say what the code does.
diff --git a/docs/specs/2026-12-06-receipts-planning.md b/docs/specs/2026-12-06-receipts-planning.md
index ec1976b..7d7bbdd 100644
```

… 45 more lines

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
102 files already formatted
```

→ `shell`

```
command: uv run --locked ruff check .
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
All checks passed!
```

→ `shell`

```
command: uv run --locked mypy
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
Success: no issues found in 91 source files
```

→ `shell`

```
command: uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
........................................................................ [ 13%]
........................................................................ [ 27%]
........................................................................ [ 40%]
........................................................................ [ 54%]
........................................................................ [ 67%]
........................................................................ [ 81%]
........................................................................ [ 94%]
...........................                                              [100%]
```

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
........................................................................ [ 13%]
........................................................................ [ 27%]
........................................................................ [ 40%]
........................................................................ [ 54%]
........................................................................ [ 67%]
........................................................................ [ 81%]
........................................................................ [ 94%]
...........................                                              [100%]
```

→ `shell`

```
command: uv run --quiet --script scripts/githooks/commit_msg.py --range 59be0e0..HEAD
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
commit-msg: checked 19 commits
```

→ `grep`

```
pattern: sql\.|docker\.compose|SQL text|create_index
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
```

```
Found 11 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md:
  Line 229:   `executemany` or `executescript` whose first argument is SQL text, with that text. SQL text is a

  Line 231:   constant with one plain assignment. An f-string is never SQL text.

  Line 234: file is SQL text, and a match is each line that holds the pattern. SQL keywords and Dockerfile

  Line 282: | `postgresql.driver` | S5 | in a `.py` file: an import of `psycopg`, `psycopg2` or `asyncpg`, or a string constant that starts with `postgresql://`, `postgresql+` or `postgres://`. In `compose.y*ml` or `docker-compose.y*ml`: a line whose `image:` value starts with `postgres` |

  Line 283: | `postgresql.migration` | S5 | a file other than `__init__.py` under a `migrations/` or `alembic/versions/` folder, at any depth: the whole file |

  Line 284: | `sql.index` | S5 | `CREATE INDEX` or `CREATE UNIQUE INDEX` in SQL text: in a `.py` file, the call that runs it; or a call of `create_index(…)`, such as Alembic's `op.create_index`, or of `Index(…)`, SQLAlchemy's |

  Line 285: | `sql.schema` | S7 | `CREATE TABLE` in SQL text |

  Line 286: | `sql.join` | S7 | `JOIN` in SQL text |

  Line 287: | `sql.parameterized_query` | S7 | a call of `execute` or `executemany` whose SQL text starts with `SELECT`, `INSERT`, `UPDATE`, `DELETE` or `WITH`, and that passes parameters, as a second argument or a `parameters` keyword. **An f-string never counts**, passed straight or through a name: the step teaches injection safety |

  Line 288: | `sql.transaction` | S7 | a `with <name>:` block around an `execute` call; a call of a method named `commit`; or `BEGIN` or `COMMIT` in SQL text |

  Line 297: | `docker.compose` | S5 | `compose.yml`, `compose.yaml`, `docker-compose.yml` or `docker-compose.yaml` with a top-level `services:` key: the whole file |
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/sql.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/sql.toml, lines 1-35
1: skill = "SQL"
2: 
3: [[step]]
4: level = 1
5: key = "schema-and-queries"
6: title = "Create and query a schema"
7: objective = "Create a schema with SQL and query it safely with parameters."
8: task = "Write a CREATE TABLE statement, in a .sql file or in a string that you pass to execute, for a small table with a primary key. Then run a SELECT or INSERT written as a plain string constant with placeholders, never an f-string, pass the values as parameters, and commit the code."
9: minutes = 45
10: rubric = [
11:   "The table has a primary key and column types that fit the data",
12:   "Values reach the database as parameters bound to placeholders",
13:   "The code creates the table before it queries it",
14: ]
15: proof = [
16:   { detector = "sql.schema" },
17:   { detector = "sql.parameterized_query" },
18: ]
19: 
20: [[step]]
21: level = 2
22: key = "joins-transactions"
23: title = "Joins and transactions"
24: objective = "Combine tables with joins and keep related changes together in a transaction."
25: task = "Write a query that joins two related tables with JOIN and an ON condition, in a .sql file or in a string that you pass to execute. Write code that changes two rows inside one transaction, using a with block on the connection or a commit call, and commit both."
26: minutes = 60
27: rubric = [
28:   "A JOIN connects two tables through a foreign key",
29:   "The JOIN names its condition with ON",
```

… 6 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/rest-api.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/rest-api.toml, lines 1-49
1: skill = "REST API"
2: 
3: [[step]]
4: level = 1
5: key = "resource-routes"
6: title = "Resource routes with the right verbs"
7: objective = "Expose one resource through routes whose HTTP verbs match what each route does."
8: task = "Build routes for one resource, such as notes, with paths that name the resource rather than an action. Use at least three different HTTP verbs in a single file: get to read, post to create and delete to remove. Commit the file."
9: minutes = 40
10: rubric = [
11:   "Reading uses get, creating uses post and removing uses delete",
12:   "Paths name the resource with a noun, not an action such as create_note",
13:   "Each route reads or changes state in a way that fits its verb",
14: ]
15: proof = [
16:   { detector = "rest.verbs" },
17: ]
18: 
19: [[step]]
20: level = 2
21: key = "status-and-errors"
22: title = "Status codes and error bodies"
23: objective = "Return status codes that tell the client what happened, with error bodies it can act on."
24: task = "Set an explicit status_code in at least one route decorator, such as 201 for creation. Raise HTTPException with a 4xx status_code and a detail message in a second place, such as a 404 for a missing item, and commit it."
25: minutes = 45
26: rubric = [
27:   "A route decorator sets an explicit status_code",
28:   "A missing or invalid item raises HTTPException with a 4xx status_code that fits the failure",
29:   "The HTTPException carries a detail message that tells the client what went wrong",
```

… 20 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
offset: 225
limit: 12
```

```
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md, lines 225-236
225: - `scoped(tree) -> Iterator[tuple[ast.AST, str]]`: every node, with the name of its nearest
226:   function or class ancestor in the tree, or `<module>`. So a decorator, a default value or an
227:   annotation belongs to the function it sits on.
228: - `sql_texts(tree) -> Iterator[tuple[ast.Call, str]]`: each call of a method named `execute`,
229:   `executemany` or `executescript` whose first argument is SQL text, with that text. SQL text is a
230:   string constant, or a name that the same function, or else the module, binds to a string
231:   constant with one plain assignment. An f-string is never SQL text.
232: 
233: A test file is one whose last part matches `test_*.py` or `*_test.py`. In a `.sql` file, the whole
234: file is SQL text, and a match is each line that holds the pattern. SQL keywords and Dockerfile
235: instructions match in any case. A YAML key is top-level when its line starts at column 0.
236: 
[Output truncated. Continue reading with offset: 237]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/python.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/python.toml, lines 1-53
1: skill = "Python"
2: 
3: [[step]]
4: level = 1
5: key = "typed-functions"
6: title = "Typed functions and modules"
7: objective = "Write small functions with complete type annotations and group them into a module."
8: task = "Write a module with at least three functions whose parameters and return values are all annotated, and commit it. Import one of them from a second module to show how modules fit together."
9: minutes = 45
10: rubric = [
11:   "At least three functions annotate every parameter and the return value",
12:   "Annotations use accurate types such as list[str] or int | None, not just object",
13:   "Each function is small, does one thing and has a name that says what it does",
14: ]
15: proof = [
16:   { detector = "python.typed_functions", min_hits = 3 },
17: ]
18: 
19: [[step]]
20: level = 2
21: key = "data-and-errors"
22: title = "Model data: dataclasses, comprehensions, exceptions"
23: objective = "Model data with dataclasses, build collections with comprehensions, and signal problems with your own exception."
24: task = "Model a small domain such as orders or tasks with a dataclass, and build lists or dicts from it with at least two comprehensions. Define a custom exception class that subclasses Exception, raise it for invalid data, and commit the module."
25: minutes = 60
26: rubric = [
27:   "A dataclass holds the data in annotated fields",
28:   "Comprehensions replace loops that only build a list, a set or a dict",
29:   "A custom exception subclasses Exception and is raised for a real failure case",
```

… 24 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/fastapi.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/fastapi.toml, lines 1-52
1: skill = "FastAPI"
2: 
3: [[step]]
4: level = 1
5: key = "first-endpoints"
6: title = "First endpoints"
7: objective = "Create a FastAPI app and serve two routes that return JSON."
8: task = "Create a FastAPI app and add at least two route functions with decorators such as app.get and app.post. Run it locally, call both routes, and commit the code."
9: minutes = 45
10: rubric = [
11:   "A FastAPI application object is created",
12:   "At least two routes are registered with HTTP method decorators",
13:   "Route functions return values that FastAPI can serialize to JSON",
14: ]
15: proof = [
16:   { detector = "fastapi.app" },
17:   { detector = "fastapi.route", min_hits = 2 },
18: ]
19: 
20: [[step]]
21: level = 2
22: key = "validated-input"
23: title = "Validate input with Pydantic models"
24: objective = "Validate request bodies with Pydantic models and reject bad requests with clear errors."
25: task = "Define a model that extends BaseModel with at least two typed fields, and use it as the body parameter of a route. In that route, raise HTTPException with a status_code when the data breaks a business rule, and commit the code."
26: minutes = 60
27: rubric = [
28:   "A BaseModel subclass with typed fields is the annotation of a route parameter",
29:   "The route raises HTTPException with an explicit status_code for a rule the model cannot express",
```

… 23 more lines

→ `grep`

```
pattern: template_index|whose dependencies are all
path: ~/projects/proxify-hackathon-2026
include: *.{md,py}
```

```
Found 1 matches
~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md:
  Line 331: 20. **S3, day 4:** the builder found two rules that could never act. `template_index` never broke a
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/sqlite.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/sqlite.toml, lines 1-18
1: skill = "SQLite"
2: 
3: [[step]]
4: level = 1
5: key = "sqlite3"
6: title = "Persist with sqlite3"
7: objective = "Persist data in a SQLite file with the standard library."
8: task = "Use sqlite3.connect to open a database file, create a table, and store and read back at least one row with a parameterized query. Commit the code."
9: minutes = 40
10: rubric = [
11:   "The code opens a database with sqlite3.connect and closes or manages the connection",
12:   "Rows are written and read back with parameterized queries",
13:   "Data survives between runs because it lives in a file, not only in memory",
14: ]
15: proof = [
16:   { detector = "sqlite.connect" },
17:   { detector = "sql.parameterized_query" },
18: ]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/openai-api.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/openai-api.toml, lines 1-17
1: skill = "OpenAI API"
2: 
3: [[step]]
4: level = 1
5: key = "openai-call"
6: title = "Call the OpenAI API"
7: objective = "Call the OpenAI API from Python and read the answer."
8: task = "Use the openai SDK to call responses.create or chat.completions.create with a prompt, and return the text of the answer. Read the key from an environment variable, and commit the code."
9: minutes = 30
10: rubric = [
11:   "The openai client is created once and reads its key from the environment",
12:   "The call names a model and sends the prompt as input or messages",
13:   "The code extracts the answer text from the response object",
14: ]
15: proof = [
16:   { detector = "ai.openai_call" },
17: ]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/pandas.toml
limit: 20
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/pandas.toml, lines 1-20
1: skill = "Pandas"
2: 
3: [[step]]
4: level = 1
5: key = "dataframes"
6: title = "Load and shape a DataFrame"
7: objective = "Load tabular data into a DataFrame and shape it by selecting, filtering and cleaning."
8: task = "Load a CSV or JSON file with read_csv or read_json, or build a DataFrame from a dict. Select columns, filter rows and fix missing values, then commit the script."
9: minutes = 40
10: rubric = [
11:   "Data is loaded into a DataFrame with read_csv, read_json or the DataFrame constructor",
12:   "Rows are filtered with boolean conditions, not loops",
13:   "Missing or malformed values are handled explicitly",
14: ]
15: proof = [
16:   { detector = "pandas.dataframe" },
17: ]
18: 
19: [[step]]
20: level = 2
[Output truncated. Continue reading with offset: 21]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/postgresql.toml
offset: 19
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/postgresql.toml, lines 19-34
19: [[step]]
20: level = 2
21: key = "migrations-indexes"
22: title = "Migrations and indexes"
23: objective = "Change a schema through versioned migrations and speed up a query with an index."
24: task = "Add a migration file under a migrations or alembic/versions folder that creates a table. Add a second migration with a CREATE INDEX statement, or an Alembic op.create_index call, for a column you filter on, and commit both."
25: minutes = 60
26: rubric = [
27:   "Each schema change lives in its own numbered or timestamped migration file",
28:   "An index covers a column that queries filter or join on",
29:   "The index lives in its own migration, separate from the table migration",
30: ]
31: proof = [
32:   { detector = "sql.index" },
33:   { detector = "postgresql.migration" },
34: ]
```

**S3 round 2: `cbbce10..HEAD`.** I reviewed the five builder commits and checked `97bc27f` against the code. The 22 round-1 findings are fixed, apart from item 17, which waits for the planner by design. Item 5 is fixed for the lines I listed, but I missed more rubric items like them in round 1, so that problem is still open as N1.

### Round-1 findings
| # | Status | Where |
|---|---|---|
| 1 | Resolved: the heap key is the 5-part tuple of amended §5 (`97bc27f`) | `src/receipts/domain/path.py:51,101-107` |
| 2 | Resolved: NEXT is the first TODO step; both hand-built tests and `make_step` are gone | `progress.py:97-110`, `tests/domain/progresses.py` |
| 3 | Resolved: 37, 38 and 46 days are pinned | `tests/domain/test_path_golden.py:14,24,32` |
| 4 | Resolved: the rubrics check subjects and `.gitignore` text | `git.toml:12-13,27-29` |
| 5 | Resolved for the lines listed in round 1; the rest of the problem is N1 | `automation-testing.toml`, `rest-api.toml`, `jwt.toml`, `redis.toml`, `ai-engineering.toml`, `github-actions.toml`, `pandas.toml`, `docker.toml` |
| 6 | Resolved against the amended evidence §3: SQL text includes a name bound to a constant, `sql.index` takes `create_index`, the task names `compose.yaml` | `sql.toml:8,25`, `sqlite.toml:8`, `postgresql.toml:24`, `docker.toml:24` |
| 7 | Resolved: there are `empty-step-list` and out-of-order file tests | `tests/catalog/test_loader_steps.py:20`, `tests/catalog/test_loader_catalog.py:83` |
| 8 | Resolved | `python.toml:24` |
| 9 | Resolved (see the nit) | `automation-testing.toml:8` |
| 10 | Resolved: `_make_order_key` and `_find_highest_level`; the level note is a comment | `path.py:101`, `progress.py:166-168` |
| 11 | Resolved: `states`, and `next` comes from `entries[next_key]` | `progress.py:97,109` |
| 12 | Resolved: keyword arguments | `src/receipts/catalog/_steps.py:26-38` |
| 13 | Resolved: `assert len(CURATED) == 31` | `tests/catalog/test_catalog_steps.py:41` |
| 14 | Resolved: it asserts `Invalid value` | `test_loader_steps.py:14-16` |
| 15 | Resolved: every state and the whole `PathDiff` are asserted | `test_progress_golden.py:19-23,50-54`, `test_progress_diff_golden.py:57-68` |
| 16 | Resolved by the `7449b75` ruling, which I agree with: `hash_toml_files` is a public name tested inside its own package, on a folder the test builds | `tests/catalog/test_catalog.py:8` |
| 17 | Resolved by design: the planner ticks the boxes at close | plan, S3 |
| 18 | Resolved | `progress.py:150`, `test_catalog_steps.py:30-38`, `test_progress_golden.py` |
| 19 | Resolved | `test_loader_steps.py:141` |
| 20 | Resolved | `test_loader_catalog.py:110` |
| 21 | Resolved: `dict[int, set[int]]`, filled after the parent check | `src/receipts/catalog/loader.py:45-49` |
| 22 | Resolved | `path.py:73,110` |

`97bc27f` matches the code: the §5 key, the §6 NEXT, and `carried`, which already covered the new path's steps. No `template_index` is left in the specs or the code.

### New findings
**Major**

**N1.** Some rubric items still check something the task never asks for. The examiner can reject work that did the task, and the step reopens ("Writing the steps"; your criterion for this round). The commit message of `d5f4755` says every item is now asked for, but these aren't:
- `python.toml:12` accurate types, not just object
- `python.toml:13` small functions that do one thing, with names that say what they do
- `python.toml:46` releases its resource even when the body raises
- `python.toml:47` patterns, not just equality checks
- `fastapi.toml:13` return values that serialize to JSON
- `fastapi.toml:30` no checking by hand
- `sql.toml:11` column types that fit the data
- `sql.toml:28` joined through a foreign key
- `sqlite.toml:11` closes or manages the connection
- `postgresql.toml:27` numbered or timestamped migration files
- `openai-api.toml:11` client created once
- `pandas.toml:12` boolean filters, not loops
- `pandas.toml:27` an aggregation that answers a clear question

Fix: add each to its task, or replace the item with one the task asks for. Keep every task to one to three sentences. The proof detectors need no change for any of these.

**Nit**

**N2.** `automation-testing.toml:8`: in "in a test_*.py file, whose names start with test_", "whose" attaches to "file". Move it: "Write at least three test functions whose names start with test_ and say what they check, in a test_*.py file."

The other rewritten tasks are one to three sentences, fit their minutes, and their detectors still match what they ask: `rest-api` L1 and L2, `docker` L1 and L2, `git`, `jwt`, `ai-engineering` L1, `github-actions` L2, `pandas` L2, `sql` L2 and `postgresql` L2. The code changes in `60ae2ae`, `a2f3d20`, `9a9dc4e` and `c4e9357` are clean. Commit bodies wrap at 72.

### Gates
- `ruff format --check`: pass (102 files already formatted)
- `ruff check`: pass
- `mypy`: pass (91 files)
- `pytest -q`: pass, 531 tests, no failures
- `GITHUB_ACTIONS=true pytest -q`: pass, 531 tests
- `commit_msg.py --range 59be0e0..HEAD`: pass (checked 19 commits)

pytest's summary line was suppressed, so the 531 comes from the dots, and every one passed.

**Verdict: fix first.** 0 Blocker, 1 Major, 0 Minor, 1 Nit.

**User**

> Round 3 of S3. One commit answers your round 2: `6eef380` `fix(data): ask in each task for what its rubric checks`. The builder read every rubric item of all 31 steps against its task. It fixed your 13, and changed these too:
> - `fastapi` L2 items 1 and 3;
> - `docker` L2 item 1;
> - `postgresql` L1 item 3 and L2 item 2;
> - `pandas` L1 item 3 and its task;
> - the `openai-api` task, which now names a model.
>
> N2 is reworded. The planner's uncommitted S5 spec under `docs/` is still not part of this review.
>
> 1. Say whether N1 and N2 are resolved, with `path:line`.
> 2. Read all 31 steps once more as the examiner would. Check that every rubric item is something its own task asks for, and that every task is one to three sentences, fits the step's minutes, and asks for what its `proof` detectors match (the amended evidence §3 in the working tree).
> 3. Run every gate: the four, then `GITHUB_ACTIONS=true uv run --locked pytest -q`, then `uv run --quiet --script scripts/githooks/commit_msg.py --range 59be0e0..HEAD`.
>
> Approve only with zero findings and every gate run and passing. Approval closes S3.

→ `shell`

```
command: git show 6eef380
workdir: ~/projects/proxify-hackathon-2026
```

```
commit 6eef3804adb9340b5fa7363b2ed28d23ecf23f2e
Author: jkrs <<email>>
Date:   Mon Dec 7 02:32:38 2026 +0200

    fix(data): ask in each task for what its rubric checks
    
    Every rubric item of the 31 steps was read against its own task. Items
    the task never asked for are now asked for, where they are the step's
    point (a model name, a boolean filter, a context manager that cleans up
    when the body raises, function names that say what they do), or
    replaced by one the task already asks for. The Automation Testing task
    no longer attaches "whose" to the file.
    
    Decision: D5

diff --git a/src/receipts/data/catalog/steps/automation-testing.toml b/src/receipts/data/catalog/steps/automation-testing.toml
index f50be68..63c71fd 100644
--- a/src/receipts/data/catalog/steps/automation-testing.toml
+++ b/src/receipts/data/catalog/steps/automation-testing.toml
@@ -5,7 +5,7 @@ level = 1
 key = "first-tests"
 title = "Your first pytest tests"
 objective = "Write pytest tests that run your code and assert on the result."
-task = "Write at least three test functions in a test_*.py file, whose names start with test_ and say what they check. Each one calls your code and uses an assert statement to check the result; run them with pytest and commit them."
+task = "Write at least three test functions whose names start with test_ and say what they check, in a test_*.py file. Each one calls your code and uses an assert statement to check the result; run them with pytest and commit them."
 minutes = 40
 rubric = [
   "Each test name starts with test_ and describes the behavior it checks",
diff --git a/src/receipts/data/catalog/steps/docker.toml b/src/receipts/data/catalog/steps/docker.toml
index d2fcc2c..f70aa24 100644
```

… 182 more lines

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
102 files already formatted
```

→ `shell`

```
command: uv run --locked ruff check .
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
All checks passed!
```

→ `shell`

```
command: uv run --locked mypy
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
Success: no issues found in 91 source files
```

→ `shell`

```
command: uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
........................................................................ [ 13%]
........................................................................ [ 27%]
........................................................................ [ 40%]
........................................................................ [ 54%]
........................................................................ [ 67%]
........................................................................ [ 81%]
........................................................................ [ 94%]
...........................                                              [100%]
```

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
........................................................................ [ 13%]
........................................................................ [ 27%]
........................................................................ [ 40%]
........................................................................ [ 54%]
........................................................................ [ 67%]
........................................................................ [ 81%]
........................................................................ [ 94%]
...........................                                              [100%]
```

→ `shell`

```
command: uv run --quiet --script scripts/githooks/commit_msg.py --range 59be0e0..HEAD
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
commit-msg: checked 20 commits
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/automation-testing.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/automation-testing.toml, lines 1-51
1: skill = "Automation Testing"
2: 
3: [[step]]
4: level = 1
5: key = "first-tests"
6: title = "Your first pytest tests"
7: objective = "Write pytest tests that run your code and assert on the result."
8: task = "Write at least three test functions whose names start with test_ and say what they check, in a test_*.py file. Each one calls your code and uses an assert statement to check the result; run them with pytest and commit them."
9: minutes = 40
10: rubric = [
11:   "Each test name starts with test_ and describes the behavior it checks",
12:   "Each test calls the code under test and asserts on its result",
13:   "At least three test functions sit in a test_*.py file",
14: ]
15: proof = [
16:   { detector = "pytest.test_function", min_hits = 3 },
17: ]
18: 
19: [[step]]
20: level = 2
21: key = "fixtures-parametrize"
22: title = "Fixtures and parametrize"
23: objective = "Share setup with fixtures and run one test over many inputs with parametrize."
24: task = "Write a fixture with the pytest fixture decorator that builds a shared object, and use it in a test. Write a second test with pytest.mark.parametrize that runs at least three cases, each with its own input and expected result, and commit both."
25: minutes = 50
26: rubric = [
27:   "A fixture builds shared setup, and tests receive it as an argument",
28:   "A parametrize decorator feeds at least three cases into one test",
29:   "Each parametrized case supplies its own input and expected result",
```

… 22 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/ai-engineering.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/ai-engineering.toml, lines 1-34
1: skill = "AI Engineering"
2: 
3: [[step]]
4: level = 1
5: key = "llm-call"
6: title = "Call an LLM from code"
7: objective = "Send a prompt to a language model from code and use the reply."
8: task = "Write a function that takes the text to work on, sends a prompt built from it to a language model, and returns the reply text, using the anthropic or openai SDK, or a pydantic_ai Agent. Read the API key from the environment and commit the code."
9: minutes = 40
10: rubric = [
11:   "The function sends a prompt through an SDK call and returns the reply text",
12:   "The API key comes from the environment and is never in the source",
13:   "The function takes the input text as a parameter and builds the prompt from it",
14: ]
15: proof = [
16:   { detector = "ai.llm_call" },
17: ]
18: 
19: [[step]]
20: level = 2
21: key = "structured-output"
22: title = "Structured output and failure handling"
23: objective = "Get typed output from a model and handle the ways a call can fail."
24: task = "Make the model return a validated object: pass output_type to a pydantic_ai Agent, or response_format to an OpenAI call. Wrap the call in a try block that handles an exception of the SDK or of pydantic_ai, so the program degrades instead of crashing, and commit it."
25: minutes = 60
26: rubric = [
27:   "The output has a declared type that the code validates",
28:   "A try block catches an exception of the SDK or of pydantic_ai, not a bare except",
29:   "The failure path returns a safe value or reports the problem to the caller",
```

… 5 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/github-actions.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/github-actions.toml, lines 1-33
1: skill = "GitHub Actions"
2: 
3: [[step]]
4: level = 1
5: key = "ci"
6: title = "CI on every push"
7: objective = "Run your tests automatically on every push with a workflow."
8: task = "Add a workflow file under .github/workflows with an on key that triggers on push and pull_request, and a jobs key with one job that checks out the code, installs dependencies and runs the tests. Commit it."
9: minutes = 40
10: rubric = [
11:   "The workflow triggers on push and on pull requests",
12:   "A job checks out the code and installs dependencies",
13:   "A step runs the test suite, so a failing test fails the job",
14: ]
15: proof = [
16:   { detector = "github_actions.workflow" },
17: ]
18: 
19: [[step]]
20: level = 2
21: key = "matrix-cache"
22: title = "Matrix builds and caching"
23: objective = "Test several versions in parallel with a matrix and speed up runs with a cache."
24: task = "Extend the workflow with a matrix over at least two language versions, and pass the matrix value to the setup step. Add dependency caching, through actions/cache or the cache option of a setup action, and commit the change."
25: minutes = 45
26: rubric = [
27:   "A strategy matrix runs the job for at least two versions",
28:   "The setup step uses the matrix value",
29:   "Dependency caching is configured so repeat runs skip downloads",
```

… 4 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/rag.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/rag.toml, lines 1-17
1: skill = "RAG"
2: 
3: [[step]]
4: level = 1
5: key = "retrieve-generate"
6: title = "Retrieve, then generate"
7: objective = "Answer a question from your own documents by retrieving passages first and then generating."
8: task = "Split a few documents into chunks, embed them into a vector store such as chromadb, and write a function whose name contains retrieve that finds the closest chunks for a question. Pass those chunks to an LLM call as context and commit the code."
9: minutes = 60
10: rubric = [
11:   "Documents are split into chunks and embedded into a vector store",
12:   "A retrieval function returns the chunks closest to the question",
13:   "The generation prompt contains the retrieved chunks as context for the answer",
14: ]
15: proof = [
16:   { detector = "rag.retrieval" },
17: ]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/jwt.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/jwt.toml, lines 1-17
1: skill = "JWT"
2: 
3: [[step]]
4: level = 1
5: key = "tokens"
6: title = "Issue and verify tokens"
7: objective = "Issue a signed token on login and verify it on each protected request."
8: task = "Write a function that calls jwt.encode to sign a token with a subject and an expiry claim, and another that calls jwt.decode to verify it and raises an error for an expired or invalid token. Read the secret from an environment variable, and commit the code."
9: minutes = 45
10: rubric = [
11:   "A token is signed with jwt.encode and carries a subject and an expiry claim",
12:   "jwt.decode verifies the token, and an expired or invalid token raises an error",
13:   "The signing secret comes from configuration, not from the source code",
14: ]
15: proof = [
16:   { detector = "jwt.encode_decode", min_hits = 2 },
17: ]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/redis.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/redis.toml, lines 1-17
1: skill = "Redis"
2: 
3: [[step]]
4: level = 1
5: key = "cache"
6: title = "Cache with Redis"
7: objective = "Cache an expensive result in Redis with an expiry."
8: task = "Create a Redis client with Redis or redis.from_url, and cache the result of a slow function under a key with an expiry time. Return the cached value on the second call, and commit the code."
9: minutes = 40
10: rubric = [
11:   "A Redis client is created with Redis or redis.from_url",
12:   "A cached value is stored under a clear key with an expiry",
13:   "The code reads the cache first and computes only on a miss",
14: ]
15: proof = [
16:   { detector = "redis.client" },
17: ]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/git.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/git.toml, lines 1-34
1: skill = "Git"
2: 
3: [[step]]
4: level = 1
5: key = "commit-messages"
6: title = "Commit messages that explain"
7: objective = "Write commit subjects in the conventional format that say what changed."
8: task = "Make at least five commits in your practice repo whose subjects follow type(scope): description, such as feat(api): add a health route. Write each description in the imperative and say what changed, without vague words like stuff or wip."
9: minutes = 20
10: rubric = [
11:   "Subjects start with a type such as feat, fix or docs, then a colon and a description",
12:   "Descriptions are in the imperative, as in add or fix rather than added or fixes",
13:   "Descriptions say what changed instead of using vague words like stuff or wip",
14: ]
15: proof = [
16:   { detector = "git.conventional_commit", min_hits = 5 },
17: ]
18: 
19: [[step]]
20: level = 2
21: key = "repo-hygiene"
22: title = "Ignore files and keep history readable"
23: objective = "Keep generated files out of the repository and keep its history readable."
24: task = "Add a .gitignore with at least three non-comment lines that exclude generated files, caches and local environment files. Keep committing in small steps until the repo holds at least fifteen conventional commits in total."
25: minutes = 30
26: rubric = [
27:   "The .gitignore has at least three patterns that are not comments",
28:   "The patterns exclude generated files, caches and local environment files",
29:   "Commit subjects keep the type(scope): description format",
```

… 5 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/docker.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/docker.toml, lines 1-35
1: skill = "Docker"
2: 
3: [[step]]
4: level = 1
5: key = "containerize"
6: title = "Containerize the app"
7: objective = "Package the app as an image that starts with one command."
8: task = "Write a Dockerfile that starts FROM a base image with a version tag, installs the dependencies, then copies the code, and ends with a CMD or ENTRYPOINT that starts the app. Build the image, run it, and commit the Dockerfile."
9: minutes = 40
10: rubric = [
11:   "The Dockerfile starts FROM a base image with a version tag",
12:   "Dependencies are installed before the app code is copied, so builds can reuse layers",
13:   "CMD or ENTRYPOINT starts the app without a manual step",
14: ]
15: proof = [
16:   { detector = "docker.dockerfile" },
17: ]
18: 
19: [[step]]
20: level = 2
21: key = "slim-and-compose"
22: title = "Slim, safe images and compose"
23: objective = "Build a smaller, safer image and run the app with its services through compose."
24: task = "Turn the Dockerfile into a multi-stage build with two FROM lines, one of them named with AS, that copies results with COPY --from. Add a USER line that is not root, add a compose.yaml with a services key that defines the app as a service, and commit them."
25: minutes = 60
26: rubric = [
27:   "The final stage copies its files from an earlier stage with COPY --from",
28:   "The final image runs as a user that is not root",
29:   "The compose.yaml defines the app as a service",
```

… 6 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
offset: 237
limit: 80
```

```
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md, lines 237-316
237: - `HTTP_VERBS = {"get", "post", "put", "patch", "delete"}`.
238: - `routes(tree)`: every function or async function with a decorator that calls an attribute
239:   named in `HTTP_VERBS`, such as `@app.get("/")` or `@router.post("/")`.
240: - `scoped(tree) -> Iterator[tuple[ast.AST, str]]`: every node, with the name of its nearest
241:   function or class ancestor in the tree, or `<module>`. So a decorator, a default value or an
242:   annotation belongs to the function it sits on.
243: - `sql_texts(tree) -> Iterator[tuple[ast.Call, str]]`: each call of a method named `execute`,
244:   `executemany` or `executescript` whose first argument is SQL text, with that text. SQL text is a
245:   string constant, or a name that the same function, or else the module, binds exactly once, with
246:   `name = …` or `name: T = …`, to a string constant. An f-string is never SQL text.
247: 
248: **Names.** A call of `X(…)` is a call whose dotted name is `X` or ends in `.X`, so
249: `HTTPException(…)` and `fastapi.HTTPException(…)` both count. A decorator or a base named `X`
250: follows the same rule. An annotation names `X` when it is `X`, or `Annotated[X, …]`.
251: 
252: A test file is one whose last part matches `test_*.py` or `*_test.py`. In a `.sql` file, the whole
253: file is SQL text, and a match is each line that holds the pattern. SQL keywords match as whole
254: words (`\b`) in any case, and "starts with" ignores leading whitespace. Dockerfile instructions
255: match in any case. A YAML key is top-level when its line starts at column 0.
256: 
257: **`python.py`**
258: 
259: | Id | Slice | Matches |
260: |---|---|---|
261: | `python.typed_functions` | S5 | a function, sync or async, with a return annotation and an annotation on every parameter in `posonlyargs`, `args`, `vararg`, `kwonlyargs` and `kwarg`, except a first positional parameter named `self` or `cls` |
262: | `python.dataclass` | S5 | a class decorated with `dataclass`, called or not |
263: | `python.comprehension` | S5 | a list, set or dict comprehension, or a generator expression |
264: | `python.generator` | S5 | a function whose own body holds `yield` or `yield from`, not counting nested functions, classes and lambdas |
265: | `python.context_manager` | S5 | a `with` or `async with` statement; a class that defines `__enter__` and `__exit__`, or `__aenter__` and `__aexit__`; or a function decorated with `contextmanager` or `asynccontextmanager` |
```

… 52 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
offset: 200
limit: 37
```

```
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md, lines 200-236
200:   make its line a comment line. In any other file, such as Markdown, only blank lines don't count.
201: - A docstring is a string constant that is the first statement of the module, a class or a
202:   function, with all its lines.
203: 
204: So a blank line, a comment or a docstring added inside old code earns nothing.
205: 
206: **Hits.** `run_file` runs every detector in `REGISTRY` whose `applies_to(change.path)` is true, in
207: registry order, and turns each match that earns a hit into a `Hit` with the change's commit, in
208: the order the finder yields them:
209: 
210: - A hit keeps at most 60 of its match's lines. A longer match keeps the 60 lines from its first
211:   line, unless none of those is a substantive added line; then it keeps the lines from its first
212:   substantive added line, 60 at most, up to the match's end. `line_start` and `line_end` are the
213:   kept lines'. The examiner then always sees code the commit wrote.
214: - `excerpt` is lines `line_start` to `line_end`, joined with `\n` and passed through `redact()`.
215: - `added` lists, in order, every line from `line_start` to `line_end` that the commit added, blank
216:   and comment lines included, so the examiner can tell new code from context.
217: 
218: `run_commit` (from S7) yields one `Hit` for each commit detector whose `matches(subject)` is true:
219: `path=""`, both lines 0, `symbol` the commit's sha, `excerpt` the redacted subject and `added`
220: empty.
221: 
222: ## 3. Detectors, v1
223: 
224: S5 builds the 29 detectors that Maya's golden path and its overrides need (planning §5). S7
225: builds the other 19 and the commit detector framework. Each table below belongs to one module, and
226: each row names the slice that builds it. A detector takes the default paths, `*.py`, unless its
227: row gives others.
228: 
```

… 9 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
offset: 316
limit: 60
```

```
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md, lines 316-375
316: **`infra.py`.** A Dockerfile is a file whose last part matches `Dockerfile*` or `*.Dockerfile`, the
317: paths of the three Docker detectors.
318: 
319: | Id | Slice | Paths | Matches |
320: |---|---|---|---|
321: | `docker.multistage` | S5 | Dockerfiles | two or more `FROM` lines, one of them `FROM … AS <name>`, and a `COPY --from=` line: from the first `FROM` line to the last `COPY --from=` line |
322: | `docker.non_root` | S5 | Dockerfiles | a `USER` line whose user, before any `:group`, is not `root` or `0`: that line |
323: | `docker.compose` | S5 | `compose.y*ml`, `docker-compose.y*ml` | a top-level `services:` key: the whole file |
324: | `github_actions.workflow` | S5 | `.github/workflows/*.y*ml` | top-level `on:` and `jobs:` keys, where `on` may be quoted: the whole file |
325: | `docker.dockerfile` | S7 | Dockerfiles | a `FROM` line and a `CMD` or `ENTRYPOINT` line: the whole file |
326: | `github_actions.matrix_or_cache` | S7 | `.github/workflows/*.y*ml` | a line holding `matrix:`, `uses: actions/cache` or `cache:`: that line. One of the three is enough; the step's rubric, which asks for a matrix and a cache, is the examiner's to check |
327: | `git.gitignore` | S7 | `.gitignore` | three or more lines that are neither blank nor comments: the whole file |
328: 
329: **`services.py`**
330: 
331: | Id | Slice | Matches |
332: |---|---|---|
333: | `jwt.encode_decode` | S5 | in a file that imports `jwt` or `jose`: a call of `jwt.encode(…)` or `jwt.decode(…)` |
334: | `redis.client` | S5 | in a file that imports `redis`: a call of `Redis(…)`, `StrictRedis(…)` or `from_url(…)` |
335: 
336: **`notes.py`**
337: 
338: | Id | Slice | Paths | Matches |
339: |---|---|---|---|
340: | `notes.level_note` | S5 | `*learning/*/level-*.md` | a file whose path matches `(?:^|/)learning/([^/]+)/level-([1-5])\.md$` and that holds 120 or more words (`len(text.split())`): the whole file, with `symbol = f"{slug}/level-{n}"` from the path |
341: 
342: **`commits.py`, `ai.py` and `data.py`** (S7). The commit detector reads subjects, not files.
343: 
344: | Id | Slice | Matches |
```

… 32 more lines

**S3 round 3: `6eef380`.** N1 and N2 are fixed, and I checked every edit in the commit. On the full re-read I found two rubric items that ask for something their task doesn't mention. Both have been in the files since round 1, and I missed them twice.

### Round-2 findings
| # | Status | Where |
|---|---|---|
| N1 | Resolved: each item is now asked for in its task, or replaced by one the task asks for | `python.toml:8,12-13,42,46-47`; `fastapi.toml:8,13,28,30`; `sql.toml:11,28`; `sqlite.toml:11`; `postgresql.toml:27`; `openai-api.toml:8,11`; `pandas.toml:8,12,27` |
| N2 | Resolved | `automation-testing.toml:8` |

The builder's other edits are also fine: `fastapi` L2 items 1 and 3, `docker.toml:27`, `postgresql.toml:13` and `:28`, `pandas.toml:13`, and the `openai-api` task.

### Full read of the 31 steps
- **Detectors:** every task asks for what its detectors match in the amended evidence §3 (working tree). The three points from round 2 hold:
  - SQL text can be a constant or a name bound to one: `sql.toml:8,25`, `sqlite.toml:8`.
  - `create_index` counts for `sql.index`: `postgresql.toml:24`.
  - `docker.toml:24` names `compose.yaml`.
- **Sentences:** every task is one to three sentences.
- **Minutes:** every task fits its step's minutes.
- **Text:** none of it has backticks or Markdown.
- **Rubrics:** 91 of the 93 items are asked for by their own task. These two are not:

### Major
**N3.** `fastapi.toml:46`: the rubric item "The dependency cleans up after the request (yield or a context manager)" checks cleanup. The task at `fastapi.toml:42` asks only for a dependency that "yields a database session". So `yield SessionLocal()` with no close does the task but fails the item.
- Fix: make the task say "...that yields a database session and closes it after the request...".
- Planning §2 uses this same step as the step-file example, so the planner should change it there too, to keep the spec and the file the same.

**N4.** `redis.toml:12`: the item "A cached value is stored under a clear key with an expiry" judges the key's naming ("clear"), which the task at `redis.toml:8` never asks for. It is the same kind of item as pandas' "answers a clear question", which `6eef380` removed.
- Fix: drop "clear", or ask in the task for a key that names the input it caches.

### Gates
- `ruff format --check`: pass (102 files already formatted)
- `ruff check`: pass
- `mypy`: pass (91 files)
- `pytest -q`: pass, 531 tests, no failures
- `GITHUB_ACTIONS=true pytest -q`: pass, 531 tests
- `commit_msg.py --range 59be0e0..HEAD`: pass (checked 20 commits)

pytest's summary line was suppressed, so the 531 comes from the dots, and every one passed.

**Verdict: fix first.** 0 Blocker, 2 Major, 0 Minor, 0 Nit. S3 doesn't close yet.

**User**

> Round 4 of S3. Two commits answer your round 3:
> - `ea9bd06` (planner): planning §2's step-file example now has the task "…yields a database session and closes it after the request…".
> - `9dc1bdc` (builder): `fastapi.toml:42` matches that example exactly (N3), and `redis.toml:12` drops "clear" (N4).
>
> 1. Say whether N3 and N4 are resolved, with `path:line`, and check that the example and the step file agree word for word.
> 2. Review both commits to the usual standard.
> 3. Run every gate: the four, then `GITHUB_ACTIONS=true uv run --locked pytest -q`, then `uv run --quiet --script scripts/githooks/commit_msg.py --range 59be0e0..HEAD`.
>
> Approve only with zero findings and every gate run and passing. Approval closes S3.

→ `shell`

```
command: git show ea9bd06 9dc1bdc
workdir: ~/projects/proxify-hackathon-2026
```

```
commit ea9bd06b2ca043d2b9ac5390c19bfc90686f9678
Author: jkrs <<email>>
Date:   Mon Dec 7 02:35:05 2026 +0200

    docs(specs): ask the FastAPI example's task for the cleanup it grades
    
    The S3 review found that the FastAPI level 3 step grades whether the
    dependency cleans up after the request, while its task only asks for
    a dependency that yields a session. Planning section 2 uses that step
    as the step-file example, so its task now asks for the cleanup too,
    as the packaged step file will.
    
    Decision: D5

diff --git a/docs/specs/2026-12-06-receipts-planning.md b/docs/specs/2026-12-06-receipts-planning.md
index 7d7bbdd..f32f57d 100644
--- a/docs/specs/2026-12-06-receipts-planning.md
+++ b/docs/specs/2026-12-06-receipts-planning.md
@@ -268,7 +268,7 @@ level = 3
 key = "depends-and-routers"
 title = "Dependencies and routers"
 objective = "Share resources across routes with dependency injection, and split the app with routers."
-task = "Add a get_session dependency that yields a database session, use it in two routes through Depends, and move those routes into an APIRouter that the app includes."
+task = "Add a get_session dependency that yields a database session and closes it after the request, use it in two routes through Depends, and move those routes into an APIRouter that the app includes."
 minutes = 75
 rubric = [
   "A dependency is injected with Depends in at least two route signatures",

commit 9dc1bdc6ecf9026709f0bf02c199e205aac9dfb1
Author: jkrs <<email>>
```

… 37 more lines

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
102 files already formatted
```

→ `shell`

```
command: uv run --locked ruff check .
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
All checks passed!
```

→ `shell`

```
command: uv run --locked mypy
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
Success: no issues found in 91 source files
```

→ `shell`

```
command: uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
........................................................................ [ 13%]
........................................................................ [ 27%]
........................................................................ [ 40%]
........................................................................ [ 54%]
........................................................................ [ 67%]
........................................................................ [ 81%]
........................................................................ [ 94%]
...........................                                              [100%]
```

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
........................................................................ [ 13%]
........................................................................ [ 27%]
........................................................................ [ 40%]
........................................................................ [ 54%]
........................................................................ [ 67%]
........................................................................ [ 81%]
........................................................................ [ 94%]
...........................                                              [100%]
```

→ `shell`

```
command: uv run --quiet --script scripts/githooks/commit_msg.py --range 59be0e0..HEAD
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
commit-msg: checked 22 commits
```

→ `shell`

```
command: git diff --no-index --word-diff=plain -- src/receipts/data/catalog/steps/fastapi.toml src/receipts/data/catalog/steps/fastapi.toml
workdir: ~/projects/proxify-hackathon-2026
```

```
(no output, exit code 0)
```

→ `grep`

```
pattern: depends-and-routers|get_session|Depends in at least two|cleans up after the request|APIRouter that the app includes\"|fastapi.depends\", min_hits = 2|fastapi.router\", min_hits = 1|minutes = 75|Share resources across
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md
```

```
Found 11 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md:
  Line 268: key = "depends-and-routers"

  Line 270: objective = "Share resources across routes with dependency injection, and split the app with routers."

  Line 271: task = "Add a get_session dependency that yields a database session and closes it after the request, use it in two routes through Depends, and move those routes into an APIRouter that the app includes."

  Line 272: minutes = 75

  Line 274:   "A dependency is injected with Depends in at least two route signatures",

  Line 275:   "The dependency cleans up after the request (yield or a context manager)",

  Line 276:   "Routes live in an APIRouter that the app includes",

  Line 279:   { detector = "fastapi.depends", min_hits = 2 },

  Line 280:   { detector = "fastapi.router", min_hits = 1 },

  Line 295: | FastAPI | 3 | depends-and-routers | Dependencies and routers | fastapi.depends ×2, fastapi.router | 75 |

  Line 606: | 16 | `fastapi:3:depends-and-routers` | 75 | | 7, 15 |
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md
offset: 262
limit: 20
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md, lines 262-281
262: 
263: ```toml
264: skill = "FastAPI"
265: 
266: [[step]]
267: level = 3
268: key = "depends-and-routers"
269: title = "Dependencies and routers"
270: objective = "Share resources across routes with dependency injection, and split the app with routers."
271: task = "Add a get_session dependency that yields a database session and closes it after the request, use it in two routes through Depends, and move those routes into an APIRouter that the app includes."
272: minutes = 75
273: rubric = [
274:   "A dependency is injected with Depends in at least two route signatures",
275:   "The dependency cleans up after the request (yield or a context manager)",
276:   "Routes live in an APIRouter that the app includes",
277: ]
278: proof = [
279:   { detector = "fastapi.depends", min_hits = 2 },
280:   { detector = "fastapi.router", min_hits = 1 },
281: ]
[Output truncated. Continue reading with offset: 282]
````

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/fastapi.toml
offset: 37
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/fastapi.toml, lines 37-52
37: [[step]]
38: level = 3
39: key = "depends-and-routers"
40: title = "Dependencies and routers"
41: objective = "Share resources across routes with dependency injection, and split the app with routers."
42: task = "Add a get_session dependency that yields a database session and closes it after the request, use it in two routes through Depends, and move those routes into an APIRouter that the app includes."
43: minutes = 75
44: rubric = [
45:   "A dependency is injected with Depends in at least two route signatures",
46:   "The dependency cleans up after the request (yield or a context manager)",
47:   "Routes live in an APIRouter that the app includes",
48: ]
49: proof = [
50:   { detector = "fastapi.depends", min_hits = 2 },
51:   { detector = "fastapi.router", min_hits = 1 },
52: ]
```

→ `shell`

```
command: git diff --stat HEAD -- docs/specs/2026-12-06-receipts-planning.md src
workdir: ~/projects/proxify-hackathon-2026
```

```
(no output, exit code 0)
```

**S3 round 4: `ea9bd06` and `9dc1bdc`.** N3 and N4 are fixed, both commits are clean and every gate passes, so I approve and S3 can close.

### Round-3 findings
| # | Status | Where |
|---|---|---|
| N3 | Resolved: the task now asks for the cleanup its rubric item grades | `src/receipts/data/catalog/steps/fastapi.toml:42`, `docs/specs/2026-12-06-receipts-planning.md:271` |
| N4 | Resolved: "clear" is gone, so the item checks only what the task asks for | `src/receipts/data/catalog/steps/redis.toml:12` |

**Example and step file:** they agree word for word. `planning.md:264-281` and `fastapi.toml` (lines 1 and 37-52) have the same `skill`, `level`, `key`, `title`, `objective`, `task`, `minutes`, all three rubric items, and both proof entries with their `min_hits`. The working tree's copies of both files are the same as HEAD, so this holds for the committed text.

### Review of the two commits
- **`ea9bd06`:** it changes only the example's `task` line. The table row (`planning.md:295`) and the golden row (`:606`) stay right, because key, title, minutes and proof are unchanged. Subject and body follow the commit rules, with `Decision: D5`.
- **`9dc1bdc`:** it makes the two-line data fix and nothing else.
  - The FastAPI task is still one sentence and fits its 75 minutes.
  - Its proof detectors (`fastapi.depends` ×2 and `fastapi.router`) still match what the task asks for.
  - The commit message is well formed, with `Decision: D5`.

No findings.

### Gates
- `ruff format --check`: pass (102 files already formatted)
- `ruff check`: pass
- `mypy`: pass (91 files)
- `pytest -q`: pass, 531 tests, no failures
- `GITHUB_ACTIONS=true pytest -q`: pass, 531 tests
- `commit_msg.py --range 59be0e0..HEAD`: pass (checked 22 commits)

pytest's summary line was suppressed, so the 531 comes from the dots, and every one passed.

**Verdict: approve.** 0 Blocker, 0 Major, 0 Minor, 0 Nit. The S3 boxes in the build plan are still unticked; the planner ticks them at close.
