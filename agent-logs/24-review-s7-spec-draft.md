# Review S7 spec draft

reviewer · anthropic/claude-opus-5-5 · 2026-12-07 12:46 UTC · parent: 15-continuing-a-stalled-plan-from-prior-session.md

**User**

> You are a subagent spawned by another session.
> This is a spec review, not a commit review. Review the uncommitted working-tree changes in `git diff -- docs/`: the specs for slice S7, which the plan now splits into S7a, S7b, S7c and S7d. HEAD is `658c489`; the S5b and S6 specs there are approved, and S7 builds on them. Sonnet builders with fresh context will build each sub-slice from these specs.
>
> What the diff holds:
> - **E1, the post-commit hook:** evidence §7 (rewritten), with `verify --hook`.
> - **E2, explain-back:** examiner §7 (rewritten), with `receipts defend`.
> - **E4, evals:** examiner §8 (rewritten).
> - **E3, `receipts demo`, and E5, `receipts export`:** new in architecture §6, before §7.
> - **Supporting edits:** architecture §1's module list, and the command table's `hook` row.
> - **The plan:** the S7 section, rewritten into four sub-slices and an optional tail.
>
> Note: an S5 builder (Sonnet) is building in the same tree under `src/` and `tests/`. Those files are out of scope, and some of their tests may fail mid-build. For prose width, run only the Markdown cases of `tests/test_conventions.py`.
>
> Check:
> 1. Every contract each sub-slice needs is defined, with no room to guess:
>    - names, types, signatures, and where each lives;
>    - error messages and hints, and the exact output words;
>    - file formats, such as the demo script and the eval cases;
>    - what each test must cover.
>
>    Flag anything a builder would have to stop and ask about.
> 2. Consistency with the committed specs:
>    - S5b's services, output and `find_repo`;
>    - S6's examiner, its views in `domain/exams.py` and `service/exam_records.py`;
>    - `examine_pending`, `start_background_exam` and `command_session`;
>    - the layering of architecture §2: `cli` imports only `service`, `domain`, `errors` and `settings`; `catalog` returns domain types;
>    - the conventions: function names start with a verb, flags have explicit single names, no inline code span breaks across lines, and a failing test lands with its fix.
> 3. Feasibility and safety:
>    - the hook script and its quoting;
>    - the background exam;
>    - the demo's subprocesses, and what it prints, home paths included;
>    - privacy: no home paths or emails beyond `example.com` in output or data;
>    - that every command works without a key.
> 4. Size: whether each new module can stay within 200 lines. Look hardest at `examiner/service.py` with `ask` and `grade` added, `examiner/prompts.py`, `service/defending.py` and `service/demo.py`. Propose splits where they can't.
> 5. Whether the order and the scope of S7a to S7d fit the video script in the plan.
>
> Do not edit anything. Report every finding by severity with the exact fix you propose, nits included, and say "approve" only with zero findings.

→ `shell`

```
command: git log --oneline -3 && git status --short && git diff --stat -- docs/
workdir: ~/projects/proxify-hackathon-2026
```

```
73ace99 feat(evidence): redact secrets and emails from excerpts
9b704f0 feat(domain): add Hit and StoredHit
658c489 docs(specs): settle S6's examiner after probing pydantic-ai 2.79
 M docs/plans/2026-12-06-receipts-build.md
 M docs/specs/2026-12-06-receipts-architecture.md
 M docs/specs/2026-12-06-receipts-evidence.md
 M docs/specs/2026-12-06-receipts-examiner.md
 docs/plans/2026-12-06-receipts-build.md        |  66 ++++++--
 docs/specs/2026-12-06-receipts-architecture.md | 119 ++++++++++++--
 docs/specs/2026-12-06-receipts-evidence.md     |  77 +++++++--
 docs/specs/2026-12-06-receipts-examiner.md     | 213 ++++++++++++++++++++++---
 4 files changed, 425 insertions(+), 50 deletions(-)
```

→ `shell`

```
command: git diff -- docs/
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/docs/plans/2026-12-06-receipts-build.md b/docs/plans/2026-12-06-receipts-build.md
index 5128d8c..5141789 100644
--- a/docs/plans/2026-12-06-receipts-build.md
+++ b/docs/plans/2026-12-06-receipts-build.md
@@ -244,18 +244,60 @@ commands" and its flow test), §7 and §8.
   findings, and CI is green after the owner pushes
 - [ ] **Checkpoint:** all five capabilities work, ready for the owner to try. Push.
 
-### S7 Extensions (day 5 afternoon). Log a new decision whenever a real choice comes up
-
-- [ ] The 19 detectors marked S7 in evidence §3, with the commit detector framework, and the full
-  coverage test (architecture §7)
-- [ ] E1 post-commit hook (evidence §7)
-- [ ] E2 `receipts defend` (examiner §7)
-- [ ] E3 `receipts demo`: `data/demo/` holds Maya's commits as files plus a `script.toml` of steps,
-  and `--pause` waits for Enter between commits
-- [ ] E4 evals (examiner §8), with the results in the README
-- [ ] E5 `receipts export`
-- [ ] E6 `receipts scan` (only if time allows)
-- [ ] E7 free-text goals (only if time allows)
+### S7 Extensions (day 5). Log a new decision whenever a real choice comes up
+
+S7 runs as four slices, in this order, each built and reviewed like the others. They are ordered by
+what the video needs: the hook and `defend` first, the montage's demo and export next, then the
+detectors and the evals. E6 and E7 come only if the day allows.
+
+#### S7a Hook and explain-back. `Decision: D3`, `Decision: D7`
+
+Specs: evidence §7 (E1); examiner §7 (E2); architecture §1–3, §6 and §7.
+
```

… 540 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md, lines 1-769
1: ---
2: status: ready
3: date: 2026-12-06
4: prd: ../prds/receipts.prd.md
5: siblings: ./2026-12-06-receipts-planning.md, ./2026-12-06-receipts-evidence.md, ./2026-12-06-receipts-examiner.md
6: ---
7: 
8: # receipts: architecture
9: 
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
23:   errors.py                ReceiptsError(message, hint), which each layer subclasses where it raises; format_path(), mask_home()
24:   domain/                  pure: types and rules, no IO, no clock (callers pass `today`)
25:     skills.py              Skill, SkillGraph, slug(), Prerequisite, UnknownSkillError
26:     profile.py             Profile, SkillLevel, Goal, GoalKind, LEVEL_NAMES, RepoLink
27:     catalog.py             Catalog, GoalTemplate, Analogue, StepTemplate, Requirement, generic_step(), UnknownGoalError
28:     gap.py                 GapOverrides, Transfer, GapItem, Gap, compute_gap()
29:     path.py                Step, LearningPath, plan_path(); find_step() from S5b
````

… 741 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md, lines 1-687
1: ---
2: status: ready
3: date: 2026-12-06
4: prd: ../prds/receipts.prd.md
5: siblings: ./2026-12-06-receipts-architecture.md, ./2026-12-06-receipts-evidence.md
6: ---
7: 
8: # receipts: the examiner (agent feature)
9: 
10: The examiner reads the code behind a receipt and judges it against the step's rubric. Later it asks
11: the learner to explain that code. It does real work: reading code, grading against a rubric, and
12: writing feedback on that exact code. Its verdicts are typed, grounded in the evidence, and optional:
13: receipts still works when the examiner is down, and says so.
14: 
15: S6 builds the exam: §1 to §6, and `service/examining.py` (§5). `Question`, `Grade`, the
16: questioner, the grader and the rest of explain-back (§7) come with E2 in S7, which settles their
17: contracts first. Every pydantic-ai name and behaviour below was checked by running probes against
18: pydantic-ai 2.79.0, so a builder follows them as written.
19: 
20: ## 1. Contracts (`examiner/schema.py`)
21: 
22: ```python
23: class Citation(BaseModel):
24:     path: str
25:     line: int = Field(ge=1)
26:     quote: str = Field(min_length=3, max_length=160)     # copied exactly from that line
27: 
28: class Verdict(BaseModel):
29:     """The examiner's judgement of one receipt."""
````

… 658 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md
offset: 770
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md, lines 770-1111
770:     `Your receipt counts as evidenced; run receipts exam --pending to try again.`
771: - `receipt STEP`: `: {note}` follows `Exam: {status}` only when the status is `pending`, and a
772:   receipt with a verdict prints its exam block right after the `Exam:` line.
773: - `next`: when `find_last_micro_task` returns one, `Micro-task from {title}: {micro_task}` comes
774:   last, after the five lines or after `Nothing left: …`.
775: 
776: S6 changes what S5b's commands print, because `inline` is the default mode and the tests have no
777: key: each `verify` that issues a receipt runs the exam, which is offline. So under each issued
778: receipt, `verify` adds `Exam pending: examiner offline: ANTHROPIC_API_KEY is not set` and its body,
779: and `receipt` reads `Exam: pending: examiner offline: ANTHROPIC_API_KEY is not set`. S6 updates
780: S5b's flow test, its CliRunner tests, its goldens and its service tests to match.
781: 
782: **S6's flow test** (`tests/cli/test_flow_exam.py`) is set up as S5b's is, and sets a fake key at
783: runtime. The fake examiner, named `fake-examiner`, passes at level 1, citing `app/util.py` line 1
784: with the quote `def add(a: int, b: int) -> int:`, and its micro-task is
785: `Add a docstring to add in app/util.py line 1.`
786: 
787: 1. With `RECEIPTS_LLM_FAULT=timeout` and `RECEIPTS_LLM_TIMEOUT=1`, commit S5b's `app/util.py` and
788:    run `verify`. Each model waits 1 s, inside the run's 3-second limit. It prints
789:    `Receipt: Typed functions and modules (Python 1) · evidenced · {sha[:7]}`, the three hits, then:
790: 
791:    ```text
792:    Exam pending: both models failed: claude-sonnet-5-5 (simulated): timed out after 1 s; claude-haiku-5-5 (simulated): timed out after 1 s
793:    ```
794: 
795: 2. `status` prints `Pending exams: 1`.
796: 3. Without the fault, and with the fake examiner, `exam --pending` prints the receipt line with
797:    `examined`, the hits, `Verdict: pass · level 1 · fake-examiner`,
798:    `Cited app/util.py:1: def add(a: int, b: int) -> int:` and
````

… 313 more lines

→ `grep`

```
pattern: ^## |^### |find_repo|IssuedReceipt|VerifyReport|class |def 
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
```

```
Found 52 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md:
  Line 13: ## 1. Reading git (`evidence/git.py`)

  Line 17: class Commit:

  Line 21: class FileChange:

  Line 24: class GitRepo:

  Line 27:     def discover(cls, start: Path) -> Self                  # `git rev-parse --show-toplevel`; NotAGitRepoError

  Line 28:     def head(self) -> str | None                            # None when the repo has no commits

  Line 29:     def is_ancestor(self, older: str, newer: str) -> bool   # `git merge-base --is-ancestor`

  Line 30:     def remote_url(self) -> str | None                      # `git remote get-url origin`, None on error

  Line 31:     def changes(self, since: str | None) -> Iterator[tuple[Commit, list[FileChange]]]

  Line 32:     def blobs(self) -> BlobReader                           # context manager

  Line 34: class BlobReader:

  Line 35:     def read(self, sha: str, path: str) -> str | None       # None: missing, binary, > 512 KiB, not UTF-8

  Line 112: ## 2. Detector framework (`evidence/detectors/`)

  Line 127: class Match:

```

… 75 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
offset: 1
limit: 225
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md, lines 1-225
1: ---
2: status: ready
3: date: 2026-12-06
4: prd: ../prds/receipts.prd.md
5: siblings: ./2026-12-06-receipts-architecture.md, ./2026-12-06-receipts-planning.md
6: ---
7: 
8: # receipts: git evidence, detectors and receipts
9: 
10: Only committed code counts. A receipt comes from lines a commit added or changed, never from code
11: that was already there and never from the working tree.
12: 
13: ## 1. Reading git (`evidence/git.py`)
14: 
15: ```python
16: @dataclass(frozen=True, slots=True)
17: class Commit:
18:     sha: str; committed_at: datetime; subject: str          # no author name or email is read
19: 
20: @dataclass(frozen=True, slots=True)
21: class FileChange:
22:     commit: Commit; path: str; added: frozenset[int]        # 1-based lines added or changed
23: 
24: class GitRepo:
25:     root: Path
26:     @classmethod
27:     def discover(cls, start: Path) -> Self                  # `git rev-parse --show-toplevel`; NotAGitRepoError
28:     def head(self) -> str | None                            # None when the repo has no commits
29:     def is_ancestor(self, older: str, newer: str) -> bool   # `git merge-base --is-ancestor`
````

