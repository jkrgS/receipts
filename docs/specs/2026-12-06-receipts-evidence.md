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
    def changes(self, since: str | None) -> Iterator[tuple[Commit, list[FileChange]]]
    def blobs(self) -> BlobReader                           # context manager

class BlobReader:
    def read(self, sha: str, path: str) -> str | None       # None: missing, binary, > 512 KiB, not UTF-8
```

`changes(since)` runs a single process, oldest commit first:

```
git -c core.quotepath=off log --reverse --no-merges --find-renames --diff-filter=AMR --unified=0
    --no-color --no-ext-diff --format=%x1e%H%x1f%cI%x1f%s -p <since>..HEAD   (or HEAD when since is None)
```

Parsing:

- Split stdout on `\x1e`. The first line of each record is `sha\x1fdate\x1fsubject`.
- `+++ b/<path>` starts a file. A path in quotes is decoded with `ast.literal_eval`; if decoding
  fails, the file is skipped.
- Each hunk header `@@ -a[,b] +c[,d] @@` adds lines `c … c+d−1` (`d` defaults to 1; `d = 0` adds
  nothing).
- `Binary files … differ` skips the file. A commit with no file changes still yields
  `(commit, [])`, because commit detectors need it.
- Renames are detected, so moving a file adds no lines: a pure rename has no `+++` line, and a
  renamed and edited file adds only its edited lines. Moving old code must not count as writing it.

`BlobReader` keeps one `git cat-file --batch` process open:

- Write `f"{sha}:{path}\n"` and flush.
- Read the header `<oid> <type> <size>\n`, or `<name> missing\n`.
- Read `size` bytes plus the trailing newline.
- Decode as UTF-8 with strict errors. Text containing a NUL byte counts as binary.

All subprocess calls take argument lists and `cwd=root`, with `check=True` except where the caller
reads the return code (architecture §3). A `CalledProcessError` becomes
`ReceiptsError(f"git {subcommand} failed: {stderr}")`, with git's stderr stripped and passed
through `mask_home` (architecture §3). When the `git` executable can't be found, any method
raises `ReceiptsError("git is not installed or not on PATH.", "Install git, then run the command
again.")`.

S4 builds `discover`, `head` and `remote_url`, which `receipts link` needs; S5 builds the rest:

- `discover(start)` resolves `start` first (`Path.resolve()`), so a relative path such as `.` is
  named in full. It runs `git rev-parse --show-toplevel` in that folder, and returns the
  repository at that root. When git exits non-zero, it raises `NotAGitRepoError(start)` with the
  resolved path, a `ReceiptsError` with the message
  `f"{format_path(start)} is not inside a git repository."` and the hint
  `"Run git init there, or pass a path inside a repository."`.
- `head()` runs `git rev-parse --verify --quiet HEAD`, and returns `None` when git exits
  non-zero, as it does before the first commit.
- `remote_url()` runs `git remote get-url origin`, and returns `None` when git exits non-zero.
  Otherwise it keeps only a remote on a network host, without credentials:
  - A URL whose `urllib.parse.urlsplit` has both a scheme and a host, other than `file:`, loses the
    user and password in its network location. `https://user:token@example.com/owner/repo.git`
    becomes `https://example.com/owner/repo.git`, keeping any port.
  - An scp-style address, `[user@]host:path` with a `:` before any `/`, such as
    `git@github.com:owner/repo.git`, has no password and is returned as it is.
  - Anything else, such as a local path or a `file:` URL, gives `None`.

  So no token and no home path reaches the store.

## 2. Detector framework (`evidence/detectors/__init__.py`)

```python
@dataclass(frozen=True, slots=True)
class Match:
    line_start: int; line_end: int; symbol: str             # symbol: function or class name, path, …

@dataclass(frozen=True, slots=True)
class FileContext:
    path: str; text: str; lines: tuple[str, ...]; tree: ast.Module | None   # tree only for .py; None on SyntaxError

@dataclass(frozen=True, slots=True)
class Detector:
    id: str; description: str                                # description fills "Proof required" on screen
    applies_to: Callable[[str], bool]
    find: Callable[[FileContext], Iterator[Match]]

@dataclass(frozen=True, slots=True)
class CommitDetector:
    id: str; description: str; find: Callable[[Commit], bool]

@dataclass(frozen=True, slots=True)
class Hit:                                                      # in domain/hits.py (architecture §2)
    detector: str; commit: str; committed_at: datetime; path: str
    line_start: int; line_end: int; symbol: str; excerpt: str   # excerpt is redacted
    added: tuple[int, ...]                                      # excerpt lines this commit added

@dataclass(frozen=True, slots=True)
class StoredHit(Hit):                                           # in domain/hits.py: a Hit the store saved
    id: int; repo_id: int

REGISTRY: dict[str, Detector]
COMMIT_REGISTRY: dict[str, CommitDetector]

def detector(id: str, *, description: str, paths: str | tuple[str, ...] = "*.py"
             ) -> Callable[[Callable[[FileContext], Iterator[Match]]], Callable[[FileContext], Iterator[Match]]]
def run_file(change: FileChange, text: str) -> Iterator[Hit]
def run_commit(commit: Commit) -> Iterator[Hit]               # path "", lines 0, excerpt = subject
```

- `paths` uses `fnmatch` globs against the path and against its basename. Registering the same id
  twice raises.
- `run_file` builds the `FileContext` once and parses `.py` files once. It then yields a `Hit` for
  every match of every applicable detector that overlaps the change's **substantive added lines**:
  added lines that are neither blank nor a comment (`#` in `.py`, `.toml`, `.yml`, `.yaml`, `.sh`,
  `.gitignore` and Dockerfiles; `--` in `.sql`; in Markdown every non-blank line counts). A blank
  line or a comment added inside old code earns nothing.
- A hit's excerpt is the matched lines, capped at 60 (pattern matches get ±3 lines of context),
  passed through `redact()`. Its `added` field lists the excerpt lines the commit added, blank and
  comment lines included, so the examiner can tell new code from context. Commit hits have none.

## 3. Detectors, v1

AST helpers (`detectors/python.py`):

- `imports(tree, module) -> bool`: matches `import m`, `import m.x`, `from m import …`, and
  `from m.x import …`.
- `dotted(node) -> str`: `Name`, `Attribute` and the `func` of a `Call`, as `a.b.c`.
- `decorators(fn) -> list[str]`.
- `HTTP_VERBS = {"get", "post", "put", "patch", "delete"}`.
- `routes(tree)`: `FunctionDef` or `AsyncFunctionDef` with a decorator call whose attribute is in
  `HTTP_VERBS`.

Matches never come from comments or docstrings, because they work on AST nodes.

| id | Matches when |
|---|---|
| `python.typed_functions` | a function whose parameters are all annotated (`self`/`cls` excepted) and that has a return annotation |
| `python.dataclass` | a class decorated with `dataclass`, `dataclasses.dataclass`, or a call of either |
| `python.comprehension` | a list, set or dict comprehension, or a generator expression |
| `python.generator` | a function whose own body (nested functions excluded) contains `yield` or `yield from` |
| `python.context_manager` | a `with`/`async with` block; a class defining `__enter__` and `__exit__`; or a function decorated with `contextmanager` or `asynccontextmanager` |
| `python.custom_exception` | a class whose base name is `Exception` or ends in `Error` or `Exception` |
| `python.pattern_matching` | a `match` statement with two or more cases |
| `fastapi.app` | file imports `fastapi` and calls `FastAPI(…)` |
| `fastapi.route` | file imports `fastapi`; a route function |
| `fastapi.request_model` | file imports `fastapi`; a class based on `BaseModel` is a route parameter's annotation (file-local class or imported name) |
| `fastapi.http_exception` | `raise HTTPException(…)` with a `status_code`, positional or keyword |
| `fastapi.depends` | a route parameter whose default, or whose `Annotated[…]` metadata, calls `Depends` |
| `fastapi.router` | a call to `APIRouter(…)` or `.include_router(…)` |
| `fastapi.test_client` | a test file calls `TestClient(…)` |
| `rest.verbs` | one file has routes on three or more distinct HTTP verbs (`symbol` = the verbs) |
| `rest.status_codes` | a route decorator with a `status_code=` keyword, or `HTTPException` with a 4xx code |
| `rest.pagination` | a route function with a parameter named `limit`, `offset`, `page`, `page_size` or `cursor` |
| `pytest.test_function` | in `test_*.py` or `*_test.py`: a `test_*` function containing `assert` |
| `pytest.fixture` | decorator `pytest.fixture` or `fixture` |
| `pytest.parametrize` | decorator `pytest.mark.parametrize` |
| `pytest.mock` | a test function taking `monkeypatch` or `mocker`, or a use of `unittest.mock` |
| `sql.parameterized_query` | `.execute`/`.executemany` whose first argument is a string constant with a SQL verb and that also passes parameters. **An f-string first argument never matches**: it teaches injection safety. |
| `sql.schema` | `CREATE TABLE` in a `.sql` file or in a string passed to `.execute`/`.executescript` |
| `sql.join` | `JOIN` in a `.sql` file or in an executed SQL string |
| `sql.transaction` | `with <conn>:` around an `.execute`; a `.commit()` call; or `BEGIN`/`COMMIT` in SQL |
| `sql.index` | `CREATE [UNIQUE] INDEX` in SQL |
| `sqlite.connect` | `sqlite3.connect(…)` |
| `postgresql.driver` | imports `psycopg`, `psycopg2` or `asyncpg`, or a `postgresql://` / `postgres://` URL string; or a compose file using `image: postgres` (pattern) |
| `postgresql.migration` | a file under `alembic/versions/` or `migrations/` |
| `docker.dockerfile` | `Dockerfile*` with a `FROM` line and a `CMD` or `ENTRYPOINT` line (pattern) |
| `docker.multistage` | a Dockerfile with two or more `FROM` lines, one `… AS name`, and `COPY --from=` |
| `docker.non_root` | a Dockerfile `USER` line that is not `root` or `0` |
| `docker.compose` | `compose.y*ml` or `docker-compose.y*ml` with a `services:` key |
| `github_actions.workflow` | `.github/workflows/*.y*ml` with `on:` and `jobs:` keys |
| `github_actions.matrix_or_cache` | a workflow with `matrix:`, `actions/cache`, or `cache:` under setup steps |
| `git.gitignore` | a `.gitignore` with three or more non-comment lines |
| `git.conventional_commit` | commit subject matches `^(feat\|fix\|docs\|refactor\|test\|chore\|perf\|ci\|build\|style\|revert)(\([\w./-]+\))?!?: .{4,}` |
| `jwt.encode_decode` | `jwt.encode(…)` or `jwt.decode(…)`, from `jwt` or `jose` |
| `redis.client` | `Redis(…)`, `redis.from_url(…)` or `Redis.from_url(…)` |
| `ai.llm_call` | imports `anthropic`, `openai` or `pydantic_ai`, and calls `.messages.create`, `.responses.create`, `.chat.completions.create`, or `Agent(…).run*` |
| `ai.openai_call` | imports `openai`, and calls `.responses.create` or `.chat.completions.create` |
| `ai.structured_output` | `Agent(…, output_type=…)`, or `response_format=`/`text_format=` on an OpenAI call |
| `ai.failure_handling` | a `try` whose handler names an LLM SDK or pydantic-ai exception, or `ModelFallback`/`FallbackModel` |
| `rag.retrieval` | imports `chromadb`, `faiss`, `lancedb`, `qdrant_client` or `pgvector`; or a function whose name contains `retriev` and that calls something containing `embed` |
| `pandas.dataframe` | imports `pandas`, and calls `read_csv`/`read_json`/`read_parquet`/`DataFrame(` |
| `pandas.groupby` / `pandas.merge` | `.groupby(…)` followed by an aggregation / `.merge(…)` or `pd.merge(…)` |
| `notes.level_note` | `learning/<slug>/level-<n>.md` with 120 or more words; `symbol = "<slug>/level-<n>"` |

Every detector has at least one positive and one negative case in `tests/evidence/detectors/`, as
a parametrized table of `(path, source, expected_symbols)`.

## 4. Redaction (`evidence/redact.py`)

`redact(text: str) -> str` replaces each match with `«redacted»`. It runs before a hit is stored and
before any text goes to the LLM.

| Pattern | Catches |
|---|---|
| `sk-ant-[\w-]{20,}`, `sk-[A-Za-z0-9]{20,}` | Anthropic and OpenAI keys |
| `gh[pousr]_[A-Za-z0-9]{36,}`, `github_pat_\w{20,}` | GitHub tokens |
| `AKIA[0-9A-Z]{16}` | AWS access key ids |
| `xox[abprs]-[\w-]{10,}` | Slack tokens |
| `-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----` | private keys |
| `(?i)\b(api[_-]?key\|secret\|token\|passw(or)?d)\b\s*[:=]\s*(['"])[^'"]{6,}\3` | assigned secrets (the value only) |
| `[\w.+-]+@[\w-]+\.[\w.]+` | email addresses |

## 5. Matching requirements (`evidence/match.py`)

```python
def requirements_met(reqs: Sequence[Requirement], hits: Sequence[StoredHit]) -> tuple[StoredHit, ...] | None
def pick_evidence(reqs: Sequence[Requirement], hits: Sequence[StoredHit], limit: int = 3) -> tuple[StoredHit, ...]
```

- For each requirement, the candidates are the hits whose `detector` matches (and whose `symbol`
  matches when the requirement has one), de-duplicated by `(commit, path, line_start)`.
- If any requirement has fewer than `min_hits` candidates, the result is `None`.
- Otherwise the result is the union of the `min_hits` most recent candidates of each requirement.
- `pick_evidence` keeps the most recent hit per requirement, up to `limit`, for the examiner.

## 6. Verify (`service/verifying.py`)

```python
@dataclass(frozen=True, slots=True)
class VerifyReport:
    scanned_commits: int; new_hits: int; issued: tuple[IssuedReceipt, ...]
    path_change: PathDiff | None; progress: Progress; warnings: tuple[str, ...]

def verify(session: Session, profile: Profile, repo: RepoLink, *, exam: bool) -> VerifyReport
```

1. `head = git.head()`. With no commits, the report says "No commits yet" and nothing else
   happens.
2. **Range.** Scan from `cursor` when it is an ancestor of HEAD. Otherwise scan from `baseline`
   when that is an ancestor, and warn "history changed; rescanning from the baseline". Otherwise
   scan all of HEAD and warn. Hits are unique, so a rescan never duplicates them.
3. **Scan.** For every commit: run the commit detectors, then read each change's blob and run the
   file detectors. Save the hits in batches. Then `set_cursor(head)`.
4. **Plan.** Call `refresh_path` (planning spec §7), which replans when the inputs or the planner
   changed. Load the receipts and the hits of every detector the path needs.
5. **Issue receipts.** For each step with no receipt, or with only `claimed` and no skip:
   `requirements_met`. If it is met, save a receipt with `proof = evidenced`, `commit_sha` = the
   newest hit's commit, the hits linked, and `exam_status = pending` (or `none` when exams are
   off).
6. **Exam.** In `inline` mode with an LLM available, examine each new receipt (examiner spec §5) and
   update it. In `background` mode (the hook), start `receipts exam --pending --quiet` as a
   detached process with `start_new_session=True`, writing to `settings.log_path`. Otherwise the
   receipt stays pending, and the report says why.
7. Return the report. The CLI renders it: the issued receipts with excerpts and verdicts, the next
   step, progress and the ETA.

## 7. Post-commit hook (`service/hooks.py`, E1)

- `install(repo)` writes `<git rev-parse --git-path hooks>/post-commit`. This respects
  `core.hooksPath`.
- The hook is `#!/bin/sh` with a marker line `# receipts post-commit hook`, and runs
  `"<absolute receipts executable>" verify --hook --repo "<root>" || true`.
- If a post-commit hook exists without the marker, install refuses unless `--force` is given. With
  `--force` it chains the old hook: the old one is renamed to `post-commit.local` and called first.
- `uninstall` removes only a hook that carries the marker, and restores `post-commit.local`.
- The hook never fails a commit, and adds no more than about 1 s to it: the exam runs in the
  background.
