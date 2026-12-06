# Work log

The decisions that shaped receipts, and why. Each decision has an ID (`D1`, `D2`, …), is logged in
the same commit as the first work that carries it out (or earlier), and every commit that carries it
out ends with a `Decision: Dn` trailer. To check a link:

```
git log --grep="Decision: D4" --oneline
git log --oneline -- .worklog/README.md
```

## About your build

| | |
|---|---|
| Stack you built in | Python 3.13 |
| Interface (API, CLI, UI, other) | CLI (Typer + Rich), run inside the learner's repo, plus a git post-commit hook |
| Coding agent(s) and model(s) | opencode with Claude Opus 5.5 (plans and specs) and Claude Sonnet 5.5 (implementation slices) |
| LLM used in the agent feature | Claude Sonnet 5.5, falling back to Claude Haiku 5.5, through pydantic-ai |
| Extensions built, if any | Filled in on day 5 |

## Decisions

### D1. Prove progress with committed code, not checkboxes

- **When:** day 3
- **Area:** product
- **Context:** Every learning path ticks steps off by hand. That records intent, not ability, and
  with coding agents "I built it" no longer means "I learned it".
- **Options considered:** checkbox progress with an LLM quiz per step; self-assessment surveys;
  evidence from the learner's own commits, checked by detectors and an LLM examiner.
- **Choice:** evidence from commits ("receipts").
- **Why:** learners already commit, so the proof costs them nothing, and a receipt links to real
  code a reviewer can open. None of the 16 public rival entries I could read does this. Trade-off:
  detectors only cover code skills, so the other skills use a written note as their artifact.
- **Agent's role:** I asked for three options that stand out from the crowd. The agent read the
  starter kit and 16 rival READMEs, proposed three concepts and recommended this one. I chose it.
- **Commits:**
- **Looking back:**

### D2. Track proof as a ladder, not a done flag

- **When:** day 3
- **Area:** domain
- **Context:** once progress comes from evidence, "done" has degrees. A detector match is weaker
  than code a reviewer has checked, and that is weaker than the learner explaining it.
- **Options considered:** a done flag; a numeric confidence score; named proof levels.
- **Choice:** claimed < evidenced < examined < defended, plus rejected. A step counts as done from
  claimed upwards, and the ladder shows how strong the proof is.
- **Why:** named levels are easy to explain on screen and map to who decided (learner, detector,
  LLM). A score would hide the reason. The LLM can raise a receipt or void it but never create one,
  so the core stays deterministic and works offline.
- **Agent's role:** proposed by the agent while writing the PRD, which I asked to be detailed.
- **Commits:**
- **Looking back:**

## Anything else
