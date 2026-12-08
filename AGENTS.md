# AGENTS.md

## What is this?

`receipts` is a Python CLI. It turns a developer's skills and a goal into a learning path, and it
ticks steps off from the code they commit. An LLM examiner judges that code and asks them to
explain it. It is our entry for the Proxify hackathon "Go beyond your stack"
(`docs/challenge/README.md`). **The stack is Python 3.13. Every source file is Python:** an entry
built in another stack is discarded. This file holds routing and rules only. How things work lives
in `docs/`.

## Working here

| Command | What it does |
|---|---|
| `uv sync` | Install the runtime and dev dependencies |
| `uv run receipts --help` | The CLI |
| `uv run ruff format . && uv run ruff check --fix .` | Format and lint |
| `uv run mypy` | Type-check (strict) |
| `uv run pytest` | Tests: no network, the LLM is faked |
| `GITHUB_ACTIONS=true uv run pytest --cov` | The tests as CI runs them, with the color Typer forces there and the 98% coverage floor |
| `/slice <n> [notes]` | Build slice S\<n\> of the plan on Sonnet 5.5. Start it in a new session (`.opencode/commands/slice.md`) |
| `/review <base>..HEAD` | Read-only review of a range by the Opus reviewer (`.opencode/agents/reviewer.md`) |
| `/check` | Every gate, auto-fixed where safe, then a report (`.claude/skills/check`) |
| `/decision <what>` | Log a decision in the work log, in the hackathon's format (`.claude/skills/decision`) |
| `git config core.hooksPath .githooks` | Once per clone: enables the commit-msg and pre-push guards |

## Where things are

| Need | Read |
|---|---|
| What we're building and why | `docs/prds/receipts.prd.md` |
| Modules, layering, idioms, settings, schema, CLI surface, tooling | `docs/specs/2026-12-06-receipts-architecture.md` |
| Skill graph, catalog overlay, goals, gap, path order, progress, replanning | `docs/specs/2026-12-06-receipts-planning.md` |
| Reading git, detectors, redaction, receipts, verify, the hook | `docs/specs/2026-12-06-receipts-evidence.md` |
| The examiner, grounding, failure handling, fault injection, explain-back, evals | `docs/specs/2026-12-06-receipts-examiner.md` |
| What to build next, slice by slice, and how a slice is run | `docs/plans/2026-12-06-receipts-build.md` |
| Git, commit format, decision trailers, code style, Markdown, tests, privacy | `docs/conventions.md` |
| Why a decision was made | `.worklog/README.md` |
| Agent permissions, formatter, commands, reviewer, skills | `opencode.jsonc`, `.opencode/`, `.claude/` |
| The challenge brief, scoring, rules, stack tiers | `docs/challenge/` |

## Rules

- **Hackathon rules are hard constraints.**
  - Never rewrite history: no rebase, squash, amend, force-push, `filter-branch` or `filter-repo`.
  - Never commit secrets, `.env` values, or personal data (emails, home paths, account ids). This
    covers fixtures and logs too. A test that needs a fake key builds it at runtime
    (`"sk-ant-" + "x" * 24`), because a literal one trips secret scanning.
  - Never bring in code or text from any other codebase.
- **Fix everything.** Every finding is fixed before its slice closes, whatever its severity: from a
  review, a gate, CI or your own reading, nits included. Nothing is deferred or waved through as
  pre-existing, and a gate that can't run counts as failing until whatever stops it is fixed. If
  you think a finding is wrong, tell the owner why instead of leaving it.
- **Agent permissions** (`opencode.jsonc`, `.claude/settings.json`) ask before every push and every
  spec edit, and deny history rewrites, `.env` reads, local eval runs and edits to the starter kit's
  files. Never work around a denial: ask the owner.
- **Decisions.** Every real choice gets a `Dn` entry in `.worklog/README.md`, in the same commit as
  the first work that carries it out, or earlier. Every commit that carries it out ends with a
  `Decision: Dn` trailer. Keep entries to about 12 lines, because the log must stay under 200.
- **Commits.** Conventional commits (`docs/conventions.md`). No AI attribution, no `Co-authored-by`.
  Do not push without the owner's approval.
- **Model split.** The PRD, specs, plan and reviews come from the strongest model. Each slice of the
  build plan is implemented by Sonnet with fresh context: a subagent the planning session launches,
  or a new session running `/slice`. If the spec is ambiguous or wrong, stop and flag it; do not
  guess, and do not change the spec silently.
- **Layering.** `cli → service → {domain, catalog, evidence, examiner, store}`; the full import
  table is architecture spec §2.
  - `domain` is pure: no third-party imports, no IO, no clock (pass `today`).
  - Types that two layers share live in `domain`. Only `service` combines layers, and only `cli`
    imports Typer or Rich.
  - `tests/test_architecture.py` enforces this.
- **Python idioms** (architecture spec §3):
  - 3.13 features: `type` aliases, PEP 695 generics, `match`, `StrEnum`, frozen slotted
    dataclasses.
  - Full annotations, clean under `mypy --strict`; ruff-clean.
  - `pathlib` over `os.path`; no `shell=True`; no `print` outside `cli/render`.
- **Formatting and lint.** opencode formats every Python file an agent edits with the project's
  ruff (`opencode.jsonc`); in other tools, run `uv run ruff format <file>` after each edit. Lint and
  type errors are yours: run `/check` before every commit. The linters are ruff and mypy; there is
  no JavaScript tooling here.
- **The LLM is optional.** Every command works without `ANTHROPIC_API_KEY`. Failures degrade
  visibly and never crash. Only two boundaries may catch blindly: `examiner/service.py`, and
  `command_session` in `cli/context.py`, which prints an error and a hint, not a traceback.
- **Tests.** pytest, no network. The LLM is faked with `FunctionModel` and git uses temporary repos.
  A bug fix starts with a failing test.
- **Modules stay small**: one responsibility, 200 lines at most, tests included.
- **This file holds rules, not descriptions of units.** What a module or function does goes in its
  docstring. Edit this file only when a rule changes.

## Documents

| Folder | Purpose | Naming |
|---|---|---|
| `docs/prds/` | Product requirements | `<topic>.prd.md` |
| `docs/specs/` | How it works: contracts the code must meet | `YYYY-MM-DD-<topic>.md` |
| `docs/plans/` | Build plans with checklists and rulings | `YYYY-MM-DD-<topic>.md` |
| `.worklog/README.md` | Decision log in the hackathon's format (`D1`, `D2`, …) | the starter's path |

Documents in `docs/prds/`, `docs/specs/` and `docs/plans/` carry YAML frontmatter with
`status: draft | ready | in-progress | done`. Tick a plan's checkboxes as its slices land.
