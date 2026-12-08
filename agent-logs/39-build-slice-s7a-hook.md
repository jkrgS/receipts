# Build slice S7a (hook)

general · anthropic/claude-sonnet-5-5 · 2026-12-07 19:42 UTC · parent: 15-continuing-a-stalled-plan-from-prior-session.md

**User**

> You are a subagent spawned by another session.
> You are the Sonnet builder for slice S7a of `receipts`, the post-commit hook (E1), with fresh context. Build it test-first in small commits, then report. Never push.
>
> Repository: `~/projects/proxify-hackathon-2026` (Python 3.13, uv). HEAD is `0375927`. S0 to S6 are built, reviewed and pushed.
>
> **Read first**
> - `AGENTS.md`, `docs/conventions.md` and `.claude/skills/check/SKILL.md`.
> - S7a in `docs/plans/2026-12-06-receipts-build.md`, rulings 23 (flags get their one name), 25 and 31.
> - Specs, as committed at HEAD:
>   - evidence §7, all of it;
>   - evidence §6 (`find_repo`, and `verify` with its new `background` keyword);
>   - examiner §5 (`start_background_exam`, which already exists);
>   - architecture §1–3, §6 (the `hook` row, and `command_session`) and §8 (drop `service/hooks.py`'s per-file ignore from `pyproject.toml`).
>
> **Scope:**
> - `GitRepo.hooks_dir()` and `GitRepo.common_dir()`.
> - `service/hooks.py`: `HookChange`, `install_hook`, `uninstall_hook`.
> - `receipts hook install [--repo PATH] [--force]` and `receipts hook uninstall [--repo PATH]` in `cli/hook.py`, printing through `cli/render/hooks.py`.
> - `verify --hook`, with `verify(..., background=...)` and `command_session(ctx, *, hook=...)`.
> - Every test evidence §7 lists, the end-to-end hook test included.
>
> **Not yours:** S7b to S7e (`defend`, the demo, export, evals, the detectors).
>
> **Overnight:**
> - Don't run `git config`, `git -c`, `git reset`, `git clean` or `git push`.
> - Don't touch any path outside the repository, `/tmp` included.
> - Don't mention `ANTHROPIC_API_KEY` in a shell command.
>
> Tests that need git config set it inside their temporary repo through subprocess calls in the test code, as the existing git tests do, never through your shell. The end-to-end test runs `git commit` in a temporary repo with the hook installed and `RECEIPTS_EXAM_MODE=off`.
>
> **Rules:**
> - Never rewrite history.
> - No secrets or personal data.
> - No AI attribution.
> - Conventional commits, with subjects of 72 characters or fewer and bodies wrapped at 72. Each ends with `Decision: D3`; add `Decision: D11` where home paths or privacy are concerned, such as the refusal of a hooks folder outside `.git`.
> - Modules and test files stay at 200 lines or fewer.
> - A failing test lands in the same commit as its fix.
> - Never edit, stage or commit anything under `docs/` or `.worklog/`. Stage only your own files, by path.
>
> **Before each commit**, run the whole `check` skill, gates and guards, chained with `&&` so a failure stops the commit:
> - `uv run --locked ruff format .`
> - `uv run --locked ruff check --fix .`
> - `uv run --locked mypy`
> - `uv run --locked pytest`
> - `GITHUB_ACTIONS=true uv run --locked pytest`
> - the Python-only, secrets, personal-data and denylist guards
> - after committing, `uv run --quiet --script scripts/githooks/commit_msg.py --range 0375927..HEAD`
>
> If the spec is ambiguous or wrong, stop and report instead of guessing. Report in under 50 lines:
> - each commit (sha, subject, trailers);
> - the final line of every gate and guard;
> - a mutation table for the key rules: the marker check, the outside-`.git` refusal, the chain line, uninstall's restore, the terse output, and exit 0;
> - every choice the spec didn't make for you.

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git log --oneline | head -5 && git status --short && cat docs/conventions.md && cat .claude/skills/check/SKILL.md && ls -R src tests scripts | head -150
```

```
0375927 docs(plan): record the two docs commits that broke the conventions
ea37326 refactor: rename three helpers and imports the review flagged
77423d8 docs(specs): rewrap the exam command's paragraph
5653154 docs(specs): say the exam lock ends once the exams are saved
ff31d6c test(examiner): start the failure and prompt helpers with a verb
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

```

… 318 more lines

→ `grep`

```
pattern: S7a|^#+ .*[Rr]uling|^\s*(23|25|31)\.
path: ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md
```

```
Found 5 matches
~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md:
  Line 259: #### S7a Post-commit hook. `Decision: D3`

  Line 359: ## Rulings

  Line 464: 23. **S4 review, day 4:** the review found 16 points. Fourteen were fixed: among them, the

  Line 489: 25. **S7, day 4:** before S7, the planner settled the extensions' contracts, and the findings of two

  Line 525: 31. **S6, day 4:** two builders split S6, the examiner core and then the wiring. `2d2af55` fails
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md
offset: 1
limit: 80
```

```
Read file ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md, lines 1-80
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

… 52 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md
offset: 255
limit: 40
```

```
Read file ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md, lines 255-294
255: A new choice goes in a plan ruling. It becomes a decision, `D13` and on, only when no decision so
256: far covers it, and its entry first frees its own lines elsewhere in the work log, which must stay
257: under 200 lines.
258: 
259: #### S7a Post-commit hook. `Decision: D3`
260: 
261: Specs: evidence §6 and §7 (E1); examiner §5 (`start_background_exam`); architecture §1–3 and
262: §6–8.
263: 
264: - [ ] `GitRepo.hooks_dir` and `common_dir`, `service/hooks.py` (`install_hook`, `uninstall_hook`),
265:   `receipts hook install|uninstall` with `cli/render/hooks.py`, `verify --hook` with
266:   `verify(..., background=...)` and `command_session(..., hook=...)`, and every test evidence §7
267:   lists, the end-to-end hook included; `service/hooks.py`'s per-file ignore goes
268: - [ ] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
269:   findings, and CI is green after the owner pushes
270: 
271: #### S7b Explain-back. `Decision: D2`, `Decision: D7`
272: 
273: Specs: examiner §1, §2, §4, §5, §6 and §7 (E2); evidence §4; architecture §1–3, §6 and §7.
274: 
275: - [ ] The contracts and views, the two agents with their instructions, validators and prompt,
276:   `guard_grade`, `ask` and `grade`, `service/defending.py`, the views and template in
277:   `service/exam_records.py`, `receipts defend`, `exam --pending` grading defenses, the defense in
278:   `receipt`, `examine_receipt` keeping `DEFENDED`, and every test examiner §7 lists; S6's test and
279:   golden of `No exams pending.` updated to `No exams or defenses pending.`
280: - [ ] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
281:   findings, and CI is green after the owner pushes
282: 
283: #### S7c Demo and export. `Decision: D3`, `Decision: D11`
```

… 12 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md
offset: 455
limit: 100
```

```
Read file ~/projects/proxify-hackathon-2026/docs/plans/2026-12-06-receipts-build.md, lines 455-534
455:     eight steps with its two warnings, `find_step`, `build_permalink`, the services, and the words
456:     of the six commands. `verify` issues receipts without the exam, which S6 adds, so each one
457:     waits as pending unless `exam_mode` is `off`. A rejected step counts only hits stored after
458:     the rejection, and a skip keeps its links, so the same code can't earn it twice. The last ETA
459:     lives in `settings`, so schema v1 stays. Every command that refreshes the path prints a new
460:     revision's panel, as `path` does. The flow test's minutes come from running S4's `path` on
461:     Maya's profile, and its hits from the detector rules; a spec review recomputed both. That
462:     review also split the scan into `service/scanning.py`, so `verifying.py` stays under 200 lines
463:     once S6 adds the exam.
464: 23. **S4 review, day 4:** the review found 16 points. Fourteen were fixed: among them, the
465:     fingerprint's key order and `describe_change`'s kind 7 broke planning §7, `gap --add 88` failed,
466:     Rich cut the panel's title at 80 columns (the reason now opens the panel's body), Typer added
467:     `--no-…` flags, and some tests broke when the temporary folder sits under home. Two were ruled
468:     instead. `command_session` carries no `noqa`, because ruff doesn't flag a handler that re-raises
469:     and RUF100 rejects an unused one. The minus and times signs stay escaped, because RUF001 flags
470:     them as look-alikes of `-` and `x`. The planner wrote the builder's other choices into the
471:     specs: `discover` refuses a start that isn't a folder, repositories sort by their expanded root,
472:     the schema's columns bind but not its layout, an empty skills table shows its header, and CLI
473:     tests run at `COLUMNS=1000` and compare squashed text. The re-review caught a refactor that
474:     wrote the new profile before reading the repository's head; the reads come first again. Two
475:     commits of the fix round, `c4d3011` and `91e201c`, fail their own tests, because a failing test
476:     landed before its fix in `2b72567`. History stays as it is, and the conventions now put a test
477:     and its fix in one commit.
478: 24. **S6, day 4:** before S6, the planner settled the exam's contracts, after a probe ran
479:     pydantic-ai 2.79.0 against every claim of the examiner spec. Sixteen were wrong or loose;
480:     among them, the refusal class it named is private, a group's attempts carry the model names, the
481:     usage limit could never fire, a sync sleep never times out, and `str()` of a refusal holds the
482:     model's answer, so the log takes `message`. The failure table now lists every class in the
483:     order `match` needs. A receipt keeps its verdict as an `ExamRecord`, `exam STEP` reads the
```

… 51 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && ls docs/specs && grep -n '^#' docs/specs/2026-12-06-receipts-evidence.md
```

```
2026-12-06-receipts-architecture.md
2026-12-06-receipts-evidence.md
2026-12-06-receipts-examiner.md
2026-12-06-receipts-planning.md
8:# receipts: git evidence, detectors and receipts
13:## 1. Reading git (`evidence/git.py`)
129:## 2. Detector framework (`evidence/detectors/`)
255:## 3. Detectors, v1
404:## 4. Redaction (`evidence/redact.py`)
435:## 5. Matching requirements (`evidence/match.py`)
458:## 6. Verify (`service/scanning.py`, `service/verifying.py`)
572:## 7. Post-commit hook (`service/hooks.py`, E1)
```

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
offset: 458
limit: 250
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md, lines 458-666
458: ## 6. Verify (`service/scanning.py`, `service/verifying.py`)
459: 
460: S5b builds `verify` without the exam, so every receipt it issues waits for one, unless `exam_mode`
461: is `off`. S6 adds the exam (step 7), the keyword `exam: bool` and `--no-exam`; S7 adds the commit
462: detectors (step 4) and `--hook` (§7). Steps 2 to 4 live in `service/scanning.py`, so neither
463: module passes 200 lines.
464: 
465: ```python
466: @dataclass(frozen=True, slots=True)
467: class ScanReport:                                               # service/scanning.py
468:     head: str | None; scanned_commits: int; new_hits: int; warnings: tuple[str, ...]
469: 
470: def scan_repo(session: Session, repo: RepoLink) -> ScanReport   # steps 2 to 4
471: 
472: @dataclass(frozen=True, slots=True)
473: class IssuedReceipt:                                            # service/verifying.py
474:     step: Step; receipt: Receipt; hits: tuple[StoredHit, ...]   # the hits that met its proof
475:     exam: ExamView | None = None                                # from S6: the exam that ran
476: 
477: @dataclass(frozen=True, slots=True)
478: class VerifyReport:
479:     repo: RepoLink; scan: ScanReport; issued: tuple[IssuedReceipt, ...]; view: PathView | None
480:     deferred: str | None = None                                 # from S6: why no exam ran here
481: 
482: def find_repo(session: Session, profile: Profile, start: Path) -> RepoLink
483: def verify(session: Session, profile: Profile, repo: RepoLink, *, exam: bool = True) -> VerifyReport  # S6
484: ```
485: 
486: `find_repo` discovers the repository around `start` (§1) and returns the profile's link to its
````

… 180 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md
offset: 13
limit: 116
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-evidence.md, lines 13-128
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
30:     def remote_url(self) -> str | None                      # `git remote get-url origin`, None on error
31:     def changes(self, since: str | None) -> Iterator[tuple[Commit, list[FileChange]]]
32:     def blobs(self) -> BlobReader                           # context manager
33: 
34: class BlobReader:
35:     def read(self, sha: str, path: str) -> str | None       # None: missing, binary, > 512 KiB, not UTF-8
36: ```
37: 
38: `changes(since)` runs a single process, oldest commit first:
39: 
40: ```
41: git -c core.quotepath=off -c log.showRoot=true log --reverse --no-merges --find-renames
````

… 88 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat src/receipts/evidence/git.py && ls src/receipts/service src/receipts/evidence tests tests/* | grep -v pycache && cat src/receipts/service/verifying.py src/receipts/cli/context.py src/receipts/cli/progress.py src/receipts/cli/__init__.py
```

```
"""Reading git: the repository around a folder, its HEAD, its remote, its commits and its files."""

import re
import shutil
import subprocess
from collections.abc import Iterator
from contextlib import suppress
from dataclasses import dataclass
from pathlib import Path
from types import TracebackType
from typing import IO, Self, cast
from urllib.parse import urlsplit

from receipts.errors import ReceiptsError, format_path, mask_home
from receipts.evidence._diff import Commit, FileChange, parse_log

__all__ = ["BlobReader", "Commit", "FileChange", "GitRepo", "NotAGitRepoError"]

_SCP_ADDRESS = re.compile(r"(?:[^@/:]+@)?[^@/:]+:.*")
_MAX_BLOB_BYTES = 524_288
_DRAIN_CHUNK = 65_536
_LOG_OPTIONS = ("-c", "core.quotepath=off", "-c", "log.showRoot=true")
# Without --diff-filter, because in `git log` it also drops empty and delete-only commits.
_LOG_ARGS = (
    "--reverse",
    "--no-merges",
    "--find-renames",
    "--unified=0",
    "--no-color",
    "--no-ext-diff",
```

… 731 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat pyproject.toml && grep -n -E "§6|hook|command_session|handle_errors" docs/specs/2026-12-06-receipts-architecture.md | head -60
```

```
[project]
name = "receipts"
version = "0.1.0"
description = "A learning path that checks its own homework."
readme = "README.md"
requires-python = ">=3.13"
dependencies = [
    "platformdirs>=4.14.9",
    "pydantic>=2.14.4",
    "pydantic-ai-slim[anthropic]>=2.79.0",
    "rich>=15.0.0",
    "typer>=0.29.3",
]

[project.scripts]
receipts = "receipts.cli:app"

[dependency-groups]
dev = [
    "mypy>=2.4.1",
    "pytest>=9.2.0",
    "pytest-cov>=7.1.0",
    "ruff>=0.17.6",
]

[build-system]
requires = ["uv_build>=0.13.13,<0.14"]
build-backend = "uv_build"

[tool.ruff]
```

… 78 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md
offset: 100
limit: 90
```

```
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md, lines 100-189
100: ## 2. Layering
101: 
102: `cli → service → {domain, catalog, evidence, examiner, store}`
103: 
104: A module's layer is the first name after `receipts`: `receipts.domain.gap` is in `domain`, and the
105: root modules `receipts.errors` and `receipts.settings` are layers of their own. Every layer may
106: import its own modules and the standard library (`sys.stdlib_module_names`), plus:
107: 
108: | Layer | First-party layers it may import | Third-party packages |
109: |---|---|---|
110: | `errors` | none | none |
111: | `settings` | `errors` | any but Typer, Rich and Click |
112: | `domain` | `errors` | none |
113: | `catalog`, `evidence`, `store` | `domain`, `errors` | any but Typer, Rich and Click |
114: | `examiner` | `domain`, `errors`, `settings` | any but Typer, Rich and Click |
115: | `service` | all but `cli` | any but Typer, Rich and Click |
116: | `cli` | `service`, `domain`, `errors`, `settings` | any |
117: | `receipts` (the root `__init__.py`) | none | none |
118: | `receipts.__main__` | `cli` | none |
119: 
120: Any module may also import the root package `receipts`, which holds only `__version__`. So
121: `catalog`, `evidence`, `examiner` and `store` never import each other, and only `service` combines
122: them. A value type that two layers share lives in `domain`: the `Catalog` that `catalog` loads and
123: the domain plans with, and the `Hit` that `evidence` finds and `store` keeps.
124: 
125: `tests/test_architecture.py` reads every module under `src/receipts/` with `ast` and reports every
126: break of this table at once. Every import counts: relative imports are resolved, and imports inside
127: functions or `if TYPE_CHECKING:` blocks count too. The test also fails when a package under
128: `src/receipts/` has no row. `tests/test_architecture_rules.py` and
```

… 62 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md
offset: 396
limit: 70
```

```
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md, lines 396-465
396: 
397: Global options: `--profile/-p HANDLE` (default: the active profile), `--home PATH` (overrides
398: `RECEIPTS_HOME`), `--debug` and `--version`. The callback keeps the first three in
399: `ctx.obj` as `Options(handle: str | None, home: Path | None, debug: bool)`, a frozen dataclass in
400: `cli/context.py`. `app` is built with `pretty_exceptions_show_locals=False`, so a traceback never
401: prints local values. Each command module defines plain functions, or a sub-app in `profile.py`,
402: and `cli/__init__.py` registers them, so no module imports `app`. Typer checks the numbers: a
403: LEVEL is 1 to 5, `--years` is 0 or more, and daily minutes are 1 to 1440; anything else is a
404: usage error.
405: 
406: | Command | Does |
407: |---|---|
408: | `receipts init [--handle H] [--goal G] [--daily-minutes N] [--years N]` | Creates a profile, makes it active, and links the current repo if it is a git repo (baseline = HEAD). Typer prompts for the handle when it is missing; the goal is optional, the daily minutes default to 30 (1 to 1440) and the years to 0. |
409: | `receipts profile show \| list \| use H` | Show, list, or switch profiles. |
410: | `receipts profile skill set SKILL LEVEL [--years N]` / `skill rm SKILL` | Edit skills. SKILL resolves by name, slug, id or alias, with suggestions on a miss. `--years` defaults to 0. |
411: | `receipts profile goal set GOAL` / `profile daily N` | Set the goal (role or project key, `stack:<skill>`, or a skill name) or the daily minutes. |
412: | `receipts goals` | List goal templates. |
413: | `receipts link [PATH] [--all-history]` | Link a practice repo. PATH defaults to the current folder and must be an existing folder (`typer.Argument(exists=True, file_okay=False)`). `--all-history` sets no baseline, so old commits count. |
414: | `receipts gap [--add SKILL[:LEVEL]]... [--remove SKILL]... [--reset]` | Show the gap. The flags persist overrides first. LEVEL defaults to one above the profile's level for that skill, at most 5. |
415: | `receipts path [--replan]` | Show the current path. A replan happens automatically when the inputs change (planning spec §7); `--replan` forces one. A new revision prints its diff. |
416: | `receipts verify [--repo PATH] [--hook] [--no-exam]` | Scan new commits, issue receipts, examine them (per `exam_mode`), and print the report. PATH, an existing folder, defaults to the current one and selects the linked repository around it (evidence §6). `--no-exam` (S6) skips the exam this time and leaves it pending. `--hook` (S7) means terse output, background exams and always exit 0. |
417: | `receipts next` | The next step: task, proof needed, sessions, and from S6 the last micro-task if any. |
418: | `receipts status` | Progress by proof level, proven level per skill, ETA, and pending exams. |
419: | `receipts receipt STEP` | One receipt: hits with excerpts, a permalink if the remote is GitHub, and from S6 and S7 the verdict and defense. |
420: | `receipts claim STEP` / `skip STEP --reason TEXT` | Mark a step done without evidence. |
421: | `receipts exam [STEP] [--pending] [--quiet]` | Examine one receipt, or all pending ones, and from E2 grade the pending defenses. `--quiet` prints nothing (the hook's background run). |
422: | `receipts defend STEP` | Explain-back (E2). |
423: | `receipts hook install [--repo PATH] [--force] \| uninstall [--repo PATH]` | Post-commit hook (E1, evidence §7). |
424: | `receipts demo [--dir D] [--pause] [--no-llm]` | Sandbox demo (E3). |
```

… 42 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md
offset: 870
limit: 30
```

````
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md, lines 870-899
870:   - A command that exits with a code other than 0 stops the demo. `{what}` is `receipts {run[0]}`
871:     or `git {subcommand}`, and a failed git command's stderr, through `mask_home`, is the hint:
872: 
873:     ```python
874:     ReceiptsError(f"The demo stopped at step {n}: {what} exited with {code}.", hint)
875:     ```
876: 
877:     `hint` is git's stripped stderr through `mask_home`, or `None` for a receipts command, whose
878:     output has already reached the terminal.
879: 
880: - The CLI goes through `handle_errors(ctx)`, split out of `command_session`, which wraps it: the
881:   same error handling, without opening a session, so the learner's home and database stay
882:   untouched. Its `show` prints through `cli/render/demo.py` and flushes stdout before each child
883:   starts; its `wait` reads a line when `--pause` is set and does nothing otherwise. Each flag has
884:   its one name (ruling 23). At the end it prints:
885: 
886:   ```text
887:   Demo done. Its data is in {format_path(folder)}; delete the folder when you're done, or run receipts --home {format_path(folder / "home")} status to look around.
888:   ```
889: 
890: **Maya's week** (`script.toml`). The `say` lines are the builder's to write, one short sentence
891: each. The steps, in order:
892: 
893: 1. `init --handle maya --goal python-backend --daily-minutes 20 --years 5`, which links `repo/`.
894: 2. Her ten skills, one `profile skill set` step each, with the levels and years of
895:    `tests/personas.py`; only the first has a `say`.
896: 3. `gap --add Kubernetes --remove "GitHub Actions"`, then `path`.
897: 4. Commit `app/util.py` (S5b's flow test's file), then `verify`.
898: 5. Commit `app/main.py` (S5b's flow test's file), then `verify`, then `next`.
````

… 2 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md
offset: 980
limit: 30
```

```
Read file ~/projects/proxify-hackathon-2026/docs/specs/2026-12-06-receipts-architecture.md, lines 980-1009
980:   `pytest.mark.parametrize`.
981: - `tests/` and every folder in it are packages (`__init__.py`), so test modules keep unique names
982:   for pytest and mypy.
983: - `conftest.py` provides:
984:   - `git_repo`: an empty repository on branch `main` in `tmp_path`, as a `TempRepo`. That class
985:     lives in `tests/repos.py`, because tests import it, and has `root: Path`,
986:     `git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]` (runs in `root`,
987:     text mode, output captured) and
988:     `commit(files: Mapping[str, str], message: str) -> str` (writes the files, stages everything,
989:     commits, and returns the full sha). Through `monkeypatch`, it first removes every `GIT_*`
990:     variable from the environment, then sets `GIT_CONFIG_GLOBAL` to an empty file in `tmp_path`,
991:     `GIT_CONFIG_NOSYSTEM=1`, and the author and committer to `Test <test@example.com>`. No user
992:     config, no hook environment and no real identity reaches a test repo, and code under test that
993:     runs git inherits the same isolation.
994:   - `git_repo_in_cwd`: `git_repo` with the working directory moved to its root, for code under
995:     test that runs git where it stands, such as the hook scripts.
996:   - From S2: `graph` and `catalog`, the packaged data, and `maya`, the persona's domain `Profile`
997:     (planning spec §4). From S4: `store`, a migrated `Store` in `tmp_path`.
998: - No network: `pydantic_ai.models.ALLOW_MODEL_REQUESTS = False` is set in `conftest.py`. LLM
999:   behaviour is tested with `FunctionModel`.
1000: - CLI flows run through `typer.testing.CliRunner`, with `--home` or `RECEIPTS_HOME` in `tmp_path`,
1001:   and with `env={"COLUMNS": "1000"}` on each `invoke`, so no line wraps: the `Next:` line and the
1002:   transfer notes pass 200 characters. Tests compare the output with its whitespace squashed and
1003:   table rules dropped (`tests/cli/runner.py`), and compare raw lines of
1004:   `Text.from_ansi(result.stdout).plain` where spacing is the contract, such as `profile list`'s
1005:   Handle cell. Golden outputs in `tests/cli/golden/` come from the code's own output, and the flow
1006:   tests check the spec's numbers in them. A test that is about wrapping sets its own width, as the
1007:   revision panel's test does at 80. The render consoles read `COLUMNS` on every print only if it
1008:   was unset when they were built, and `TERM=dumb` holds them at 80 columns. So
```

… 2 more lines

Now existing code helpers: examining.start_background_exam, render modules, tests helpers.

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && grep -n "def start_background_exam" -B3 -A30 src/receipts/service/examining.py && cat src/receipts/cli/render/__init__.py && sed -n 1,80p src/receipts/cli/render/progress.py && cat src/receipts/cli/link.py && cat tests/cli/conftest.py tests/cli/runner.py && cat tests/conftest.py tests/repos.py && cat src/receipts/errors.py
```

```
93-    return view, tuple(results)
94-
95-
96:def start_background_exam(settings: Settings, handle: str) -> None:
97-    """Start `receipts exam --pending` apart from this process, logging to the failure log."""
98-    settings.log_path.parent.mkdir(parents=True, exist_ok=True)
99-    command = [
100-        sys.executable,
101-        "-P",  # keeps the working folder off the path, so a learner's receipts.py can't stand in
102-        "-m",
103-        "receipts",
104-        "--home",
105-        str(settings.home),
106-        "--profile",
107-        handle,
108-        "exam",
109-        "--pending",
110-        "--quiet",
111-    ]
112-    with settings.log_path.open("ab") as log:
113-        subprocess.Popen(
114-            command,
115-            stdin=subprocess.DEVNULL,
116-            stdout=log,
117-            stderr=log,
118-            start_new_session=True,
119-        )
120-
121-
122-@contextmanager
```

… 425 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat tests/service/repos.py tests/service/test_verifying_repo.py tests/cli/test_verify.py | head -250; sed -n 1,60p tests/cli/test_verify_exam.py; cat tests/practice.py | head -40; grep -rn "hooks.py\|service.hooks" tests src pyproject.toml | grep -v pycache
```

```
"""Helpers the scan and verify tests share: link a temporary repository, and verify it."""

from receipts.domain.profile import Profile, RepoLink
from receipts.service.session import Session
from receipts.service.verifying import VerifyReport, find_repo, verify
from tests.repos import TempRepo


def link_practice(
    session: Session,
    profile: Profile,
    repo: TempRepo,
    baseline: str | None = None,
    remote: str | None = None,
) -> RepoLink:
    """Link the repository to the profile and return the link as the store holds it."""
    session.store.repos.link(profile.id, repo.root, baseline, remote)
    return find_repo(session, profile, repo.root)


def verify_repo(session: Session, profile: Profile, repo: TempRepo) -> VerifyReport:
    """Verify the repository as the CLI does: look its link up fresh, then verify."""
    return verify(session, profile, find_repo(session, profile, repo.root))
import subprocess
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError, format_path
```

… 321 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat tests/service/examining.py && sed -n 1,50p tests/evidence/test_git_discover.py && grep -n "background" -i tests/service/test_verifying_exam.py tests/cli/test_verify_exam.py | head -20; cat src/receipts/cli/render/hits.py | head -20; git status --short
```

```
"""Helpers the examining tests share: a fake examiner, and a receipt it can examine."""

import fcntl
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import IO

import pytest
from pydantic_ai import Agent

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.examiner.schema import ExamContext, ExamRecord, Verdict
from receipts.service.planning import refresh_path
from receipts.service.session import Session
from tests.examiner.fakes import Script, Step, make_agent
from tests.examiner.samples import make_verdict
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.repos import link_practice, verify_repo

PYTHON_1 = "python:1:typed-functions"
FASTAPI_1 = "fastapi:1:first-endpoints"
OFFLINE = "examiner offline: ANTHROPIC_API_KEY is not set"
IN_BACKGROUND = "Exams run in the background; receipts status counts the ones still pending."
SKIPPED = "Exams skipped; run receipts exam --pending when you're ready."
```

… 181 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat tests/evidence/test_git_missing.py; wc -l src/receipts/evidence/git.py
```

```
from collections.abc import Callable
from pathlib import Path

import pytest

from receipts.errors import ReceiptsError
from receipts.evidence.git import GitRepo
from tests.repos import TempRepo


@pytest.mark.parametrize(
    "call",
    [
        pytest.param(lambda repo: GitRepo.discover(repo.root), id="discover"),
        pytest.param(lambda repo: repo.head(), id="head"),
        pytest.param(lambda repo: repo.remote_url(), id="remote-url"),
        pytest.param(lambda repo: repo.is_ancestor("a", "b"), id="is-ancestor"),
        pytest.param(lambda repo: repo.changes(None), id="changes"),
        pytest.param(lambda repo: repo.blobs(), id="blobs"),
    ],
)
def test_every_call_reports_a_missing_git_executable(
    git_repo: TempRepo,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    call: Callable[[GitRepo], object],
) -> None:
    repo = GitRepo(git_repo.root)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))

