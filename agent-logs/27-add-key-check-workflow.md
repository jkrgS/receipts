# Add key-check workflow

general · anthropic/claude-haiku-5-5 · 2026-12-07 13:49 UTC · parent: 15-continuing-a-stalled-plan-from-prior-session.md

**User**

> You are a subagent spawned by another session.
> Add one file to `~/projects/proxify-hackathon-2026` and commit it. Never push.
>
> Read `AGENTS.md` first. Rules:
> - Never amend, rebase or reset.
> - Don't run `git config`, `git -c`, `git reset`, `git clean` or `git push`.
> - Don't touch any path outside the repository, `/tmp` included. Each of those asks the owner, who may be asleep.
>
> 1. Create `.github/workflows/key-check.yml` with exactly the YAML in the fenced `yaml` block of architecture §9. Get it with `sed -n '/^name: Key check/,/^          PY$/p' docs/specs/2026-12-06-receipts-architecture.md`. Copy it character for character: the action SHAs, the comments, and the indented heredoc. End the file with one newline.
> 2. Check it:
>    - `uv run --locked python -c "import yaml"` may fail because PyYAML isn't installed; that is fine, so skip it.
>    - Run `git diff --no-index --stat /dev/null .github/workflows/key-check.yml` and make sure the file has 26 lines.
>    - Run every gate, which must all pass:
>      - `uv run --locked ruff format --check .`
>      - `uv run --locked ruff check .`
>      - `uv run --locked mypy`
>      - `uv run --locked pytest`
>      - `GITHUB_ACTIONS=true uv run --locked pytest`
> 3. Commit only that file (`git add .github/workflows/key-check.yml`), with exactly this message:
>
> ```
> ci: add a manual workflow that proves the API key works
>
> key-check.yml, run by hand, asks the default model and its fallback
> for one word each, with the key from the repository's secrets, and
> prints which model answered, never the key.
>
> Decision: D7
> Decision: D11
> ```
>
> 4. Run `uv run --quiet --script scripts/githooks/commit_msg.py --range HEAD~1..HEAD`.
>
> Report the sha, the file's line count and each command's last line.

→ `shell`

```
command: sed -n '/^name: Key check/,/^          PY$/p' docs/specs/2026-12-06-receipts-architecture.md; echo "---"; git status --short; git log --oneline -3
workdir: ~/projects/proxify-hackathon-2026
```

```
name: Key check
on:
  workflow_dispatch:
permissions:
  contents: read
jobs:
  key-check:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
      - run: uv sync --locked
      - name: Ask both default models for one word
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          uv run --locked python - <<'PY'
          from pydantic_ai import Agent
          from pydantic_ai.settings import ModelSettings
          from receipts.settings import DEFAULT_FALLBACK_MODEL, DEFAULT_MODEL

          for name in (DEFAULT_MODEL, DEFAULT_FALLBACK_MODEL):
              agent = Agent(name, model_settings=ModelSettings(max_tokens=5))
              result = agent.run_sync("Reply with one word: ok")
              print(f"{name}: answered by {result.response.model_name}")
          PY
---
8f827da docs(specs): rewrap the evals workflow paragraph and match build_context
9ca1a12 refactor(evidence): rename Detector variables and simplify small bits
```

… 1 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/AGENTS.md
```

```
Read file ~/projects/proxify-hackathon-2026/AGENTS.md, lines 1-101
1: # AGENTS.md
2: 
3: ## What is this?
4: 
5: `receipts` is a Python CLI. It turns a developer's skills and a goal into a learning path, and it
6: ticks steps off from the code they commit. An LLM examiner judges that code and asks them to
7: explain it. It is our entry for the Proxify hackathon "Go beyond your stack"
8: (`docs/challenge/README.md`). **The stack is Python 3.13. Every source file is Python:** an entry
9: built in another stack is discarded. This file holds routing and rules only. How things work lives
10: in `docs/`.
11: 
12: ## Working here
13: 
14: | Command | What it does |
15: |---|---|
16: | `uv sync` | Install the runtime and dev dependencies |
17: | `uv run receipts --help` | The CLI |
18: | `uv run ruff format . && uv run ruff check --fix .` | Format and lint |
19: | `uv run mypy` | Type-check (strict) |
20: | `uv run pytest` | Tests: no network, the LLM is faked |
21: | `GITHUB_ACTIONS=true uv run pytest` | The tests as CI runs them, with the color Typer forces there |
22: | `/slice <n> [notes]` | Build slice S\<n\> of the plan on Sonnet 5.5. Start it in a new session (`.opencode/commands/slice.md`) |
23: | `/review <base>..HEAD` | Read-only review of a range by the Opus reviewer (`.opencode/agents/reviewer.md`) |
24: | `/check` | Every gate, auto-fixed where safe, then a report (`.claude/skills/check`) |
25: | `/decision <what>` | Log a decision in the work log, in the hackathon's format (`.claude/skills/decision`) |
26: | `git config core.hooksPath .githooks` | Once per clone: enables the commit-msg and pre-push guards |
27: 
28: ## Where things are
29: 
```

… 72 more lines

The spec block is in hand. I'll write it with `sed` redirected straight into the target path, so the bytes are copied exactly rather than retyped.

→ `shell`

```
command: mkdir -p .github/workflows && sed -n '/^name: Key check/,/^          PY$/p' docs/specs/2026-12-06-receipts-architecture.md > .github/workflows/key-check.yml && git diff --no-index --stat /dev/null .github/workflows/key-check.yml; wc -l .github/workflows/key-check.yml; tail -c 1 .github/workflows/key-check.yml | xxd | head -1
workdir: ~/projects/proxify-hackathon-2026
```

```
 /dev/null => .github/workflows/key-check.yml | 27 +++++++++++++++++++++++++++
 1 file changed, 27 insertions(+)
      27 .github/workflows/key-check.yml
