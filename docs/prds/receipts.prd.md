---
status: ready
date: 2026-12-06
specs: ../specs/
plan: ../plans/2026-12-06-receipts-build.md
---

# receipts: product requirements

**A learning path that checks its own homework.** You give receipts your skills and a goal: a role,
a project or a new stack. It works out the gap and plans the steps. Each step is ticked off by the
code you commit, and the receipt links to the commit. An LLM examiner reads that code, says whether
it really shows the skill, and then asks you to explain it.

## 1. The problem

A learning path today is a list of steps with checkboxes. A checkbox records intent ("I watched it",
"I think I get it"), not ability. Three things go wrong when a developer moves to a new stack:

1. **Progress is self-reported.** Nobody, the learner included, knows whether a ticked step means
   they can do it.
2. **"I built it" no longer means "I learned it".** Coding agents write code without the person
   understanding it. This hackathon is the example: build in a stack you don't know, with agents,
   in five days.
3. **Paths ignore what you already know** from your home stack, and the first week is wasted.

## 2. The idea

Developers learn a stack by building in it, and what they build ends up in git. So every step of
the path names the artifact that proves it, and receipts looks for that artifact in git.

- Each step says what to build and **what proof it needs**, for example "a FastAPI route that takes
  a dependency through `Depends`".
- `receipts verify` reads the commits made since the path started. When the proof is there, it
  issues a **receipt**: the commit, the file and the lines.
- An **LLM examiner** reads the receipt's code and decides whether it shows the skill at the step's
  level. It quotes the lines it relied on and gives one concrete micro-task on that code.
- `receipts defend` asks one question about **your own code** and grades your answer. A receipt can
  then show that you understand the code, not only that it exists.

Progress becomes a ladder of proof instead of a checkbox:

| Proof | Meaning | Who decides |
|---|---|---|
| claimed | You marked it done | You |
| evidenced | The proof is in a commit: file, lines, sha | A deterministic detector |
| examined | The code shows the skill at the step's level | The LLM examiner, citing lines that exist |
| defended | You explained your own code | The LLM examiner, grading your answer |
| rejected | The "evidence" doesn't exercise the skill | The LLM examiner; the step reopens |

The core works without an LLM: claimed and evidenced. The LLM adds judgement on top. It can raise a
receipt or void a fake one, but it cannot create evidence.

## 3. Why it makes sense

- **No extra work.** Learners already commit. There are no quizzes to sit and no forms to fill.
- **It rewards the habits that build skill.** Learning by doing, specific feedback on your own
  work, and explaining your work back are the habits with the strongest evidence behind them. The
  ladder rewards exactly those three.
- **Anyone can check it.** A receipt links to the commit. A lead, a hiring manager, or a talent
  network vetting a developer can check it in seconds.
- **It fits how code is written now.** With agents, code alone proves little. Code plus an
  explanation of it shows understanding.
- **Nobody else does it.** Of the 20 public entries reviewed on 2026-12-06, none verifies progress
  from committed code. Two read a GitHub profile or a CV to *suggest* skills.

## 4. Who it is for

The persona used in docs, tests and the demo is fictional: **Maya** has five years of TypeScript and
Node.js (Express, Jest, React, MySQL) and is moving to Python backend work. She has 20 minutes a day
before standup.

## 5. The five core capabilities

| Capability (brief) | In receipts | Commands |
|---|---|---|
| Skill profile | Skills from the graph, each with a level from 1 to 5 and years of use, plus overall experience, daily minutes, and a goal: a role, a project or a new stack. Several profiles can exist; one is active. | `receipts init`, `receipts profile …` |
| Gap analysis | The goal's target skills and their prerequisites from the skill graph, minus what the profile already covers. Each gap shows the current and target level, why it is there, and any transfer from a skill you know. You can add or remove skills, and the changes are kept. | `receipts gap [--add S[:L]] [--remove S]` |
| Learning path | Steps for every level to climb. Core skills come first, and a skill never gets ahead of its foundation. Each step has a build task, the proof it needs, and an estimate in minutes (reduced by transfer). An ETA follows from the daily budget. | `receipts path` |
| Progress check | Receipts from commits mark steps done, and `next` names the next step. A change to the goal, profile or gap creates a new path revision and shows the diff. Every receipt carries over, because receipts belong to a skill and level, not to a path. A missed day only moves the ETA. | `receipts verify`, `next`, `status`, `path --replan` |
| Agent feature | The examiner gives grounded verdicts, a micro-task tailored to your code, and explain-back questions. When the LLM fails, the receipt stays evidenced, the exam is queued, and the CLI says why. | `receipts exam`, `receipts defend` |

## 6. Extensions, in build order

- **E1** `receipts hook install`: a post-commit hook that issues receipts as you commit.
- **E2** `receipts defend`: explain-back on your own code. It is central to the pitch, so it is
  built right after the examiner.
- **E3** `receipts demo`: one command builds a sandbox repo and replays Maya's week, for judges and
  for the video.
- **E4** Examiner evals: labelled cases (good, thin, fake, prompt-injected) scored against the real
  model.
- **E5** `receipts export`: a Markdown proof portfolio with GitHub permalinks to every receipt.
- **E6** `receipts scan`: reads existing repos to suggest profile levels and pre-satisfy steps. This
  is "skip what you already know", backed by proof.
- **E7** Free-text goals: an LLM maps "a RAG chatbot for our docs" onto graph skills, with keyword
  matching as the fallback.

## 7. Non-goals

- No web UI and no hosted service.
- No accounts: receipts runs locally on one machine.
- No course content: steps say what to build, not which videos to watch.
- No proctoring: receipts checks artifacts and understanding, not identity.

## 8. Success criteria for the hackathon

- The video shows all five capabilities, an LLM failure handled on screen, and a goal change that
  keeps progress.
- Every command works without `ANTHROPIC_API_KEY`.
- `ruff`, `mypy --strict` and `pytest` pass in CI on every push.
- The work log grows over days 3 to 5, linked to commits by `Decision:` trailers. Agent files and
  sanitised session logs are in the repo.

## 9. Risks

| Risk | Mitigation |
|---|---|
| Detectors cover about 30 of the 100 skills | Every other skill uses a notes proof: a short write-up in `learning/<skill>/`, judged by the examiner |
| A learner games a detector | AST detectors ignore comments and lines the commit didn't change; the examiner can reject a receipt |
| Prompt injection in learner code | Code is delimited as untrusted data, citations must match real lines, and a deterministic guard caps any verdict on code that addresses the examiner |
| LLM cost or outage | Small prompts, usage limits, a fallback model, and an exam queue |
| 2.7 days left at planning time | Slices are ordered so the five capabilities land on day 4, the agent on day 5 morning, and extensions after that |
