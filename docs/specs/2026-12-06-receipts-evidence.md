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
git -c core.quotepath=off -c log.showRoot=true log --reverse --no-merges --find-renames
    --unified=0 --no-color --no-ext-diff --no-textconv --src-prefix=a/ --dst-prefix=b/
    --format=%x1e%H%x1f%cI%x1f%s -p <since>..HEAD --   (or HEAD when since is None)
```

A learner's own config must not lose evidence or break parsing: `log.showRoot=true` keeps the root
commit's diff, `--no-textconv` keeps hunk line numbers on the blob's own lines, the two prefixes
hold whatever `diff.noprefix` or `diff.mnemonicPrefix` says, and the trailing `--` keeps a branch
named like a file from being read as a path. Each has a test that sets the config it guards
against. `changes` starts git when it is called, so a failure raises there, not on the first
iteration.

It decodes git's output as UTF-8 with `errors="replace"`, because diff lines of other encodings
must not stop a scan; only the headers below are read. There is no `--diff-filter`: in `git log`
it also filters commits, and would drop an empty commit or one that only deletes files. Parsing:

- Split stdout into records at each `\x1e` that a sha of 40 or 64 hex digits (SHA-1 or SHA-256) and
  `\x1f` follow, so a stray `\x1e` inside a diff line is no boundary, and drop the empty text before
  the first record. The first line of each record is `sha\x1fdate\x1fsubject`, and `date` is read
  with `datetime.fromisoformat`. The parser, with `Commit` and `FileChange`, lives in the private
  `evidence/_diff.py`, and `git.py` re-exports both types in `__all__`.
- A `diff --git` line starts a file's header, which ends at its first hunk header. Only inside a
  header does a line starting with `+++ ` name the file, because an added line of code that begins
  with `++ ` also starts with `+++ `. Git ends that line with a tab when the path holds a space,
  so one trailing tab is removed first. `+++ /dev/null` is a deleted file and adds nothing.
  Otherwise the path follows `b/`; a path in double quotes is decoded with `ast.literal_eval`
  before the `b/` is removed, and if decoding fails, the file is skipped.
- Each hunk header, matching `^@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@`, adds lines `c … c+d−1` to
  the current file (`d` defaults to 1; `d = 0` adds nothing). Text after the closing `@@` is
  ignored.
- `Binary files … differ` adds nothing. Only a file with at least one added line becomes a
  `FileChange`, in the order git lists the files. A commit with none still yields `(commit, [])`,
  because commit detectors need it.
- Renames are detected, so moving a file adds no lines: a pure rename has no `+++` line, and a
  renamed and edited file adds only its edited lines. Moving old code must not count as writing it.

`is_ancestor(older, newer)` is true only when `git merge-base --is-ancestor` exits 0. Exit 1 (not
an ancestor) and 128 (an unknown commit, such as one that a rewrite of history removed) are both
false.

`blobs()` returns a `BlobReader`, a context manager that keeps one `git cat-file --batch` process
open, with binary pipes, and closes its input and waits for it on exit. `read(sha, path)`:

- A path that holds a newline can't be asked for, and gives `None` without asking.
- Write `f"{sha}:{path}\n"` in UTF-8 and flush.
- Read the header `<oid> <type> <size>\n`, or `<name> missing\n`, which gives `None`. An object
  that isn't a blob, such as a folder, also gives `None`, after its bytes are read and dropped.
- Read `size` bytes plus the trailing newline. More than 512 KiB (`size > 524_288`) gives `None`,
  after the bytes are read and dropped in 64 KiB chunks, so the next answer starts at its header.
- Bytes holding a NUL count as binary and give `None`; so do bytes that aren't strict UTF-8.
- When the process has stopped, its input breaks, or an answer ends short of its size, `read`
  raises `ReceiptsError("git cat-file stopped unexpectedly.")`. Leaving the block closes the input
  with `BrokenPipeError` suppressed, so that error is never replaced by a broken pipe.

All subprocess calls take argument lists and `cwd=root`, with `check=True` except where the caller
reads the return code (architecture §3). The private
`_run(subcommand, *args, options=(), check=...)` runs them: `options` go before the subcommand, as
`-c` settings do, so an error names the subcommand itself. A `CalledProcessError` becomes
`ReceiptsError(f"git {subcommand} failed: {stderr}")`, with git's stderr stripped and passed
through `mask_home` (architecture §3). When the `git` executable can't be found, any method
raises:

```python
ReceiptsError("git is not installed or not on PATH.", "Install git, then run the command again.")
```

S4 builds `discover`, `head` and `remote_url`, which `receipts link` needs, and S5 builds the rest:

- `discover(start)` resolves `start` first (`Path.resolve()`), so a relative path such as `.` is
  named in full. It runs `git rev-parse --show-toplevel` in that folder, and returns the
  repository at that root. When git exits non-zero, it raises `NotAGitRepoError(start)` with the
  resolved path, a `ReceiptsError` with the message
  `f"{format_path(start)} is not inside a git repository."` and the hint
  `"Run git init there, or pass a path inside a repository."`. A start that isn't an existing
  folder raises the same error before git runs.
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

## 2. Detector framework (`evidence/detectors/`)

Detectors find patterns in a file a commit touched, or in a commit's subject. The package splits
by concern, so no module passes 200 lines:

- `framework.py`: the types below, the two registries, and the decorators that fill them.
- `syntax.py`: the AST helpers that several detector modules share (§3); `sqltext.py`: the SQL text
  helpers; `files.py`: the path globs and the helpers for files that aren't Python; from S7,
  `bindings.py`: the binding rule that SQL text and `ai.llm_call` share, and `scopes.py`: the scope
  walkers (§3).
- `run.py`: `run_file` and `run_commit`, and the public `build_context(path, text)` that gives
  the `FileContext` a file's detectors read.
- One module per family of detectors, as §3 lists them.
- `__init__.py` imports every detector module, which registers its detectors, and re-exports the
  framework's names, `run_file`, `run_commit` and `build_context`. It lists the detector modules in
  `__all__` with the rest, so the imports count as used.

```python
@dataclass(frozen=True, slots=True)
class Match:
    line_start: int; line_end: int; symbol: str             # 1-based, inclusive; see "Matches"

