---
description: "Build slice S<n> of the build plan on Sonnet 5.5, test-first. Run it in a new session."
agent: build
model: "anthropic/claude-sonnet-5-5#high"
subagent: false
---

Implement slice S$1 of `docs/plans/2026-12-06-receipts-build.md`. Owner's notes, if any: $2

1. **Fresh session only.** If this conversation holds anything before this message, stop and ask the
   owner to start a new session: a slice must not inherit planning history.
2. **Read before writing**, in this order: `AGENTS.md`, `docs/conventions.md`, slice S$1 in the
   plan, every spec section it lists, then the code it touches. Run `git status --short` and
   `git log --oneline -5`. Stop and report if the tree is dirty or an earlier slice still has open
   boxes.
3. **Test-first.** Write a failing test, make it pass, then write the next one. Follow the specs
   exactly: names, signatures, fields, messages and orders. Use the Python idioms of architecture
   spec §3.
4. **Stop and flag; never guess.** If a spec is ambiguous, contradicts itself, or doesn't match the
   installed libraries, stop and report the spec section, the question, the options and your
   recommendation. Never edit a spec. A choice inside one module that no contract settles is yours:
   record it as one line under the plan's "Rulings".
5. **Decisions are the owner's.** A choice a reviewer would ask about (a library, a data shape, a
   trade-off) goes to the owner with the options and your recommendation. Once they confirm, log it
   with the `decision` skill.
6. **Lint as you go.** opencode formats each Python file you edit. When you finish a file, run
   `uv run ruff check --fix <file>` and fix what remains.
7. **Commit small.** Conventional commits (`docs/conventions.md`), each ending with the slice's
   `Decision:` trailers from its heading in the plan. Run the `check` skill before every commit and
   commit only on PASS. No AI attribution. Never push.
8. **Fix everything.** Every finding is fixed in new commits before the slice closes, whatever its
   severity: from the review, a gate, CI or your own reading. Nothing is deferred or called
   pre-existing. If you think a finding is wrong, say why in your report instead of skipping it.
9. **Finish.** Tick the slice's boxes in the plan in the last commit. Then report the commits (hash
   and subject), what was built, the test count, everything you flagged, and the command to run
   next: `/review <first commit of the slice>~1..HEAD`.
