# Agent logs

Every agent session that built receipts, from kick-off until these transcripts were made, as one
Markdown transcript each. [`sessions.md`](sessions.md) lists them in the order they started, with
each one's agent, model and parent. `scripts/agent_logs/` made them from opencode's own exports
(architecture §10).

## How the work ran

- **Two planner sessions**, on Claude Opus 5.5:
  - [01](01-hackathon-go-beyond-your-stack.md) wrote the PRD, the specs and the build plan, and ran
    slices S1 to S3 and S4's build;
  - [15](15-continuing-a-stalled-plan-from-prior-session.md) took over when the first one stopped,
    and ran S4's review to S11. On the last night, S9 closed three gaps that an assessment of the
    entry against the brief named: CI runs the hackathon guards, the examiner has a circuit breaker
    and a daily token budget, and property tests check the planning rules. S10 closed three more
    that a second assessment named: an injection guard that catches more wordings without flagging a
    learner's own prompts, evals of each model alone, and a coverage floor in CI. S11 closed what a
    third named without a new video, five more project goals, goals in the learner's own words (E7)
    and a README that plays the video, and taught the guard to normalize text before it matches.
- **Each slice** of the [build plan](../docs/plans/2026-12-06-receipts-build.md):
  1. A fresh Sonnet 5.5 builder worked from the specs alone.
  2. An Opus 5.5 reviewer checked the range read-only and reported every finding.
  3. The planner settled the spec side of each finding, recorded as a ruling.
  4. A builder fixed the code: a new session in the early slices, and later the slice's own
     builder, in its own session.
  5. The review ran again until it approved with zero findings.

  Then came the push, and CI. Claude Haiku 5.5 took the small jobs: pinning CI's actions, the
  key-check workflow, and rounds of one-line fixes.
- Every subagent session is a child of the planner session that started it; `sessions.md` names
  each one's parent.
- **Tools beside Python.** The agents checked their work with shell tools such as `git`, `sed` and
  `awk`, and a few times with a Ruby one-liner that reads a YAML workflow file, since the project
  has no YAML library. Nothing but Python is committed: the check skill's guard, which CI runs,
  refuses another stack's files.

## How to read a transcript

- `**User**` is the task the session was given: in a builder's or a reviewer's session, the
  planner's prompt.
- `→ tool` is a tool call: its input, then its output. An input value is trimmed to 20 lines, and
  an output to 30.
- `**{a description}**`, in a planner session, is a subagent's report, or the result of a command
  that ran in the background, coming back.
- `*[left out]*` marks where something was taken out, as described below.
- A control character that a command printed, other than a tab or a line break, shows as its
  Unicode symbol, such as `␀` for a NUL byte.

## What was left out, and why

- **All the talk between the owner and the planner.** In the two planner sessions, the owner's
  messages, the planner's replies and its questions to the owner are left out, by the owner's
  choice. They mix the build with arrangements outside it and with choices made together, which
  the [decision log](../.worklog/README.md) records instead. The planner's tool calls and the
  subagents' reports stay, except as below.
- **The planner's housekeeping:** its reads of these session exports, of the private names list
  and of its own working notes, and its reads of the machine: its git, SSH and GitHub login
  settings, the tools installed, and the owner's other repositories.
- **A private codebase.** On day 3 the planner read another, private codebase for its document
  conventions. Every one of those calls is dropped whole, with its output, so nothing from that
  codebase is in these logs.
- **Research into other entries:** before choosing the idea, the planner listed other teams'
  repositories, searched them, and read their public READMEs. On the last day, it read the public
  entries three times more, and ten subagents scored them against the brief, to compare this one.
  Those calls are left out, and the ten sessions keep only their titles, so no other codebase's text
  is in this repository.
- **The video's link.** The demo video is also on YouTube, unlisted, and that link goes only to the
  judges. The calls and the review rounds that named it are left out, and so are two calls that
  checked the README's video player, because GitHub's answer held the owner's account id.
- **Any tool call that touched a private name,** with its output.
- **The privacy review's findings.** Before these logs were published, a fresh reviewer searched
  every transcript for anything private and read around each hit, over several rounds, and the
  planner fixed what it found ([56](56-privacy-review-of-agent-logs.md)). Its reports, the planner's
  later prompts to it and its own tool calls are left out, because they describe or quote what was
  taken out. Its first prompt stays, to show what it looked for. That prompt predates the owner's
  choice to leave out every exchange with the planner, so the three exchanges it expects to find are
  gone.
- **Scrubbed text:** home paths read `~`, macOS's per-user folders `/var/folders/…`, the machine's
  account name `<user>`, emails `<email>`, secrets `<secret>`, and private names `[private]`. The
  email pattern is broad, so a few strings that only look like addresses, such as a Homebrew
  formula with its version after an at sign, read `<email>` too.