00000000: 0a                                       .
```

The file has 27 lines, not the 26 the brief expected. Counting the spec block by hand gives 27 as well, so the brief's number is off. I'm keeping the exact spec copy and will report the discrepancy. Running the gates now.

→ `shell`

```
command: uv run --locked ruff format --check . 2>&1 | tail -1; uv run --locked ruff check . 2>&1 | tail -1; uv run --locked mypy 2>&1 | tail -1; uv run --locked pytest 2>&1 | tail -1; GITHUB_ACTIONS=true uv run --locked pytest 2>&1 | tail -1
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
209 files already formatted
All checks passed!
Success: no issues found in 198 source files
1531 passed in 24.60s
1531 passed in 26.54s
```

**User**

> A correction: the file has 27 lines, not 26, counting from `name: Key check` to the closing `          PY`, with the one blank line inside the Python. Expect 27.

Got it, 27 lines is the expected count, and it matches the file. Next I'll stage only the workflow file and commit it with the exact message, piping the message through stdin so nothing is written outside the repo.

→ `shell`

```
command: git add .github/workflows/key-check.yml && git commit -F - <<'MSG'
ci: add a manual workflow that proves the API key works

key-check.yml, run by hand, asks the default model and its fallback
for one word each, with the key from the repository's secrets, and
prints which model answered, never the key.

Decision: D7
Decision: D11
MSG
git log -1 --format=%H; git show --stat --format= HEAD
workdir: ~/projects/proxify-hackathon-2026
```

```
[main 3468e34] ci: add a manual workflow that proves the API key works
 1 file changed, 27 insertions(+)
 create mode 100644 .github/workflows/key-check.yml
3468e34348532dff2ef8eca69bcd291d3c0cfbd2
 .github/workflows/key-check.yml | 27 +++++++++++++++++++++++++++
 1 file changed, 27 insertions(+)
```

→ `shell`

```
command: uv run --quiet --script scripts/githooks/commit_msg.py --range HEAD~1..HEAD 2>&1 | tail -1; echo "exit=$?"
workdir: ~/projects/proxify-hackathon-2026
```

```
commit-msg: checked 1 commit
exit=0
```

The `exit=0` above is `tail`'s status, not the script's. Rerunning without the pipe to get the real exit code.

→ `shell`

```
command: uv run --quiet --script scripts/githooks/commit_msg.py --range HEAD~1..HEAD > /dev/null 2>&1; echo "exit=$?"
workdir: ~/projects/proxify-hackathon-2026
```

```
exit=0
```

DONE. Committed `.github/workflows/key-check.yml` as `3468e34348532dff2ef8eca69bcd291d3c0cfbd2`. Nothing pushed.

- **File:** copied from architecture §9 with `sed` straight into the path, so the bytes match. 27 lines, not 26 as the brief said. You confirmed 27 is right, and that is what the file has.
- **Gates:**
  - `ruff format --check .`: `209 files already formatted`
  - `ruff check .`: `All checks passed!`
  - `mypy`: `Success: no issues found in 198 source files`
  - `pytest`: `1531 passed in 24.60s`
  - `GITHUB_ACTIONS=true pytest`: `1531 passed in 26.54s`
- **Commit:** only `key-check.yml` staged. Message is the one you gave, passed via stdin.
- **Commit-msg hook:** `commit-msg: checked 1 commit`, exit 0.

I skipped the optional `import yaml` check, as the brief allowed.