@dataclass(frozen=True, slots=True)
class FileContext:
    path: str; text: str; lines: tuple[str, ...]; tree: ast.Module | None

type Finder = Callable[[FileContext], Iterator[Match]]

@dataclass(frozen=True, slots=True)
class Detector:
    id: str; description: str; paths: tuple[str, ...]; find: Finder
    def applies_to(self, path: str) -> bool

@dataclass(frozen=True, slots=True)
class CommitDetector:                                       # from S7
    id: str; description: str; matches: Callable[[str], bool]          # tests a commit's subject

REGISTRY: dict[str, Detector]
COMMIT_REGISTRY: dict[str, CommitDetector]

def detector(id: str, *, description: str, paths: str | tuple[str, ...] = "*.py") -> Callable[[Finder], Finder]
def commit_detector(id: str, *, description: str) -> Callable[[Callable[[str], bool]], Callable[[str], bool]]

def run_file(change: FileChange, text: str) -> Iterator[Hit]
def run_commit(commit: Commit) -> Iterator[Hit]             # from S7
```

`Hit` and `StoredHit` live in `domain/hits.py` (architecture §2):

```python
@dataclass(frozen=True, slots=True)
class Hit:
    detector: str; commit_sha: str; committed_at: datetime; path: str
    line_start: int; line_end: int; symbol: str; excerpt: str   # excerpt is redacted
    added: tuple[int, ...]                                      # excerpt lines this commit added

@dataclass(frozen=True, slots=True)
class StoredHit(Hit):                                           # a Hit the store saved
    id: int; repo_id: int
```

**Registering.** `detector()` registers `Detector(id, description, paths, find=function)` in
`REGISTRY` and returns the function unchanged; a one-string `paths` becomes a one-item tuple.
`commit_detector()` does the same for `COMMIT_REGISTRY`. A repeated id raises
`ValueError(f"detector {id!r} is registered twice")`. `applies_to(path)` is true when one of the
globs matches the whole path or its last part, with `fnmatch.fnmatchcase`, so case always counts
and `*` also crosses `/`. `description` is a noun phrase under 60 characters that tells a learner
what to commit, such as `a function with every parameter and its return annotated`; the CLI shows
it under "Proof needed".

**The file.** `run_file` builds one `FileContext` per file. `lines` is `text.split("\n")`, without
its last item when that item is empty, so line numbers agree with git's; `str.splitlines` also
splits on characters git doesn't. For a `.py` file, `tree` is `ast.parse(text)`, run inside
`warnings.catch_warnings()` with `SyntaxWarning` ignored, so no warning reaches the terminal.
`SyntaxError`, `ValueError`, `RecursionError` and `MemoryError` give `None`, as does any other kind
of file. AST detectors skip a file whose `tree` is `None`.

**Matches.** AST detectors work on nodes, so a match never comes from a comment or a docstring.
Each finder yields its matches in `(line_start, line_end)` order.

- A match on a function or a class spans its whole definition, from its first decorator to its
  `end_lineno`, and its `symbol` is the function's or class's name.
- A match on a statement or an expression spans that node, from `lineno` to `end_lineno`. Its
  `symbol` is the name of the nearest function or class around it (see `walk_scoped` in §3), or
  `<module>`.
- A whole-file match spans lines 1 to the last line, and its `symbol` is the file's path, except
  for notes. An empty file yields no match.
- Any other match in a file that isn't Python spans the lines §3 names, and its `symbol` is the
  file's path.

**Substantive lines.** A commit earns a hit only with code it wrote: a match yields a `Hit` when
at least one of its lines is a *substantive added line*. That is a line in `change.added` that is
not blank and not a comment, and in a `.py` file not part of a docstring:

- A comment line is one whose first non-blank characters are `#`, in `.py`, `.toml`, `.yml`,
  `.yaml`, `.sh`, `.gitignore` and Dockerfiles, or `--` in `.sql`. A comment after code doesn't
  make its line a comment line. In any other file, such as Markdown, only blank lines don't count.
- A docstring is a string constant that is the first statement of the module, a class or a
  function, with all its lines.

So a blank line, a comment or a docstring added inside old code earns nothing.

**Hits.** `run_file` runs every detector in `REGISTRY` whose `applies_to(change.path)` is true, in
registry order, and turns each match that earns a hit into a `Hit` with the change's commit, in
the order the finder yields them:

- A hit keeps at most 60 of its match's lines. A longer match keeps the 60 lines from its first
  line, unless none of those is a substantive added line; then it keeps the lines from its first
  substantive added line, 60 at most, up to the match's end. `line_start` and `line_end` are the
  kept lines'. The examiner then always sees code the commit wrote.