```

… 6 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && grep -rn "_keep_network\|_SCP_ADDRESS\|urlsplit" src tests | grep -v pycache; cat src/receipts/evidence/_diff.py | sed -n 1,25p
```

```
src/receipts/evidence/git.py:12:from urllib.parse import urlsplit
src/receipts/evidence/git.py:19:_SCP_ADDRESS = re.compile(r"(?:[^@/:]+@)?[^@/:]+:.*")
src/receipts/evidence/git.py:159:        return _keep_network_address(result.stdout.strip()) if result.returncode == 0 else None
src/receipts/evidence/git.py:185:def _keep_network_address(url: str) -> str | None:
src/receipts/evidence/git.py:187:    parts = urlsplit(url)
src/receipts/evidence/git.py:192:    return url if _SCP_ADDRESS.fullmatch(url) else None
src/receipts/domain/hits.py:7:from urllib.parse import quote, urlsplit
src/receipts/domain/hits.py:62:    parts = urlsplit(text)
"""Parsing `git log -p` output into commits and the lines each one added."""

import ast
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime

# A record starts at a separator that a sha follows, so a stray separator in a diff line is text.
_RECORD = re.compile(r"\x1e(?=(?:[0-9a-f]{40}|[0-9a-f]{64})\x1f)")
_HUNK = re.compile(r"@@ -\d+(?:,\d+)? \+(\d+)(?:,(\d+))? @@")


@dataclass(frozen=True, slots=True)
class Commit:
    """A commit's id, time and subject; the author is never read."""

    sha: str
    committed_at: datetime
    subject: str


```

