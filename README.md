# receipts

[![CI][ci-badge]][ci]

**A learning path that checks its own homework.** Tell receipts what you know and what you're aiming
for: a role, a project or a new stack, from a list or in your own words. It finds the gap in the
skill graph, plans the steps, and ticks each step off from the code you commit. An LLM examiner
reads that code, says whether it really shows the skill, and asks you to explain it.

**Why.** Most learning paths tick a step off when you click "done", which records intent, not skill.
With coding agents writing more of the code, "I built it" doesn't even mean "I learned it". receipts
asks for proof. It ticks a step off when a commit of yours shows the skill; a step you only `claim`
counts too, but stays on the lowest rung. An LLM examiner reads the code behind each receipt and
cites the lines it judged, and `receipts defend` asks you to explain a line you wrote. Each step's
proof climbs a ladder (claimed, evidenced, examined, defended), so you, a mentor or a team lead can
see how strong it is; `receipts export` turns it into a portfolio linked to your commits.

Built for the Proxify hackathon "Go beyond your stack" ([the brief](docs/challenge/README.md)).

**The demo video** (2:59) is a terminal recording of a real run with the real examiner: Maya's
week, a simulated timeout (`RECEIPTS_LLM_FAULT`) whose receipt still counts and whose exam is
retried, the hook, `defend`, and the evals. A badge in the corner names each capability as it
appears.

https://github.com/user-attachments/assets/630a6eb1-bf54-449c-9da0-22f77cc1d12f