- `excerpt` is lines `line_start` to `line_end`, joined with `\n` and passed through `redact()`.
- `added` lists, in order, every line from `line_start` to `line_end` that the commit added, blank
  and comment lines included, so the examiner can tell new code from context.

`run_commit` (from S7) yields one `Hit` for each commit detector whose `matches(subject)` is true:
`path=""`, both lines 1, `symbol` the commit's sha, `excerpt` the redacted subject and
`added=(1,)`. Line 1 lets the examiner cite the subject, since a `Citation` starts at line 1.
Commit hits show differently:

- `verify` and `receipt` show `commit {sha[:7]}: {excerpt}` instead of
  `{path}:{lines} · {detector}`, and `receipt` prints no numbered excerpt and no permalink after
  it.
- `export`'s evidence line reads ``- Evidence: commit [`{sha[:7]}`]({commit link}): {excerpt}``,
  with the link only for a GitHub remote.
- `defend`'s template question reads `In commit {commit} you wrote: …` (examiner §7).
- A citation with an empty path shows as `commit {commit}` instead of `{path}:{line}`, in the
  exam block's `Cited` line and in `defend`'s focus line, whoever asked the question. Its
  `CitedLine.commit` (examiner §5) holds the short sha. `view_record`, `view_outcome` and
  `view_question` take the hits that the exam or the question read: `examine_receipt` its `hits`,
  `receipt STEP` the receipt's linked hits, and `ask_defense` `target.hits`. Each citation with an
  empty path gets the `commit_sha[:7]` of the first of those hits with an empty path whose
  excerpt holds the quote, compared with examiner §3's `norm`, or else of the first hit with an
  empty path. With no such hit, `commit` stays empty and the place reads `commit` alone. A
  citation with a path keeps `commit` empty. Tests: the matching hit's sha, the first commit hit
  when none matches, `commit` alone with no commit hit, and a citation with a path.

## 3. Detectors, v1

S5 builds the 29 detectors that Maya's golden path and its overrides need (planning §5). S7
builds the other 19 and the commit detector framework. Each table below belongs to one module, and
each row names the slice that builds it. A detector takes the default paths, `*.py`, unless its
row gives others.

**AST helpers.** Like every function, each starts with a verb (conventions, "Code style"). In
`syntax.py`:

- `imports(tree, *modules) -> bool`: true for `import m`, `import m.x`, `from m import …` and
  `from m.x import …`, for any of the modules.
- `format_dotted(node) -> str`: a `Name`, an `Attribute`, or the `func` of a `Call`, as `a.b.c`;
  any other node gives `""`.
- `list_decorators(node) -> list[str]`: the dotted names of a function's or class's decorators; a
  called decorator gives the name of what it calls. Detectors that test a decorator go through it.
- `HTTP_VERBS = {"get", "post", "put", "patch", "delete"}`.
- `find_routes(tree)`: every function or async function with a decorator that calls an attribute
  named in `HTTP_VERBS`, such as `@app.get("/")` or `@router.post("/")`.
- From S7: `calls_method(node, *names) -> TypeGuard[ast.Call]`, a call of an attribute with one of
  the names, and `get_receiver(call)`, what that attribute is read from; and
  `match_imports(tree, *modules)`, each import of one of the modules as a match.

From S7, the scope walkers live in `scopes.py`, so `syntax.py` stays under 200 lines:

- `walk_scoped(tree) -> Iterator[tuple[ast.AST, str]]`: every node, with the name of its nearest
  function or class ancestor in the tree, or `<module>`. So a decorator, a default value or an
  annotation belongs to the function it sits on.
- `map_scopes(tree)`, each node's scope name as `walk_scoped` gives it; `walk_own_nodes(scope)`, the
  nodes of a module, a function, a class, a lambda or a `with` block that no nested function, class
  or lambda owns; and `walk_nodes(roots)`, the same for any list of nodes.

In `sqltext.py`, `find_sql_texts(tree) -> Iterator[tuple[ast.Call, str]]`: each call of a method
named `execute`, `executemany` or `executescript` whose first argument is SQL text, with that
text. SQL text is a string constant, or a name bound to one:

- A name resolves as Python resolves it (from S7, in `bindings.py`). The scope where it is read
  counts when it binds the name at all; otherwise each function or lambda around it does, inside
  out, and then the module. A class body counts only for code written directly in it: a function or
  a lambda inside a class never sees the class's names. Only the scope that resolves the name
  counts. A definition's decorators and default values, and a class's bases and keywords, are read
  in the scope around it, as Python evaluates them. Every way of binding a name counts: assignments
  of each kind, a parameter, a `for` target, `with … as`, `except … as`, an import, a `def` or
  `class`, a `match` capture, and `global` or `nonlocal`, which make the name the scope's own, so it
  is never SQL text.
- The name is SQL text when those bindings are exactly one, `name = …` or `name: T = …`, to a
  string constant. An f-string is never SQL text.

**Names.** A call of `X(…)` is a call whose dotted name is `X` or ends in `.X`, so
`HTTPException(…)` and `fastapi.HTTPException(…)` both count. A decorator or a base named `X`
follows the same rule. An annotation names `X` when it is `X`, or `Annotated[X, …]`.