… 3 more lines

Write failing tests first (commit 1).

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/evidence/test_git_hooks_dir.py
content: from pathlib import Path

import pytest

from receipts.evidence.git import GitRepo
from tests.repos import TempRepo


def test_the_hooks_folder_is_the_repositorys_own_by_default(git_repo: TempRepo) -> None:
    repo = GitRepo(git_repo.root)

    assert repo.hooks_dir() == (git_repo.root / ".git" / "hooks").resolve()
    assert repo.common_dir() == (git_repo.root / ".git").resolve()


def test_a_relative_hooks_path_is_resolved_against_the_root(git_repo: TempRepo) -> None:
    git_repo.git("config", "core.hooksPath", ".githooks")

    assert GitRepo(git_repo.root).hooks_dir() == (git_repo.root / ".githooks").resolve()

… 39 more lines
```

```
Created file successfully: tests/evidence/test_git_hooks_dir.py
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/evidence/test_git_missing.py
oldString:         pytest.param(lambda repo: repo.blobs(), id="blobs"),
newString:         pytest.param(lambda repo: repo.blobs(), id="blobs"),
        pytest.param(lambda repo: repo.hooks_dir(), id="hooks-dir"),
        pytest.param(lambda repo: repo.common_dir(), id="common-dir"),
```

```
Edited tests/evidence/test_git_missing.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/evidence/test_git_hooks_dir.py
oldString:     from receipts.errors import ReceiptsError

    with
