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
    hits.py                Hit, StoredHit: what detectors find and what the store keeps
  catalog/                 packaged data to domain types, validated with Pydantic, cached with functools.cache
    loader.py              build_graph(), build_catalog(); cached load_graph(), load_catalog(); exports CatalogError
    _read.py               CatalogError, read_file(), find_skill(), require_unique(): the readers' shared helpers, private to the package
    _schema.py             the Pydantic models of the TOML files, private to the package
    _steps.py              build_steps(): the step files' rules, private to the package
    _version.py            hash_toml_files(): the catalog's version, private to the package
  evidence/                git to hits
    git.py                 GitRepo, Commit, FileChange, BlobReader, NotAGitRepoError
    detectors/__init__.py  Detector, Match, REGISTRY, COMMIT_REGISTRY, run_file(), run_commit()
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
    render.py              the Rich consoles, tables and panels: all output, no decisions
  data/
    skills.json            byte-identical to /skills.json (a test enforces it)
    catalog/edges.toml  roles.toml  transfer.toml  steps/<skill-slug>.toml
    demo/                  Maya's scripted commits (E3)
tests/                     mirrors src/receipts/; conftest.py holds the shared fixtures
evals/                     examiner eval cases (E4), opt-in
scripts/githooks/          commit_msg.py, pre_push.py: the logic behind .githooks/ (standard library only)
.githooks/                 commit-msg, pre-push: two-line shims that run scripts/githooks (§9)
.github/workflows/ci.yml   the gates and the commit rules on every push and pull request (§9)
```

## 2. Layering

`cli → service → {domain, catalog, evidence, examiner, store}`

A module's layer is the first name after `receipts`: `receipts.domain.gap` is in `domain`, and the
root modules `receipts.errors` and `receipts.settings` are layers of their own. Every layer may
import its own modules and the standard library (`sys.stdlib_module_names`), plus:

| Layer | First-party layers it may import | Third-party packages |
|---|---|---|
| `errors` | none | none |
| `settings` | `errors` | any but Typer, Rich and Click |
| `domain` | `errors` | none |
| `catalog`, `evidence`, `store` | `domain`, `errors` | any but Typer, Rich and Click |
| `examiner` | `domain`, `errors`, `settings` | any but Typer, Rich and Click |
| `service` | all but `cli` | any but Typer, Rich and Click |
| `cli` | `service`, `domain`, `errors`, `settings` | any |
| `receipts` (the root `__init__.py`) | none | none |
| `receipts.__main__` | `cli` | none |

Any module may also import the root package `receipts`, which holds only `__version__`. So
`catalog`, `evidence`, `examiner` and `store` never import each other, and only `service` combines
them. A value type that two layers share lives in `domain`: the `Catalog` that `catalog` loads and
the domain plans with, and the `Hit` that `evidence` finds and `store` keeps.

`tests/test_architecture.py` reads every module under `src/receipts/` with `ast` and reports every
break of this table at once. Every import counts: relative imports are resolved, and imports inside
functions or `if TYPE_CHECKING:` blocks count too. The test also fails when a package under
`src/receipts/` has no row. `tests/test_architecture_rules.py` and
`tests/test_architecture_allowed.py` prove the checker (`tests/layering.py`) on small hand-written
packages: some break each rule, and some make every import the table allows. The domain (gap,
path, progress) is what a reviewer reads first. Keeping it pure makes its tests run in
microseconds and keeps IO at the edges.

## 3. Python idioms we hold to

- Python 3.13: `type` aliases and PEP 695 generics, `match`, `StrEnum`, `Self`, `@override`, and
  `@dataclass(frozen=True, slots=True)` for domain values.
- Pydantic v2 only where validation pays: LLM input and output, and parsing the TOML catalog.
  Domain types are dataclasses.
- `pathlib.Path` everywhere. Subprocesses take argument lists, never `shell=True`:
  `subprocess.run([...], check=True, capture_output=True, encoding="utf-8")`, with `check=False`
  only where the caller reads the return code. Text is always UTF-8, never the locale's default,
  in files too.
- Standard library first: `graphlib.TopologicalSorter` for ordering, `tomllib` for data, `sqlite3`
  for storage, `ast` for detectors, `difflib.get_close_matches` for "did you mean".
- `functools.cache` on catalog loaders, and generators for streaming commits and hits.
- Errors use `ReceiptsError(message: str, hint: str | None = None)`. The CLI prints the message and
  the hint and exits 1. Tracebacks are shown only with `--debug`.
- No `print` outside `cli/render.py`. Library code returns data.
- Typer options and arguments are declared with `Annotated[...]`, never as call defaults.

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

`Fault` and `ExamMode` are `StrEnum`s with `auto()`, so their values are the lowercase member
names: `timeout`, `api_error`, `primary_down`, `ungrounded`, `invalid`, `refusal`; `inline`,
`background`, `off`.

| Variable | Default | Valid value | Error when invalid |
|---|---|---|---|
| `RECEIPTS_HOME` | the platformdirs path | any path; `~` is expanded, then `Path.resolve()` | none |
| `RECEIPTS_MODEL` | `anthropic:claude-sonnet-5-5` | `provider:model`, matching `[a-z][a-z0-9-]*:\S+` | "RECEIPTS_MODEL must look like provider:model, such as anthropic:claude-sonnet-5-5" |
| `RECEIPTS_FALLBACK_MODEL` | `anthropic:claude-haiku-5-5` | the same form; set but blank gives `None` (no fallback) | the same sentence, naming this variable |
| `RECEIPTS_LLM_TIMEOUT` | `45.0` | a finite number of seconds above 0 | "RECEIPTS_LLM_TIMEOUT must be a number of seconds above 0, not '<value>'" |
| `RECEIPTS_LLM_FAULT` | `None` | a `Fault` value, in any case | "RECEIPTS_LLM_FAULT must be one of timeout, api_error, …, not '<value>'" |
| `RECEIPTS_EXAM_MODE` | `inline` | an `ExamMode` value, in any case | "RECEIPTS_EXAM_MODE must be one of inline, background, off, not '<value>'" |

- Values are stripped. A blank value counts as unset, except for `RECEIPTS_FALLBACK_MODEL`.
- Each error is a `ReceiptsError` with the hint "Unset it to use the default." The model errors
  don't echo the value, in case a key was pasted into the wrong variable.
- `from_env` does no IO: it creates no directory and reads no other variable.

`llm_available()` is true when a fault is set. Otherwise it checks that the provider's key variable
is non-empty: `{"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}`, keyed by the prefix
of `model`. An unknown prefix counts as available, and pydantic-ai reports the problem. receipts
never reads a key's value beyond that check, never stores it, and never logs it.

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

`RepoLink`, `StoredPath` (revision, fingerprint, reason, steps) and `Receipt` are frozen
dataclasses in `store/store.py`. `Receipt` uses the domain `Proof` enum. `StoredHit` (a `Hit` plus
`id` and `repo_id`) lives in `domain/hits.py`, because `evidence/match.py` reads it too (§2).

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
- `tests/` and every folder in it are packages (`__init__.py`), so test modules keep unique names
  for pytest and mypy.
- `conftest.py` provides:
  - `git_repo`: an empty repository on branch `main` in `tmp_path`, as a `TempRepo`. That class
    lives in `tests/repos.py`, because tests import it, and has `root: Path`,
    `git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]` (runs in `root`,
    text mode, output captured) and
    `commit(files: Mapping[str, str], message: str) -> str` (writes the files, stages everything,
    commits, and returns the full sha). Through `monkeypatch`, it first removes every `GIT_*`
    variable from the environment, then sets `GIT_CONFIG_GLOBAL` to an empty file in `tmp_path`,
    `GIT_CONFIG_NOSYSTEM=1`, and the author and committer to `Test <test@example.com>`. No user
    config, no hook environment and no real identity reaches a test repo, and code under test that
    runs git inherits the same isolation.
  - `git_repo_in_cwd`: `git_repo` with the working directory moved to its root, for code under
    test that runs git where it stands, such as the hook scripts.
  - From S2: `graph` and `catalog`, the packaged data, and `maya`, the persona's domain `Profile`
    (planning spec §4). From S4: `store`, a migrated `Store` in `tmp_path`.
- No network: `pydantic_ai.models.ALLOW_MODEL_REQUESTS = False` is set in `conftest.py`. LLM
  behaviour is tested with `FunctionModel`.
- CLI flows run through `typer.testing.CliRunner`, with `RECEIPTS_HOME` set to `tmp_path`.
- `tests/test_architecture.py` enforces §2. `tests/catalog/test_catalog.py` checks that
  `data/skills.json` equals `/skills.json` byte for byte when the repo root is present, and from
  S5, that every detector the catalog names is in `REGISTRY` or `COMMIT_REGISTRY`.
- `tests/test_conventions.py` checks the two rules of `docs/conventions.md` that a tool can: the
  Markdown line width, and that every Python module is 200 lines or fewer.

## 8. Tooling

Don't run `uv init`: the repository already has its README and git. Write `pyproject.toml` as below,
then run `uv add typer rich pydantic "pydantic-ai-slim[anthropic]" platformdirs` and
`uv add --dev pytest pytest-cov mypy ruff`. They fill in the two empty lists with lower bounds at
the newest versions, and create `uv.lock`. `.python-version` holds `3.13`.

```toml
[project]
name = "receipts"
version = "0.1.0"
description = "A learning path that checks its own homework."
readme = "README.md"
requires-python = ">=3.13"
dependencies = []

[project.scripts]
receipts = "receipts.cli:app"

[dependency-groups]
dev = []

[build-system]
requires = ["uv_build>=0.13.13,<0.14"]
build-backend = "uv_build"

[tool.ruff]
line-length = 100
target-version = "py313"
# ruff 0.17 also formats the Python blocks in Markdown, which would rewrite the specs.
extend-exclude = ["docs"]

[tool.ruff.lint]
select = ["E", "W", "F", "I", "UP", "B", "SIM", "C4", "RUF", "PT", "PTH", "RET", "ARG", "N", "PL", "S", "BLE", "TC"]

[tool.ruff.lint.pylint]
max-args = 8

[tool.ruff.lint.per-file-ignores]
# These run git with argument lists and a fixed executable name, so S603 and S607 don't apply.
"src/receipts/evidence/git.py" = ["S603", "S607"]
"src/receipts/service/hooks.py" = ["S603", "S607"]
"scripts/githooks/*.py" = ["S603", "S607"]
# Tests assert, compare with literal values, and drive git and the CLI in subprocesses.
"tests/**/*.py" = ["S101", "PLR2004", "S603", "S607"]

[tool.mypy]
strict = true
files = ["src", "tests", "scripts"]
plugins = ["pydantic.mypy"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
addopts = "-q --strict-markers -m 'not eval'"
markers = ["eval: examiner evals against the real model; opt in with -m eval"]
```

- No `authors` field: the `check` skill flags email addresses.
- `rich` is listed although Typer brings it, because `cli/render.py` imports it.
- `scripts/` and `scripts/githooks/` are packages too, so mypy and the tests see
  `scripts.githooks.commit_msg` under one name; `pythonpath = ["."]` lets the tests import it.
- `eval` tests run only with `-m eval`, which overrides the `-m` in `addopts`.

## 9. Git hooks and CI

Judges read the work log against the git history, and history is never rewritten, so a malformed
commit can't be fixed later. Two hooks check each commit and push locally, and CI checks the same
rules on every push.

**Shims.** `.githooks/commit-msg` and `.githooks/pre-push` are committed executable (mode
`100755`) and hold two lines each, for example:

```sh
#!/bin/sh
exec uv run --quiet --script scripts/githooks/commit_msg.py "$@"
```

Git runs hooks from the root of the working tree, so the relative path holds. Each script in
`scripts/githooks/` starts with PEP 723 metadata (`requires-python = ">=3.13"`,
`dependencies = []`), uses only the standard library, is typed and linted like `src/`, and ends with
`if __name__ == "__main__": raise SystemExit(main())`. It prints its problems to stderr, one per
line, prefixed with the hook's name (`commit-msg:`, `pre-push:`), and exits 1 when there is any.

**`scripts/githooks/commit_msg.py`**

```python
TYPES: frozenset[str]      # the backticked words of the Types item in docs/conventions.md
SCOPES: frozenset[str]     # the backticked words of the Scopes item
def clean(raw: str) -> str                                  # drops `#` lines and everything from git's scissors line
def check_message(message: str, worklog: str) -> list[str]  # the problems; empty when the message is fine
def main(argv: Sequence[str] | None = None) -> int
```

`check_message` reports, in this order:

1. A first line that isn't `type(scope)!: description`, where the scope and `!` are optional. A
   type outside `TYPES` or a scope outside `SCOPES` is named, with the allowed values.
2. A first line longer than 72 characters.
3. A body that doesn't follow a blank line.
4. A `Decision` trailer whose value isn't exactly one ID: `D` and a number without leading zeros.
   Trailers are read with `git interpret-trailers --parse`, the parser behind
   `git log %(trailers)`; keys compare case-insensitively.
5. A decision with no `### Dn. ` heading in `worklog`: "D99 is not logged in .worklog/README.md".
6. A `Co-authored-by:` line anywhere, in any case.
7. An AI attribution line: one that starts with "Generated with" or "Generated by", after any
   characters that aren't letters.

`main` has two modes:

- `commit_msg.py MSG_FILE`, the hook: cleans the file and passes when nothing is left, since git
  then aborts the empty commit itself. The work log is the staged copy
  (`git show :.worklog/README.md`), or empty when there is none. A failure ends with the hint
  "Your message is in .git/COMMIT_EDITMSG: fix it and run git commit -e -F .git/COMMIT_EDITMSG".
- `commit_msg.py --range REVS`, for CI: checks each commit of
  `git rev-list --no-merges --reverse REVS` against the work log in that commit's own tree
  (`git show <sha>:.worklog/README.md`). That is the rule itself: a decision is logged in the
  commit that first names it, or earlier. Problems start with the short sha, and success prints how
  many commits were checked.

**`scripts/githooks/pre_push.py`** reads git's stdin lines,
`<local ref> <local sha> <remote ref> <remote sha>`; its two arguments, the remote's name and URL,
are unused. It reports:

- a deletion (local sha all zeros): "refusing to delete <remote ref>";
- an update whose remote sha isn't an ancestor of the local sha (`git merge-base --is-ancestor`
  exits 1): "refusing a non-fast-forward push to <remote ref>: published history is never
  rewritten";