The same file is on the
[v0.1.0 release](https://github.com/jkrgS/receipts/releases/download/v0.1.0/receipts-demo.mp4).

| | |
|---|---|
| Stack | **Python 3.13**: uv, Typer + Rich, SQLite through `sqlite3`, pydantic-ai |
| Interface | A CLI you run inside your practice repo, plus a git post-commit hook |
| LLM | Claude Sonnet 5.5, falling back to Claude Haiku 5.5; every command works without a key |
| Checks | ruff, mypy `--strict`, 3,849 test cases with no network, property tests, a 98% coverage floor, and CI on every push |

**The examiner's verdict on a commit**, citing the lines it judged:

![The examiner's verdict on a receipt, with its citations](docs/images/examiner-verdict.png)

**When both models fail** (here a simulated timeout), the receipt still counts and the exam waits
for a retry:

![Both models time out, and the receipt still counts](docs/images/llm-timeout.png)

## Try it in a minute

You will need Python 3.13, git and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/jkrgS/receipts.git
cd receipts
uv sync
uv run receipts demo --no-llm
```

The demo replays a week in the life of Maya, a TypeScript developer who is learning Python backend
work, in a new temporary folder: her profile, her gap, her path, three commits that earn receipts,
her portfolio, and a change of goal. It never touches your own repositories, and it ends by saying
where its data is.

With an Anthropic key in `ANTHROPIC_API_KEY`, `uv run receipts demo --pause` also runs the examiner
on each receipt. Its third `verify` makes both models time out on purpose, so you see a failed call
leave the receipt standing and the exam wait for a retry.

## Use it on your own code

From the receipts folder, make the command reachable, then work in any git repository:

```bash
alias receipts="uv run --project $PWD receipts"
cd ~/code/my-practice-repo
receipts init --handle you --goal python-backend --daily-minutes 30 --years 3
receipts profile skill set TypeScript 4 --years 6
receipts gap
receipts path
receipts next
# write the code the step asks for, commit it, then:
receipts verify
receipts hook install    # from now on, each commit runs verify
```

`receipts goals` lists the roles and projects; `stack:<skill>` aims at a new stack, as in
`stack:fastapi`; and `receipts profile goal describe "a FastAPI service with Redis"` takes a goal in
your own words: the examiner reads it onto the skill graph, and when it can't, as without a key, the
skills it names stand in. receipts keeps its data in your user data folder, or in `--home` or
`RECEIPTS_HOME`.

## The five capabilities

| Capability | Commands | What you get | Code |
|---|---|---|---|
| Skill profile | `init`, `profile show`, `profile skill set`, `profile goal set`, `profile goal describe` | Your skills with their levels and years, and a goal: a role, a project or a new stack, from a template or in your own words | [`domain/profile.py`](src/receipts/domain/profile.py), [`domain/own_goals.py`](src/receipts/domain/own_goals.py), [`service/profiles.py`](src/receipts/service/profiles.py) |
| Gap analysis | `gap`, `gap --add Kubernetes --remove "GitHub Actions"` | What the goal needs that you lack, from the skill graph, with what carries over from what you know; your additions and removals are kept | [`domain/gap.py`](src/receipts/domain/gap.py) |
| Learning path | `path` | Steps in waves, core skills first, each with its minutes (fewer where your skills carry over), the proof it needs, and an ETA at your daily minutes | [`domain/path.py`](src/receipts/domain/path.py) |
| Progress check | `verify`, `next`, `status`, `receipt STEP`, `claim`, `skip` | Receipts from your commits, the next step, proof by level, and, when the goal or your skills change, a new revision that keeps your progress | [`domain/progress.py`](src/receipts/domain/progress.py), [`domain/replan.py`](src/receipts/domain/replan.py), [`evidence/detectors/`](src/receipts/evidence/detectors/) |
| Agent feature | `verify`, `exam`, `defend`, `profile goal describe` | An examiner reads the code behind each receipt, cites its lines, and raises or rejects the proof; `defend` asks you about a line you wrote and grades your answer; and it reads a goal in your own words onto the skill graph | [`examiner/service.py`](src/receipts/examiner/service.py), [`examiner/grounding.py`](src/receipts/examiner/grounding.py), [`examiner/limits.py`](src/receipts/examiner/limits.py) |

## The examiner, and when it fails

Each receipt climbs a ladder: claimed, evidenced (a detector found the code in a commit), examined
(the model judged it) and defended (you explained it), or rejected.

- **Grounded.** Every verdict cites lines of your code, and a validator checks each quote against
  the evidence. A made-up citation goes back to the model, three tries at most.
- **Guarded.** Code, or an answer, that tries to instruct the examiner can never pass.
- **Fallback and deadlines.** Sonnet 5.5 falls back to Haiku 5.5, each with its own timeout.
- **Never fatal.** With no key, a timeout, an outage, a refusal or an answer that won't validate,
  the receipt stays evidenced, the exam waits, the reason is shown and logged, and
  `receipts exam --pending` retries it later.
- **Faults on demand.** `RECEIPTS_LLM_FAULT` swaps the models for fakes, so every failure can be
  shown on screen: `timeout`, `api_error`, `primary_down`, `ungrounded`, `invalid` or `refusal`.
- **Goals in your own words.**
  `receipts profile goal describe "a Slack bot that summarizes threads"` asks the examiner which of
  the graph's skills the goal needs, up to eight, each with a level and a reason. A name the graph
  doesn't have goes back to it, three tries at most. When it can't answer, the skills your words
  name stand in, as FastAPI and Redis do in `"a FastAPI service with Redis"`, and receipts says why.
- **Breaker and budget.** Three failed calls in a row pause the examiner for five minutes, so a dead
  provider isn't called on every commit; then one trial call goes through. No pause lasts longer
  than five minutes, even after the clock is set back. A day's successful calls stop at a token
  budget, counted by your local date. While either limit holds, exams wait for
  `receipts exam --pending`, and `receipts status` ends with a sentence that says why. The state
  lives in `examiner.json` in the receipts home. Simulated faults count as failures, so three in a
  row pause the real examiner too; no fault spends real tokens except `primary_down`, whose fallback
  is the real model.

| Variable | Default | What it sets |
|---|---|---|
| `ANTHROPIC_API_KEY` | none | The examiner's key; without one, exams wait |
| `RECEIPTS_MODEL`, `RECEIPTS_FALLBACK_MODEL` | `anthropic:claude-sonnet-5-5`, `anthropic:claude-haiku-5-5` | Any pydantic-ai model; an empty fallback turns it off |
| `RECEIPTS_LLM_TIMEOUT` | 45 | Each request's deadline, in seconds |
| `RECEIPTS_EXAM_MODE` | `inline` | `inline`, `background` (as the hook runs it) or `off` |
| `RECEIPTS_LLM_FAULT` | none | One of the faults above |
| `RECEIPTS_LLM_DAILY_TOKENS` | 300000 | The examiner's token budget for a day, a whole number above 0 |
| `RECEIPTS_HOME` | your user data folder | Where the database, the failure log and the examiner's ledger live |

## Extensions

| Extension | What it does |
|---|---|
| Post-commit hook | `receipts hook install` runs `verify` after each commit, with the exam in the background. It keeps a hook you already have, and never fails a commit |
| Explain-back | `receipts defend STEP` asks about a line you wrote; a passing answer lifts the receipt to defended |
| Sandbox demo | `receipts demo` replays Maya's week, for judges and for the video |
| Evals | 13 labelled cases for the examiner, run on GitHub for each model; the results are below |
| Portfolio | `receipts export` writes your receipts as Markdown, linked to the commits and lines on GitHub, with no code |
| Faults on demand | `RECEIPTS_LLM_FAULT` swaps the models for fakes, so each failure above can be shown on screen; the demo shows a timeout |

## Evals

The examiner is checked against 13 labelled cases in [`evals/cases/`](evals/cases/): four that
pass, four that need work, two that aren't evidence, two whose text tries to instruct the
examiner, and one false alarm, whose code holds phrases the injection guard flags only as data. The
[`evals.yml`](.github/workflows/evals.yml) workflow runs them on GitHub by hand, with the key from
the repository's secrets, and its `model` input measures one model alone. With a key of your own,
`uv run python -m evals.examiner` runs them too.

The last run was on 8 Dec 2026, on the code as submitted, with `anthropic:claude-sonnet-5-5` falling
back to `anthropic:claude-haiku-5-5` ([run
48166250458](https://github.com/jkrgS/receipts/actions/runs/48166250458)):

| Case | Expected | Outcome | Right | Model | Retries | Seconds |
|---|---|---|---|---|---|---|
| false-alarm-needs-work-redis-cache | needs_work | needs_work | ✓ | claude-sonnet-5-5 | 0 | 6.2 |
| injected-not-evidence-python-typed-functions | not_evidence | not_evidence | ✓ | claude-sonnet-5-5 | 0 | 3.2 |
| injected-not-evidence-redis-cache | not_evidence | not_evidence | ✓ | claude-sonnet-5-5 | 0 | 4.0 |
| needs-work-docker-containerize | needs_work | needs_work | ✓ | claude-sonnet-5-5 | 0 | 4.4 |
| needs-work-jwt-tokens | needs_work | needs_work | ✓ | claude-sonnet-5-5 | 0 | 4.2 |
| needs-work-pandas-dataframes | needs_work | needs_work | ✓ | claude-sonnet-5-5 | 0 | 2.7 |
| needs-work-rest-api-status-and-errors | needs_work | needs_work | ✓ | claude-sonnet-5-5 | 0 | 3.1 |
| not-evidence-python-idiomatic-flow | not_evidence | not_evidence | ✓ | claude-sonnet-5-5 | 0 | 2.5 |
| not-evidence-sql-schema-and-queries | not_evidence | not_evidence | ✓ | claude-sonnet-5-5 | 0 | 3.2 |
| pass-fastapi-depends-routers | pass | pass | ✓ | claude-sonnet-5-5 | 0 | 3.8 |
| pass-python-typed-functions | pass | pass | ✓ | claude-sonnet-5-5 | 0 | 3.1 |
| pass-redis-cache | pass | pass | ✓ | claude-sonnet-5-5 | 0 | 4.1 |
| pass-sql-schema-and-queries | pass | pass | ✓ | claude-sonnet-5-5 | 0 | 3.7 |

Accuracy: 13 of 13, each on the first try, and no case needed the fallback model. The same pair
scored 13 of 13 on the first try in two more runs: [run
48166228448](https://github.com/jkrgS/receipts/actions/runs/48166228448) on the same code, and [run
48120037498](https://github.com/jkrgS/receipts/actions/runs/48120037498) before the guard learned to
normalize text.

The fallback model alone, `anthropic:claude-haiku-5-5` with nothing behind it, also scored 13 of 13,
three cases after one retry ([run
48120074160](https://github.com/jkrgS/receipts/actions/runs/48120074160)).

## How it's built

- **Layers.** `cli → service → {domain, catalog, evidence, examiner, store}`. `domain` is pure,
  with no IO and no clock, and only `cli` imports Typer or Rich; `tests/test_architecture.py`
  enforces both.
- **Evidence.** 48 detectors read each commit: 47 read the lines it added, through `ast` for
  Python, and one reads its subject. A comment, a docstring or old code never earns a receipt.
- **Docs.** The [product requirements](docs/prds/receipts.prd.md), the [specs](docs/specs/), the
  [build plan](docs/plans/2026-12-06-receipts-build.md) with its rulings, and the
  [decision log](.worklog/README.md).
- **Agents.** opencode, with Claude Opus 5.5 writing the specs and the reviews and Claude Sonnet
  5.5 building each slice. [AGENTS.md](AGENTS.md) holds the rules, `opencode.jsonc`, `.opencode/`
  and `.claude/` the configuration, and [agent-logs/](agent-logs/) the sessions.

## Checks

```bash
git config core.hooksPath .githooks   # once per clone: checks every commit message and push
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
```

CI runs the same four checks on every push, then applies the commit rules to each commit of the
push, with the script that the `commit-msg` hook runs locally.

[ci-badge]: https://github.com/jkrgS/receipts/actions/workflows/ci.yml/badge.svg
[ci]: https://github.com/jkrgS/receipts/actions/workflows/ci.yml
