# Review S4 range

reviewer · anthropic/claude-opus-5-5 · 2026-12-07 10:48 UTC · parent: 15-continuing-a-stalled-plan-from-prior-session.md

**User**

> You are a subagent spawned by another session.
> Review this commit range: bfe3f76..c6a85e1 (21 commits: `8127438` closes S3 by ticking its boxes and refreshing the work log; the other 20 build slice S4 of `docs/plans/2026-12-06-receipts-build.md`).
>
> S4's specs: architecture §1–3, §5, §6 and §7; planning §7; evidence §1 (only the part S4 builds: `GitRepo.discover`, `head`, `remote_url`, `NotAGitRepoError`). Ruling 19 in the plan says what the planner settled before S4.
>
> The working tree has uncommitted planner edits to three spec files (`docs/specs/2026-12-06-receipts-{architecture,evidence,planning}.md`). They are the draft spec for slice S5b and are out of scope. Read every spec and the plan as committed, with `git show c6a85e1:<path>`, not from the working tree. The gates are not affected by those edits, so run them in the working tree as usual.
>
> The builder reported these deviations and choices that the spec doesn't cover. The planner rules on them in parallel. Judge each one: either "accept" (say what the spec should state), or report it as a finding with the change the code needs.
> 1. A public `GitRepo.run(*args, check=True)` that the spec doesn't define; a missing git is detected with `shutil.which("git")`.
> 2. `discover` raises `NotAGitRepoError` when the start isn't a directory (the spec is silent).
> 3. `PlanInputs.to_json` passes int ids to `json.dumps(sort_keys=True)`, so keys sort numerically ("9" before "61"). Planning §7 doesn't say which order, and the fingerprint depends on it.
> 4. `describe_change`, kind 7: changed levels first, then dropped skills, each in casefolded order (the spec doesn't say whether the two merge by name).
> 5. `Repos.list_for` sorts by the expanded `Path`, not the stored `~/…` text.
> 6. Schema v1 rewrapped to 100 columns, with the spec's `--` comments dropped.
> 7. `profile show` with no skills prints a table with only its header.
> 8. CLI tests squash whitespace and drop table rules, run at `COLUMNS=1000` where architecture §7 says 200, and the goldens in `tests/cli/golden/*.txt` were generated from the code's output (the builder checked them against the spec's numbers).
> 9. `MAYA_SKILLS` moved to `tests/personas.py`.
> 10. The `main` callback's version parameter is named `_version`.
> 11. The per-commit gates for commits 14–16 of the build ran with later CLI tests deselected.
> 12. A mutation survivor: flipping the sign of `item.target` in the path heap key still passes the flow test; S3's domain tests catch it.
>
> Report every finding by severity, nits included, as your instructions say, and approve only with zero findings and every gate passing.

→ `shell`

```
command: git log --format='%h %s%n%(trailers)' bfe3f76..c6a85e1; git diff --stat bfe3f76..c6a85e1
workdir: ~/projects/proxify-hackathon-2026
```

```
c6a85e1 test: share the blank_maya and plain_folder_in_cwd fixtures
Decision: D3

d3d7457 refactor(service): document the unknown-profile error helper
Decision: D3

ae915cb refactor(domain): build describe_change from one helper
Decision: D10

8f41a49 test(cli): run the whole flow of the architecture spec
Decision: D3
Decision: D10

b2244dd feat(cli): list goals, show the gap and show the replanned path
Decision: D3
Decision: D10

7ddd24f feat(cli): link a practice repository
Decision: D3
Decision: D11

fa47ec3 feat(cli): add the session boundary, global options and profile commands
Decision: D3
Decision: D11

97ebf7b refactor(cli): turn render.py into a package
Decision: D3

f1a3275 feat(service): change the gap and replan the path when inputs change
Decision: D3
```

… 110 more lines

→ `shell`

```
command: uv run --locked ruff format --check . ; echo "EXIT $?"; uv run --locked ruff check . ; echo "EXIT $?"; uv run --locked mypy; echo "EXIT $?"
workdir: ~/projects/proxify-hackathon-2026
```

```
error: Permission denied: shell
```

→ `shell`

```
command: uv run --locked pytest -q; echo "EXIT $?"; GITHUB_ACTIONS=true uv run --locked pytest -q; echo "EXIT $?"
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
error: Permission denied: shell
```

→ `shell`

```
command: uv run --quiet --script scripts/githooks/commit_msg.py --range bfe3f76..c6a85e1; echo "EXIT $?"
workdir: ~/projects/proxify-hackathon-2026
```

```
error: Permission denied: shell
```

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
```

```
154 files already formatted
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
Success: no issues found in 143 source files
```

→ `shell`

```
command: uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  8%]
........................................................................ [ 17%]
........................................................................ [ 26%]
........................................................................ [ 35%]
........................................................................ [ 44%]
........................................................................ [ 53%]
........................................................................ [ 62%]
........................................................................ [ 71%]
........................................................................ [ 80%]
........................................................................ [ 89%]
........................................................................ [ 98%]
.........                                                                [100%]
```

→ `shell`

```
command: uv run --quiet --script scripts/githooks/commit_msg.py --range bfe3f76..c6a85e1
workdir: ~/projects/proxify-hackathon-2026
```

```
commit-msg: checked 21 commits
```

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  8%]
........................................................................ [ 17%]
........................................................................ [ 26%]
........................................................................ [ 35%]
........................................................................ [ 44%]
........................................................................ [ 53%]
........................................................................ [ 62%]
........................................................................ [ 71%]
........................................................................ [ 80%]
........................................................................ [ 89%]
........................................................................ [ 98%]
.........                                                                [100%]
```

→ `shell`

```
command: git show c6a85e1:docs/plans/2026-12-06-receipts-build.md
workdir: ~/projects/proxify-hackathon-2026
```

```
---
status: in-progress
date: 2026-12-06
prd: ../prds/receipts.prd.md
specs: ../specs/
---

# receipts: build plan

**Goal:** ship receipts by **Wed 9 Dec 09:00 CET**: the five core capabilities on video, the
examiner with visible failure handling, and as many extensions as fit. Day 3 was Sun 6 Dec, day 4
is Mon 7 Dec, and day 5 is Tue 8 Dec.

## Constraints

- These are hackathon rules, so they are hard:
  - never rewrite history;
  - no secrets, personal data or another codebase's content in the repo or the logs;
  - every decision is logged before or with its first commit, and tagged with `Decision: Dn`;
  - Python only.
- The work log must stay **under 200 lines**, and `/check` counts them. Entries stay at about 12
  lines, each "Commits" list stays on one line, and each "Looking back" gets one line.
- Every command must work without an LLM key.
- **Model split** (the owner's standing rule): the PRD, specs, plan and reviews come from the
  strongest model (Opus 5.5). Each slice is built by Sonnet 5.5 with **fresh context**. When a spec
  is ambiguous, the builder stops and flags it instead of guessing. One-line fixes go to Haiku 5.5.

## How a slice is run

1. **Build.** The planning session launches a Sonnet 5.5 subagent with fresh context and the
```

… 313 more lines

→ `shell`

```
command: git show c6a85e1:docs/specs/2026-12-06-receipts-architecture.md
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
  errors.py                ReceiptsError(message, hint), which each layer subclasses where it raises; format_path(), mask_home()
  domain/                  pure: types and rules, no IO, no clock (callers pass `today`)
    skills.py              Skill, SkillGraph, slug(), Prerequisite, UnknownSkillError
    profile.py             Profile, SkillLevel, Goal, GoalKind, LEVEL_NAMES, RepoLink
    catalog.py             Catalog, GoalTemplate, Analogue, StepTemplate, Requirement, generic_step(), UnknownGoalError
    gap.py                 GapOverrides, Transfer, GapItem, Gap, compute_gap()
    path.py                Step, LearningPath, plan_path()
    progress.py            Proof, StepState, ReceiptView, StepProgress, Progress, PathDiff, progress(), path_diff(), eta(), sessions()
````

… 668 more lines

→ `shell`

```
command: git show c6a85e1:docs/specs/2026-12-06-receipts-planning.md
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

… 791 more lines

→ `shell`

```
command: git show c6a85e1:docs/specs/2026-12-06-receipts-evidence.md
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

… 424 more lines

→ `shell`

```
command: git status --short
workdir: ~/projects/proxify-hackathon-2026
```

```
 M docs/specs/2026-12-06-receipts-architecture.md
 M docs/specs/2026-12-06-receipts-evidence.md
 M docs/specs/2026-12-06-receipts-planning.md
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/evidence/git.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/evidence/git.py, lines 1-77
1: """Reading git: the repository around a folder, its HEAD and its remote."""
2: 
3: import re
4: import shutil
5: import subprocess
6: from dataclasses import dataclass
7: from pathlib import Path
8: from typing import Self
9: from urllib.parse import urlsplit
10: 
11: from receipts.errors import ReceiptsError, format_path, mask_home
12: 
13: _SCP_ADDRESS = re.compile(r"(?:[^@/:]+@)?[^@/:]+:.*")
14: 
15: 
16: class NotAGitRepoError(ReceiptsError):
17:     """A folder that no git repository contains."""
18: 
19:     def __init__(self, start: Path) -> None:
20:         super().__init__(
21:             f"{format_path(start)} is not inside a git repository.",
22:             "Run git init there, or pass a path inside a repository.",
23:         )
24:         self.start = start
25: 
26: 
27: @dataclass(frozen=True, slots=True)
28: class GitRepo:
29:     """A git repository, read through the git binary."""
```

… 48 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/errors.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/errors.py, lines 1-25
1: """The error every layer raises for a problem the user can fix, and how paths are shown."""
2: 
3: from pathlib import Path
4: 
5: 
6: class ReceiptsError(Exception):
7:     """A failure with a message for the user and an optional hint at how to fix it."""
8: 
9:     def __init__(self, message: str, hint: str | None = None) -> None:
10:         super().__init__(message)
11:         self.message = message
12:         self.hint = hint
13: 
14: 
15: def format_path(path: Path) -> str:
16:     """Return the path with the home directory shown as `~`, so no screen shows a user name."""
17:     home = Path.home()
18:     if path.is_relative_to(home):
19:         return str(Path("~", path.relative_to(home)))
20:     return str(path)
21: 
22: 
23: def mask_home(text: str) -> str:
24:     """Return the text with every home directory path replaced by `~`."""
25:     return text.replace(str(Path.home()), "~")
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/replan.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/replan.py, lines 1-118
1: """What a path was planned from, and how to say what changed between two plans."""
2: 
3: import hashlib
4: import json
5: from collections.abc import Callable, Iterable, Mapping
6: from dataclasses import dataclass
7: from typing import Self
8: 
9: from receipts.domain.catalog import Catalog
10: from receipts.domain.gap import GapOverrides
11: from receipts.domain.profile import Goal, Profile
12: from receipts.domain.skills import SkillGraph
13: 
14: 
15: @dataclass(frozen=True, slots=True)
16: class PlanInputs:
17:     """Everything a path depends on: the goal, the overrides, the profile's levels, the catalog."""
18: 
19:     goal_key: str
20:     goal_title: str
21:     targets: Mapping[int, int]
22:     added: Mapping[int, int]
23:     removed: frozenset[int]
24:     levels: Mapping[int, int]
25:     catalog_version: str
26: 
27:     def to_json(self) -> str:
28:         """Return the inputs as JSON with sorted keys, so equal inputs give equal text."""
29:         return json.dumps(
```

… 89 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/profile.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/profile.py, lines 1-64
1: """A learner's profile and the goal they work toward."""
2: 
3: from collections.abc import Mapping
4: from dataclasses import dataclass
5: from enum import StrEnum, auto
6: from pathlib import Path
7: 
8: LEVEL_NAMES = {1: "Basics", 2: "Working", 3: "Practitioner", 4: "Advanced", 5: "Expert"}
9: 
10: 
11: class GoalKind(StrEnum):
12:     """Where a goal comes from."""
13: 
14:     ROLE = auto()
15:     PROJECT = auto()
16:     STACK = auto()
17: 
18: 
19: @dataclass(frozen=True, slots=True)
20: class Goal:
21:     """What to learn: a target level for each skill, in order."""
22: 
23:     kind: GoalKind
24:     key: str
25:     title: str
26:     targets: Mapping[int, int]
27: 
28: 
29: @dataclass(frozen=True, slots=True)
```

… 35 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/store/db.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/store/db.py, lines 1-82
1: """The SQLite connection, its migrations and the timestamp format."""
2: 
3: import sqlite3
4: from datetime import UTC, datetime
5: from pathlib import Path
6: 
7: SCHEMA_V1 = """
8: CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
9: CREATE TABLE profiles (
10:   id INTEGER PRIMARY KEY, handle TEXT NOT NULL UNIQUE,
11:   experience_years REAL NOT NULL DEFAULT 0,
12:   daily_minutes INTEGER NOT NULL DEFAULT 30 CHECK (daily_minutes > 0),
13:   goal_key TEXT,
14:   created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
15: CREATE TABLE profile_skills (
16:   profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE, skill_id INTEGER NOT NULL,
17:   level INTEGER NOT NULL CHECK (level BETWEEN 1 AND 5), years REAL NOT NULL DEFAULT 0,
18:   PRIMARY KEY (profile_id, skill_id));
19: CREATE TABLE gap_overrides (
20:   profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE, skill_id INTEGER NOT NULL,
21:   action TEXT NOT NULL CHECK (action IN ('add','remove')),
22:   level INTEGER CHECK (level BETWEEN 1 AND 5),
23:   PRIMARY KEY (profile_id, skill_id));
24: CREATE TABLE repos (
25:   id INTEGER PRIMARY KEY, profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
26:   root TEXT NOT NULL, baseline_sha TEXT, cursor_sha TEXT, remote_url TEXT,
27:   UNIQUE (profile_id, root));
28: CREATE TABLE hits (
29:   id INTEGER PRIMARY KEY, repo_id INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
```