- any other exit of that command, such as for an unknown remote sha: "cannot check the push to
  <remote ref>; run git fetch first".

A new remote ref (remote sha all zeros) passes. "All zeros" covers SHA-1 and SHA-256 lengths.

**Tests (`tests/githooks/`)**

- Parametrized tables for `check_message` (each rule, passing and failing) and `clean` (comments,
  scissors).
- `TYPES` and `SCOPES` equal the backticked words of the Types and Scopes items in
  `docs/conventions.md`, so the hook and the docs can't drift.
- Both shims are executable.
- End to end, in `git_repo` with `.githooks/` and `scripts/githooks/` copied in and
  `core.hooksPath` set to `.githooks` in that repo only:
  - a well-formed commit with a logged `Decision: D1` succeeds;
  - `Decision: D99`, a malformed subject and a `Co-authored-by` trailer are each rejected;
  - against a bare remote in `tmp_path`, a push and a new branch pass, while a force-push of
    rewritten history and a branch deletion are rejected.
- The end-to-end tests need `uv` on `PATH`, and skip with that reason when it is missing.

**CI (`.github/workflows/ci.yml`)**, on push to `main` and on pull requests, with
`permissions: contents: read`, one job on `ubuntu-latest`:

1. `actions/checkout` with `fetch-depth: 0`, since the commit check reads history; then
   `astral-sh/setup-uv` with `enable-cache: true`. Each is pinned to the full commit SHA of a
   release, with the release in a comment, as setup-uv's own README does:
   `actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1` and
   `astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2`. setup-uv publishes no
   floating major tag, so `@v10` doesn't resolve, and a SHA, unlike a tag, can't be moved.
2. `uv sync --locked`, then one step each for `uv run --locked ruff format --check .`,
   `uv run --locked ruff check .`, `uv run --locked mypy` and `uv run --locked pytest`.
3. Commit rules: `uv run --quiet --script scripts/githooks/commit_msg.py --range "$RANGE"`. `RANGE`
   is `<base>..<head>` for a pull request, `<before>..<sha>` for a push, and `<sha>` alone when
   `before` is all zeros (a new branch). Pass the SHAs from the event through `env:` and build
   `RANGE` in the step's shell, never with `${{ }}` inside the script. After a force-push, `before`
   is missing from the clone, so `git rev-list` fails, and so does the step.

The hook tests set their own git identity, so CI needs none.