… 197 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
offset: 226
limit: 305
```

```
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md, lines 226-530
226: ## 3. Detectors, v1
227: 
228: S5 builds the 29 detectors that Maya's golden path and its overrides need (planning §5). S7
229: builds the other 19 and the commit detector framework. Each table below belongs to one module, and
230: each row names the slice that builds it. A detector takes the default paths, `*.py`, unless its
231: row gives others.
232: 
233: **AST helpers (`syntax.py`):**
234: 
235: - `imports(tree, module) -> bool`: true for `import m`, `import m.x`, `from m import …` and
236:   `from m.x import …`.
237: - `dotted(node) -> str`: a `Name`, an `Attribute`, or the `func` of a `Call`, as `a.b.c`; any
238:   other node gives `""`.
239: - `decorators(node) -> list[str]`: the dotted names of a function's or class's decorators; a
240:   called decorator gives the name of what it calls.
241: - `HTTP_VERBS = {"get", "post", "put", "patch", "delete"}`.
242: - `routes(tree)`: every function or async function with a decorator that calls an attribute
243:   named in `HTTP_VERBS`, such as `@app.get("/")` or `@router.post("/")`.
244: - `scoped(tree) -> Iterator[tuple[ast.AST, str]]`: every node, with the name of its nearest
245:   function or class ancestor in the tree, or `<module>`. So a decorator, a default value or an
246:   annotation belongs to the function it sits on.
247: - `sql_texts(tree) -> Iterator[tuple[ast.Call, str]]`: each call of a method named `execute`,
248:   `executemany` or `executescript` whose first argument is SQL text, with that text. SQL text is a
249:   string constant, or a name that the same function, or else the module, binds exactly once, with
250:   `name = …` or `name: T = …`, to a string constant. An f-string is never SQL text.
251: 
252: **Names.** A call of `X(…)` is a call whose dotted name is `X` or ends in `.X`, so
253: `HTTPException(…)` and `fastapi.HTTPException(…)` both count. A decorator or a base named `X`
254: follows the same rule. An annotation names `X` when it is `X`, or `Annotated[X, …]`.
```

… 277 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md
```

```
Read file ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md, lines 1-465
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

… 436 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/conventions.md
```

````
Read file ~/projects/proxify-hackathon-2026/docs/conventions.md, lines 1-100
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
11:   whole first line is at most 72 characters, and a body follows a blank line, wrapped at 72
12:   characters too.
13:   - Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`, `build`, `perf`.
14:   - Scopes: `cli`, `service`, `domain`, `catalog`, `evidence`, `examiner`, `store`, `data`, `agent`,
15:     `ci`, `deps`, `docs`, `specs`, `plan`, `worklog`, `settings`, `githooks`.
16: - **Decision trailers.** A commit that carries out a decision ends with one `Decision: Dn` line per
17:   decision. `Dn` must already exist in `.worklog/README.md` in that same commit: log it first or
18:   together, never after. `.githooks/commit-msg` checks this.
19: - **No AI attribution (no "Generated with …" line) and no `Co-authored-by` trailers.** How agents
20:   were used is recorded in the work log's "Agent's role" field.
21: - **Identity.** This repo commits with the GitHub noreply address, set in the local git config.
22: - **Hooks.** After cloning, run `git config core.hooksPath .githooks` once.
23: 
24: ## Work log entry
25: 
26: The `decision` skill writes this block into `.worklog/README.md` for each decision. Keep it to
27: about 12 lines: the whole log must stay under 200 lines.
28: 
29: ```markdown
````

… 71 more lines

→ `glob`

```
pattern: src/receipts/**/*.py
path: ~/projects/proxify-hackathon-2026
```

```
~/projects/proxify-hackathon-2026/src/receipts/store/profiles.py
~/projects/proxify-hackathon-2026/src/receipts/store/repos.py
~/projects/proxify-hackathon-2026/src/receipts/store/overrides.py
~/projects/proxify-hackathon-2026/src/receipts/store/__init__.py
~/projects/proxify-hackathon-2026/src/receipts/store/paths.py
~/projects/proxify-hackathon-2026/src/receipts/store/db.py
~/projects/proxify-hackathon-2026/src/receipts/store/store.py
~/projects/proxify-hackathon-2026/src/receipts/__main__.py
~/projects/proxify-hackathon-2026/src/receipts/domain/replan.py
~/projects/proxify-hackathon-2026/src/receipts/domain/path.py
~/projects/proxify-hackathon-2026/src/receipts/domain/progress.py
~/projects/proxify-hackathon-2026/src/receipts/domain/hits.py
~/projects/proxify-hackathon-2026/src/receipts/domain/gap.py
~/projects/proxify-hackathon-2026/src/receipts/domain/__init__.py
~/projects/proxify-hackathon-2026/src/receipts/domain/profile.py
~/projects/proxify-hackathon-2026/src/receipts/domain/skills.py
~/projects/proxify-hackathon-2026/src/receipts/domain/catalog.py
~/projects/proxify-hackathon-2026/src/receipts/service/profiles.py
~/projects/proxify-hackathon-2026/src/receipts/service/planning.py
~/projects/proxify-hackathon-2026/src/receipts/service/__init__.py
~/projects/proxify-hackathon-2026/src/receipts/service/session.py
~/projects/proxify-hackathon-2026/src/receipts/errors.py
~/projects/proxify-hackathon-2026/src/receipts/settings.py
~/projects/proxify-hackathon-2026/src/receipts/cli/path.py
~/projects/proxify-hackathon-2026/src/receipts/cli/gap.py
~/projects/proxify-hackathon-2026/src/receipts/cli/context.py
~/projects/proxify-hackathon-2026/src/receipts/cli/__init__.py
~/projects/proxify-hackathon-2026/src/receipts/cli/render/profiles.py
~/projects/proxify-hackathon-2026/src/receipts/cli/render/plans.py
~/projects/proxify-hackathon-2026/src/receipts/cli/render/__init__.py
```

… 14 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/cli/context.py
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/cli/context.py, lines 1-57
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

