# Build S9c property tests

general · anthropic/claude-sonnet-5-5 · 2026-12-08 14:58 UTC · parent: 15-continuing-a-stalled-plan-from-prior-session.md

**User**

> You are a subagent spawned by another session.
> You are the builder for slice S9c of `receipts`, a Python 3.13 CLI in `~/projects/proxify-hackathon-2026`, on branch `s9`; stay on it. Read `AGENTS.md` first and follow it exactly. It holds the hackathon's hard rules: Python only, no secrets or personal data, never rewrite history. It also holds the repo's rules: idioms, modules of 200 lines at most with tests included, and commit format with `Decision:` trailers.
>
> **The task** is the plan's S9c box (`docs/plans/2026-12-06-receipts-build.md`, "S9 Score push", ruling 52). The spec commit is `dfe26aa`; read its diff first. Then read architecture §7's **Property tests** and §8, and the planning spec's §4 (gap), §5 (path) and §6 (progress), which those properties restate.
>
> 1. **Add Hypothesis.** Run `uv add --dev hypothesis`. That updates `pyproject.toml` and `uv.lock`; commit both.
> 2. **`tests/domain/conftest.py`:** register and load one profile with `derandomize=True`, `database=None`, `deadline=None` and `max_examples=100`. Check that no `.hypothesis/` folder appears in the repository after a run.
> 3. **`tests/domain/strategies.py`:** the strategies §7 lists, over the packaged `graph` and `catalog`, built through the domain's own types (`Profile`, the catalog's goals, `GapOverrides`, `ReceiptView`). Don't use private helpers.
> 4. **The property tests,** each in `tests/domain/`: every property §7 lists, under gap, path and progress. Split them across files so each stays within 200 lines.
> 5. **A counterexample** that Hypothesis finds is a bug in the code or in the property. **Stop and report it**, with the minimal example Hypothesis prints. Never weaken a property, never filter out an input that fails, and never change `src/`.
> 6. **Show that each family catches a broken rule.** For one property each of gap, path and progress, mutate `src/` temporarily so the rule breaks, and see the property fail. Then restore the file and confirm that `git diff -- src` is empty.
>
> **Rules**
> - Write files with the write and edit tools. Run each gate as its own command and judge it by its exit code; never pipe a gate into `tail` or `head`:
>   - `uv sync --locked`
>   - `uv run --locked ruff format --check .`
>   - `uv run --locked ruff check .`
>   - `uv run --locked mypy`
>   - `uv run --locked pytest`
>   - `GITHUB_ACTIONS=true uv run --locked pytest`
>   - `uv run --locked python -m scripts.guards`
> - The full suite should stay fast. Report how long the new property tests take.
> - **Commits:** `test(domain): …`, possibly in two: the dependency with its profile, then the properties. Each ends with `Decision: D4`.
>   - Write each message to a file in `.git/` and commit with `git commit -F <file> -- <paths>`.
>   - Body lines are 72 characters or fewer.
> - After committing, run `uv run --quiet --script scripts/githooks/commit_msg.py --range dfe26aa..HEAD`.
> - Never push. Never read anything under `.git/info/`. Never run `opencode`. Leave `README.md`, `agent-logs/` and the specs alone.
>
> **Report** in under 18 lines:
> - the commits;
> - each gate's final line, and the test count;
> - how long the property tests take;
> - the three mutations and the properties that caught them;
> - any counterexample.

→ `read`

```
path: ~/projects/proxify-hackathon-2026/AGENTS.md
```

```
Read file ~/projects/proxify-hackathon-2026/AGENTS.md, lines 1-101
1: # AGENTS.md
2: 
3: ## What is this?
4: 
5: `receipts` is a Python CLI. It turns a developer's skills and a goal into a learning path, and it
6: ticks steps off from the code they commit. An LLM examiner judges that code and asks them to
7: explain it. It is our entry for the Proxify hackathon "Go beyond your stack"
8: (`docs/challenge/README.md`). **The stack is Python 3.13. Every source file is Python:** an entry
9: built in another stack is discarded. This file holds routing and rules only. How things work lives
10: in `docs/`.
11: 
12: ## Working here
13: 
14: | Command | What it does |
15: |---|---|
16: | `uv sync` | Install the runtime and dev dependencies |
17: | `uv run receipts --help` | The CLI |
18: | `uv run ruff format . && uv run ruff check --fix .` | Format and lint |
19: | `uv run mypy` | Type-check (strict) |
20: | `uv run pytest` | Tests: no network, the LLM is faked |
21: | `GITHUB_ACTIONS=true uv run pytest` | The tests as CI runs them, with the color Typer forces there |
22: | `/slice <n> [notes]` | Build slice S\<n\> of the plan on Sonnet 5.5. Start it in a new session (`.opencode/commands/slice.md`) |
23: | `/review <base>..HEAD` | Read-only review of a range by the Opus reviewer (`.opencode/agents/reviewer.md`) |
24: | `/check` | Every gate, auto-fixed where safe, then a report (`.claude/skills/check`) |
25: | `/decision <what>` | Log a decision in the work log, in the hackathon's format (`.claude/skills/decision`) |
26: | `git config core.hooksPath .githooks` | Once per clone: enables the commit-msg and pre-push guards |
27: 
28: ## Where things are
29: 
```

… 72 more lines

→ `shell`

```
command: git status --short | head -20; git branch --show-current; git show dfe26aa --stat; git show dfe26aa
workdir: ~/projects/proxify-hackathon-2026
```

```
s9
commit dfe26aa8e07bf393fb8b58ffc9186a0d1ac548e4
Author: jkrs <<email>>
Date:   Tue Dec 8 16:58:09 2026 +0200

    docs(specs): check the planning rules as properties with Hypothesis
    
    Architecture section 7 lists property tests for the gap, the path and
    the progress, each a rule of the planning spec checked on generated
    profiles, goals, overrides and receipts; section 8 adds Hypothesis as a
    dev dependency. A derandomized profile with no example database keeps
    runs identical. The plan's S9c box and ruling 52 follow, and D4 notes
    it; D5 loses a line to keep the log at 199.
    
    Decision: D4

 .worklog/README.md                             |  4 +--
 docs/plans/2026-12-06-receipts-build.md        |  6 +++++
 docs/specs/2026-12-06-receipts-architecture.md | 36 ++++++++++++++++++++++++--
 3 files changed, 42 insertions(+), 4 deletions(-)
commit dfe26aa8e07bf393fb8b58ffc9186a0d1ac548e4
Author: jkrs <<email>>
Date:   Tue Dec 8 16:58:09 2026 +0200

    docs(specs): check the planning rules as properties with Hypothesis
    
    Architecture section 7 lists property tests for the gap, the path and
    the progress, each a rule of the planning spec checked on generated
    profiles, goals, overrides and receipts; section 8 adds Hypothesis as a
    dev dependency. A derandomized profile with no example database keeps
```

… 100 more lines

→ `grep`

```
pattern: ^## [0-9]+\.|^### 
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md
```