A test file is one whose last part matches `test_*.py` or `*_test.py`, or is `conftest.py`, where
pytest's shared fixtures, such as a `TestClient`, usually live. In a `.sql` file, the whole file is
SQL text, and a match is each line that holds the pattern. SQL keywords match as whole words (`\b`)
in any case, and "starts with" ignores leading whitespace. Dockerfile instructions match in any
case. A YAML key is top-level when its line starts at column 0.

**`python.py`**

| Id | Slice | Matches |
|---|---|---|
| `python.typed_functions` | S5 | a function, sync or async, with a return annotation and an annotation on every parameter in `posonlyargs`, `args`, `vararg`, `kwonlyargs` and `kwarg`, except a first positional parameter named `self` or `cls` |
| `python.dataclass` | S5 | a class decorated with `dataclass`, called or not |
| `python.comprehension` | S5 | a list, set or dict comprehension, or a generator expression |
| `python.generator` | S5 | a function whose own body holds `yield` or `yield from`, not counting nested functions, classes and lambdas |
| `python.context_manager` | S5 | a `with` or `async with` statement; a class that defines `__enter__` and `__exit__`, or `__aenter__` and `__aexit__`; or a function decorated with `contextmanager` or `asynccontextmanager` |
| `python.custom_exception` | S5 | a class with a base whose dotted name's last part is `Exception` or ends in `Error` or `Exception` |
| `python.pattern_matching` | S5 | a `match` statement with two or more cases |

**`fastapi.py`**

| Id | Slice | Matches |
|---|---|---|
| `fastapi.app` | S5 | in a file that imports `fastapi`: a call of `FastAPI(…)` |
| `fastapi.route` | S5 | in a file that imports `fastapi`: a route function |
| `fastapi.request_model` | S5 | in a file that imports `fastapi`: a route function with a parameter that has no default and whose annotation names a class that the file defines with a base `BaseModel`, or a name the file imports with `from … import` from a module outside the standard library (`sys.stdlib_module_names`), `fastapi`, `starlette`, `pydantic` and `typing_extensions`. A relative import counts. An `Annotated[…]` whose metadata holds a `Depends(…)` call is an injected dependency, never a request model |
| `fastapi.http_exception` | S5 | `raise HTTPException(…)` with a status code as its first argument or its `status_code` keyword: the `raise` statement |
| `fastapi.depends` | S5 | in a file that imports `fastapi`: a route function with a parameter whose default is a `Depends(…)` call, or whose `Annotated[…]` annotation holds one |
| `fastapi.router` | S5 | a call of `APIRouter(…)` or `include_router(…)` |
| `fastapi.test_client` | S7 | in a test file: a call of `TestClient(…)` |

**`rest.py`**

| Id | Slice | Matches |
|---|---|---|
| `rest.verbs` | S5 | a file whose route functions use three or more distinct HTTP verbs: one match from the first route's first line to the last route's last line, with the verbs, sorted and joined by `,`, as `symbol` |
| `rest.status_codes` | S5 | a route decorator call with a `status_code` keyword, or an `HTTPException(…)` call whose status code, as its first argument or its `status_code` keyword, is an integer from 400 to 499 or a name or attribute whose last part starts with `HTTP_4`: that call |
| `rest.pagination` | S5 | a route function with a parameter named `limit`, `offset`, `page`, `page_size` or `cursor` |

**`testing.py`**

| Id | Slice | Matches |
|---|---|---|
| `pytest.test_function` | S5 | in a test file: a function whose name starts with `test_` and whose own body holds an `assert` statement at any depth, not counting nested functions and classes |
| `pytest.fixture` | S5 | a function decorated with `fixture`, called or not, such as `@pytest.fixture` |
| `pytest.parametrize` | S5 | a function decorated with a `mark.parametrize(…)` call, such as `@pytest.mark.parametrize(…)` |
| `pytest.mock` | S7 | in a test file: a test function with a parameter named `monkeypatch` or `mocker`, or an import of `unittest.mock`, written as `import unittest.mock`, `from unittest.mock import …` or `from unittest import mock` |

**`sql.py`**

| Id | Slice | Paths | Matches |
|---|---|---|---|
| `sql.index` | S5 | `*.py`, `*.sql` | `CREATE INDEX` or `CREATE UNIQUE INDEX` in SQL text, where in a `.py` file the match is the call that runs it; or a call of `create_index(…)`, such as Alembic's `op.create_index`, or of `Index(…)`, as in SQLAlchemy |
| `sql.schema` | S7 | `*.py`, `*.sql` | `CREATE TABLE` in SQL text |
| `sql.join` | S7 | `*.py`, `*.sql` | `JOIN` in SQL text |
| `sql.parameterized_query` | S7 | `*.py` | a call of `execute` or `executemany` whose SQL text starts with `SELECT`, `INSERT`, `UPDATE`, `DELETE` or `WITH`, and that passes parameters, as a second argument or a `parameters` keyword. **An f-string never counts**, passed straight or through a name: the step teaches injection safety |
| `sql.transaction` | S7 | `*.py`, `*.sql` | a `with <name>:` block around an `execute` call; a call of a method named `commit`; or `BEGIN` or `COMMIT` in SQL text |

**`databases.py`**