… 53 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/store/store.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/store/store.py, lines 1-43
1: """The store: one connection and one object per table."""
2: 
3: import sqlite3
4: from pathlib import Path
5: from types import TracebackType
6: from typing import Self
7: 
8: from receipts.store.db import connect
9: from receipts.store.overrides import Overrides
10: from receipts.store.paths import Paths
11: from receipts.store.profiles import Profiles
12: from receipts.store.repos import Repos
13: 
14: 
15: class Store:
16:     """Typed reads and writes, grouped by table; closing it closes the connection."""
17: 
18:     def __init__(self, connection: sqlite3.Connection) -> None:
19:         self._connection = connection
20:         self.profiles = Profiles(connection)
21:         self.overrides = Overrides(connection)
22:         self.repos = Repos(connection)
23:         self.paths = Paths(connection)
24: 
25:     @classmethod
26:     def open(cls, path: Path) -> Self:
27:         """Open the database at `path`, migrated to the latest schema."""
28:         return cls(connect(path))
29: 
```

… 14 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/store/profiles.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/store/profiles.py, lines 1-137
1: """Profiles, their skills and the active profile."""
2: 
3: import sqlite3
4: from collections.abc import Iterable, Mapping
5: from dataclasses import dataclass
6: 
7: from receipts.domain.profile import SkillLevel
8: from receipts.store.db import now
9: 
10: 
11: @dataclass(frozen=True, slots=True)
12: class StoredProfile:
13:     """A profile row with its skills; the goal is only a key, which the catalog resolves."""
14: 
15:     id: int
16:     handle: str
17:     experience_years: float
18:     daily_minutes: int
19:     skills: Mapping[int, SkillLevel]
20:     goal_key: str | None
21: 
22: 
23: def _build(row: sqlite3.Row, skills: Iterable[sqlite3.Row]) -> StoredProfile:
24:     """Join a profile row with its skill rows."""
25:     levels = {
26:         entry["skill_id"]: SkillLevel(entry["skill_id"], entry["level"], entry["years"])
27:         for entry in skills
28:     }
29:     return StoredProfile(
```

… 108 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/store/overrides.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/store/overrides.py, lines 1-44
1: """The skills a profile added to or removed from its goal."""
2: 
3: import sqlite3
4: from typing import Literal
5: 
6: from receipts.domain.gap import GapOverrides
7: 
8: 
9: class Overrides:
10:     """The `gap_overrides` table."""
11: 
12:     def __init__(self, connection: sqlite3.Connection) -> None:
13:         self._connection = connection
14: 
15:     def get(self, profile_id: int) -> GapOverrides:
16:         """Return the profile's overrides."""
17:         rows = self._connection.execute(
18:             "SELECT skill_id, action, level FROM gap_overrides WHERE profile_id = ?"
19:             " ORDER BY skill_id",
20:             (profile_id,),
21:         ).fetchall()
22:         return GapOverrides(
23:             added={row["skill_id"]: row["level"] for row in rows if row["action"] == "add"},
24:             removed=frozenset(row["skill_id"] for row in rows if row["action"] == "remove"),
25:         )
26: 
27:     def set(
28:         self, profile_id: int, skill_id: int, action: Literal["add", "remove"], level: int | None
29:     ) -> None:
```

… 15 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/store/repos.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/store/repos.py, lines 1-51
1: """Practice repositories linked to a profile."""
2: 
3: import sqlite3
4: from pathlib import Path
5: 
6: from receipts.domain.profile import RepoLink
7: from receipts.errors import format_path
8: 
9: 
10: class Repos:
11:     """The `repos` table; roots are stored as `~/…` and expanded on read."""
12: 
13:     def __init__(self, connection: sqlite3.Connection) -> None:
14:         self._connection = connection
15: 
16:     def link(
17:         self, profile_id: int, root: Path, baseline: str | None, remote: str | None
18:     ) -> RepoLink:
19:         """Insert a repository with no scan cursor."""
20:         with self._connection:
21:             row = self._connection.execute(
22:                 "INSERT INTO repos (profile_id, root, baseline_sha, remote_url)"
23:                 " VALUES (?, ?, ?, ?) RETURNING id",
24:                 (profile_id, format_path(root), baseline, remote),
25:             ).fetchone()
26:         return RepoLink(row["id"], profile_id, root, baseline, None, remote)
27: 
28:     def list_for(self, profile_id: int) -> list[RepoLink]:
29:         """Return the profile's repositories, by root."""
```

… 22 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/store/paths.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/store/paths.py, lines 1-126
1: """Learning paths, saved as numbered revisions."""
2: 
3: import json
4: import sqlite3
5: from dataclasses import dataclass
6: from datetime import datetime
7: 
8: from receipts.domain.path import LearningPath
9: from receipts.domain.replan import PlanInputs
10: from receipts.store.db import now
11: 
12: 
13: @dataclass(frozen=True, slots=True)
14: class StoredStep:
15:     """A step as stored: its key and sizes, not its text, which the catalog holds."""
16: 
17:     key: str
18:     skill_id: int
19:     level: int
20:     minutes: int
21:     depends_on: tuple[str, ...]
22: 
23: 
24: @dataclass(frozen=True, slots=True)
25: class StoredPath:
26:     """One revision of a profile's path, with the inputs it was planned from."""
27: 
28:     revision: int
29:     fingerprint: str
```

… 97 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/service/profiles.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/service/profiles.py, lines 1-134
1: """Use cases for profiles: create, load, switch, edit their skills and goal, link repositories."""
2: 
3: import re
4: from pathlib import Path
5: 
6: from receipts.domain.profile import Goal, Profile, RepoLink
7: from receipts.domain.skills import Skill
8: from receipts.errors import ReceiptsError, format_path
9: from receipts.evidence.git import GitRepo, NotAGitRepoError
10: from receipts.service.session import Session
11: from receipts.store.profiles import StoredProfile
12: 
13: _HANDLE = re.compile(r"[a-z0-9][a-z0-9_-]{0,31}")
14: 
15: 
16: def create_profile(
17:     session: Session,
18:     handle: str,
19:     *,
20:     years: float,
21:     daily_minutes: int,
22:     goal_text: str | None,
23:     here: Path,
24: ) -> tuple[Profile, RepoLink | None]:
25:     """Create a profile, make it active, and link the repository around `here` if there is one."""
26:     if not _HANDLE.fullmatch(handle):
27:         raise ReceiptsError(
28:             "A handle is 1 to 32 lowercase letters, digits, - or _, "
29:             "and starts with a letter or digit."
```

… 105 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/service/planning.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/service/planning.py, lines 1-113
1: """Use cases for the gap and the path: change the overrides, and plan again when inputs change."""
2: 
3: from collections.abc import Sequence
4: from dataclasses import dataclass
5: 
6: from receipts.domain.gap import Gap, compute_gap
7: from receipts.domain.path import LearningPath, plan_path
8: from receipts.domain.profile import Goal, Profile
9: from receipts.domain.progress import PathDiff, Progress, path_diff, progress, sessions
10: from receipts.domain.replan import describe_change, plan_inputs
11: from receipts.domain.skills import Skill
12: from receipts.errors import ReceiptsError
13: from receipts.service.session import Session
14: 
15: _MAX_LEVEL = 5
16: 
17: 
18: @dataclass(frozen=True, slots=True)
19: class PathView:
20:     """The current path with its revision, what changed to make it, and where the learner is."""
21: 
22:     path: LearningPath
23:     revision: int
24:     reason: str
25:     diff: PathDiff | None
26:     progress: Progress
27:     sessions: int
28: 
29: 
```

… 84 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/service/session.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/service/session.py, lines 1-30
1: """What one command works with: the open store, the packaged data, the settings and today."""
2: 
3: from collections.abc import Iterator
4: from contextlib import contextmanager
5: from dataclasses import dataclass
6: from datetime import date
7: 
8: from receipts.catalog.loader import load_catalog, load_graph
9: from receipts.domain.catalog import Catalog
10: from receipts.domain.skills import SkillGraph
11: from receipts.settings import Settings
12: from receipts.store.store import Store
13: 
14: 
15: @dataclass(frozen=True, slots=True)
16: class Session:
17:     """The store and the data a use case reads and writes."""
18: 
19:     store: Store
20:     graph: SkillGraph
21:     catalog: Catalog
22:     settings: Settings
23:     today: date
24: 
25: 
26: @contextmanager
27: def open_session(settings: Settings, today: date) -> Iterator[Session]:
28:     """Open the store at the settings' path with the packaged data, and close it afterwards."""
29:     with Store.open(settings.db_path) as store:
```

… 1 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/cli/__init__.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/cli/__init__.py, lines 1-57
1: """The command line: Typer commands that call `service` and print through `render`."""
2: 
3: from pathlib import Path
4: from typing import Annotated
5: 
6: import typer
7: 
8: from receipts import __version__
9: from receipts.cli import render
10: from receipts.cli.context import Options
11: from receipts.cli.gap import list_goals, show_gap
12: from receipts.cli.link import link_repo
13: from receipts.cli.path import show_path
14: from receipts.cli.profile import init_profile, profile_app
15: 
16: app = typer.Typer(
17:     name="receipts",
18:     help="A learning path that checks its own homework.",
19:     no_args_is_help=True,
20:     add_completion=False,
21:     pretty_exceptions_show_locals=False,
22: )
23: app.command("init")(init_profile)
24: app.add_typer(profile_app, name="profile")
25: app.command("goals")(list_goals)
26: app.command("link")(link_repo)
27: app.command("gap")(show_gap)
28: app.command("path")(show_path)
29: 
```

… 28 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/cli/context.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/cli/context.py, lines 1-53
1: """What every command shares: the global options, and the session with its error handling."""
2: 
3: import os
4: from collections.abc import Iterator
5: from contextlib import contextmanager
6: from dataclasses import dataclass
7: from datetime import date
8: from pathlib import Path
9: 
10: import typer
11: 
12: from receipts.cli import render
13: from receipts.errors import ReceiptsError
14: from receipts.service.session import Session, open_session
15: from receipts.settings import Settings
16: 
17: 
18: @dataclass(frozen=True, slots=True)
19: class Options:
20:     """The global options, kept in `ctx.obj` by the callback."""
21: 
22:     handle: str | None
23:     home: Path | None
24:     debug: bool
25: 
26: 
27: def get_options(ctx: typer.Context) -> Options:
28:     """Return the global options of the running command."""
29:     options: Options = ctx.obj
```

