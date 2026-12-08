# Review slice S2

reviewer · anthropic/claude-opus-5-5 · 2026-12-06 20:42 UTC · parent: 01-hackathon-go-beyond-your-stack.md

**User**

> You are a subagent spawned by another session.
> Review this commit range: 1678d65..cb7cbfc
>
> It is slice S2 of `docs/plans/2026-12-06-receipts-build.md`: the packaged skill graph, the catalog loader with its data files, and the gap. A Sonnet session built it from planning spec §1–4 and architecture spec §1–3 and §7. `1678d65` itself is the planner's spec commit and isn't under review; read it as the contract.
>
> Context the planner already has, so don't report these as findings unless something is wrong with them:
> - Plan rulings 11–14 record the implementer's small choices. Check that each is sound, not that it exists.
> - `UnknownSkill` and `UnknownGoal` carry `# noqa: N818`, because the spec fixes their names. The planner is considering renaming them to `UnknownSkillError` and `UnknownGoalError` in the spec and the code, to drop the suppression. Say whether you recommend that.
> - The implementer wrote `catalog/loader.py` in full before running its tests. For the loader tests especially, judge by what each would catch: name the break in the code that the test should notice, and say whether it would.
>
> Look hard at:
> 1. **Spec conformance**, with the section for each finding. The order `resolve` tries things in, its suggestions (mapped back to names, without duplicates), and `UnknownSkill`'s message and hint; `Catalog.goal`'s order, the stack-goal fields and `UnknownGoal`; every loader validation rule in §1–2, each with a test that fails when the rule is removed; the version hash, byte for byte against §2; the Pydantic models (`extra="forbid"`, frozen); the gap's work-queue closure (a raised prerequisite goes back on the queue), reason precedence, `required_by` only for PREREQUISITE, `removed`, warning dedup, casefold ordering, transfer selection (multipliers, the 0.6 cap, ties, levels below 3), and Maya's golden gap with the Kubernetes/GitHub Actions overrides.
> 2. **Data**: `edges.toml`, `roles.toml` and `transfer.toml` against the spec's lists and tables, entry by entry. Fact-check the 20 transfer notes the implementer wrote: users read each one, so a claim that is wrong or misleading about either technology is a finding. They must also be one sentence under 140 characters, in the spec's style. `src/receipts/data/skills.json` must be byte-identical to `/skills.json`.
> 3. **Python**: layering (`domain` imports only the standard library and `receipts.errors`), the idioms of architecture §3, naming (functions start with a verb), modules of about 200 lines or fewer, no dead or speculative code (S3's steps, `templates()`, `generic_step()` and so on must not appear), and docstrings.
> 4. **Tests**: they mirror the package, put case tables in `parametrize`, and give each behaviour a test that would fail if the behaviour broke. Check the fixtures in `tests/conftest.py` against architecture §7 and planning §4.
> 5. **Rules**: conventional subjects, the `Decision: D5` trailer on every commit, no AI attribution, no secrets or personal data, and plan boxes that match what was built ("Done when" correctly unticked).
> 6. **Gates**: run the four, and also `GITHUB_ACTIONS=true uv run --locked pytest`.
>
> Same report format and severities as before. Verdict: approve, or fix first with the counts.

→ `shell`

```
command: git log --format='%h %s%n%(trailers)' 1678d65..cb7cbfc && git diff --stat 1678d65..cb7cbfc
workdir: ~/projects/proxify-hackathon-2026
```

```
cb7cbfc docs(plan): tick S2 and log its four rulings
Decision: D5

09988d7 feat(domain): compute the gap between a profile and a goal
Decision: D5

3d59b78 feat(catalog): load the goal templates and transfer pairs
Decision: D5

7cf7bbb feat(domain): add profile, goal and catalog types with goal lookup
Decision: D5

9f50b51 feat(catalog): build the skill graph from skills.json and edges.toml
Decision: D5

9464190 feat(domain): add the skill graph with prerequisites and name lookup
Decision: D5

253a1db feat(data): package skills.json and keep it identical to the root copy
Decision: D5

 docs/plans/2026-12-06-receipts-build.md |  20 +-
 src/receipts/catalog/loader.py          | 207 +++++++++++++
 src/receipts/catalog/schema.py          |  73 +++++
 src/receipts/data/catalog/edges.toml    |  31 ++
 src/receipts/data/catalog/roles.toml    | 115 ++++++++
 src/receipts/data/catalog/transfer.toml | 143 +++++++++
 src/receipts/data/skills.json           | 502 ++++++++++++++++++++++++++++++++
 src/receipts/domain/catalog.py          |  79 +++++
 src/receipts/domain/gap.py              | 172 +++++++++++
```

… 13 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md, lines 1-560
1: ---
2: status: ready
3: date: 2026-12-06
4: prd: ../prds/receipts.prd.md
5: siblings: ./2026-12-06-receipts-architecture.md
6: ---
7: 
8: # receipts: skill graph, gap and path
9: 
10: Everything here is pure `domain/` code plus the packaged data in `catalog/`. No IO beyond reading
11: package resources, no clock (callers pass `today`).
12: 
13: ## 1. Skill graph (`domain/skills.py`, `catalog/loader.py`)
14: 
15: `skills.json` holds 100 skills, each `{id, name, parent_id}`. Some parents appear after their
16: children: Jira comes before Project Management, and Microsoft Power Platform before MS 365.
17: 
18: ```python
19: @dataclass(frozen=True, slots=True)
20: class Skill:
21:     id: int; name: str; slug: str; parent_id: int | None
22: 
23: @dataclass(frozen=True, slots=True)
24: class Prerequisite:
25:     skill_id: int; why: str          # "Python is the foundation of FastAPI" | the extra edge's `why`
26: 
27: class SkillGraph:
28:     def __init__(self, skills: Iterable[Skill], builds_on: Collection[int],
29:                  extra: Mapping[int, Sequence[Prerequisite]], aliases: Mapping[str, int]) -> None
````

… 531 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/catalog/loader.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/catalog/loader.py, lines 1-207
1: """Reads the packaged data, validates it, and builds the domain's graph and catalog."""
2: 
3: import functools
4: import hashlib
5: import tomllib
6: from collections.abc import Hashable, Iterable, Iterator, Mapping
7: from graphlib import CycleError, TopologicalSorter
8: from importlib.resources import files
9: from importlib.resources.abc import Traversable
10: 
11: from pydantic import TypeAdapter, ValidationError
12: 
13: from receipts.catalog.schema import EDGES, ROLES, SKILL_ROWS, TRANSFER
14: from receipts.domain.catalog import Analogue, Catalog, GoalTemplate
15: from receipts.domain.profile import GoalKind
16: from receipts.domain.skills import Prerequisite, Skill, SkillGraph, UnknownSkill, slug
17: from receipts.errors import ReceiptsError
18: 
19: 
20: class CatalogError(ReceiptsError):
21:     """Packaged data that breaks a rule; there is no hint, because the user can't edit it."""
22: 
23: 
24: def _read[T](file: str, adapter: TypeAdapter[T], text: str) -> T:
25:     """Parse JSON or TOML, by the file's suffix, and validate it; failures name the file."""
26:     try:
27:         if file.endswith(".json"):
28:             return adapter.validate_json(text)
29:         return adapter.validate_python(tomllib.loads(text))
```

… 178 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/catalog/schema.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/catalog/schema.py, lines 1-73
1: """The Pydantic models that validate the packaged files; private to `loader`."""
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

… 44 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/skills.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/skills.py, lines 1-99
1: """Skills, their prerequisites, and the lookup that turns user text into a skill."""
2: 
3: import difflib
4: import re
5: from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
6: from dataclasses import dataclass
7: 
8: from receipts.errors import ReceiptsError
9: 
10: _SPECIAL_SLUGS = {"C#": "csharp", "C++": "cpp", ".NET": "dotnet", ".NET Core": "dotnet-core"}
11: 
12: 
13: def slug(name: str) -> str:
14:     """Return the lowercase, hyphenated identifier of a skill name."""
15:     if (special := _SPECIAL_SLUGS.get(name)) is not None:
16:         return special
17:     return re.sub(r"[^a-z0-9]+", "-", name.lower().replace(".js", "js").replace(".", "")).strip("-")
18: 
19: 
20: @dataclass(frozen=True, slots=True)
21: class Skill:
22:     """One entry of skills.json."""
23: 
24:     id: int
25:     name: str
26:     slug: str
27:     parent_id: int | None
28: 
29: 
```

… 70 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/catalog.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/catalog.py, lines 1-79
1: """The curated overlay on the skill graph: goal templates and analogues between stacks."""
2: 
3: import difflib
4: from collections.abc import Mapping, Sequence
5: from contextlib import suppress
6: from dataclasses import dataclass
7: 
8: from receipts.domain.profile import Goal, GoalKind
9: from receipts.domain.skills import Skill, SkillGraph, UnknownSkill
10: from receipts.errors import ReceiptsError
11: 
12: _STACK_PREFIX = "stack:"
13: 
14: 
15: class UnknownGoal(ReceiptsError):  # noqa: N818 (the specs name it, and it says what was not found)
16:     """Text that names no goal, with the closest goal keys."""
17: 
18:     def __init__(self, text: str, suggestions: Sequence[str]) -> None:
19:         hint = (
20:             f"Did you mean {', '.join(suggestions)}? Run receipts goals to see them all."
21:             if suggestions
22:             else "Run receipts goals to see every goal, or use stack:<skill>."
23:         )
24:         super().__init__(f"No goal matches '{text}'.", hint)
25:         self.text = text
26:         self.suggestions = tuple(suggestions)
27: 
28: 
29: @dataclass(frozen=True, slots=True)
```

… 50 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/gap.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/gap.py, lines 1-172
1: """The gap between a profile and a goal: what to learn, to which level, and what transfers."""
2: 
3: from collections import deque
4: from collections.abc import Collection, Mapping
5: from dataclasses import dataclass
6: from enum import StrEnum, auto
7: 
8: from receipts.domain.catalog import Catalog
9: from receipts.domain.profile import Goal, Profile
10: from receipts.domain.skills import SkillGraph
11: 
12: _MAX_DISCOUNT = 0.6
13: _LEVEL_BOOST = {3: 1.0, 4: 1.15, 5: 1.3}
14: _PREREQUISITE_LEVEL = 2
15: 
16: 
17: class Reason(StrEnum):
18:     """Why a skill is in the gap."""
19: 
20:     GOAL = auto()
21:     PREREQUISITE = auto()
22:     ADDED = auto()
23: 
24: 
25: _REASON_ORDER = (Reason.GOAL, Reason.ADDED, Reason.PREREQUISITE)
26: 
27: 
28: @dataclass(frozen=True, slots=True)
29: class GapOverrides:
```

… 143 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/profile.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/profile.py, lines 1-51
1: """A learner's profile and the goal they work toward."""
2: 
3: from collections.abc import Mapping
4: from dataclasses import dataclass
5: from enum import StrEnum, auto
6: 
7: LEVEL_NAMES = {1: "Basics", 2: "Working", 3: "Practitioner", 4: "Advanced", 5: "Expert"}
8: 
9: 
10: class GoalKind(StrEnum):
11:     """Where a goal comes from."""
12: 
13:     ROLE = auto()
14:     PROJECT = auto()
15:     STACK = auto()
16: 
17: 
18: @dataclass(frozen=True, slots=True)
19: class Goal:
20:     """What to learn: a target level for each skill, in order."""
21: 
22:     kind: GoalKind
23:     key: str
24:     title: str
25:     targets: Mapping[int, int]
26: 
27: 
28: @dataclass(frozen=True, slots=True)
29: class SkillLevel:
```

… 22 more lines

→ `shell`

```
command: git diff 1678d65..cb7cbfc -- docs/plans tests/conftest.py && git show 1678d65 --stat
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/docs/plans/2026-12-06-receipts-build.md b/docs/plans/2026-12-06-receipts-build.md
index fe6c7a6..bd2c0d7 100644
--- a/docs/plans/2026-12-06-receipts-build.md
+++ b/docs/plans/2026-12-06-receipts-build.md
@@ -87,17 +87,17 @@ history is permanent. The owner turns the hooks on after review.
 
 Specs: planning §1–4; architecture §1–3 and §7.
 
-- [ ] `src/receipts/data/skills.json`, copied with `cp` from `/skills.json` and never retyped, and
+- [x] `src/receipts/data/skills.json`, copied with `cp` from `/skills.json` and never retyped, and
   the test that keeps the two byte-identical
-- [ ] `domain/skills.py` (`slug`, `Skill`, `Prerequisite`, `SkillGraph`, `UnknownSkill`) with
+- [x] `domain/skills.py` (`slug`, `Skill`, `Prerequisite`, `SkillGraph`, `UnknownSkill`) with
   tests: the slug examples, 100 unique slugs, forward references, prerequisites and their `why`,
   every `resolve` path, suggestions, and the error's message and hint
-- [ ] `data/catalog/edges.toml`, `roles.toml` and `transfer.toml` as in §2; `catalog/loader.py`
+- [x] `data/catalog/edges.toml`, `roles.toml` and `transfer.toml` as in §2; `catalog/loader.py`
   with the two builders, the two cached loaders, the version hash, and one test per `CatalogError`
   rule
-- [ ] `domain/profile.py`; `domain/catalog.py` with `GoalTemplate`, `Analogue`, `Catalog` (no
+- [x] `domain/profile.py`; `domain/catalog.py` with `GoalTemplate`, `Analogue`, `Catalog` (no
   steps yet) and `UnknownGoal`; `domain/gap.py`; the `graph`, `catalog` and `maya` fixtures
-- [ ] Tests for `Catalog.goal` (stack prefix, skill name, key, title, alias, unknown goal, unknown
+- [x] Tests for `Catalog.goal` (stack prefix, skill name, key, title, alias, unknown goal, unknown
   stack skill) and the gap: Maya's golden gap, the Kubernetes and GitHub Actions overrides, the
   removed-prerequisite warning, a prerequisite raising a goal's target, transitive prerequisites,
   and transfer selection (levels 3 to 5, the 0.6 cap, ties, levels below 3)
@@ -230,3 +230,13 @@ Choices made while building, one line each. Real decisions also go in the work l
     §1–4): the exact resolve and goal rules with their errors, the loader's builders, the full goal
     and edge data, a work-queue prerequisite closure, Maya's golden gap, and one name order
```

… 96 more lines

→ `grep`

```
pattern: ^## |schema|loader|conftest|fixture|CatalogError|graph|maya
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md
```

```
Found 17 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md:
  Line 10: ## 1. Shape

  Line 33:     loader.py              build_graph(), build_catalog(); cached load_graph(), load_catalog(); CatalogError

  Line 44:     schema.py              Citation, Verdict, Question, Grade, ExamContext, ExamOutcome

  Line 63: tests/                     mirrors src/receipts/; conftest.py holds the shared fixtures

  Line 70: ## 2. Layering

  Line 103: ## 3. Python idioms we hold to

  Line 111: - Standard library first: `graphlib.TopologicalSorter` for ordering, `tomllib` for data, `sqlite3`

  Line 113: - `functools.cache` on catalog loaders, and generators for streaming commits and hits.

  Line 119: ## 4. Settings (`settings.py`)

  Line 166: ## 5. Storage (`store/`)

  Line 263: ## 6. CLI surface (`cli/`)

  Line 295: ## 7. Tests (`tests/`)

  Line 301: - `conftest.py` provides:

  Line 311:   - From S2: `graph` and `catalog`, the packaged data, and `maya`, the persona's domain `Profile`

```

… 5 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md
offset: 10
limit: 110
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md, lines 10-119
10: ## 1. Shape
11: 
12: receipts is one Python package, installed as a CLI. It runs locally:
13: 
14: - State lives in a SQLite file under the user's data directory.
15: - Practice repos are read with the `git` binary.
16: - The only network call is the LLM.
17: 
18: ```
19: src/receipts/
20:   __init__.py              __version__, read from the installed package's metadata
21:   __main__.py              python -m receipts
22:   settings.py              Settings.from_env()
23:   errors.py                ReceiptsError(message, hint); each layer subclasses it where it raises
24:   domain/                  pure: types and rules, no IO, no clock (callers pass `today`)
25:     skills.py              Skill, SkillGraph, slug(), Prerequisite, UnknownSkill
26:     profile.py             Profile, SkillLevel, Goal, GoalKind, LEVEL_NAMES
27:     catalog.py             Catalog, GoalTemplate, Analogue, StepTemplate, Requirement, generic_step(), UnknownGoal
28:     gap.py                 GapOverrides, Transfer, GapItem, Gap, compute_gap()
29:     path.py                Step, LearningPath, plan_path()
30:     progress.py            Proof, StepState, StepProgress, Progress, progress(), path_diff(), eta()
31:     hits.py                Hit, StoredHit: what detectors find and what the store keeps
32:   catalog/                 packaged data to domain types, validated with Pydantic, cached with functools.cache
33:     loader.py              build_graph(), build_catalog(); cached load_graph(), load_catalog(); CatalogError
34:   evidence/                git to hits
35:     git.py                 GitRepo, Commit, FileChange, BlobReader, NotAGitRepo
36:     detectors/__init__.py  Detector, Match, REGISTRY, COMMIT_REGISTRY, run_file(), run_commit()
37:     detectors/python.py    AST predicates
38:     detectors/patterns.py  path and regex predicates (Dockerfile, CI, SQL files)
````

… 82 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md
offset: 295
limit: 25
```

```
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md, lines 295-319
295: ## 7. Tests (`tests/`)
296: 
297: - They mirror the package layout, use plain `assert`, and put case tables in
298:   `pytest.mark.parametrize`.
299: - `tests/` and every folder in it are packages (`__init__.py`), so test modules keep unique names
300:   for pytest and mypy.
301: - `conftest.py` provides:
302:   - `git_repo`: an empty repository on branch `main` in `tmp_path`, as a `TempRepo` with
303:     `root: Path`, `git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]` (runs
304:     in `root`, text mode, output captured) and
305:     `commit(files: Mapping[str, str], message: str) -> str` (writes the files, stages everything,
306:     commits, and returns the full sha). Through `monkeypatch`, it first removes every `GIT_*`
307:     variable from the environment, then sets `GIT_CONFIG_GLOBAL` to an empty file in `tmp_path`,
308:     `GIT_CONFIG_NOSYSTEM=1`, and the author and committer to `Test <test@example.com>`. No user
309:     config, no hook environment and no real identity reaches a test repo, and code under test that
310:     runs git inherits the same isolation.
311:   - From S2: `graph` and `catalog`, the packaged data, and `maya`, the persona's domain `Profile`
312:     (planning spec §4). From S4: `store`, a migrated `Store` in `tmp_path`.
313: - No network: `pydantic_ai.models.ALLOW_MODEL_REQUESTS = False` is set in `conftest.py`. LLM
314:   behaviour is tested with `FunctionModel`.
315: - CLI flows run through `typer.testing.CliRunner`, with `RECEIPTS_HOME` set to `tmp_path`.
316: - `tests/test_architecture.py` enforces §2. `tests/catalog/test_catalog.py` checks that every
317:   detector the catalog names exists in the registry, and that `data/skills.json` equals
318:   `/skills.json` byte for byte when the repo root is present.
319: 
[Output truncated. Continue reading with offset: 320]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/catalog/test_build_graph.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/catalog/test_build_graph.py, lines 1-152
1: import json
2: 
3: import pytest
4: 
5: from receipts.catalog.loader import CatalogError, build_graph
6: from receipts.domain.skills import Prerequisite
7: 
8: SKILLS = json.dumps(
9:     [
10:         {"id": 1, "name": "Python", "parent_id": None},
11:         {"id": 2, "name": "FastAPI", "parent_id": 1},
12:         {"id": 3, "name": "Docker", "parent_id": None},
13:         {"id": 4, "name": "Kubernetes", "parent_id": None},
14:         {"id": 5, "name": "REST API", "parent_id": None},
15:     ]
16: )
17: EDGES = """
18: builds_on = ["FastAPI"]
19: extra = [
20:   { skill = "Kubernetes", requires = "Docker", why = "Kubernetes runs containers." },
21:   { skill = "Kubernetes", requires = "Python", why = "Operators are written in Python." },
22: ]
23: 
24: [aliases]
25: k8s = "Kubernetes"
26: """
27: 
28: 
29: def skills_with(*rows: dict[str, object]) -> str:
```