| Id | Slice | Paths | Matches |
|---|---|---|---|
| `postgresql.driver` | S5 | `*.py`, `compose.y*ml`, `docker-compose.y*ml` | in a `.py` file: an import of `psycopg`, `psycopg2` or `asyncpg`, or a string constant that starts with `postgresql://`, `postgresql+` or `postgres://`. In a compose file: a line whose `image:` value, without quotes, starts with `postgres` |
| `postgresql.migration` | S5 | `migrations/*`, `*/migrations/*`, `alembic/versions/*`, `*/alembic/versions/*` | a file other than `__init__.py`: the whole file |
| `sqlite.connect` | S7 | `*.py` | a call of `sqlite3.connect(…)` |

**`infra.py`.** A Dockerfile is a file whose last part matches `Dockerfile*` or `*.Dockerfile`, the
paths of the three Docker detectors.

| Id | Slice | Paths | Matches |
|---|---|---|---|
| `docker.multistage` | S5 | Dockerfiles | two or more `FROM` lines, one of them `FROM … AS <name>`, and a `COPY --from=` line: from the first `FROM` line to the last `COPY --from=` line |
| `docker.non_root` | S5 | Dockerfiles | a `USER` line whose user, before any `:group`, is not `root` or `0`: that line |
| `docker.compose` | S5 | `compose.y*ml`, `docker-compose.y*ml` | a top-level `services:` key: the whole file |
| `github_actions.workflow` | S5 | `.github/workflows/*.y*ml` | top-level `on:` and `jobs:` keys, where `on` may be quoted: the whole file |
| `docker.dockerfile` | S7 | Dockerfiles | a `FROM` line and a `CMD` or `ENTRYPOINT` line: the whole file |
| `github_actions.matrix_or_cache` | S7 | `.github/workflows/*.y*ml` | a line holding `matrix:`, `uses: actions/cache` or `cache:`: that line. One of the three is enough; the step's rubric, which asks for a matrix and a cache, is the examiner's to check |
| `git.gitignore` | S7 | `.gitignore` | three or more lines that are neither blank nor comments: the whole file |

**`services.py`**

| Id | Slice | Matches |
|---|---|---|
| `jwt.encode_decode` | S5 | in a file that imports `jwt` or `jose`: a call of `jwt.encode(…)` or `jwt.decode(…)` |
| `redis.client` | S5 | in a file that imports `redis`: a call of `Redis(…)`, `StrictRedis(…)` or `from_url(…)` |

**`notes.py`**

| Id | Slice | Paths | Matches |
|---|---|---|---|
| `notes.level_note` | S5 | `*learning/*/level-*.md` | a file whose path matches `(?:^|/)learning/([^/]+)/level-([1-5])\.md$` and that holds 120 or more words (`len(text.split())`): the whole file, with `symbol = f"{slug}/level-{n}"` from the path |

**`commits.py`, `ai.py` and `data.py`** (S7). The commit detector reads subjects, not files.

| Id | Slice | Matches |
|---|---|---|
| `git.conventional_commit` | S7 | a commit subject that matches `^(feat\|fix\|docs\|refactor\|test\|chore\|perf\|ci\|build\|style\|revert)(\([\w./-]+\))?!?: .{4,}` |
| `ai.llm_call` | S7 | in a file that imports `anthropic`, `openai` or `pydantic_ai`: a call of `messages.create(…)`, `responses.create(…)` or `chat.completions.create(…)`; or a call of a method named `run`, `run_sync` or `run_stream` on an `Agent(…)` call, or on a name bound to one, resolved as SQL text's names are (above): exactly one binding |
| `ai.openai_call` | S7 | in a file that imports `openai`: a call of `responses.create(…)` or `chat.completions.create(…)` |
| `ai.structured_output` | S7 | an `Agent(…)` call with an `output_type` keyword; or, in a file that imports `openai`, a call of `responses.create`, `responses.parse`, `chat.completions.create` or `chat.completions.parse` with a `response_format` or `text_format` keyword |
| `ai.failure_handling` | S7 | a `try` statement with a handler for an exception whose dotted name starts with `anthropic.`, `openai.` or `pydantic_ai.`, or that the file imports from one of those packages, where each element of a handler's tuple counts; or a call or import of `ModelFallback` or `FallbackModel` |
| `rag.retrieval` | S7 | an import of `chromadb`, `faiss`, `lancedb`, `qdrant_client` or `pgvector`; or a function whose name holds `retriev` and that calls something whose dotted name holds `embed` |
| `pandas.dataframe` | S7 | in a file that imports `pandas`: a call of `read_csv(…)`, `read_json(…)`, `read_parquet(…)` or `DataFrame(…)` |
| `pandas.groupby` | S7 | in a file that imports `pandas`: a call of `sum`, `mean`, `count`, `min`, `max`, `median`, `size`, `agg`, `aggregate` or `apply` on the result of a `groupby(…)` call, directly or through one subscript, as in `df.groupby("k")["v"].sum()`: that outer call |
| `pandas.merge` | S7 | in a file that imports `pandas`: a call of `merge(…)` |

Every detector has a positive and a negative case in `tests/evidence/detectors/`, in one test
file per module, split as `test_<module>_<aspect>.py` where the 200-line limit needs it. Each is a
parametrized table of `(source, expected_symbols)`, with `path` as a third column for a detector
whose paths aren't the default. The `fastapi.request_model`
table includes a model imported relatively, one imported from a third-party package, and a
negative case `db: Annotated[Session, Depends(get_session)]`.

## 4. Redaction (`evidence/redact.py`)

`redact(text: str) -> str` replaces each match with `«redacted»`, applying the patterns in table
order. It runs before a hit is stored and before any text goes to the LLM.