newString:     with
```

```
Edited tests/evidence/test_git_hooks_dir.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/evidence/test_git_hooks_dir.py
oldString: from receipts.evidence.git import GitRepo
from tests
newString: from receipts.errors import ReceiptsError
from receipts.evidence.git import GitRepo
from tests
```

```
Edited tests/evidence/test_git_hooks_dir.py (1 replacement)
```

Now the code: extract the remote helper, add methods.

→ `write`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/evidence/_remote.py
content: """Cleaning a remote's address: no credentials, and nothing that only exists on this machine."""

import re
from urllib.parse import urlsplit

_SCP_ADDRESS = re.compile(r"(?:[^@/:]+@)?[^@/:]+:.*")


def keep_network_address(url: str) -> str | None:
    """Drop the credentials of a URL, keep an scp-style address, and drop anything local."""
    parts = urlsplit(url)
    if parts.scheme == "file":
        return None
    if parts.scheme and parts.hostname:
        return parts._replace(netloc=parts.netloc.rpartition("@")[2]).geturl()
    return url if _SCP_ADDRESS.fullmatch(url) else None
```

```
Created file successfully: src/receipts/evidence/_remote.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
from pathlib import Path
p = Path("src/receipts/evidence/git.py")
s = p.read_text()
s = s.replace("import re\nimport shutil", "import shutil")
s = s.replace("from urllib.parse import urlsplit\n", "")
s = s.replace("from receipts.evidence._diff import Commit, FileChange, parse_log\n",
 "from receipts.evidence._diff import Commit, FileChange, parse_log\nfrom receipts.evidence._remote import keep_network_address\n")
s = s.replace('_SCP_ADDRESS = re.compile(r"(?:[^@/:]+@)?[^@/:]+:.*")\n', "")
s = s.replace("_keep_network_address(result", "keep_network_address(result")
i = s.index("\n\ndef _keep_network_address")
s = s[:i] + "\n"
s = s.replace('''    def is_ancestor(''', '''    def hooks_dir(self) -> Path:
        """Return the folder git runs hooks from, which `core.hooksPath` may move."""
        return self._resolve_path("--git-path", "hooks")

    def common_dir(self) -> Path:
        """Return the git folder that every worktree of the repository shares."""
        return self._resolve_path("--git-common-dir")

… 8 more lines
```

```
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            )
        )

     193 src/receipts/evidence/git.py
1 file reformatted, 293 files left unchanged
All checks passed!
Success: no issues found in 283 source files
........................................................................ [ 75%]
........................................................................ [ 85%]
........................................................................ [ 94%]
..........................................                               [100%]
762 passed in 9.04s
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat > /dev/null <<'EOF'
EOF
gates() { uv sync --locked 2>&1 | tail -1 && uv run --locked ruff format . | tail -1 && uv run --locked ruff check --fix . | tail -1 && uv run --locked mypy | tail -1 && uv run --locked pytest | tail -1 && GITHUB_ACTIONS=true uv run --locked pytest | tail -1 && [ -z "$(git ls-files -co --exclude-standard | grep -E '\.(js|mjs|cjs|jsx|ts|tsx|php|go|rb|java|kts?|rs|exs?|cs|swift|dart)$|(^|/)(package\.json|composer\.json|go\.mod|Cargo\.toml)$')" ] && echo "python-only: ok" && [ -z "$(git grep --untracked -n -I -E 'sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' | cut -d: -f1,2)" ] && echo "secrets: ok" && [ -z "$(git grep --untracked -n -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/' | grep -v -E '@example\.(com|org|net)|git@github\.com' | cut -d: -f1,2)" ] && echo "personal-data: ok" && f="$(git rev-parse --git-common-dir)/info/denylist" && { [ ! -s "$f" ] || [ -z "$(git grep --untracked -l -i -I -F -f "$f")" ]; } && echo "denylist: ok" && echo "worklog: $(wc -l < .worklog/README.md)"; }
gates
```

```
Command moved to the background (shell ID: sh_25208a412001MWbnldX7nkVfNH).
PID: 47413
Output is streaming to: ~/.local/share/opencode/shell/6211945d9852f4657b54a09d744f895ac67a6c72/sh_25208a412001MWbnldX7nkVfNH.out

The command did not finish within its timeout of 120 seconds and was moved to the background. Do not start another copy while it is running.
You will be notified automatically when the command finishes. The notification will include the command's output. Unless the user explicitly asks otherwise, DO NOT poll for completion, even if you need the final result to continue. Repeatedly sleeping and reading or searching the output file is polling, not useful work. You may read the current output if it lets you do useful work now, but do not repeatedly check it while waiting for the command to finish. Keep working on anything that does not depend on the result. If you have nothing else to do, end your response; you will be resumed automatically when the command finishes.
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sed -n 1,60p src/receipts/cli/render/exams.py; grep -n "def describe_step" -A12 src/receipts/cli/render/plans.py; sed -n 1,40p src/receipts/cli/profile.py; cat src/receipts/cli/render/profiles.py | head -30
```

```
"""Output for exams: the block that shows a verdict or why there is none."""

from collections.abc import Iterable, Sequence

from receipts.cli.render import console
from receipts.cli.render.hits import print_hit_lines
from receipts.cli.render.plans import describe_step, print_revision_panel
from receipts.domain.exams import ExamView, VerdictView
from receipts.domain.hits import StoredHit
from receipts.domain.path import Step
from receipts.domain.receipts import Receipt
from receipts.domain.skills import SkillGraph
from receipts.service.examining import ExamResult
from receipts.service.planning import PathView

_BODY = 2


def print_exam_block(exam: ExamView, indent: int) -> None:
    """Show an exam's verdict, or the failure that left it pending, indented by `indent`."""
    if exam.verdict is not None:
        print_verdict(exam.verdict, indent)
    elif exam.failure is not None:
        console.print(f"{' ' * indent}Exam pending: {exam.failure}")
        console.print(
            f"{' ' * (indent + _BODY)}Your receipt counts as evidenced; "
            "run receipts exam --pending to try again."
        )


```

… 113 more lines

**cd ~/projects/proxify-hackathon-2026 && cat > /dev/null <<'EOF'
EOF
gates() { uv sync --locked 2>&1 | tail -1 && uv run --locked ruff format . | tail -1 && uv run --locked ruff check --fix . | tail -1 && uv run --locked mypy | tail -1 && uv run --locked pytest | tail -1 && GITHUB_ACTIONS=true uv run --locked pytest | tail -1 && [ -z "$(git ls-files -co --exclude-standard | grep -E '\.(js|mjs|cjs|jsx|ts|tsx|php|go|rb|java|kts?|rs|exs?|cs|swift|dart)$|(^|/)(package\.json|composer\.json|go\.mod|Cargo\.toml)$')" ] && echo "python-only: ok" && [ -z "$(git grep --untracked -n -I -E 'sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' | cut -d: -f1,2)" ] && echo "secrets: ok" && [ -z "$(git grep --untracked -n -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/' | grep -v -E '@example\.(com|org|net)|git@github\.com' | cut -d: -f1,2)" ] && echo "personal-data: ok" && f="$(git rev-parse --git-common-dir)/info/denylist" && { [ ! -s "$f" ] || [ -z "$(git grep --untracked -l -i -I -F -f "$f")" ]; } && echo "denylist: ok" && echo "worklog: $(wc -l < .worklog/README.md)"; }
gates**