… 24 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/cli/profile.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/cli/profile.py, lines 1-114
1: """`init` and the `profile` commands: create, show, list and switch profiles, edit one."""
2: 
3: from pathlib import Path
4: from typing import Annotated
5: 
6: import typer
7: 
8: from receipts.cli.context import command_session, get_options
9: from receipts.cli.render import profiles as render_profiles
10: from receipts.service import profiles
11: 
12: profile_app = typer.Typer(help="Show, list and edit profiles.", no_args_is_help=True)
13: skill_app = typer.Typer(help="Edit the skills of the profile.", no_args_is_help=True)
14: goal_app = typer.Typer(help="Set the goal of the profile.", no_args_is_help=True)
15: profile_app.add_typer(skill_app, name="skill")
16: profile_app.add_typer(goal_app, name="goal")
17: 
18: _SKILL = typer.Argument(help="A skill name, slug, id or alias.")
19: 
20: 
21: def init_profile(
22:     ctx: typer.Context,
23:     handle: Annotated[str, typer.Option(prompt=True, help="The new profile's handle.")],
24:     goal: Annotated[
25:         str | None, typer.Option(help="A goal key, a title, stack:SKILL, or a skill name.")
26:     ] = None,
27:     daily_minutes: Annotated[
28:         int, typer.Option(min=1, max=1440, help="Minutes you can learn each day.")
29:     ] = 30,
```

… 85 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/cli/gap.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/cli/gap.py, lines 1-37
1: """`goals` and `gap`: the goal templates, and what a profile still has to learn for its goal."""
2: 
3: from typing import Annotated
4: 
5: import typer
6: 
7: from receipts.cli.context import command_session, get_options
8: from receipts.cli.render import plans as render_plans
9: from receipts.cli.render import profiles as render_profiles
10: from receipts.service import planning, profiles
11: 
12: 
13: def list_goals(ctx: typer.Context) -> None:
14:     """List the goal templates."""
15:     with command_session(ctx) as session:
16:         render_profiles.print_goals(session.catalog, session.graph)
17: 
18: 
19: def show_gap(
20:     ctx: typer.Context,
21:     add: Annotated[
22:         list[str] | None,
23:         typer.Option("--add", metavar="SKILL[:LEVEL]", help="Add a skill to the goal; repeatable."),
24:     ] = None,
25:     remove: Annotated[
26:         list[str] | None,
27:         typer.Option("--remove", metavar="SKILL", help="Drop a skill from the goal; repeatable."),
28:     ] = None,
29:     reset: Annotated[
```

… 8 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/cli/link.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/cli/link.py, lines 1-29
1: """`link`: point a profile at a practice repository."""
2: 
3: from pathlib import Path
4: from typing import Annotated
5: 
6: import typer
7: 
8: from receipts.cli.context import command_session, get_options
9: from receipts.cli.render import profiles as render_profiles
10: from receipts.service import profiles
11: 
12: _HERE = Path()
13: 
14: 
15: def link_repo(
16:     ctx: typer.Context,
17:     path: Annotated[
18:         Path, typer.Argument(exists=True, file_okay=False, help="A folder inside the repository.")
19:     ] = _HERE,
20:     all_history: Annotated[
21:         bool, typer.Option(help="Count the commits that already exist, not only new ones.")
22:     ] = False,
23: ) -> None:
24:     """Link a practice repository; the current folder by default."""
25:     with command_session(ctx) as session:
26:         profile = profiles.load_profile(session, get_options(ctx).handle)
27:         render_profiles.print_linked(
28:             profiles.link_repo(session, profile, path, all_history=all_history)
29:         )
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/cli/path.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/cli/path.py, lines 1-22
1: """`path`: the learning path, replanned when its inputs have changed."""
2: 
3: from typing import Annotated
4: 
5: import typer
6: 
7: from receipts.cli.context import command_session, get_options
8: from receipts.cli.render import plans as render_plans
9: from receipts.service import planning, profiles
10: 
11: 
12: def show_path(
13:     ctx: typer.Context,
14:     replan: Annotated[
15:         bool, typer.Option(help="Save a new revision even if nothing changed.")
16:     ] = False,
17: ) -> None:
18:     """Show the learning path; a changed input replans it first and prints what changed."""
19:     with command_session(ctx) as session:
20:         profile = profiles.load_profile(session, get_options(ctx).handle)
21:         view = planning.refresh_path(session, profile, force=replan)
22:         render_plans.print_path(view, profile, session.graph)
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/cli/render/__init__.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/cli/render/__init__.py, lines 1-25
1: """All terminal output: the Rich consoles, tables and panels. No decisions live here."""
2: 
3: from rich import box
4: from rich.console import Console
5: from rich.table import Table
6: 
7: console = Console(markup=False, highlight=False, emoji=False)
8: err_console = Console(stderr=True, markup=False, highlight=False, emoji=False)
9: 
10: 
11: def make_table(*headers: str) -> Table:
12:     """Return an empty table with the headers every command's tables share."""
13:     return Table(*headers, box=box.SIMPLE_HEAD, header_style="bold", pad_edge=False)
14: 
15: 
16: def print_error(message: str, hint: str | None = None) -> None:
17:     """Print an error and, on its own line, how to fix it, to stderr."""
18:     err_console.print(f"Error: {message}", style="bold red")
19:     if hint is not None:
20:         err_console.print(hint)
21: 
22: 
23: def print_version(version: str) -> None:
24:     """Print the program name and version."""
25:     console.print(f"receipts {version}")
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/cli/render/profiles.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/cli/render/profiles.py, lines 1-97
1: """Output for profiles, their skills and goals, linked repositories and the goal list."""
2: 
3: from collections.abc import Sequence
4: 
5: from receipts.domain.catalog import Catalog
6: from receipts.domain.profile import LEVEL_NAMES, Goal, Profile, RepoLink
7: from receipts.domain.skills import Skill, SkillGraph
8: from receipts.errors import format_path
9: 
10: from . import console, make_table
11: 
12: 
13: def print_linked(link: RepoLink) -> None:
14:     """Say which repository was linked, and from which commit its commits count."""
15:     root = format_path(link.root)
16:     if link.baseline_sha is None:
17:         console.print(f"Linked {root}; every commit counts.")
18:     else:
19:         console.print(f"Linked {root} from {link.baseline_sha[:7]}.")
20: 
21: 
22: def print_created(profile: Profile, link: RepoLink | None) -> None:
23:     """Say that a profile was created, which repository was linked, and what to do next."""
24:     console.print(f"Created profile {profile.handle} and made it active.")
25:     if link is not None:
26:         print_linked(link)
27:     console.print(
28:         "Next: receipts profile skill set SKILL LEVEL for each skill you have, then receipts gap."
29:     )
```

… 68 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/cli/render/plans.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/cli/render/plans.py, lines 1-135
1: """Output for the gap and the path."""
2: 
3: from rich import box
4: from rich.console import Group
5: from rich.panel import Panel
6: from rich.text import Text
7: 
8: from receipts.domain.catalog import Requirement
9: from receipts.domain.gap import Gap, GapItem, Reason, Transfer
10: from receipts.domain.path import Step
11: from receipts.domain.profile import Profile
12: from receipts.domain.progress import PathDiff, StepState
13: from receipts.domain.skills import SkillGraph
14: from receipts.service.planning import PathView
15: 
16: from . import console, make_table
17: 
18: _SHOWN_STATES = frozenset({StepState.NEXT, StepState.DONE, StepState.SKIPPED})
19: _MINUS = "\u2212"
20: _TIMES = "\u00d7"
21: 
22: 
23: def print_gap(gap: Gap, handle: str, graph: SkillGraph) -> None:
24:     """Show what a profile still has to learn for its goal, and what transfers from its skills."""
25:     console.print(f"Gap for {handle} → {gap.goal.title}", style="bold")
26:     if not gap.items:
27:         console.print(f"Nothing to learn: {handle} already covers {gap.goal.title}.")
28:     else:
29:         table = make_table("Skill", "Now", "Target", "Why", "Transfer")
```

… 106 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/runner.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/cli/runner.py, lines 1-26
1: """Helpers the CLI tests share: run a command against a data folder, and read its output."""
2: 
3: from pathlib import Path
4: 
5: from rich.text import Text
6: from typer.testing import CliRunner, Result
7: 
8: from receipts.cli import app
9: 
10: 
11: def run_cli(home: Path, *args: str, stdin: str | None = None) -> Result:
12:     """Run `receipts --home HOME ARGS` on a terminal wide enough that nothing wraps."""
13:     return CliRunner().invoke(
14:         app, ["--home", str(home), *args], input=stdin, env={"COLUMNS": "1000"}
15:     )
16: 
17: 
18: def squash(output: str) -> str:
19:     """Return output as plain text: spaces collapsed, blank lines and table rules dropped."""
20:     lines = (" ".join(line.split()) for line in Text.from_ansi(output).plain.splitlines())
21:     return "\n".join(line for line in lines if line.strip("─"))
22: 
23: 
24: def read_golden(name: str) -> str:
25:     """Return a golden output from `tests/cli/golden/`, without its final newline."""
26:     return (Path(__file__).parent / "golden" / name).read_text(encoding="utf-8").rstrip("\n")
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/conftest.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/conftest.py, lines 1-143
1: """Shared fixtures: an isolated git repository, the packaged data, and an LLM without network."""
2: 
3: import os
4: from collections.abc import Iterator
5: from datetime import date
6: from pathlib import Path
7: from typing import Self
8: 
9: import pytest
10: from pydantic_ai import models
11: 
12: from receipts.catalog.loader import load_catalog, load_graph
13: from receipts.domain.catalog import Catalog
14: from receipts.domain.profile import Profile, SkillLevel
15: from receipts.domain.skills import SkillGraph
16: from receipts.service.session import Session
17: from receipts.settings import Settings
18: from receipts.store.store import Store
19: from tests.personas import MAYA_SKILLS
20: from tests.repos import TempRepo
21: from tests.service.maya import add_maya, create_maya
22: 
23: models.ALLOW_MODEL_REQUESTS = False
24: # The render consoles read these once, when `receipts.cli` is imported, so they go first.
25: for variable in ("COLUMNS", "TERM"):
26:     os.environ.pop(variable, None)
27: 
28: 
29: @pytest.fixture
```

… 114 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_flow.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/cli/test_flow.py, lines 1-105
1: import os
2: import re
3: from pathlib import Path
4: 
5: import pytest
6: 
7: from tests.cli.runner import read_golden, run_cli, squash
8: from tests.personas import MAYA_SKILLS
9: 
10: INIT = [
11:     "init",
12:     "--handle",
13:     "maya",
14:     "--goal",
15:     "python-backend",
16:     "--daily-minutes",
17:     "20",
18:     "--years",
19:     "5",
20: ]
21: SKILLS = [
22:     ["profile", "skill", "set", name, str(level), "--years", str(years)]
23:     for name, (level, years) in MAYA_SKILLS.items()
24: ]
25: COMMANDS = [
26:     INIT,
27:     *SKILLS,
28:     ["gap", "--add", "Kubernetes", "--remove", "GitHub Actions"],
29:     ["path"],
```

… 76 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/golden/path_flow_2.txt
```

```
Read file ~/projects/proxify-hackathon-2026/tests/cli/golden/path_flow_2.txt, lines 1-43
1: Revision 2: goal changed to AI engineer (Python)
2: 10 added · 11 removed · 6 kept · 0 carried over
3: + Call an LLM from code (AI Engineering 1)
4: + Call the OpenAI API (OpenAI API 1)
5: + Prompt Engineering: Basics practice (Prompt Engineering 1)
6: + Retrieve, then generate (RAG 1)
7: + Structured output and failure handling (AI Engineering 2)
8: + LangChain: Basics practice (LangChain 1)
9: + OpenAI API: Working practice (OpenAI API 2)
10: + Prompt Engineering: Working practice (Prompt Engineering 2)
11: + RAG: Working practice (RAG 2)
12: + AI Engineering: Practitioner practice (AI Engineering 3)
13: - rest-api:1:resource-routes
14: - automation-testing:1:first-tests
15: - postgresql:1:connect
16: - rest-api:2:status-and-errors
17: - jwt:1:tokens
18: - redis:1:cache
19: - automation-testing:2:fixtures-parametrize
20: - docker:2:slim-and-compose
21: - postgresql:2:migrations-indexes
22: - fastapi:3:depends-and-routers
23: - rest-api:3:pagination
24: Path for maya → AI engineer (Python) · revision 2
25: # Step Skill Minutes Proof State
26: 1 Call an LLM from code AI Engineering 1 40 ai.llm_call next
27: 2 Typed functions and modules Python 1 32 (−29%) python.typed_functions ×3
28: 3 First endpoints FastAPI 1 27 (−40%) fastapi.app, fastapi.route ×2
29: 4 Call the OpenAI API OpenAI API 1 30 ai.openai_call
```

… 14 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/golden/gap_flow.txt
```

```
Read file ~/projects/proxify-hackathon-2026/tests/cli/golden/gap_flow.txt, lines 1-17
1: Gap for maya → Python backend engineer
2: Skill Now Target Why Transfer
3: FastAPI 0 3 goal Express.js L4 −40%
4: Python 0 3 goal TypeScript L4 −29%
5: REST API 0 3 goal
6: Automation Testing 0 2 goal Jest L3 −40%
7: Docker 1 2 goal
8: PostgreSQL 0 2 goal MySQL L3 −50%
9: JWT 0 1 goal
10: Redis 0 1 goal
11: Kubernetes 0 1 added
12: Express.js → FastAPI: Routing and middleware map directly; FastAPI adds type-driven validation and dependency injection.
13: TypeScript → Python: Typed code, modules and async/await carry over; Python adds indentation-based blocks, duck typing and its own tooling.
14: Jest → Automation Testing: Test structure, assertions and mocks carry over; pytest adds fixtures, parametrize and plain assert statements.
15: MySQL → PostgreSQL: SQL, indexes and transactions carry over; Postgres adds stricter types, JSONB, RETURNING and its own tooling.
16: Covered: Git, SQL
17: Removed: GitHub Actions
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_options.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/cli/test_options.py, lines 1-147
1: from pathlib import Path
2: 
3: import pytest
4: import typer
5: from rich.text import Text
6: from typer.testing import CliRunner
7: 
8: from receipts.cli import app
9: from receipts.errors import ReceiptsError
10: from receipts.service import profiles
11: from receipts.service.session import Session
12: from tests.cli.runner import run_cli, squash
13: 
14: UNEXPECTED = (
15:     "Error: unexpected failure (RuntimeError).\n"
16:     "Run the command again with --debug to see the traceback."
17: )
18: 
19: 
20: def explode(session: Session) -> object:
21:     """Fail the way an unexpected bug does, with a message that holds a path."""
22:     raise RuntimeError(f"disk trouble at {session.settings.home}")
23: 
24: 
25: def test_home_option_chooses_where_the_data_lives(tmp_path: Path) -> None:
26:     run_cli(tmp_path / "data", "profile", "list")
27: 
28:     assert (tmp_path / "data" / "receipts.db").is_file()
29: 
```

… 118 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/service/test_planning_gap.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/service/test_planning_gap.py, lines 1-177
1: from pathlib import Path
2: 
3: import pytest
4: 
5: from receipts.domain.gap import GapOverrides, compute_gap
6: from receipts.domain.profile import Profile
7: from receipts.domain.skills import SkillGraph, UnknownSkillError
8: from receipts.errors import ReceiptsError
9: from receipts.service.planning import change_gap
10: from receipts.service.profiles import load_profile, set_skill
11: from receipts.service.session import Session
12: from tests.domain.gaps import NO_OVERRIDES, make_overrides
13: from tests.service.maya import add_maya
14: 
15: KUBERNETES, GITHUB_ACTIONS = 88, 1183
16: 
17: 
18: def read_overrides(session: Session, profile: Profile) -> GapOverrides:
19:     """Return the overrides the store holds for the profile."""
20:     return session.store.overrides.get(profile.id)
21: 
22: 
23: def test_change_gap_without_flags_returns_the_gap_of_the_stored_overrides(
24:     session: Session, stored_maya: Profile, graph: SkillGraph
25: ) -> None:
26:     gap = change_gap(session, stored_maya)
27: 
28:     assert stored_maya.goal is not None
29:     assert gap == compute_gap(stored_maya, stored_maya.goal, graph, session.catalog, NO_OVERRIDES)
```

… 148 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/service/test_planning_refresh.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/service/test_planning_refresh.py, lines 1-180
1: from datetime import date
2: from pathlib import Path
3: 
4: import pytest
5: 
6: from receipts.domain.catalog import Catalog
7: from receipts.domain.path import LearningPath
8: from receipts.domain.profile import Profile
9: from receipts.domain.progress import PathDiff, progress
10: from receipts.domain.replan import plan_inputs
11: from receipts.domain.skills import SkillGraph
12: from receipts.errors import ReceiptsError
13: from receipts.service.planning import PathView, change_gap, refresh_path
14: from receipts.service.profiles import (
15:     load_profile,
16:     set_daily_minutes,
17:     set_goal,
18:     set_skill,
19: )
20: from receipts.service.session import Session
21: from tests.domain.gaps import NO_OVERRIDES
22: from tests.domain.paths import list_keys, make_ai_profile, plan_for
23: from tests.service.maya import add_maya
24: 
25: 
26: @pytest.fixture
27: def first_view(session: Session, stored_maya: Profile) -> PathView:
28:     """The view of Maya's first refresh."""
29:     return refresh_path(session, stored_maya)
```

… 151 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/service/test_profiles_create.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/service/test_profiles_create.py, lines 1-157
1: from pathlib import Path
2: 
3: import pytest
4: 
5: from receipts.domain.catalog import UnknownGoalError
6: from receipts.domain.profile import Profile
7: from receipts.domain.skills import UnknownSkillError
8: from receipts.errors import ReceiptsError
9: from receipts.service.profiles import create_profile, list_repos
10: from receipts.service.session import Session
11: from tests.repos import TempRepo
12: from tests.service.maya import create_maya
13: 
14: 
15: def assert_nothing_written(session: Session) -> None:
16:     """Assert that the store holds no profile and no active handle."""
17:     assert session.store.profiles.list_all() == []
18:     assert session.store.profiles.get_active_handle() is None
19: 
20: 
21: def test_create_profile_makes_the_profile_active_with_its_goal(
22:     session: Session, plain_folder: Path, maya: Profile
23: ) -> None:
24:     profile, link = create_profile(
25:         session, "maya", years=5, daily_minutes=20, goal_text="python backend", here=plain_folder
26:     )
27: 
28:     assert profile == Profile(1, "maya", 5, 20, {}, maya.goal)
29:     assert link is None
```

… 128 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/evidence/test_git_run.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/evidence/test_git_run.py, lines 1-57
1: from collections.abc import Callable
2: from pathlib import Path
3: 
4: import pytest
5: 
6: from receipts.errors import ReceiptsError
7: from receipts.evidence.git import GitRepo
8: from tests.repos import TempRepo
9: 
10: 
11: def test_run_returns_the_result_of_a_successful_command(git_repo: TempRepo) -> None:
12:     repo = GitRepo.discover(git_repo.root)
13: 
14:     assert repo.run("rev-parse", "--is-inside-work-tree").stdout == "true\n"
15: 
16: 
17: def test_run_leaves_a_failed_command_to_the_caller_without_check(git_repo: TempRepo) -> None:
18:     repo = GitRepo.discover(git_repo.root)
19: 
20:     assert repo.run("rev-parse", "--verify", "--quiet", "HEAD", check=False).returncode == 1
21: 
22: 
23: def test_run_turns_a_failed_command_into_a_receipts_error(git_repo: TempRepo, home: Path) -> None:
24:     repo = GitRepo.discover(git_repo.root)
25: 
26:     with pytest.raises(ReceiptsError) as failure:
27:         repo.run("show", f"{home}/missing")
28: 
29:     assert failure.value.message.startswith(
```

… 28 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/evidence/test_git_remote.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/evidence/test_git_remote.py, lines 1-69
1: import pytest
2: 
3: from receipts.evidence.git import GitRepo
4: from tests.repos import TempRepo
5: 
6: 
7: @pytest.mark.parametrize(
8:     ("address", "expected"),
9:     [
10:         pytest.param(
11:             "https://example.com/owner/repo.git",
12:             "https://example.com/owner/repo.git",
13:             id="https-without-credentials",
14:         ),
15:         pytest.param(
16:             "https://user:token@example.com/owner/repo.git",
17:             "https://example.com/owner/repo.git",
18:             id="https-user-and-password",
19:         ),
20:         pytest.param(
21:             "https://token@example.com/owner/repo.git",
22:             "https://example.com/owner/repo.git",
23:             id="https-token-only",
24:         ),
25:         pytest.param(
26:             "https://user:token@example.com:8443/owner/repo.git",
27:             "https://example.com:8443/owner/repo.git",
28:             id="https-keeps-the-port",
29:         ),
```

… 40 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/evidence/test_git_discover.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/evidence/test_git_discover.py, lines 1-69
1: from pathlib import Path
2: 
3: import pytest
4: 
5: from receipts.evidence.git import GitRepo, NotAGitRepoError
6: from tests.repos import TempRepo
7: 
8: 
9: def test_discover_returns_the_repository_at_its_root(git_repo: TempRepo) -> None:
10:     assert GitRepo.discover(git_repo.root) == GitRepo(git_repo.root.resolve())
11: 
12: 
13: def test_discover_finds_the_root_from_a_subfolder(git_repo: TempRepo) -> None:
14:     git_repo.commit({"src/app/main.py": "print('hi')\n"}, "feat: add app")
15: 
16:     assert GitRepo.discover(git_repo.root / "src" / "app").root == git_repo.root.resolve()
17: 
18: 
19: def test_discover_names_a_relative_start_in_full(
20:     git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch
21: ) -> None:
22:     (git_repo_in_cwd.root / "src").mkdir()
23:     monkeypatch.chdir(git_repo_in_cwd.root / "src")
24: 
25:     assert GitRepo.discover(Path()).root == git_repo_in_cwd.root.resolve()
26: 
27: 
28: @pytest.mark.usefixtures("home")
29: def test_discover_outside_a_repository_raises(plain_folder: Path) -> None:
```

… 40 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_profile.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/cli/test_profile.py, lines 1-197
1: from pathlib import Path
2: 
3: import pytest
4: 
5: from receipts.domain.profile import SkillLevel
6: from receipts.service.profiles import create_profile, load_profile
7: from receipts.service.session import Session
8: from tests.cli.runner import run_cli, squash
9: from tests.repos import TempRepo
10: 
11: SHOW_MAYA = """\
12: maya · 5 years · 20 min a day · goal: Python backend engineer
13: Skill Level Years
14: Docker 1 Basics 1
15: Express.js 4 Advanced 4
16: Git 3 Practitioner 5
17: JavaScript 4 Advanced 5
18: Jest 3 Practitioner 3
19: MySQL 3 Practitioner 3
20: Node.js 4 Advanced 4
21: React.js 3 Practitioner 3
22: SQL 2 Working 3
23: TypeScript 4 Advanced 4"""
24: 
25: 
26: @pytest.mark.usefixtures("stored_maya")
27: def test_show_prints_the_heading_and_the_skills_by_name(tmp_path: Path) -> None:
28:     result = run_cli(tmp_path, "profile", "show")
29: 
```

… 168 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_gap.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/cli/test_gap.py, lines 1-121
1: from pathlib import Path
2: 
3: import pytest
4: 
5: from receipts.domain.gap import GapOverrides
6: from receipts.domain.profile import Profile
7: from receipts.service.session import Session
8: from tests.cli.runner import read_golden, run_cli, squash
9: 
10: 
11: def test_goals_lists_every_template_with_its_targets_in_order(tmp_path: Path) -> None:
12:     result = run_cli(tmp_path, "goals")
13: 
14:     assert result.exit_code == 0
15:     assert squash(result.stdout) == read_golden("goals.txt")
16: 
17: 
18: @pytest.mark.usefixtures("stored_maya")
19: def test_gap_shows_the_table_the_transfer_notes_and_the_covered_skills(tmp_path: Path) -> None:
20:     result = run_cli(tmp_path, "gap")
21: 
22:     assert result.exit_code == 0
23:     assert squash(result.stdout) == read_golden("gap_maya.txt")
24:     assert result.stderr == ""
25: 
26: 
27: def test_gap_flags_are_saved_and_shown(
28:     tmp_path: Path, session: Session, stored_maya: Profile
29: ) -> None:
```

… 92 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_path.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/cli/test_path.py, lines 1-119
1: from pathlib import Path
2: 
3: import pytest
4: 
5: from receipts.service.profiles import create_profile
6: from receipts.service.session import Session
7: from tests.cli.runner import read_golden, run_cli, squash
8: 
9: pytestmark = pytest.mark.usefixtures("fixed_today")
10: 
11: 
12: @pytest.mark.usefixtures("stored_maya")
13: def test_path_shows_the_first_revision_without_a_panel(tmp_path: Path) -> None:
14:     result = run_cli(tmp_path, "path")
15: 
16:     assert result.exit_code == 0
17:     assert squash(result.stdout) == read_golden("path_maya.txt")
18:     assert result.stderr == ""
19: 
20: 
21: @pytest.mark.usefixtures("stored_maya")
22: def test_path_shows_the_same_revision_again_without_a_panel(tmp_path: Path) -> None:
23:     run_cli(tmp_path, "path")
24: 
25:     result = run_cli(tmp_path, "path")
26: 
27:     assert squash(result.stdout) == read_golden("path_maya.txt")
28: 
29: 
```

… 90 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_replan_describe.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/test_replan_describe.py, lines 1-87
1: from typing import Any
2: 
3: import pytest
4: 
5: from receipts.domain.replan import describe_change
6: from receipts.domain.skills import SkillGraph
7: from tests.domain.replans import make_inputs
8: 
9: OLD: dict[str, Any] = {
10:     "added": {"Redis": 1, "Docker": 2},
11:     "removed": ("Git",),
12:     "levels": {"Python": 2, "SQL": 2},
13: }
14: 
15: 
16: def test_first_plan_has_no_previous_inputs(graph: SkillGraph) -> None:
17:     assert describe_change(None, make_inputs(graph, **OLD), graph) == "first plan"
18: 
19: 
20: def test_unchanged_inputs_are_a_replan_on_request(graph: SkillGraph) -> None:
21:     same = make_inputs(graph, **OLD)
22: 
23:     assert describe_change(same, make_inputs(graph, **OLD), graph) == "replanned on request"
24: 
25: 
26: @pytest.mark.parametrize(
27:     ("change", "expected"),
28:     [
29:         pytest.param(
```

… 58 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/domain/test_replan_inputs.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/domain/test_replan_inputs.py, lines 1-115
1: import dataclasses
2: import hashlib
3: from typing import Any
4: 
5: import pytest
6: 
7: from receipts.domain.catalog import Catalog
8: from receipts.domain.profile import Profile
9: from receipts.domain.replan import PlanInputs, plan_inputs
10: from receipts.domain.skills import SkillGraph
11: from tests.domain.gaps import make_overrides
12: from tests.domain.replans import make_inputs
13: 
14: GOLDEN_JSON = (
15:     '{"added": {"61": 1}, "catalog_version": "v1", "goal_key": "python-backend", '
16:     '"goal_title": "Python backend engineer", "levels": {"9": 3, "12": 4}, '
17:     '"removed": [7, 40], "targets": {"9": 2, "11": 3}}'
18: )
19: 
20: 
21: def make_golden() -> PlanInputs:
22:     """Build the inputs that `GOLDEN_JSON` writes."""
23:     return PlanInputs(
24:         "python-backend",
25:         "Python backend engineer",
26:         {11: 3, 9: 2},
27:         {61: 1},
28:         frozenset({40, 7}),
29:         {12: 4, 9: 3},
```

… 86 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_init.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/cli/test_init.py, lines 1-118
1: from pathlib import Path
2: 
3: import pytest
4: 
5: from receipts.service.profiles import load_profile
6: from receipts.service.session import Session
7: from tests.cli.runner import run_cli, squash
8: from tests.repos import TempRepo
9: 
10: NEXT = "Next: receipts profile skill set SKILL LEVEL for each skill you have, then receipts gap."
11: 
12: 
13: @pytest.mark.usefixtures("plain_folder_in_cwd")
14: def test_init_outside_a_repository_creates_the_profile_and_links_nothing(
15:     tmp_path: Path, session: Session
16: ) -> None:
17:     result = run_cli(tmp_path, "init", "--handle", "maya", "--goal", "python-backend")
18: 
19:     assert result.exit_code == 0
20:     assert squash(result.stdout) == f"Created profile maya and made it active.\n{NEXT}"
21:     assert result.stderr == ""
22:     profile = load_profile(session, "maya")
23:     assert (profile.experience_years, profile.daily_minutes) == (0, 30)
24:     assert profile.goal is not None
25:     assert profile.goal.key == "python-backend"
26: 
27: 
28: @pytest.mark.usefixtures("plain_folder_in_cwd")
29: def test_init_stores_the_options(tmp_path: Path, session: Session) -> None:
```

… 89 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_link.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/cli/test_link.py, lines 1-101
1: from pathlib import Path
2: 
3: import pytest
4: 
5: from receipts.domain.profile import Profile
6: from receipts.service.profiles import list_repos
7: from receipts.service.session import Session
8: from tests.cli.runner import run_cli, squash
9: from tests.repos import TempRepo
10: 
11: pytestmark = pytest.mark.usefixtures("stored_maya")
12: 
13: 
14: def test_link_with_a_path_links_the_repository_from_head(
15:     tmp_path: Path, git_repo: TempRepo
16: ) -> None:
17:     sha = git_repo.commit({"src/app.py": "print('hi')\n"}, "feat: add app")
18: 
19:     result = run_cli(tmp_path, "link", str(git_repo.root / "src"))
20: 
21:     assert result.exit_code == 0
22:     assert squash(result.stdout) == f"Linked {git_repo.root.resolve()} from {sha[:7]}."
23:     assert result.stderr == ""
24: 
25: 
26: def test_link_without_a_path_links_the_current_folder(
27:     tmp_path: Path, git_repo_in_cwd: TempRepo
28: ) -> None:
29:     sha = git_repo_in_cwd.commit({"a.txt": "a\n"}, "chore: add a")
```

… 72 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/service/maya.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/service/maya.py, lines 1-25
1: """Helpers the service tests share: Maya, created through the use cases the CLI calls."""
2: 
3: from pathlib import Path
4: 
5: from receipts.domain.profile import Profile, RepoLink
6: from receipts.service.profiles import create_profile, load_profile, set_skill
7: from receipts.service.session import Session
8: from tests.personas import MAYA_SKILLS
9: 
10: 
11: def create_maya(
12:     session: Session, here: Path, goal_text: str | None = "python-backend"
13: ) -> tuple[Profile, RepoLink | None]:
14:     """Create Maya's profile, with no skills yet, in the repository around `here` if any."""
15:     return create_profile(
16:         session, "maya", years=5, daily_minutes=20, goal_text=goal_text, here=here
17:     )
18: 
19: 
20: def add_maya(session: Session, here: Path, goal_text: str | None = "python-backend") -> Profile:
21:     """Create Maya with her ten skills, and return her as the store holds her."""
22:     profile, _ = create_maya(session, here, goal_text)
23:     for name, (level, years) in MAYA_SKILLS.items():
24:         set_skill(session, profile, name, level, years)
25:     return load_profile(session, "maya")
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/personas.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/personas.py, lines 1-15
1: """The demo persona's data, shared by the fixtures and the flows."""
2: 
3: # Each skill's name maps to the persona's level and years of experience.
4: MAYA_SKILLS = {
5:     "TypeScript": (4, 4),
6:     "JavaScript": (4, 5),
7:     "Node.js": (4, 4),
8:     "Express.js": (4, 4),
9:     "Jest": (3, 3),
10:     "React.js": (3, 3),
11:     "MySQL": (3, 3),
12:     "SQL": (2, 3),
13:     "Git": (3, 5),
14:     "Docker": (1, 1),
15: }
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/store/test_db.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/store/test_db.py, lines 1-98
1: import sqlite3
2: from datetime import UTC, datetime
3: from pathlib import Path
4: 
5: import pytest
6: 
7: from receipts.store import db
8: from receipts.store.db import connect, now
9: 
10: TABLES = {
11:     "settings",
12:     "profiles",
13:     "profile_skills",
14:     "gap_overrides",
15:     "repos",
16:     "hits",
17:     "paths",
18:     "path_steps",
19:     "receipts",
20:     "receipt_hits",
21: }
22: 
23: 
24: def list_tables(connection: sqlite3.Connection) -> set[str]:
25:     """Return the names of the user tables."""
26:     rows = connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
27:     return {row[0] for row in rows}
28: 
29: 
```

… 69 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/store/test_repos.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/store/test_repos.py, lines 1-93
1: import sqlite3
2: from pathlib import Path
3: 
4: import pytest
5: 
6: from receipts.domain.profile import RepoLink
7: from receipts.store.store import Store
8: from tests.store.rows import read_rows
9: 
10: SHA = "a" * 40
11: LATER = "b" * 40
12: 
13: 
14: def test_link_returns_the_repository_with_no_cursor(store: Store, home: Path) -> None:
15:     maya = store.profiles.create("maya", 5, 20, None)
16:     root = home / "code" / "practice"
17: 
18:     link = store.repos.link(maya.id, root, SHA, "https://example.com/maya/practice.git")
19: 
20:     assert link == RepoLink(
21:         link.id, maya.id, root, SHA, None, "https://example.com/maya/practice.git"
22:     )
23: 
24: 
25: def test_link_stores_a_root_inside_home_as_a_tilde_path(
26:     store: Store, home: Path, tmp_path: Path
27: ) -> None:
28:     maya = store.profiles.create("maya", 5, 20, None)
29: 
```

… 64 more lines

→ `shell`

```
command: git show 8127438
workdir: ~/projects/proxify-hackathon-2026
```

```
commit 8127438eaa60110abdf8ee02c3e4506f04aa0c9e
Author: jkrs <<email>>
Date:   Mon Dec 7 02:39:16 2026 +0200

    docs: close slice S3 and list each decision's pushed commits
    
    CI run 47723732472 passed on bfe3f76 after the fourth review round
    approved S3 with no findings, so S3's boxes are ticked. The work log's
    Commits lines now list every pushed commit that carries each
    decision's trailer, oldest first.

diff --git a/.worklog/README.md b/.worklog/README.md
index 70f4828..960a56b 100644
--- a/.worklog/README.md
+++ b/.worklog/README.md
@@ -29,7 +29,7 @@ that carries it out, and each such commit ends with a `Decision: Dn` trailer. To
   detectors only cover code skills, so the other skills use a written note as their artifact.
 - **Agent's role:** I asked for three options that stand out from the crowd. The agent read the
   starter kit and 16 rival READMEs, proposed three concepts and recommended this one. I chose it.
-- **Commits:** `caa5264`, `7536431`
+- **Commits:** `caa5264`, `7536431`, `bfe3f76`
 - **Looking back:**
 
 ### D2. Track proof as a ladder, not a done flag
@@ -44,7 +44,7 @@ that carries it out, and each such commit ends with a `Decision: Dn` trailer. To
   LLM). A score would hide the reason. The LLM can raise a receipt or void it but never create one,
   so the core stays deterministic and works offline.
 - **Agent's role:** proposed by the agent while writing the PRD, which I asked to be detailed.
-- **Commits:** `caa5264`, `795b321`, `921ba44`
+- **Commits:** `caa5264`, `795b321`, `921ba44`, `287ed1a`, `cbbce10`, `97bc27f`, `a2f3d20`, `bfe3f76`
```

… 101 more lines

→ `shell`

```
command: git show c6a85e1:.worklog/README.md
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

… 154 more lines

→ `shell`

```
command: git show --stat --format=%h%n%B fa47ec3 7ddd24f b2244dd 8f41a49
workdir: ~/projects/proxify-hackathon-2026
```

```
fa47ec3
feat(cli): add the session boundary, global options and profile commands

command_session opens a Session for one command and handles every
failure in one place. A ReceiptsError prints its message and hint to
stderr and exits 1, Typer's own exceptions pass through, and any other
exception prints "unexpected failure (Name)." with a hint, so no
traceback shows a home path. Under --debug everything propagates.

The global options --profile, --home, --debug and --version fill
Options in ctx.obj. init, profile show, list, use, skill set and rm,
goal set and daily print through the new render package.

Decision: D3
Decision: D11


 src/receipts/cli/__init__.py        |  21 +++-
 src/receipts/cli/context.py         |  53 ++++++++++
 src/receipts/cli/profile.py         | 114 +++++++++++++++++++++
 src/receipts/cli/render/__init__.py |  19 +++-
 src/receipts/cli/render/profiles.py |  97 ++++++++++++++++++
 tests/cli/__init__.py               |   0
 tests/cli/runner.py                 |  26 +++++
 tests/cli/test_init.py              | 133 ++++++++++++++++++++++++
 tests/cli/test_options.py           | 136 +++++++++++++++++++++++++
 tests/cli/test_profile.py           | 197 ++++++++++++++++++++++++++++++++++++
 10 files changed, 793 insertions(+), 3 deletions(-)
7ddd24f
feat(cli): link a practice repository
```

… 59 more lines

→ `grep`

```
pattern: fixed_today|def test_help
path: ~/projects/proxify-hackathon-2026/tests
```

```
Found 5 matches
~/projects/proxify-hackathon-2026/tests/conftest.py:
  Line 131: def fixed_today(monkeypatch: pytest.MonkeyPatch) -> date:


~/projects/proxify-hackathon-2026/tests/cli/test_options.py:
  Line 140: def test_help_lists_the_commands_and_the_global_options() -> None:


~/projects/proxify-hackathon-2026/tests/cli/test_path.py:
  Line 9: pytestmark = pytest.mark.usefixtures("fixed_today")


~/projects/proxify-hackathon-2026/tests/test_cli.py:
  Line 31: def test_help_describes_the_tool() -> None:


~/projects/proxify-hackathon-2026/tests/cli/test_flow.py:
  Line 55: @pytest.mark.usefixtures("fixed_today")
```

→ `shell`

```
command: git show fa47ec3:tests/cli/test_options.py
workdir: ~/projects/proxify-hackathon-2026
```

```
from pathlib import Path

import pytest
import typer
from rich.text import Text
from typer.testing import CliRunner

from receipts.cli import app
from receipts.errors import ReceiptsError
from receipts.service import profiles
from receipts.service.session import Session
from tests.cli.runner import run_cli, squash

UNEXPECTED = (
    "Error: unexpected failure (RuntimeError).\n"
    "Run the command again with --debug to see the traceback."
)


def explode(session: Session) -> object:
    """Fail the way an unexpected bug does, with a message that holds a path."""
    raise RuntimeError(f"disk trouble at {session.settings.home}")


def test_home_option_chooses_where_the_data_lives(tmp_path: Path) -> None:
    run_cli(tmp_path / "data", "profile", "list")

    assert (tmp_path / "data" / "receipts.db").is_file()


```

… 106 more lines

→ `grep`

```
pattern: /Users/|/home/[a-z]|@gmail|sk-ant-
path: ~/projects/proxify-hackathon-2026
include: *.{py,txt,md,toml}
```

```
Found 6 matches
~/projects/proxify-hackathon-2026/AGENTS.md:
  Line 49:     (`"sk-ant-" + "x" * 24`), because a literal one trips secret scanning.


~/projects/proxify-hackathon-2026/.claude/skills/check/SKILL.md:
  Line 37: git grep --untracked -n -I -E 'sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' | cut -d: -f1,2

  Line 43: git grep --untracked -n -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/' | grep -v -E '@example\.(com|org|net)|git@github\.com' | cut -d: -f1,2


~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md:
  Line 368: | `\bsk-[\w-]{20,}` | Anthropic and OpenAI keys, `sk-ant-…` and `sk-proj-…` included |


~/projects/proxify-hackathon-2026/tests/test_settings.py:
  Line 147:     env = RecordingEnv({"ANTHROPIC_API_KEY": "key", "HOME": "~", "PATH": "/bin"})

  Line 158:     process_env = RecordingEnv({"HOME": "~", "ANTHROPIC_API_KEY": "key"})
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/service/test_profiles_link.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/service/test_profiles_link.py, lines 1-80
1: from pathlib import Path
2: 
3: import pytest
4: 
5: from receipts.domain.profile import Profile, RepoLink
6: from receipts.errors import ReceiptsError
7: from receipts.evidence.git import NotAGitRepoError
8: from receipts.service.profiles import link_repo, list_repos
9: from receipts.service.session import Session
10: from tests.repos import TempRepo
11: 
12: 
13: def test_link_repo_links_the_repository_at_head(
14:     session: Session, blank_maya: Profile, git_repo: TempRepo
15: ) -> None:
16:     sha = git_repo.commit({"src/app.py": "print('hi')\n"}, "feat: add app")
17:     git_repo.git("remote", "add", "origin", "git@example.com:maya/practice.git")
18: 
19:     link = link_repo(session, blank_maya, git_repo.root / "src", all_history=False)
20: 
21:     assert link == RepoLink(
22:         link.id,
23:         blank_maya.id,
24:         git_repo.root.resolve(),
25:         sha,
26:         None,
27:         "git@example.com:maya/practice.git",
28:     )
29:     assert list_repos(session, blank_maya) == [link]
```

… 51 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/tests/service/test_profiles_edit.py
```

```
Read file ~/projects/proxify-hackathon-2026/tests/service/test_profiles_edit.py, lines 1-111
1: import pytest
2: 
3: from receipts.domain.catalog import UnknownGoalError
4: from receipts.domain.profile import Profile, SkillLevel
5: from receipts.domain.skills import UnknownSkillError
6: from receipts.errors import ReceiptsError
7: from receipts.service.profiles import (
8:     load_profile,
9:     remove_skill,
10:     set_daily_minutes,
11:     set_goal,
12:     set_skill,
13: )
14: from receipts.service.session import Session
15: 
16: 
17: @pytest.mark.parametrize(
18:     "text",
19:     [
20:         pytest.param("Python", id="name"),
21:         pytest.param("python", id="slug"),
22:         pytest.param("75", id="id"),
23:         pytest.param("  PYTHON ", id="padded-name"),
24:     ],
25: )
26: def test_set_skill_resolves_the_text_and_stores_the_level(
27:     session: Session, blank_maya: Profile, text: str
28: ) -> None:
29:     skill = set_skill(session, blank_maya, text, 3, 2.5)
```

… 82 more lines

→ `grep`

```
pattern: (?i)relative import|absolute import|docstring
path: ~/projects/proxify-hackathon-2026/docs/conventions.md
```

```
Found 1 matches
~/projects/proxify-hackathon-2026/docs/conventions.md:
  Line 48: - Docstrings are one line on public functions and classes, and say what they do, not how. Comments
```

→ `grep`

```
pattern: ^from \.
path: ~/projects/proxify-hackathon-2026/src
```

```
Found 2 matches
~/projects/proxify-hackathon-2026/src/receipts/cli/render/profiles.py:
  Line 10: from . import console, make_table


~/projects/proxify-hackathon-2026/src/receipts/cli/render/plans.py:
  Line 16: from . import console, make_table
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/conventions.md
offset: 35
limit: 50
```

````
Read file ~/projects/proxify-hackathon-2026/docs/conventions.md, lines 35-84
35: - **Choice:** what we went with.
36: - **Why:** the reasons and the trade-off accepted.
37: - **Agent's role:** what the agent did; where the owner steered or overruled it.
38: - **Commits:** filled in after pushing.
39: - **Looking back:** filled in on day 5.
40: ```
41: 
42: ## Code style
43: 
44: - Ruff does the formatting (line length 100) and the lint rule set in `pyproject.toml`.
45: - mypy runs in strict mode. A `# type: ignore[code]` always carries a reason.
46: - Naming: modules and functions in `snake_case`, functions start with a verb, types in
47:   `PascalCase`, constants in `UPPER_CASE`.
48: - Docstrings are one line on public functions and classes, and say what they do, not how. Comments
49:   only explain a non-obvious why.
50: - Prefer a frozen dataclass over a dict, an enum over string flags, and early returns over nesting.
51: - Keep modules to one responsibility and 200 lines at most, tests included. Split before growing.
52: 
53: ## Markdown
54: 
55: - Prose wraps at 100 characters, as the code does. Table rows (lines that start with `|`), `#`
56:   headings, fenced code blocks and frontmatter are exempt, because they can't always break without
57:   changing what they say. So are the work log's "Commits" lines: they list hashes, and its
58:   200-line cap counts every line. The starter kit's files under `docs/challenge/` keep their text
59:   as it came.
60: - Headings start with `#` and code goes in fenced blocks: no underlined headings and no indented
61:   code blocks, so `tests/test_conventions.py` can tell them from prose.
62: - A long expression goes in a fenced code block rather than an overflowing inline code span.
63: 
````

… 22 more lines

**Review of bfe3f76..c6a85e1 (S3 close and S4): fix first.** All gates pass, but there are 16 findings: 2 blockers, 2 majors, 6 minors and 6 nits.

**Blocker**
1. `src/receipts/domain/replan.py:33-36`: `to_json` dumps int keys, so `sort_keys` puts them in numeric order ("9" before "12"). Planning §7 says ids become decimal-string keys, which sort as text, and the fingerprint depends on this order. Fix: build the three maps with `str(skill_id)` keys and update `GOLDEN_JSON` ("12" before "9"). (Item 3: finding.)
2. `src/receipts/domain/replan.py:110-115`: change kind 7 lists the changed levels, then the dropped skills, in two separate sorts. Planning §7 counts both as one kind, and "within a kind, skills come in casefolded name order". Fix: merge them into one sorted list and update `test_describe_change_lists_the_kinds_in_order` to "AWS dropped…; Python level set to 3". (Item 4: finding.)

**Major**
3. `src/receipts/service/planning.py:106-109`: `rpartition` with no `:` gives `("", "", text)`, so `--add 88` fails with "A level is 1 to 5, not 88." and `--add 3` resolves `""`. Architecture §6 says only text after a `:` can be a level, and planning §1 resolves ids. Fix: `if not sep or not tail.isdecimal()`, plus tests for `"88"` and `"88:2"` (write the failing test first).
4. `src/receipts/cli/render/plans.py:126-127`: the reason sits in the `Panel` title, and Rich cuts a title to width − 4. At 80 columns a longer reason loses words, for example four "level set" changes. `COLUMNS=1000` hides this. Fix: print the reason as the panel's first body line, and add a test at `COLUMNS=80`.

**Minor**
5. `src/receipts/evidence/git.py:44`: `GitRepo.run` is public, but evidence §1 doesn't define it, and `args[0]` fails with `IndexError` when called with no arguments. Fix: rename it `_run` and test through `discover`, `head` and `remote_url`. The `shutil.which` check is fine. (Item 1: finding for `run`; accept `which`.)
6. `src/receipts/cli/gap.py:29-31`, `cli/path.py:14-16`, `cli/link.py:20-22`: a bool option without explicit names adds `--no-reset`, `--no-replan` and `--no-all-history`, which architecture §6 doesn't list. Fix: name the flag, as in `typer.Option("--reset", …)`, the way `--debug` already is.
7. `src/receipts/cli/context.py:43`: architecture §3 says the blind catch carries `# noqa: BLE001`, and this one doesn't. Ruff stays quiet because the handler has a bare `raise`, and RUF100 may reject an unused noqa. Fix: add the comment if ruff accepts it; otherwise the planner amends §3.
8. `tests/cli/test_profile.py:102`: compares raw `result.stdout`, but conventions "Tests" say to compare `Text.from_ansi(...).plain`. Fix: compare the plain text and keep the spaces, since the two-space Handle cell is the contract.
9. Several tests break when TMPDIR is under HOME, because `format_path` then prints `~`:
   - `test_init.py:36-55`, `test_link.py:14-41,72-91` and `test_profiles_link.py:57` assert the full temporary path without the `home` fixture;
   - `test_git_discover.py:46` has no `GIT_CEILING_DIRECTORIES`.

   Fix: use `home`, and `plain_folder` as the parent.
10. `docs/plans/2026-12-06-receipts-build.md`: S4's built items are unticked. Step 1 of "How a slice is run" says the builder ticks them. Fix: tick the six built items, and leave "Done when" and "Checkpoint" open.

**Nit**
11. `src/receipts/cli/context.py:37`: `if options.home` relies on a `Path` always being truthy. Use `is not None`.
12. `src/receipts/service/profiles.py:57`: `handle or …` treats `-p ""` as the active profile. Use `if handle is None`.
13. `src/receipts/service/planning.py:68-91`: `inputs.fingerprint()` runs up to three times and the same-inputs test is written twice. Compute both once; the local `daily` is used only once.
14. `src/receipts/store/paths.py:61,73`: `inputs.fingerprint()` is computed twice. Compute it once.
15. `src/receipts/cli/render/plans.py:19-20`: `\u2212` and `\u00d7` are escaped while the same file writes `→` and `·` literally. Also, the two `render/*.py` modules use `from . import`, while the rest of `src` imports absolutely.
16. `src/receipts/service/profiles.py:36-51`: three `if repo is not None` branches repeat what `link_repo` does. Use one branch.

**Builder items accepted, with the spec text each needs**
- 2: Evidence §1 should say that a start that isn't an existing folder raises `NotAGitRepoError` before git runs.
- 5: Architecture §5 should say `list_for` sorts by the expanded root `Path`.
- 6: Architecture §5 should say the DDL's columns and constraints bind, not its layout or comments.
- 7: The spec should say that a profile with no skills shows a table with only its header.
- 8: Architecture §7 should say `COLUMNS=1000`, because the "Next:" line and the transfer notes pass 200 characters. Output is compared squashed, with raw lines asserted where spacing is the contract. The goldens can stay as they are, because `test_flow` checks the spec's numbers separately. Finding 4 still needs its test at 80 columns.
- 9 (`tests/personas.py`), 10 (`_version`) and 12 (the heap-key survivor, which S3's domain tests catch) need no spec change.
- 11: I checked the trees of `fa47ec3`, `7ddd24f` and `b2244dd`: each holds only its own CLI tests, so the deselected files weren't committed yet. I couldn't re-run the gates at those commits (read-only).

**Gates** (working tree; all ran and passed)
- `ruff format --check`: 154 files already formatted.
- `ruff check`: all checks passed.
- `mypy`: no issues in 143 files.
- `pytest -q`: passed, 801 dots in the output.
- `GITHUB_ACTIONS=true pytest -q`: passed.
- `commit_msg.py --range bfe3f76..c6a85e1`: checked 21 commits, no problems.
- My own checks found no secrets, emails or home paths in the diff. The code is all Python, and the work log is about 180 lines.

**Verdict: fix first.** Blocker 2 · Major 2 · Minor 6 · Nit 6.

**User**

> Re-review S4 after the fixes: the range is `c6a85e1..9227b32`, 14 commits. Check that each of your 16 findings is fixed or ruled, look for anything the fixes broke, and run every gate again.
>
> The commits:
> - **Builder** (Sonnet), 12 commits, `c236ba2` to `dc6cca9`: findings 1–6, 8, 9 and 11–16, in the builder's numbering.
> - **`ddb27c7`** (planner, docs only). It holds:
>   - **Ruling 23 in the plan**, and S4's built boxes ticked (your #10).
>   - **Spec changes** for the builder choices you accepted:
>     - architecture §3: the `noqa` rule, your #7. The planner checked that ruff's RUF100 rejects `# noqa: BLE001` on `command_session`'s handler, because it re-raises under `--debug`, so §3 now says the blind catch there carries no `noqa`;
>     - architecture §5: the schema binds its columns, not its layout, and `Repos.list_for` sorts by the expanded root;
>     - architecture §6: `profile show`'s empty table and the panel with no title;
>     - architecture §7: `COLUMNS=1000`, squashed comparison, raw lines where spacing is the contract;
>     - evidence §1: `discover` on a start that isn't a folder.
>   - **The S5b spec**, which another reviewer has approved. It is out of scope here; just confirm it doesn't contradict S4's code.
> - **`9227b32`** (Haiku) answers your #15:
>   - the builder first wrote `−` and `×` literally, which ruff's RUF001 rejects as look-alikes, so it added a per-file ignore in `pyproject.toml`;
>   - the planner ruled that the escapes stay instead (`_MINUS = "\u2212"`, `_TIMES = "\u00d7"`), because those are the only two characters RUF001 flags in that file, while `→` and `·` pass;
>   - so the ignore is gone.
>
> The builder flagged three things; judge each:
> - **(a)** `GitRepo._run` keeps its `check=True` branch, but every S4 caller passes `check=False`. S5's `changes` will run git with `check=True`, so the planner keeps the branch for S5. S5's builder will be told to test its error path through `changes`, including the `mask_home` of git's stderr; a test of that was deleted with the direct `run` tests.
> - **(b)** `c4d3011` commits the failing test for finding 10 before its fix `2b72567`, so that commit alone fails its tests. History can't be rewritten.
> - **(c)** Finding 9 (`is not None`) got no test, because the behaviour doesn't change.
>
> The working tree has an uncommitted edit to `docs/specs/2026-12-06-receipts-examiner.md`: the planner's S6 draft, out of scope. Read specs as committed at `9227b32`.
>
> Report every finding by severity, and approve only with zero findings and every gate passing.

→ `shell`

```
command: git log --format='%h %s%n%(trailers)' c6a85e1..9227b32
workdir: ~/projects/proxify-hackathon-2026
```

```
9227b32 refactor(cli): spell the minus and times signs as escapes again
Decision: D3

ddb27c7 docs(specs): settle S5b and record the rulings from S4's review
Decision: D1
Decision: D2
Decision: D3
Decision: D6

dc6cca9 test: isolate the home directory where paths are asserted in full
Decision: D11

50e9697 test(cli): compare the profile list as plain text
Decision: D3

2b72567 fix(service): treat an empty profile handle as unknown
Decision: D3

91e201c refactor(cli): test the home option against None
Decision: D3

c4d3011 test(service): expect an empty handle to be an unknown profile
Decision: D3

01d246f fix(cli): name the reset, replan and all-history flags
Decision: D3

856e6d6 refactor(evidence): make GitRepo.run private
Decision: D3

```

… 15 more lines

→ `shell`

```
command: git diff --stat c6a85e1..9227b32
workdir: ~/projects/proxify-hackathon-2026
```

```
 docs/plans/2026-12-06-receipts-build.md            |  76 ++++--
 docs/specs/2026-12-06-receipts-architecture.md     | 277 +++++++++++++++++++--
 docs/specs/2026-12-06-receipts-evidence.md         | 107 ++++++--
 docs/specs/2026-12-06-receipts-examiner.md         |  15 +-
 docs/specs/2026-12-06-receipts-planning.md         |  36 ++-
 src/receipts/cli/context.py                        |   6 +-
 src/receipts/cli/gap.py                            |   2 +-
 src/receipts/cli/link.py                           |   5 +-
 src/receipts/cli/path.py                           |   2 +-
 src/receipts/cli/render/plans.py                   |   8 +-
 src/receipts/cli/render/profiles.py                |   3 +-
 src/receipts/domain/replan.py                      |  22 +-
 src/receipts/evidence/git.py                       |   8 +-
 src/receipts/service/planning.py                   |  29 +--
 src/receipts/service/profiles.py                   |  18 +-
 src/receipts/store/paths.py                        |   5 +-
 tests/cli/runner.py                                |   6 +-
 tests/cli/test_init.py                             |   2 +
 tests/cli/test_link.py                             |   2 +-
 tests/cli/test_options.py                          |  15 ++
 tests/cli/test_path.py                             |  16 ++
 tests/cli/test_profile.py                          |   3 +-
 tests/domain/test_replan_describe.py               |  13 +-
 tests/domain/test_replan_inputs.py                 |   4 +-
 tests/evidence/test_git_discover.py                |   5 +-
 .../{test_git_run.py => test_git_missing.py}       |  25 --
 tests/service/test_planning_gap.py                 |   2 +
 tests/service/test_profiles_link.py                |   1 +
 tests/service/test_profiles_load.py                |   8 +
 29 files changed, 561 insertions(+), 160 deletions(-)
```

→ `shell`

```
command: git status --short
workdir: ~/projects/proxify-hackathon-2026
```

```
 M docs/specs/2026-12-06-receipts-examiner.md
```

Gates first, then the code diff.

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
```

```
154 files already formatted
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
Success: no issues found in 143 source files
```

→ `shell`

```
command: uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  8%]
........................................................................ [ 17%]
........................................................................ [ 26%]
........................................................................ [ 35%]
........................................................................ [ 44%]
........................................................................ [ 53%]
........................................................................ [ 62%]
........................................................................ [ 71%]
........................................................................ [ 80%]
........................................................................ [ 89%]
........................................................................ [ 98%]
.............                                                            [100%]
```

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  8%]
........................................................................ [ 17%]
........................................................................ [ 26%]
........................................................................ [ 35%]
........................................................................ [ 44%]
........................................................................ [ 53%]
........................................................................ [ 62%]
........................................................................ [ 71%]
........................................................................ [ 80%]
........................................................................ [ 89%]
........................................................................ [ 98%]
.............                                                            [100%]
```

→ `shell`

```
command: uv run --quiet --script scripts/githooks/commit_msg.py --range c6a85e1..9227b32
workdir: ~/projects/proxify-hackathon-2026
```

```
commit-msg: checked 14 commits
```

→ `shell`

```
command: git diff c6a85e1..9227b32 -- src tests pyproject.toml
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/src/receipts/cli/context.py b/src/receipts/cli/context.py
index 66d29df..a7409cf 100644
--- a/src/receipts/cli/context.py
+++ b/src/receipts/cli/context.py
@@ -34,7 +34,11 @@ def get_options(ctx: typer.Context) -> Options:
 def command_session(ctx: typer.Context) -> Iterator[Session]:
     """Open a session for one command, and turn its failures into a message and exit code 1."""
     options = get_options(ctx)
-    env = {**os.environ, "RECEIPTS_HOME": str(options.home)} if options.home else os.environ
+    env = (
+        {**os.environ, "RECEIPTS_HOME": str(options.home)}
+        if options.home is not None
+        else os.environ
+    )
     try:
         with open_session(Settings.from_env(env), date.today()) as session:
             yield session
diff --git a/src/receipts/cli/gap.py b/src/receipts/cli/gap.py
index 463c164..4b530fd 100644
--- a/src/receipts/cli/gap.py
+++ b/src/receipts/cli/gap.py
@@ -27,7 +27,7 @@ def show_gap(
         typer.Option("--remove", metavar="SKILL", help="Drop a skill from the goal; repeatable."),
     ] = None,
     reset: Annotated[
-        bool, typer.Option(help="Forget the saved additions and removals first.")
+        bool, typer.Option("--reset", help="Forget the saved additions and removals first.")
     ] = False,
 ) -> None:
     """Show the gap between the profile and its goal; the flags are saved for next time."""
```

… 577 more lines

→ `shell`

```
command: git diff c6a85e1..9227b32 -- docs/plans
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/docs/plans/2026-12-06-receipts-build.md b/docs/plans/2026-12-06-receipts-build.md
index b7b220d..9879cba 100644
--- a/docs/plans/2026-12-06-receipts-build.md
+++ b/docs/plans/2026-12-06-receipts-build.md
@@ -136,25 +136,25 @@ detector matches, for writing the tasks).
 
 Specs: architecture §1–3, §5, §6 and §7; planning §7; evidence §1 (the part S4 builds).
 
-- [ ] `store/db.py` (`connect`, `MIGRATIONS` with schema v1, `now`); `store/store.py` and the
+- [x] `store/db.py` (`connect`, `MIGRATIONS` with schema v1, `now`); `store/store.py` and the
   `profiles`, `overrides`, `repos` and `paths` classes, each tested on a temporary database through
   the `store` fixture; `tests/conftest.py` also removes `COLUMNS` and `TERM` at import
   (architecture §7)
-- [ ] `errors.format_path`, tested on the home directory itself, a path inside it and one outside;
+- [x] `errors.format_path`, tested on the home directory itself, a path inside it and one outside;
   `errors.mask_home`, tested on text with and without the home path; `RepoLink` in
   `domain/profile.py`
-- [ ] `domain/replan.py`: `PlanInputs` with its JSON round trip and fingerprint, `plan_inputs`, and
+- [x] `domain/replan.py`: `PlanInputs` with its JSON round trip and fingerprint, `plan_inputs`, and
   `describe_change`, with a test for each kind of change in the reason
-- [ ] `evidence/git.py`: `GitRepo.discover`, `head` and `remote_url` with `NotAGitRepoError`,
+- [x] `evidence/git.py`: `GitRepo.discover`, `head` and `remote_url` with `NotAGitRepoError`,
   tested on temporary repos: a remote URL whose credentials are removed, an scp-style address, a
   local remote that gives `None`, and git missing from `PATH`
-- [ ] `service/session.py`, `service/profiles.py` and `service/planning.py` (`change_gap`,
+- [x] `service/session.py`, `service/profiles.py` and `service/planning.py` (`change_gap`,
   `refresh_path`), with a test for every error the services raise, and one showing that a failed
   call writes nothing
-- [ ] `cli/context.py`, the global options, and `init`, `profile …`, `goals`, `link`, `gap` and
+- [x] `cli/context.py`, the global options, and `init`, `profile …`, `goals`, `link`, `gap` and
```

… 80 more lines

→ `shell`

```
command: git diff c6a85e1..9227b32 -- docs/specs/2026-12-06-receipts-architecture.md
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/docs/specs/2026-12-06-receipts-architecture.md b/docs/specs/2026-12-06-receipts-architecture.md
index c97ffc9..789164b 100644
--- a/docs/specs/2026-12-06-receipts-architecture.md
+++ b/docs/specs/2026-12-06-receipts-architecture.md
@@ -26,10 +26,11 @@ src/receipts/
     profile.py             Profile, SkillLevel, Goal, GoalKind, LEVEL_NAMES, RepoLink
     catalog.py             Catalog, GoalTemplate, Analogue, StepTemplate, Requirement, generic_step(), UnknownGoalError
     gap.py                 GapOverrides, Transfer, GapItem, Gap, compute_gap()
-    path.py                Step, LearningPath, plan_path()
+    path.py                Step, LearningPath, plan_path(); find_step() from S5b
     progress.py            Proof, StepState, ReceiptView, StepProgress, Progress, PathDiff, progress(), path_diff(), eta(), sessions()
     replan.py              PlanInputs, plan_inputs(), describe_change() (planning spec §7)
-    hits.py                Hit, StoredHit: what detectors find and what the store keeps
+    hits.py                Hit, StoredHit: what detectors find and what the store keeps; build_permalink(), number_lines() from S5b
+    receipts.py            ExamStatus, Receipt, view_receipts() (§5), from S5b
   catalog/                 packaged data to domain types, validated with Pydantic, cached with functools.cache
     loader.py              build_graph(), build_catalog(); cached load_graph(), load_catalog(); exports CatalogError
     _read.py               CatalogError, read_file(), find_skill(), require_unique(): the readers' shared helpers, private to the package
@@ -56,20 +57,23 @@ src/receipts/
   store/
     db.py                  connect(), MIGRATIONS, now()
     store.py               Store: one connection, one object per table (§5)
-    profiles.py  overrides.py  repos.py  paths.py   from S4; hits.py  receipts.py from S5
+    profiles.py  overrides.py  repos.py  paths.py   from S4; hits.py  receipts.py from S5b
   service/                 use cases the CLI calls; the only layer that combines IO and domain
     session.py             Session, open_session(): what one command works with (§6)
-    profiles.py  planning.py  verifying.py  examining.py  hooks.py  demo.py
+    profiles.py  planning.py   from S4; scanning.py  verifying.py  progress.py  receipts.py from S5b
+    examining.py  hooks.py  demo.py   from S6 and S7
   cli/
```

… 361 more lines

→ `shell`

```
command: git diff c6a85e1..9227b32 -- docs/specs/2026-12-06-receipts-evidence.md docs/specs/2026-12-06-receipts-planning.md docs/specs/2026-12-06-receipts-examiner.md
workdir: ~/projects/proxify-hackathon-2026
```

````
diff --git a/docs/specs/2026-12-06-receipts-evidence.md b/docs/specs/2026-12-06-receipts-evidence.md
index cc716f2..8397809 100644
--- a/docs/specs/2026-12-06-receipts-evidence.md
+++ b/docs/specs/2026-12-06-receipts-evidence.md
@@ -91,7 +91,8 @@ S4 builds `discover`, `head` and `remote_url`, which `receipts link` needs, and
   repository at that root. When git exits non-zero, it raises `NotAGitRepoError(start)` with the
   resolved path, a `ReceiptsError` with the message
   `f"{format_path(start)} is not inside a git repository."` and the hint
-  `"Run git init there, or pass a path inside a repository."`.
+  `"Run git init there, or pass a path inside a repository."`. A start that isn't an existing
+  folder raises the same error before git runs.
 - `head()` runs `git rev-parse --verify --quiet HEAD`, and returns `None` when git exits
   non-zero, as it does before the first commit.
 - `remote_url()` runs `git remote get-url origin`, and returns `None` when git exits non-zero.
@@ -411,35 +412,99 @@ def pick_evidence(reqs: Sequence[Requirement], hits: Sequence[StoredHit], limit:
   `min_hits`; it stops at `limit`, and returns the hits in the order taken. So
   `python.typed_functions ×3` shows three functions.
 
-## 6. Verify (`service/verifying.py`)
+## 6. Verify (`service/scanning.py`, `service/verifying.py`)
+
+S5b builds `verify` without the exam, so every receipt it issues waits for one, unless `exam_mode`
+is `off`. S6 adds the exam (step 7), the keyword `exam: bool` and `--no-exam`; S7 adds the commit
+detectors (step 4) and `--hook` (§7). Steps 2 to 4 live in `service/scanning.py`, so neither
+module passes 200 lines.
 
 ```python
+@dataclass(frozen=True, slots=True)
+class ScanReport:                                               # service/scanning.py
+    head: str | None; scanned_commits: int; new_hits: int; warnings: tuple[str, ...]
````

… 207 more lines

→ `shell`

```
command: git log --format=%h%n%B -p c6a85e1..9227b32 -- pyproject.toml src/receipts/cli/render/plans.py
workdir: ~/projects/proxify-hackathon-2026
```

```
9227b32
refactor(cli): spell the minus and times signs as escapes again

Ruff's RUF001 flags a literal minus sign and multiplication sign as
look-alikes of - and x, so the named escapes keep the lint config free
of a per-file exception. The arrow and middle dot stay literal, because
ruff doesn't flag them.

Decision: D3


diff --git a/pyproject.toml b/pyproject.toml
index 1b2c904..0a0159e 100644
--- a/pyproject.toml
+++ b/pyproject.toml
@@ -43,8 +43,6 @@ max-args = 8
 # These run git with argument lists and a fixed executable name, so S603 and S607 don't apply.
 "src/receipts/evidence/git.py" = ["S603", "S607"]
 "src/receipts/service/hooks.py" = ["S603", "S607"]
-# The tables print a real minus sign and multiplication sign, which RUF001 mistakes for look-alikes.
-"src/receipts/cli/render/plans.py" = ["RUF001"]
 "scripts/githooks/*.py" = ["S603", "S607"]
 # Tests assert, compare with literal values, and drive git and the CLI in subprocesses.
 "tests/**/*.py" = ["S101", "PLR2004", "S603", "S607"]
diff --git a/src/receipts/cli/render/plans.py b/src/receipts/cli/render/plans.py
index db2cdd7..b9bfd8f 100644
--- a/src/receipts/cli/render/plans.py
+++ b/src/receipts/cli/render/plans.py
@@ -15,8 +15,8 @@ from receipts.domain.skills import SkillGraph
 from receipts.service.planning import PathView
```

… 76 more lines

**Re-review of S4 fixes, `c6a85e1..9227b32`: fix first.** 14 of the 16 findings are fixed and #7 and #15 are ruled, but the fix for #16 broke the write order in `create_profile`. All gates pass.

**Your 16 findings**
- **Fixed, with tests:**
  - #1: key order, `GOLDEN_JSON` updated.
  - #2: kind 7 merged, with a new test.
  - #3: `88` and `88:2` cases added.
  - #4: the reason is now the panel's first body line, with a test at 80 columns.
  - #6: the `--no-…` flags are gone, with a test per command.
  - #8: the profile list is compared via `Text.from_ansi`.
  - #9: tests that assert full paths use `home`, and the discover test sets a ceiling.
  - #12: an empty handle is now an unknown profile, with a test.
- **Fixed, no test needed:** #5 (`_run` is private), #10 (S4's boxes are ticked), #11 (`is not None`), #13, #14 and #16 (refactors). #15's relative imports are fixed.
- **Ruled:** #7 (architecture §3) and #15's escapes (`9227b32`). The `RUF001` ignore is gone.
- **S5b spec:** I found nothing in it that contradicts S4's code. `require_goal` and the panel helpers become public in S5b, as the spec says, and the panel's lines match the amended §6.

**Blocker**
1. `src/receipts/service/profiles.py:40-45`: the #16 refactor moved `repo.head()` and `repo.remote_url()` into `_store_link`, which `create_profile` now calls after `profiles.create` and `set_active`. Architecture §6 ("Order") says every input is resolved and the repository is discovered before the first write, so a failed command changes nothing. Before this change, both were read before any write. Now a failure there leaves an active profile with no link. Fix: read the baseline and remote right after `discover`, with a helper both services share, then write. Add a test that a failed read writes nothing.

**Minor**
2. `src/receipts/evidence/git.py:50-57`, builder's point (a): the `check=True` branch has no caller and no test in S4. The deleted `run` test was the only one covering the `mask_home` of git's stderr. Keeping the branch is fine, but ruling 23 and S5's box don't record the obligation. Fix: add to S5's `evidence/git.py` box "the error path through `changes`, with git's stderr passed through `mask_home`".
3. History, builder's point (b): two commits fail their tests, not one. `c4d3011` adds the test, `91e201c` comes next, and the fix only lands in `2b72567`. History can't be rewritten. Fix: record both shas in ruling 23. Also say in `docs/conventions.md` that a failing test and its fix land in the same commit, so `/check` passes at every commit.
4. `docs/plans/2026-12-06-receipts-build.md`, ruling 23: "16 points, all fixed" isn't accurate. #7 and #15's escapes were ruled, not fixed, and the escape ruling from `9227b32` isn't in the plan. Judges read the plan against the history. Fix: say which findings were fixed and which were ruled, and add the escape ruling.

**Nit**
5. `src/receipts/cli/render/plans.py:19-20`: `\u2212` and `\u00d7` sit beside a literal `→` and `·` with no reason given. Fix: add a one-line comment saying RUF001 flags those two as look-alikes.

**Builder's points**
- (a): accepted once finding 2 is done.
- (b): can't be undone; see finding 3.
- (c): accepted. A `Path` is always truthy, so `is not None` changes no behaviour and needs no test.

**Gates** (working tree; the uncommitted examiner spec draft doesn't affect them)
- `ruff format --check`: 154 files already formatted.
- `ruff check`: all checks passed.
- `mypy`: no issues in 143 files.
- `pytest -q`: passed, 805 dots in the output.
- `GITHUB_ACTIONS=true pytest -q`: passed.
- `commit_msg.py --range c6a85e1..9227b32`: checked 14 commits, no problems.
- My own checks found no secrets or home paths, and the code is all Python.

**Verdict: fix first.** Blocker 1 · Major 0 · Minor 3 · Nit 1.

**User**

> The fixes for your five findings are in `9227b32..a12503a`, three commits:
> - `00f4f92` (Sonnet): `create_profile` and `link_repo` now read the root, baseline and remote through a shared `_read_repo` right after discovery, before any write. A test parametrized over `head` and `remote_url` checks that a failed read leaves no profile and no active profile. That's your #1.
> - `5ca002b` (Sonnet): the RUF001 comment above `_MINUS` and `_TIMES`. That's your #5.
> - `a12503a` (planner, docs):
>   - Ruling 23 now says which findings were fixed and which were ruled, records the escape ruling and the create_profile catch, and names `c4d3011` and `91e201c`. That's your #3 and #4.
>   - `docs/conventions.md` now says a failing test lands in the same commit as its fix. That's your #3.
>   - S5's `evidence/git.py` box now asks for the error path through `changes`, with `mask_home` on git's stderr. That's your #2.
>
> Review the range, run every gate, and approve only with zero findings. The working tree still has the planner's uncommitted S6 spec draft under `docs/`; it is out of scope.

→ `shell`

```
command: git log --format='%h %s%n%b%n%(trailers)' 9227b32..a12503a
workdir: ~/projects/proxify-hackathon-2026
```

```
a12503a docs(plan): record which S4 findings were fixed and which were ruled
Ruling 23 now separates the fourteen findings that were fixed from the
two that were ruled: command_session carries no noqa, and the minus and
times signs stay escaped. It names the two commits that fail their own
tests, and the conventions now put a failing test and its fix in one
commit. S5's git box records the error path through changes, which
the S4 tests no longer cover.

Decision: D3
Decision: D9

Decision: D3
Decision: D9

5ca002b docs(cli): explain why the minus and times signs are escaped
Decision: D3

Decision: D3

00f4f92 fix(service): read the repository before create_profile writes
create_profile read HEAD and the remote after it had stored and
activated the profile, so a failing read left an active profile with
no link. Both are now read right after discovery, through a helper
that link_repo shares, and the writes follow.

Decision: D3

Decision: D3

```

→ `shell`

```
command: git diff 9227b32..a12503a
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/docs/conventions.md b/docs/conventions.md
index b971dc2..34b0432 100644
--- a/docs/conventions.md
+++ b/docs/conventions.md
@@ -78,7 +78,8 @@ about 12 lines: the whole log must stay under 200 lines.
 - CLI output is compared as plain text: `Text.from_ansi(result.output).plain`. Typer forces color
   when `GITHUB_ACTIONS`, `FORCE_COLOR` or `PY_COLORS` is set, so raw output differs in CI. To see
   the suite as CI does, run `GITHUB_ACTIONS=true uv run pytest`.
-- A bug fix starts with a test that fails.
+- A bug fix starts with a test that fails. The test lands in the same commit as its fix, so the
+  gates pass at every commit.
 - A **mutation check** shows that a test guards its rule: break the rule in the code under test
   (delete or invert its check), run the tests, see at least one fail, then restore the code and
   confirm the file is exactly as it was before the mutation (`git diff -- <file>` shows the same
diff --git a/docs/plans/2026-12-06-receipts-build.md b/docs/plans/2026-12-06-receipts-build.md
index 9879cba..b1a1055 100644
--- a/docs/plans/2026-12-06-receipts-build.md
+++ b/docs/plans/2026-12-06-receipts-build.md
@@ -167,7 +167,8 @@ Specs: evidence §1–5; architecture §1–3 and §7.
   added lines; a root commit; an empty commit and a commit that only deletes files, which both
   yield `(commit, [])`; a binary file; a quoted path and a path with a space; a pure rename and a
   renamed and edited file; an added code line that starts with `++`; an unknown sha in
-  `is_ancestor`; and each case where `read` gives `None`
+  `is_ancestor`; each case where `read` gives `None`; and git failing inside `changes`, which runs
+  `_run` with `check=True`, with git's stderr passed through `mask_home`
 - [ ] `domain/hits.py`, and the framework: `framework.py`, `syntax.py` and `run.py`. Tests cover
   registering, `applies_to`, line splitting, a file that fails to parse (including a
   `SyntaxWarning` that must stay silent), the match and symbol rules, substantive lines (a blank
@@ -380,12 +381,17 @@ Choices made while building, a short paragraph each. Real decisions also go in t
     review also split the scan into `service/scanning.py`, so `verifying.py` stays under 200 lines
```

… 146 more lines

→ `shell`

```
command: git status --short
workdir: ~/projects/proxify-hackathon-2026
```

```
 M docs/plans/2026-12-06-receipts-build.md
 M docs/specs/2026-12-06-receipts-architecture.md
 M docs/specs/2026-12-06-receipts-evidence.md
 M docs/specs/2026-12-06-receipts-examiner.md
```

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
```

```
154 files already formatted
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
Success: no issues found in 143 source files
```

→ `shell`

```
command: uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  8%]
........................................................................ [ 17%]
........................................................................ [ 26%]
........................................................................ [ 35%]
........................................................................ [ 44%]
........................................................................ [ 53%]
........................................................................ [ 62%]
........................................................................ [ 71%]
........................................................................ [ 80%]
........................................................................ [ 89%]
........................................................................ [ 98%]
...............                                                          [100%]
```

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  8%]
........................................................................ [ 17%]
........................................................................ [ 26%]
........................................................................ [ 35%]
........................................................................ [ 44%]
........................................................................ [ 53%]
........................................................................ [ 62%]
........................................................................ [ 71%]
........................................................................ [ 80%]
........................................................................ [ 89%]
........................................................................ [ 98%]
...............                                                          [100%]
```

→ `shell`

```
command: uv run --quiet --script scripts/githooks/commit_msg.py --range 9227b32..a12503a
workdir: ~/projects/proxify-hackathon-2026
```

```
commit-msg: checked 3 commits
```

**Re-review of the S4 fixes, `9227b32..a12503a`: fix first, for one nit.** The five findings are settled and every gate passes. The one new finding is a wording error in ruling 23.

**Your five findings**
- **#1, fixed in `00f4f92`.** `create_profile` reads the root, baseline and remote through `_read_repo` right after discovery, so both its writes come after every read. `link_repo` shares the helper and still writes nothing before its duplicate check. The new test runs over `head` and `remote_url` and checks that no profile and no active profile are left.
  - The test replaces a `GitRepo` method with one that raises. I accept that: it checks the service's write order, not how git behaves, and a real repository can't easily be made to fail those reads. It also lands in the same commit as the fix, as the new convention asks.
- **#2, fixed in `a12503a`.** S5's `evidence/git.py` box now asks for git failing inside `changes`, with git's stderr passed through `mask_home`.
- **#3, fixed in `a12503a`.** Ruling 23 names `c4d3011` and `91e201c`, and `docs/conventions.md` now puts a failing test in the same commit as its fix.
- **#4, fixed in `a12503a`.** Ruling 23 now separates the 14 fixed findings from the 2 ruled ones and records the escape ruling.
- **#5, fixed in `5ca002b`.** The RUF001 comment sits above `_MINUS` and `_TIMES`.

**Nit**
1. `docs/plans/2026-12-06-receipts-build.md`, ruling 23: it says "Two fix commits, `c4d3011` and `91e201c`, fail their own tests". Neither is a fix commit: `c4d3011` is `test(service)` and `91e201c` is `refactor(cli)`. Judges compare the plan with the history. Fix: write "Two commits of the fix round, `c4d3011` and `91e201c`, …".

**Gates** (working tree)
- `ruff format --check`: 154 files already formatted.
- `ruff check`: all checks passed.
- `mypy`: no issues in 143 files.
- `pytest -q`: passed, 807 dots in the output.
- `GITHUB_ACTIONS=true pytest -q`: passed.
- `commit_msg.py --range 9227b32..a12503a`: checked 3 commits, no problems.
- My own checks: no secrets or home paths, Python only, and the plan's lines in this range fit in 100 columns.

The working tree has uncommitted edits to the plan as well as to three specs, not only the S6 draft you mentioned. I left them out of scope and read the plan as committed at `a12503a`. The gates ran with those edits in place.

**Verdict: fix first.** Blocker 0 · Major 0 · Minor 0 · Nit 1.

**User**

> `9883a33` fixes your nit. Ruling 23 now reads "Two commits of the fix round, `c4d3011` and `91e201c`, fail their own tests …". It changes only that sentence. Check `a12503a..9883a33` and run the gates. Approve only if nothing is left anywhere in `c6a85e1..9883a33`. The uncommitted `docs/` edits are the S6 draft and stay out of scope.

→ `shell`

```
command: git show --format='%h %s%n%b' 9883a33
workdir: ~/projects/proxify-hackathon-2026
```

```
9883a33 docs(plan): call the two failing commits part of the fix round
Ruling 23 named c4d3011 and 91e201c fix commits, but one adds a test
and the other refactors; both belong to S4's fix round.

Decision: D9


diff --git a/docs/plans/2026-12-06-receipts-build.md b/docs/plans/2026-12-06-receipts-build.md
index b1a1055..576ac7c 100644
--- a/docs/plans/2026-12-06-receipts-build.md
+++ b/docs/plans/2026-12-06-receipts-build.md
@@ -392,6 +392,7 @@ Choices made while building, a short paragraph each. Real decisions also go in t
     isn't a folder, repositories sort by their expanded root, the schema's columns bind but not
     its layout, an empty skills table shows its header, and CLI tests run at `COLUMNS=1000` and
     compare squashed text. The re-review caught a refactor that wrote the new profile before
-    reading the repository's head; the reads come first again. Two fix commits, `c4d3011` and
-    `91e201c`, fail their own tests, because a failing test landed before its fix in `2b72567`.
-    History stays as it is, and the conventions now put a test and its fix in one commit.
+    reading the repository's head; the reads come first again. Two commits of the fix round,
+    `c4d3011` and `91e201c`, fail their own tests, because a failing test landed before its fix in
+    `2b72567`. History stays as it is, and the conventions now put a test and its fix in one
+    commit.
```

→ `shell`

```
command: git log --oneline a12503a..9883a33
workdir: ~/projects/proxify-hackathon-2026
```

```
9883a33 docs(plan): call the two failing commits part of the fix round
```

→ `shell`

```
command: uv run --locked ruff format --check .
workdir: ~/projects/proxify-hackathon-2026
```

```
154 files already formatted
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
Success: no issues found in 143 source files
```

→ `shell`

```
command: uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  8%]
........................................................................ [ 17%]
........................................................................ [ 26%]
........................................................................ [ 35%]
........................................................................ [ 44%]
........................................................................ [ 53%]
........................................................................ [ 62%]
........................................................................ [ 71%]
........................................................................ [ 80%]
........................................................................ [ 89%]
........................................................................ [ 98%]
...............                                                          [100%]
```

→ `shell`

```
command: GITHUB_ACTIONS=true uv run --locked pytest -q
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
........................................................................ [  8%]
........................................................................ [ 17%]
........................................................................ [ 26%]
........................................................................ [ 35%]
........................................................................ [ 44%]
........................................................................ [ 53%]
........................................................................ [ 62%]
........................................................................ [ 71%]
........................................................................ [ 80%]
........................................................................ [ 89%]
........................................................................ [ 98%]
...............                                                          [100%]
```

→ `shell`

```
command: uv run --quiet --script scripts/githooks/commit_msg.py --range c6a85e1..9883a33
workdir: ~/projects/proxify-hackathon-2026
```

```
commit-msg: checked 18 commits
```

→ `shell`

```
command: git status --short
workdir: ~/projects/proxify-hackathon-2026
```

```
 M docs/plans/2026-12-06-receipts-build.md
 M docs/specs/2026-12-06-receipts-architecture.md
 M docs/specs/2026-12-06-receipts-evidence.md
 M docs/specs/2026-12-06-receipts-examiner.md
```

→ `shell`

```
command: git grep -n -E '^.{101,}$' 9883a33 -- docs/plans/2026-12-06-receipts-build.md docs/conventions.md
workdir: ~/projects/proxify-hackathon-2026
```

```
error: Permission denied: shell
```

**S4 review, `c6a85e1..9883a33`: approve.** No findings are left anywhere in the range, and every gate ran and passed.

**`9883a33`:** the only change is ruling 23's sentence, which now reads "Two commits of the fix round, `c4d3011` and `91e201c`, …". That fixes the last nit. The sentence still reads correctly, and its longest line is 98 characters. The commit carries `Decision: D9`.

**Earlier findings:**
- All 21 are settled: 16 from the first review, 5 from the second and the last nit.
- 18 were fixed; three were ruled, each recorded in the specs or ruling 23:
  - `command_session` has no `noqa`;
  - the minus and times signs stay escaped;
  - the two commits that fail their own tests, `c4d3011` and `91e201c`, can't be changed, because history isn't rewritten.

**Gates** (working tree)
- `ruff format --check`: 154 files already formatted.
- `ruff check`: all checks passed.
- `mypy`: no issues in 143 source files.
- `pytest -q`: passed, 807 dots in the output.
- `GITHUB_ACTIONS=true pytest -q`: passed.
- `commit_msg.py --range c6a85e1..9883a33`: checked 18 commits, no problems.
- My own checks: no secrets or home paths, and the code is all Python.

I couldn't run `git grep` here to check line widths in the committed plan, so I measured the changed lines by hand. The conventions test passed on the working tree.

The uncommitted `docs/` edits (the plan and three specs) are out of scope as you said, and the gates ran with them in place.

**Verdict: approve.** Blocker 0 · Major 0 · Minor 0 · Nit 0.