| Pattern | Catches |
|---|---|
| `\bsk-[\w-]{20,}` | Anthropic and OpenAI keys, `sk-ant-…` and `sk-proj-…` included |
| `\bgh[pousr]_[A-Za-z0-9]{36,}`, `\bgithub_pat_\w{20,}` | GitHub tokens |
| `\bAKIA[0-9A-Z]{16}\b` | AWS access key ids |
| `\bxox[abprs]-[\w-]{10,}` | Slack tokens |
| `-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----` | private keys |
| `ASSIGNED_SECRET`, below | assigned secrets, under any name that holds one of the words, such as `JWT_SECRET`, a dict's `"password":`, an annotated `SECRET_KEY: str =`, or an environment default after `"JWT_SECRET",` |
| `[\w.+-]+@[\w-]+\.[\w.]+` | email addresses |

```python
ASSIGNED_SECRET = re.compile(
    r"(?i)([\w-]*(?:api[_-]?key|secret|token|passw(?:or)?d)[\w-]*['\"]?\s*"
    r"(?::\s*[\w\[\]., |]+\s*)?[:=,]\s*)(['\"])([^'\"\n]{6,})\2"
)
```

- A match that spans lines becomes one `«redacted»` per line, so an excerpt keeps its line count
  and the examiner's line numbers stay true.
- For an assigned secret, only the value between the quotes goes: `API_KEY = "«redacted»"`. The
  name may carry an annotation before `=`, and a quoted name may be followed by `,` and a quoted
  value, as in `os.getenv("JWT_SECRET", "…")`.
- The tests cover each pattern, and these: `JWT_SECRET`, `SECRET_KEY`, `OPENAI_API_KEY`,
  `DB_PASSWORD`, a dict key `"password": "…"`, `SECRET_KEY: str = "…"`,
  `os.getenv("JWT_SECRET", "…")`, and an `sk-proj-…` key.

## 5. Matching requirements (`evidence/match.py`)

```python
def requirements_met(reqs: Sequence[Requirement], hits: Sequence[StoredHit]) -> tuple[StoredHit, ...] | None
def pick_evidence(reqs: Sequence[Requirement], hits: Sequence[StoredHit], limit: int = 5) -> tuple[StoredHit, ...]
```

- A hit is more recent than another when its `(committed_at, id)` is larger, so two commits in the
  same second still order by when they were stored.
- For each requirement, the candidates are the hits whose `detector` matches, and whose `symbol`
  matches when the requirement has one. Candidates that share
  `(repo_id, path, line_start, symbol)` show the same code, so only the most recent of them
  counts: a function of 60 lines or
  fewer, edited in three commits, counts once while the code above it doesn't move. Code that
  moves, or a longer match whose kept lines start elsewhere (§2), counts again, and the examiner
  judges what it is shown. A commit hit's `symbol` is its sha, so each commit counts once.
- If any requirement has fewer than `min_hits` candidates, the result is `None`. Otherwise it is
  the union of each requirement's `min_hits` most recent candidates, in `id` order.
- `pick_evidence` chooses what the examiner sees. It goes round the requirements in order, taking
  each one's most recent candidate not yet taken, and stops taking from a requirement after its
  `min_hits`; it stops at `limit`, and returns the hits in the order taken. So
  `python.typed_functions ×3` shows three functions.

## 6. Verify (`service/scanning.py`, `service/verifying.py`)

S5b builds `verify` without the exam, so every receipt it issues waits for one, unless `exam_mode`
is `off`. S6 adds the exam (step 7), the keyword `exam: bool` and `--no-exam`; S7 adds the commit
detectors (step 4) and `--hook` (§7). Steps 2 to 4 live in `service/scanning.py`, so neither
module passes 200 lines.

```python
@dataclass(frozen=True, slots=True)
class ScanReport:                                               # service/scanning.py
    head: str | None; scanned_commits: int; new_hits: int; warnings: tuple[str, ...]

def scan_repo(session: Session, repo: RepoLink) -> ScanReport   # steps 2 to 4

@dataclass(frozen=True, slots=True)
class IssuedReceipt:                                            # service/verifying.py
    step: Step; receipt: Receipt; hits: tuple[StoredHit, ...]   # the hits that met its proof
    exam: ExamView | None = None                                # from S6: the exam that ran

@dataclass(frozen=True, slots=True)
class VerifyReport:
    repo: RepoLink; scan: ScanReport; issued: tuple[IssuedReceipt, ...]; view: PathView | None
    deferred: str | None = None                                 # from S6: why no exam ran here
    background_started: bool = False                            # from E1: a background exam started

def find_repo(session: Session, profile: Profile, start: Path) -> RepoLink
def verify(session: Session, profile: Profile, repo: RepoLink, *, exam: bool = True) -> VerifyReport  # S6
```

`find_repo` discovers the repository around `start` (§1) and returns the profile's link to its
root. A root that the profile doesn't link raises:

```python
ReceiptsError(f"{format_path(root)} is not linked to {handle}.", f"Run receipts link {format_path(root)} first.")
```

`verify` works in these steps:

1. **Goal.** `require_goal(profile)` (planning §7) raises for a profile without a goal, before
   anything is scanned.
2. **Head.** `head = git.head()`, on `GitRepo.discover(repo.root)`. With no commits, the scan
   report has `head=None` and nothing else, the report has no view and no receipts, and nothing is
   written.