```
Found 7 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md:
  Line 13: ## 1. Skill graph (`domain/skills.py`, `catalog/loader.py`)

  Line 66: ## 2. Catalog overlay (`data/catalog/*.toml`, loaded by `catalog/loader.py`)

  Line 374: ## 3. Profile and goal (`domain/profile.py`)

  Line 410: ## 4. Gap (`domain/gap.py`)

  Line 491: ## 5. Path (`domain/path.py`; templates and `generic_step()` in `domain/catalog.py`)

  Line 660: ## 6. Progress and change (`domain/progress.py`)

  Line 765: ## 7. Replanning (`domain/replan.py`, `service/planning.py`)
```

→ `glob`

```
pattern: **/*.py
path: ~/projects/proxify-hackathon-2026/src/receipts/domain
```

```
~/projects/proxify-hackathon-2026/src/receipts/domain/exams.py
~/projects/proxify-hackathon-2026/src/receipts/domain/progress.py
~/projects/proxify-hackathon-2026/src/receipts/domain/__init__.py
~/projects/proxify-hackathon-2026/src/receipts/domain/profile.py
~/projects/proxify-hackathon-2026/src/receipts/domain/skills.py
~/projects/proxify-hackathon-2026/src/receipts/domain/receipts.py
~/projects/proxify-hackathon-2026/src/receipts/domain/catalog.py
~/projects/proxify-hackathon-2026/src/receipts/domain/gap.py
~/projects/proxify-hackathon-2026/src/receipts/domain/hits.py
~/projects/proxify-hackathon-2026/src/receipts/domain/path.py
~/projects/proxify-hackathon-2026/src/receipts/domain/demo.py
~/projects/proxify-hackathon-2026/src/receipts/domain/replan.py
```

→ `glob`

```
pattern: **/*.py
path: ~/projects/proxify-hackathon-2026/tests/domain
```

```
~/projects/proxify-hackathon-2026/tests/domain/test_hits.py
~/projects/proxify-hackathon-2026/tests/domain/progresses.py
~/projects/proxify-hackathon-2026/tests/domain/test_hits_links.py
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
~/projects/proxify-hackathon-2026/tests/domain/test_path_find.py
~/projects/proxify-hackathon-2026/tests/domain/test_replan_describe.py
~/projects/proxify-hackathon-2026/tests/domain/test_progress_golden.py
~/projects/proxify-hackathon-2026/tests/domain/test_profile.py
~/projects/proxify-hackathon-2026/tests/domain/test_receipts.py
~/projects/proxify-hackathon-2026/tests/domain/__init__.py
~/projects/proxify-hackathon-2026/tests/domain/replans.py
~/projects/proxify-hackathon-2026/tests/domain/test_path_describe.py
~/projects/proxify-hackathon-2026/tests/domain/test_catalog_steps.py
~/projects/proxify-hackathon-2026/tests/domain/test_gap_prerequisites.py
~/projects/proxify-hackathon-2026/tests/domain/golden_paths.py
~/projects/proxify-hackathon-2026/tests/domain/paths.py
~/projects/proxify-hackathon-2026/tests/domain/test_replan_inputs.py
```

… 4 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md
offset: 374
limit: 400
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md, lines 374-773
374: ## 3. Profile and goal (`domain/profile.py`)
375: 
376: ```python
377: LEVEL_NAMES = {1: "Basics", 2: "Working", 3: "Practitioner", 4: "Advanced", 5: "Expert"}
378: class GoalKind(StrEnum): ROLE, PROJECT, STACK     # auto(): "role", "project", "stack"
379: 
380: @dataclass(frozen=True, slots=True)
381: class Goal:
382:     kind: GoalKind; key: str; title: str; targets: Mapping[int, int]   # skill_id → level, in order
383: 
384: @dataclass(frozen=True, slots=True)
385: class SkillLevel:
386:     skill_id: int; level: int; years: float
387: 
388: @dataclass(frozen=True, slots=True)
389: class Profile:
390:     id: int; handle: str; experience_years: float; daily_minutes: int
391:     skills: Mapping[int, SkillLevel]; goal: Goal | None
392:     def level(self, skill_id: int) -> int: ...   # 0 when absent
393: ```
394: 
395: `Catalog.goal(text, graph) -> Goal` strips `text`, then resolves it in this order:
396: 
397: 1. With a `stack:` prefix, in any case, the rest goes to `graph.resolve` as it is (`resolve`
398:    strips it, §1), and an `UnknownSkillError` propagates. Without one, text that `graph.resolve`
399:    accepts also gives a stack goal (§2).
400: 2. A goal template whose key, casefolded title or alias equals the casefolded text.
401: 3. Otherwise `UnknownGoalError(text: str, suggestions: Sequence[str])`, a `ReceiptsError` that
402:    keeps both as attributes, `suggestions` as a tuple. The suggestions are
````

… 372 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/gap.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/gap.py, lines 1-177
1: """The gap between a profile and a goal: what to learn, to which level, and what transfers."""
2: 
3: from collections import deque
4: from collections.abc import Collection, Mapping
5: from dataclasses import dataclass
6: from enum import StrEnum, auto
7: from functools import partial
8: 
9: from receipts.domain.catalog import Catalog
10: from receipts.domain.profile import Goal, Profile
11: from receipts.domain.skills import SkillGraph
12: 
13: _MAX_DISCOUNT = 0.6
14: _LEVEL_BOOST = {3: 1.0, 4: 1.15, 5: 1.3}
15: _PREREQUISITE_LEVEL = 2
16: 
17: 
18: class Reason(StrEnum):
19:     """Why a skill is in the gap."""
20: 
21:     GOAL = auto()
22:     PREREQUISITE = auto()
23:     ADDED = auto()
24: 
25: 
26: _REASON_ORDER = (Reason.GOAL, Reason.ADDED, Reason.PREREQUISITE)
27: 
28: 
29: @dataclass(frozen=True, slots=True)
```

… 148 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/path.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/path.py, lines 1-160
1: """The learning path: a gap turned into ordered steps, each with its dependencies."""
2: 
3: import heapq
4: from collections.abc import Mapping, Sequence
5: from dataclasses import dataclass
6: from graphlib import TopologicalSorter
7: 
8: from receipts.domain.catalog import Catalog, StepTemplate
9: from receipts.domain.gap import Gap, GapItem, Reason, Transfer
10: from receipts.domain.profile import Goal
11: from receipts.domain.skills import SkillGraph
12: from receipts.errors import ReceiptsError
13: 
14: _TRANSFER_LEVELS = (1, 2)
15: _MIN_MINUTES = 10
16: _CORE_TARGET = 3
17: 
18: 
19: @dataclass(frozen=True, slots=True)
20: class Step:
21:     """One template of one skill and level, sized for the learner and tied to its foundations."""
22: 
23:     key: str
24:     template: StepTemplate
25:     minutes: int
26:     transfer: Transfer | None
27:     depends_on: tuple[str, ...]
28: 
29: 
```

… 131 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/progress.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/progress.py, lines 1-179
1: """Progress along a learning path: what each receipt makes of a step, and how long is left."""
2: 
3: import math
4: from collections import Counter
5: from collections.abc import Mapping, Sequence
6: from dataclasses import dataclass
7: from datetime import date, timedelta
8: from enum import StrEnum, auto
9: 
10: from receipts.domain.path import LearningPath, Step
11: 
12: 
13: class Proof(StrEnum):
14:     """How far a receipt backs a step, from a claim to a defended explanation."""
15: 
16:     CLAIMED = auto()
17:     EVIDENCED = auto()
18:     EXAMINED = auto()
19:     DEFENDED = auto()
20:     REJECTED = auto()
21: 
22: 
23: class StepState(StrEnum):
24:     """Where a step stands for the learner."""
25: 
26:     TODO = auto()
27:     NEXT = auto()
28:     DONE = auto()
29:     SKIPPED = auto()
```

… 150 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/gaps.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/gaps.py, lines 1-44
1: """Helpers the gap tests share: goals, profiles and overrides built from skill names."""
2: 
3: from receipts.domain.gap import Gap, GapOverrides
4: from receipts.domain.profile import Goal, GoalKind, Profile, SkillLevel
5: from receipts.domain.skills import SkillGraph
6: 
7: NO_OVERRIDES = GapOverrides(added={}, removed=frozenset())
8: 
9: type Row = tuple[str, int, int, str]
10: 
11: 
12: def list_rows(gap: Gap, graph: SkillGraph) -> list[Row]:
13:     """Describe each gap item as (name, current, target, reason)."""
14:     return [(graph[i.skill_id].name, i.current, i.target, i.reason.value) for i in gap.items]
15: 
16: 
17: def list_names(graph: SkillGraph, skill_ids: tuple[int, ...]) -> list[str]:
18:     """Return the names of the skills, in the order given."""
19:     return [graph[skill_id].name for skill_id in skill_ids]
20: 
21: 
22: def make_goal(graph: SkillGraph, targets: dict[str, int]) -> Goal:
23:     """Build a goal from target levels keyed by skill name."""
24:     ids = {graph.resolve(name).id: level for name, level in targets.items()}
25:     return Goal(GoalKind.PROJECT, "demo", "Demo", ids)
26: 
27: 
28: def make_profile(graph: SkillGraph, levels: dict[str, int] | None = None) -> Profile:
29:     """Build a profile that knows the named skills at the given levels."""
```

… 15 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/paths.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/paths.py, lines 1-85
1: """Helpers the path tests share: gaps and templates built from skill names, and path summaries."""
2: 
3: import dataclasses
4: 
5: from receipts.domain.catalog import Catalog, StepTemplate
6: from receipts.domain.gap import Gap, GapItem, Reason, Transfer, compute_gap
7: from receipts.domain.path import LearningPath, plan_path
8: from receipts.domain.profile import Goal, GoalKind, Profile
9: from receipts.domain.skills import Skill, SkillGraph
10: from tests.domain.gaps import NO_OVERRIDES, make_overrides
11: 
12: # The discount is a float, or a pytest.approx of one.
13: type TransferRow = tuple[str, int, object]
14: type Row = tuple[str, int, TransferRow | None, tuple[int, ...]]
15: 
16: BARE_CATALOG = Catalog("v1", (), ())
17: DEMO_GOAL = Goal(GoalKind.PROJECT, "demo", "Demo", {})
18: 
19: 
20: def make_item(
21:     graph: SkillGraph,
22:     name: str,
23:     current: int,
24:     target: int,
25:     reason: Reason = Reason.GOAL,
26:     transfer: Transfer | None = None,
27: ) -> GapItem:
28:     """Build a gap item for the named skill, with no dependents."""
29:     return GapItem(graph.resolve(name).id, current, target, reason, (), transfer)
```

… 56 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/progresses.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/progresses.py, lines 1-40
1: """Helpers the progress tests share: receipts, a small path, and the states of a progress."""
2: 
3: from datetime import date
4: 
5: from receipts.domain.path import LearningPath, plan_path
6: from receipts.domain.progress import Progress, Proof, ReceiptView, StepState
7: from receipts.domain.skills import SkillGraph
8: from tests.domain.paths import BARE_CATALOG, make_gap, make_item
9: 
10: TODAY = date(2026, 12, 7)
11: DOCKER_1 = "docker:1:practice-l1"
12: PYTHON_1 = "python:1:practice-l1"
13: FASTAPI_1 = "fastapi:1:practice-l1"
14: FASTAPI_2 = "fastapi:2:practice-l2"
15: 
16: 
17: def make_receipt(
18:     proof: Proof = Proof.EVIDENCED,
19:     *,
20:     exam_pending: bool = False,
21:     skipped_reason: str | None = None,
22:     note: str | None = None,
23: ) -> ReceiptView:
24:     """Build a receipt view that is evidenced, not pending and not skipped unless told."""
25:     return ReceiptView(proof, exam_pending, skipped_reason, note)
26: 
27: 
28: def make_small_path(graph: SkillGraph) -> LearningPath:
29:     """Plan Docker 1, Python 1 and FastAPI 1 to 2: four steps, with FastAPI behind Python."""
```

… 11 more lines

→ `shell`

```
command: ls tests; cat tests/conftest.py | head -80; cat src/receipts/domain/profile.py; cat pyproject.toml; git log --oneline | head -5; wc -l tests/domain/*.py | sort -n | tail -5
workdir: ~/projects/proxify-hackathon-2026
```

```
__init__.py
__pycache__
agent_logs
catalog
cli
conftest.py
conventions.py
domain
evals
evidence
examiner
githooks
hits.py
layering.py
packages.py
personas.py
practice.py
recording.py
repos.py
service
store
test_architecture_allowed.py
test_architecture_rules.py
test_architecture.py
test_cli.py
test_conftest.py
test_conventions.py
test_errors.py
test_guards_files.py
test_guards.py
```

… 224 more lines

→ `grep`

```
pattern: def (graph|catalog|maya)\b|fixture
path: ~/projects/proxify-hackathon-2026/tests/conftest.py
```

```
Found 23 matches
~/projects/proxify-hackathon-2026/tests/conftest.py:
  Line 1: """Shared fixtures: an isolated git repository, the packaged data, and an LLM without network."""

  Line 25: # pytester for test_limits_fixtures.py; tests.examiner.limits shares key and set_timezone

  Line 39: @pytest.fixture

  Line 51: @pytest.fixture

  Line 71: @pytest.fixture

  Line 78: @pytest.fixture

  Line 87: @pytest.fixture

  Line 94: @pytest.fixture

  Line 103: @pytest.fixture

  Line 110: @pytest.fixture

  Line 120: @pytest.fixture

  Line 130: @pytest.fixture

  Line 131: def graph() -> SkillGraph:

  Line 136: @pytest.fixture

```

… 17 more lines

→ `shell`

```
command: cat src/receipts/domain/catalog.py | sed -n 1,140p; grep -n "def \|class " src/receipts/domain/skills.py; git status --short; cat .gitignore | head -30
workdir: ~/projects/proxify-hackathon-2026
```

```
"""The curated overlay on the skill graph: goals, analogues between stacks, and step templates."""

import difflib
from collections.abc import Mapping, Sequence
from contextlib import suppress
from dataclasses import dataclass, field

from receipts.domain.profile import LEVEL_NAMES, Goal, GoalKind
from receipts.domain.skills import Skill, SkillGraph, UnknownSkillError
from receipts.errors import ReceiptsError

_STACK_PREFIX = "stack:"
_GENERIC_MINUTES = {1: 60, 2: 90, 3: 120, 4: 180, 5: 240}


class UnknownGoalError(ReceiptsError):
    """Text that names no goal, with the closest goal keys."""

    def __init__(self, text: str, suggestions: Sequence[str]) -> None:
        hint = (
            f"Did you mean {', '.join(suggestions)}? Run receipts goals to see them all."
            if suggestions
            else "Run receipts goals to see every goal, or use stack:<skill>."
        )
        super().__init__(f"No goal matches '{text}'.", hint)
        self.text = text
        self.suggestions = tuple(suggestions)


@dataclass(frozen=True, slots=True)
```

… 148 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/conftest.py
offset: 125
limit: 30
```

```
Read file ~/projects/proxify-hackathon-2026/tests/conftest.py, lines 125-154
125:     yield COMMIT_REGISTRY
126:     COMMIT_REGISTRY.clear()
127:     COMMIT_REGISTRY.update(saved)
128: 
129: 
130: @pytest.fixture
131: def graph() -> SkillGraph:
132:     """The packaged skill graph."""
133:     return load_graph()
134: 
135: 
136: @pytest.fixture
137: def catalog() -> Catalog:
138:     """The packaged goal templates and analogues."""
139:     return load_catalog()
140: 
141: 
142: @pytest.fixture
143: def maya(graph: SkillGraph, catalog: Catalog) -> Profile:
144:     """The demo persona: a TypeScript developer who wants to become a Python backend engineer."""
145:     skills: dict[int, SkillLevel] = {}
146:     for name, (level, years) in MAYA_SKILLS.items():
147:         skill_id = graph.resolve(name).id
148:         skills[skill_id] = SkillLevel(skill_id, level, years)
149:     return Profile(1, "maya", 5, 20, skills, catalog.goal("python-backend", graph))
150: 
151: 
152: @pytest.fixture
153: def session(store: Store, graph: SkillGraph, catalog: Catalog, tmp_path: Path) -> Session:
```

… 2 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/skills.py
offset: 1
limit: 100
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/skills.py, lines 1-100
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

… 71 more lines

→ `shell`

```
command: uv add --dev hypothesis 2>&1; git status --short; git diff pyproject.toml; ls -a | grep hypo
workdir: ~/projects/proxify-hackathon-2026
```

```
Resolved 46 packages in 306ms
   Building receipts @ file://~/projects/proxify-hackathon-2026
      Built receipts @ file://~/projects/proxify-hackathon-2026
Prepared 3 packages in 82ms
Uninstalled 1 package in 1ms
Installed 3 packages in 3ms
 + hypothesis==6.170.33
 ~ receipts==0.1.0 (from file://~/projects/proxify-hackathon-2026)
 + sortedcontainers==2.4.0
 M pyproject.toml
 M uv.lock
diff --git a/pyproject.toml b/pyproject.toml
index 6c20963..7cf2140 100644
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -17,6 +17,7 @@ receipts = "receipts.cli:app"
 
 [dependency-groups]
 dev = [
+    "hypothesis>=6.170.33",
     "mypy>=2.4.1",
     "pytest>=9.2.0",
     "pytest-cov>=7.1.0",

Exit code: 1
```

→ `shell`

```
command: uv run python -c "
from receipts.catalog.loader import load_graph, load_catalog
g=load_graph(); c=load_catalog()
print(len(list(g)), len(c.goals), len(c.analogues), len(c.steps))
print([ (t.key,len(t.targets)) for t in c.goals])
"; sed -n 1,60p tests/test_architecture.py; grep -rn "hypothesis" tests/*.py | head
workdir: ~/projects/proxify-hackathon-2026
```

```
100 7 24 31
[('python-backend', 11), ('ai-engineer-python', 9), ('data-engineer', 8), ('typescript-fullstack', 9), ('platform-engineer', 9), ('rag-chatbot', 6), ('rest-api-service', 8)]
"""Holds the real package to the import table, and the checker to its own word."""

from pathlib import Path

from tests.layering import find_violations
from tests.packages import write_package

SRC = Path(__file__).parents[1] / "src" / "receipts"


def test_the_real_package_follows_the_import_table() -> None:
    assert find_violations(SRC) == []


def test_a_layer_without_a_row_is_reported(tmp_path: Path) -> None:
    root = write_package(tmp_path, {"newlayer/__init__.py": "", "stray.py": ""})

    assert find_violations(root) == [
        "newlayer/__init__.py: layer newlayer has no row in the import table",
        "stray.py: layer stray has no row in the import table",
    ]


def test_every_break_is_reported_at_once(tmp_path: Path) -> None:
    root = write_package(
        tmp_path,
        {
            "domain/gap.py": "import pydantic\nimport typer",
```

… 5 more lines

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/conftest.py
content: """One Hypothesis profile for the property tests: repeatable runs that write nothing."""

from hypothesis import settings

settings.register_profile(
    "receipts", derandomize=True, database=None, deadline=None, max_examples=100
)
settings.load_profile("receipts")
```

```
Created file successfully: tests/domain/conftest.py
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/strategies.py
content: """Hypothesis strategies over the packaged graph and catalog: profiles, goals, overrides, receipts."""

from collections.abc import Sequence
from dataclasses import dataclass

from hypothesis import strategies as st

from receipts.catalog.loader import load_catalog, load_graph
from receipts.domain.gap import Gap, GapOverrides, compute_gap
from receipts.domain.path import LearningPath, plan_path
from receipts.domain.profile import Goal, Profile, SkillLevel
from receipts.domain.progress import Proof, ReceiptView

GRAPH = load_graph()
CATALOG = load_catalog()

_SKILL_IDS = sorted(skill.id for skill in GRAPH)
# The skills the planning rules act on: goal targets, their prerequisites and the transfer pairs.
_FOCUS_IDS = sorted(
    {skill_id for template in CATALOG.goals for skill_id in template.targets}
… 75 more lines
```

```
Created file successfully: tests/domain/strategies.py
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/strategies.py
oldString: @st.composite
def old_keys_for(draw: st.DrawFn, path: LearningPath) -> Sequence[str]:
    """The step keys of a previous revision: some of the path's, some it lacks, in any order."""
    pool = [step.key for step in path.steps] + [f"old:{number}:step" for number in range(5)]
    return draw(st.lists(st.sampled_from(pool), unique=True))
newString: @st.composite
def old_keys_for(draw: st.DrawFn, path: LearningPath) -> Sequence[str]:
    """The step keys of a previous revision: some of the path's, some it lacks, in any order."""
    pool = [step.key for step in path.steps] + [f"old:{number}:step" for number in range(5)]
    return draw(st.lists(st.sampled_from(pool), unique=True))


@dataclass(frozen=True, slots=True)
class ProgressCase:
    """A plan with the receipts held on its path and the keys of an older revision."""

    plan: Plan
    receipts: dict[str, ReceiptView]
    old_keys: Sequence[str]


@st.composite
def progress_cases(draw: st.DrawFn) -> ProgressCase:
    """A generated plan, receipts for some of its steps, and some old step keys."""
    plan = draw(plans())
… 1 more lines
```

```
Edited tests/domain/strategies.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/strategies.py
oldString:     """A generated profile with the gap and the path planned for it."""

    profile: Profile
    gap: Gap
    path: LearningPath
newString:     """A generated profile and overrides, with the gap and the path planned from them."""

    profile: Profile
    overrides: GapOverrides
    gap: Gap
    path: LearningPath
```

```
Edited tests/domain/strategies.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/strategies.py
oldString:     profile, goal = draw(profiles()), draw(goals())
    gap = compute_gap(profile, goal, GRAPH, CATALOG, draw(overrides()))
    return Plan(profile, gap, plan_path(gap, GRAPH, CATALOG))
newString:     profile, goal, chosen = draw(profiles()), draw(goals()), draw(overrides())
    gap = compute_gap(profile, goal, GRAPH, CATALOG, chosen)
    return Plan(profile, chosen, gap, plan_path(gap, GRAPH, CATALOG))
```

```
Edited tests/domain/strategies.py (1 replacement)
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py
content: """Properties of the gap (planning spec §4), checked on generated profiles, goals and overrides."""

from hypothesis import given

from receipts.domain.gap import Reason
from tests.domain.strategies import CATALOG, GRAPH, Plan, plans

_REASON_ORDER = (Reason.GOAL, Reason.ADDED, Reason.PREREQUISITE)
_MAX_DISCOUNT = 0.6


@given(plans())
def test_each_item_goes_from_the_profiles_level_to_a_higher_target(plan: Plan) -> None:
    for item in plan.gap.items:
        assert item.current == plan.profile.level(item.skill_id)
        assert item.target > item.current


@given(plans())
def test_no_skill_is_in_two_places(plan: Plan) -> None:
… 58 more lines
```

```
Created file successfully: tests/domain/test_properties_gap.py
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_path.py
content: """Properties of the path (planning spec §5), checked on generated profiles, goals and overrides."""

import dataclasses

from hypothesis import given
from hypothesis import strategies as st

from receipts.domain.path import plan_path
from tests.domain.strategies import CATALOG, GRAPH, Plan, plans


@given(plans())
def test_step_keys_are_unique(plan: Plan) -> None:
    keys = [step.key for step in plan.path.steps]

    assert len(keys) == len(set(keys))


@given(plans())
def test_each_step_depends_only_on_earlier_steps(plan: Plan) -> None:
… 39 more lines
```

```
Created file successfully: tests/domain/test_properties_path.py
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_progress.py
content: """Properties of progress (planning spec §6): minutes, the ETA, the next step and the counts."""

from collections import Counter
from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from receipts.domain.progress import Proof, StepState, eta, progress, sessions
from tests.domain.strategies import ProgressCase, progress_cases

TODAY = date(2026, 12, 7)


def _opens(proof: Proof, skipped_reason: str | None) -> bool:
    """Whether a receipt leaves its step to do: a rejection that wasn't skipped."""
    return skipped_reason is None and proof is Proof.REJECTED


@given(st.integers(min_value=0, max_value=10_000), st.integers(min_value=1, max_value=500))
… 84 more lines
```

```
Created file successfully: tests/domain/test_properties_progress.py
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_progress_levels.py
content: """Properties of proven levels and of the path diff (planning spec §6)."""

from datetime import date

from hypothesis import given

from receipts.domain.progress import Proof, ReceiptView, StepState, path_diff, progress
from tests.domain.strategies import ProgressCase, progress_cases

TODAY = date(2026, 12, 7)
_PROVEN = (Proof.EVIDENCED, Proof.EXAMINED, Proof.DEFENDED)


def _is_proven(held: ReceiptView | None) -> bool:
    return held is not None and held.skipped_reason is None and held.proof in _PROVEN


@given(progress_cases())
def test_a_proven_level_has_every_step_at_or_below_it_proven(case: ProgressCase) -> None:
    path, receipts = case.plan.path, case.receipts
… 46 more lines
```

```
Created file successfully: tests/domain/test_properties_progress_levels.py
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_progress_levels.py
oldString:     assert set(diff.added).isdisjoint(diff.kept)
    assert [key for key in keys if key in {*diff.added, *diff.kept}] == keys
    assert set(diff.added) == {key for key in keys if key not in case.old_keys}
    assert set(diff.kept) == {key for key in keys if key in case.old_keys}
    assert set(diff.removed) == set(case.old_keys) - set(keys)
    assert list(diff.carried) == settled
newString:     assert set(diff.added).isdisjoint(diff.kept)
    assert set(diff.added) | set(diff.kept) == set(keys)
    assert list(diff.added) == [key for key in keys if key not in case.old_keys]
    assert list(diff.kept) == [key for key in keys if key in case.old_keys]
    assert list(diff.removed) == [key for key in case.old_keys if key not in keys]
    assert list(diff.carried) == settled
```

```
Edited tests/domain/test_properties_progress_levels.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_progress_levels.py
oldString: def test_a_skill_proves_no_level_above_its_first_unproven_step(
newString: def test_a_skill_proves_every_level_below_its_first_unproven_step(
```

```
Edited tests/domain/test_properties_progress_levels.py (1 replacement)
```

→ `shell`

```
command: uv run --locked ruff format tests/domain; uv run --locked ruff check tests/domain; uv run --locked mypy; uv run --locked pytest tests/domain -k properties --durations=10; ls -a | grep -i hypo
workdir: ~/projects/proxify-hackathon-2026
timeout: 400000
```

```
40 files left unchanged
E501 Line too long (102 > 100)
 --> tests/domain/strategies.py:1:101
  |
1 | """Hypothesis strategies over the packaged graph and catalog: profiles, goals, overrides, receipts."""
  |                                                                                                     ^^
2 |
3 | from collections.abc import Sequence
  |

Found 1 error.
Success: no issues found in 441 source files
......................                                                   [100%]
============================= slowest 10 durations =============================
0.97s call     tests/domain/test_properties_progress.py::test_the_proof_counts_add_up_to_the_unskipped_receipts_on_the_path
0.88s call     tests/domain/test_properties_progress_levels.py::test_a_proven_level_has_every_step_at_or_below_it_proven
0.86s call     tests/domain/test_properties_progress.py::test_next_is_the_first_step_to_do_and_every_step_before_it_is_settled
0.84s call     tests/domain/test_properties_progress.py::test_more_receipts_never_leave_more_to_do_or_a_later_eta
0.84s call     tests/domain/test_properties_progress.py::test_done_and_remaining_minutes_add_up_to_the_paths_total
0.78s call     tests/domain/test_properties_progress_levels.py::test_a_diff_against_the_paths_own_keys_adds_and_removes_nothing
0.76s call     tests/domain/test_properties_progress_levels.py::test_a_skill_proves_every_level_below_its_first_unproven_step
0.74s call     tests/domain/test_properties_progress_levels.py::test_a_diff_splits_the_new_keys_and_carries_only_settled_steps
0.52s call     tests/domain/test_properties_path.py::test_the_path_ignores_the_order_of_the_gaps_items
0.50s call     tests/domain/test_properties_gap.py::test_each_item_goes_from_the_profiles_level_to_a_higher_target
22 passed, 292 deselected in 12.64s
.hypothesis
```

→ `shell`

```
command: find .hypothesis | head; git status --short; git check-ignore -v .hypothesis; uv run python -c "import hypothesis;print(hypothesis.__version__)"
workdir: ~/projects/proxify-hackathon-2026
```

```
.hypothesis
.hypothesis/constants
.hypothesis/constants/311f478b0f141ddc
.hypothesis/constants/ab670391ebf2c8ce
.hypothesis/constants/b1d65a5392d65a23
.hypothesis/constants/9224ccf99ee468fb
.hypothesis/constants/74677659f8911862
.hypothesis/constants/e0893f06d6dc0efd
.hypothesis/constants/6bb04f15f15dd35b
.hypothesis/constants/15242f7c087b2521
 M pyproject.toml
 M uv.lock
?? tests/domain/conftest.py
?? tests/domain/strategies.py
?? tests/domain/test_properties_gap.py
?? tests/domain/test_properties_path.py
?? tests/domain/test_properties_progress.py
?? tests/domain/test_properties_progress_levels.py
6.170.33
```

→ `shell`

```
command: ls -a .hypothesis; cat .hypothesis/.gitignore 2>/dev/null; python3 - <<'EOF'
import inspect, hypothesis.configuration as c
print(inspect.getsource(c))
EOF
workdir: ~/projects/proxify-hackathon-2026
```

```
.
..
.gitignore
constants
# This .gitignore file was automatically created by Hypothesis. Hypothesis gitignores
# .hypothesis by default, because we generally recommend that .hypothesis not be checked
# into version control.
#
# If you *would* like to check .hypothesis into version control, you should delete this
# file. Hypothesis will not re-create this .gitignore unless .hypothesis is deleted (and
# if it does, that's a bug - please report it!)

*
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
ModuleNotFoundError: No module named 'hypothesis'

Exit code: 1
```

→ `shell`

```
command: rm -rf .hypothesis; uv run python - <<'EOF'
import inspect, hypothesis.configuration as c
print(inspect.getsource(c))
EOF
workdir: ~/projects/proxify-hackathon-2026
```

```
# This file is part of Hypothesis, which may be found at
# https://github.com/HypothesisWorks/hypothesis/
#
# Copyright the Hypothesis Authors.
# Individual contributors are listed in AUTHORS.rst and the git log.
#
# This Source Code Form is subject to the terms of the Mozilla Public License,
# v. 2.0. If a copy of the MPL was not distributed with this file, You can
# obtain one at https://mozilla.org/MPL/2.0/.

import os
import sys
import warnings
from pathlib import Path

import _hypothesis_globals

from hypothesis.errors import HypothesisSideeffectWarning

__hypothesis_home_directory_default = Path.cwd() / ".hypothesis"
__hypothesis_home_directory = None


def set_hypothesis_home_dir(directory: str | Path | None) -> None:
    global __hypothesis_home_directory
    __hypothesis_home_directory = None if directory is None else Path(directory)


_GITIGNORE_STRING = """\
# This .gitignore file was automatically created by Hypothesis. Hypothesis gitignores
```

… 109 more lines

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/conftest.py
content: """One Hypothesis profile for the property tests: repeatable runs that write nothing."""

import pytest
from hypothesis import settings
from hypothesis.configuration import set_hypothesis_home_dir

settings.register_profile(
    "receipts", derandomize=True, database=None, deadline=None, max_examples=100
)
settings.load_profile("receipts")


@pytest.fixture(scope="session", autouse=True)
def _hypothesis_home(tmp_path_factory: pytest.TempPathFactory) -> None:
    """Keep Hypothesis's constants cache, which `database=None` leaves on, out of the repository."""
    set_hypothesis_home_dir(tmp_path_factory.mktemp("hypothesis"))
```

```
Wrote file successfully: tests/domain/conftest.py
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/strategies.py
oldString: """Hypothesis strategies over the packaged graph and catalog: profiles, goals, overrides, receipts."""
newString: """Hypothesis strategies over the packaged data: profiles, goals, overrides and receipts."""
```

```
Edited tests/domain/strategies.py (1 replacement)
```

→ `shell`

```
command: rm -rf .hypothesis; uv run --locked ruff format .; uv run --locked ruff check .; uv run --locked mypy; uv run --locked pytest tests/domain -k properties; ls -a | grep -i hypo; wc -l tests/domain/*.py | sort -n | tail -3
workdir: ~/projects/proxify-hackathon-2026
timeout: 400000
```

```
452 files left unchanged
All checks passed!
Success: no issues found in 441 source files
......................                                                   [100%]
22 passed, 292 deselected in 12.61s
.hypothesis
     162 tests/domain/test_hits_links.py
     193 tests/domain/test_skills.py
    3126 total
```

→ `shell`

```
command: rm -rf .hypothesis; uv run --locked pytest tests/domain/test_properties_gap.py --collect-only -q | tail -2; ls -a | grep hypo; rm -rf .hypothesis; uv run --locked pytest tests/domain/test_properties_gap.py -q | tail -2; ls -a | grep hypo; ls .hypothesis/constants | wc -l
workdir: ~/projects/proxify-hackathon-2026
```

```
tests/domain/test_properties_gap.py: 7

.hypothesis
.......                                                                  [100%]
.hypothesis
      76
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/conftest.py
content: """One Hypothesis profile for the property tests: repeatable runs that write nothing."""

import atexit
import tempfile

from hypothesis import settings
from hypothesis.configuration import set_hypothesis_home_dir

settings.register_profile(
    "receipts", derandomize=True, database=None, deadline=None, max_examples=100
)
settings.load_profile("receipts")

# `database=None` still leaves a constants cache, which Hypothesis fills while the test modules are
# collected, so its home goes to a temporary folder before any of them is imported.
_HOME = tempfile.TemporaryDirectory(prefix="hypothesis-")
atexit.register(_HOME.cleanup)
set_hypothesis_home_dir(_HOME.name)
```

```
Wrote file successfully: tests/domain/conftest.py
```

→ `shell`

```
command: rm -rf .hypothesis; uv run --locked ruff format .; uv run --locked ruff check .; uv run --locked mypy; uv run --locked pytest tests/domain -k properties -W error::ResourceWarning; ls -a | grep -i hypo; ls /tmp | grep hypothesis-; ls $TMPDIR | grep hypothesis-
workdir: ~/projects/proxify-hackathon-2026
timeout: 400000
```

```
452 files left unchanged
All checks passed!
Success: no issues found in 441 source files
......................                                                   [100%]
22 passed, 292 deselected in 12.41s

Exit code: 1
```

→ `shell`

```
command: git log -3 --format=%B | head -30; uv sync --locked; echo sync=$?
workdir: ~/projects/proxify-hackathon-2026
```

```
docs(specs): check the planning rules as properties with Hypothesis

Architecture section 7 lists property tests for the gap, the path and
the progress, each a rule of the planning spec checked on generated
profiles, goals, overrides and receipts; section 8 adds Hypothesis as a
dev dependency. A derandomized profile with no example database keeps
runs identical. The plan's S9c box and ruling 52 follow, and D4 notes
it; D5 loses a line to keep the log at 199.

Decision: D4

docs: show two stills of the demo, and give the new cut's length

The demo's new cut adds a title card, an end card and a corner badge
that names each capability, and runs 2:59; the release's MP4 is that
cut. Two stills from it show the examiner's verdict with its citations,
and both models timing out, on purpose, while the receipt still
counts. The README says the timeout is simulated, and the plan's video
box notes that the YouTube copy is linked only from the submission
form.

docs(plan): name the status sentence in the S9b box

Since 1d1d97a, status ends with the limit as a sentence rather than
an Examiner: line; the S9b box now says so.

Decision: D7

Resolved 46 packages in 5ms
Checked 44 packages in 1ms
```

… 1 more lines

Mutations first (before committing), then commits.

→ `shell`

```
command: sed -i '' 's/^_PREREQUISITE_LEVEL = 2/_PREREQUISITE_LEVEL = 1/' src/receipts/domain/gap.py && git diff --stat -- src; uv run --locked pytest tests/domain -k properties_gap 2>&1 | grep -E "^(FAILED|E  |[0-9]+ (passed|failed))|Falsifying|failed" | head -12; git checkout -- src/receipts/domain/gap.py
sed -i '' 's/^_TRANSFER_LEVELS = (1, 2)/_TRANSFER_LEVELS = (1, 2, 3)/' src/receipts/domain/path.py && git diff --stat -- src; uv run --locked pytest tests/domain -k properties_path 2>&1 | grep -E "^(FAILED|[0-9]+ (passed|failed))|Falsifying" | head -12; git checkout -- src/receipts/domain/path.py
sed -i '' 's/^_PROVEN = frozenset({Proof.EVIDENCED, Proof.EXAMINED, Proof.DEFENDED})/_PROVEN = frozenset({Proof.CLAIMED, Proof.EVIDENCED, Proof.EXAMINED, Proof.DEFENDED})/' src/receipts/domain/progress.py && git diff --stat -- src; uv run --locked pytest tests/domain -k properties_progress 2>&1 | grep -E "^(FAILED|[0-9]+ (passed|failed))|Falsifying" | head -12; git checkout -- src/receipts/domain/progress.py; echo "src diff:"; git diff --stat -- src
workdir: ~/projects/proxify-hackathon-2026
timeout: 400000
```

```
 src/receipts/domain/gap.py | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
E                   AssertionError: assert 1 >= 2
E                    +  where 1 = GapItem(skill_id=1, current=0, target=1, reason=<Reason.PREREQUISITE: 'prerequisite'>, required_by=(4,), transfer=None).target
E                   Failing test case: test_each_prerequisite_is_taught_or_already_known_to_level_two(
E                       plan=Plan(profile=Profile(id=1,
E                         handle='prop',
E                         experience_years=5,
E                         daily_minutes=20,
E                         skills={},
E                         goal=None),
E                        overrides=GapOverrides(added={4: 2}, removed=frozenset()),
E                        gap=Gap(goal=Goal(kind=<GoalKind.ROLE: 'role'>,
E                          key='python-backend',
 src/receipts/domain/path.py | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
FAILED tests/domain/test_properties_path.py::test_a_transfer_shortens_only_the_first_two_levels
1 failed, 4 passed, 309 deselected in 3.95s
 src/receipts/domain/progress.py | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
FAILED tests/domain/test_properties_progress_levels.py::test_a_proven_level_has_every_step_at_or_below_it_proven
FAILED tests/domain/test_properties_progress_levels.py::test_a_skill_proves_every_level_below_its_first_unproven_step
2 failed, 8 passed, 304 deselected in 7.26s
src diff:
```

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
```

```
452 files already formatted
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
Success: no issues found in 441 source files
```

→ `shell`

```
command: uv run --locked pytest
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  2%]
........................................................................ [  4%]
........................................................................ [  6%]
........................................................................ [  8%]
........................................................................ [ 10%]
........................................................................ [ 12%]
........................................................................ [ 14%]
........................................................................ [ 16%]
........................................................................ [ 18%]
........................................................................ [ 20%]
........................................................................ [ 22%]
........................................................................ [ 24%]
........................................................................ [ 26%]
........................................................................ [ 28%]
........................................................................ [ 30%]
........................................................................ [ 32%]
........................................................................ [ 35%]
........................................................................ [ 37%]
........................................................................ [ 39%]
........................................................................ [ 41%]
........................................................................ [ 43%]
........................................................................ [ 45%]
........................................................................ [ 47%]
........................................................................ [ 49%]
........................................................................ [ 51%]
........................................................................ [ 53%]
........................................................................ [ 55%]
........................................................................ [ 57%]
........................................................................ [ 59%]
........................................................................ [ 61%]
```

… 20 more lines

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  2%]
........................................................................ [  4%]
........................................................................ [  6%]
........................................................................ [  8%]
........................................................................ [ 10%]
........................................................................ [ 12%]
........................................................................ [ 14%]
........................................................................ [ 16%]
........................................................................ [ 18%]
........................................................................ [ 20%]
........................................................................ [ 22%]
........................................................................ [ 24%]
........................................................................ [ 26%]
........................................................................ [ 28%]
........................................................................ [ 30%]
........................................................................ [ 32%]
........................................................................ [ 35%]
........................................................................ [ 37%]
........................................................................ [ 39%]
........................................................................ [ 41%]
........................................................................ [ 43%]
........................................................................ [ 45%]
........................................................................ [ 47%]
........................................................................ [ 49%]
........................................................................ [ 51%]
........................................................................ [ 53%]
........................................................................ [ 55%]
........................................................................ [ 57%]
........................................................................ [ 59%]
........................................................................ [ 61%]
```

… 20 more lines

→ `shell`

```
command: uv run --locked python -m scripts.guards
workdir: ~/projects/proxify-hackathon-2026
```

```
guards: 574 files checked.
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/.git/MSG_S9C_1
content: test(domain): add Hypothesis with a derandomized profile

Hypothesis joins the dev dependencies. The domain tests' conftest loads
one profile, derandomized with no example database, no deadline and 100
examples, so a run repeats exactly. The constants cache that
database=None leaves on goes to a temporary folder, so no .hypothesis
appears in the repository.

Decision: D4
```

```
Created file successfully: .git/MSG_S9C_1
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/.git/MSG_S9C_2
content: test(domain): check the planning rules as properties

Strategies build profiles, catalog goals, overrides and receipts from
the domain's own types over the packaged graph and catalog. Properties
check the gap, the path and the progress against planning sections 4
to 6: the gap's levels, closure, order and transfers; the path's keys,
dependencies, levels, transfer sizing and independence of the gap's
order; the progress's sessions, ETA, minutes, next step, proof counts,
proven levels and path diff.

Decision: D4
```

```
Created file successfully: .git/MSG_S9C_2
```

→ `shell`

```
command: git add pyproject.toml uv.lock tests/domain/conftest.py tests/domain/strategies.py tests/domain/test_properties_gap.py tests/domain/test_properties_path.py tests/domain/test_properties_progress.py tests/domain/test_properties_progress_levels.py && git commit -F .git/MSG_S9C_1 -- pyproject.toml uv.lock tests/domain/conftest.py && git commit -F .git/MSG_S9C_2 -- tests/domain/strategies.py tests/domain/test_properties_gap.py tests/domain/test_properties_path.py tests/domain/test_properties_progress.py tests/domain/test_properties_progress_levels.py; git status --short; git log --oneline | head -3; uv run --quiet --script scripts/githooks/commit_msg.py --range dfe26aa..HEAD; echo hook=$?
workdir: ~/projects/proxify-hackathon-2026
```

```
[s9 a617d16] test(domain): add Hypothesis with a derandomized profile
 3 files changed, 99 insertions(+)
 create mode 100644 tests/domain/conftest.py
[s9 5360aaf] test(domain): check the planning rules as properties
 5 files changed, 424 insertions(+)
 create mode 100644 tests/domain/strategies.py
 create mode 100644 tests/domain/test_properties_gap.py
 create mode 100644 tests/domain/test_properties_path.py
 create mode 100644 tests/domain/test_properties_progress.py
 create mode 100644 tests/domain/test_properties_progress_levels.py
5360aaf test(domain): check the planning rules as properties
a617d16 test(domain): add Hypothesis with a derandomized profile
dfe26aa docs(specs): check the planning rules as properties with Hypothesis
commit-msg: checked 2 commits
hook=0
```

S9c is built and committed locally. Hypothesis found no counterexamples.

- **Commits:** `a617d16` adds the dependency and the profile. `5360aaf` adds the strategies and the 22 property tests. Both end with `Decision: D4`, and the commit-msg check over `dfe26aa..HEAD` passes. Nothing is pushed.
- **Gates (exit codes):**
  - `uv sync --locked`: 0.
  - `ruff format --check`: "452 files already formatted".
  - `ruff check`: "All checks passed!".
  - `mypy`: "Success: no issues found in 441 source files".
  - `pytest`: "3497 passed, 12 deselected in 141.09s".
  - `GITHUB_ACTIONS=true pytest`: "3497 passed, 12 deselected in 136.72s".
  - `scripts.guards`: "guards: 574 files checked."
- **Timing:** the 22 property tests take about 12.5s, roughly 0.5 to 1s each.
- **Mutations:** each was reverted, and `git diff -- src` is empty afterwards.
  - **Gap:** setting `_PREREQUISITE_LEVEL` to 1 in `gap.py` failed `test_each_prerequisite_is_taught_or_already_known_to_level_two`.
  - **Path:** setting `_TRANSFER_LEVELS` to `(1, 2, 3)` in `path.py` failed `test_a_transfer_shortens_only_the_first_two_levels`.
  - **Progress:** adding `CLAIMED` to `_PROVEN` in `progress.py` failed `test_a_proven_level_has_every_step_at_or_below_it_proven` and `test_a_skill_proves_every_level_below_its_first_unproven_step`.
- **Counterexamples:** none.
- **Spec gap:** `database=None` alone doesn't keep the repo clean. Hypothesis 6.170 still writes a `.hypothesis/constants` cache while the test modules are collected. `tests/domain/conftest.py` therefore also points Hypothesis's home at a temporary folder, removed at exit. After a run there is no `.hypothesis/` in the repo and no leftover temp folder. Architecture §7 says only to set the four profile options, so it may want a line about this.
- **Strategy bias:** profiles and overrides draw from a pool weighted toward the goals' skills, their prerequisites and the transfer pairs. With 100 skills, uniform draws would rarely exercise the prerequisite and transfer rules.
- **Extra checks:** I added a few checks beyond §7's list that planning §4 to §6 imply:
  - A step at level 1 or 2 carries its item's transfer.
  - A skill's proven level is the highest one it can prove.
  - Each part of the path diff is in path order.
  - `carried` equals the DONE and SKIPPED steps.

**User**

> The S9c review found the properties weaker than the planning rules they cite: a rule can break while every property stays green. I rewrote architecture §7's property list in `e93f363` (HEAD on `s9`); read its diff, and planning §4 to §6 again. The same rules apply as before: stop and report a counterexample, never weaken a property, never change `src/`. Make commits as `test(domain): …`, each ending with `Decision: D4`.
>
> **Gap**
> - **Targets:** each goal target, and each added skill's level, that is above the profile's level and not removed, is an item whose target is at least that level.
> - **Reasons:** GOAL when the goal names the skill, otherwise ADDED when the overrides add it, otherwise PREREQUISITE.
> - **Closure:** also check the prerequisites of covered skills. Each one that wasn't removed is an item or covered.
> - **Best transfer:** compute rule 4 in the test from the catalog's analogues, and compare the item's transfer with it, `None` included. If the spec's tie rule ("the `from` skill whose name sorts first") leaves the case open, for example casefolded names or not, stop and ask.
>
> **Path**
> - Compute each step's `depends_on` from "Dependencies" in the test, and compare it exactly, order included.
>
> **Progress**
> - Draw receipts for keys that aren't on the path as well as on it, so the test's `if key in keys` filter is no longer dead code. Show that progress is the same without them.
> - Compute each step's state from its receipt by §6's State rule, with the first TODO turned NEXT. Check the states, `done_minutes`, `remaining_minutes`, and `carried` against it.
> - Check the exact ETA: `today + timedelta(days=sessions(remaining, daily))` when anything remains.
>
> **Reach**
> - In a new `tests/domain/test_properties_reach.py`, use `hypothesis.find` to show the strategies produce each rare case:
>   - a gap with a warning, from a removed prerequisite;
>   - an ADDED item;
>   - a PREREQUISITE item;
>   - a covered prerequisite;
>   - an item with a transfer.
> - If the packaged data can't produce one, stop and report it; don't drop it.
>
> **Mutations to show**, each reverted afterwards, with `git diff -- src` empty:
> - a `compute_gap` that never transfers;
> - every item labelled GOAL;
> - `depends_on` emptied;
> - a progress that marks a rejected receipt DONE;
> - an ETA off by one day.
>
> Keep each file within 200 lines. Run every gate, including the guard. Check that the repository has no `.hypothesis/`. After committing, run `uv run --quiet --script scripts/githooks/commit_msg.py --range e93f363..HEAD`.
>
> Report in under 15 lines:
> - the commits;
> - the gates and the test count;
> - the time the properties take now;
> - each mutation, and the property that caught it;
> - any counterexample, or any case that can't be reached.

→ `shell`

```
command: git show e93f363 --stat | head; git show e93f363 -- docs/specs/2026-12-06-receipts-architecture.md; git status --short; git log --oneline | head -3
workdir: ~/projects/proxify-hackathon-2026
```

```
commit e93f363ffa5359874260f691c9c46c2f05649dae
Author: jkrs <<email>>
Date:   Tue Dec 8 17:14:33 2026 +0200

    docs(specs): restate the planning rules in full as properties
    
    The S9c review found properties weaker than the rules they cite: a gap
    that never transfers, labels every item GOAL or leaves out the
    dependencies would pass, and progress was checked against its own
    states. Section 7 now has the test compute the best transfer, the
commit e93f363ffa5359874260f691c9c46c2f05649dae
Author: jkrs <<email>>
Date:   Tue Dec 8 17:14:33 2026 +0200

    docs(specs): restate the planning rules in full as properties
    
    The S9c review found properties weaker than the rules they cite: a gap
    that never transfers, labels every item GOAL or leaves out the
    dependencies would pass, and progress was checked against its own
    states. Section 7 now has the test compute the best transfer, the
    reasons, the full closure, each step's dependencies, and each state from
    its receipt, draws receipts off the path, pins the ETA, and adds reach
    tests that show the rare cases happen.
    
    Decision: D4

diff --git a/docs/specs/2026-12-06-receipts-architecture.md b/docs/specs/2026-12-06-receipts-architecture.md
index 886fd20..99355f7 100644
--- a/docs/specs/2026-12-06-receipts-architecture.md
+++ b/docs/specs/2026-12-06-receipts-architecture.md
```

… 76 more lines

→ `shell`

```
command: uv run python - <<'EOF'
from collections import defaultdict
from receipts.catalog.loader import load_graph, load_catalog
g=load_graph(); c=load_catalog()
by=defaultdict(list)
for a in c.analogues: by[a.to_skill].append(a)
for to, xs in by.items():
    if len(xs)>1:
        print(g[to].name, [(g[a.from_skill].name,a.discount) for a in xs])
        # possible ties: effective discounts over level combos
        for i,a in enumerate(xs):
            for b in xs[i+1:]:
                for la in (3,4,5):
                    for lb in (3,4,5):
                        f={3:1.0,4:1.15,5:1.3}
                        da=min(.6,a.discount*f[la]); db=min(.6,b.discount*f[lb])
                        if da==db:
                            n1,n2=g[a.from_skill].name,g[b.from_skill].name
                            print("  tie",n1,la,n2,lb,da,"raw",sorted([n1,n2])[0],"cf",sorted([n1,n2],key=str.casefold)[0])
EOF
workdir: ~/projects/proxify-hackathon-2026
```

```
FastAPI [('Express.js', 0.35), ('Flask', 0.45), ('Django', 0.3)]
Python [('TypeScript', 0.25), ('JavaScript', 0.2)]
PostgreSQL [('MySQL', 0.5), ('SQLite', 0.3)]
React.js [('Vue.js', 0.35), ('Angular', 0.25)]
GitHub Actions [('Jenkins', 0.35), ('GitLab', 0.4)]
Playwright [('Cypress', 0.5), ('Selenium', 0.4)]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/strategies.py
offset: 70
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/strategies.py, lines 70-116
70: def plans(draw: st.DrawFn) -> Plan:
71:     """A profile, a goal and overrides, planned into a gap and a path on the packaged data."""
72:     profile, goal, chosen = draw(profiles()), draw(goals()), draw(overrides())
73:     gap = compute_gap(profile, goal, GRAPH, CATALOG, chosen)
74:     return Plan(profile, chosen, gap, plan_path(gap, GRAPH, CATALOG))
75: 
76: 
77: def receipt_views() -> st.SearchStrategy[ReceiptView]:
78:     """A receipt with any proof, an exam pending or not, and a skip or not."""
79:     return st.builds(
80:         ReceiptView,
81:         st.sampled_from(Proof),
82:         st.booleans(),
83:         st.none() | st.just("Already know it."),
84:         st.none() | st.just("A note."),
85:     )
86: 
87: 
88: @st.composite
89: def receipts_for(draw: st.DrawFn, path: LearningPath) -> dict[str, ReceiptView]:
90:     """A receipt for each of some steps of the path."""
91:     keys = [step.key for step in path.steps]
92:     held = draw(st.lists(st.sampled_from(keys), unique=True)) if keys else []
93:     return {key: draw(receipt_views()) for key in held}
94: 
95: 
96: @st.composite
97: def old_keys_for(draw: st.DrawFn, path: LearningPath) -> Sequence[str]:
98:     """The step keys of a previous revision: some of the path's, some it lacks, in any order."""
```

… 18 more lines

→ `shell`

```
command: git show 1c57f5a --stat | head -20; git diff 5360aaf..HEAD --stat -- tests src | tail -5; wc -l tests/domain/*propert* tests/domain/strategies.py
workdir: ~/projects/proxify-hackathon-2026
```

```
commit 1c57f5ac715a6b392f8dbcd654b206505affb178
Author: jkrs <<email>>
Date:   Tue Dec 8 17:08:05 2026 +0200

    docs(specs): say how the property tests draw, and keep Hypothesis home
    
    S9c's builder drew profiles mostly from the goals' skills, their
    prerequisites and the transfer pairs, checked three more rules the
    planning spec implies, and moved Hypothesis's home to a temporary
    folder, because database=None still writes a constants cache. Section 7
    now says all three.
    
    Decision: D4

 docs/specs/2026-12-06-receipts-architecture.md | 17 ++++++++++++-----
 1 file changed, 12 insertions(+), 5 deletions(-)
      78 tests/domain/test_properties_gap.py
      59 tests/domain/test_properties_path.py
      68 tests/domain/test_properties_progress_levels.py
     103 tests/domain/test_properties_progress.py
     116 tests/domain/strategies.py
     424 total
```

Strategies first: receipts off the path.

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/strategies.py
oldString:     """A receipt for each of some steps of the path."""
    keys = [step.key for step in path.steps]
    held = draw(st.lists(st.sampled_from(keys), unique=True)) if keys else []
    return {key: draw(receipt_views()) for key in held}
newString:     """A receipt for each of some steps of the path, and for some keys that aren't on it."""
    pool = [step.key for step in path.steps] + [f"off:{number}:path" for number in range(3)]
    held = draw(st.lists(st.sampled_from(pool), unique=True))
    return {key: draw(receipt_views()) for key in held}
```

```
Edited tests/domain/strategies.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/strategies.py
oldString:     """A plan with the receipts held on its path and the keys of an older revision."""
newString:     """A plan with the receipts held, on its path or not, and the keys of an older revision."""
```

```
Edited tests/domain/strategies.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/strategies.py
oldString:     """A generated plan, receipts for some of its steps, and some old step keys."""
newString:     """A generated plan, receipts for some of its steps and some keys off it, and old step keys."""
```

```
Edited tests/domain/strategies.py (1 replacement)
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/oracles.py
content: """The planning rules, worked out again in the tests' own words, to check the domain against."""

from collections.abc import Mapping

from receipts.domain.gap import Gap, GapItem, Transfer
from receipts.domain.path import LearningPath
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof, ReceiptView, StepState
from tests.domain.strategies import CATALOG, GRAPH

_BOOST = {3: 1.0, 4: 1.15, 5: 1.3}
_MAX_DISCOUNT = 0.6


def expect_transfer(profile: Profile, skill_id: int) -> Transfer | None:
    """Planning §4 rule 4: the highest effective discount from a skill held at level 3 or more."""
    options = [
        Transfer(
            analogue.from_skill,
            level,
… 65 more lines
```

```
Created file successfully: tests/domain/oracles.py
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py
offset: 1
limit: 12
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py, lines 1-12
1: """Properties of the gap (planning spec §4), checked on generated profiles, goals and overrides."""
2: 
3: from hypothesis import given
4: 
5: from receipts.domain.gap import Reason
6: from tests.domain.strategies import CATALOG, GRAPH, Plan, plans
7: 
8: _REASON_ORDER = (Reason.GOAL, Reason.ADDED, Reason.PREREQUISITE)
9: _MAX_DISCOUNT = 0.6
10: 
11: 
12: @given(plans())
[Output truncated. Continue reading with offset: 13]
```

Replace the goal-target, closure, and transfer tests.

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py
oldString: @given(plans())
def test_each_goal_target_above_the_profile_is_an_item_at_least_that_high(plan: Plan) -> None:
    items = {item.skill_id: item for item in plan.gap.items}
    for skill_id, target in plan.gap.goal.targets.items():
        if skill_id in plan.overrides.removed or target <= plan.profile.level(skill_id):
            continue
        assert items[skill_id].target >= target


@given(plans())
def test_each_prerequisite_is_taught_or_already_known_to_level_two(plan: Plan) -> None:
    items = {item.skill_id: item for item in plan.gap.items}
    for item in plan.gap.items:
        needed = min(2, item.target)
        for prerequisite in GRAPH.prerequisites(item.skill_id):
            if prerequisite.skill_id in plan.overrides.removed:
                continue
            taught = items.get(prerequisite.skill_id)
            if taught is not None:
                assert taught.target >= needed
… 3 more lines
newString: @given(plans())
def test_each_goal_target_and_added_level_above_the_profile_is_an_item_that_high(
    plan: Plan,
) -> None:
    items = {item.skill_id: item for item in plan.gap.items}
    wanted = [*plan.gap.goal.targets.items(), *plan.overrides.added.items()]
    for skill_id, level in wanted:
        if skill_id in plan.overrides.removed or level <= plan.profile.level(skill_id):
            continue
        assert items[skill_id].target >= level


@given(plans())
def test_an_items_reason_is_goal_then_added_then_prerequisite(plan: Plan) -> None:
    for item in plan.gap.items:
        if item.skill_id in plan.gap.goal.targets:
            assert item.reason is Reason.GOAL
        elif item.skill_id in plan.overrides.added:
            assert item.reason is Reason.ADDED
        else:
… 27 more lines
```

```
Edited tests/domain/test_properties_gap.py (1 replacement)
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py
offset: 80
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py, lines 80-102
80:                 prerequisite.skill_id in plan.overrides.removed or prerequisite.skill_id in placed
81:             )
82: 
83: 
84: @given(plans())
85: def test_the_items_are_in_the_planning_specs_order(plan: Plan) -> None:
86:     keys = [
87:         (_REASON_ORDER.index(item.reason), -item.target, GRAPH[item.skill_id].name.casefold())
88:         for item in plan.gap.items
89:     ]
90: 
91:     assert keys == sorted(keys)
92: 
93: 
94: @given(plans())
95: def test_a_transfer_comes_from_a_skill_held_at_level_three_or_more(plan: Plan) -> None:
96:     pairs = {(analogue.from_skill, analogue.to_skill) for analogue in CATALOG.analogues}
97:     for item in plan.gap.items:
98:         if (transfer := item.transfer) is None:
99:             continue
100:         assert 0 < transfer.discount <= _MAX_DISCOUNT
101:         assert (transfer.from_skill, item.skill_id) in pairs
102:         assert transfer.from_level == plan.profile.level(transfer.from_skill) >= 3
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py
oldString: def test_a_transfer_comes_from_a_skill_held_at_level_three_or_more(plan: Plan) -> None:
    pairs = {(analogue.from_skill, analogue.to_skill) for analogue in CATALOG.analogues}
    for item in plan.gap.items:
        if (transfer := item.transfer) is None:
            continue
        assert 0 < transfer.discount <= _MAX_DISCOUNT
        assert (transfer.from_skill, item.skill_id) in pairs
        assert transfer.from_level == plan.profile.level(transfer.from_skill) >= 3
newString: def test_an_items_transfer_is_the_best_one_the_profile_earns_or_none(plan: Plan) -> None:
    for item in plan.gap.items:
        assert item.transfer == expect_transfer(plan.profile, item.skill_id)
```

```
Edited tests/domain/test_properties_gap.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py
oldString: from tests.domain.strategies import CATALOG, GRAPH, Plan, plans

_REASON_ORDER = (Reason.GOAL, Reason.ADDED, Reason.PREREQUISITE)
_MAX_DISCOUNT = 0.6
newString: from tests.domain.oracles import expect_transfer
from tests.domain.strategies import GRAPH, Plan, plans

_REASON_ORDER = (Reason.GOAL, Reason.ADDED, Reason.PREREQUISITE)
```

```
Edited tests/domain/test_properties_gap.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_path.py
oldString: @given(plans())
def test_each_item_has_steps
newString: @given(plans())
def test_each_steps_dependencies_are_exactly_the_ones_the_planning_spec_lists(plan: Plan) -> None:
    held = {step.key: step.depends_on for step in plan.path.steps}

    assert held == expect_dependencies(plan.gap)


@given(plans())
def test_each_item_has_steps
```

```
Edited tests/domain/test_properties_path.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_path.py
oldString: from tests.domain.strategies import CATALOG, GRAPH, Plan, plans
newString: from tests.domain.oracles import expect_dependencies
from tests.domain.strategies import CATALOG, GRAPH, Plan, plans
```

```
Edited tests/domain/test_properties_path.py (1 replacement)
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_progress.py
content: """Properties of progress (planning spec §6): states, minutes, the ETA, the next step, the counts."""

from collections import Counter
from datetime import date, timedelta

from hypothesis import given
from hypothesis import strategies as st

from receipts.domain.progress import Proof, StepState, eta, progress, sessions
from tests.domain.oracles import expect_states
from tests.domain.strategies import ProgressCase, progress_cases

TODAY = date(2026, 12, 7)
_SETTLED = (StepState.DONE, StepState.SKIPPED)


@given(st.integers(min_value=0, max_value=10_000), st.integers(min_value=1, max_value=500))
def test_sessions_is_the_ceiling_of_the_division(minutes: int, daily_minutes: int) -> None:
    assert sessions(minutes, daily_minutes) == -(-minutes // daily_minutes)

… 88 more lines
```

```
Wrote file successfully: tests/domain/test_properties_progress.py
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_progress_levels.py
oldString:     settled = [
        entry.step.key
        for entry in progress(path, receipts, case.plan.profile.daily_minutes, TODAY).steps
        if entry.state in (StepState.DONE, StepState.SKIPPED)
    ]
newString:     states = expect_states(path, receipts)
    settled = [key for key in keys if states[key] in (StepState.DONE, StepState.SKIPPED)]
```

```
Edited tests/domain/test_properties_progress_levels.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_progress_levels.py
oldString: from tests.domain.strategies import
newString: from tests.domain.oracles import expect_states
from tests.domain.strategies import
```

```
Edited tests/domain/test_properties_progress_levels.py (1 replacement)
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_reach.py
content: """The strategies reach the rare cases that the properties rely on."""

from receipts.domain.gap import Reason
from hypothesis import find

from tests.domain.strategies import GRAPH, Plan, plans


def test_a_removed_prerequisite_gives_a_warning() -> None:
    plan = find(plans(), lambda plan: bool(plan.gap.warnings))

    assert plan.overrides.removed


def test_an_added_skill_gives_an_added_item() -> None:
    find(plans(), lambda plan: any(item.reason is Reason.ADDED for item in plan.gap.items))


def test_a_prerequisite_gives_a_prerequisite_item() -> None:
    find(plans(), lambda plan: any(item.reason is Reason.PREREQUISITE for item in plan.gap.items))
… 15 more lines
```

```
Created file successfully: tests/domain/test_properties_reach.py
```

→ `shell`

```
command: uv run --locked ruff format . ; uv run --locked ruff check --fix . ; uv run --locked mypy; uv run --locked pytest tests/domain -k properties --durations=8 2>&1 | tail -60; ls -a | grep hypo
workdir: ~/projects/proxify-hackathon-2026
timeout: 400000
```

```
454 files left unchanged
E501 Line too long (101 > 100)
 --> tests/domain/test_properties_progress.py:1:101
  |
1 | """Properties of progress (planning spec §6): states, minutes, the ETA, the next step, the counts."""
  |                                                                                                     ^
2 |
3 | from collections import Counter
  |

Found 2 errors (1 fixed, 1 remaining).
Success: no issues found in 443 source files
...............................                                          [100%]
============================= slowest 8 durations ==============================
2.65s call     tests/domain/test_properties_reach.py::test_a_profile_can_cover_a_prerequisite
1.53s call     tests/domain/test_properties_reach.py::test_a_profile_can_earn_a_transfer
0.90s call     tests/domain/test_properties_reach.py::test_a_removed_prerequisite_gives_a_warning
0.88s call     tests/domain/test_properties_progress_levels.py::test_a_diff_splits_the_new_keys_and_carries_only_settled_steps
0.81s call     tests/domain/test_properties_reach.py::test_a_prerequisite_gives_a_prerequisite_item
0.80s call     tests/domain/test_properties_progress.py::test_the_minutes_and_the_eta_follow_the_settled_steps
0.79s call     tests/domain/test_properties_progress.py::test_the_proof_counts_add_up_to_the_unskipped_receipts_on_the_path
0.76s call     tests/domain/test_properties_progress.py::test_more_receipts_never_leave_more_to_do_or_a_later_eta
31 passed, 292 deselected in 20.54s

Exit code: 1
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_progress.py
oldString: """Properties of progress (planning spec §6): states, minutes, the ETA, the next step, the counts."""
newString: """Properties of progress (planning spec §6): states, minutes, the ETA, the next step, counts."""
```

```
Edited tests/domain/test_properties_progress.py (1 replacement)
```

→ `shell`

```
command: uv run --locked ruff format . ; uv run --locked ruff check . ; head -12 tests/domain/test_properties_reach.py; wc -l tests/domain/*propert* tests/domain/oracles.py tests/domain/strategies.py
workdir: ~/projects/proxify-hackathon-2026
```

```
454 files left unchanged
All checks passed!
"""The strategies reach the rare cases that the properties rely on."""

from hypothesis import find

from receipts.domain.gap import Reason
from tests.domain.strategies import GRAPH, Plan, plans


def test_a_removed_prerequisite_gives_a_warning() -> None:
    plan = find(plans(), lambda plan: bool(plan.gap.warnings))

    assert plan.overrides.removed
      97 tests/domain/test_properties_gap.py
      67 tests/domain/test_properties_path.py
      66 tests/domain/test_properties_progress_levels.py
     108 tests/domain/test_properties_progress.py
      35 tests/domain/test_properties_reach.py
      83 tests/domain/oracles.py
     116 tests/domain/strategies.py
     572 total
```

Now mutations.

→ `shell`

```
command: run() { uv run --locked pytest tests/domain -k "properties" -x -q 2>&1 | grep -E "^FAILED|passed|failed" | head -4; }
echo M1; sed -i '' 's/_best_transfer(profile, skill_id, graph, catalog),/None,/' src/receipts/domain/gap.py; git diff --stat -- src | tail -1; run; git checkout -- src
echo M2; sed -i '' 's/        reason = reasons\[skill_id\]/        reason = Reason.GOAL/' src/receipts/domain/gap.py; git diff --stat -- src | tail -1; run; git checkout -- src
echo M3; sed -i '' 's/Step(plan.key, plan.template, _size(plan.template, transfer), transfer, tuple(depends_on))/X/; s/plan.key, plan.template, _size(plan.template, transfer), transfer, tuple(depends_on)/plan.key, plan.template, _size(plan.template, transfer), transfer, ()/' src/receipts/domain/path.py; git diff --stat -- src | tail -1; run; git checkout -- src
echo M4; sed -i '' 's/return StepState.TODO if receipt.proof is Proof.REJECTED else StepState.DONE/return StepState.DONE/' src/receipts/domain/progress.py; git diff --stat -- src | tail -1; run; git checkout -- src
echo M5; sed -i '' 's/return today + timedelta(days=sessions(remaining_minutes, daily_minutes))/return today + timedelta(days=sessions(remaining_minutes, daily_minutes) + 1)/' src/receipts/domain/progress.py; git diff --stat -- src | tail -1; run; git checkout -- src
echo clean; git diff --stat -- src
workdir: ~/projects/proxify-hackathon-2026
timeout: 400000
```

```
M1
 1 file changed, 1 insertion(+), 1 deletion(-)
FAILED tests/domain/test_properties_gap.py::test_an_items_transfer_is_the_best_one_the_profile_earns_or_none
M2
 1 file changed, 1 insertion(+), 1 deletion(-)
FAILED tests/domain/test_properties_gap.py::test_an_items_reason_is_goal_then_added_then_prerequisite
M3
 1 file changed, 1 insertion(+), 1 deletion(-)
FAILED tests/domain/test_properties_path.py::test_each_steps_dependencies_are_exactly_the_ones_the_planning_spec_lists
M4
 1 file changed, 1 insertion(+), 1 deletion(-)
E           # The test always failed when commented parts were varied together.
FAILED tests/domain/test_properties_progress.py::test_each_steps_state_follows_its_receipt_and_the_first_todo_is_next
M5
 1 file changed, 1 insertion(+), 1 deletion(-)
FAILED tests/domain/test_properties_progress.py::test_the_minutes_and_the_eta_follow_the_settled_steps
clean
```

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
```

```
454 files already formatted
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
Success: no issues found in 443 source files
```

→ `shell`

```
command: uv run --locked pytest tests/domain -k properties --durations=0 -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 400000
```

```
...............................                                          [100%]
============================== slowest durations ===============================
2.65s call     tests/domain/test_properties_reach.py::test_a_profile_can_cover_a_prerequisite
1.46s call     tests/domain/test_properties_reach.py::test_a_profile_can_earn_a_transfer
0.93s call     tests/domain/test_properties_reach.py::test_a_removed_prerequisite_gives_a_warning
0.91s call     tests/domain/test_properties_progress_levels.py::test_a_diff_splits_the_new_keys_and_carries_only_settled_steps
0.82s call     tests/domain/test_properties_progress.py::test_the_proof_counts_add_up_to_the_unskipped_receipts_on_the_path
0.80s call     tests/domain/test_properties_progress.py::test_more_receipts_never_leave_more_to_do_or_a_later_eta
0.79s call     tests/domain/test_properties_reach.py::test_a_prerequisite_gives_a_prerequisite_item
0.79s call     tests/domain/test_properties_progress.py::test_the_minutes_and_the_eta_follow_the_settled_steps
0.76s call     tests/domain/test_properties_progress_levels.py::test_a_diff_against_the_paths_own_keys_adds_and_removes_nothing
0.75s call     tests/domain/test_properties_progress.py::test_each_steps_state_follows_its_receipt_and_the_first_todo_is_next
0.74s call     tests/domain/test_properties_progress_levels.py::test_a_proven_level_has_every_step_at_or_below_it_proven
0.74s call     tests/domain/test_properties_progress.py::test_receipts_for_keys_off_the_path_change_nothing
0.74s call     tests/domain/test_properties_progress_levels.py::test_a_skill_proves_every_level_below_its_first_unproven_step
0.66s call     tests/domain/test_properties_reach.py::test_an_added_skill_gives_an_added_item
0.56s call     tests/domain/test_properties_path.py::test_each_steps_dependencies_are_exactly_the_ones_the_planning_spec_lists
0.52s call     tests/domain/test_properties_gap.py::test_the_items_are_in_the_planning_specs_order
0.49s call     tests/domain/test_properties_gap.py::test_each_goal_target_and_added_level_above_the_profile_is_an_item_that_high
0.48s call     tests/domain/test_properties_gap.py::test_each_prerequisite_is_taught_or_already_known_to_level_two
0.48s call     tests/domain/test_properties_gap.py::test_each_item_goes_from_the_profiles_level_to_a_higher_target
0.47s call     tests/domain/test_properties_path.py::test_the_path_ignores_the_order_of_the_gaps_items
0.45s call     tests/domain/test_properties_path.py::test_a_transfer_shortens_only_the_first_two_levels
0.44s call     tests/domain/test_properties_path.py::test_each_item_has_steps_at_every_level_it_needs_and_no_other_skill_has_any
0.44s call     tests/domain/test_properties_path.py::test_each_step_depends_only_on_earlier_steps
0.44s call     tests/domain/test_properties_gap.py::test_an_items_transfer_is_the_best_one_the_profile_earns_or_none
0.44s call     tests/domain/test_properties_gap.py::test_an_items_reason_is_goal_then_added_then_prerequisite
0.44s call     tests/domain/test_properties_gap.py::test_each_prerequisite_of_a_covered_skill_is_an_item_or_covered
0.43s call     tests/domain/test_properties_path.py::test_step_keys_are_unique
0.42s call     tests/domain/test_properties_gap.py::test_a_removed_skill_is_neither_an_item_nor_covered
```

… 5 more lines

→ `shell`

```
command: uv run --locked pytest
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  2%]
........................................................................ [  4%]
........................................................................ [  6%]
........................................................................ [  8%]
........................................................................ [ 10%]
........................................................................ [ 12%]
........................................................................ [ 14%]
........................................................................ [ 16%]
........................................................................ [ 18%]
........................................................................ [ 20%]
........................................................................ [ 22%]
........................................................................ [ 24%]
........................................................................ [ 26%]
........................................................................ [ 28%]
........................................................................ [ 30%]
........................................................................ [ 32%]
........................................................................ [ 34%]
........................................................................ [ 36%]
........................................................................ [ 39%]
........................................................................ [ 41%]
........................................................................ [ 43%]
........................................................................ [ 45%]
........................................................................ [ 47%]
........................................................................ [ 49%]
........................................................................ [ 51%]
........................................................................ [ 53%]
........................................................................ [ 55%]
........................................................................ [ 57%]
........................................................................ [ 59%]
........................................................................ [ 61%]
```

… 20 more lines

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  2%]
........................................................................ [  4%]
........................................................................ [  6%]
........................................................................ [  8%]
........................................................................ [ 10%]
........................................................................ [ 12%]
........................................................................ [ 14%]
........................................................................ [ 16%]
........................................................................ [ 18%]
........................................................................ [ 20%]
........................................................................ [ 22%]
........................................................................ [ 24%]
........................................................................ [ 26%]
........................................................................ [ 28%]
........................................................................ [ 30%]
........................................................................ [ 32%]
........................................................................ [ 34%]
........................................................................ [ 36%]
........................................................................ [ 39%]
........................................................................ [ 41%]
........................................................................ [ 43%]
........................................................................ [ 45%]
........................................................................ [ 47%]
........................................................................ [ 49%]
........................................................................ [ 51%]
........................................................................ [ 53%]
........................................................................ [ 55%]
........................................................................ [ 57%]
........................................................................ [ 59%]
........................................................................ [ 61%]
```

… 20 more lines

→ `shell`

```
command: uv run --locked python -m scripts.guards; uv sync --locked; ls -a | grep -i hypo; git status --short
workdir: ~/projects/proxify-hackathon-2026
```

```
guards: 576 files checked.
Resolved 46 packages in 5ms
Checked 44 packages in 1ms
 M tests/domain/strategies.py
 M tests/domain/test_properties_gap.py
 M tests/domain/test_properties_path.py
 M tests/domain/test_properties_progress.py
 M tests/domain/test_properties_progress_levels.py
?? tests/domain/oracles.py
?? tests/domain/test_properties_reach.py
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/.git/MSG_S9C_3
content: test(domain): compute the gap's and the path's rules in the test

The gap properties now check each target and added level, the reason of
every item, the prerequisites of covered skills, and the transfer
itself, computed from the catalog's analogues by rule 4. The path's
depends_on is compared exactly with what the planning spec's
"Dependencies" lists, worked out in tests/domain/oracles.py.

Decision: D4
```

```
Created file successfully: .git/MSG_S9C_3
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/.git/MSG_S9C_4
content: test(domain): compute progress from the receipts, and reach rare cases

Receipts are drawn for keys off the path too, and progress must be the
same without them. Each step's state, the done and remaining minutes,
the exact ETA and the carried steps are checked against §6's State rule
worked out in the test. test_properties_reach.py uses hypothesis.find to
show that the strategies produce a warning, an ADDED item, a
PREREQUISITE item, a covered prerequisite and a transfer.

Decision: D4
```

```
Created file successfully: .git/MSG_S9C_4
```

→ `shell`

```
command: git add tests/domain && git commit -F .git/MSG_S9C_3 -- tests/domain/oracles.py tests/domain/test_properties_gap.py tests/domain/test_properties_path.py && git commit -F .git/MSG_S9C_4 -- tests/domain/strategies.py tests/domain/test_properties_progress.py tests/domain/test_properties_progress_levels.py tests/domain/test_properties_reach.py; git status --short; git log --oneline | head -3; uv run --quiet --script scripts/githooks/commit_msg.py --range e93f363..HEAD; echo hook=$?
workdir: ~/projects/proxify-hackathon-2026
```

```
[s9 b3c86a2] test(domain): compute the gap's and the path's rules in the test
 3 files changed, 123 insertions(+), 13 deletions(-)
 create mode 100644 tests/domain/oracles.py
[s9 55fa5c4] test(domain): compute progress from the receipts, and reach rare cases
 4 files changed, 91 insertions(+), 53 deletions(-)
 create mode 100644 tests/domain/test_properties_reach.py
55fa5c4 test(domain): compute progress from the receipts, and reach rare cases
b3c86a2 test(domain): compute the gap's and the path's rules in the test
e93f363 docs(specs): restate the planning rules in full as properties
commit-msg: checked 2 commits
hook=0
```

The properties now match `e93f363`, and Hypothesis found no counterexample. Every rare case is reachable with the packaged data, and nothing is pushed.

- **Commits:** `b3c86a2` adds the gap and path properties and `tests/domain/oracles.py`. `55fa5c4` adds the progress properties, off-path receipts and `test_properties_reach.py`. Both end with `Decision: D4`, and the commit-msg check over `e93f363..HEAD` exits 0.
- **Gates:**
  - `uv sync --locked`, `ruff format --check`, `ruff check` and `mypy` all pass.
  - `pytest`: 3506 passed, 12 deselected.
  - `GITHUB_ACTIONS=true pytest`: 3506 passed, 12 deselected.
  - Guards: "576 files checked".
  - There is no `.hypothesis/` in the repository.
- **Time:** the 31 property and reach tests take about 20s (22 properties about 13s, reach about 6s).
- **Mutations:** each was reverted, and `git diff -- src` is empty.
  - **`compute_gap` never transfers:** caught by `test_an_items_transfer_is_the_best_one_the_profile_earns_or_none`.
  - **Every item labelled GOAL:** caught by `test_an_items_reason_is_goal_then_added_then_prerequisite`.
  - **`depends_on` emptied:** caught by `test_each_steps_dependencies_are_exactly_the_ones_the_planning_spec_lists`.
  - **Rejected receipt marked DONE:** caught by `test_each_steps_state_follows_its_receipt_and_the_first_todo_is_next`.
  - **ETA off by one day:** caught by `test_the_minutes_and_the_eta_follow_the_settled_steps`.
- **Reach:** `hypothesis.find` produced all five cases: a warning, an ADDED item, a PREREQUISITE item, a covered prerequisite and a transfer.
- **Tie rule:** §4's tie wording ("the `from` skill whose name sorts first") doesn't say whether names are casefolded, so I didn't stop to ask, because no tie can occur in the packaged data. I checked every pair of analogues into the same skill, at every combination of levels 3 to 5. No two give the same effective discount, so casefolded and raw ordering never differ. The oracle uses casefolded names, as `gap.py` does. If you add analogues, a tie could arise and the spec should say which ordering applies.
- **Extra checks:** the old "depends only on earlier steps" check stays alongside the exact one. The step-state test also checks that at most one step is NEXT and that every step before it is DONE or SKIPPED.

**User**

> The S9c review, round 2, found two more gaps. Its nit is fixed in the spec. I amended architecture §7 in `3525d9d` (HEAD); read its diff. The same rules apply. Commit as `test(domain): …`, ending with `Decision: D4`.
>
> 1. **Exact targets.** A target is checked only from below, so a `compute_gap` that adds 1 to every goal target passes every property.
>    - Add `expect_targets` to `tests/domain/oracles.py`. It computes rules 1 and 2 of planning §4 in their own words, with the work queue: the largest of the goal's target, the added level, and `min(2, t)` for each dependent with target `t`, with removed skills dropped.
>    - Compare each item's target exactly.
> 2. **`required_by`.** A PREREQUISITE item lists, sorted by name, the skills among the targets, covered ones included, that name it as a prerequisite. Every other item lists none. If "sorted by name" leaves open whether names are casefolded, follow what `gap.py` does, and say so in your report.
> 3. **Reach.** `hypothesis.find` defaults to 2,000 examples, 20 times the properties' 100.
>    - Pass `settings=settings(max_examples=100)` to each `find`, so a reach test fails when the properties' own budget wouldn't see the case.
>    - Add the case "a covered skill that has a prerequisite".
>    - If a case isn't reached within 100, don't raise the budget. Stop and report it: I'll decide whether the strategies should weight toward it.
>
> **Mutations to show,** each reverted, with `git diff -- src` empty:
> - every goal target +1;
> - `required_by` filled for a GOAL item;
> - `required_by` sorted backwards.
>
> Run every gate, including the guard. Check that there is no `.hypothesis/`. After committing, run `uv run --quiet --script scripts/githooks/commit_msg.py --range 3525d9d..HEAD`.
>
> Report in under 12 lines:
> - the commit;
> - the gates and the test count;
> - the time;
> - the mutations and what caught each;
> - each reach case's result within 100 examples.

→ `shell`

```
command: git show 3525d9d -- docs | head -120; git status --short; git log --oneline | head -2
workdir: ~/projects/proxify-hackathon-2026
```

```
commit 3525d9db91ec6a00d749560fe781798b5527791f
Author: jkrs <<email>>
Date:   Tue Dec 8 17:25:52 2026 +0200

    docs(specs): pin each gap target exactly, and hold reach to 100 runs
    
    The S9c review found that a gap target was checked only from below, so
    a gap that raised every target passed, and that required_by went
    unchecked. Section 7 now has the test compute each target with rules 1
    and 2's work queue, and check required_by. The reach tests use the
    properties' own budget of 100 examples, reach a covered skill with a
    prerequisite, and name the transfer tie the data can't produce.
    
    Decision: D4

diff --git a/docs/specs/2026-12-06-receipts-architecture.md b/docs/specs/2026-12-06-receipts-architecture.md
index 99355f7..4fae830 100644
--- a/docs/specs/2026-12-06-receipts-architecture.md
+++ b/docs/specs/2026-12-06-receipts-architecture.md
@@ -1053,8 +1053,12 @@ overwriting the file, and a missing folder; no goal; and an empty path.
   - **Gap** (planning §4):
     - each item's `current` is the profile's level and its `target` is above it; no skill is in
       two items, nor in both the items and `covered`; a removed skill is in neither;
-    - **targets:** each goal target, and each added skill's level, above the profile's level and
-      not removed, is an item whose target is at least that level;
+    - **targets:** each item's target is exactly the one rules 1 and 2 give, computed in the test
+      with their work queue: the largest of the goal's target, the added level, and `min(2, t)`
+      for each dependent with target `t`; and each goal target, and each added skill's level,
+      above the profile's level and not removed, is an item;
+    - **required_by:** a PREREQUISITE item lists, sorted by name, the skills among the targets
```

… 23 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_reach.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/test_properties_reach.py, lines 1-35
1: """The strategies reach the rare cases that the properties rely on."""
2: 
3: from hypothesis import find
4: 
5: from receipts.domain.gap import Reason
6: from tests.domain.strategies import GRAPH, Plan, plans
7: 
8: 
9: def test_a_removed_prerequisite_gives_a_warning() -> None:
10:     plan = find(plans(), lambda plan: bool(plan.gap.warnings))
11: 
12:     assert plan.overrides.removed
13: 
14: 
15: def test_an_added_skill_gives_an_added_item() -> None:
16:     find(plans(), lambda plan: any(item.reason is Reason.ADDED for item in plan.gap.items))
17: 
18: 
19: def test_a_prerequisite_gives_a_prerequisite_item() -> None:
20:     find(plans(), lambda plan: any(item.reason is Reason.PREREQUISITE for item in plan.gap.items))
21: 
22: 
23: def test_a_profile_can_cover_a_prerequisite() -> None:
24:     def covers_a_prerequisite(plan: Plan) -> bool:
25:         return any(
26:             prerequisite.skill_id in plan.gap.covered
27:             for item in plan.gap.items
28:             for prerequisite in GRAPH.prerequisites(item.skill_id)
29:         )
```

… 6 more lines

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/oracles.py
oldString: def _list_keys(
newString: def expect_targets(goal: Goal, overrides: GapOverrides) -> dict[int, int]:
    """Planning §4 rules 1 and 2: every target, covered ones included, after the work queue."""
    targets = dict(goal.targets)
    for skill_id, level in overrides.added.items():
        targets[skill_id] = max(targets.get(skill_id, 0), level)
    targets = {skill_id: level for skill_id, level in targets.items() if skill_id not in overrides.removed}
    queue = deque(targets)
    while queue:
        skill_id = queue.popleft()
        for prerequisite in GRAPH.prerequisites(skill_id):
            if prerequisite.skill_id in overrides.removed:
                continue
            need = min(2, targets[skill_id])
            if need > targets.get(prerequisite.skill_id, 0):
                targets[prerequisite.skill_id] = need
                queue.append(prerequisite.skill_id)
    return targets


def expect_required_by(targets: Mapping[int, int], skill_id: int) -> tuple[int, ...]:
… 10 more lines
```

```
Edited tests/domain/oracles.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/oracles.py
oldString: from collections.abc import Mapping

from receipts.domain.gap import Gap, GapItem, Transfer
from receipts.domain.path import LearningPath
from receipts.domain.profile import Profile
newString: from collections import deque
from collections.abc import Mapping

from receipts.domain.gap import Gap, GapItem, GapOverrides, Transfer
from receipts.domain.path import LearningPath
from receipts.domain.profile import Goal, Profile
```

```
Edited tests/domain/oracles.py (1 replacement)
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py
limit: 60
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py, lines 1-60
1: """Properties of the gap (planning spec §4), checked on generated profiles, goals and overrides."""
2: 
3: from hypothesis import given
4: 
5: from receipts.domain.gap import Reason
6: from tests.domain.oracles import expect_transfer
7: from tests.domain.strategies import GRAPH, Plan, plans
8: 
9: _REASON_ORDER = (Reason.GOAL, Reason.ADDED, Reason.PREREQUISITE)
10: 
11: 
12: @given(plans())
13: def test_each_item_goes_from_the_profiles_level_to_a_higher_target(plan: Plan) -> None:
14:     for item in plan.gap.items:
15:         assert item.current == plan.profile.level(item.skill_id)
16:         assert item.target > item.current
17: 
18: 
19: @given(plans())
20: def test_no_skill_is_in_two_places(plan: Plan) -> None:
21:     gap = plan.gap
22:     placed = [item.skill_id for item in gap.items] + list(gap.covered)
23: 
24:     assert len(placed) == len(set(placed))
25: 
26: 
27: @given(plans())
28: def test_a_removed_skill_is_neither_an_item_nor_covered(plan: Plan) -> None:
29:     gap = plan.gap
```

… 32 more lines

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py
oldString:         assert items[skill_id].target >= level


newString:         assert items[skill_id].target >= level


@given(plans())
def test_each_items_target_is_exactly_the_one_the_work_queue_gives(plan: Plan) -> None:
    targets = expect_targets(plan.gap.goal, plan.overrides)

    assert {item.skill_id: item.target for item in plan.gap.items} == {
        skill_id: target
        for skill_id, target in targets.items()
        if target > plan.profile.level(skill_id)
    }
    assert set(plan.gap.covered) == {
        skill_id for skill_id, target in targets.items() if target <= plan.profile.level(skill_id)
    }


@given(plans())
def test_only_a_prerequisite_item_lists_the_targets_that_need_it(plan: Plan) -> None:
    targets = expect_targets(plan.gap.goal, plan.overrides)
… 9 more lines
```

```
Edited tests/domain/test_properties_gap.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_gap.py
oldString: from tests.domain.oracles import expect_transfer
newString: from tests.domain.oracles import expect_required_by, expect_targets, expect_transfer
```

```
Edited tests/domain/test_properties_gap.py (1 replacement)
```

Reach tests.

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_properties_reach.py
content: """The strategies reach, within the properties' own 100 examples, the rare cases they rely on."""

from collections.abc import Callable

from hypothesis import find, settings

from receipts.domain.gap import Reason
from tests.domain.strategies import GRAPH, Plan, plans

_BUDGET = settings(max_examples=100)


def _reach(condition: Callable[[Plan], bool]) -> Plan:
    return find(plans(), condition, settings=_BUDGET)


def test_a_removed_prerequisite_gives_a_warning() -> None:
    plan = _reach(lambda plan: bool(plan.gap.warnings))

    assert plan.overrides.removed
… 28 more lines
```

```
Wrote file successfully: tests/domain/test_properties_reach.py
```

→ `shell`

```
command: uv run --locked ruff format . ; uv run --locked ruff check . ; uv run --locked mypy; uv run --locked pytest tests/domain -k properties -q --durations=6
workdir: ~/projects/proxify-hackathon-2026
timeout: 400000
```

```
454 files left unchanged
All checks passed!
Success: no issues found in 443 source files
..................................                                       [100%]
============================= slowest 6 durations ==============================
4.07s call     tests/domain/test_properties_reach.py::test_a_profile_can_cover_a_prerequisite
3.51s call     tests/domain/test_properties_reach.py::test_a_covered_skill_can_have_a_prerequisite
2.53s call     tests/domain/test_properties_reach.py::test_a_profile_can_earn_a_transfer
2.37s call     tests/domain/test_properties_reach.py::test_a_prerequisite_gives_a_prerequisite_item
1.96s call     tests/domain/test_properties_reach.py::test_a_removed_prerequisite_gives_a_warning
0.91s call     tests/domain/test_properties_progress_levels.py::test_a_diff_splits_the_new_keys_and_carries_only_settled_steps
```

→ `shell`

```
command: run() { uv run --locked pytest tests/domain -k "properties" -q 2>&1 | grep -E "^FAILED|passed|failed" | head -6; }
echo M1; sed -i '' 's/    targets = dict(goal.targets)/    targets = {k: v + 1 for k, v in goal.targets.items()}/' src/receipts/domain/gap.py; git diff --stat -- src | tail -1; run; git checkout -- src
echo M2; sed -i '' 's/dependents = required_by.get(skill_id, set()) if reason is Reason.PREREQUISITE else set()/dependents = required_by.get(skill_id, set())/' src/receipts/domain/gap.py; git diff --stat -- src | tail -1; run; git checkout -- src
echo M3; sed -i '' 's/tuple(sorted(dependents, key=name_key)),/tuple(sorted(dependents, key=name_key, reverse=True)),/' src/receipts/domain/gap.py; git diff --stat -- src | tail -1; run; git checkout -- src
echo clean; git diff --stat -- src
workdir: ~/projects/proxify-hackathon-2026
timeout: 400000
```

```
M1
 1 file changed, 1 insertion(+), 1 deletion(-)
FAILED tests/domain/test_properties_gap.py::test_each_items_target_is_exactly_the_one_the_work_queue_gives
M2
 1 file changed, 1 insertion(+), 1 deletion(-)
FAILED tests/domain/test_properties_gap.py::test_only_a_prerequisite_item_lists_the_targets_that_need_it
M3
 1 file changed, 1 insertion(+), 1 deletion(-)
FAILED tests/domain/test_properties_gap.py::test_only_a_prerequisite_item_lists_the_targets_that_need_it
clean
```

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
```

```
454 files already formatted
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
Success: no issues found in 443 source files
```

→ `shell`

```
command: uv run --locked pytest
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  2%]
........................................................................ [  4%]
........................................................................ [  6%]
........................................................................ [  8%]
........................................................................ [ 10%]
........................................................................ [ 12%]
........................................................................ [ 14%]
........................................................................ [ 16%]
........................................................................ [ 18%]
........................................................................ [ 20%]
........................................................................ [ 22%]
........................................................................ [ 24%]
........................................................................ [ 26%]
........................................................................ [ 28%]
........................................................................ [ 30%]
........................................................................ [ 32%]
........................................................................ [ 34%]
........................................................................ [ 36%]
........................................................................ [ 38%]
........................................................................ [ 41%]
........................................................................ [ 43%]
........................................................................ [ 45%]
........................................................................ [ 47%]
........................................................................ [ 49%]
........................................................................ [ 51%]
........................................................................ [ 53%]
........................................................................ [ 55%]
........................................................................ [ 57%]
........................................................................ [ 59%]
........................................................................ [ 61%]
```

… 20 more lines

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  2%]
........................................................................ [  4%]
........................................................................ [  6%]
........................................................................ [  8%]
........................................................................ [ 10%]
........................................................................ [ 12%]
........................................................................ [ 14%]
........................................................................ [ 16%]
........................................................................ [ 18%]
........................................................................ [ 20%]
........................................................................ [ 22%]
........................................................................ [ 24%]
........................................................................ [ 26%]
........................................................................ [ 28%]
........................................................................ [ 30%]
........................................................................ [ 32%]
........................................................................ [ 34%]
........................................................................ [ 36%]
........................................................................ [ 38%]
........................................................................ [ 41%]
........................................................................ [ 43%]
........................................................................ [ 45%]
........................................................................ [ 47%]
........................................................................ [ 49%]
........................................................................ [ 51%]
........................................................................ [ 53%]
........................................................................ [ 55%]
........................................................................ [ 57%]
........................................................................ [ 59%]
........................................................................ [ 61%]
```

… 20 more lines

→ `shell`

```
command: uv run --locked python -m scripts.guards; uv sync --locked; ls -a | grep -i hypo; wc -l tests/domain/oracles.py tests/domain/test_properties_gap.py; git status --short
workdir: ~/projects/proxify-hackathon-2026
```

```
guards: 576 files checked.
Resolved 46 packages in 5ms
Checked 44 packages in 1ms
     115 tests/domain/oracles.py
     121 tests/domain/test_properties_gap.py
     236 total
 M tests/domain/oracles.py
 M tests/domain/test_properties_gap.py
 M tests/domain/test_properties_reach.py
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/.git/MSG_S9C_5
content: test(domain): pin gap targets and required_by, hold reach to 100 runs

oracles.py now computes every target with rules 1 and 2's work queue,
and the dependents of a prerequisite sorted by casefolded name, as
gap.py sorts them. The gap properties compare each item's target
exactly, the covered skills, and required_by, empty unless the item is
a PREREQUISITE. The reach tests pass find the properties' own budget of
100 examples, and add a covered skill that has a prerequisite.

Decision: D4
```

```
Created file successfully: .git/MSG_S9C_5
```

→ `shell`

```
command: git commit -F .git/MSG_S9C_5 -- tests/domain/oracles.py tests/domain/test_properties_gap.py tests/domain/test_properties_reach.py; git status --short; uv run --quiet --script scripts/githooks/commit_msg.py --range 3525d9d..HEAD; echo hook=$?; ls -a | grep -i hypo
workdir: ~/projects/proxify-hackathon-2026
```

```
[s9 e03dd5f] test(domain): pin gap targets and required_by, hold reach to 100 runs
 3 files changed, 79 insertions(+), 12 deletions(-)
commit-msg: checked 1 commit
hook=0

Exit code: 1
```

Both gaps are closed in `e03dd5f`, with no counterexample, and all six reach cases are found within 100 examples. Nothing is pushed.

- **Gates:**
  - `uv sync --locked`, `ruff format --check`, `ruff check` and `mypy` all pass.
  - `pytest`: 3509 passed, 12 deselected.
  - `GITHUB_ACTIONS=true pytest`: 3509 passed, 12 deselected.
  - Guards: "576 files checked".
  - The commit-msg check over `3525d9d..HEAD` exits 0, and the repository has no `.hypothesis/`.
- **Time:** the 34 property and reach tests take about 25s. The reach tests alone take about 14s, up from 6s, now that each `find` is held to 100 examples.
- **Targets and `required_by`:** `expect_targets` and `expect_required_by` in `tests/domain/oracles.py` implement the checks. Dependents are sorted by casefolded name, as `gap.py` does. Besides each item's exact target, the test checks that the items and covered skills together are exactly the computed targets.
- **Mutations:** each was reverted, and `git diff -- src` is empty.
  - **Every goal target +1:** caught only by `test_each_items_target_is_exactly_the_one_the_work_queue_gives`. The older "at least" checks stay green, as you said.
  - **`required_by` filled for a GOAL item:** caught by `test_only_a_prerequisite_item_lists_the_targets_that_need_it`.
  - **`required_by` sorted backwards:** caught by the same test.
- **Reach, each in one `find` with `max_examples=100`:**
  - a removed prerequisite gives a warning: reached;
  - an ADDED item: reached;
  - a PREREQUISITE item: reached;
  - a covered prerequisite: reached;
  - a covered skill that has a prerequisite: reached;
  - an item with a transfer: reached.