<background-result kind="shell" id="sh_25208a412001MWbnldX7nkVfNH" state="completed" command="cd ~/projects/proxify-hackathon-2026 && cat > /dev/null <<'EOF'
EOF
gates() { uv sync --locked 2>&1 | tail -1 && uv run --locked ruff format . | tail -1 && uv run --locked ruff check --fix . | tail -1 && uv run --locked mypy | tail -1 && uv run --locked pytest | tail -1 && GITHUB_ACTIONS=true uv run --locked pytest | tail -1 && [ -z "$(git ls-files -co --exclude-standard | grep -E '\.(js|mjs|cjs|jsx|ts|tsx|php|go|rb|java|kts?|rs|exs?|cs|swift|dart)$|(^|/)(package\.json|composer\.json|go\.mod|Cargo\.toml)$')" ] && echo "python-only: ok" && [ -z "$(git grep --untracked -n -I -E 'sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' | cut -d: -f1,2)" ] && echo "secrets: ok" && [ -z "$(git grep --untracked -n -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/' | grep -v -E '@example\.(com|org|net)|git@github\.com' | cut -d: -f1,2)" ] && echo "personal-data: ok" && f="$(git rev-parse --git-common-dir)/info/denylist" && { [ ! -s "$f" ] || [ -z "$(git grep --untracked -l -i -I -F -f "$f")" ]; } && echo "denylist: ok" && echo "worklog: $(wc -l < .worklog/README.md)"; }
gates">
Checked 42 packages in 1ms
294 files left unchanged
All checks passed!
Success: no issues found in 283 source files
2019 passed in 61.77s (0:01:01)
2019 passed in 62.67s (0:01:02)
python-only: ok
secrets: ok
personal-data: ok
denylist: ok
worklog:      196

</background-result>

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add src/receipts/evidence/git.py src/receipts/evidence/_remote.py tests/evidence/test_git_hooks_dir.py tests/evidence/test_git_missing.py && git status --short && git commit -q -F - <<'EOF'
feat(evidence): add hooks_dir and common_dir to GitRepo

hooks_dir runs git rev-parse --git-path hooks, so core.hooksPath is
respected; common_dir runs --git-common-dir, which a linked worktree
shares with its main repository. Both resolve git's answer against the
root. The remote cleaning moved to evidence/_remote.py to keep git.py
under 200 lines.

Decision: D3
Decision: D11
EOF
git log -1 --format='%h %s' && uv run --quiet --script scripts/githooks/commit_msg.py --range 0375927..HEAD
```

```
A  src/receipts/evidence/_remote.py
M  src/receipts/evidence/git.py
A  tests/evidence/test_git_hooks_dir.py
M  tests/evidence/test_git_missing.py
9fc5f06 feat(evidence): add hooks_dir and common_dir to GitRepo
commit-msg: checked 1 commit
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/src/receipts/service/hooks.py
content: """The post-commit hook: write it, chain a hook that was already there, and take it away."""

import shlex
import sys
from dataclasses import dataclass
from pathlib import Path

from receipts.domain.profile import Profile, RepoLink
from receipts.errors import ReceiptsError, format_path
from receipts.evidence.git import GitRepo
from receipts.service.session import Session
from receipts.service.verifying import find_repo
from receipts.settings import Settings

MARKER = "# receipts post-commit hook"
_CHAIN = '[ -x "$(dirname "$0")/post-commit.local" ] && "$(dirname "$0")/post-commit.local" "$@"'


@dataclass(frozen=True, slots=True)
class HookChange:
… 68 more lines
```

```
Created file successfully: src/receipts/service/hooks.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
from pathlib import Path
p = Path("pyproject.toml")
s = p.read_text()
s = s.replace('"src/receipts/service/hooks.py" = ["S603", "S607"]\n', "")
p.write_text(s)
EOF
git diff pyproject.toml | grep '^[-+]' ; grep -rn "hooks" tests/test_architecture*.py | head
```

```
--- a/pyproject.toml
+++ b/pyproject.toml
-"src/receipts/service/hooks.py" = ["S603", "S607"]
tests/test_architecture_rules.py:166:            "from receipts.service import hooks",
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/service/hooks.py
content: """Helpers the hook tests share: the hook's text as it should be, and a hook that isn't ours."""

import shlex
import sys
from pathlib import Path

from receipts.service.hooks import MARKER
from tests.repos import TempRepo

FOREIGN = "#!/bin/sh\necho mine\n"