3. **Range.** The scan starts after the cursor when it is set and an ancestor of HEAD. Otherwise:
   - a cursor that is set but isn't an ancestor adds the warning
     `History changed since the last scan; scanning again.`;
   - the scan starts after the baseline when it is set and an ancestor of HEAD;
   - a baseline that is set but isn't an ancestor adds the warning
     `The baseline commit is gone from history; scanning every commit.`, and the scan covers all of
     HEAD, as it does when there is no baseline.

   Hits are unique (architecture §5), so scanning a commit again never stores a hit twice.
4. **Scan.** For each commit `changes(since)` yields, in order: read each change's text through one
   `BlobReader`, skip a change whose text is `None`, run `run_file` on the rest, and save that
   commit's hits with `Hits.save`. From S7, the commit detectors run first. Then
   `Repos.set_cursor(repo.id, head)`. `scanned_commits` counts the commits, and `new_hits` the rows
   `Hits.save` added.
5. **Plan.** `planned = refresh_path(session, profile)` (planning §7), which replans when the inputs
   or the planner changed.
6. **Issue receipts.** Load the profile's receipts, and its hits for every detector that a step of
   the path names. Then, for each step, in path order, the first rule that fits decides:
   - A rejected receipt, skipped or not, counts only the hits stored after the newest hit it links
     (an `id` above all of theirs), or every hit when it links none. So new code can earn a
     receipt and the rejected code can't earn it again; S6 and `skip` keep a rejected receipt's
     links.
   - Any other receipt with a `skipped_reason` is left as it is.
   - A step with no receipt, or with a claimed one, counts every hit.
   - Any other step is left as it is.

   For a step that counts hits:
   - When `requirements_met(step.template.proof, hits)` returns hits, save a receipt for the step,
     linked to exactly those hits: `proof=EVIDENCED`, the `repo_id` and `commit_sha` of the most
     recent of them (§5), no note and no skip, and `exam_status` `NONE` when `settings.exam_mode` is
     `off` and `PENDING` otherwise. It replaces the step's earlier receipt (architecture §5).
7. **Exam** (S6). `verify` takes `exam: bool = True`, and `--no-exam` passes `False`. With no
   receipt issued, nothing happens here. Otherwise:
   - `exam` and `exam_mode` `inline`: inside `hold_exam_lock` (examiner §5), each issued receipt
     goes through `examine_receipt` with its hits, and its `IssuedReceipt` holds the receipt as
     saved and the result's `ExamView` as `exam`. An offline examiner is a failure too, so the
     report says why the exam waits.
   - `exam` and `exam_mode` `background`: `start_background_exam(settings, handle)` (examiner §5),
     `deferred` is the first sentence below, and `background_started` is true.
   - `exam` false, with `exam_mode` `inline` or `background`: the receipts stay pending, and
     `deferred` is the second.

     ```text
     Exams run in the background; receipts status counts the ones still pending.
     Exams skipped; run receipts exam --pending when you're ready.
     ```

   - `exam_mode` `off`: the receipts have no exam, and `deferred` stays `None`.
8. **Report.** `view` is `refresh_path` called again, with `planned`'s diff put back
   (`dataclasses.replace(..., diff=planned.diff)`): its progress counts the receipts just issued,
   and its panel shows any revision step 5 saved. `issued` follows path order, and the CLI renders
   the report (architecture §6).

`build_permalink(remote_url: str | None, hit: Hit) -> str | None`, in `domain/hits.py`, links a
hit's lines on GitHub:

- It reads the owner and the repository from a remote on `github.com`, in any case: a URL with a
  scheme whose path is `/{owner}/{repo}`, or an scp-style `[user@]github.com:{owner}/{repo}`. A
  trailing `/` and then a trailing `.git` are removed first. From S7 (E5), that reading is
  `parse_github_repo(remote_url: str | None) -> tuple[str, str] | None`, which `build_permalink`
  calls, and `build_commit_link(remote_url: str | None, sha: str) -> str | None` uses it to give
  `f"https://github.com/{owner}/{repo}/commit/{sha}"`.
- It returns `f"https://github.com/{owner}/{repo}/blob/{hit.commit_sha}/{path}#L{start}-L{end}"`,
  with `#L{start}` alone when the hit is one line, and the path through `urllib.parse.quote`.
- It returns `None` for no remote, another host, any other path shape, or a commit hit (`path`
  empty).

`number_lines(line_start: int, lines: Sequence[str], added: Collection[int]) -> list[str]`, also
in `domain/hits.py`, numbers an excerpt's lines for both the CLI and the examiner (examiner §2):
`f"{number:>4} {mark} | {text}"`, counting from `line_start`, where the mark is `+` for a line in
`added` and a space otherwise. A hit's lines are `hit.excerpt.split("\n")`.

## 7. Post-commit hook (`service/hooks.py`, E1)

```python
@dataclass(frozen=True, slots=True)
class HookChange:
    repo: RepoLink; hook: Path; changed: bool; chained: bool
    # changed: the hook was written or removed
    # chained: after an install, or when nothing changed, a post-commit.local is there;
    #          after an uninstall, it was put back as post-commit

def install_hook(session: Session, profile: Profile, start: Path, *, force: bool) -> HookChange
def uninstall_hook(session: Session, profile: Profile, start: Path) -> HookChange
```

