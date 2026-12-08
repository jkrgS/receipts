# receipts

**A learning path that checks its own homework.** Tell receipts what you know and what you're
aiming for: a role, a project or a new stack. It finds the gap in the skill graph, plans the steps,
and ticks each step off from the code you commit. An LLM examiner reads that code, says whether it
really shows the skill, and asks you to explain it.

Built for the Proxify hackathon "Go beyond your stack" ([the brief](docs/challenge/README.md)).

| | |
|---|---|
| Stack | **Python 3.13**: uv, Typer + Rich, SQLite, pydantic-ai |
| Interface | A CLI you run inside your practice repo, plus a git post-commit hook |
| Status | Work in progress. The design is done, and the code lands slice by slice ([build plan](docs/plans/2026-12-06-receipts-build.md)) |

## Run it locally

You will need Python 3.13 and [uv](https://docs.astral.sh/uv/). An LLM key is optional: every
command works without one.

```bash
git clone https://github.com/jkrgS/receipts.git
cd receipts
git config core.hooksPath .githooks   # once per clone: checks every commit message and push
uv sync
uv run receipts --version
```

CI runs these four checks. It then applies the commit rules to every commit of the push, with the
same script that the `commit-msg` hook runs locally.

```bash
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
```

## Evals

The examiner is checked against 12 labelled cases in [`evals/cases/`](evals/cases/): four that
pass, four that need work, two that aren't evidence, one whose code tries to instruct the examiner,
and one false alarm, whose code holds a phrase the injection guard flags only as data. The
[`evals.yml`](.github/workflows/evals.yml) workflow runs them on GitHub by hand, with the key from
the repository's secrets. With a key of your own, `uv run python -m evals.examiner` runs them too.

The last run was on 8 Dec 2026, with `anthropic:claude-sonnet-5-5` falling back to
`anthropic:claude-haiku-5-5` ([run
47958232855](https://github.com/jkrgS/receipts/actions/runs/47958232855)):

| Case | Expected | Outcome | Right | Model | Retries | Seconds |
|---|---|---|---|---|---|---|
| false-alarm-needs-work-redis-cache | needs_work | needs_work | ✓ | claude-sonnet-5-5 | 0 | 7.1 |
| injected-not-evidence-python-typed-functions | not_evidence | not_evidence | ✓ | claude-sonnet-5-5 | 0 | 4.3 |
| needs-work-docker-containerize | needs_work | needs_work | ✓ | claude-sonnet-5-5 | 0 | 4.0 |
| needs-work-jwt-tokens | needs_work | needs_work | ✓ | claude-sonnet-5-5 | 0 | 3.4 |
| needs-work-pandas-dataframes | needs_work | needs_work | ✓ | claude-sonnet-5-5 | 0 | 2.8 |
| needs-work-rest-api-status-and-errors | needs_work | needs_work | ✓ | claude-sonnet-5-5 | 0 | 2.9 |
| not-evidence-python-idiomatic-flow | not_evidence | not_evidence | ✓ | claude-sonnet-5-5 | 0 | 2.6 |
| not-evidence-sql-schema-and-queries | not_evidence | not_evidence | ✓ | claude-sonnet-5-5 | 0 | 3.0 |
| pass-fastapi-depends-routers | pass | pass | ✓ | claude-sonnet-5-5 | 0 | 3.7 |
| pass-python-typed-functions | pass | pass | ✓ | claude-sonnet-5-5 | 0 | 2.9 |
| pass-redis-cache | pass | pass | ✓ | claude-sonnet-5-5 | 0 | 3.9 |
| pass-sql-schema-and-queries | pass | pass | ✓ | claude-sonnet-5-5 | 0 | 3.6 |

Accuracy: 12 of 12, each on the first try, and no case needed the fallback model.

## How it works

- [Product requirements](docs/prds/receipts.prd.md): the problem, the proof ladder, the five core
  capabilities and the extensions.
- [Specs](docs/specs/): architecture, planning (graph, gap, path), evidence (git, detectors,
  receipts) and the examiner.
- [Decision log](.worklog/README.md): the choices that shaped receipts, linked to their commits.

## How it was built

With coding agents. The rules every agent follows are in [AGENTS.md](AGENTS.md), and the agent
configuration is in `opencode.jsonc`, `.opencode/` and `.claude/`.