… 123 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/catalog/test_build_catalog.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/catalog/test_build_catalog.py, lines 1-212
1: import pytest
2: 
3: from receipts.catalog.loader import CatalogError, build_catalog
4: from receipts.domain.catalog import Analogue, GoalTemplate
5: from receipts.domain.profile import GoalKind
6: from receipts.domain.skills import SkillGraph
7: 
8: ROLES = """
9: [[goal]]
10: key = "python-backend"
11: kind = "role"
12: title = "Python backend engineer"
13: aliases = ["python backend", "fastapi developer"]
14: 
15: [goal.targets]
16: "Python" = 3
17: "FastAPI" = 2
18: "Docker" = 1
19: 
20: [[goal]]
21: key = "rag-chatbot"
22: kind = "project"
23: title = "A RAG chatbot"
24: 
25: [goal.targets]
26: "RAG" = 3
27: """
28: TRANSFER = """
29: [[analogue]]
```

… 183 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/catalog/test_catalog.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/catalog/test_catalog.py, lines 1-207
1: import hashlib
2: import json
3: from importlib.resources import files
4: from pathlib import Path
5: 
6: import pytest
7: 
8: from receipts.catalog.loader import _hash_toml_files, load_catalog, load_graph
9: from receipts.domain.catalog import Catalog
10: from receipts.domain.profile import GoalKind
11: from receipts.domain.skills import SkillGraph
12: 
13: REPO_ROOT = Path(__file__).parents[2]
14: DATA = files("receipts") / "data"
15: 
16: 
17: def test_packaged_skills_json_is_byte_identical_to_the_root_copy() -> None:
18:     root_copy = REPO_ROOT / "skills.json"
19:     if not root_copy.exists():
20:         pytest.skip("the repository root is not present")
21: 
22:     assert (DATA / "skills.json").read_bytes() == root_copy.read_bytes()
23: 
24: 
25: def test_the_packaged_graph_holds_every_skill_in_skills_json_order(graph: SkillGraph) -> None:
26:     names = [row["name"] for row in json.loads((DATA / "skills.json").read_text("utf-8"))]
27: 
28:     assert [skill.name for skill in graph] == names
29:     assert len(names) == 100
```

… 178 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_skills.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/test_skills.py, lines 1-185
1: import json
2: from importlib.resources import files
3: 
4: import pytest
5: 
6: from receipts.domain.skills import Prerequisite, Skill, SkillGraph, UnknownSkill, slug
7: from receipts.errors import ReceiptsError
8: 
9: # Parents come after their children, as Jira and Project Management do in skills.json.
10: SKILLS = (
11:     Skill(id=2, name="FastAPI", slug="fastapi", parent_id=1),
12:     Skill(id=1, name="Python", slug="python", parent_id=None),
13:     Skill(id=3, name="REST API", slug="rest-api", parent_id=4),
14:     Skill(id=4, name="API", slug="api", parent_id=None),
15:     Skill(id=5, name="Node.js", slug="nodejs", parent_id=None),
16:     Skill(id=6, name="Docker", slug="docker", parent_id=None),
17: )
18: EXTRA = {2: (Prerequisite(skill_id=6, why="FastAPI apps ship in containers."),)}
19: 
20: 
21: @pytest.fixture
22: def small_graph() -> SkillGraph:
23:     return SkillGraph(
24:         SKILLS,
25:         builds_on={2},
26:         extra=EXTRA,
27:         aliases={"fast": 2, "node": 5},
28:     )
29: 
```

… 156 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_catalog.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/test_catalog.py, lines 1-150
1: import pytest
2: 
3: from receipts.domain.catalog import Catalog, GoalTemplate, UnknownGoal
4: from receipts.domain.profile import Goal, GoalKind
5: from receipts.domain.skills import SkillGraph, UnknownSkill
6: from receipts.errors import ReceiptsError
7: 
8: 
9: @pytest.fixture
10: def small_catalog(graph: SkillGraph) -> Catalog:
11:     def ids(*names: str) -> dict[str, int]:
12:         return {name: graph.resolve(name).id for name in names}
13: 
14:     backend = ids("Python", "FastAPI", "Docker")
15:     chatbot = ids("Python", "RAG")
16:     return Catalog(
17:         version="test",
18:         goals=(
19:             GoalTemplate(
20:                 "python-backend",
21:                 GoalKind.ROLE,
22:                 "Python backend engineer",
23:                 ("python backend", "fastapi developer"),
24:                 {backend["Python"]: 3, backend["FastAPI"]: 3, backend["Docker"]: 2},
25:             ),
26:             GoalTemplate(
27:                 "rag-chatbot",
28:                 GoalKind.PROJECT,
29:                 "A RAG chatbot over your docs",
```

… 121 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_gap.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/test_gap.py, lines 1-391
1: from dataclasses import replace
2: 
3: import pytest
4: 
5: from receipts.domain.catalog import Analogue, Catalog
6: from receipts.domain.gap import Gap, GapOverrides, Reason, Transfer, compute_gap
7: from receipts.domain.profile import Goal, GoalKind, Profile, SkillLevel
8: from receipts.domain.skills import SkillGraph
9: 
10: NO_OVERRIDES = GapOverrides(added={}, removed=frozenset())
11: 
12: type Row = tuple[str, int, int, str]
13: 
14: 
15: def rows(gap: Gap, graph: SkillGraph) -> list[Row]:
16:     return [(graph[i.skill_id].name, i.current, i.target, i.reason.value) for i in gap.items]
17: 
18: 
19: def names(graph: SkillGraph, skill_ids: tuple[int, ...]) -> list[str]:
20:     return [graph[skill_id].name for skill_id in skill_ids]
21: 
22: 
23: def make_goal(graph: SkillGraph, targets: dict[str, int]) -> Goal:
24:     ids = {graph.resolve(name).id: level for name, level in targets.items()}
25:     return Goal(GoalKind.PROJECT, "demo", "Demo", ids)
26: 
27: 
28: def make_profile(graph: SkillGraph, levels: dict[str, int] | None = None) -> Profile:
29:     skills = {
```

… 362 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_profile.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/test_profile.py, lines 1-23
1: from receipts.domain.profile import LEVEL_NAMES, Goal, GoalKind, Profile, SkillLevel
2: 
3: 
4: def test_goal_kinds_are_the_lowercase_member_names() -> None:
5:     assert [kind.value for kind in GoalKind] == ["role", "project", "stack"]
6: 
7: 
8: def test_level_names_run_from_basics_to_expert() -> None:
9:     assert LEVEL_NAMES == {1: "Basics", 2: "Working", 3: "Practitioner", 4: "Advanced", 5: "Expert"}
10: 
11: 
12: def test_level_is_zero_for_a_skill_the_profile_lacks() -> None:
13:     profile = Profile(
14:         id=1,
15:         handle="maya",
16:         experience_years=5,
17:         daily_minutes=20,
18:         skills={7: SkillLevel(skill_id=7, level=4, years=5)},
19:         goal=Goal(GoalKind.STACK, "stack:python", "New stack: Python", {75: 3}),
20:     )
21: 
22:     assert profile.level(7) == 4
23:     assert profile.level(8) == 0
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/edges.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/edges.toml, lines 1-31
1: builds_on = ["PostgreSQL", "MySQL", "SQLite", "Oracle", "MSSQL", "TypeScript", "Node.js", "React.js",
2:   "Vue.js", "React Native", "jQuery", "Jest", "Cypress", "Angular", "Next.js", "Express.js", "Nest.js",
3:   "FastAPI", "Django", "Pandas", "NumPy", "Flask", "LangChain", "AWS S3", "AWS Lambda", "Azure DevOps",
4:   "Spring Boot", "Laravel", "WordPress", "Bootstrap", "Tailwind", "Flutter"]
5: 
6: extra = [                      # prerequisites the graph does not encode
7:   { skill = "Next.js", requires = "React.js", why = "Next.js is a React framework." },
8:   { skill = "React Native", requires = "React.js", why = "React Native builds apps from React components and hooks." },
9:   { skill = "Nest.js", requires = "TypeScript", why = "Nest.js is written in and for TypeScript." },
10:   { skill = "Kubernetes", requires = "Docker", why = "Kubernetes runs and schedules containers." },
11:   { skill = "GitHub Actions", requires = "Git", why = "GitHub Actions workflows run on git pushes and pull requests." },
12:   { skill = "GitLab", requires = "Git", why = "GitLab hosts git repositories and runs CI on them." },
13:   { skill = "Azure DevOps", requires = "Git", why = "Azure DevOps keeps its repos and pipelines in git." },
14:   { skill = "RAG", requires = "AI Engineering", why = "RAG feeds retrieved context into LLM calls." },
15: ]
16: 
17: [aliases]                      # lowercase key → skill name
18: pytest = "Automation Testing"
19: postgres = "PostgreSQL"
20: js = "JavaScript"
21: ts = "TypeScript"
22: node = "Node.js"
23: react = "React.js"
24: vue = "Vue.js"
25: next = "Next.js"
26: express = "Express.js"
27: nest = "Nest.js"
28: go = "Golang"
29: k8s = "Kubernetes"
```

… 2 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/transfer.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/transfer.toml, lines 1-143
1: [[analogue]]
2: from = "Express.js"
3: to = "FastAPI"
4: discount = 0.35
5: note = "Routing and middleware map directly; FastAPI adds type-driven validation and dependency injection."
6: 
7: [[analogue]]
8: from = "Express.js"
9: to = "Flask"
10: discount = 0.40
11: note = "Routes, request handling and middleware ideas carry over; Flask adds decorators, blueprints and WSGI tooling."
12: 
13: [[analogue]]
14: from = "Express.js"
15: to = "Nest.js"
16: discount = 0.35
17: note = "Routing, middleware and Node tooling carry over; Nest.js adds decorators, modules and built-in dependency injection."
18: 
19: [[analogue]]
20: from = "Jest"
21: to = "Automation Testing"
22: discount = 0.40
23: note = "Test structure, assertions and mocks carry over; pytest adds fixtures, parametrize and plain assert statements."
24: 
25: [[analogue]]
26: from = "TypeScript"
27: to = "Python"
28: discount = 0.25
29: note = "Typed code, modules and async/await carry over; Python adds indentation-based blocks, duck typing and its own tooling."
```

… 114 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/roles.toml
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/roles.toml, lines 1-115
1: [[goal]]
2: key = "python-backend"
3: kind = "role"
4: title = "Python backend engineer"
5: aliases = ["python backend", "backend python", "fastapi developer"]
6: 
7: [goal.targets]
8: "Python" = 3
9: "FastAPI" = 3
10: "REST API" = 3
11: "SQL" = 2
12: "PostgreSQL" = 2
13: "Automation Testing" = 2
14: "Docker" = 2
15: "Git" = 2
16: "GitHub Actions" = 1
17: "JWT" = 1
18: "Redis" = 1
19: 
20: [[goal]]
21: key = "ai-engineer-python"
22: kind = "role"
23: title = "AI engineer (Python)"
24: aliases = ["ai engineer", "llm engineer", "python ai engineer"]
25: 
26: [goal.targets]
27: "Python" = 3
28: "AI Engineering" = 3
29: "OpenAI API" = 2
```

… 86 more lines

→ `grep`

```
pattern: "name": "(JavaScript|Node.js|Express.js|Next.js|React.js|Java|JWT|jQuery)"
path: ~/projects/proxify-hackathon-2026/src/receipts/data/skills.json
```

```
Found 8 matches
~/projects/proxify-hackathon-2026/src/receipts/data/skills.json:
  Line 9:     "name": "JavaScript",

  Line 29:     "name": "Node.js",

  Line 59:     "name": "React.js",

  Line 74:     "name": "Java",

  Line 84:     "name": "Next.js",

  Line 254:     "name": "Express.js",

  Line 334:     "name": "jQuery",

  Line 454:     "name": "JWT",
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/skills.json
offset: 1
limit: 90
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/skills.json, lines 1-90
1: [
2:   {
3:     "id": 92,
4:     "name": "SQL",
5:     "parent_id": null
6:   },
7:   {
8:     "id": 7,
9:     "name": "JavaScript",
10:     "parent_id": null
11:   },
12:   {
13:     "id": 75,
14:     "name": "Python",
15:     "parent_id": null
16:   },
17:   {
18:     "id": 14,
19:     "name": "PostgreSQL",
20:     "parent_id": 92
21:   },
22:   {
23:     "id": 26,
24:     "name": "TypeScript",
25:     "parent_id": 7
26:   },
27:   {
28:     "id": 33,
29:     "name": "Node.js",
```

… 62 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/data/skills.json
offset: 250
limit: 10
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/data/skills.json, lines 250-259
250:     "parent_id": 78
251:   },
252:   {
253:     "id": 49,
254:     "name": "Express.js",
255:     "parent_id": 33
256:   },
257:   {
258:     "id": 221,
259:     "name": "API",
[Output truncated. Continue reading with offset: 260]
```

→ `shell`

```
command: git status --short; git rev-parse HEAD; uv run --locked ruff format --check .; echo "rc=$?"; uv run --locked ruff check .; echo "rc=$?"; uv run --locked mypy; echo "rc=$?"
workdir: ~/projects/proxify-hackathon-2026
```

```
error: Permission denied: shell
```

→ `shell`

```
command: git rev-parse HEAD
workdir: ~/projects/proxify-hackathon-2026
```

```
cb7cbfc49160fb5817971f546dd3f9df054cfe37
```

→ `shell`

```
command: git status --short
workdir: ~/projects/proxify-hackathon-2026
```

```
(no output, exit code 0)
```

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
```

```
56 files already formatted
```

→ `shell`

```
command: uv run --locked ruff check .
workdir: ~/projects/proxify-hackathon-2026
```

```
All checks passed!
```

→ `shell`

```
command: uv run --locked mypy
workdir: ~/projects/proxify-hackathon-2026
```

```
Success: no issues found in 45 source files
```

→ `shell`

```
command: uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
```

```
........................................................................ [ 20%]
........................................................................ [ 41%]
........................................................................ [ 62%]
........................................................................ [ 82%]
...........................................................              [100%]
```

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest
workdir: ~/projects/proxify-hackathon-2026
```

```
error: Permission denied: shell
```

→ `shell`

```
command: env GITHUB_ACTIONS=true uv run --locked pytest
workdir: ~/projects/proxify-hackathon-2026
```

```
error: Permission denied: shell
```

→ `grep`

```
pattern: GITHUB_ACTIONS|skip
path: ~/projects/proxify-hackathon-2026
include: *.{py,toml,yml,md}
```

```
Found 26 matches
~/projects/proxify-hackathon-2026/.opencode/agents/reviewer.md:
  Line 103: majors. Stay under 60 lines and skip praise.


~/projects/proxify-hackathon-2026/tests/githooks/test_pre_push.py:
  Line 70: def test_every_ref_is_checked_and_blank_lines_are_skipped(repo: TempRepo) -> None:


~/projects/proxify-hackathon-2026/tests/githooks/test_hooks.py:
  Line 25:         pytest.skip("not a git checkout (an sdist or an exported tree), so there is no index")

  Line 40:         pytest.skip("uv is not on PATH, and the shims run through uv")


~/projects/proxify-hackathon-2026/docs/conventions.md:
  Line 60:   when `GITHUB_ACTIONS`, `FORCE_COLOR` or `PY_COLORS` is set, so raw output differs in CI. To see

  Line 61:   the suite as CI does, run `GITHUB_ACTIONS=true uv run pytest`.


~/projects/proxify-hackathon-2026/tests/githooks/test_commit_msg_main.py:
  Line 142: def test_range_mode_skips_merge_commits(


~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md:
  Line 104: - [ ] Done when the four gates pass, also under `GITHUB_ACTIONS=true`, the review approves, and CI

  Line 116:   reopens a step, skipped counts as done, carried steps

```

… 45 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md
offset: 84
limit: 24
```

```
Read file ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md, lines 84-107
84: history is permanent. The owner turns the hooks on after review.
85: 
86: ### S2 Graph, catalog, gap (day 4 morning, about 2.5 h). `Decision: D5`
87: 
88: Specs: planning §1–4; architecture §1–3 and §7.
89: 
90: - [x] `src/receipts/data/skills.json`, copied with `cp` from `/skills.json` and never retyped, and
91:   the test that keeps the two byte-identical
92: - [x] `domain/skills.py` (`slug`, `Skill`, `Prerequisite`, `SkillGraph`, `UnknownSkill`) with
93:   tests: the slug examples, 100 unique slugs, forward references, prerequisites and their `why`,
94:   every `resolve` path, suggestions, and the error's message and hint
95: - [x] `data/catalog/edges.toml`, `roles.toml` and `transfer.toml` as in §2; `catalog/loader.py`
96:   with the two builders, the two cached loaders, the version hash, and one test per `CatalogError`
97:   rule
98: - [x] `domain/profile.py`; `domain/catalog.py` with `GoalTemplate`, `Analogue`, `Catalog` (no
99:   steps yet) and `UnknownGoal`; `domain/gap.py`; the `graph`, `catalog` and `maya` fixtures
100: - [x] Tests for `Catalog.goal` (stack prefix, skill name, key, title, alias, unknown goal, unknown
101:   stack skill) and the gap: Maya's golden gap, the Kubernetes and GitHub Actions overrides, the
102:   removed-prerequisite warning, a prerequisite raising a goal's target, transitive prerequisites,
103:   and transfer selection (levels 3 to 5, the 0.6 cap, ties, levels below 3)
104: - [ ] Done when the four gates pass, also under `GITHUB_ACTIONS=true`, the review approves, and CI
105:   is green after the owner pushes
106: 
107: ### S3 Path and progress (day 4 midday, about 2.5 h). `Decision: D2`, `Decision: D5`
[Output truncated. Continue reading with offset: 108]
```

→ `shell`

```
command: git hash-object skills.json src/receipts/data/skills.json
workdir: ~/projects/proxify-hackathon-2026
```

```
error: Permission denied: shell
```

→ `shell`

```
command: git log --format='%h %an <%ae>%n%b---' 1678d65..cb7cbfc
workdir: ~/projects/proxify-hackathon-2026
```

```
cb7cbfc jkrs <<email>>
Done-when stays open until the review and CI.

Decision: D5
---
09988d7 jkrs <<email>>
compute_gap applies the learner's added and removed skills, closes the
targets over prerequisites with a work queue, and lists every target
above the profile's level, picking the best transfer from a skill known
at level 3 or more. Items sort by reason, target and name. A removed
prerequisite stays out with a warning. Tests pin Maya's golden gap and
the Kubernetes and GitHub Actions overrides.

Decision: D5
---
3d59b78 jkrs <<email>>
roles.toml holds the seven v1 goals and transfer.toml the 24 analogues
between stacks, each with a one-sentence note. build_catalog validates
both against the graph and raises CatalogError naming the file and
entry at fault. load_catalog caches the packaged catalog, versioned by
a hash of every TOML file. The Pydantic models sit in schema.py to keep
loader.py short, and the catalog fixture exposes the result.

Decision: D5
---
7cf7bbb jkrs <<email>>
Catalog.goal turns text into a goal: a stack: prefix or a skill name
gives a stack goal, and otherwise a template matches by key, title or
alias. Text that matches neither raises UnknownGoal with up to three
close goal keys. The templates and analogues are loaded in the next
```

… 28 more lines

→ `grep`

```
pattern: ^## D5|^### D5|D5
path: ~/projects/proxify-hackathon-2026/.worklog/README.md
```

```
Found 1 matches
~/projects/proxify-hackathon-2026/.worklog/README.md:
  Line 77: ### D5. Keep skills.json unchanged and curate an overlay
```

**S2 review: `1678d65..cb7cbfc`, slice S2 (graph, catalog, gap)**

**Blockers:** none.

**Major**
1. `tests/domain/test_gap.py:246`: no test catches a missing re-queue of a raised target (planning §4.2). In this test, Node.js raises JavaScript to 2 anyway, so the test passes even if a raised React.js is never re-queued. The warning-dedup test at :177 has the same blind spot. Fix: test goal `{Node.js: 1, Express.js: 3}` and expect `Express.js 3 goal, Node.js 2 goal, JavaScript 2 prerequisite`. Without the re-queue, JavaScript stays at 1.
2. `src/receipts/domain/gap.py:105-116`: the casefold order of items, `covered`, `removed` and `required_by` is untested (§1: "wherever this spec orders by name"). Every name pair in the gap tests sorts the same with or without casefold. Only the transfer tie (:371) checks it. Fix: test goal `{JWT: 1, Java: 1}` and expect `Java, JWT`, with one case each for `covered` and `required_by`.

**Minor**
3. `src/receipts/catalog/schema.py:1` (ruling 11): putting the models in a separate module to keep `loader.py` short is sound. But planning §2 says the models "stay inside `catalog/loader.py`", private, and architecture §1 lists only `loader.py`. Fix: amend both specs, or rename the module `_schema.py` so it reads as private. `loader.py` is still 207 lines.
4. `src/receipts/catalog/loader.py:159`: the repeated-pair check is an O(n²) `any()`, which duplicates `_require_unique` (:42). Fix: call `_require_unique("transfer.toml", "pair", …)` or keep a set of `(from, to)`.
5. Transfer notes that are wrong or misleading:
   - `transfer.toml:83` (Vue → React): Vue enforces one-way prop flow too and has optional JSX. Suggested: "…React adds JSX, hooks and immutable state updates."
   - `:89` (Angular → React): React has no templates, so "templates carry over" is wrong, and "React is a library…" breaks the spec's "what is new" form.
   - `:53` (SQLite → PostgreSQL): SQLite allows concurrent connections. What Postgres adds is concurrent writers (MVCC).
   - `:59` (Flask → FastAPI): Flask has had async views since 2.0. Name native ASGI and automatic OpenAPI docs instead.
   - `:137` (Cypress → Playwright): Cypress runs Chrome, Edge and Firefox. Name WebKit, several tabs and origins, and free built-in parallelism.
6. `src/receipts/domain/gap.py:74`: the sort-key function `by_name` doesn't start with a verb (conventions). Fix: `sort_name`.
7. `src/receipts/catalog/schema.py:64`: the model `Transfer` shares its name with `domain.gap.Transfer`. Fix: `TransferFile`.
8. `tests/catalog/test_build_graph.py`, `tests/catalog/test_build_catalog.py`: the tests don't mirror the package (architecture §7). Both test `catalog/loader.py`. Fix: merge them into `tests/catalog/test_loader.py`, or split by builder under that stem.
9. `tests/catalog/test_catalog.py:200`: the test wouldn't catch a walk that sorts each folder separately instead of sorting full POSIX paths (§2). Fix: add `steps-old.toml` beside `steps/`. Byte order puts `steps-old.toml` first; a per-folder walk puts `steps/…` first.

**Nit**
10. `src/receipts/domain/catalog.py:66` (ruling 14): passing the unstripped tail gives `No skill matches ' Pyhton'.` for `stack: Pyhton`, with a leading space. Strip the tail, or accept the quirk.
11. `src/receipts/domain/skills.py:94-97`: one `or` chain, then a separate alias `if` with `is not None`. Use one style.
12. `src/receipts/catalog/loader.py:24`: `_read` picks its parser from the suffix of a label string. Pass the parser in, or use two small functions.
13. `transfer.toml:113` (GitHub Actions has jobs with `needs`, not stages) and `:65` ("FastAPI is lighter" breaks the "adds" form).

**Loader tests, judged by the break each would catch:** each validation rule in §1 and §2 has a case that fails when the rule is deleted. That includes the id, name and slug uniqueness checks, which give distinct messages, so deleting the name check surfaces as a slug error and still fails the test. It also includes the self-loop cycle and the alias that equals a slug or a casefolded name. The hash is byte-exact to §2, checked by a separate reimplementation. Not tested: a `ValidationError` with several fields at fault (nit).

**Rulings 12–13:** both sound. On the noqa question, I recommend the rename to `UnknownSkillError` and `UnknownGoalError`. It follows PEP 8's `Error` suffix, drops both suppressions, and matches `CatalogError`. Do it in one commit across the spec and the code, and rename `NotAGitRepo` (architecture §1) to `NotAGitRepoError` at the same time.

**Data:** `edges.toml`, `roles.toml` and the 24 pairs with their discounts match §2 entry by entry. The four specified notes are verbatim. The byte-identity test for `skills.json` ran and passed; it wasn't skipped. The layering is clean: `domain` imports only the standard library and `receipts.errors`. Nothing from S3 leaked in.

**Rules:** all 7 commits have conventional subjects and a `Decision: D5` trailer, and D5 is logged. No AI attribution, and the author email is a GitHub noreply address. The plan's boxes match what was built, and "Done when" is correctly left unticked.

**Gates**
- `ruff format --check`: pass (56 files).
- `ruff check`: pass.
- `mypy`: pass (45 files).
- `pytest -q`: pass, no failures.
- `GITHUB_ACTIONS=true uv run --locked pytest`: **not run**. The shell denied the command with the env prefix, and with `env`. S2 adds no rendered output, so the risk is low, but the plan's "Done when" requires this run.

**Verdict: fix first**: 0 blockers, 2 majors.
