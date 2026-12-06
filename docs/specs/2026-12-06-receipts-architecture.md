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
  __init__.py              __version__
  __main__.py              python -m receipts
  settings.py              Settings.from_env()
  errors.py                ReceiptsError(message, hint) and subclasses
  domain/                  pure: types and rules, no IO, no clock (callers pass `today`)
    skills.py              Skill, SkillGraph, slug(), Prerequisite
    profile.py             Profile, SkillLevel, Goal, GoalKind, LEVEL_NAMES
    gap.py                 GapOverrides, Transfer, GapItem, Gap, compute_gap()
    path.py                Requirement, StepTemplate, Step, LearningPath, plan_path()
    progress.py            Proof, StepState, StepProgress, Progress, progress(), path_diff(), eta()
  catalog/                 packaged data to domain types, cached with functools.cache
    loader.py              load_graph(), load_catalog() -> Catalog
    generic.py             generic_steps(skill, level) for skills without curated steps
  evidence/                git to hits to receipts
    git.py                 GitRepo, Commit, FileChange, BlobReader
    detectors/__init__.py  Detector, Match, Hit, REGISTRY, COMMIT_REGISTRY, run_file(), run_commit()
    detectors/python.py    AST predicates
    detectors/patterns.py  path and regex predicates (Dockerfile, CI, SQL files)
    detectors/commits.py   commit-message predicates (the Git skill)
    detectors/notes.py     learning/<slug>/level-<n>.md notes
    redact.py              redact()
    match.py               requirements_met(), pick_evidence()
  examiner/                the LLM (pydantic-ai)
    schema.py              Citation, Verdict, Question, Grade, ExamContext, ExamOutcome
    agents.py              build_examiner(), build_questioner(), build_grader(), prompts
    grounding.py           check_citations()
    guard.py               injection_suspected()
    faults.py              FunctionModel fakes behind RECEIPTS_LLM_FAULT
    service.py             examine(), ask(), grade(): never raise
  store/
    db.py                  connect(), MIGRATIONS
    store.py               Store: typed reads and writes
  service/                 use cases the CLI calls; the only layer that combines IO and domain
    profiles.py  planning.py  verifying.py  examining.py  hooks.py  demo.py
  cli/
    __init__.py            app = typer.Typer(...), global options, sub-apps
    profile.py  gap.py  path.py  progress.py  exam.py  hook.py  demo.py
    render.py              Rich tables and panels; no decisions
  data/
    skills.json            byte-identical to /skills.json (a test enforces it)
    catalog/edges.toml  roles.toml  transfer.toml  steps/<skill-slug>.toml
    demo/                  Maya's scripted commits (E3)
tests/                     mirrors src/receipts/; conftest.py holds the shared fixtures
evals/                     examiner eval cases (E4), opt-in
scripts/githooks/          commit_msg.py, pre_push.py: the logic behind .githooks/ (standard library only)
```

## 2. Layering

`cli → service → {domain, catalog, evidence, examiner, store}`

- `domain` imports only the standard library.
- `catalog`, `evidence`, `examiner` and `store` import `domain` and never each other.
- Only `service` combines them.
- Only `cli` imports Typer or Rich.

`tests/test_architecture.py` parses every module under `src/receipts/` with `ast` and fails on a
forbidden import. The domain (gap, path, progress) is what a reviewer reads first. Keeping it pure
makes its tests run in microseconds and keeps IO at the edges.

## 3. Python idioms we hold to

- Python 3.13: `type` aliases and PEP 695 generics, `match`, `StrEnum`, `Self`, `@override`, and
  `@dataclass(frozen=True, slots=True)` for domain values.
- Pydantic v2 only where validation pays: LLM input and output, and parsing the TOML catalog.
  Domain types are dataclasses.
- `pathlib.Path` everywhere. `subprocess.run([...], check=True, capture_output=True, text=True)`
  with argument lists, never `shell=True`.
- Standard library first: `graphlib.TopologicalSorter` for ordering, `tomllib` for data, `sqlite3`
  for storage, `ast` for detectors, `difflib.get_close_matches` for "did you mean".
- `functools.cache` on catalog loaders, and generators for streaming commits and hits.
- Errors use `ReceiptsError(message: str, hint: str | None = None)`. The CLI prints the message and
  the hint and exits 1. Tracebacks are shown only with `--debug`.
- No `print` outside `cli/render.py`. Library code returns data.

## 4. Settings (`settings.py`)

```python
class Fault(StrEnum): TIMEOUT, API_ERROR, PRIMARY_DOWN, UNGROUNDED, INVALID, REFUSAL
class ExamMode(StrEnum): INLINE, BACKGROUND, OFF