… 28 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/pyproject.toml
```

```
Read file ~/projects/proxify-hackathon-2026/pyproject.toml, lines 1-59
1: [project]
2: name = "receipts"
3: version = "0.1.0"
4: description = "A learning path that checks its own homework."
5: readme = "README.md"
6: requires-python = ">=3.13"
7: dependencies = [
8:     "platformdirs>=4.14.9",
9:     "pydantic>=2.14.4",
10:     "pydantic-ai-slim[anthropic]>=2.79.0",
11:     "rich>=15.0.0",
12:     "typer>=0.29.3",
13: ]
14: 
15: [project.scripts]
16: receipts = "receipts.cli:app"
17: 
18: [dependency-groups]
19: dev = [
20:     "mypy>=2.4.1",
21:     "pytest>=9.2.0",
22:     "pytest-cov>=7.1.0",
23:     "ruff>=0.17.6",
24: ]
25: 
26: [build-system]
27: requires = ["uv_build>=0.13.13,<0.14"]
28: build-backend = "uv_build"
29: 
```

… 30 more lines

→ `grep`

```
pattern: ^key|^\[\[step|^skill|^title|^level|proof|detector
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps
include: {python,automation-testing,pytest}*.toml
```

```
Found 44 matches
~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/automation-testing.toml:
  Line 1: skill = "Automation Testing"

  Line 3: [[step]]

  Line 4: level = 1

  Line 5: key = "first-tests"

  Line 6: title = "Your first pytest tests"

  Line 15: proof = [

  Line 16:   { detector = "pytest.test_function", min_hits = 3 },

  Line 19: [[step]]

  Line 20: level = 2

  Line 21: key = "fixtures-parametrize"

  Line 22: title = "Fixtures and parametrize"

  Line 31: proof = [

  Line 32:   { detector = "pytest.fixture" },

  Line 33:   { detector = "pytest.parametrize" },

```

… 61 more lines

→ `grep`

```
pattern: class Progress|done:|done_count|counts|class StepProgress|class PathView
path: ~/projects/proxify-hackathon-2026/src/receipts
```

```
Found 9 matches
~/projects/proxify-hackathon-2026/src/receipts/domain/progress.py:
  Line 47: class StepProgress:

  Line 58: class Progress:

  Line 59:     """Every step's state, the next step, the counts, the minutes and the proven levels."""

  Line 150:     counts = Counter(receipt.proof for receipt in held.values() if receipt.skipped_reason is None)

  Line 151:     return {proof: counts[proof] for proof in Proof}


~/projects/proxify-hackathon-2026/src/receipts/service/planning.py:
  Line 19: class PathView:


~/projects/proxify-hackathon-2026/src/receipts/service/profiles.py:
  Line 119:     """Link the repository around `start`; with `all_history`, every commit counts."""


~/projects/proxify-hackathon-2026/src/receipts/cli/render/profiles.py:
  Line 16:         console.print(f"Linked {root}; every commit counts.")


~/projects/proxify-hackathon-2026/src/receipts/evidence/detectors/run.py:
  Line 19:     """Read a file: its lines as git counts them, and its tree if it is Python that parses."""
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/progress.py
offset: 1
limit: 80
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/domain/progress.py, lines 1-80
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

… 52 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/service/planning.py
offset: 1
limit: 40
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/service/planning.py, lines 1-40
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

… 12 more lines

→ `grep`

```
pattern: ai-engineer-python|kept|carried
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md
```

```
Found 8 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md:
  Line 114: `tomllib` and validated by Pydantic models with `ConfigDict(extra="forbid", frozen=True)`, kept in

  Line 192: | `ai-engineer-python` | role | AI engineer (Python) | ai engineer, llm engineer, python ai engineer | Python 3, AI Engineering 3, OpenAI API 2, Prompt Engineering 2, RAG 2, LangChain 1, FastAPI 2, Docker 1, Git 2 |

  Line 618: **Maya's AI path.** For the goal `ai-engineer-python`, Maya covers Docker and Git, and her path has

  Line 684:     added: tuple[str, ...]; removed: tuple[str, ...]; kept: tuple[str, ...]; carried: tuple[str, ...]

  Line 721:   lists the new path's steps whose keys aren't in `old_keys`, and `kept` those whose keys are, both

  Line 723:   order. With no old keys, every step is added. `carried` lists the new path's steps whose receipt

  Line 755: - `kept` (5): `python:1:typed-functions`, `fastapi:1:first-endpoints`, `python:2:data-and-errors`,

  Line 757: - `carried` (3): `python:1:typed-functions`, `fastapi:1:first-endpoints`,
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md
offset: 610
limit: 160
```

```
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md, lines 610-769
610: so GitHub Actions and PostgreSQL wait on nothing. The discounts are floats: tests compare them with
611: `pytest.approx`, because `0.35 * 1.15` isn't exactly `0.4025`.
612: 
613: With `added = {Kubernetes: 1}` and `removed = {GitHub Actions}` (§4), row 9 goes, and
614: `kubernetes:1:practice-l1`, a generic step of 60 minutes with no dependencies, comes between
615: `jwt:1:tokens` and `redis:1:cache`: still 17 steps, now 744 minutes, 38 days at 20 minutes a day.
616: Kubernetes needs Docker, but Maya covers Docker's level 1.
617: 
618: **Maya's AI path.** For the goal `ai-engineer-python`, Maya covers Docker and Git, and her path has
619: 15 steps and 913 minutes, 46 days at 20 minutes a day:
620: 
621: | # | Key | Minutes | Transfer | Depends on |
622: |---|---|---|---|---|
623: | 1 | `ai-engineering:1:llm-call` | 40 | | |
624: | 2 | `python:1:typed-functions` | 32 | TypeScript L4, 0.2875 | |
625: | 3 | `fastapi:1:first-endpoints` | 27 | Express.js L4, 0.4025 | 2 |
626: | 4 | `openai-api:1:openai-call` | 30 | | |
627: | 5 | `prompt-engineering:1:practice-l1` | 60 | | |
628: | 6 | `rag:1:retrieve-generate` | 60 | | 1 |
629: | 7 | `ai-engineering:2:structured-output` | 60 | | 1 |
630: | 8 | `python:2:data-and-errors` | 43 | TypeScript L4, 0.2875 | 2 |
631: | 9 | `langchain:1:practice-l1` | 60 | | 2 |
632: | 10 | `fastapi:2:validated-input` | 36 | Express.js L4, 0.4025 | 3, 8 |
633: | 11 | `openai-api:2:practice-l2` | 90 | | 4 |
634: | 12 | `prompt-engineering:2:practice-l2` | 90 | | 5 |
635: | 13 | `rag:2:practice-l2` | 90 | | 6, 7 |
636: | 14 | `ai-engineering:3:practice-l3` | 120 | | 7 |
637: | 15 | `python:3:idiomatic-flow` | 75 | | 8 |
638: 
```

… 132 more lines

→ `grep`

```
pattern: ^### D
path: ~/projects/proxify-hackathon-2026/.worklog/README.md
```

```
Found 11 matches
~/projects/proxify-hackathon-2026/.worklog/README.md:
  Line 19: ### D1. Prove progress with committed code, not checkboxes

  Line 35: ### D2. Track proof as a ladder, not a done flag

  Line 50: ### D3. A CLI that runs in the learner's repo, plus a post-commit hook

  Line 63: ### D4. Python 3.13 with uv, ruff, mypy --strict and pytest; standard library first

  Line 77: ### D5. Keep skills.json unchanged and curate an overlay

  Line 95: ### D6. SQLite through the standard library

  Line 108: ### D7. pydantic-ai with typed, grounded output; the LLM is optional

  Line 124: ### D8. Specs first, then a fresh Sonnet session per slice, guarded by tools

  Line 141: ### D9. Fix every finding before a slice closes, and let tools enforce it

  Line 156: ### D10. Order the path core first, in waves, and replan by fingerprint

  Line 171: ### D11. Keep home paths and tokens off every screen, table and log
```

→ `grep`

```
pattern: ^def test_|parametrize
path: ~/projects/proxify-hackathon-2026/tests/test_conventions.py
```

```
Found 10 matches
~/projects/proxify-hackathon-2026/tests/test_conventions.py:
  Line 34: def test_every_markdown_file_wraps_its_prose() -> None:

  Line 40: def test_every_python_file_stays_within_its_line_cap() -> None:

  Line 46: @pytest.mark.parametrize(

  Line 79: def test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest(

  Line 85: @pytest.mark.parametrize(

  Line 90: def test_commit_lists_are_exempt_only_in_the_work_log(path: str, expected: list[str]) -> None:

  Line 94: @pytest.mark.parametrize(

  Line 104: def test_the_starter_kit_is_exempt_and_nothing_near_it(path: str, expected: list[str]) -> None:

  Line 108: def test_the_work_log_keeps_the_width_rule_for_every_other_line() -> None:

  Line 112: def test_a_module_is_reported_above_the_line_cap_only() -> None:
```

→ `shell`

```
command: uv run --locked pytest -q tests/test_conventions.py -k "markdown or width or commit_lists or starter_kit or work_log" -p no:cacheprovider
workdir: ~/projects/proxify-hackathon-2026
```

```
................................                                         [100%]
```

→ `shell`

```
command: wc -l src/receipts/evidence/git.py src/receipts/evidence/_diff.py src/receipts/cli/context.py src/receipts/cli/__init__.py src/receipts/catalog/loader.py src/receipts/domain/hits.py; git log --oneline 658c489..HEAD
workdir: ~/projects/proxify-hackathon-2026
```

```
error: Permission denied: shell
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/evidence/git.py
offset: 150
```

```
Read file ~/projects/proxify-hackathon-2026/src/receipts/evidence/git.py, lines 150-184
150:         result = self._run("remote", "get-url", "origin", check=False)
151:         return _keep_network_address(result.stdout.strip()) if result.returncode == 0 else None
152: 
153:     def is_ancestor(self, older: str, newer: str) -> bool:
154:         """Return whether `older` is `newer` or one of its ancestors; an unknown commit is not."""
155:         return self._run("merge-base", "--is-ancestor", older, newer, check=False).returncode == 0
156: 
157:     def changes(self, since: str | None) -> Iterator[tuple[Commit, list[FileChange]]]:
158:         """Return the commits after `since`, or all of HEAD, oldest first, with added lines."""
159:         revisions = "HEAD" if since is None else f"{since}..HEAD"
160:         result = self._run("log", *_LOG_ARGS, revisions, "--", options=("-c", "core.quotepath=off"))
161:         return parse_log(result.stdout)
162: 
163:     def blobs(self) -> BlobReader:
164:         """Return a context manager that reads committed files and ends its git process on exit."""
165:         _require_git()
166:         return BlobReader(
167:             subprocess.Popen(
168:                 ["git", "cat-file", "--batch"],
169:                 cwd=self.root,
170:                 stdin=subprocess.PIPE,
171:                 stdout=subprocess.PIPE,
172:                 stderr=subprocess.DEVNULL,
173:             )
174:         )
175: 
176: 
177: def _keep_network_address(url: str) -> str | None:
178:     """Drop the credentials of a URL, keep an scp-style address, and drop anything local."""
```

… 6 more lines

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

→ `grep`

```
pattern: git.conventional_commit
path: ~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps
include: *.toml
```

```
Found 2 matches
~/projects/proxify-hackathon-2026/src/receipts/data/catalog/steps/git.toml:
  Line 16:   { detector = "git.conventional_commit", min_hits = 5 },

  Line 33:   { detector = "git.conventional_commit", min_hits = 15 },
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
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
offset: 530
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md, lines 530-599
530: ## 7. Post-commit hook (`service/hooks.py`, E1)
531: 
532: ```python
533: def install_hook(session: Session, profile: Profile, start: Path, *, force: bool) -> HookChange
534: def uninstall_hook(session: Session, profile: Profile, start: Path) -> HookChange | None
535: 
536: @dataclass(frozen=True, slots=True)
537: class HookChange:
538:     repo: RepoLink; hook: Path; chained: bool    # chained: post-commit.local was kept or restored
539: ```
540: 
541: - Both find the linked repository around `start` with `find_repo` (§6). The hooks folder is
542:   `GitRepo.hooks_dir()`, a new method that runs `git rev-parse --git-path hooks` in the root and
543:   resolves its answer against the root, so `core.hooksPath` is respected. The hook is
544:   `post-commit` in that folder; `install_hook` creates the folder when it is missing.
545: - The hook is this script, with each value passed through `shlex.quote`, written as UTF-8 and made
546:   executable (`0o755`):
547: 
548:   ```sh
549:   #!/bin/sh
550:   # receipts post-commit hook
551:   [ -x "$(dirname "$0")/post-commit.local" ] && "$(dirname "$0")/post-commit.local" "$@"
552:   {python} -m receipts --home {home} --profile {handle} verify --hook --repo {root} || true
553:   ```
554: 
555:   `{python}` is `sys.executable`, `{home}` is `settings.home`, and `{root}` is the repository's
556:   root, all absolute: the file lives in `.git`, never in a commit or on screen. The chain line is
557:   always there, and does nothing without a `post-commit.local`.
558: - `install_hook` writes the hook when there is none, or when the one there carries the marker line
````

… 41 more lines

**Verdict: fix first.** 4 blockers, 18 major, 18 minor, and 12 nits, the last grouped into one line. Gates: I ran the Markdown cases of `tests/test_conventions.py` as you asked, and all 32 passed. I didn't run the other gates, because the S5 builder is still working in the tree.

**Blockers**
1. `arch:826`: the demo's `.py` files under `src/receipts/data/demo/files/` break three gates: ruff (S101 on the test file's `assert`s), mypy (strict can't find `fastapi`) and `test_architecture` (a module with no layer row). Fix: put each file's text in `script.toml`, as `[[step.file]] path = "…" text = """…"""`, with no `data/demo/files/`.
2. `arch:839-856`: `--no-llm` skips the only `verify` after `tests/test_util.py` (it's marked `llm = true`), so the demo can never issue the third receipt its test expects. Fix: drop `llm = true` from that `verify`; with `EXAM_MODE=off` the fault does nothing.
3. `arch:828-833`: `service/demo.py` prints `# {say}` and `$ …`, which breaks architecture §3 (no print outside `cli/render`). Fix: `run_demo(script, folder: Path | None, *, no_llm: bool, show: Callable[[str], None], wait: Callable[[], None]) -> Path`. The CLI supplies `show` and `wait`, and flushes stdout before each subprocess.
4. `ev:541-556`: `hooks_dir()` respects `core.hooksPath`, so a tracked folder (this repo uses `.githooks`) or a shared global folder gets a hook full of absolute home paths. That contradicts "never in a commit". Fix: refuse any hooks folder outside the git dir: `ReceiptsError(f"{format_path(dir)} is outside .git: core.hooksPath points there.", "Unset core.hooksPath for this repository, or install the hook yourself.")`, and test it.

**Major**
5. `ev:552`, `examiner:383`: `python -m receipts` runs with the practice repo as cwd, so a committed `receipts.py` or `receipts/` there shadows the package and runs it. Fix: `{python} -P -m receipts` in the hook, in `start_background_exam` and in the demo.
6. `ev:582-590`: `failure_exit` can't produce the one-line `receipts: {message}` format, and `verify()` has no way to treat `inline` as `background`. Fix: `command_session(ctx, *, hook: bool = False)` (terse line, exit 0) and `verify(..., background: bool = False)`.
7. `ev:570,578`: when `uninstall_hook` returns `None`, the CLI has no root for `No receipts hook in {root}.` Fix: always return `HookChange`, with a new field `removed: bool`.
8. `arch:806-858`: E3's contracts are undefined. Fix:
   - `DemoStep(say: str | None, env: Mapping[str, str], llm: bool, run: tuple[str, ...] | None, commit: str | None, files: tuple[DemoFile, ...])`.
   - `{what}` reads `receipts {run[0]}` or `git {subcommand}`.
   - `{n}` counts script steps from 1, skipped ones included; `wait` runs before `say`, and only for steps that run.
   - Give the exact `init` arguments, `tests/test_util.py`'s text and the `say` lines.
9. `arch:806`: if `cli/demo.py` goes through `command_session`, `open_session` creates the learner's own home and database. Fix: split out `handle_errors(ctx)`, which `command_session` wraps, and have `demo` use only that.
10. `arch:813,831`: the demo's git inherits the learner's environment.
    - A set `GIT_DIR` would point the demo's `git add` and `commit` at another repository.
    - Global hooks, `commit.gpgsign` and init templates all apply.
    - `git init` prints its absolute path.

    Fix: drop every `GIT_*` variable and set `GIT_CONFIG_GLOBAL=os.devnull` and `GIT_CONFIG_NOSYSTEM=1` for every child; run `git init -q`; capture git's output and pass its stderr through `mask_home` on failure.
11. `examiner:506-510`: "its runner" is undefined. Fix: `def run_agent[D, O](agent: Agent[D, O], prompt: str, deps: D, settings: Settings) -> Answer[O]`, where `Answer[O]` holds `output`, `model`, `failure` and `failed_models`, and `examine`, `ask` and `grade` wrap it.
12. `examiner:530,557`: proof levels can move backwards.
    - `defend` accepts an evidenced receipt whose exam is still pending; a later exam then turns DEFENDED into EXAMINED, or into REJECTED.
    - Defending a defended receipt again overwrites its passing grade with a fail.

    Fix: `examine_receipt` keeps DEFENDED (a `not_evidence` still rejects). `start_defense` raises `ReceiptsError(f"{title} is already defended.")`.
13. `examiner:555-558`: `finish_defense` saves `start.receipt`, which is stale when the background exam finished during the answer, so the verdict is lost. Fix: read the receipt again by step key, and set only `defense_json` and `proof`.
14. `examiner:579`, `arch:582-585`: nothing defines how `receipt STEP` gets the defence. Fix:
    - `DefenseView(question: str, answer: str, grade: GradeView | None)` in `domain/exams.py`.
    - `read_defense`, `view_question`, `view_grade` and `view_defense` in `service/exam_records.py`.
    - `ReceiptDetail.defense: DefenseView | None = None`.
15. `examiner:562`: "prints its results the same way" names no header, and `No exams pending.` is wrong when defences are pending. Fix: print `Defence for {title} ({skill} {level}):` and then the grade block; when neither is pending, print `No exams or defences pending.`
16. S7c, `ev:222-224`: commit hits have `path=""` and line 0, but `Citation.line` is ≥1. So the Git steps' exams always fail, `defend`'s template finds no focus line, and `receipt` prints `:0`. Fix: give commit hits lines 1–1 with `added=(1,)`, and specify how `verify`, `receipt`, `export` and `defend` show one: `commit {sha[:7]}: {subject}`.
17. `plan:328`: with the hook installed, the hook's run has already scanned the commit, so the `receipts verify` after it in the video shows nothing new. Fix: change the 1:15 row to "the hook prints a receipt; `receipts receipt 1` shows the verdict the background exam wrote".
18. `plan:277-296`: the evals table is in the video's montage, but S7d comes after S7c, which the video doesn't use. Fix: swap them (S7c evals, S7d detectors), so the owner's API run happens earlier.
19. `arch:869-883`: Rich will read `[…]` as markup and hard-wrap long lines, breaking the portfolio's links. Fix: in `render`, `console.print(md, markup=False, highlight=False, soft_wrap=True)`.
20. `examiner:582`, `ev:594`, `arch:855`: these specified behaviours have no test:
    - `render_grade_prompt`'s exact lines;
    - each `defend` output (asked by a model, the template, pass, partial, a failure);
    - `exam --pending` grading defences, and `receipt`'s defence block;
    - the stale-save re-read (13) and the DEFENDED rule (12);
    - the `hook install` and `uninstall` output;
    - the end-to-end test calling `post-commit.local`;
    - a home path with a space and a `'`, and mode `0o755`;
    - the demo stopping on a failed command.
21. `examiner/service.py` will pass 200 lines once `examine`, `describe_failure` (10 rows plus the group), the log, the runner, `ask` and `grade` are all in it. Fix: move `describe_failure` and the log line to `examiner/failures.py` now, before S6 is built, and update §1 and §3; the blind catch stays in `service.py`.
22. `examiner:622-624`: `tests/conftest.py` removes the key variables at import, so the eval tests always skip. Fix: conftest keeps the removed keys, and an `eval` fixture puts them back with `monkeypatch` when `RECEIPTS_RUN_EVALS=1`.

**Minor**
23. `examiner:462`: `GradeView.outcome` is a plain `str`. Fix: `class GradeMark(StrEnum): PASS, PARTIAL, FAIL`. That avoids a clash with `GradeOutcome`, and for a failure `feedback=""` and `missed=()`.
24. `examiner:501`: `QUESTION: {question}` would print the model object. Fix: `f"QUESTION: {ctx.question.question}"`, add `FOCUS: {path}:{line}: {quote}`, and replace any `</answer>` inside the answer.
25. Answers have no deterministic injection guard. Fix: `guard_grade(grade, injection_suspected(answer lines))` in `guard.py`: a pass becomes a fail with a fixed feedback, mirroring `guard_verdict`.
26. `examiner:471`: `validate_question` doesn't check that the focus is a `+` line. Fix: add the problem `f"{path}:{line} is not a line they wrote"`.
27. The spec doesn't say how `exam_mode` affects `defend`. Fix: state that `defend` ignores it, because it is an explicit request.
28. `defend` can sit silent for up to 3× the timeout. Fix: the CLI prints `Asking the examiner for a question…` and `Grading your answer…` before each call.
29. `arch:870-878`, `export`:
    - `{done}` is undefined; make it DONE plus SKIPPED steps.
    - Spell outcomes as `needs work`, and collapse whitespace in reasoning.
    - `--out` overwrites, and a missing parent folder raises a `ReceiptsError`.
    - It needs a goal, and prints no panel.
30. `arch:892`: `github_repo` doesn't start with a verb; rename it `parse_github_repo`. `plan:268` cites evidence §6 for it, so move both definitions beside `build_permalink`.
31. Architecture §8 and `pyproject`:
    - add `"evals"` to mypy's `files`;
    - add `service/demo.py` with `["S603", "S607"]`;
    - drop `service/hooks.py`'s entry, since it no longer runs git.
32. `arch:829`: the printed command hides the fault. Fix: print `$ RECEIPTS_LLM_FAULT=timeout RECEIPTS_LLM_TIMEOUT=3 receipts verify`, and drop inherited `RECEIPTS_*` except the two model variables.
33. `arch:853`: `export` runs after the goal change, so the Automation Testing receipt drops out of the portfolio. Fix: export before `profile goal set`.
34. The demo shows neither the hook nor `defend`. Record that choice as a ruling, or add a `hook install` step.
35. Two quick commits start two `exam --pending` runs that examine the same receipts. Fix: a non-blocking `flock` on `home/exam.lock` in `exam --pending`.
36. `examiner:613-628`, evals:
    - share `build_context`'s core instead of duplicating it;
    - define `run_cases(...) -> list[CaseResult]` and `render_table`;
    - a bad case raises `ValueError` naming its file;
    - the tests go in `tests/evals/`, per the conventions' mirror rule.
37. `service/defending.py` will be near 200 lines. Fix: move `build_template_question` to `exam_records.py`, with the views from 14.
38. `plan:253`: S7a (E1 plus E2) is about twice S5b's size. Fix: split it, E1 and E2 as separate slices.
39. The plan has no ruling 25 for this spec round. Also:
    - S7a should carry D2 (defended is a new rung of the proof ladder);
    - S7b's D3 should be D11 (export's and the demo's privacy rules);
    - the spec lists miss examiner §1, §2, §5 and §6, evidence §4, and architecture §8.
40. Rulings: restate ruling 23 (explicit single flag names) for `--hook`, `--force`, `--repo`, `--pause`, `--no-llm`, `--dir` and `--out`, and name the render modules for these commands: `render/hooks.py`, `render/demo.py`, `render/exports.py`.

**Nits**
41. Twelve small fixes:
    - `ev:538`: define `chained` as "a `post-commit.local` exists afterwards".
    - `ev:578`: write `{format_path(root)}`.
    - `ev:588`: say that usage errors exit 2 and `|| true` covers them.
    - `ev:591`: the hook adds about 1–2 s, because pydantic-ai is imported.
    - `examiner:543`: rewrap the short line.
    - Pick one spelling, "Defense", in output to match `Defense` and `defense_json`.
    - `examiner:604-610`: the example should read `added = [1, 2]` with a matching note, and an injected case expects `needs_work` or `not_evidence`.
    - Remove the self-references `examiner:613` "(examiner §5)" and `arch:889` "(architecture §6)".
    - Say that the new instruction constants drop the `> ` and join with `\n`.
    - `arch:837`: add a blank line after the code fence.
    - Make `Defense` frozen, pass the answer through `mask_home`, and join answer lines with `\n`.
    - The `exam` row in the command table should mention defences, and state `--hook --no-exam` and one hook per repository.

**Counts:** blocker 4 · major 18 · minor 18 · nit 12.

**User**

> The planner rewrote the S7 specs to fix all 52 findings. Re-review `git diff -- docs/` from the top: E1, E2, E3/E5 and E4 were rewritten whole. HEAD is still `658c489`, plus whatever the S5 builder has committed since; ignore its `src/` and `tests/`.
>
> Two changes reach into S6, which is specced but not built:
> - **Examiner §5:** a shared `Answer[O]` and `run_agent(make_agent, prompt, deps, settings)`, with `describe_failure` and `log_failure` moved to `examiner/failures.py`, so `service.py` stays under 200 lines once E2 lands (your #11 and #21).
> - **Examiner §1 and §5:** `make_context` in `examiner/context.py`, shared by `build_context` and the evals (#36); `-P` in `start_background_exam` (#5); `examine_pending`'s `flock` (#35); and `tests/conftest.py` keeping `REMOVED_KEYS` (#22). The plan's S6 boxes now name them.
>
> Fixes by finding:
> - **Blockers 1–4:**
>   - the demo files' text lives in `script.toml` as `[[step.file]]`;
>   - the demo's third `verify` is no longer `llm = true`;
>   - `run_demo(..., show, wait)`, with no print in the service;
>   - hooks folders outside `.git` are refused, with the exact error.
> - **#5:** `-P` in the hook, the background exam and the demo.
> - **#6:** `command_session(ctx, *, hook=False)` and `verify(..., background=False)`.
> - **#7:** `HookChange.changed`, and uninstall always returns one.
> - **#8:** the contracts:
>   - `DemoFile`, `DemoStep`, `load_demo_script` and `run_demo`;
>   - `{n}` and `{what}`;
>   - when `wait` and `say` run;
>   - the exact `init` and steps, and `tests/test_util.py`'s text.
>
>   The `say` lines are explicitly left to the builder, one short sentence each.
> - **#9:** `handle_errors(ctx)`, split out of `command_session`.
> - **#10:** the children's environment: no `GIT_*`, `GIT_CONFIG_GLOBAL=os.devnull`, `GIT_CONFIG_NOSYSTEM=1`, `git init -q`, git's output captured and masked.
> - **#11:** `run_agent`.
> - **#12:** proofs never move down: `examine_receipt` keeps DEFENDED, and "is already defended".
> - **#13:** `finish_defense` re-reads the receipt by step key.
> - **#14:** `DefenseView`, `read_defense`, `view_question`, `view_grade`, `view_defense`, and `ReceiptDetail.defense`.
> - **#15:** the `Defense for …` header, and `No exams or defenses pending.`
> - **#16:** commit hits on line 1 with `added=(1,)`, shown as `commit {sha[:7]}: {excerpt}`; this is in evidence §2.
> - **#17:** video row 1:15.
> - **#18:** evals now come before the detectors (S7d before S7e).
> - **#19:** export's `console.print(..., markup=False, highlight=False, soft_wrap=True)`.
> - **#20:** the listed tests.
> - **#21:** `failures.py`.
> - **#22:** `REMOVED_KEYS` and `eval_keys`. Evals run with `pytest -m eval`, since `pyproject` already registers the marker and its `addopts` leaves it out.
> - **#23:** `GradeMark`.
> - **#24:** `QUESTION`/`FOCUS`, and `</answer>` neutralised.
> - **#25:** `guard_grade`.
> - **#26:** the `+` line rule.
> - **#27:** `defend` ignores `exam_mode`.
> - **#28:** the progress lines.
> - **#29:** export's `{done}`, outcomes, whitespace, `--out`, goal, and no panel.
> - **#30:** `parse_github_repo` and `build_commit_link` are in evidence §6.
> - **#31:** mypy `files` gains `evals`; per-file ignores for `demo.py`; `hooks.py`'s ignore is gone.
> - **#32:** the env is shown, and the inherited `RECEIPTS_*` are dropped.
> - **#33:** `export` runs before the goal change.
> - **#34:** ruling 25 records why the demo shows neither the hook nor `defend`.
> - **#35:** the `flock`.
> - **#36:** `make_context`, `run_cases`, `render_table`, `ValueError`, and `tests/evals/`.
> - **#37:** `build_template_question` moved to `exam_records.py`.
> - **#38:** S7 is now five slices: hook, defend, demo and export, evals, detectors.
> - **#39:** ruling 25, the trailers (S7b D2 and D7; S7c D3 and D11) and the specs lists.
> - **#40:** flags in ruling 25, and the render modules named.
> - **#41:** all twelve nits.
>
> Check each fix against the text, look for anything the rewrite broke, and approve only with zero findings.

→ `shell`

```
command: git log --oneline -5 && git status --short && git diff --stat -- docs/ pyproject.toml
workdir: ~/projects/proxify-hackathon-2026
```

```
99365a9 feat(evidence): detect pytest tests, fixtures and parametrization
f6c5139 feat(evidence): detect FastAPI and REST API code
2af4652 feat(evidence): detect Python language features
4801a2d feat(evidence): add the detector framework and its AST helpers
73ace99 feat(evidence): redact secrets and emails from excerpts
 M docs/plans/2026-12-06-receipts-build.md
 M docs/specs/2026-12-06-receipts-architecture.md
 M docs/specs/2026-12-06-receipts-evidence.md
 M docs/specs/2026-12-06-receipts-examiner.md
M  src/receipts/evidence/detectors/__init__.py
A  src/receipts/evidence/detectors/databases.py
A  src/receipts/evidence/detectors/sql.py
A  tests/evidence/detectors/test_databases.py
A  tests/evidence/detectors/test_sql.py
?? src/receipts/evidence/detectors/infra.py
?? src/receipts/evidence/detectors/notes.py
?? src/receipts/evidence/detectors/services.py
?? tests/evidence/detectors/test_infra.py
?? tests/evidence/detectors/test_notes.py
?? tests/evidence/detectors/test_services.py
?? tests/evidence/test_coverage.py
 docs/plans/2026-12-06-receipts-build.md        | 107 +++++--
 docs/specs/2026-12-06-receipts-architecture.md | 194 +++++++++++--
 docs/specs/2026-12-06-receipts-evidence.md     | 111 +++++++-
 docs/specs/2026-12-06-receipts-examiner.md     | 380 +++++++++++++++++++++----
 4 files changed, 695 insertions(+), 97 deletions(-)
```

→ `shell`

```
command: git diff -- docs/specs/2026-12-06-receipts-examiner.md
workdir: ~/projects/proxify-hackathon-2026
```

````
diff --git a/docs/specs/2026-12-06-receipts-examiner.md b/docs/specs/2026-12-06-receipts-examiner.md
index bc86301..a2efccc 100644
--- a/docs/specs/2026-12-06-receipts-examiner.md
+++ b/docs/specs/2026-12-06-receipts-examiner.md
@@ -69,6 +69,11 @@ An `ExamRecord` comes from an outcome with a verdict, whose `model` is never `No
 can't import `examiner` (architecture §2), so the service hands it views from `domain/exams.py`
 instead (§5).
 
+`make_context(skill: str, template: StepTemplate, evidence: Sequence[Excerpt]) -> ExamContext`, in
+`examiner/context.py`, builds the agents' deps: the template's level, title, objective and rubric,
+the evidence, and `injection_suspected(evidence)` (§4). `build_context` (§5) and the evals (§8)
+both use it.
+
 ## 2. Agents (`examiner/agents.py`) and prompts (`examiner/prompts.py`)
 
 ```python
@@ -206,10 +211,20 @@ three gaps; otherwise the verdict unchanged.
 
 ```python
 def examine(ctx: ExamContext, settings: Settings, *, agent: Agent[ExamContext, Verdict] | None = None) -> ExamOutcome
-def describe_failure(error: Exception, settings: Settings) -> str
+
+@dataclass(frozen=True, slots=True)
+class Answer[O]:                                         # what one agent run gave
+    output: O | None; model: str | None; failure: str | None; failed_models: tuple[str, ...] = ()
+
+def run_agent[D, O](make_agent: Callable[[], Agent[D, O]], prompt: str, deps: D, settings: Settings) -> Answer[O]
+
+def describe_failure(error: Exception, settings: Settings) -> str        # examiner/failures.py
+def log_failure(error: Exception, failure: str, settings: Settings) -> None
````

… 438 more lines

→ `shell`

```
command: git diff -- docs/specs/2026-12-06-receipts-evidence.md docs/specs/2026-12-06-receipts-architecture.md
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/docs/specs/2026-12-06-receipts-architecture.md b/docs/specs/2026-12-06-receipts-architecture.md
index 9cde64f..1b4a46b 100644
--- a/docs/specs/2026-12-06-receipts-architecture.md
+++ b/docs/specs/2026-12-06-receipts-architecture.md
@@ -31,15 +31,17 @@ src/receipts/
     replan.py              PlanInputs, plan_inputs(), describe_change() (planning spec §7)
     hits.py                Hit, StoredHit: what detectors find and what the store keeps; build_permalink(), number_lines() from S5b
     receipts.py            ExamStatus, Receipt, view_receipts() (§5), from S5b
-    exams.py               VerdictOutcome, CitedLine, VerdictView, ExamView: what the CLI shows of an exam, from S6
+    exams.py               VerdictOutcome, CitedLine, VerdictView, ExamView: what the CLI shows of an exam, from S6; QuestionView, GradeView from E2
+    demo.py                DemoStep: one step of the demo's script (E3)
   catalog/                 packaged data to domain types, validated with Pydantic, cached with functools.cache
     loader.py              build_graph(), build_catalog(); cached load_graph(), load_catalog(); exports CatalogError
     _read.py               CatalogError, read_file(), find_skill(), require_unique(): the readers' shared helpers, private to the package
     _schema.py             the Pydantic models of the TOML files, private to the package
     _steps.py              build_steps(): the step files' rules, private to the package
     _version.py            hash_toml_files(): the catalog's version, private to the package
+    demo.py                load_demo_script(): the demo's script (E3)
   evidence/                git to hits
-    git.py                 GitRepo, Commit, FileChange, BlobReader, NotAGitRepoError
+    git.py                 GitRepo, Commit, FileChange, BlobReader, NotAGitRepoError; GitRepo.hooks_dir() from E1
     detectors/__init__.py  imports every detector module; re-exports the framework, run_file(), run_commit()
     detectors/framework.py Match, FileContext, Detector, CommitDetector, REGISTRY, COMMIT_REGISTRY, detector(), commit_detector()
     detectors/syntax.py    the shared AST helpers: imports(), dotted(), routes(), scoped(), sql_texts(), …
@@ -49,13 +51,15 @@ src/receipts/
     redact.py              redact()
     match.py               requirements_met(), pick_evidence()
   examiner/                the LLM (pydantic-ai)
-    schema.py              Citation, Verdict, Excerpt, ExamContext, ExamOutcome, ExamRecord; Question, Grade from E2
-    agents.py              model_settings(), build_examiner(); the questioner and grader from E2
```

… 369 more lines

→ `shell`

```
command: git diff -- docs/plans/2026-12-06-receipts-build.md
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/docs/plans/2026-12-06-receipts-build.md b/docs/plans/2026-12-06-receipts-build.md
index 5128d8c..69f4d1d 100644
--- a/docs/plans/2026-12-06-receipts-build.md
+++ b/docs/plans/2026-12-06-receipts-build.md
@@ -223,15 +223,16 @@ and flow test) and §7.
 Specs: examiner §1–6 and §9; evidence §6 (step 7); architecture §1–4, §6 ("What S6 adds to the
 commands" and its flow test), §7 and §8.
 
-- [ ] `examiner/schema.py`, `prompts.py`, `agents.py` (with the banner off), `grounding.py`
-  (`check_citations`, `validate_verdict`), `guard.py` (`injection_suspected`, `guard_verdict`),
-  `faults.py` (`build_fault_models`) and `service.py` (`examine`, `describe_failure`), and
+- [ ] `examiner/schema.py`, `context.py` (`make_context`), `prompts.py`, `agents.py` (with the
+  banner off), `grounding.py` (`check_citations`, `validate_verdict`), `guard.py`
+  (`injection_suspected`, `guard_verdict`), `faults.py` (`build_fault_models`), `failures.py`
+  (`describe_failure`, `log_failure`) and `service.py` (`Answer`, `run_agent`, `examine`), and
   `Settings.find_missing_key`, with every test in examiner §9; `tests/conftest.py` removes the two
-  key variables as it is imported
+  key variables as it is imported and keeps them in `REMOVED_KEYS`
 - [ ] `domain/exams.py` (`VerdictOutcome`, `CitedLine`, `VerdictView`, `ExamView`),
-  `service/exam_records.py` and `service/examining.py`, with their tests (examiner §5 and §9);
-  `verify` examines inline, starts the background exam, or defers with `--no-exam` (evidence §6,
-  step 7), tested for each case
+  `service/exam_records.py` and `service/examining.py`, with `examine_pending`'s lock, and their
+  tests (examiner §5 and §9); `verify` examines inline, starts the background exam, or defers with
+  `--no-exam` (evidence §6, step 7), tested for each case
 - [ ] `cli/exam.py` (`receipts exam [STEP] [--pending] [--quiet]`), `verify --no-exam`, and
   `cli/render/exams.py`: the exam block in `verify`, `exam` and `receipt`, and `next`'s micro-task
   line; a CliRunner test for each, with the fake examiner and with faults
@@ -244,18 +245,74 @@ commands" and its flow test), §7 and §8.
   findings, and CI is green after the owner pushes
```

… 109 more lines

→ `grep`

```
pattern: steps:|def templates|class StepTemplate|key:|def step_key|skill_id
path: ~/projects/proxify-hackathon-2026/src/receipts/domain/catalog.py
```

```
Found 7 matches
~/projects/proxify-hackathon-2026/src/receipts/domain/catalog.py:
  Line 34:     key: str

  Line 65: class StepTemplate:

  Line 68:     skill_id: int

  Line 70:     key: str

  Line 86:         skill_id=skill.id,

  Line 114:     steps: Mapping[tuple[int, int], tuple[StepTemplate, ...]] = field(default_factory=dict)

  Line 131:     def templates(self, skill: Skill, level: int) -> tuple[StepTemplate, ...]:
```

→ `grep`

```
pattern: usage|AgentRunResult
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md
```

```
Found 2 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md:
  Line 258:    already caps a run at three requests, and a fallback attempt doesn't count as one, so no usage

  Line 716:   `result.usage.requests - 1` (`usage` is a property of `AgentRunResult` in 2.79), or 0 for a
```

→ `grep`

```
pattern: def usage|def response|failed_attempts
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/run.py
```

```
Found 4 matches
~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/run.py:
  Line 823:     def usage(self) -> _usage.RunUsage:

  Line 1329:     def response(self) -> _messages.ModelResponse:

  Line 1338:     def usage(self) -> _usage.RunUsage:

  Line 1487:     def usage(self) -> _usage.RunUsage:
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/run.py
offset: 1300
limit: 50
```

```
Read file ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/run.py, lines 1300-1349
1300: 
1301:         Args:
1302:             output_tool_return_content: The return content of the tool call to set in the last message.
1303:                 This provides a convenient way to modify the content of the output tool call if you want to continue
1304:                 the conversation and want to set the response to the output tool call. If `None`, the last message will
1305:                 not be modified.
1306: 
1307:         Returns:
1308:             List of new messages.
1309:         """
1310:         return self.all_messages(output_tool_return_content=output_tool_return_content)[self._new_message_index :]
1311: 
1312:     def new_messages_json(self, *, output_tool_return_content: str | None = None) -> bytes:
1313:         """Return new messages from [`new_messages`][pydantic_ai.agent.AgentRunResult.new_messages] as JSON bytes.
1314: 
1315:         Args:
1316:             output_tool_return_content: The return content of the tool call to set in the last message.
1317:                 This provides a convenient way to modify the content of the output tool call if you want to continue
1318:                 the conversation and want to set the response to the output tool call. If `None`, the last message will
1319:                 not be modified.
1320: 
1321:         Returns:
1322:             JSON bytes representing the new messages.
1323:         """
1324:         return _messages.ModelMessagesTypeAdapter.dump_json(
1325:             self.new_messages(output_tool_return_content=output_tool_return_content)
1326:         )
1327: 
1328:     @property
```

… 22 more lines

**Loaded .venv/lib/python3.13/site-packages/pydantic_ai/AGENTS.md**

Instructions from: ~/projects/proxify-hackathon-2026/.venv/lib/python3.13/site-packages/pydantic_ai/AGENTS.md
<!-- braindump: rules extracted from PR review patterns -->

# pydantic_ai_slim/pydantic_ai/ Guidelines

For non-trivial changes to this package, also read [Pydantic AI Slim Architecture](../../agent_docs/pydantic-ai-slim.md). For anything that adds to, edits, or renders message history, instructions or tools, also read [Message History & Prompt Caching](../../agent_docs/message-history-and-caching.md).

## API Design

<!-- rule:587 -->
- Add capability flags to model profile classes instead of inline `isinstance()` checks — prevents scattered feature detection logic — Centralizing feature support as boolean flags (e.g., `bedrock_supports_prompt_caching`) in profile classes makes capability detection maintainable and prevents duplicating provider/model type checks across usage sites.
<!-- rule:716 -->
- Configure provider-specific API features in `Provider.model_profile()`, not in model profile functions — model profiles should contain only intrinsic model characteristics — Keeps provider-agnostic model traits separate from provider-specific API behaviors, enabling models to work consistently across different providers
<!-- rule:264 -->
- Store provider-specific metadata in structured `provider_details` or `provider_metadata` fields, not in `id`, `content`, or `args` — Prevents semantic field overloading and enables consistent provider behavior interpretation while keeping main fields normalized across providers
<!-- rule:17 -->
- In `_otel_*.py` modules, implement only spec-defined features — no custom additions from internal concepts or other standards — Prevents spec drift and ensures compatibility with external tooling that expects standard-compliant telemetry data
<!-- rule:266 -->
- Store provider metadata (`provider_details`, `provider_name`, `id`, `signature`) in dedicated `provider_metadata` fields, not encoded in string fields — Prevents data loss during JSON serialization/deserialization cycles across storage, UI exchange, and provider round-trips — structured metadata survives where encoded strings lose type information
<!-- rule:987 -->
- Extend `WrapperToolset` for cross-cutting toolset behavior — don't modify base classes or individual toolset implementations — Composable wrappers (like `ApprovalRequiredToolset`, `DeferredLoadingToolset`) apply features to any toolset without coupling or duplication

## Type System

<!-- rule:185 -->
- End exhaustive `if`/`elif` chains with `else: assert_never(value)` for typed unions — Catches unhandled union variants at type-check time when unions are extended, preventing runtime errors from missing cases
<!-- rule:60 -->
- Avoid `Any` type annotations — use `Union`, `Protocol`, `TypeVar`, or schema-derived types for precision — Precise types catch bugs at type-check time and improve IDE autocomplete; when `Any` is unavoidable due to external constraints, document expected structure in docstrings
<!-- rule:238 -->
- Use `TypedDict` or dataclass instead of `dict[str, Any]` when structure is known — Enables static type checking, eliminates `cast()` calls, provides runtime validation, and self-documents expected structure

## Code Style

<!-- rule:552 -->
- Consolidate methods with duplicated logic using helpers, delegation, or type overloads — Reduces maintenance burden and prevents bugs from divergent implementations of the same control flow
<!-- rule:41 -->
- Order required fields before optional fields in dataclasses — Python requires non-default args before defaults — This prevents syntax errors since Python's dataclass implementation enforces that fields without defaults must precede fields with defaults

## General

<!-- rule:40 -->
- Use keyword-only params (place `*` after first 1-2 positional args) for optional/config parameters — Prevents breakage when adding parameters and eliminates positional argument confusion in functions with multiple optional parameters
<!-- rule:71 -->
- Prefix provider-specific fields with `{provider}_` in `ModelSettings` subclasses and profiles — prevents confusion about which provider supports which parameters — Clear provider namespacing prevents users from assuming a field works across providers when it's actually provider-specific, reducing API misuse
<!-- rule:894 -->
- Consolidate `try`/`except` blocks catching the same exception into one block — reduces duplication and simplifies control flow — When multiple operations throw the same exception type with similar handling logic, merging the try blocks prevents code duplication and makes error handling easier to maintain and update consistently.


<!-- /braindump -->

## Framing tags

- Render every framework tag that goes into prompt text (`<system>`, `<pyai:tool_result>`, `<pyai:context>`, …) with `_framing.frame()` (or `frame_tags()` around a body that isn't a string), never a hand-built string. The body goes in as written, with no marker attribute. Text from a user, tool or file that resembles a frame gets a note from `prepare_messages`, never an escape. See "One voice tag" in `agent_docs/message-history-and-caching.md`. `tests/test_framing.py` fails on hand-built tag literals and non-snake_case tag names.
- A new core data frame is a private `_framing.framework_tag(name)` constant (rendered as `<pyai:name>`) added to `_framing.DATA_FRAME_TAGS`, so copies of it get lookalike notes. Don't add values to `DataTag`: it stays the public set `wrap()` accepts for extensions, and core itself writes only `'assistant_thinking'` of it. `'system'` is the only voice tag. Code outside core, Pydantic AI Harness included, uses the public `pydantic_ai.framing` module instead: it registers each of its tags once at module level with `register_tag()` and renders them with `wrap()`, which escapes the body. Keep `pydantic_ai.framing` to `wrap`, `open_tag`, `close_tag`, `neutralize_tags`, `register_tag`, `DataTag` and `RegisteredTag`; its rendering functions take data tags only and refuse `'system'`, which only core renders, through the private `_framing` functions. The tag constants stay private.


→ `grep`

```
pattern: [Dd]efence
path: ~/projects/proxify-hackathon-2026/docs
```

```
Found 2 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md:
  Line 415: | `receipts receipt STEP` | One receipt: hits with excerpts, a permalink if the remote is GitHub, and from S6 and S7 the verdict and defence. |


~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md:
  Line 203: This is defence in depth, deterministic and independent of the LLM. When the guard fires and the
```

→ `grep`

```
pattern: personas|exam.lock|fcntl|handle_errors|REMOVED_KEYS
path: ~/projects/proxify-hackathon-2026
include: *.{md,py}
```

```
Found 11 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md:
  Line 74:     context.py             Options, command_session(), handle_errors() from E3: settings, the session, and error handling

  Line 870: - The CLI goes through `handle_errors(ctx)`, split out of `command_session`, which wraps it: the

  Line 885:    `tests/personas.py`; only the first has a `say`.


~/projects/proxify-hackathon-2026/tests/conftest.py:
  Line 20: from tests.personas import MAYA_SKILLS


~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md:
  Line 401:   `fcntl.flock(..., LOCK_EX | LOCK_NB)` on `settings.home / "exam.lock"`, held until it returns.

  Line 724:   removes (§9) in `REMOVED_KEYS`. An `eval_keys` fixture puts them back with `monkeypatch`, skips

  Line 789: keeps them in `REMOVED_KEYS` for the evals (§8).


~/projects/proxify-hackathon-2026/tests/cli/test_flow.py:
  Line 8: from tests.personas import MAYA_SKILLS


~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md:
  Line 231:   key variables as it is imported and keeps them in `REMOVED_KEYS`

  Line 282:   `handle_errors`, `receipts demo` with `cli/render/demo.py`, and its tests, the whole demo run

```

… 3 more lines

→ `shell`

```
command: uv run --locked pytest -q tests/test_conventions.py -k "markdown or width or commit_lists or starter_kit or work_log" -p no:cacheprovider
workdir: ~/projects/proxify-hackathon-2026
```

```
................................                                         [100%]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md
offset: 806
limit: 160
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md, lines 806-965
806:    `Micro-task from Typed functions and modules: Add a docstring to add in app/util.py line 1.`
807: 
808: **E3: `receipts demo [--dir D] [--pause] [--no-llm]`** (`service/demo.py`, `cli/demo.py`,
809: `cli/render/demo.py`). The demo replays Maya's week in a sandbox, for judges and for the video. It
810: never touches the learner's own home, database or repositories.
811: 
812: ```python
813: @dataclass(frozen=True, slots=True)
814: class DemoFile:                                          # domain/demo.py
815:     path: str; text: str
816: 
817: @dataclass(frozen=True, slots=True)
818: class DemoStep:
819:     say: str | None; env: Mapping[str, str]; llm: bool
820:     run: tuple[str, ...] | None; commit: str | None; files: tuple[DemoFile, ...]
821: 
822: def load_demo_script() -> tuple[DemoStep, ...]           # catalog/demo.py, cached
823: def run_demo(script: Sequence[DemoStep], folder: Path | None, *, no_llm: bool,
824:              show: Callable[[str], None], wait: Callable[[], None]) -> Path   # service/demo.py
825: ```
826: 
827: - **Script.** `data/demo/script.toml` holds the steps; `catalog/demo.py` reads it with `tomllib`
828:   and validates it with a private Pydantic model. The file is a list `step`. Each has an optional
829:   `say`, an optional `env` table of strings, an optional `llm` flag (default `false`), and exactly
830:   one of `run`, a receipts command's arguments, or `commit`, a message, with a list `file` of
831:   `{path, text}` tables. The texts live in the script, not as `.py` files in the package, so no
832:   gate reads them as code. A script that breaks these rules raises `CatalogError`.
833: - **Sandbox.** `folder` defaults to a new folder from `tempfile.mkdtemp(prefix="receipts-demo-")`;
834:   `run_demo` returns it. Inside, `home/` is the demo's receipts home and `repo/` is Maya's
````

… 132 more lines

→ `grep`

```
pattern: Windows|macOS|Linux
path: ~/projects/proxify-hackathon-2026/docs
include: *.md
```

```
Found 2 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-planning.md:
  Line 195: | `platform-engineer` | role | Platform engineer | devops engineer, sre, infrastructure engineer | Linux 3, Bash 2, Docker 3, Kubernetes 2, Terraform 2, GitHub Actions 3, AWS 2, Grafana 1, Git 3 |


~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md:
  Line 376:    once in a Linux container (Debian arm64, non-root user, fresh clone): format, lint, types, 188
```

**Verdict: fix first.** I re-read the whole `docs/` diff. Most of the 52 fixes hold, but the rewrite left four major problems, eleven minor ones and eight nits. Gates: I re-ran the Markdown cases of `tests/test_conventions.py`, and all 32 passed. I didn't run the other gates, because the S5 builder still has uncommitted work in `src/` and `tests/`.

**Major**
1. `examiner:398-405`: the exam lock fails both ways.
   - It drops exams. The first background run lists the pending receipts when it starts. A second commit's run then hits the lock and exits with an error, so that receipt stays pending until the learner runs `exam --pending` by hand.
   - It covers too little. `grade_pending_defenses` runs outside the lock, so two runs can grade the same defense twice.

   Fix: a blocking `LOCK_EX`, with no error, held by a service context manager such as `hold_exam_lock(settings)` in `service/examining.py`. `cli/exam.py` takes it around both the exams and the defenses for `--pending`.
2. `examiner:653`: the CLI can't print `Asking the examiner for a question…` after the panel. `start_defense` returns the view only after `ask` has finished. Fix: split it in two:
   - `find_defense(session, profile, step_text) -> DefenseTarget`, holding the view, step, receipt and hits, with the four errors;
   - `ask_defense(session, target) -> DefenseStart`.

   The CLI prints the panel, then the "Asking" line, then calls `ask_defense`.
3. `examiner:626-631`: `finish_defense` reads the receipt again, but a background exam may have rejected it meanwhile. A pass would then lift REJECTED to DEFENDED, which breaks the rule that only new code answers a rejection. Fix: a pass raises the proof only from evidenced or examined. A rejected receipt keeps its proof and saves the defense.
4. `examiner:712-717`: `run_cases` can't use `run_agent`, because `Answer` doesn't carry the request count. So it has to rebuild the runner, with a second blind `except`, and it has no place for the test's `FunctionModel`. Fix:
   - `Answer` gains `requests: int = 0`, set from `result.usage.requests`;
   - `run_cases(cases, settings, *, make_agent: Callable[[], Agent[ExamContext, Verdict]] | None = None)` calls `run_agent`.

**Minor**
5. `examiner:477-485`: `QuestionOutcome` and `GradeOutcome` repeat `Answer[O]`. Fix: drop both. `ask` returns `Answer[Question]` and `grade` returns `Answer[Grade]`, and `view_grade` takes `Answer[Grade]`.
6. `fcntl` makes receipts POSIX-only, which no spec says. Fix: state macOS and Linux only, in architecture §1 and ruling 25; the hook is `/bin/sh` anyway.
7. `ev:551`: `--absolute-git-dir` is wrong for a linked worktree, whose hooks live in the common git folder, and the spec names no method for it. Fix: add `GitRepo.common_dir()` (`git rev-parse --git-common-dir`, resolved) and compare against it.
8. `examiner:659`: `Grading your answer…` prints before `No answer given.` when the answer is blank. Fix: the CLI prints it only for an answer that isn't blank.
9. `examiner:602-604`: the spec doesn't give the answer `Excerpt`'s fields. Fix: `Excerpt("answer", "", 1, lines, frozenset(range(1, len(lines) + 1)))`.
10. `examiner:707`: `load_cases` returns bare tuples. Fix: a frozen `EvalCase(name: str, context: ExamContext, expected: Literal["pass", "needs_work", "not_evidence"])`.
11. Three things the spec doesn't yet say about commit hits:
    - the template question would read `In  line 1 you wrote: …`;
    - export's `Evidence` line for a commit hit has no form;
    - whether `receipt` still prints the numbered excerpt after `commit {sha[:7]}: {excerpt}`.

    Fix: evidence §2 fixes all three (for example `In commit {sha[:7]} you wrote: …`), and S7e's box names them.
12. `arch:34-82`: the module list is stale. Fix: add
    - `GradeMark` and `DefenseView` to `domain/exams.py`, and `DemoFile` to `domain/demo.py`;
    - E2's five functions to `service/exam_records.py`;
    - the `hook` keyword to `cli/context.py`;
    - `render/hooks.py`, `render/demo.py` and `render/exports.py`;
    - `evals/cases.py` and `evals/examiner.py`.
13. `arch:833-864,895`, the demo:
    - say that `run_demo` creates a `folder` that is missing;
    - a failed git command's stderr is the error's `hint=`, through `mask_home`;
    - the `# tests/test_util.py` line is a label, not part of the file, as in S5b's files.
14. E2 replaces S6's `No exams pending.` (`arch:753`). Fix: note the change there, and add to S7b's box the update to S6's test and golden.
15. `arch:925`: Rich still replaces `:name:` emoji codes when `markup=False`. Fix: add `emoji=False`.

**Nits**
16. `arch:415` still spells "defence". The rest of the docs say "defense".
17. `DefenseStart.asked_by` repeats `shown.asked_by`; drop the field.
18. Ruling 25:
    - "A proof never moves down" needs "except that an exam's `not_evidence` rejects".
    - "every child flag" should read "every new flag".
19. `examiner:592`: neutralise `</answer>` in any case, with `re.IGNORECASE`.
20. `arch:852`: "step 6's `verify`" means item 6 of Maya's week, not the `{n}` that counts script steps. Write "item 6".
21. The plan's spec lists are short:
    - S7a: add examiner §5 and architecture §7.
    - S7b: add evidence §4 and architecture §7.
    - S7d: add examiner §5 and §9, and architecture §7.
    - S7e: add architecture §6 and examiner §7.
22. `examiner:667`: the spec doesn't say how far the grade block is indented under `Defense for …:`.
23. Two scope notes:
    - Export says "the active profile"; write "the profile, `--profile` or the active one".
    - State that `demo` ignores the global `--home`.

**Counts:** blocker 0 · major 4 · minor 11 · nit 8.

**User**

> The planner fixed your 23 round-2 findings. Re-review `git diff -- docs/`. The S5 builder's commits and files under `src/` and `tests/` are still out of scope.
>
> Fixes by finding:
> - **#1, the exam lock.** `hold_exam_lock(settings)` is a context manager in `service/examining.py` with a blocking `LOCK_EX`. `cli/exam.py` holds it around all of `exam`'s work, so a second run waits and picks up what is still pending. From E2 the lock also covers `grade_pending_defenses`. `examine_pending` no longer raises.
> - **#2, `defend`'s order.** `find_defense(...) -> DefenseTarget` raises the four errors, then the CLI prints the panel and the "Asking" line, then calls `ask_defense(session, target) -> DefenseStart`.
> - **#3, rejections.** A pass lifts the proof to DEFENDED only from evidenced or examined. A receipt rejected meanwhile stays REJECTED and keeps the defense.
> - **#4, `run_cases`.** `Answer.requests` is new, filled from `result.usage.requests`. `run_cases(..., make_agent=None)` goes through `run_agent`.
> - **#5, outcome types.** `QuestionOutcome` and `GradeOutcome` are gone: `ask` returns `Answer[Question]`, `grade` returns `Answer[Grade]`, and `view_grade` takes `Answer[Grade]`.
> - **#6, platforms.** Architecture §1 says macOS and Linux only, and so does ruling 25.
> - **#7, worktrees.** The hooks folder is now checked against `GitRepo.common_dir()` (`--git-common-dir`).
> - **#8.** `Grading your answer…` prints only for an answer that isn't blank.
> - **#9.** The answer `Excerpt` is spelled out.
> - **#10.** A frozen `EvalCase`.
> - **#11, commit hits.** Evidence §2 now gives the forms for `verify`, `receipt` (no numbered excerpt), `export` and the template question (`In commit {commit} you wrote: …`). E2's template has that second form, and S7e's box names all four.
> - **#12.** The module list is updated.
> - **#13, the demo.** `run_demo` creates a missing folder. The git stderr is now the `hint`. The test file's first line is marked as a label. The demo ignores the global `--home` (#23).
> - **#14.** `No exams pending.` becomes `No exams or defenses pending.` from E2, and S7b's box updates S6's test and golden.
> - **#15.** `emoji=False`.
> - **Nits:**
>   - "defense" is used throughout;
>   - `DefenseStart` no longer carries a duplicate `asked_by`; it holds `target`;
>   - ruling 25's wording is fixed;
>   - `</answer>` is matched case-insensitively;
>   - "item 6";
>   - the specs lists are complete;
>   - the grade block's indentation under "Defense for" is stated;
>   - export uses `--profile` or the active profile.
>
> Check each fix against the text, look for anything the fixes broke, and approve only with zero findings.

→ `shell`

```
command: git diff -- docs/specs/2026-12-06-receipts-examiner.md
workdir: ~/projects/proxify-hackathon-2026
```

````
diff --git a/docs/specs/2026-12-06-receipts-examiner.md b/docs/specs/2026-12-06-receipts-examiner.md
index bc86301..b2beb14 100644
--- a/docs/specs/2026-12-06-receipts-examiner.md
+++ b/docs/specs/2026-12-06-receipts-examiner.md
@@ -69,6 +69,11 @@ An `ExamRecord` comes from an outcome with a verdict, whose `model` is never `No
 can't import `examiner` (architecture §2), so the service hands it views from `domain/exams.py`
 instead (§5).
 
+`make_context(skill: str, template: StepTemplate, evidence: Sequence[Excerpt]) -> ExamContext`, in
+`examiner/context.py`, builds the agents' deps: the template's level, title, objective and rubric,
+the evidence, and `injection_suspected(evidence)` (§4). `build_context` (§5) and the evals (§8)
+both use it.
+
 ## 2. Agents (`examiner/agents.py`) and prompts (`examiner/prompts.py`)
 
 ```python
@@ -206,10 +211,21 @@ three gaps; otherwise the verdict unchanged.
 
 ```python
 def examine(ctx: ExamContext, settings: Settings, *, agent: Agent[ExamContext, Verdict] | None = None) -> ExamOutcome
-def describe_failure(error: Exception, settings: Settings) -> str
+
+@dataclass(frozen=True, slots=True)
+class Answer[O]:                                         # what one agent run gave
+    output: O | None; model: str | None; failure: str | None; failed_models: tuple[str, ...] = ()
+    requests: int = 0                                    # result.usage.requests; 0 for a failure
+
+def run_agent[D, O](make_agent: Callable[[], Agent[D, O]], prompt: str, deps: D, settings: Settings) -> Answer[O]
+
+def describe_failure(error: Exception, settings: Settings) -> str        # examiner/failures.py
````

… 458 more lines

→ `shell`

```
command: git diff -U1 -- docs/specs/2026-12-06-receipts-architecture.md docs/specs/2026-12-06-receipts-evidence.md docs/plans/2026-12-06-receipts-build.md
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/docs/plans/2026-12-06-receipts-build.md b/docs/plans/2026-12-06-receipts-build.md
index 5128d8c..e21e7df 100644
--- a/docs/plans/2026-12-06-receipts-build.md
+++ b/docs/plans/2026-12-06-receipts-build.md
@@ -225,11 +225,12 @@ commands" and its flow test), §7 and §8.
 
-- [ ] `examiner/schema.py`, `prompts.py`, `agents.py` (with the banner off), `grounding.py`
-  (`check_citations`, `validate_verdict`), `guard.py` (`injection_suspected`, `guard_verdict`),
-  `faults.py` (`build_fault_models`) and `service.py` (`examine`, `describe_failure`), and
+- [ ] `examiner/schema.py`, `context.py` (`make_context`), `prompts.py`, `agents.py` (with the
+  banner off), `grounding.py` (`check_citations`, `validate_verdict`), `guard.py`
+  (`injection_suspected`, `guard_verdict`), `faults.py` (`build_fault_models`), `failures.py`
+  (`describe_failure`, `log_failure`) and `service.py` (`Answer`, `run_agent`, `examine`), and
   `Settings.find_missing_key`, with every test in examiner §9; `tests/conftest.py` removes the two
-  key variables as it is imported
+  key variables as it is imported and keeps them in `REMOVED_KEYS`
 - [ ] `domain/exams.py` (`VerdictOutcome`, `CitedLine`, `VerdictView`, `ExamView`),
-  `service/exam_records.py` and `service/examining.py`, with their tests (examiner §5 and §9);
-  `verify` examines inline, starts the background exam, or defers with `--no-exam` (evidence §6,
-  step 7), tested for each case
+  `service/exam_records.py` and `service/examining.py`, with `hold_exam_lock`, and their
+  tests (examiner §5 and §9); `verify` examines inline, starts the background exam, or defers with
+  `--no-exam` (evidence §6, step 7), tested for each case
 - [ ] `cli/exam.py` (`receipts exam [STEP] [--pending] [--quiet]`), `verify --no-exam`, and
@@ -246,14 +247,73 @@ commands" and its flow test), §7 and §8.
 
-### S7 Extensions (day 5 afternoon). Log a new decision whenever a real choice comes up
+### S7 Extensions (day 5). Log a new decision whenever a real choice comes up
 
-- [ ] The 19 detectors marked S7 in evidence §3, with the commit detector framework, and the full
```

… 504 more lines

→ `shell`

```
command: uv run --locked pytest -q tests/test_conventions.py -k "markdown or width or commit_lists or starter_kit or work_log" -p no:cacheprovider
workdir: ~/projects/proxify-hackathon-2026
```

```
................................                                         [100%]
```

→ `grep`

```
pattern: active one, as Markdown|Cited \{path\}|CI must be green|focus_line`\.$|\{path\}:\{line\}`, and
path: ~/projects/proxify-hackathon-2026/docs
```

```
Found 4 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md:
  Line 770:     `Cited {path}:{line}: {quote}` for each citation; `Strengths: …` and `Gaps: …`, each joined by

  Line 930: active one, as Markdown: to


~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md:
  Line 648:    indented by two spaces, the question, `{path}:{line}`, and `focus_line`.


~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md:
  Line 40: 4. **Push.** The owner approves the push; every push asks first. CI must be green before the next
```

→ `grep`

```
pattern: def hold_exam_lock|holds no excerpt|common_dir|^26\. |GitRepo.hooks_dir\(\) from E1
path: ~/projects/proxify-hackathon-2026/docs
```

```
Found 5 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md:
  Line 558:   `GitRepo.common_dir()`, a new method that runs `git rev-parse --git-common-dir` and resolves


~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md:
  Line 45:     git.py                 GitRepo, Commit, FileChange, BlobReader, NotAGitRepoError; GitRepo.hooks_dir() from E1

  Line 966: - The portfolio holds no excerpt, no home path and no email: only titles, links and verdicts.


~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md:
  Line 361: def hold_exam_lock(settings: Settings) -> AbstractContextManager[None]


~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md:
  Line 498: 26. **Process, day 4:** the owner approved working through the night. A slice goes on once the
```

**Verdict: fix first.** All 23 round-2 fixes hold, but this round adds six findings: one major, two minor and three nits. Gates: the Markdown cases of `tests/test_conventions.py` pass again, 32 of 32. I didn't run the other gates; the S5 builder's work in `src/` and `tests/` is still out of scope.

**Major**
1. `plan:498-502`, the new ruling 26, contradicts the rest of the plan. It lets the next slice start before CI has run. But step 4 at `plan:40` says "CI must be green before the next slice starts", and every slice's "Done when" box requires CI green after the owner pushes. A builder working overnight can't satisfy both. It is also a real process choice, which the work log should carry. Fix:
   - Amend step 4 to read: "CI must be green before the next slice starts; while the owner is away (ruling 26), the local gates stand in, and CI checks the backlog before S8."
   - Log the choice as `D12`, and keep the "CI green" box as each slice's close condition.

**Minor**
2. A commit hit's citation still prints `:1` in two places that evidence §2 doesn't cover:
   - the exam block's `Cited {path}:{line}: {quote}` (`arch:770`);
   - `defend`'s focus line `{path}:{line}` (`examiner:648`), whether the examiner or the template asks.

   Fix: evidence §2 adds that a citation with an empty path shows as `commit {sha[:7]}`, in both places. S7e's box names the exam block and `defend`'s focus line.
3. `arch:966` says the portfolio "holds no excerpt", but evidence §2's commit-hit line in `export` prints `{excerpt}`, the commit's subject. Fix: "no code excerpt, no home path and no email; a commit hit shows its redacted subject".

**Nits**
4. `examiner:361` declares `hold_exam_lock(...) -> AbstractContextManager[None]`, but the idiom the specs use elsewhere (`open_session`, architecture §6) is `@contextmanager def hold_exam_lock(settings: Settings) -> Iterator[None]`. Write it that way.
5. `arch:45` and S7a's box name `GitRepo.hooks_dir()` but not `GitRepo.common_dir()`, which `ev:558` adds. Add it to both.
6. `arch:930`: the line `active one, as Markdown: to` breaks early; rewrap the paragraph.

**Counts:** blocker 0 · major 1 · minor 2 · nit 3.

**User**

> The planner fixed your six round-3 findings. Check them in `git diff -- docs/ .worklog/`:
> 1. Step 4 of "How a slice is run" now reads: "…CI must be green before the next slice starts; while the owner is away (ruling 26), the local gates stand in, and CI checks the backlog before S8." Each slice's "CI green" box stays its close condition. D12 is in the work log, now at 196 lines, and ruling 26 points to it.
> 2. Evidence §2: a citation with an empty path shows as `commit {sha[:7]}` in the exam block's `Cited` line and in `defend`'s focus line. S7e's box names both.
> 3. The portfolio line now reads "no code excerpt, no home path and no email: only titles, links, verdicts, and a commit hit's redacted subject".
> 4. `hold_exam_lock` is now declared as `@contextmanager def hold_exam_lock(settings: Settings) -> Iterator[None]`.
> 5. `GitRepo.common_dir()` is in architecture §1's module list and in S7a's box.
> 6. The E5 paragraph is rewrapped.
>
> Approve the S7 spec only if nothing is left.

→ `shell`

```
command: git diff -U2 -- .worklog/ docs/plans/
workdir: ~/projects/proxify-hackathon-2026
```

```
diff --git a/.worklog/README.md b/.worklog/README.md
index 44b3308..44ed7f6 100644
--- a/.worklog/README.md
+++ b/.worklog/README.md
@@ -182,3 +182,15 @@ that carries it out, and each such commit ends with a `Decision: Dn` trailer. To
 - **Looking back:**
 
+### D12. Build through the night on local gates, and push in the morning
+
+- **When:** day 4 · **Area:** process
+- **Context:** pushes and spec edits wait for the sleeping owner; the deadline can't lose a night.
+- **Options considered:** stop overnight; push without the owner; go on and push later.
+- **Choice:** a slice starts once the one before is approved and the local gates, CI's commands,
+  pass. Pushes and spec edits wait; a spec fix becomes a plan ruling until the morning.
+- **Why:** the git hooks guard every commit. Trade-off: CI sees the night's work only later.
+- **Agent's role:** the planner proposed it; the owner approved and asked for continuous work.
+- **Commits:**
+- **Looking back:**
+
 ## Anything else
diff --git a/docs/plans/2026-12-06-receipts-build.md b/docs/plans/2026-12-06-receipts-build.md
index 5128d8c..16eaef6 100644
--- a/docs/plans/2026-12-06-receipts-build.md
+++ b/docs/plans/2026-12-06-receipts-build.md
@@ -39,5 +39,6 @@ is Mon 7 Dec, and day 5 is Tue 8 Dec.
    reviewer runs again on the fixes. The loop ends when the reviewer approves with no findings.
 4. **Push.** The owner approves the push; every push asks first. CI must be green before the next
-   slice starts. The next commit fills in the work log's "Commits" lines.
+   slice starts; while the owner is away (ruling 26), the local gates stand in, and CI checks the
+   backlog before S8. The next commit fills in the work log's "Commits" lines.
```

… 141 more lines

→ `grep`

```
pattern: commit \{sha\[:7\]\}|def hold_exam_lock|common_dir|no code excerpt|active one
path: ~/projects/proxify-hackathon-2026/docs
```

```
Found 10 matches
~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md:
  Line 227: - `verify` and `receipt` show `commit {sha[:7]}: {excerpt}` instead of

  Line 233: - A citation with an empty path shows as `commit {sha[:7]}` instead of `{path}:{line}`, in the

  Line 560:   `GitRepo.common_dir()`, a new method that runs `git rev-parse --git-common-dir` and resolves


~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md:
  Line 45:     git.py                 GitRepo, Commit, FileChange, BlobReader, NotAGitRepoError; GitRepo.hooks_dir(), common_dir() from E1

  Line 461: def load_profile(session: Session, handle: str | None) -> Profile          # None: the active one

  Line 462: def list_profiles(session: Session) -> tuple[list[Profile], str | None]    # by handle; the active one

  Line 930: active one, as Markdown: to stdout, or to FILE, overwriting it, with `Wrote {format_path(FILE)}.`

  Line 966: - The portfolio holds no code excerpt, no home path and no email: only titles, links, verdicts,


~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md:
  Line 362: def hold_exam_lock(settings: Settings) -> Iterator[None]


~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md:
  Line 260: - [ ] `GitRepo.hooks_dir` and `common_dir`, `service/hooks.py` (`install_hook`, `uninstall_hook`),
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
offset: 222
limit: 16
```

```
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md, lines 222-237
222: `run_commit` (from S7) yields one `Hit` for each commit detector whose `matches(subject)` is true:
223: `path=""`, both lines 1, `symbol` the commit's sha, `excerpt` the redacted subject and
224: `added=(1,)`. Line 1 lets the examiner cite the subject, since a `Citation` starts at line 1.
225: Commit hits show differently:
226: 
227: - `verify` and `receipt` show `commit {sha[:7]}: {excerpt}` instead of
228:   `{path}:{lines} · {detector}`, and `receipt` prints no numbered excerpt and no permalink after
229:   it.
230: - `export`'s evidence line reads ``- Evidence: commit [`{sha[:7]}`]({commit link}): {excerpt}``,
231:   with the link only for a GitHub remote.
232: - `defend`'s template question reads `In commit {commit} you wrote: …` (examiner §7).
233: - A citation with an empty path shows as `commit {sha[:7]}` instead of `{path}:{line}`, in the
234:   exam block's `Cited` line and in `defend`'s focus line, whoever asked the question.
235: 
236: ## 3. Detectors, v1
237: 
[Output truncated. Continue reading with offset: 238]
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md
offset: 926
limit: 44
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md, lines 926-969
926: fails stops the demo with its message; and a `GIT_DIR` set in the environment changes nothing.
927: 
928: **E5: `receipts export [--out FILE]`** (`service/exporting.py`, `cli/export.py`,
929: `cli/render/exports.py`). `export` writes the profile's proof portfolio, for `--profile` or the
930: active one, as Markdown: to stdout, or to FILE, overwriting it, with `Wrote {format_path(FILE)}.`
931: printed instead. A FILE whose folder doesn't exist raises
932: `ReceiptsError(f"{format_path(FILE.parent)} doesn't exist.")`. It needs a goal (`require_goal`),
933: refreshes the path, and prints no panel. The render prints the text with
934: `console.print(text, markup=False, highlight=False, emoji=False, soft_wrap=True)`, so Rich neither
935: reads its brackets as markup, nor its `:name:` codes as emoji, nor wraps its links.
936: 
937: ```markdown
938: # Proof portfolio: {handle}
939: 
940: Goal: {goal title} · path revision {n} · exported {today}
941: 
942: {done} of {total} steps done. Proof: claimed {a} · evidenced {b} · examined {c} · defended {d} · rejected {e}
943: 
944: ## {position}. {title} ({skill} {level}) · {proof}
945: 
946: - Commit: [`{sha[:7]}`]({commit link})
947: - Evidence: [`{path}:{lines}`]({permalink}) · {detector description}
948: - Exam: {outcome} at level {level}, by {model}: {reasoning}
949: - Defense: {mark}, graded by {graded_by}
950: - Skipped: {reason}
951: 
952: ## Still to do
953: 
954: - {position}. {title} ({skill} {level})
````

… 16 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md
offset: 352
limit: 14
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-examiner.md, lines 352-365
352:     step: Step; receipt: Receipt; hits: tuple[StoredHit, ...]; exam: ExamView
353:     # the receipt as saved after the exam, and the hits it was examined on
354: 
355: def build_context(session: Session, step: Step, hits: Sequence[StoredHit]) -> ExamContext
356: def examine_receipt(session: Session, step: Step, receipt: Receipt,
357:                     hits: Sequence[StoredHit]) -> ExamResult
358: def examine_step(session: Session, profile: Profile, step_text: str) -> tuple[PathView, ExamResult]
359: def examine_pending(session: Session, profile: Profile) -> tuple[PathView, tuple[ExamResult, ...]]
360: def start_background_exam(settings: Settings, handle: str) -> None
361: @contextmanager
362: def hold_exam_lock(settings: Settings) -> Iterator[None]
363: ```
364: 
365: - `read_record` parses `verdict_json` with `ExamRecord.model_validate_json`, or returns `None`
[Output truncated. Continue reading with offset: 366]
````

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.worklog/README.md
offset: 170
```

```
Read file ~/projects/proxify-hackathon-2026/.worklog/README.md, lines 170-196
170: 
171: ### D11. Keep home paths and tokens off every screen, table and log
172: 
173: - **When:** day 4 · **Area:** privacy
174: - **Context:** the video and session logs go public; a home path names me and a token grants access.
175: - **Options considered:** crop them by hand; mask them on screen only; keep them out at every edge.
176: - **Choice:** the last. Paths show and store as `~/…`, remotes keep no credentials or local paths,
177:   and an unexpected error prints a message and a hint, with the traceback only under `--debug`.
178: - **Why:** the rules forbid personal data, and a path in a public video can't be taken back.
179:   Trade-off: a second blind `except`, at the CLI's boundary.
180: - **Agent's role:** the spec review found three leaks; the agent chose to close them at the edges.
181: - **Commits:** `0470323`, `02d21b0`, `bfe3f76`, `833717c`, `771dafe`, `d135b3b`, `3d0bace`, `fa47ec3`, `7ddd24f`, `dc6cca9`
182: - **Looking back:**
183: 
184: ### D12. Build through the night on local gates, and push in the morning
185: 
186: - **When:** day 4 · **Area:** process
187: - **Context:** pushes and spec edits wait for the sleeping owner; the deadline can't lose a night.
188: - **Options considered:** stop overnight; push without the owner; go on and push later.
189: - **Choice:** a slice starts once the one before is approved and the local gates, CI's commands,
190:   pass. Pushes and spec edits wait; a spec fix becomes a plan ruling until the morning.
191: - **Why:** the git hooks guard every commit. Trade-off: CI sees the night's work only later.
192: - **Agent's role:** the planner proposed it; the owner approved and asked for continuous work.
193: - **Commits:**
194: - **Looking back:**
195: 
196: ## Anything else
```

→ `shell`

```
command: uv run --locked pytest -q tests/test_conventions.py -k "markdown or width or commit_lists or starter_kit or work_log" -p no:cacheprovider
workdir: ~/projects/proxify-hackathon-2026
```

```
................................                                         [100%]
```

**Verdict: fix first.** All six round-3 fixes hold, but adding D12 leaves one minor finding: the work log has no room for another decision. The Markdown cases of `tests/test_conventions.py` pass again, 32 of 32. I didn't run the other gates, since `src/` and `tests/` are still out of scope.

**The six fixes:**
1. Step 4 at `plan:40` now carries the exception for ruling 26, and each slice's "CI green" box stays its close condition. Ruling 26 points to D12, which is logged in the usual format.
2. `ev:233-234` shows an empty-path citation as `commit {sha[:7]}`, in both the `Cited` line and `defend`'s focus line. S7e's box names both.
3. `arch:966-967` reads "no code excerpt", and adds a commit hit's redacted subject.
4. `examiner:361-362` declares `@contextmanager def hold_exam_lock(settings: Settings) -> Iterator[None]`.
5. `common_dir()` is in `arch:45` and in S7a's box at `plan:260`.
6. The E5 paragraph at `arch:928-935` is rewrapped.

**Minor**
1. `.worklog/README.md` now ends at line 196, so 4 lines are left under the 200-line cap. But S7's header at `plan:249` says "Log a new decision whenever a real choice comes up", and a decision entry takes about 12 lines. The first new decision in S7 or S8 would break a hackathon rule. Two ways to fix it:
   - **Make room:** shorten D12 to about 7 lines (merge Context into Choice, and drop "the owner asked for continuous work"), and tighten one or two older entries.
   - **Cap S7 explicitly:** add to S7's header that a new choice goes in a plan ruling unless it is a decision D1–D12 don't cover, and that each new Dn must first free its own lines elsewhere in the log.

**Counts:** blocker 0 · major 0 · minor 1 · nit 0.

**User**

> I applied both of your options:
> - **Room:** D12 is down to 10 lines. Its Choice fits on one line, and the line about "asked for continuous work" is gone. The log is 195 lines.
> - **A cap on S7:** S7's header no longer says "Log a new decision whenever a real choice comes up". It now says a new choice goes in a plan ruling, and becomes a decision (`D13` and on) only when no decision so far covers it. Its entry first frees its own lines elsewhere in the work log, which must stay under 200 lines.
>
> I left the older entries alone, because tightening them would cost their meaning. Confirm in `git diff -- docs/plans/ .worklog/`, and approve the S7 spec if nothing is left.

→ `read`

```
path: ~/projects/proxify-hackathon-2026/.worklog/README.md
offset: 180
```

```
Read file ~/projects/proxify-hackathon-2026/.worklog/README.md, lines 180-195
180: - **Agent's role:** the spec review found three leaks; the agent chose to close them at the edges.
181: - **Commits:** `0470323`, `02d21b0`, `bfe3f76`, `833717c`, `771dafe`, `d135b3b`, `3d0bace`, `fa47ec3`, `7ddd24f`, `dc6cca9`
182: - **Looking back:**
183: 
184: ### D12. Build through the night on local gates, and push in the morning
185: 
186: - **When:** day 4 · **Area:** process
187: - **Context:** pushes and spec edits wait for the sleeping owner; the deadline can't lose a night.
188: - **Options considered:** stop overnight; push without the owner; go on and push later.
189: - **Choice:** a slice starts once the one before is approved and the local gates (CI's) pass.
190: - **Why:** the git hooks guard every commit. Trade-off: CI sees the night's work only later.
191: - **Agent's role:** the planner proposed it; the owner approved.
192: - **Commits:**
193: - **Looking back:**
194: 
195: ## Anything else
```

→ `grep`

```
pattern: ^### S7 |D13|frees its own|under 200
path: ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md
```

```
Found 6 matches
~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md:
  Line 21: - The work log must stay **under 200 lines**, and `/check` counts them. Entries stay at about 12

  Line 249: ### S7 Extensions (day 5)

  Line 255: A new choice goes in a plan ruling. It becomes a decision, `D13` and on, only when no decision so

  Line 256: far covers it, and its entry first frees its own lines elsewhere in the work log, which must stay

  Line 257: under 200 lines.

  Line 461:     review also split the scan into `service/scanning.py`, so `verifying.py` stays under 200 lines
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md
offset: 247
limit: 14
```

```
Read file ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md, lines 247-260
247: - [ ] **Checkpoint:** all five capabilities work, ready for the owner to try. Push.
248: 
249: ### S7 Extensions (day 5)
250: 
251: S7 runs as five slices, in this order, each built and reviewed like the others. They follow what
252: the video needs: the hook and `defend` first, then the montage's demo, export and evals, then the
253: other detectors. E6 and E7 come only if the day allows.
254: 
255: A new choice goes in a plan ruling. It becomes a decision, `D13` and on, only when no decision so
256: far covers it, and its entry first frees its own lines elsewhere in the work log, which must stay
257: under 200 lines.
258: 
259: #### S7a Post-commit hook. `Decision: D3`
260: 
[Output truncated. Continue reading with offset: 261]
```

→ `shell`

```
command: uv run --locked pytest -q tests/test_conventions.py -k "markdown or width or commit_lists or starter_kit or work_log" -p no:cacheprovider
workdir: ~/projects/proxify-hackathon-2026
```

```
................................                                         [100%]
```

**Verdict: approve.** Both changes hold, and the S7 spec has no findings left.

- **Work log:** D12 is now 10 lines, and its Choice fits on one line. The log ends at line 195, under the 200-line cap. The two dropped clauses are not lost: pushes waiting is still in D12's Context, and ruling 26 says a spec fix becomes a plan ruling.
- **Cap on S7:** the plan (lines 255–257) now sends a new choice to a plan ruling, and makes it a decision (`D13` and on) only when no decision so far covers it. That entry must first free its own lines in the work log. This fits `AGENTS.md`, where real decisions also go in the log.
- **Room for S8:** filling in each decision's "Commits" and "Looking back" adds no lines, because those lines already exist.

The Markdown cases of `tests/test_conventions.py` passed again, 32 of 32. As in earlier rounds, I didn't run the other gates, because `src/` and `tests/` were out of scope for this spec review.

**Counts:** blocker 0 · major 0 · minor 0 · nit 0.
