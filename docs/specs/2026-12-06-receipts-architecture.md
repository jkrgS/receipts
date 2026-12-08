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
- It runs on macOS and Linux: the hook is a `/bin/sh` script, and the exam lock uses `fcntl`.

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
    path.py                Step, LearningPath, plan_path(); find_step() from S5b; describe_skill(), describe_step() from E5
    progress.py            Proof, StepState, ReceiptView, StepProgress, Progress, PathDiff, progress(), path_diff(), eta(), sessions(); describe_proof_counts() from E5
    replan.py              PlanInputs, plan_inputs(), describe_change() (planning spec §7)
    hits.py                Hit, StoredHit: what detectors find and what the store keeps; build_permalink(), number_lines() from S5b; parse_github_repo(), build_commit_link(), describe_lines() from E5; SHORT_SHA from S7
    receipts.py            ExamStatus, Receipt, view_receipts() (§5), from S5b
    exams.py               VerdictOutcome, CitedLine, VerdictView, ExamView: what the CLI shows of an exam, from S6; GradeMark, QuestionView, GradeView, DefenseView from E2; describe_outcome() from E5; describe_place() from S7
    demo.py                DemoFile, DemoStep: the demo's script (E3)
  catalog/                 packaged data to domain types, validated with Pydantic, cached with functools.cache
    loader.py              build_graph(), build_catalog(); cached load_graph(), load_catalog(); exports CatalogError
    _read.py               CatalogError, read_file(), find_skill(), require_unique(): the readers' shared helpers, private to the package
    _schema.py             the Pydantic models of the TOML files, private to the package
    _steps.py              build_steps(): the step files' rules, private to the package
    _version.py            hash_toml_files(): the catalog's version, private to the package
    demo.py                load_demo_script(): the demo's script (E3)
  evidence/                git to hits
    git.py                 GitRepo, Commit, FileChange, BlobReader, NotAGitRepoError; GitRepo.hooks_dir(), common_dir() from E1; require_git() from E3
    _diff.py               Commit, FileChange and the log's parser, private; git.py re-exports the two types
    _remote.py             keep_network_address(): a remote with no credentials and nothing local, private
    detectors/__init__.py  imports every detector module; re-exports the framework, run_file(), run_commit(), build_context()
    detectors/framework.py Match, FileContext, Detector, CommitDetector, REGISTRY, COMMIT_REGISTRY, detector(), commit_detector()
    detectors/syntax.py    the shared AST helpers: imports(), format_dotted(), list_decorators(), find_routes(); calls_method(), get_receiver(), match_imports() from S7
    detectors/scopes.py    from S7, the scope walkers that S5 kept in syntax.py: walk_scoped(), map_scopes(), walk_own_nodes(), walk_nodes()
    detectors/sqltext.py   find_sql_texts(); match_sql_calls(), match_sql_texts() from S7: SQL text in Python calls
    detectors/bindings.py  walk_bound(): the binding rule that SQL text and ai.llm_call share, from S7
    detectors/files.py     the path globs and the helpers for files that aren't Python
    detectors/run.py       run_file(), run_commit(), build_context(): substantive lines, overlap, excerpts
    detectors/<family>.py  the detector families of evidence §3: python, fastapi, rest, testing, sql, databases, infra, services, notes
                           and, from S7, commits, ai and data
    redact.py              redact()
    match.py               requirements_met(), pick_evidence()
  examiner/                the LLM (pydantic-ai)
    schema.py              Citation, Verdict, Excerpt, ExamContext, ExamOutcome, ExamRecord; Question, Grade, GradeContext, Defense from E2
    agents.py              model_settings(), build_examiner(); build_questioner(), build_grader() from E2
    prompts.py             EXAMINER_INSTRUCTIONS, render_exam_prompt(); QUESTIONER_INSTRUCTIONS, GRADER_INSTRUCTIONS, render_grade_prompt() from E2
    grounding.py           check_citations(), validate_verdict(); validate_question(), validate_grade() from E2; find_excerpt(), norm() from S7
    context.py             make_context(): the agents' deps from a step's template and its evidence
    failures.py            describe_failure(), log_failure(): the failure texts and the log; describe_offline() from E4
    guard.py               injection_suspected(), guard_verdict(); guard_grade() from E2
    limits.py              Ledger, read_ledger(), check_limits(), record_run(), describe_limits(): the breaker and the daily token budget (S9b)
    faults.py              build_fault_models(): FunctionModel fakes behind RECEIPTS_LLM_FAULT
    service.py             Answer, run_agent(), examine(); ask(), grade() from E2; build_configured_agent() from E4: never raise
  store/
    db.py                  connect(), MIGRATIONS, now()
    store.py               Store: one connection, one object per table (§5)
    profiles.py  overrides.py  repos.py  paths.py   from S4; hits.py  receipts.py from S5b
  service/                 use cases the CLI calls; the only layer that combines IO and domain
    session.py             Session, open_session(): what one command works with (§6)
    profiles.py  planning.py   from S4; scanning.py  verifying.py  progress.py  receipts.py from S5b
    examining.py  exam_records.py   from S6; exam_records.py gains E2's template question and views
    hooks.py  defending.py  demo.py  exporting.py   from S7 (E1, E2, E3, E5)
  cli/
    __init__.py            app = typer.Typer(...), the global options; registers every command
    context.py             Options, RepoOption and HERE from E1, command_session() (with `hook` from E1), handle_errors() from E3: settings, the session, and error handling
    profile.py             init and the `profile` sub-app
    gap.py  link.py  path.py   goals and gap; link; path
    progress.py            verify, next and status, from S5b
    receipts.py            receipt, claim and skip, from S5b
    exam.py                exam, from S6
    hook.py  defend.py  demo.py  export.py   from S7 (E1, E2, E3, E5)
    render/                the Rich consoles, tables and panels: all output, no decisions (S4 turns
                           the S1 module render.py into this package)
      __init__.py          console, err_console (stderr), make_table(), print_error(), print_version(); pluralize() from S5b; print_hook_error() from S7 (E1)
      profiles.py  plans.py   from S4; progress.py  receipts.py from S5b; exams.py  hits.py (a hit's lines, shared) from S6; hooks.py  defenses.py  demo.py  exports.py from S7
  data/
    skills.json            byte-identical to /skills.json (a test enforces it)
    catalog/edges.toml  roles.toml  transfer.toml  steps/<skill-slug>.toml
    demo/                  Maya's scripted commits (E3)
tests/                     mirrors src/receipts/; conftest.py holds the shared fixtures
evals/                     examiner eval cases (E4), opt-in: cases/*.toml, cases.py, examiner.py
scripts/githooks/          commit_msg.py, pre_push.py: the logic behind .githooks/ (standard library only)
scripts/agent_logs/        export.py, lists.py, curate.py, scrub.py, render.py, __main__.py: the sessions as curated, scrubbed transcripts (§10)
agent-logs/                the transcripts, their sessions.md index and a README.md written by hand (S8)
scripts/guards.py          the check skill's guards, which CI runs on every push (§9, S9)
.githooks/                 commit-msg, pre-push: two-line shims that run scripts/githooks (§9)
.github/workflows/ci.yml   the gates, the commit rules and the guards on every push and pull request (§9)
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
  `@dataclass(frozen=True, slots=True)` for domain values. A Typer option alias is the one plain
  `Annotated` assignment, because Typer can't read an option through a `type` alias (§6).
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
  the hint and exits 1. Tracebacks are shown only with `--debug`: two places catch blindly, each at
  its boundary. `examiner/service.py` turns any failure into a failure text, with
  `# noqa: BLE001`. `command_session` (`cli/context.py`, §6) prints an error and a hint, not a
  traceback, for any other unexpected error; it re-raises under `--debug`, so ruff doesn't flag it,
  and it carries no `noqa`, which RUF100 would reject as unused.
- No `print` outside `cli/render`. Library code returns data.
- Messages and output show a path inside the home directory as `~/…`, so no screen, log or video
  shows a user name. `errors.format_path(path)` does it for a path, and `errors.mask_home(text)`
  for text that may hold one, such as git's stderr or a logged error: it replaces every
  `str(Path.home())` in the text with `~`.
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
    llm_daily_tokens: int = DEFAULT_LLM_DAILY_TOKENS   # RECEIPTS_LLM_DAILY_TOKENS, 300_000 (S9b, examiner §5a)

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> Self: ...
    @property
    def db_path(self) -> Path: ...         # home / "receipts.db"
    @property
    def log_path(self) -> Path: ...        # home / "logs" / "receipts.log"
    def llm_available(self, env: Mapping[str, str] = os.environ) -> bool: ...
    def find_missing_key(self, env: Mapping[str, str] = os.environ) -> str | None: ...   # from S6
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
| `RECEIPTS_LLM_DAILY_TOKENS` | `300000` | a whole number above 0, as `int()` reads it | "RECEIPTS_LLM_DAILY_TOKENS must be a whole number above 0, not '<value>'" |

- Values are stripped. A blank value counts as unset, except for `RECEIPTS_FALLBACK_MODEL`.
- Each error is a `ReceiptsError` with the hint "Unset it to use the default." The model errors
  don't echo the value, in case a key was pasted into the wrong variable.
- `from_env` does no IO: it creates no directory and reads no other variable.

Until S6, `llm_available()` is true when a fault is set, and otherwise checks that the provider's
key variable is non-empty: `{"anthropic": "ANTHROPIC_API_KEY", "openai": "OPENAI_API_KEY"}`, keyed
by the prefix of `model`. An unknown prefix counts as available, and pydantic-ai reports the
problem. From S6, `find_missing_key()` names the variable an exam needs and lacks,
`primary_down`'s real fallback included, and `llm_available()` is `find_missing_key() is None`
(examiner spec §5). receipts never reads a key's value beyond that check, never stores it, and
never logs it.

## 5. Storage (`store/`)

`db.connect(path)` creates the parent directory, opens `sqlite3.connect(path)`, sets
`row_factory = sqlite3.Row`, runs `PRAGMA foreign_keys = ON`, and applies pending migrations.
`MIGRATIONS: tuple[str, ...]` holds ordered SQL scripts. Script `i` runs as
`BEGIN; <script>; PRAGMA user_version = i+1; COMMIT;` through `executescript`, but only when
`PRAGMA user_version` ≤ i. Units of work use `with conn:`. `db.now()` returns the current UTC time
as ISO 8601 text to the second, for the timestamp columns.

Schema v1 (all timestamps are ISO 8601 UTC text). Its tables, columns and constraints bind; its
layout and comments don't, so `db.py` may wrap it differently and leave the comments here:

```sql
CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);            -- active_profile
CREATE TABLE profiles (
  id INTEGER PRIMARY KEY, handle TEXT NOT NULL UNIQUE,
  experience_years REAL NOT NULL DEFAULT 0, daily_minutes INTEGER NOT NULL DEFAULT 30 CHECK (daily_minutes > 0),
  goal_key TEXT,                                            -- what Catalog.goal resolves (planning spec §3)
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
  inputs TEXT NOT NULL,                                     -- PlanInputs.to_json() (planning spec §7)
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

From S11d, `SCHEMA_V2` adds one table, and `MIGRATIONS = (SCHEMA_V1, SCHEMA_V2)`, so a database
made earlier gains it the first time a command opens it (planning §3a):

```sql
CREATE TABLE own_goals (
  profile_id INTEGER NOT NULL REFERENCES profiles(id) ON DELETE CASCADE, key TEXT NOT NULL,
  title TEXT NOT NULL, targets TEXT NOT NULL,           -- JSON list of [skill_id, level], in order
  created_at TEXT NOT NULL, PRIMARY KEY (profile_id, key));
```

Step titles and texts are not stored: they come from the catalog through `step_key`
(`"<skill-slug>:<level>:<template-key>"`). The key is stable across path revisions, and that is what
lets receipts carry over. A skipped step is a receipt row with `proof='claimed'` and a
`skipped_reason`.

`Store` owns one connection and groups the typed reads and writes by table: one small class per
module, each given the connection, so no module passes 200 lines. Methods start with a verb. S4
builds the schema and the four classes below; S5b adds `hits` and `receipts` ("S5b's store").

```python
class Store:                                     # store/store.py
    profiles: Profiles; overrides: Overrides; repos: Repos; paths: Paths
    @classmethod
    def open(cls, path: Path) -> Self            # db.connect(path), then one object per table
    def close(self) -> None                      # Store is also a context manager that closes

class Profiles:                                  # store/profiles.py
    def create(self, handle: str, experience_years: float, daily_minutes: int,
               goal_key: str | None) -> StoredProfile
    def get(self, handle: str) -> StoredProfile | None
    def list_all(self) -> list[StoredProfile]    # by handle
    def get_active_handle(self) -> str | None    # the `active_profile` setting
    def set_active(self, handle: str) -> None
    def update(self, profile_id: int, *, experience_years: float | None = None,
               daily_minutes: int | None = None, goal_key: str | None = None) -> None
    def set_skill(self, profile_id: int, skill_id: int, level: int, years: float) -> None
    def remove_skill(self, profile_id: int, skill_id: int) -> bool

class Overrides:                                 # store/overrides.py
    def get(self, profile_id: int) -> GapOverrides
    def set(self, profile_id: int, skill_id: int, action: Literal["add", "remove"],
            level: int | None) -> None
    def clear(self, profile_id: int) -> None

class Repos:                                     # store/repos.py
    def link(self, profile_id: int, root: Path, baseline: str | None, remote: str | None) -> RepoLink
    def list_for(self, profile_id: int) -> list[RepoLink]   # by root, as an expanded Path
    def set_cursor(self, repo_id: int, sha: str) -> None

class Paths:                                     # store/paths.py
    def save(self, profile_id: int, path: LearningPath, inputs: PlanInputs, reason: str) -> StoredPath
    def get_current(self, profile_id: int) -> StoredPath | None   # the highest revision
    def get_revision(self, profile_id: int, revision: int) -> StoredPath | None

class OwnGoals:                                  # store/own_goals.py, from S11d; Store.own_goals
    def save(self, profile_id: int, goal: Goal) -> None        # insert or replace; sets created_at
    def get(self, profile_id: int, key: str) -> Goal | None    # kind PROJECT, targets in order
```

The records are frozen, slotted dataclasses. `RepoLink` lives in `domain/profile.py`, because the
CLI shows it and may not import the store (§2); the others live in their class's module:

```python
class StoredProfile:  id: int; handle: str; experience_years: float; daily_minutes: int
                      skills: Mapping[int, SkillLevel]; goal_key: str | None    # skills by skill id
class RepoLink:       id: int; profile_id: int; root: Path; baseline_sha: str | None
                      cursor_sha: str | None; remote_url: str | None
class StoredStep:     key: str; skill_id: int; level: int; minutes: int; depends_on: tuple[str, ...]
class StoredPath:     revision: int; fingerprint: str; reason: str; created_at: datetime
                      inputs: PlanInputs; steps: tuple[StoredStep, ...]          # by position
```

- **Goals.** A profile stores only its goal's key, which identifies the goal: a role or project key,
  or `stack:<slug>`. The store can't rebuild a `Goal`, whose targets come from the catalog, so
  `service/profiles.py` turns a `StoredProfile` into a domain `Profile` with
  `catalog.goal(goal_key, graph)`. Profiles keep goal keys, so a released key never changes. From
  S11d a key can also be an own goal's, whose title and targets `own_goals` keeps, since no catalog
  can rebuild them (planning §3a).
- **Updates.** `Profiles.update` changes only the fields it is given, and sets `updated_at`: `None`
  means unchanged, and no command clears a goal. `set_skill` and `Overrides.set` insert or replace.
  `Overrides.set` keeps `level` only for `"add"`. `remove_skill` returns `False` when the profile
  didn't have the skill.
- **Repos.** `Repos.link` stores `format_path(root)`, and reading a row expands it with
  `Path.expanduser()`, so the database holds no home path (conventions, "Privacy"). The remote is
  stored as `GitRepo.remote_url()` returns it, with no credentials and no local path (evidence §1).
- **Paths.** `Paths.save` numbers the revision one above the profile's highest (1 for the first),
  stores `inputs.to_json()` and `inputs.fingerprint()`, and writes the steps with positions from 1,
  all in one transaction.
- **Errors.** The store raises nothing of its own: a broken constraint is a bug in the caller, so
  `sqlite3.IntegrityError` propagates. The services check what the user can get wrong, such as a
  handle that is taken, before they write.

`StoredHit` (a `Hit` plus `id` and `repo_id`) lives in `domain/hits.py`, because
`evidence/match.py` reads it too (§2).

**S5b's store.** S5b adds two classes, and `Store` gains `hits: Hits` and `receipts: Receipts`:

```python
class Hits:                                      # store/hits.py
    def save(self, repo_id: int, hits: Iterable[Hit]) -> int     # INSERT OR IGNORE; the rows added
    def list_for(self, profile_id: int, detectors: Collection[str]) -> list[StoredHit]   # by id

def read_hit(row: sqlite3.Row) -> StoredHit                      # store/hits.py; receipts.py too

class Receipts:                                  # store/receipts.py
    def list_for(self, profile_id: int) -> dict[str, Receipt]    # by step key
    def save(self, receipt: Receipt, hit_ids: Sequence[int] | None = None) -> Receipt
    def list_hits(self, receipt_id: int) -> list[StoredHit]       # the linked hits, by id
```

`Receipt` and `ExamStatus` live in `domain/receipts.py`, because the CLI shows receipts (§2):

```python
class ExamStatus(StrEnum): NONE, PENDING, DONE    # auto(): "none", "pending", "done"

@dataclass(frozen=True, slots=True)
class Receipt:
    id: int | None; profile_id: int; step_key: str; skill_id: int; level: int; proof: Proof
    repo_id: int | None; commit_sha: str | None; exam_status: ExamStatus; exam_note: str | None
    skipped_reason: str | None; verdict_json: str | None = None; defense_json: str | None = None
    created_at: datetime | None = None; updated_at: datetime | None = None

def view_receipts(receipts: Mapping[str, Receipt]) -> dict[str, ReceiptView]
```

`view_receipts` keeps each key, and maps each receipt to
`ReceiptView(proof, exam_status is PENDING, skipped_reason, exam_note)` (planning §6).

- `Hits.save` stores `added` as a JSON list in `added_lines`, and `committed_at` as ISO 8601 text.
  `list_for` reads the hits, from every repository the profile links, whose detector is in
  `detectors`. `read_hit` turns a `hits` row back into a `StoredHit`, for both classes.
- `Receipts.save` ignores the receipt's own `id`, `created_at` and `updated_at`. It inserts a
  receipt whose `(profile_id, step_key)` is new, and otherwise updates every column of that row but
  its `id`, `profile_id`, `step_key` and `created_at`. It sets `updated_at`, and `created_at` on
  insert, with `db.now()`. With `hit_ids`, its links become exactly those, so saving a claim with
  `()` removes the links an earlier receipt had; `None` keeps the links the row has, none for a new
  one. It returns the receipt as stored, with its `id` and times, all in one transaction.
- `Profiles` gains `get_last_eta(profile_id) -> date | None` and
  `set_last_eta(profile_id, eta: date | None) -> None`. They keep the ETA that `status` last showed
  in `settings`, under `f"eta:{profile_id}"`, as an ISO date; `None` deletes the key.

## 6. CLI surface (`cli/`)

Global options: `--profile/-p HANDLE` (default: the active profile), `--home PATH` (overrides
`RECEIPTS_HOME`), `--debug` and `--version`. The callback keeps the first three in `ctx.obj` as
`Options(handle: str | None, home: Path | None, debug: bool)`, a frozen dataclass in
`cli/context.py`. `app` is built with `pretty_exceptions_show_locals=False`, so a traceback never
prints local values. Each command module defines plain functions, or a sub-app (`profile` in
`profile.py`, and from E1 `hook` in `hook.py`), and `cli/__init__.py` registers them, so no module
imports `app`. `verify`, `hook install` and `hook uninstall` share one `--repo` option, defined once
in `cli/context.py` as a plain `RepoOption = Annotated[...]` assignment: Typer finds an option's
settings through `get_origin`, which can't see through a `type` statement, so a `type` alias would
drop `exists`, `file_okay` and the help. Its default, the current folder, is `HERE = Path()` beside
it. Typer checks the numbers: a LEVEL is 1 to 5, `--years` is 0 or more, and daily minutes are 1 to
1440; anything else is a usage error.

| Command | Does |
|---|---|
| `receipts init [--handle H] [--goal G] [--daily-minutes N] [--years N]` | Creates a profile, makes it active, and links the current repo if it is a git repo (baseline = HEAD). Typer prompts for the handle when it is missing; the goal is optional, the daily minutes default to 30 (1 to 1440) and the years to 0. |
| `receipts profile show \| list \| use H` | Show, list, or switch profiles. |
| `receipts profile skill set SKILL LEVEL [--years N]` / `skill rm SKILL` | Edit skills. SKILL resolves by name, slug, id or alias, with suggestions on a miss. `--years` defaults to 0. |
| `receipts profile goal set GOAL` / `profile daily N` | Set the goal (role or project key, `stack:<skill>`, or a skill name) or the daily minutes. |
| `receipts profile goal describe TEXT` | From S11d: set a goal in your own words. The examiner reads it onto the graph's skills, or the skills the words name stand in when it can't (planning §3a). |
| `receipts goals` | List goal templates. |
| `receipts link [PATH] [--all-history]` | Link a practice repo. PATH defaults to the current folder and must be an existing folder (`typer.Argument(exists=True, file_okay=False)`). `--all-history` sets no baseline, so old commits count. |
| `receipts gap [--add SKILL[:LEVEL]]... [--remove SKILL]... [--reset]` | Show the gap. The flags persist overrides first. LEVEL defaults to one above the profile's level for that skill, at most 5. |
| `receipts path [--replan]` | Show the current path. A replan happens automatically when the inputs change (planning spec §7); `--replan` forces one. A new revision prints its diff. |
| `receipts verify [--repo PATH] [--hook] [--no-exam]` | Scan new commits, issue receipts, examine them (per `exam_mode`), and print the report. PATH, an existing folder, defaults to the current one and selects the linked repository around it (evidence §6). `--no-exam` (S6) skips the exam this time and leaves it pending. `--hook` (S7) means terse output, background exams and always exit 0. |
| `receipts next` | The next step: task, proof needed, sessions, and from S6 the last micro-task if any. |
| `receipts status` | Progress by proof level, proven level per skill, ETA, and pending exams. |
| `receipts receipt STEP` | One receipt: hits with excerpts, a permalink if the remote is GitHub, and from S6 and S7 the verdict and defense. |
| `receipts claim STEP` / `skip STEP --reason TEXT` | Mark a step done without evidence. |
| `receipts exam [STEP] [--pending] [--quiet]` | Examine one receipt, or all pending ones, and from E2 grade the pending defenses. `--quiet` prints nothing (the hook's background run). |
| `receipts defend STEP` | Explain-back (E2). |
| `receipts hook install [--repo PATH] [--force] \| uninstall [--repo PATH]` | Post-commit hook (E1, evidence §7). |
| `receipts demo [--dir D] [--pause] [--no-llm]` | Sandbox demo (E3). |
| `receipts export [--out FILE]` | Proof portfolio (E5). |

STEP is a 1-based position in the current path, a step key, or a unique prefix of one (planning
§5, "Finding a step"). Exit codes: 0 for success, 1 for `ReceiptsError`, 2 for usage errors (from
Typer). `verify --hook` always exits 0, so it never blocks a commit.

**Sessions and errors.** Every command body runs inside `with command_session(ctx) as session:`
(`cli/context.py`). It reads `Settings.from_env()`, passing `--home`, when given, as
`RECEIPTS_HOME`, so it is expanded and resolved the same way. Then it opens
`open_session(settings, date.today())`. An error from reading the settings, opening the session or
running the block is handled the same way:

- A `ReceiptsError` is printed by `render.print_error`, and the command exits with code 1.
- Typer's own exceptions (`typer.Exit`, `typer.Abort` and `typer.TyperException`) pass through.
- Any other `Exception` prints the message `f"unexpected failure ({type(error).__name__})."` and the
  hint `"Run the command again with --debug to see the traceback."`, and exits with code 1. This is
  the CLI's one blind catch (§3), because a traceback would show home paths.
- Under `--debug`, every exception propagates, so its traceback shows.

The CLI renders domain types with `session.graph` and `session.catalog`, and it never calls the
store itself.

```python
@dataclass(frozen=True, slots=True)
class Session:                                   # service/session.py
    store: Store; graph: SkillGraph; catalog: Catalog; settings: Settings; today: date

@contextmanager
def open_session(settings: Settings, today: date) -> Iterator[Session]
    # Store.open(settings.db_path), with load_graph() and load_catalog(); closes the store
```

**The services behind S4's commands** (`service/profiles.py`; `change_gap` is in
`service/planning.py`, beside `refresh_path`, planning spec §7):

```python
def create_profile(session: Session, handle: str, *, years: float, daily_minutes: int,
                   goal_text: str | None, here: Path) -> tuple[Profile, RepoLink | None]
def load_profile(session: Session, handle: str | None) -> Profile          # None: the active one
def list_profiles(session: Session) -> tuple[list[Profile], str | None]    # by handle; the active one
def list_repos(session: Session, profile: Profile) -> list[RepoLink]       # by root
def use_profile(session: Session, handle: str) -> None
def set_skill(session: Session, profile: Profile, skill_text: str, level: int, years: float) -> Skill
def remove_skill(session: Session, profile: Profile, skill_text: str) -> Skill
def set_goal(session: Session, profile: Profile, goal_text: str) -> Goal
def set_daily_minutes(session: Session, profile: Profile, minutes: int) -> None
def link_repo(session: Session, profile: Profile, start: Path, *, all_history: bool) -> RepoLink
def change_gap(session: Session, profile: Profile, *, add: Sequence[str] = (),
               remove: Sequence[str] = (), reset: bool = False) -> Gap
```

- **Order.** Each service resolves and checks every input, and discovers any repository, before its
  first write, so a command that fails changes nothing. From S5b, one write may come before a
  check: the revision that `refresh_path` saves (planning §7), because `find_step` looks the step
  up in the path it returns. Inputs that need no path, such as `skip`'s reason, are checked first.
- **Handles** match `^[a-z0-9][a-z0-9_-]{0,31}$`, or raise the first error below. A taken handle
  raises the second:

  ```python
  ReceiptsError("A handle is 1 to 32 lowercase letters, digits, - or _, and starts with a letter or digit.")
  ReceiptsError(f"A profile named '{handle}' already exists.", f"Run receipts profile use {handle}.")
  ```

- `create_profile` makes the new profile active, and links the repository around `here` when there
  is one, with HEAD as the baseline. Outside a repository (`NotAGitRepoError`) it links nothing and
  says nothing; any other error, such as a missing git, propagates before anything is written.
- `load_profile` with no handle and no active profile raises
  `ReceiptsError("No profile yet.", "Run receipts init.")`. An unknown handle, there or in
  `use_profile`, raises
  `ReceiptsError(f"No profile named '{handle}'.", "Run receipts profile list.")`. The goal comes
  back through `catalog.goal(goal_key, graph)`.
- `remove_skill` of a skill the profile lacks raises
  `ReceiptsError(f"{handle} has no {skill.name} skill.")`.
- `link_repo` uses `GitRepo.discover(start)`, with no baseline under `all_history` and HEAD
  otherwise. A repository the profile already links raises
  `ReceiptsError(f"{format_path(root)} is already linked.")`.
- `change_gap` and `refresh_path` need a goal, and without one raise the error of planning §7.
- `change_gap` clears the overrides first under `reset`, then saves the removals, then the
  additions, and returns the gap computed with the stored overrides. In `--add SKILL[:LEVEL]`, when
  the text after the last `:` is all digits (`isdecimal()`), it is the level, which must be 1 to 5
  or raise `ReceiptsError(f"A level is 1 to 5, not {level}.")`; otherwise the whole text is the
  skill. The level defaults to one above the profile's level for that skill, at most 5. A skill
  both added and removed in one call raises
  `ReceiptsError(f"{name} can't be both added and removed.")`.
- `format_path(path)` (`errors.py`) returns `str(path)`, or, for a path inside `Path.home()`, `~`
  and the rest: `~/code/practice`, or `~` for the home directory itself.

**What S4's commands print** (`cli/render/profiles.py` and `plans.py`). Styling is free; the
words are fixed. Every `{root}` is `format_path(root)`.

- Errors go to stderr: `Error: {message}`, then the hint on its own line.
- `init`: `Created profile {handle} and made it active.` After a link:
  `Linked {root} from {sha[:7]}.`, or `Linked {root}; every commit counts.` without a baseline.
  Then `Next: receipts profile skill set SKILL LEVEL for each skill you have, then receipts gap.`
- `profile show`: the heading `{handle} · {years:g} years · {daily} min a day · goal: {title}`,
  which ends `· no goal yet` instead without a goal; a table Skill | Level | Years in casefolded
  name order, with levels shown as `2 Working`, which is only its header when there are no skills;
  and `Linked: {root}` for each repository.
- `profile list`: a table Handle | Goal | Skills. The Handle cell reads `* maya` for the active
  profile and `  sam`, with two spaces, for the others. Goal is the goal's title or `none`, and
  Skills counts the profile's skills.
- `profile use`: `Active profile: {handle}.` `profile skill set`:
  `{skill} set to level {level} ({LEVEL_NAMES[level]}).` `skill rm`:
  `Removed {skill} from {handle}'s skills.` `profile goal set`: `Goal set to {title}.`
  `profile daily`: `Daily budget set to {minutes} minutes.` `link`: the line `init` prints.
- `profile goal describe` (from S11d): a first line, then a table Skill | Target | Why with one row
  per target in order and Target shown as `2 Working`, then `Next: receipts gap.` With a reading,
  the first line names the model, with `, after {models} failed` before the colon when
  `failed_models` isn't empty, joined by `, `, and Why is the examiner's sentence. Without one, the
  first line gives the failure, and Why reads `named in your goal`:

  ```text
  Goal set to "a Slack bot that summarizes threads", read by claude-sonnet-5-5:
  Goal set to "a FastAPI service with Redis" from the skills it names, because the examiner couldn't read it (examiner offline: ANTHROPIC_API_KEY is not set).
  ```
- `goals`: a table Key | Kind | Title | Targets, with the targets as `Python 3, FastAPI 3, …` in the
  template's order. From S11d the line
  `Or describe your own: receipts profile goal describe "a FastAPI service with Redis".` follows the
  table.
- `gap`: the heading `Gap for {handle} → {goal title}`, then a table Skill | Now | Target | Why |
  Transfer in the gap's order. Now and Target are the levels as numbers, with 0 for a skill the
  profile lacks. Why is `goal` or `added` for those reasons, and for a prerequisite
  `needed by {names}`, its `required_by` joined by `, `. Transfer is
  `{from skill} L{level} −{round(discount * 100)}%`, or empty. A gap with no items prints
  `Nothing to learn: {handle} already covers {goal title}.` instead of the table. Below come each
  transfer's note as `{from} → {to}: {note}`, then `Covered: {names}` and `Removed: {names}` when
  they aren't empty, then each warning. Names are joined by `, ` in the gap's order.
- `path`: when the view has a diff, first the revision panel. It has no title, because Rich cuts a
  title to the width, and its lines are `Revision {n}: {reason}`,
  `{added} added · {removed} removed · {kept} kept · {carried} carried over`, each added step as
  `+ {title} ({skill} {level})`, and each removed one as `- {key}`. Then the heading
  `Path for {handle} → {goal title} · revision {n}` and a table # | Step | Skill | Minutes | Proof |
  State. Step is the title and Skill reads `Python 1`. Minutes gets ` (−29%)` after a transfer.
  Proof lists the requirements as `python.typed_functions ×3`, joined by `, `, with `×n` only
  above 1. State is `next`, `done`, `skipped` or empty. Then
  `{remaining} of {total} minutes to go · {sessions} sessions at {daily} min a day · ETA {date}`,
  where `{sessions}` is the view's `sessions` and the date reads `2027-01-14`; or `Done.` when
  nothing remains. Last, when a step is NEXT, `Next: {title}. {task}`.

**S4's flow test** runs with a temporary folder, not a repository, as its working directory. Each
command gets `--home <folder>` before the command name, where Typer reads global options. The test
removes every inherited `GIT_*` variable, as `git_repo` does, and sets `GIT_CEILING_DIRECTORIES`
to the folder's parent, so git never finds a repository above it. It fixes today at 2026-12-07 by
replacing `date` in `receipts.cli.context` with a subclass whose `today()` returns that day. The
commands:
`init --handle maya --goal python-backend --daily-minutes 20 --years 5`, then
`profile skill set` for each of Maya's ten skills (planning spec §4), then
`gap --add Kubernetes --remove "GitHub Actions"`, `path`, `profile goal set ai-engineer-python`,
`path` and `path` again. The expected numbers, computed like the golden paths of planning §5:

- The gap lists Kubernetes as `added`, `Covered: Git, SQL` and `Removed: GitHub Actions`.
- The first `path` shows revision 1 with no panel: 17 steps and
  `744 of 744 minutes to go · 38 sessions at 20 min a day · ETA 2027-01-14`.
- The second shows the panel `Revision 2: goal changed to AI engineer (Python)` with
  `10 added · 11 removed · 6 kept · 0 carried over`, then 16 steps and
  `973 of 973 minutes to go · 49 sessions at 20 min a day · ETA 2027-01-25`. The overrides stay:
  Kubernetes is still added, and removing GitHub Actions changes nothing for this goal.
- The third shows revision 2 again, with no panel.

**The services behind S5b's commands.** `verify` and `find_repo` are evidence §6's. The others:

```python
@dataclass(frozen=True, slots=True)
class StatusView:                                # service/progress.py
    view: PathView; eta_change: int | None       # days later (+) or earlier (-) than last time
    examiner: str | None = None                  # from S9b: what holds the examiner back (examiner §5a)

def show_status(session: Session, profile: Profile) -> StatusView
def describe_proof(step: Step) -> tuple[str, ...]
def describe_detector(detector_id: str) -> str   # from E5, which shares it

@dataclass(frozen=True, slots=True)
class StepChange:                                # service/receipts.py
    view: PathView; step: Step; receipt: Receipt  # the receipt as saved

@dataclass(frozen=True, slots=True)
class ReceiptDetail:                             # service/receipts.py
    view: PathView; step: Step; receipt: Receipt; hits: tuple[StoredHit, ...]
    permalinks: tuple[str | None, ...]           # one per hit
    verdict: VerdictView | None = None           # from S6 (examiner spec §5)

class NoReceiptError(ReceiptsError): ...         # service/receipts.py; each takes the step's title
class RejectedStepError(ReceiptsError): ...

def claim_step(session: Session, profile: Profile, step_text: str) -> StepChange
def skip_step(session: Session, profile: Profile, step_text: str, reason: str) -> StepChange
def show_receipt(session: Session, profile: Profile, step_text: str) -> ReceiptDetail
```

- `show_status` refreshes the path (planning §7), compares its ETA with `get_last_eta`, and then
  stores the new one with `set_last_eta`, `None` included when nothing remains. `eta_change` is
  the new ETA minus the old one in days, or `None` when either is missing.
- `describe_proof` reads each requirement as `describe_detector` reads its detector: its
  `description` from `REGISTRY` (from S7, also `COMMIT_REGISTRY`), or its id when no registry has it
  yet (S7's detectors). Then come ` ×{min_hits}` when that is above 1, and ` ({symbol})` when the
  requirement has a symbol. The export (E5) shares `describe_detector`.
- Each `step_text` goes through `find_step` (planning §5) on the path that `refresh_path` returns,
  and `view` is that view, from before the change. Below, `{title}` is the step's title and
  `{proof}` its receipt's proof.
- `claim_step` saves a receipt with `proof=CLAIMED`, `exam_status=NONE`, no repo, commit, note or
  skip, and `hit_ids=()`. A step with no receipt, or with a skipped claim, can be claimed.
  Otherwise:
  - a claimed one raises `ReceiptsError(f"{title} is already claimed.")`;
  - a rejected one, skipped or not, raises `RejectedStepError(title)`, a `ReceiptsError` with
    the message `f"{title} was rejected."` and the hint
    `"Commit code that shows the skill, then run receipts verify."`, because only new code answers
    a rejection (evidence §6);
  - a higher proof raises `ReceiptsError(f"{title} already has a receipt: {proof}.")`.
- `skip_step` strips the reason before anything else: a blank one raises
  `ReceiptsError("A skip needs a reason.", "Pass --reason TEXT.")`. A step with no receipt, or a
  claimed one, gets the receipt a claim saves, with the reason as `skipped_reason`. A rejected or a
  skipped receipt keeps everything else, its proof, note and links included, and takes the reason,
  so rejected code can never earn the step later (`hit_ids=None`). A higher proof raises
  `ReceiptsError(f"{title} already has a receipt: {proof}.")`, with the hint
  `"A step with evidence counts as done; there is nothing to skip."`.
- `show_receipt` raises `NoReceiptError(title)` for a step without one: a `ReceiptsError` with
  the message `f"{title} has no receipt yet."` and the hint
  `"Commit the code, then run receipts verify."`. `hits` are the receipt's linked hits, and
  `permalinks` holds, for each, `build_permalink` (evidence §6) with the remote of its repository.

**What S5b's commands print.** `cli/render/progress.py` prints `verify`, `next` and `status`, and
`cli/render/receipts.py` prints `receipt`, `claim` and `skip`. The words are fixed, as for S4, and
the render reads counts and positions off the views, as S4's does.

- `cli/render/plans.py` makes three of `path`'s parts public, and `path` prints through them too:
  `print_revision_panel(view, graph)`, `print_progress_line(view, profile)` and
  `print_next_line(view)`.
- `pluralize(n, word)`, in `cli/render/__init__.py`, gives `1 commit` or `2 commits`: the number,
  the word, and an `s` when the number isn't 1. From S5b, the progress line counts its sessions
  with it.
- When the view has a diff, each of the six commands prints the revision panel: `verify` after its
  scan line and warnings, the other five first (planning §7).
- `{lines}` below is `{line_start}-{line_end}`, or `{line_start}` alone for a hit of one line.

- `verify`: `No commits yet in {root}.` when the repository has none. Otherwise
  `Scanned {pluralize(n, "commit")} in {root}: {pluralize(k, "new hit")}.`, then each warning on
  its own line, then the panel. Then, for each issued receipt,
  `Receipt: {title} ({skill} {level}) · evidenced · {sha[:7]}`, followed by each of its hits as
  `  {path}:{lines} · {detector}`. Last come the progress line and the `Next:` line.
- `next`: with a NEXT step, five lines: `Next: {title} ({skill} {level}) · step {n} of {total}`,
  where `n` is the step's position in the path; the objective; `Task: {task}`;
  `Proof needed: {describe_proof, joined by "; "}`; and
  `About {minutes} minutes: {pluralize(sessions(minutes, daily), "session")} at {daily} min a day.`
  Without one: `Nothing left: every step is done or skipped.`
- `status`: `Status for {handle} → {goal title} · revision {n}`; then
  `Proof: claimed {a} · evidenced {b} · examined {c} · defended {d} · rejected {e}`;
  `Skipped: {s}` when steps are skipped; `Proven: {name} {level}, …` in `proven_levels` order, or
  `Proven: none yet`; the progress line that `path` prints; and, when `eta_change` isn't `None`,
  `ETA {pluralize(d, "day")} later than at the last check.`, `… earlier than …` for a negative
  change, with `d` its size, or `ETA unchanged since the last check.` Then `Pending exams: {k}`
  when `k`, the path's steps with `exam_pending`, is above 0. Last, from S9b, when `examiner`
  isn't `None`, its text as a sentence, with a capital first letter and a full stop, such as
  `Examiner paused until 22:15 after 3 failed calls in a row.`: `show_status` fills it from
  `describe_limits(session.settings)`.
- `receipt STEP`: `{title} ({skill} {level}) · {proof}`, then ` · {sha[:7]}` when the receipt has
  a commit. Then `Skipped: {reason}` for a skip, then, when the exam status isn't `none`,
  `Exam: {status}`, plus `: {note}` when there is a note. Then, for each hit, a blank line,
  `{path}:{lines} · {detector}`, its permalink on its own line when there is one, and its excerpt
  as `number_lines` numbers it (evidence §6), the way the examiner reads it.
- `claim STEP`:

  ```text
  Claimed {title}. It counts as done; commit the code and run receipts verify to back it with evidence.
  ```

- `skip STEP --reason TEXT`: `Skipped {title}: {reason}`, with the reason as saved. `--reason` is a
  required `typer.Option`, so leaving it out is a usage error (exit 2).

**S5b's flow test** (`tests/cli/test_flow_receipts.py`) runs in `git_repo_in_cwd`, with `--home` in
another folder of `tmp_path` and today fixed at 2026-12-07, as S4's does. It removes every
inherited `RECEIPTS_*` variable, so `exam_mode` is `inline`. `{root}` is `format_path` of the root
that `discover` finds. Output is compared squashed, as in S4's flow test, except where step 6 says.
`init --handle maya --goal python-backend --daily-minutes 20 --years 5` links the empty repository
with no baseline, and `profile skill set` gives Maya her ten skills. Then:

1. Commit `app/util.py`, holding exactly the three functions below, and run `verify`. It prints
   `Scanned 1 commit in {root}: 3 new hits.`, then
   `Receipt: Typed functions and modules (Python 1) · evidenced · {sha[:7]}` with three
   `python.typed_functions` hits, then
   `692 of 724 minutes to go · 35 sessions at 20 min a day · ETA 2027-01-11`. `next` prints
   `Next: First endpoints (FastAPI 1) · step 2 of 17`.
2. Commit `app/main.py`, holding exactly the app below, and run `verify`. It prints
   `Scanned 1 commit in {root}: 5 new hits.` (one `fastapi.app`, two `fastapi.route` and two
   `python.typed_functions`), then `Receipt: First endpoints (FastAPI 1) · evidenced · {sha[:7]}`.
   `next` prints `Next: Resource routes with the right verbs (REST API 1) · step 3 of 17`.
3. `status` prints `Proof: claimed 0 · evidenced 2 · examined 0 · defended 0 · rejected 0`,
   `Proven: Python 1, FastAPI 1`,
   `665 of 724 minutes to go · 34 sessions at 20 min a day · ETA 2027-01-10` and
   `Pending exams: 2`, with no ETA line.
4. `claim 4` prints `Claimed Your first pytest tests. …`, and
   `skip postgresql:1 --reason "I run Postgres at work."` prints
   `Skipped Run Postgres and connect: I run Postgres at work.`
5. `status` prints `Proof: claimed 1 · evidenced 2 · …`, `Skipped: 1`,
   `619 of 724 minutes to go · 31 sessions at 20 min a day · ETA 2027-01-07`,
   `ETA 3 days earlier than at the last check.` and `Pending exams: 2`.
6. `receipt 1` prints `Typed functions and modules (Python 1) · evidenced · {sha[:7]}` and
   `Exam: pending`, then the three hits, each line of their excerpts marked `+`. The first reads as
   below, compared line by line in `Text.from_ansi(result.stdout).plain`, without squashing:

   ```text
   app/util.py:1-2 · python.typed_functions
      1 + | def add(a: int, b: int) -> int:
      2 + |     return a + b
   ```

7. `path` shows rows 1, 2 and 4 as `done`, row 3 as `next` and row 5 as `skipped`, and no other row
   has a state.

```python
# app/util.py
def add(a: int, b: int) -> int:
    return a + b


def greet(name: str) -> str:
    return f"Hello, {name}!"


def is_even(number: int) -> bool:
    return number % 2 == 0
```

```python
# app/main.py
from fastapi import FastAPI

app = FastAPI()


@app.get("/items")
def list_items() -> list[str]:
    return ["a", "b"]


@app.post("/items")
def create_item(name: str) -> str:
    return name
```

**What S6 adds to the commands** (`cli/exam.py`, `cli/render/exams.py`). The CLI reads exams
through the views of `domain/exams.py` (examiner spec §5). Each flag is declared with its one name,
as in `typer.Option("--pending", help=...)`, so Typer adds no `--no-pending`, `--exam` or
`--no-quiet` (ruling 23).

- `verify [--repo PATH] [--no-exam]`: each issued receipt's line shows its proof as saved after
  the exam, and its hits are followed by its exam block when an exam ran. The report's `deferred`
  sentence, when set, comes after the receipts.
- `exam [STEP] [--pending] [--quiet]` takes a STEP or `--pending`, and holds `hold_exam_lock`
  (examiner §5) from its argument checks until its exams are saved. The revision panel comes first
  when the view has a diff. Each result prints the receipt line as `verify` does, its hits and its
  exam block, with a blank line between results. `--pending` with none pending prints
  `No exams pending.` (from E2, `No exams or defenses pending.`). `--quiet` prints nothing on
  stdout, for the background run; errors still go to stderr. Neither a STEP nor `--pending`, or
  both, raise:

  ```python
  ReceiptsError("Name a step, or pass --pending.", "receipts exam 3, or receipts exam --pending.")
  ReceiptsError("Give a step or --pending, not both.")
  ```

- The exam block has a first line and an indented body. Under a receipt's line, in `verify` and
  `exam`, the first line is indented by two spaces, like the hits, and the body by four; in
  `receipt` they are indented by zero and two.
  - For a verdict, the first line is `Verdict: {outcome} · level {level} · {model}`, with the
    outcome as `pass`, `needs work` or `not evidence`. The body: the reasoning;
    `Cited {path}:{line}: {quote}` for each citation; `Strengths: …` and `Gaps: …`, each joined by
    `; ` and only when not empty; `Micro-task: {micro_task}`; and, when `failed_models` isn't empty,
    `Answered by {model} after {failed models joined by ", "} failed.`
  - For a failure, the first line is `Exam pending: {failure}`, and the body
    `Your receipt counts as evidenced; run receipts exam --pending to try again.`
- `receipt STEP`: `: {note}` follows `Exam: {status}` only when the status is `pending`, and a
  receipt with a verdict prints its exam block right after the `Exam:` line.
- `next`: when `find_last_micro_task` returns one, `Micro-task from {title}: {micro_task}` comes
  last, after the five lines or after `Nothing left: …`.

S6 changes what S5b's commands print, because `inline` is the default mode and the tests have no
key: each `verify` that issues a receipt runs the exam, which is offline. So under each issued
receipt, `verify` adds `Exam pending: examiner offline: ANTHROPIC_API_KEY is not set` and its body,
and `receipt` reads `Exam: pending: examiner offline: ANTHROPIC_API_KEY is not set`. S6 updates
S5b's flow test, its CliRunner tests, its goldens and its service tests to match.

**S6's flow test** (`tests/cli/test_flow_exam.py`) is set up as S5b's is, and sets a fake key at
runtime. The fake examiner, named `fake-examiner`, passes at level 1, citing `app/util.py` line 1
with the quote `def add(a: int, b: int) -> int:`, and its micro-task is
`Add a docstring to add in app/util.py line 1.`

1. With `RECEIPTS_LLM_FAULT=timeout` and `RECEIPTS_LLM_TIMEOUT=1`, commit S5b's `app/util.py` and
   run `verify`. Each model waits 1 s, inside the run's 3-second limit. It prints
   `Receipt: Typed functions and modules (Python 1) · evidenced · {sha[:7]}`, the three hits, then:

   ```text
   Exam pending: both models failed: claude-sonnet-5-5 (simulated): timed out after 1 s; claude-haiku-5-5 (simulated): timed out after 1 s
   ```

2. `status` prints `Pending exams: 1`.
3. Without the fault, and with the fake examiner, `exam --pending` prints the receipt line with
   `examined`, the hits, `Verdict: pass · level 1 · fake-examiner`,
   `Cited app/util.py:1: def add(a: int, b: int) -> int:` and
   `Micro-task: Add a docstring to add in app/util.py line 1.`
4. `status` prints `Proof: claimed 0 · evidenced 0 · examined 1 · defended 0 · rejected 0`, and no
   `Pending exams` line.
5. `receipt 1` prints its line with `examined`, `Exam: done` and the verdict's block.
6. `next` prints, last,
   `Micro-task from Typed functions and modules: Add a docstring to add in app/util.py line 1.`

**E3: `receipts demo [--dir D] [--pause] [--no-llm]`** (`service/demo.py`, `cli/demo.py`,
`cli/render/demo.py`). The demo replays Maya's week in a sandbox, for judges and for the video. It
never touches the learner's own home, database or repositories.

```python
@dataclass(frozen=True, slots=True)
class DemoFile:                                          # domain/demo.py
    path: str; text: str

@dataclass(frozen=True, slots=True)
class DemoStep:
    say: str | None; env: Mapping[str, str]; llm: bool
    run: tuple[str, ...] | None; commit: str | None; files: tuple[DemoFile, ...]

def load_demo_script() -> tuple[DemoStep, ...]           # catalog/demo.py, cached
def run_demo(script: Sequence[DemoStep], folder: Path | None, *, no_llm: bool,
             show: Callable[[str], None], wait: Callable[[], None]) -> Path   # service/demo.py
```

- **Script.** `data/demo/script.toml` holds the steps; `catalog/demo.py` reads it with `tomllib`
  and validates it with a private Pydantic model. The file is a list `step`. Each has an optional
  `say`, an optional `env` table of strings, an optional `llm` flag (default `false`), and exactly
  one of `run`, a receipts command's arguments, or `commit`, a message, with a list `file` of
  `{path, text}` tables. The texts live in the script, not as `.py` files in the package, so no
  gate reads them as code. A script that breaks these rules raises `CatalogError`.
- **Sandbox.** `folder` defaults to a new folder from `tempfile.mkdtemp(prefix="receipts-demo-")`;
  `run_demo` creates one that is missing, and returns it. The demo ignores the global `--home`: its
  home is always the sandbox's. Inside, `home/` is the demo's receipts home and `repo/` is Maya's
  practice repository: `git init -q -b main`, then `git config user.name Maya` and
  `git config user.email maya@example.com` in that repository only. Without git it raises what
  `GitRepo` raises, through `require_git()` (§1). A setup command that exits with a code other
  than 0 raises the first error below, with git's stripped stderr through `mask_home` as the hint,
  or `None` when it is empty; a folder that exists and isn't empty raises the second:

  ```python
  ReceiptsError(f"The demo couldn't set up its repository: git {subcommand} exited with {code}.", hint)
  ReceiptsError(f"{format_path(folder)} isn't empty.", "Pass --dir with a new or empty folder.")
  ```

- **Environment.** Every child process gets the learner's environment without any `GIT_*` or
  `RECEIPTS_*` variable, except `RECEIPTS_MODEL` and `RECEIPTS_FALLBACK_MODEL`. It adds
  `GIT_CONFIG_GLOBAL=os.devnull` and `GIT_CONFIG_NOSYSTEM=1`, so no global hook, signing or
  template applies, then the step's `env`. With `no_llm`, every command also gets
  `RECEIPTS_EXAM_MODE=off`.
- **Run.** Steps are numbered from 1, in script order. With `no_llm`, a step marked `llm = true`
  is skipped. For each step that runs: `wait()` before every step after the first that ran, then
  `show(f"# {say}")` when there is a `say`.
  - A `run` step shows `$ {env}receipts {shlex.join(run)}`, where `{env}` is each pair of the
    step's `env` as `NAME=value` and a space, or nothing; item 6's `verify` shows the first line
    below. Then it runs the second in `repo/`, its output going straight to the terminal.

    ```python
    "$ RECEIPTS_LLM_FAULT=timeout RECEIPTS_LLM_TIMEOUT=3 receipts verify"
    [sys.executable, "-P", "-m", "receipts", "--home", str(home), *run]
    ```

  - A `commit` step writes its files into `repo/` (creating folders), shows
    `$ git commit -m {shlex.quote(message)}`, and runs `git add` on the files and
    `git commit -q -m message`, capturing git's output.
  - A command that exits with a code other than 0 stops the demo. `{what}` is `receipts {run[0]}`
    or `git {subcommand}`, and a failed git command's stderr, through `mask_home`, is the hint:

    ```python
    ReceiptsError(f"The demo stopped at step {n}: {what} exited with {code}.", hint)
    ```

    `hint` is git's stripped stderr through `mask_home`, or `None` when it is empty, and `None`
    for a receipts command, whose output has already reached the terminal.

- The CLI goes through `handle_errors(ctx)`, split out of `command_session`, which wraps it: the
  same error handling, without opening a session, so the learner's home and database stay
  untouched. Its `show` prints through `cli/render/demo.py` and flushes stdout before each child
  starts; its `wait` reads a line when `--pause` is set and does nothing otherwise. Each flag has
  its one name (ruling 23). At the end it prints:

  ```text
  Demo done. Its data is in {format_path(folder)}; delete the folder when you're done, or run receipts --home {format_path(folder / "home")} status to look around.
  ```

**Maya's week** (`script.toml`). The `say` lines are the builder's to write, one short sentence
each. The steps, in order:

1. `init --handle maya --goal python-backend --daily-minutes 20 --years 5`, which links `repo/`.
2. Her ten skills, one `profile skill set` step each, with the levels and years of
   `tests/personas.py`; only the first has a `say`.
3. `gap --add Kubernetes --remove "GitHub Actions"`, then `path`.
4. Commit `app/util.py` (S5b's flow test's file), then `verify`.
5. Commit `app/main.py` (S5b's flow test's file), then `verify`, then `next`.
6. Commit `tests/test_util.py`, below, then `verify` with `env` `RECEIPTS_LLM_FAULT = "timeout"` and
   `RECEIPTS_LLM_TIMEOUT = "3"`, then `status`, then `exam --pending` (`llm = true`). Under
   `no_llm` the fault does nothing, because the exam is off.
7. `export`, then `profile goal set ai-engineer-python`, then `path`, which shows the revision panel
   with progress carried over.

The first line below is a label, as in S5b's files, not part of the file:

```python
# tests/test_util.py
from app.util import add, greet, is_even


def test_add() -> None:
    assert add(2, 3) == 5


def test_greet() -> None:
    assert greet("Maya") == "Hello, Maya!"


def test_is_even() -> None:
    assert is_even(4)
```

The demo shows neither the hook nor `defend`: both need a terminal of their own, and the video
shows them live (ruling 25).

Tests: the script loads; a bad script raises `CatalogError`; the whole demo runs with `no_llm` in
`tmp_path` and ends with three evidenced receipts, Python 1, FastAPI 1 and Automation Testing 1; a
folder that isn't empty is refused; `wait` runs once before each step after the first; a step that
fails stops the demo with its message; and a `GIT_DIR` set in the environment changes nothing.

**E5: `receipts export [--out FILE]`** (`service/exporting.py`, `cli/export.py`,
`cli/render/exports.py`). `export` writes the profile's proof portfolio, for `--profile` or the
active one, as Markdown: to stdout, or to FILE, overwriting it, with `Wrote {format_path(FILE)}.`
printed instead. FILE's folder must be an existing folder, checked before the path refreshes, so a
bad `--out` saves no revision; otherwise it raises
`ReceiptsError(f"{format_path(FILE.parent)} isn't a folder.")`. A FILE that can't be written raises
`ReceiptsError(f"Can't write {format_path(FILE)}: {reason}.")`, where `reason` is the error's
`strerror`, or its class name when it has none. It needs a goal (`require_goal`), refreshes the
path, and prints no panel. The render prints the text with
`console.print(text, markup=False, highlight=False, emoji=False, soft_wrap=True)`, so Rich neither
reads its brackets as markup, nor its `:name:` codes as emoji, nor wraps its links.

```markdown
# Proof portfolio: {handle}

Goal: {goal title} · path revision {n} · exported {today}

{done} of {total} steps done. Proof: claimed {a} · evidenced {b} · examined {c} · defended {d} · rejected {e}

## {position}. {title} ({skill} {level}) · {proof}

- Commit: [`{sha[:7]}`]({commit link})
- Evidence: [`{path}:{lines}`]({permalink}) · {detector description}
- Exam: {outcome} at level {level}, by {model}: {reasoning}
- Defense: {mark}, graded by {graded_by}
- Skipped: {reason}

## Still to do

- {position}. {title} ({skill} {level})
```

- `{done}` counts the DONE and SKIPPED steps. There is one `##` section per step of the current path
  that has a receipt, in path order. Each line appears only when it applies: `Commit` for a receipt
  with a commit, one `Evidence` line per linked hit, `Exam` with a verdict, `Defense` with a graded
  defense, `Skipped` for a skip. Outcomes read as in the exam block (`needs work`), and the
  reasoning and a skip's reason have every run of whitespace joined into one space, so a newline
  never breaks a list item. Both are free text, so both pass through `mask_home` and `redact` first.
  A link needs a GitHub remote; without one, the text stays in its backticks and the brackets and
  link go. `{lines}` reads as in `receipt`.
- `## Still to do` lists the steps with no receipt, or with a rejected one, and is left out when
  there are none.
- The portfolio holds no code excerpt, no home path and no email: only titles, links, verdicts,
  and a commit hit's redacted subject.
- `parse_github_repo` and `build_commit_link` (evidence §6) give the links.

Tests: a portfolio with each kind of line, with and without a GitHub remote; `--out` writing and
overwriting the file, and a missing folder; no goal; and an empty path.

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
- CLI flows run through `typer.testing.CliRunner`, with `--home` or `RECEIPTS_HOME` in `tmp_path`,
  and with `env={"COLUMNS": "1000"}` on each `invoke`, so no line wraps: the `Next:` line and the
  transfer notes pass 200 characters. Tests compare the output with its whitespace squashed and
  table rules dropped (`tests/cli/runner.py`), and compare raw lines of
  `Text.from_ansi(result.stdout).plain` where spacing is the contract, such as `profile list`'s
  Handle cell. Golden outputs in `tests/cli/golden/` come from the code's own output, and the flow
  tests check the spec's numbers in them. A test that is about wrapping sets its own width, as the
  revision panel's test does at 80. The render consoles read `COLUMNS` on every print only if it
  was unset when they were built, and `TERM=dumb` holds them at 80 columns. So
  `tests/conftest.py` removes `COLUMNS`, `TERM`, and from S6 `ANTHROPIC_API_KEY` and
  `OPENAI_API_KEY`, from `os.environ` as it is imported, before any test imports `receipts.cli`.
- `tests/test_architecture.py` enforces §2. `tests/catalog/test_catalog.py` checks that
  `data/skills.json` equals `/skills.json` byte for byte when the repo root is present.
- `tests/evidence/test_coverage.py` checks that every detector a planned step needs exists. In S5
  that covers the steps of Maya's golden path and its override variant (planning §5); from S7, it
  covers every detector the curated steps name, and `notes.level_note`, in `REGISTRY` or
  `COMMIT_REGISTRY`.
- `tests/test_conventions.py` checks the two rules of `docs/conventions.md` that a tool can: the
  Markdown line width, and that every Python module is 200 lines or fewer.
- **Property tests** (S9c, Hypothesis). The golden gaps, paths and progress pin examples; these
  check the planning spec's rules on generated inputs, over the packaged `graph` and `catalog`:
  - **Strategies** (`tests/domain/strategies.py`): a profile with up to 12 of the graph's skills,
    each at a level from 1 to 5 (a skill it lacks is at 0), and 20 to 120 minutes a day; one of the
    catalog's goals; overrides whose added skills (levels 1 to 5) and removed skills never share a
    skill (planning §4); and, for a path, a receipt for each of some of its steps, with any proof,
    an exam pending or not, and a skip or not. Profiles and overrides draw mostly from the goals'
    skills, their prerequisites and the transfer pairs: drawn evenly from the graph's 100 skills,
    they would rarely reach the prerequisite and transfer rules.
  - **Gap** (planning §4):
    - each item's `current` is the profile's level and its `target` is above it; no skill is in
      two items, nor in both the items and `covered`; a removed skill is in neither;
    - **targets:** each item's target is exactly the one rules 1 and 2 give, computed in the test
      with their work queue: the largest of the goal's target, the added level, and `min(2, t)`
      for each dependent with target `t`; and each goal target, and each added skill's level,
      above the profile's level and not removed, is an item;
    - **required_by:** a PREREQUISITE item lists, sorted by name, the skills among the targets
      that name it as a prerequisite; every other item lists none;
    - **reasons:** an item is GOAL when the goal names its skill, otherwise ADDED when the
      overrides add it, otherwise PREREQUISITE;
    - **closure:** for each item `s` and each prerequisite `p` of it that wasn't removed, either `p`
      is an item whose target is at least `min(2, s.target)`, or `p` is covered and the profile's
      level of `p` is at least that; and each prerequisite of a covered skill, unless removed, is
      an item or covered;
    - the items are in §4's order;
    - **best transfer:** an item's transfer is the one rule 4 picks, computed in the test from the
      catalog's analogues: the highest `min(0.6, base × factor)` among the analogues whose `from`
      skill the profile holds at level 3 or more, ties to the `from` name that sorts first, with
      the effective discount; and `None` when there is no such analogue.
  - **Path** (planning §5): step keys are unique; each step's `depends_on` is exactly what
    "Dependencies" lists, computed in the test: the step before it in its skill, then, for each
    prerequisite in `graph.prerequisites` order that is a gap item, the last step of that skill at
    `min(L, its target)` when that level is above its `current`; each item has steps at every
    level from `current + 1` to its `target`, and no other skill has a step; a step with a
    transfer is at level 1 or 2 and has `max(10, round(template.minutes * (1 - discount)))`
    minutes, and every other step its template's; a step at level 1 or 2 carries its item's
    transfer; and the path is the same when the gap's items come in any other order.
  - **Progress** (planning §6), with receipts drawn for some of the path's steps and for keys that
    aren't on it:
    - each step's state is the one §6's State rule gives, computed in the test from its receipt
      (none: TODO; a skip: SKIPPED; rejected: TODO; otherwise DONE), with the first TODO turned
      NEXT; `done_minutes` adds up the minutes of the DONE and SKIPPED steps, and
      `remaining_minutes` the rest;
    - receipts whose keys aren't on the path change nothing: progress is the same without them;
    - `sessions` is the ceiling of the division; `eta` is `None` exactly when nothing remains, and
      otherwise `today` plus `sessions(remaining_minutes, daily_minutes)` days;
    - the proof counts add up to the receipts on the path without a skip;
    - a skill's proven level `L` means each of its steps at `L` or below holds an evidenced,
      examined or defended receipt without a skip, and it is the highest level the skill can
      prove;
    - `path_diff` against the path's own keys adds and removes nothing; against any old keys, its
      `added` and `kept` split the new keys, each part is in path order, and `carried` is exactly
      the steps whose computed state is DONE or SKIPPED.
  - **Reach** (`tests/domain/test_properties_reach.py`): `hypothesis.find`, held to the
    properties' own budget with `settings(max_examples=100)`, shows the strategies produce each
    rare case these properties rely on: a gap with a warning (a removed prerequisite), an ADDED
    item, a PREREQUISITE item, a covered prerequisite, a covered skill that has a prerequisite,
    and an item with a transfer. The packaged data holds no transfer tie, so no property sees
    one; S2's unit tests in `tests/domain/test_gap_transfer.py` cover the tie rule.
  - A counterexample that Hypothesis finds is a bug in the code or in the property: the builder
    stops and reports it, and never weakens a property to make it pass.
  - `tests/domain/conftest.py` registers and loads one Hypothesis profile, so runs repeat and
    write nothing: `derandomize=True`, `database=None`, `deadline=None`, `max_examples=100`.
    `database=None` still leaves a constants cache, which Hypothesis fills while the test modules
    are collected, so the conftest also points Hypothesis's home at a temporary folder
    (`hypothesis.configuration.set_hypothesis_home_dir`), removed when the run ends.

## 8. Tooling

Don't run `uv init`: the repository already has its README and git. Write `pyproject.toml` as below,
then run `uv add typer rich pydantic "pydantic-ai-slim[anthropic]" platformdirs` and
`uv add --dev pytest pytest-cov mypy ruff`, and from S9c `uv add --dev hypothesis`. They fill in the
two empty lists with lower bounds at the newest versions, and create `uv.lock`. `.python-version`
holds `3.13`.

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
# ruff 0.17 also formats Python blocks in Markdown, which would rewrite the specs and agent logs.
extend-exclude = ["docs", "agent-logs"]

[tool.ruff.lint]
select = ["E", "W", "F", "I", "UP", "B", "SIM", "C4", "RUF", "PT", "PTH", "RET", "ARG", "N", "PL", "S", "BLE", "TC"]

[tool.ruff.lint.pylint]
max-args = 8

[tool.ruff.lint.per-file-ignores]
# These run git with argument lists and a fixed executable name, so S603 and S607 don't apply.
"src/receipts/evidence/git.py" = ["S603", "S607"]
# This one starts receipts itself with an argument list, so S603 doesn't apply; sys.executable is absolute, so S607 never fires.
"src/receipts/service/examining.py" = ["S603"]
# The demo runs git and receipts in its sandbox with argument lists (E3).
"src/receipts/service/demo.py" = ["S603", "S607"]
"scripts/githooks/*.py" = ["S603", "S607"]
# It runs opencode with argument lists to export the agent sessions (§10).
"scripts/agent_logs/export.py" = ["S603", "S607"]
# The guards run git with argument lists to list the files they check (§9).
"scripts/guards.py" = ["S603", "S607"]
# Tests assert, compare with literal values, and drive git and the CLI in subprocesses.
"tests/**/*.py" = ["S101", "PLR2004", "S603", "S607"]

[tool.mypy]
strict = true
files = ["src", "tests", "scripts", "evals"]            # evals from S7 (E4)
plugins = ["pydantic.mypy"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
addopts = "-q --strict-markers -m 'not eval'"
markers = ["eval: examiner evals against the real model; opt in with -m eval"]

[tool.coverage.run]                                     # from S10b
source = ["receipts", "scripts", "evals"]
branch = true

[tool.coverage.report]
fail_under = 98
skip_covered = true
show_missing = true
exclude_also = ["if __name__ == .__main__.:"]
```

- No `authors` field: the `check` skill flags email addresses.
- `rich` is listed although Typer brings it, because `cli/render` imports it.
- `scripts/` and `scripts/githooks/` are packages too, so mypy and the tests see
  `scripts.githooks.commit_msg` under one name; `pythonpath = ["."]` lets the tests import it.
- `eval` tests run only with `-m eval`, which overrides the `-m` in `addopts`.
- From S10b, `pytest --cov` measures the statements and branches of the package, `scripts/` and
  `evals/`, everything but the tests, and pytest-cov fails the run when the total falls under
  `fail_under` (ruling 56). The `if __name__ == "__main__":` lines that start a module as a script
  don't count, since the tests call `main()` itself. Only CI's tests step, and the check skill's
  "tests as CI" gate that mirrors it, pass `--cov`: a partial run, such as `pytest tests/domain`,
  would fall under the floor, and a plain `pytest` stays as fast as before. `.coverage` is already
  in `.gitignore`.

## 9. Git hooks and CI

Judges read the work log against the git history, and history is never rewritten, so a malformed
commit can't be fixed later. Two hooks check each commit and push locally, and CI checks the same
rules on every push. From S7d, a second workflow, `evals.yml`, runs the examiner's evals against
the real model by hand only, with the key from the repository's secrets (examiner §8). Before
that, `key-check.yml`, also run by hand only, proves the secret works: it asks the default model
and the default fallback model for one word each, and prints which model answered, never the key.

```yaml
name: Key check
on:
  workflow_dispatch:
permissions:
  contents: read
jobs:
  key-check:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
      - run: uv sync --locked
      - name: Ask both default models for one word
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          uv run --locked python - <<'PY'
          from pydantic_ai import Agent
          from pydantic_ai.settings import ModelSettings
          from receipts.settings import DEFAULT_FALLBACK_MODEL, DEFAULT_MODEL

          for name in (DEFAULT_MODEL, DEFAULT_FALLBACK_MODEL):
              agent = Agent(name, model_settings=ModelSettings(max_tokens=5))
              result = agent.run_sync("Reply with one word: ok")
              print(f"{name}: answered by {result.response.model_name}")
          PY
```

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
def check_message(message: str, worklog: str, *, body_width: bool = False) -> list[str]  # the problems; empty when the message is fine
def main(argv: Sequence[str] | None = None) -> int
```

`check_message` reports, in this order:

1. A first line that isn't `type(scope)!: description`, where the scope and `!` are optional. A
   type outside `TYPES` or a scope outside `SCOPES` is named, with the allowed values.
2. A first line longer than 72 characters.
3. A body that doesn't follow a blank line.
4. Only with `body_width`, which the hook passes (from S7b, ruling 34): a body line longer than 72
   characters, unless it holds no space after its leading whitespace and list marker (`-`, `*` or
   a number and `.`), as a long URL doesn't. The range mode leaves body width alone: 22 commits of
   the history break the rule, and history is never rewritten.
5. A `Decision` trailer whose value isn't exactly one ID: `D` and a number without leading zeros.
   Trailers are read with `git interpret-trailers --parse`, the parser behind
   `git log %(trailers)`; keys compare case-insensitively.
6. A decision with no `### Dn. ` heading in `worklog`: "D99 is not logged in .worklog/README.md".
7. A `Co-authored-by:` line anywhere, in any case.
8. An AI attribution line: one that starts with "Generated with" or "Generated by", after any
   characters that aren't letters.

`main` has two modes:

- `commit_msg.py MSG_FILE`, the hook: cleans the file and passes when nothing is left, since git
  then aborts the empty commit itself. It checks body width too. The work log is the staged copy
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
   `uv run --locked ruff check .`, `uv run --locked mypy` and `uv run --locked pytest`; from S10b
   the tests step runs `uv run --locked pytest --cov`, with the coverage floor of §8.
3. Commit rules: `uv run --quiet --script scripts/githooks/commit_msg.py --range "$RANGE"`. `RANGE`
   is `<base>..<head>` for a pull request, `<before>..<sha>` for a push, and `<sha>` alone when
   `before` is all zeros (a new branch). Pass the SHAs from the event through `env:` and build
   `RANGE` in the step's shell, never with `${{ }}` inside the script. After a force-push, `before`
   is missing from the clone, so `git rev-list` fails, and so does the step.
4. Guards (S9): `uv run --locked python -m scripts.guards`, the check skill's hackathon guards. The
   private-names guard stays local: the denylist lives in `.git/info/` and never reaches CI.

The hook tests set their own git identity, so CI needs none.

**`scripts/guards.py`** (S9) runs the check skill's guards over the files that
`git ls-files -z -co --exclude-standard` lists from the repository's root: in CI, the tracked files.

```python
OTHER_STACK: re.Pattern[str]   # the check skill's Python-only pattern, matched against each path
WORKLOG_LIMIT = 200            # the brief: the work log stays under 200 lines
def list_paths(root: Path) -> list[str]
def text_files(root: Path, paths: Sequence[str]) -> dict[str, str]
def find_problems(paths: Sequence[str], files: Mapping[str, str], worklog_lines: int | None) -> list[str]
def main() -> int
```

- `list_paths` returns the paths that `git ls-files -z -co --exclude-standard` lists in `root`.
- `find_problems` takes every listed path, the text of each file that `text_files` read, and the
  work log's line count (`None` when there is no work log). It returns, in this order:
  1. "{path}: another stack's file" for each listed path that `OTHER_STACK` matches, a binary file
     and a tracked file the working tree no longer has included, as the skill's own listing
     includes them;
  2. for each line of each file, in path order, one problem per kind that the line holds:
     "{path}:{n}: a secret" (§10's `SECRET`), "{path}:{n}: an email address" (`EMAIL`, unless the
     address is exempt), "{path}:{n}: a home path" (`HOME_PATH`) and "{path}:{n}: a per-user
     folder" (`USER_FOLDER`). A problem never holds the text matched;
  3. "the work log has {n} lines; it must stay under 200" when it has 200 lines or more.

  An address is exempt by §10's rule: `is_exempt_email` from `scripts.agent_logs.scrub`, so the
  guard and the transcripts can't drift apart.
- `text_files` reads each of `paths` as bytes. It skips a path that isn't a file, such as a tracked
  file deleted from the working tree, and a file with a NUL byte in its first 8,000 bytes, as
  `git grep -I` does. It decodes the rest as UTF-8, replacing what doesn't decode.
- `main` finds the root with `git rev-parse --show-toplevel`, lists its paths, reads their text,
  counts the work log's lines as `wc -l` does (its newlines), prints each problem to stderr prefixed
  `guards:`, and exits 1 when there is any. Otherwise it prints `guards: {n} files checked.`, with
  `n` the number of listed paths, and exits 0. It ends with
  `if __name__ == "__main__": raise SystemExit(main())`.
- The patterns are §10's, from `scripts.agent_logs.scrub`, which a test already keeps identical to
  the check skill's. `OTHER_STACK` is new, and a test keeps it identical to the skill's Python-only
  pattern.
- Tests (`tests/test_guards.py`, and `tests/test_guards_files.py` for `list_paths`, `text_files` and
  `main`, and the listing's other-stack cases, so each stays within 200 lines): each kind reported
  with its path and line and without its text; the exemptions, with `example.community` and
  `example.com.` at the end of a sentence; a line that holds two kinds; a binary `.js` and a
  deleted, still tracked `app.ts`, each reported as another stack's file; the work log at 199 and at
  200 lines, and missing; a binary file and one that isn't UTF-8; `OTHER_STACK` against the skill;
  and the repository passing its own guards.

## 10. Agent logs (`scripts/agent_logs/`, S8)

The hackathon reviews the agent sessions, and asks for paths, emails and account ids to be taken out
first. opencode's `session export --sanitize` replaces every message's text and every tool call with
a marker, which would leave nothing to review. So `scripts/agent_logs/` exports the sessions as they
are, curates and scrubs them itself, and renders a readable transcript of each. It is a package of
the standard library only, split by concern so no module passes 200 lines (`export.py`, `lists.py`,
`curate.py`, `scrub.py`, `render.py`, `__main__.py`), and runs from the repository root:

```sh
uv run python -m scripts.agent_logs --out agent-logs SESSION_ID...
```

It fails closed: whatever it can't place, read or check is left out, or stops the run.

- **Sessions.** Each id given, and every session reachable from one: a `ses_` id that appears in a
  session's export, and whose own export names that session as its `parentID`. Each is read with
  `opencode session export <id>` and parsed as JSON. A candidate id that fails to export is
  ignored, since it may name a session that isn't a child; a given id that fails stops the run.
  The exporter and the lists' paths are parameters, so tests pass fakes.
- **The lists.** Three files sit in `info/` in git's common folder
  (`git rev-parse --git-common-dir`), where git never commits them: `denylist`, `agent-logs-keep`
  and `agent-logs-cut`. Each must exist, empty allowed, and a missing one stops the run, so a
  forgotten cut list can't publish what it was meant to hold back. The denylist holds one name per
  line; the other two hold one id per line, a message's (`msg_…`) or a tool call's (`toolu_…`).
  Blank lines are skipped, and every line is trimmed of the whitespace around it, so a file with
  CRLF endings still matches; the check skill's `grep -f` reads its lines as they are. In the keep
  and cut lists a `#` starts a note to the line's end; a denylist line is a name, `#` included.
- **Curation** (`curate.py`) comes first. The logs show the build, not the arrangements between
  the owner and the planner.
  - In a top-level session, one with no `parentID`, these are left out unless the keep list holds
    their id: the `user` messages (the owner's), the text of `assistant` messages (the planner's
    replies, whose tool calls stay), `question` tool calls and `compaction` summaries.
  - Whatever the cut list holds is left out, in any session: a whole message, or one tool call
    with its output. The cut list wins over the keep list. The planner's tool calls that read the
    session exports, the lists or its own notes go there.
  - A message of a type the tool doesn't show, such as opencode's shell, skill and
    location-switch messages, or a type opencode adds later, is left out. So is an assistant's
    part of an unknown type, and a compaction that isn't completed.
  - Everything else stays: each subagent's session whole, and in a top-level session the
    planner's other tool calls, the subagents' reports and the agent and model switches.
  - An id in either list that no exported session holds stops the run with exit 1, naming the id,
    so a mistyped cut can't leave its target in.
- **Scrubbing**, in this order, on every string a transcript shows: titles, texts, tool inputs and
  outputs, reports and summaries.
  1. `/Users/<name>` and `/home/<name>` become `~`, and macOS's per-user folder,
     `/var/folders/<a>/<b>`, becomes `/var/folders/…`, because macOS derives `<a>` and `<b>` from
     the account. pytest's `tmp_path` lives there, so builders' test runs print it.
  2. Each match of the check skill's email pattern, except at `example.com`, `example.org` and
     `example.net`, and `git@github.com`, becomes `<email>`. An address goes whole, so a GitHub
     noreply address takes its account id with it, an address that holds the account name goes
     before step 4 could split it, and step 5 never drops a call for an address. The exemption
     matches the domain whole, so `example.community` is masked. It is `is_exempt_email(match)`,
     public because the guards share it (§9): it drops the `.` and `-` that a sentence leaves at
     the address's end before it checks.
  3. Each match of the check skill's secret pattern becomes `<secret>`. A private key goes whole:
     from its `BEGIN … PRIVATE KEY` line through its `END … PRIVATE KEY` line, or to the end of
     the string when that is missing.
  4. The machine's account name (`getpass.getuser()`), in any case, wherever no letter, digit or
     `_` touches it on either side, becomes `<user>`.
  5. A tool call whose input or output still holds a denylisted name, in any case, is dropped
     with its output, so nothing it read is shown.
  6. Each denylisted name left, in any case, becomes `[private]`, the longest names first.

  The patterns are the check skill's own, so its guards find nothing in what is written. Account
  ids count as names: any that can stand on its own, such as the owner's GitHub user id, goes on
  the denylist.
- **Transcripts.** One Markdown file per session, `NN-<slug>.md`: `NN` counts the sessions in the
  order they started, from `01`, and `slug` is the scrubbed title in lowercase with each run of
  other characters a `-`, without a `-` at either end, or `session` when nothing is left. A title
  has its whitespace collapsed, and an empty one reads `Untitled session`. A transcript opens with
  `# {title}` and the line
  `{agent} · {model} · {started, as YYYY-MM-DD HH:MM UTC} · parent: {parent's file, or none}`,
  where `started` is `info.time.created` in milliseconds, and the agent and the model fall back to
  the first assistant message's, then to `unknown`. Then each message, in order:
  - a user's text as a quote, under `**User**`, or `**User**` alone when it has no text;
  - a synthetic message, such as a subagent's report, as it is, under `**{its description}**`;
  - an assistant's text as it is; each tool call as `` → `{tool}` ``, then its input as
    `key: value` lines in a fenced block, each value trimmed to 20 lines and ended with
    `… {n} more lines` inside the block when trimmed, a value that isn't text dumped as JSON; then
    its output in a fenced block trimmed to 30 lines, with `… {n} more lines` after it when
    trimmed. A call that failed (`state.status` `error`) shows `error: {state.error.message}` as
    its output's first line. A file in the output shows as `[file: {its name or type}]`, never its
    address, and an output part of any other type as `[left out]`;
  - a completed compaction's summary under `**Context compacted**`; and an agent or model switch
    as one line, `*Switched to the {agent} agent.*` or `*Switched to the model {provider/id}.*`.

  Reasoning parts, idle markers and system messages are never shown. What curation leaves out, and
  a tool call that scrubbing step 5 drops, shows as one line for each run of them, `*[left out]*`,
  so a reader sees where something is missing; what is never shown doesn't split a run. A fence
  has one backtick more than the longest run of backticks inside it, at least three.

  From S11f a transcript and the index hold only text (ruling 63). `render_page` and `render_index`
  return their text with each C0 control character other than tab and newline, U+0000 to U+001F,
  shown as its Unicode control picture, U+2400 to U+241F, and DEL, U+007F, as U+2421, through one
  `str.translate` table, `CONTROL_PICTURES`. So the output of `git ls-files -z` reads
  `README.md␀src/receipts/cli.py␀`, and no file has a NUL byte that would make git, GitHub or an
  editor treat it as binary. Trimming splits a field on line breaks first (`str.splitlines`), so a
  carriage return in a call's input or output still ends a line there; in a message's text, which
  isn't trimmed, it shows as `␍`.
- **Index.** `sessions.md`, a table of the sessions in order (number, title linked to its
  transcript, agent, model, parent's number), with `[`, `]` and `|` escaped. `README.md` beside it
  is written by hand in S8, and the script never touches it. A run first removes the files an
  earlier run wrote: `sessions.md`, and each file named as a transcript is, two or three digits, a
  `-`, then lowercase letters, digits and `-`, and `.md`, so a hand-written `2026-notes.md` stays.
- **Check.** Before writing anything, it runs the email, home-path, per-user folder, secret and
  denylist patterns, and the account name in any case, over everything it would write, file names
  included. When one still matches, it writes nothing and exits 1, naming the session, or the index,
  and the kind of pattern, never the text matched. An account named `user` would make every run
  refuse, since the `<user>` marker holds it: the tool fails closed.
- **Messages.** A run that succeeds prints `Wrote {n} transcripts to {out}.`, with the home folder
  shown as `~`. Any failure, to find git or opencode, to export, to parse an export whose shape
  doesn't match, to read a list or to write, ends the run with one `agent-logs: {reason}` line on
  stderr, naming the session where there is one, and exit 1, never a traceback. A shape that doesn't
  match reads `{session}: the export is not shaped like a session ({field} is not {kind})`, such as
  `info.time.created is not a time`, and a list that can't be read
  `cannot read {file} ({the error's class})`. A missing account name, and a text that can't be
  written as UTF-8, end the run the same way, before any file is removed. A write that fails partway
  leaves part of a run behind, which the next run replaces.
- `agent-logs/` is a record, not prose, so the Markdown width rule of `tests/test_conventions.py`
  skips it, as it skips the starter kit, and ruff, which formats the Python blocks inside Markdown,
  leaves it alone (§8); `docs/conventions.md` says so.

Tests (`tests/agent_logs/`, with a fake exporter, fake lists and no opencode):

- sessions found through `parentID`, an id that isn't a child ignored, and each export asked for
  once;
- the lists: each one missing stops the run with its message, a note after `#` is skipped, and an
  id in the keep or the cut list that no session holds stops the run;
- curation: in a top-level session each of the four kinds left out, and each kept when the keep
  list holds it; a planner's tool call kept while its message's text is left out; a cut message
  and a cut tool call in a subagent's session; the cut list winning; and a message of an unknown
  type left out with its marker;
- each scrubbing step, in order: a per-user folder masked, with `/private` before it and without,
  and one that is already masked left alone; an email that holds the account name masked whole, a
  noreply address masked whole so it drops nothing, a private key masked through its end line and
  without one, the account name replaced in any case and only where nothing touches it, and a tool
  call dropped for a denylisted name in its input and for one in its output;
- a transcript's lines: a slug made from the scrubbed title, its edge dashes dropped, `session`,
  `Untitled session`, the `unknown` fallback, a trimmed input and a trimmed output, a failed call, a
  file part, and a user message with no text; one `*[left out]*` line for a run, two when a kept
  item splits a run, and none for a reasoning part alone; a fence that outgrows the backticks inside
  it; from S11f, a NUL byte in a call's output, an escape and a DEL in a message's text, and a
  control character in a session's title, each shown as its control picture, in a transcript and in
  the index, while tabs and newlines stay as they are;
- the index with its escapes; the earlier run's files removed, a hand-written `2026-notes.md` and
  `README.md` kept; the check refusing to write, for the account name in another case too; and
  each failure's one line, with no traceback.