@dataclass(frozen=True, slots=True)
class Settings:
    home: Path                  # RECEIPTS_HOME, else platformdirs.user_data_path("receipts", appauthor=False)
    model: str                  # RECEIPTS_MODEL, default "anthropic:claude-sonnet-5-5"
    fallback_model: str | None  # RECEIPTS_FALLBACK_MODEL, default "anthropic:claude-haiku-5-5"; "" disables
    llm_timeout_s: float        # RECEIPTS_LLM_TIMEOUT, default 45
    fault: Fault | None         # RECEIPTS_LLM_FAULT (see the examiner spec §6)
    exam_mode: ExamMode         # RECEIPTS_EXAM_MODE, default inline; the hook uses background

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> Self: ...
    @property
    def db_path(self) -> Path: ...         # home / "receipts.db"
    @property
    def log_path(self) -> Path: ...        # home / "logs" / "receipts.log"
    def llm_available(self, env: Mapping[str, str] = os.environ) -> bool: ...
```

`llm_available()` is true when a fault is set. Otherwise it checks that the provider's key variable
is non-empty: `{"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}`, keyed by the model
prefix. An unknown prefix counts as available, and pydantic-ai reports the problem. receipts never
reads a key's value, never stores it, and never logs it. An invalid value in any variable raises
`ReceiptsError` naming the variable.

## 5. Storage (`store/`)

`connect(path)` creates the parent directory, opens `sqlite3.connect(path)`, sets
`row_factory = sqlite3.Row`, runs `PRAGMA foreign_keys = ON`, and applies pending migrations.
`MIGRATIONS: tuple[str, ...]` holds ordered SQL scripts. Script `i` runs as
`BEGIN; <script>; PRAGMA user_version = i+1; COMMIT;` through `executescript`, but only when
`PRAGMA user_version` ≤ i. Units of work use `with conn:`.

Schema v1 (all timestamps are ISO 8601 UTC text):

```sql
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);            -- active_profile
CREATE TABLE profiles (
  id INTEGER PRIMARY KEY, handle TEXT NOT NULL UNIQUE,
  experience_years REAL NOT NULL DEFAULT 0, daily_minutes INTEGER NOT NULL DEFAULT 30 CHECK (daily_minutes > 0),
  goal_kind TEXT CHECK (goal_kind IN ('role','project','stack')), goal_key TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE profile_skills (
  profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE, skill_id INTEGER NOT NULL,
  level INTEGER NOT NULL CHECK (level BETWEEN 1 AND 5), years REAL NOT NULL DEFAULT 0,
  PRIMARY KEY (profile_id, skill_id));
CREATE TABLE gap_overrides (
  profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE, skill_id INTEGER NOT NULL,
  action TEXT NOT NULL CHECK (action IN ('add','remove')), level INTEGER CHECK (level BETWEEN 1 AND 5),
  PRIMARY KEY (profile_id, skill_id));
CREATE TABLE repos (
  id INTEGER PRIMARY KEY, profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  root TEXT NOT NULL, baseline_sha TEXT, cursor_sha TEXT, remote_url TEXT, UNIQUE (profile_id, root));
CREATE TABLE hits (
  id INTEGER PRIMARY KEY, repo_id INTEGER NOT NULL REFERENCES repos(id) ON DELETE CASCADE,
  detector TEXT NOT NULL, commit_sha TEXT NOT NULL, committed_at TEXT NOT NULL, path TEXT NOT NULL,
  line_start INTEGER NOT NULL, line_end INTEGER NOT NULL, symbol TEXT NOT NULL, excerpt TEXT NOT NULL,
  added_lines TEXT NOT NULL DEFAULT '[]',                -- JSON list of the excerpt lines the commit added
  UNIQUE (repo_id, detector, commit_sha, path, line_start));
CREATE TABLE paths (
  id INTEGER PRIMARY KEY, profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  revision INTEGER NOT NULL, fingerprint TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL,
  UNIQUE (profile_id, revision));
CREATE TABLE path_steps (
  path_id INTEGER NOT NULL REFERENCES paths(id) ON DELETE CASCADE, position INTEGER NOT NULL,
  step_key TEXT NOT NULL, skill_id INTEGER NOT NULL, level INTEGER NOT NULL, minutes INTEGER NOT NULL,
  depends_on TEXT NOT NULL,                                                   -- JSON list of step keys
  PRIMARY KEY (path_id, step_key));
CREATE TABLE receipts (
  id INTEGER PRIMARY KEY, profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  step_key TEXT NOT NULL, skill_id INTEGER NOT NULL, level INTEGER NOT NULL,
  proof TEXT NOT NULL CHECK (proof IN ('claimed','evidenced','examined','defended','rejected')),
  repo_id INTEGER REFERENCES repos(id) ON DELETE SET NULL, commit_sha TEXT,
  exam_status TEXT NOT NULL DEFAULT 'none' CHECK (exam_status IN ('none','pending','done')),
  exam_note TEXT, verdict_json TEXT, defense_json TEXT, skipped_reason TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, UNIQUE (profile_id, step_key));
CREATE TABLE receipt_hits (
  receipt_id INTEGER NOT NULL REFERENCES receipts(id) ON DELETE CASCADE,
  hit_id INTEGER NOT NULL REFERENCES hits(id) ON DELETE CASCADE, PRIMARY KEY (receipt_id, hit_id));
```

Step titles and texts are not stored: they come from the catalog through `step_key`
(`"<skill-slug>:<level>:<template-key>"`). The key is stable across path revisions, and that is what
lets receipts carry over. A skipped step is a receipt row with `proof='claimed'` and a
`skipped_reason`.

`Store` wraps one connection and exposes typed methods. These are the minimum:

```python
class Store:
    @classmethod
    def open(cls, path: Path) -> Self
    def close(self) -> None                                  # also usable as a context manager
    def create_profile(self, handle: str, experience_years: float, daily_minutes: int) -> Profile
    def profile(self, handle: str) -> Profile | None         # with skills and goal loaded
    def profiles(self) -> list[Profile]
    def active_handle(self) -> str | None
    def set_active(self, handle: str) -> None
    def update_profile(self, profile_id: int, *, experience_years: float | None = None,
                       daily_minutes: int | None = None, goal: Goal | None = None) -> None
    def set_skill(self, profile_id: int, skill_id: int, level: int, years: float) -> None
    def remove_skill(self, profile_id: int, skill_id: int) -> None
    def overrides(self, profile_id: int) -> GapOverrides
    def set_override(self, profile_id: int, skill_id: int, action: Literal["add", "remove"], level: int | None) -> None
    def clear_overrides(self, profile_id: int) -> None
    def link_repo(self, profile_id: int, root: Path, baseline: str | None, remote: str | None) -> RepoLink
    def repos(self, profile_id: int) -> list[RepoLink]
    def set_cursor(self, repo_id: int, sha: str) -> None
    def save_hits(self, repo_id: int, hits: Iterable[Hit]) -> int          # INSERT OR IGNORE; returns rows added
    def hits(self, profile_id: int, detectors: Collection[str]) -> list[StoredHit]
    def save_path(self, profile_id: int, path: LearningPath, fingerprint: str, reason: str) -> int
    def current_path(self, profile_id: int) -> StoredPath | None            # latest revision
    def path_revision(self, profile_id: int, revision: int) -> StoredPath | None
    def receipts(self, profile_id: int) -> dict[str, Receipt]                # by step_key
    def save_receipt(self, receipt: Receipt, hit_ids: Sequence[int] = ()) -> Receipt
    def pending_exams(self, profile_id: int) -> list[Receipt]
```

`RepoLink`, `StoredHit` (a `Hit` plus `id` and `repo_id`), `StoredPath` (revision, fingerprint,
reason, steps) and `Receipt` are frozen dataclasses in `store/store.py`. `Receipt` uses the domain
`Proof` enum.

## 6. CLI surface (`cli/`)

Global options: `--profile/-p HANDLE` (default: the active profile), `--home PATH` (overrides
`RECEIPTS_HOME`), `--debug`. Read commands also take `--json`, which prints the same data as JSON
(dataclasses through `dataclasses.asdict`, with dates as ISO strings).

| Command | Does |
|---|---|
| `receipts init [--handle H] [--goal G] [--daily-minutes N] [--years N]` | Creates a profile (Rich prompts for missing values), makes it active, and links the current repo if it is a git repo (baseline = HEAD). |
| `receipts profile show \| list \| use H` | Show, list, or switch profiles. |
| `receipts profile skill set SKILL LEVEL [--years N]` / `skill rm SKILL` | Edit skills. SKILL resolves by name, slug, id or alias, with suggestions on a miss. |
| `receipts profile goal set GOAL` / `profile daily N` | Set the goal (role or project key, `stack:<skill>`, or a skill name) or the daily minutes. |
| `receipts goals` | List goal templates. |
| `receipts link [PATH] [--all-history]` | Link a practice repo. `--all-history` sets no baseline, so old commits count. |
| `receipts gap [--add SKILL[:LEVEL]]... [--remove SKILL]... [--reset]` | Show the gap. The flags persist overrides first. LEVEL defaults to one above the profile's level for that skill, at most 5. |
| `receipts path [--replan]` | Show the current path. A replan happens automatically when the inputs change (planning spec §6); `--replan` forces one. A new revision prints its diff. |
| `receipts verify [--repo PATH] [--hook] [--no-exam]` | Scan new commits, issue receipts, examine them (per `exam_mode`), and print the report. `--hook` means terse output, background exams and always exit 0. |
| `receipts next` | The next step: task, proof needed, sessions, and the last micro-task if any. |
| `receipts status` | Progress by proof level, proven level per skill, ETA, and pending exams. |
| `receipts receipt STEP` | One receipt: hits with excerpts, verdict, defence, and a permalink if the remote is GitHub. |
| `receipts claim STEP` / `skip STEP --reason TEXT` | Mark a step done without evidence. |
| `receipts exam [STEP] [--pending] [--quiet]` | Examine one receipt, or all pending ones. `--quiet` prints nothing (the hook's background run). |
| `receipts defend STEP` | Explain-back (E2). |
| `receipts hook install \| uninstall` | Post-commit hook (E1). |
| `receipts demo [--dir D] [--pause] [--no-llm]` | Sandbox demo (E3). |
| `receipts export [--out FILE]` | Proof portfolio (E5). |
| `receipts doctor` | git version, DB path, whether an LLM key is present (never its value), the active fault. |

STEP is a 1-based position in the current path or a unique prefix of a step key. Exit codes: 0 for
success, 1 for `ReceiptsError`, 2 for usage errors (from Typer). `verify --hook` always exits 0, so
it never blocks a commit.

## 7. Tests (`tests/`)

- They mirror the package layout, use plain `assert`, and put case tables in
  `pytest.mark.parametrize`.
- `conftest.py` provides:
  - `git_repo(tmp_path)`: a repo with a commit helper,
    `commit(files: dict[str, str], message: str) -> str`.
  - `store(tmp_path)`: a migrated `Store`.
  - `graph` and `catalog`: the packaged data.
  - `maya`: the persona's `Profile`.
- No network: `pydantic_ai.models.ALLOW_MODEL_REQUESTS = False` is set in `conftest.py`. LLM
  behaviour is tested with `FunctionModel`.
- CLI flows run through `typer.testing.CliRunner`, with `RECEIPTS_HOME` set to `tmp_path`.
- `tests/test_architecture.py` enforces §2. `tests/catalog/test_catalog.py` checks that every
  detector the catalog names exists in the registry, and that `data/skills.json` equals
  `/skills.json` byte for byte when the repo root is present.

## 8. Tooling

- `pyproject.toml`: `requires-python = ">=3.13"`; build backend `uv_build`;
  `[project.scripts] receipts = "receipts.cli:app"`.
- Runtime dependencies: `typer`, `pydantic`, `pydantic-ai-slim[anthropic]`, `platformdirs`.
- Dev group: `pytest`, `pytest-cov`, `mypy`, `ruff`.
- Ruff: line length 100, target `py313`. Rules:
  `E W F I UP B SIM C4 RUF PT PTH RET ARG N PL S BLE TC`, with `[tool.ruff.lint.pylint]
  max-args = 8`. `S603`/`S607` (subprocess) are allowed in `evidence/git.py`, `service/hooks.py`
  and `scripts/githooks/` only, with the reason in a comment. Tests also allow `S101` (assert) and
  `PLR2004` (magic values).
- mypy: `strict = true`, with the pydantic plugin. It checks `src`, `tests` and `scripts`.
- pytest: `testpaths = ["tests"]`, `addopts = "-q --strict-markers"`, and an `eval` marker that is
  deselected by default.
- CI (`.github/workflows/ci.yml`), on push and pull request: `astral-sh/setup-uv`,
  `uv sync --locked`, then `ruff format --check`, `ruff check`, `mypy`, `pytest`.
