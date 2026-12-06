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

## How it works

- [Product requirements](docs/prds/receipts.prd.md): the problem, the proof ladder, the five core
  capabilities and the extensions.
- [Specs](docs/specs/): architecture, planning (graph, gap, path), evidence (git, detectors,
  receipts) and the examiner.
- [Decision log](.worklog/README.md): the choices that shaped receipts, linked to their commits.

## How it was built

With coding agents. The rules every agent follows are in [AGENTS.md](AGENTS.md), and the agent
configuration is in `opencode.jsonc`, `.opencode/` and `.claude/`.