def expected_hook(home: Path, handle: str, root: Path) -> str:
    """Return the hook's text, written out the way evidence spec §7 shows it."""
    quote = shlex.quote
    return (
        "#!/bin/sh\n"
        f"{MARKER}\n"
        '[ -x "$(dirname "$0")/post-commit.local" ] && "$(dirname "$0")/post-commit.local" "$@"\n'
        f"{quote(sys.executable)} -P -m receipts --home {quote(str(home))} --profile {quote(handle)}"
… 16 more lines
```

```
Created file successfully: tests/service/hooks.py
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/service/test_hooks_install.py
content: import shlex
import shutil
import stat
import sys
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError, format_path
from receipts.service.hooks import HookChange, install_hook
from receipts.service.session import Session
from receipts.settings import Settings
from tests.repos import TempRepo
from tests.service.hooks import FOREIGN, expected_hook, hooks_folder, write_foreign_hook
from tests.service.repos import link_practice


@pytest.fixture
def linked(session: Session, stored_maya: Profile, git_repo: TempRepo) -> TempRepo:
… 174 more lines
```

```
Created file successfully: tests/service/test_hooks_install.py
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/service/test_hooks_uninstall.py
content: import pytest

from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError, format_path
from receipts.service.hooks import install_hook, uninstall_hook
from receipts.service.session import Session
from tests.repos import TempRepo
from tests.service.hooks import FOREIGN, hooks_folder, write_foreign_hook
from tests.service.repos import link_practice


@pytest.fixture
def linked(session: Session, stored_maya: Profile, git_repo: TempRepo) -> TempRepo:
    """The temporary repository, linked to Maya."""
    link_practice(session, stored_maya, git_repo)
    return git_repo


def test_uninstall_removes_the_hook_it_wrote(
    session: Session, stored_maya: Profile, linked: TempRepo
… 56 more lines
```

```
Created file successfully: tests/service/test_hooks_uninstall.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && uv run --locked ruff format . | tail -1; uv run --locked ruff check --fix . | tail -15; uv run --locked mypy | tail -5; uv run --locked pytest tests/service/test_hooks_install.py tests/service/test_hooks_uninstall.py 2>&1 | tail -30
```

```
298 files left unchanged
E501 Line too long (101 > 100)
  --> tests/service/hooks.py:20:101
   |
18 |         f"{MARKER}\n"
19 |         '[ -x "$(dirname "$0")/post-commit.local" ] && "$(dirname "$0")/post-commit.local" "$@"\n'
20 |         f"{quote(sys.executable)} -P -m receipts --home {quote(str(home))} --profile {quote(handle)}"
   |                                                                                                     ^
21 |         f" verify --hook --repo {quote(str(root))} || true\n"
22 |     )
   |

Found 1 error.
Success: no issues found in 287 source files
.................                                                        [100%]
17 passed in 2.09s
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/service/hooks.py
oldString:         f"{quote(sys.executable)} -P -m receipts --home {quote(str(home))} --profile {quote(handle)}"
        f" verify --hook --repo {quote(str(root))} || true\n"
newString:         f"{quote(sys.executable)} -P -m receipts --home {quote(str(home))}"
        f" --profile {quote(handle)} verify --hook --repo {quote(str(root))} || true\n"
```

```
Edited tests/service/hooks.py (1 replacement)
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && uv run --locked ruff format . | tail -1; uv run --locked ruff check --fix . | tail -5; sed -n '/def _is_ours/,/^$/p' src/receipts/service/hooks.py; wc -l src/receipts/service/hooks.py tests/service/test_hooks_*.py
```

```
298 files left unchanged
All checks passed!
def _is_ours(hook: Path) -> bool:
    """Return whether the file is a hook that receipts wrote, which carries its marker line."""
    return (
        hook.is_file() and MARKER in hook.read_text(encoding="utf-8", errors="replace").splitlines()
    )

      90 src/receipts/service/hooks.py
     196 tests/service/test_hooks_install.py
      76 tests/service/test_hooks_uninstall.py
     362 total
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat > /dev/null; python3 - <<'EOF'
import subprocess
from pathlib import Path
p = Path("src/receipts/service/hooks.py")
orig = p.read_text()
muts = {
 "marker": ('hook.is_file() and MARKER in hook.read_text(encoding="utf-8", errors="replace").splitlines()', 'hook.is_file()'),
 "outside": ("if not folder.is_relative_to(git.common_dir()):", "if False:"),
 "chain": ("[\"#!/bin/sh\", MARKER, _CHAIN, run, \"\"]", "[\"#!/bin/sh\", MARKER, run, \"\"]"),
 "restore": ("if restored:", "if False:"),
}
try:
    for name, (a, b) in muts.items():
        assert a in orig, name
        p.write_text(orig.replace(a, b))
        r = subprocess.run(["uv","run","--locked","pytest","tests/service/test_hooks_install.py","tests/service/test_hooks_uninstall.py","-p","no:cacheprovider"],capture_output=True,text=True)
        fails = [l for l in r.stdout.splitlines() if l.startswith("FAILED")]
        print(name, "->", len(fails), "failed:", [f.split("::")[1].split(" ")[0] for f in fails][:2])
finally:
    p.write_text(orig)
… 2 more lines
```

```
marker -> 6 failed: ['test_a_hook_that_is_not_ours_is_refused_and_left_alone', 'test_a_line_that_only_mentions_the_marker_does_not_make_a_hook_ours']
outside -> 2 failed: ['test_a_hooks_path_outside_git_is_refused_and_nothing_is_written', 'test_uninstall_refuses_a_hooks_path_outside_git']
chain -> 2 failed: ['test_a_fresh_install_writes_an_executable_hook_with_the_spec_text', 'test_values_with_a_space_and_a_quote_are_quoted_for_the_shell']
restore -> 1 failed: ['test_uninstall_puts_the_chained_hook_back']
 M pyproject.toml
?? src/receipts/service/hooks.py
?? tests/service/hooks.py
?? tests/service/test_hooks_install.py
?? tests/service/test_hooks_uninstall.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat > .git/gates.sh <<'EOF'
uv sync --locked 2>&1 | tail -1 && uv run --locked ruff format . | tail -1 && uv run --locked ruff check --fix . | tail -1 && uv run --locked mypy | tail -1 && uv run --locked pytest | tail -1 && GITHUB_ACTIONS=true uv run --locked pytest | tail -1 && [ -z "$(git ls-files -co --exclude-standard | grep -E '\.(js|mjs|cjs|jsx|ts|tsx|php|go|rb|java|kts?|rs|exs?|cs|swift|dart)$|(^|/)(package\.json|composer\.json|go\.mod|Cargo\.toml)$')" ] && echo "python-only: ok" && [ -z "$(git grep --untracked -n -I -E 'sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' | cut -d: -f1,2)" ] && echo "secrets: ok" && [ -z "$(git grep --untracked -n -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/' | grep -v -E '@example\.(com|org|net)|git@github\.com' | cut -d: -f1,2)" ] && echo "personal-data: ok" && f="$(git rev-parse --git-common-dir)/info/denylist" && { [ ! -s "$f" ] || [ -z "$(git grep --untracked -l -i -I -F -f "$f")" ]; } && echo "denylist: ok" && echo "worklog: $(wc -l < .worklog/README.md)" && echo GATES-PASS
EOF
sh .git/gates.sh
timeout: 400000
```

```
Checked 42 packages in 1ms
298 files left unchanged
All checks passed!
Success: no issues found in 287 source files
2036 passed in 63.31s (0:01:03)
2036 passed in 62.21s (0:01:02)
python-only: ok
secrets: ok
personal-data: ok
denylist: ok
worklog:      196
GATES-PASS
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add pyproject.toml src/receipts/service/hooks.py tests/service/hooks.py tests/service/test_hooks_install.py tests/service/test_hooks_uninstall.py && git commit -q -F - <<'EOF'
feat(service): install and uninstall the post-commit hook

install_hook writes a /bin/sh hook with quoted absolute paths, chains a
hook that was already there as post-commit.local when forced, and
refuses a hooks folder outside .git, because the hook holds absolute
paths and must never be committed. uninstall_hook removes only a hook
with the receipts marker line and puts the old hook back. The file no
longer needs a ruff per-file ignore, since git runs in evidence.

Decision: D3
Decision: D11
EOF
git log -1 --format='%h %s' && uv run --quiet --script scripts/githooks/commit_msg.py --range 0375927..HEAD
```

```
2574788 feat(service): install and uninstall the post-commit hook
commit-msg: checked 2 commits
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat > src/receipts/cli/render/hooks.py <<'EOF'
"""Output for the post-commit hook: what `hook install` and `hook uninstall` did."""

from receipts.cli.render import console
from receipts.errors import format_path
from receipts.service.hooks import HookChange


def print_installed(change: HookChange) -> None:
    """Say where the hook went, whether the old one runs first, and what each commit does now."""
    console.print(f"Installed the post-commit hook in {format_path(change.hook)}.")
    if change.chained:
        console.print("Your old hook runs first, as post-commit.local.")
    console.print("Each commit now runs receipts verify; exams run in the background.")


def print_uninstalled(change: HookChange) -> None:
    """Say that the hook was removed and the old one restored, or that there was none."""
    if not change.changed:
        console.print(f"No receipts hook in {format_path(change.repo.root)}.")
… 62 more lines
```

```
1 file reformatted, 299 files left unchanged
All checks passed!
Success: no issues found in 289 source files
                                                                                
 Usage: receipts hook [OPTIONS] COMMAND [ARGS]...                               
                                                                                
 Run receipts verify after each commit.                                         
                                                                                
╭─ Options ────────────────────────────────────────────────────────────────────╮
│ --help        <bool>  Show this message and exit.                            │
╰──────────────────────────────────────────────────────────────────────────────╯
╭─ Commands ───────────────────────────────────────────────────────────────────╮
│ install    Install the post-commit hook in the repository around the folder. │
│ uninstall  Remove the post-commit hook, and put back the hook it replaced.   │
╰──────────────────────────────────────────────────────────────────────────────╯

```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_hook.py
content: from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.errors import format_path
from receipts.service.session import Session
from tests.cli.runner import read_plain, run_cli, squash
from tests.repos import TempRepo
from tests.service.hooks import FOREIGN, hooks_folder, write_foreign_hook
from tests.service.repos import link_practice

INSTALLED = "Each commit now runs receipts verify; exams run in the background."


@pytest.fixture
def linked(session: Session, stored_maya: Profile, git_repo_in_cwd: TempRepo) -> TempRepo:
    """The working repository, linked to Maya."""
    link_practice(session, stored_maya, git_repo_in_cwd)
    return git_repo_in_cwd
… 106 more lines
```

```
Created file successfully: tests/cli/test_hook.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && uv run --locked ruff format . | tail -1; uv run --locked ruff check --fix . | tail -8; uv run --locked mypy | tail -5; uv run --locked pytest tests/cli/test_hook.py 2>&1 | tail -30
```

```
301 files left unchanged
   --> tests/cli/test_hook.py:123:65
    |
123 | def test_installing_twice_prints_the_same_lines(tmp_path: Path, linked: TempRepo) -> None:
    |                                                                 ^^^^^^
124 |     first = read_plain(tmp_path, "hook", "install")
    |

Found 2 errors.
Success: no issues found in 290 source files
..........                                                               [100%]
10 passed in 1.24s
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && uv run --locked ruff check . | grep -E "^(ARG|[A-Z]+[0-9]+)|-->"
```

```
ARG001 Unused function argument: `stored_maya`
  --> tests/cli/test_hook.py:84:21
ARG001 Unused function argument: `linked`
   --> tests/cli/test_hook.py:123:65
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_hook.py
oldString: def test_installing_twice_prints_the_same_lines(tmp_path: Path, linked: TempRepo) -> None:
newString: @pytest.mark.usefixtures("linked")
def test_installing_twice_prints_the_same_lines(tmp_path: Path) -> None:
```

```
Edited tests/cli/test_hook.py (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_hook.py
oldString: def test_install_without_a_linked_repository_fails(
    tmp_path: Path, stored_maya: Profile, git_repo_in_cwd: TempRepo
) -> None:
newString: @pytest.mark.usefixtures("stored_maya")
def test_install_without_a_linked_repository_fails(
    tmp_path: Path, git_repo_in_cwd: TempRepo
) -> None:
```

```
Edited tests/cli/test_hook.py (1 replacement)
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && uv run --locked ruff format . | tail -1; uv run --locked ruff check --fix . | tail -3; uv run --locked mypy | tail -2; python3 - <<'EOF'
import subprocess
from pathlib import Path
def run(p, muts, tests):
    p = Path(p); orig = p.read_text()
    try:
        for name,(a,b) in muts.items():
            assert a in orig, name
            p.write_text(orig.replace(a,b))
            r = subprocess.run(["uv","run","--locked","pytest",*tests,"-p","no:cacheprovider"],capture_output=True,text=True)
            f=[l for l in r.stdout.splitlines() if l.startswith("FAILED")]
            print(name,"->",len(f),[x.split("::")[1].split(" ")[0] for x in f][:2])
    finally: p.write_text(orig)
run("src/receipts/cli/render/hooks.py", {"chained-line": ("    if change.chained:\n        console.print(\"Your old","    if False:\n        console.print(\"Your old")}, ["tests/cli/test_hook.py"])
EOF
git status --short
```

```
301 files left unchanged
All checks passed!
Success: no issues found in 290 source files
chained-line -> 1 ['test_install_with_force_says_the_old_hook_runs_first']
 M src/receipts/cli/__init__.py
?? src/receipts/cli/hook.py
?? src/receipts/cli/render/hooks.py
?? tests/cli/test_hook.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sh .git/gates.sh
timeout: 400000
```

```
Checked 42 packages in 1ms
301 files left unchanged
All checks passed!
Success: no issues found in 290 source files
2046 passed in 65.26s (0:01:05)
2046 passed in 63.11s (0:01:03)
python-only: ok
secrets: ok
personal-data: ok
denylist: ok
worklog:      196
GATES-PASS
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add src/receipts/cli/__init__.py src/receipts/cli/hook.py src/receipts/cli/render/hooks.py tests/cli/test_hook.py && git commit -q -F - <<'EOF'
feat(cli): add receipts hook install and uninstall

Both take --repo, as verify does, and install takes --force to keep a
post-commit hook that is there. Output goes through render/hooks.py:
where the hook went, whether the old hook runs first, and what each
commit does now.

Decision: D3
EOF
git log -1 --format='%h %s' && uv run --quiet --script scripts/githooks/commit_msg.py --range 0375927..HEAD
```

```
99c1dfa feat(cli): add receipts hook install and uninstall
commit-msg: checked 3 commits
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sed -n 1,60p tests/service/test_verifying_exam.py; sed -n 95,150p tests/service/test_verifying_exam.py; sed -n 90,125p tests/cli/test_verify_exam.py; wc -l src/receipts/service/verifying.py tests/service/test_verifying_exam.py
```

```
import dataclasses

import pytest
from pydantic_ai import Agent

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.examiner.schema import ExamContext, Verdict
from receipts.service.session import Session
from receipts.service.verifying import find_repo, verify
from receipts.settings import ExamMode
from tests.examiner.fakes import Script, make_agent
from tests.examiner.samples import make_verdict
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.examining import (
    IN_BACKGROUND,
    OFFLINE,
    SKIPPED,
    fake_popen,
    is_lock_held,
    use_agent,
    use_examiner,
)
from tests.service.repos import link_practice, verify_repo


def set_exam_mode(session: Session, mode: ExamMode) -> Session:
    """Return the session with its settings in the given exam mode."""
```

… 125 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
from pathlib import Path
p = Path("tests/service/test_verifying_exam.py")
s = p.read_text()
func = '''def set_exam_mode(session: Session, mode: ExamMode) -> Session:
    """Return the session with its settings in the given exam mode."""
    return dataclasses.replace(
        session, settings=dataclasses.replace(session.settings, exam_mode=mode)
    )


'''
assert func in s
s = s.replace(func, "")
s = s.replace("    fake_popen,\n    is_lock_held,\n", "    fake_popen,\n    is_lock_held,\n    set_exam_mode,\n")
p.write_text(s)
q = Path("tests/service/examining.py")
t = q.read_text()
t = t.replace("import fcntl\nimport subprocess\n", "import dataclasses\nimport fcntl\nimport subprocess\n")
t = t.replace("from receipts.service.session import Session\n", "from receipts.service.session import Session\nfrom receipts.settings import ExamMode\n")
… 73 more lines
```

```
1:import dataclasses
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
from pathlib import Path
p = Path("src/receipts/service/verifying.py")
s = p.read_text()
s = s.replace("_IN_BACKGROUND", "IN_BACKGROUND")
s = s.replace('''def verify(
    session: Session, profile: Profile, repo: RepoLink, *, exam: bool = True
) -> VerifyReport:
    """Scan the new commits, issue a receipt for each step they prove, and examine them."""''', '''def verify(
    session: Session,
    profile: Profile,
    repo: RepoLink,
    *,
    exam: bool = True,
    background: bool = False,
) -> VerifyReport:
    """Scan the new commits, issue a receipt for each step they prove, and examine them.

    With `background`, an inline exam starts apart from this run instead, as in the hook.
    """''')
… 47 more lines
```

```
diff --git a/src/receipts/cli/context.py b/src/receipts/cli/context.py
index a7409cf..21b1f63 100644
--- a/src/receipts/cli/context.py
+++ b/src/receipts/cli/context.py
@@ -31,8 +31,11 @@ def get_options(ctx: typer.Context) -> Options:
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
from pathlib import Path
c = Path("src/receipts/cli/context.py")
s = c.read_text()
a = s.index("        if hook:\n            print_hook_error")
b = s.index("        raise typer.Exit(1) from None")
s = s[:a] + '''        if isinstance(error, ReceiptsError):
            message, hint = error.message, error.hint
        else:
            message = f"unexpected failure ({type(error).__name__})."
            hint = "Run the command again with --debug to see the traceback."
        if hook:
            render_hooks.print_hook_error(message)
            return
        render.print_error(message, hint)
''' + s[b:]
s = s.replace("from receipts.cli import render\n", "from receipts.cli import render\nfrom receipts.cli.render import hooks as render_hooks\n")
c.write_text(s)

r = Path("src/receipts/cli/render/hooks.py")
… 53 more lines
```

```
1 file reformatted, 301 files left unchanged
Found 1 error (1 fixed, 0 remaining).
Success: no issues found in 291 source files
........................................................................ [ 50%]
........................................................................ [ 67%]
........................................................................ [ 83%]
.....................................................................    [100%]
429 passed in 35.14s
```

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_verify_hook.py
content: from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError, format_path
from receipts.service.session import Session
from tests.cli.runner import run_cli
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.examining import fake_popen
from tests.service.repos import link_practice

RECEIPT = "receipts: receipt for Typed functions and modules (Python 1)"
BACKGROUND = "receipts: exams run in the background; receipts status shows them."


def test_the_hook_prints_one_line_per_receipt_and_that_the_exam_runs_in_the_background(
    committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
) -> None:
… 120 more lines
```

```
Created file successfully: tests/cli/test_verify_hook.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && uv run --locked ruff format . | tail -1; uv run --locked ruff check --fix . | tail -8; uv run --locked mypy | tail -5; uv run --locked pytest tests/cli/test_verify_hook.py tests/service/test_verifying_background.py 2>&1 | tail -30; grep -n "pending" src/receipts/cli/render/progress.py | head
```

```
1 file reformatted, 302 files left unchanged
130 +     assert line.startswith("receipts: ")
131 +     assert "RECEIPTS_EXAM_MODE" in line
132 |
    |
note: This is an unsafe fix and may change runtime behavior

Found 1 error.
1 unsafe fix available with `--fix --unsafe-fixes`.
Success: no issues found in 292 source files
        run_cli(home, "verify", "--hook")
    
>       assert "1 exam pending" in run_cli(home, "status").stdout
E       AssertionError: assert '1 exam pending' in 'Status for maya → Python backend engineer · revision 1\nProof: claimed 0 · evidenced 1 · examined 0 · defended 0 · rejected 0\nProven: Python 1\n692 of 724 minutes to go · 35 sessions at 20 min a day · ETA 2027-01-11\nPending exams: 1\n'
E        +  where 'Status for maya → Python backend engineer · revision 1\nProof: claimed 0 · evidenced 1 · examined 0 · defended 0 · rejected 0\nProven: Python 1\n692 of 724 minutes to go · 35 sessions at 20 min a day · ETA 2027-01-11\nPending exams: 1\n' = <Result okay>.stdout
E        +    where <Result okay> = run_cli(PosixPath('/private/var/folders/…/T/pytest-of-<user>/pytest-1161/test_the_hook_runs_no_exam_inl0'), 'status')

~/projects/proxify-hackathon-2026/tests/cli/test_verify_hook.py:40: AssertionError
__________ test_a_failure_before_the_session_opens_is_a_hook_line_too __________

committed = (PosixPath('/private/var/folders/…/T/pytest-of-<user>/pytest-1161/test_a_failure_before_the_sess0'), '1fc28ef8a96d63f3c6bc9bd77af9d2e4eb8f863c')
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x10af2ef30>

    def test_a_failure_before_the_session_opens_is_a_hook_line_too(
        committed: tuple[Path, str], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        home, _ = committed
        monkeypatch.setenv("RECEIPTS_EXAM_MODE", "sometimes")
    
        result = run_cli(home, "verify", "--hook")
```

… 13 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
from pathlib import Path
c = Path("src/receipts/cli/context.py")
s = c.read_text()
s = s.replace('''        if hook:
            render_hooks.print_hook_error(message)
            return
        render.print_error(message, hint)
        raise typer.Exit(1) from None''', '''        if hook:
            render_hooks.print_hook_error(message)
        else:
            render.print_error(message, hint)
        raise typer.Exit(0 if hook else 1) from None''')
c.write_text(s)
t = Path("tests/cli/test_verify_hook.py")
s = t.read_text()
s = s.replace('assert "1 exam pending" in run_cli(home, "status").stdout', 'assert "Pending exams: 1" in run_cli(home, "status").stdout')
s = s.replace('''    assert line.startswith("receipts: ") and "RECEIPTS_EXAM_MODE" in line''', '''    assert line.startswith("receipts: ")
    assert "RECEIPTS_EXAM_MODE" in line''')
t.write_text(s)
… 2 more lines
```

```
303 files left unchanged
All checks passed!
Success: no issues found in 292 source files
..........                                                               [100%]
10 passed in 3.40s
def command_session(ctx: typer.Context, *, hook: bool = False) -> Iterator[Session]:
    """Open a session for one command, and turn its failures into a message and exit code 1.

    In a hook, a failure is one line on stderr and the command still exits 0.
    """
    options = get_options(ctx)
    env = (
        {**os.environ, "RECEIPTS_HOME": str(options.home)}
        if options.home is not None
        else os.environ
    )
    try:
        with open_session(Settings.from_env(env), date.today()) as session:
            yield session
    except (typer.Exit, typer.Abort, typer.TyperException):
        raise
    except Exception as error:
        if options.debug:
            raise
        if isinstance(error, ReceiptsError):
            message, hint = error.message, error.hint
        else:
            message = f"unexpected failure ({type(error).__name__})."
            hint = "Run the command again with --debug to see the traceback."
        if hook:
```

… 4 more lines

→ `write`

```
path: ~/projects/proxify-hackathon-2026/tests/cli/test_hook_end_to_end.py
content: import subprocess

import pytest

from receipts.domain.profile import Profile
from receipts.service.hooks import install_hook
from receipts.service.session import Session
from tests.practice import UTIL
from tests.repos import TempRepo
from tests.service.hooks import hooks_folder, write_foreign_hook
from tests.service.repos import link_practice

pytestmark = pytest.mark.usefixtures("stored_maya")


@pytest.fixture
def hooked(
    session: Session, stored_maya: Profile, git_repo: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> TempRepo:
    """A linked repository whose own hook was kept as post-commit.local, and receipts' installed."""
… 40 more lines
```

```
Created file successfully: tests/cli/test_hook_end_to_end.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && uv run --locked ruff format . | tail -1; uv run --locked ruff check --fix . | tail -8; uv run --locked mypy | tail -2; uv run --locked pytest tests/cli/test_hook_end_to_end.py 2>&1 | tail -30
```

```
304 files left unchanged
All checks passed!
Success: no issues found in 293 source files
___________ test_a_commit_runs_the_old_hook_then_stores_the_receipt ____________

session = Session(store=<receipts.store.store.Store object at 0x108dfd010>, graph=<receipts.domain.skills.SkillGraph object at 0...e-haiku-5-5', llm_timeout_s=45.0, fault=None, exam_mode=<ExamMode.INLINE: 'inline'>), today=datetime.date(2026, 12, 7))
stored_maya = Profile(id=1, handle='maya', experience_years=5.0, daily_minutes=20, skills={5: SkillLevel(skill_id=5, level=3, years=...thon backend engineer', targets={75: 3, 430: 3, 377: 3, 92: 2, 14: 2, 414: 2, 13: 2, 233: 2, 1183: 1, 1203: 1, 19: 1}))
hooked = TempRepo(root=PosixPath('/private/var/folders/…/T/pytest-of-<user>/pytest-1163/test_a_commit_runs_the_old_hoo0/repo'))

    def test_a_commit_runs_the_old_hook_then_stores_the_receipt(
        session: Session, stored_maya: Profile, hooked: TempRepo
    ) -> None:
        result = commit_util(hooked)
    
        receipts = session.store.receipts.list_for(stored_maya.id)
        assert list(receipts) == ["python:1:typed-functions"]
        assert (
            receipts["python:1:typed-functions"].commit_sha
            == hooked.git("rev-parse", "HEAD").stdout.strip()
        )
        assert (hooked.root / ".git" / "local-ran").read_text(encoding="utf-8") == "ran\n"
>       assert (
            "receipts: receipt for Typed functions and modules (Python 1)" in result.stdout.splitlines()
        )
E       AssertionError: assert 'receipts: receipt for Typed functions and modules (Python 1)' in ['[main (root-commit) 788cb45] Add util', ' 1 file changed, 10 insertions(+)', ' create mode 100644 app/util.py']
E        +  where ['[main (root-commit) 788cb45] Add util', ' 1 file changed, 10 insertions(+)', ' create mode 100644 app/util.py'] = <built-in method splitlines of str object at 0x108e75610>()
E        +    where <built-in method splitlines of str object at 0x108e75610> = '[main (root-commit) 788cb45] Add util\n 1 file changed, 10 insertions(+)\n create mode 100644 app/util.py\n'.splitlines
E        +      where '[main (root-commit) 788cb45] Add util\n 1 file changed, 10 insertions(+)\n create mode 100644 app/util.py\n' = CompletedProcess(args=['git', 'commit', '--message', 'Add util'], returncode=0, stdout='[main (root-commit) 788cb45] A...rtions(+)\n create mode 100644 app/util.py\n', stderr='receipts: receipt for Typed functions and modules (Python 1)\n').stdout

tests/cli/test_hook_end_to_end.py:50: AssertionError
```

… 3 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
from pathlib import Path
t = Path("tests/cli/test_hook_end_to_end.py")
s = t.read_text()
a = s.index("    assert (\n        \"receipts: receipt for")
b = s.index("\n\n\ndef test_a_failing")
s = s[:a] + '    # git sends a hook\'s stdout to its own stderr\n    assert result.stderr.splitlines() == ["receipts: receipt for Typed functions and modules (Python 1)"]' + s[b:]
t.write_text(s)
EOF
uv run --locked ruff format . | tail -1; uv run --locked ruff check --fix . | tail -8; uv run --locked mypy | tail -2; uv run --locked pytest tests/cli/test_hook_end_to_end.py 2>&1 | tail -5; sed -n 36,50p tests/cli/test_hook_end_to_end.py
```

```
1 file reformatted, 303 files left unchanged
All checks passed!
Success: no issues found in 293 source files
..                                                                       [100%]
2 passed in 3.33s


def test_a_commit_runs_the_old_hook_then_stores_the_receipt(
    session: Session, stored_maya: Profile, hooked: TempRepo
) -> None:
    result = commit_util(hooked)

    receipts = session.store.receipts.list_for(stored_maya.id)
    assert list(receipts) == ["python:1:typed-functions"]
    assert (
        receipts["python:1:typed-functions"].commit_sha
        == hooked.git("rev-parse", "HEAD").stdout.strip()
    )
    assert (hooked.root / ".git" / "local-ran").read_text(encoding="utf-8") == "ran\n"
    # git sends a hook's stdout to its own stderr
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
import subprocess
from pathlib import Path
def run(p, muts, tests):
    p = Path(p); orig = p.read_text()
    try:
        for name,(a,b) in muts.items():
            assert a in orig, name
            p.write_text(orig.replace(a,b))
            r = subprocess.run(["uv","run","--locked","pytest",*tests,"-p","no:cacheprovider"],capture_output=True,text=True)
            f=[l for l in r.stdout.splitlines() if l.startswith("FAILED")]
            print(name,"->",len(f),[x.split("::")[1].split(" ")[0] for x in f][:2])
    finally: p.write_text(orig)
T=["tests/cli/test_verify_hook.py","tests/cli/test_hook_end_to_end.py","tests/service/test_verifying_background.py"]
run("src/receipts/cli/context.py",{"exit0":("Exit(0 if hook else 1)","Exit(1)")},T)
run("src/receipts/cli/progress.py",{"terse":("        if hook:\n            render_hooks","        if False:\n            render_hooks")},T)
run("src/receipts/service/verifying.py",{"background":("if background and mode is ExamMode.INLINE","if False")},T)
EOF
git status --short
```

```
exit0 -> 3 ['test_a_failure_in_the_hook_is_one_line_on_stderr_with_no_hint_and_exit_0', 'test_an_unexpected_failure_in_the_hook_names_only_its_type_and_exits_0']
terse -> 6 ['test_the_hook_prints_one_line_per_receipt_and_that_the_exam_runs_in_the_background', 'test_the_hook_with_exams_off_prints_the_receipt_and_starts_nothing']
background -> 2 ['test_the_hook_prints_one_line_per_receipt_and_that_the_exam_runs_in_the_background', 'test_background_makes_an_inline_exam_start_apart_and_leaves_the_receipt_pending']
 M src/receipts/cli/context.py
 M src/receipts/cli/progress.py
 M src/receipts/cli/render/hooks.py
 M src/receipts/service/verifying.py
 M tests/service/examining.py
 M tests/service/test_verifying_exam.py
?? tests/cli/test_hook_end_to_end.py
?? tests/cli/test_verify_hook.py
?? tests/service/test_verifying_background.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && wc -l src/receipts/cli/*.py src/receipts/cli/render/hooks.py src/receipts/service/verifying.py tests/cli/test_verify_hook.py tests/cli/test_hook_end_to_end.py tests/service/examining.py | sort -n | tail -4; sh .git/gates.sh
timeout: 400000
```

```
     140 tests/service/examining.py
     141 tests/cli/test_verify_hook.py
     156 src/receipts/service/verifying.py
    1069 total
Checked 42 packages in 1ms
304 files left unchanged
All checks passed!
Success: no issues found in 293 source files
2061 passed in 65.72s (0:01:05)
2061 passed in 66.83s (0:01:06)
python-only: ok
secrets: ok
personal-data: ok
denylist: ok
worklog:      196
GATES-PASS
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add src/receipts/cli/context.py src/receipts/cli/progress.py src/receipts/cli/render/hooks.py src/receipts/service/verifying.py tests/service/examining.py tests/service/test_verifying_exam.py tests/service/test_verifying_background.py tests/cli/test_verify_hook.py && git commit -q -F - <<'EOF'
feat(cli): add verify --hook for the post-commit hook

verify takes background, which makes an inline exam start apart from the
run, and --hook sets it. The hook prints one line per receipt and one
line when an exam started, and never anything else. command_session
takes hook: a failure, an unexpected one included, becomes one line on
stderr with no hint, and the command exits 0; --debug still raises.

Decision: D3
EOF
git add tests/cli/test_hook_end_to_end.py && git commit -q -F - <<'EOF'
test(cli): commit through the installed hook end to end

A real git commit runs the chained old hook and then receipts verify
--hook, and the receipt lands in the store. A hook that fails, here on
an invalid exam mode, never fails the commit.

Decision: D3
EOF
… 1 more lines
```

```
0c75d88 test(cli): commit through the installed hook end to end
9fc5543 feat(cli): add verify --hook for the post-commit hook
99c1dfa feat(cli): add receipts hook install and uninstall
2574788 feat(service): install and uninstall the post-commit hook
9fc5f06 feat(evidence): add hooks_dir and common_dir to GitRepo
commit-msg: checked 5 commits
```

S7a is built: five commits, nothing pushed. All gates and guards pass, but I haven't run a review. I left the plan's S7a checkboxes unticked, since I may not touch `docs/`.

**Commits** (all trailers `Decision: D3`, plus `D11` where noted)
- `9fc5f06` feat(evidence): add hooks_dir and common_dir to GitRepo (D3, D11)
- `2574788` feat(service): install and uninstall the post-commit hook (D3, D11)
- `99c1dfa` feat(cli): add receipts hook install and uninstall (D3)
- `9fc5543` feat(cli): add verify --hook for the post-commit hook (D3)
- `0c75d88` test(cli): commit through the installed hook end to end (D3)

**Final gate lines**, run before each commit; the last run covered all the files:
- lock: `Checked 42 packages`
- format: `304 files left unchanged`
- lint: `All checks passed!`
- types: `Success: no issues found in 293 source files`
- tests: `2061 passed`
- tests as CI: `2061 passed`
- Python only, secrets, personal data, denylist: `ok` each
- work log: 196 lines
- commit rules: `checked 5 commits`

**Mutations** (each reverted afterwards; `git status` shows only my files):

| Rule | Mutation | Failing tests |
|---|---|---|
| marker check | drop the `MARKER in lines` test | 6, e.g. `test_a_hook_that_is_not_ours_is_refused_and_left_alone` |
| outside-`.git` refusal | `if False:` | 2, install and uninstall `..._outside_git...` |
| chain line | drop `_CHAIN` from the script | 2, e.g. `test_a_fresh_install_writes_an_executable_hook_with_the_spec_text` |
| uninstall restore | `if False:` before the rename | 1, `test_uninstall_puts_the_chained_hook_back` |
| "Your old hook runs first" line | `if False:` | 1, `test_install_with_force_says_the_old_hook_runs_first` |
| terse output | `--hook` uses the full report | 6, e.g. `test_the_hook_prints_one_line_per_receipt_and_that_the_exam_runs_in_the_background` |
| exit 0 | `Exit(1)` in hook mode | 3, e.g. `test_a_failure_in_the_hook_is_one_line_on_stderr_with_no_hint_and_exit_0` |
| background | `if False:` | 2, e.g. `test_background_makes_an_inline_exam_start_apart_and_leaves_the_receipt_pending` |

**Choices the spec didn't make**
- `HookChange.chained` is ambiguous. The comment says "a local exists afterwards", but uninstall prints `Restored your old hook.` when `chained`, and after a restore no local exists. On uninstall, `chained` means the old hook was restored. When nothing changed, it means a local exists.
- A first attempt at hook-mode errors failed with `generator didn't yield`, because `@contextmanager` can't skip its body when the session fails to open. Hook mode now prints its line and raises `typer.Exit(0)`.
- Git sends a hook's stdout to its own stderr. The end-to-end test therefore reads the receipt line from the commit's stderr, while `verify --hook` itself prints to stdout as specified.
- `git.py` would have gone over 200 lines, so I moved the remote-cleaning code into `evidence/_remote.py`. I made `_IN_BACKGROUND` public as `IN_BACKGROUND` so `render/hooks.py` can compare against it. I moved `set_exam_mode` into `tests/service/examining.py` so two test files share it.
- A foreign hook is detected by `is_file()` plus an exact marker line, so a hook that only mentions the marker in other text counts as foreign. A hook path that is a directory also counts as foreign.
- Installing twice reports `changed=True`, because the hook is always rewritten.
- The hook's lines use `soft_wrap=True`, so each stays on one line when stderr isn't a terminal.
- `hook install` and `hook uninstall` share one `--repo` option alias, `RepoOption`.

I put the gate chain in `.git/gates.sh`, which is untracked and inside the repository.