- Both find the linked repository around `start` with `find_repo` (§6). The hooks folder is
  `GitRepo.hooks_dir()`, a new method that runs `git rev-parse --git-path hooks` in the root and
  resolves its answer against the root, so `core.hooksPath` is respected. The hook is
  `post-commit` in that folder.
- A hooks folder outside the repository's common git folder is refused. That folder is
  `GitRepo.common_dir()`, a new method that runs `git rev-parse --git-common-dir` and resolves
  its answer against the root; a linked worktree keeps its hooks there too. It is refused because
  the hook holds absolute paths and must never be committed or shared. Such a folder comes from
  `core.hooksPath`, like this project's own `.githooks`:

  ```python
  ReceiptsError(f"{format_path(folder)} is outside .git: core.hooksPath points there.", "Unset core.hooksPath for this repository, or add the hook yourself.")
  ```

- A symbolic link at `post-commit` or `post-commit.local`, even one that points nowhere, counts
  as a file there, and is never receipts' hook. So `install_hook` never writes through a link,
  which could carry the hook's absolute paths out of `.git`: it treats a link at `post-commit` as
  a hook that isn't receipts', and with `force` renames the link itself. `uninstall_hook` leaves a
  link at `post-commit` alone, as a hook that isn't receipts', and puts a link at
  `post-commit.local` back by renaming the link itself.
- The hook is this script, written as UTF-8 and made executable (`0o755`), with each value
  passed through `shlex.quote`:

  ```sh
  #!/bin/sh
  # receipts post-commit hook
  [ -x "$(dirname "$0")/post-commit.local" ] && "$(dirname "$0")/post-commit.local" "$@"
  {python} -P -m receipts --home {home} --profile {handle} verify --hook --repo {root} || true
  ```

  `{python}` is `sys.executable`, `{home}` is `settings.home`, and `{root}` is the repository's
  root, all absolute: the file lives in `.git`, never in a commit or on screen. `-P` keeps the
  repository's own files off Python's path, so a `receipts.py` committed there can't stand in for
  the package. The chain line is always there, and does nothing without a `post-commit.local`.
  `|| true` also covers a usage error (exit 2).
- `install_hook` writes the hook when there is none, or when the one there carries the marker line
  `# receipts post-commit hook`, so installing twice is safe, and creates the hooks folder when it
  is missing. A hook without the marker raises the first error below, unless `force` is set: then
  it is renamed to `post-commit.local` first. A `post-commit.local` that already exists is never
  overwritten: `force` then raises the second. A repository has one receipts hook.

  ```python
  ReceiptsError(f"{format_path(hook)} already exists.", "Run receipts hook install --force to keep it: receipts calls it first.")
  ReceiptsError(f"{format_path(local)} already exists.", "Move it away, then run the install again.")
  ```

- `uninstall_hook` removes only a hook that carries the marker, and renames `post-commit.local`
  back to `post-commit` when it exists. With no marked hook it changes nothing (`changed` false).
- `receipts hook install [--repo PATH] [--force]` and `receipts hook uninstall [--repo PATH]`
  print through `cli/render/hooks.py`. PATH defaults to the current folder, as in `verify`, and
  each flag has its one name (ruling 23). Install prints these lines, the second only when
  `chained`:

  ```text
  Installed the post-commit hook in {format_path(hook)}.
  Your old hook runs first, as post-commit.local.
  Each commit now runs receipts verify; exams run in the background.
  ```

  Uninstall prints `Removed the post-commit hook from {format_path(hook)}.`, then
  `Restored your old hook.` when `chained`; or, when nothing changed,
  `No receipts hook in {format_path(root)}.`

**`verify --hook`** is what the hook runs:

- `verify(..., background: bool = False)`: with `background`, `exam_mode` `inline` acts as
  `background` for this run; `off` stays off, and `--no-exam` still starts no exam.
- Output is terse, on stdout: one line per issued receipt,
  `receipts: receipt for {title} ({skill} {level})`, then
  `receipts: exams run in the background; receipts status shows them.` when the report's
  `background_started` is true. Nothing else: no scan line, warnings, panel, progress or `Next:`
  line.
- It always exits 0. `command_session(ctx, *, hook: bool = False)`: with `hook`, any error, an
  unexpected one included, prints one line to stderr, `receipts: {message}`, with no hint, and
  the command exits 0; `--debug` still raises.
- The hook never fails a commit. It adds a second or two to it, the time Python and pydantic-ai
  take to start plus one commit's scan; the exam runs in the background.

Tests on temporary repos:

- `install_hook` and `uninstall_hook`: a fresh install, its mode `0o755` and its text; a second
  install; a foreign hook refused, then chained with `force`; an existing `post-commit.local`;
  `core.hooksPath` inside `.git` and outside it; uninstall with and without a chained hook; and
  no hook. One test quotes a home path that holds a space and a `'`.
- Links at `post-commit` and `post-commit.local`, dangling ones included: install refuses a link,
  `force` renames the link itself, nothing is ever written through one, and uninstall leaves a
  link at `post-commit` alone and puts one at `post-commit.local` back.
- The CLI's output for each case.
- End to end, with `RECEIPTS_EXAM_MODE=off`: install the hook, put a `post-commit.local` that
  writes a file, commit a file that earns a receipt, and find the receipt in the store and the
  file written.
- `verify --hook`: its output, the background start (with `subprocess.Popen` replaced), and exit
  code 0 on an error.
