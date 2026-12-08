# Pin CI actions to SHAs

general · anthropic/claude-haiku-5-5 · 2026-12-06 18:10 UTC · parent: 01-hackathon-go-beyond-your-stack.md

**User**

> You are a subagent spawned by another session.
> Make one small CI change in the git repository at `~/projects/proxify-hackathon-2026` and commit it. It is a Python hackathon entry whose git history is permanent and judged, so do exactly what is written here and nothing else. You cannot ask questions: if any step doesn't go as described, stop and report.
>
> 1. Run `git status --short --branch`. Expect `## main...origin/main [ahead 34]` and exactly two modified files: `docs/specs/2026-12-06-receipts-architecture.md` and `docs/plans/2026-12-06-receipts-build.md`. Those are the planner's edits: don't change them. If the status differs, stop and report it.
> 2. In `.github/workflows/ci.yml`, replace exactly two lines, keeping their indentation, and change nothing else in the file:
>    - `      - uses: actions/checkout@v7` becomes `      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1`
>    - `      - uses: astral-sh/setup-uv@v10` becomes `      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2`
> 3. Check, from the repository root:
>    - `uv run --quiet --no-project --with pyyaml python -I -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` exits 0.
>    - `git diff --stat -- .github/workflows/ci.yml` shows 2 insertions and 2 deletions.
>    - The four gates pass: `uv run --locked ruff format --check .`, `uv run --locked ruff check .`, `uv run --locked mypy`, `uv run --locked pytest`.
>    If any check fails, stop and report its output. Don't fix anything else.
> 4. Stage exactly three files: `git add .github/workflows/ci.yml docs/specs/2026-12-06-receipts-architecture.md docs/plans/2026-12-06-receipts-build.md`. Never use `git add -A` or `git add .`. Then commit with this exact message, through a quoted heredoc so nothing in it expands:
>
> ```
> git commit -F - <<'EOF'
> ci: pin the actions to commit SHAs
>
> astral-sh/setup-uv publishes no floating v10 tag, so `@v10` would not
> resolve and the first CI run would fail at setup. Both actions are now
> pinned to the full commit SHA of a release, with the release in a
> comment, as setup-uv's own README does. A SHA, unlike a tag, cannot be
> moved. Architecture spec section 9 and plan ruling 7 say the same.
>
> Decision: D4
> Decision: D8
> EOF
> ```
>
> 5. Verify:
>    - `uv run --quiet --script scripts/githooks/commit_msg.py --range origin/main..HEAD` prints `commit-msg: checked 35 commits`.
>    - `git status --short --branch` shows a clean tree, `[ahead 35]`.
>    - `git show --stat --format='%h %s' HEAD` lists exactly the three files.
>
> Never push, amend, rebase, reset, or run `git config`, and keep every command inside the repository. Report in under 10 lines: the commit's short hash and subject, each check's result, and anything that didn't go as described.

→ `shell`

```
command: git status --short --branch
workdir: ~/projects/proxify-hackathon-2026
```

```
## main...origin/main [ahead 34]
 M docs/plans/2026-12-06-receipts-build.md
 M docs/specs/2026-12-06-receipts-architecture.md
```

→ `grep`

```
pattern: uses: (actions/checkout@v7|astral-sh/setup-uv@v10)
path: ~/projects/proxify-hackathon-2026/.github/workflows/ci.yml
```

```
Found 2 matches
~/projects/proxify-hackathon-2026/.github/workflows/ci.yml:
  Line 15:       - uses: actions/checkout@v7

  Line 18:       - uses: astral-sh/setup-uv@v10
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/.github/workflows/ci.yml
oldString:       - uses: actions/checkout@v7
newString:       - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
```

```
Edited .github/workflows/ci.yml (1 replacement)
```

→ `edit`

```
path: ~/projects/proxify-hackathon-2026/.github/workflows/ci.yml
oldString:       - uses: astral-sh/setup-uv@v10
newString:       - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
```

```
Edited .github/workflows/ci.yml (1 replacement)
```

→ `shell`

```
command: uv run --quiet --no-project --with pyyaml python -I -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && echo YAML_OK; git diff --stat -- .github/workflows/ci.yml; uv run --locked ruff format --check . ; echo "format=$?"; uv run --locked ruff check . ; echo "check=$?"; uv run --locked mypy; echo "mypy=$?"; uv run --locked pytest; echo "pytest=$?"
workdir: ~/projects/proxify-hackathon-2026
timeout: 600000
```

```
YAML_OK
 .github/workflows/ci.yml | 4 ++--
 1 file changed, 2 insertions(+), 2 deletions(-)
41 files already formatted
format=0
All checks passed!
check=0
Success: no issues found in 30 source files
mypy=0
........................................................................ [ 38%]
........................................................................ [ 76%]
............................................                             [100%]
188 passed in 20.29s
pytest=0
```

All checks pass. Staging and committing.

→ `shell`

```
command: git add .github/workflows/ci.yml docs/specs/2026-12-06-receipts-architecture.md docs/plans/2026-12-06-receipts-build.md && git commit -F - <<'EOF'
ci: pin the actions to commit SHAs

astral-sh/setup-uv publishes no floating v10 tag, so `@v10` would not
resolve and the first CI run would fail at setup. Both actions are now
pinned to the full commit SHA of a release, with the release in a
comment, as setup-uv's own README does. A SHA, unlike a tag, cannot be
moved. Architecture spec section 9 and plan ruling 7 say the same.

Decision: D4
Decision: D8
EOF
echo "commit=$?"; uv run --quiet --script scripts/githooks/commit_msg.py --range origin/main..HEAD; echo "hook=$?"; git status --short --branch; git show --stat --format='%h %s' HEAD
workdir: ~/projects/proxify-hackathon-2026
timeout: 300000
```

```
[main b287545] ci: pin the actions to commit SHAs
 3 files changed, 11 insertions(+), 4 deletions(-)
commit=0
commit-msg: checked 35 commits
hook=0
## main...origin/main [ahead 35]
b287545 ci: pin the actions to commit SHAs

 .github/workflows/ci.yml                       | 4 ++--
 docs/plans/2026-12-06-receipts-build.md        | 3 +++
 docs/specs/2026-12-06-receipts-architecture.md | 8 ++++++--
 3 files changed, 11 insertions(+), 4 deletions(-)
```

Commit `b287545` "ci: pin the actions to commit SHAs" on `main`. Not pushed.

- Pre-check: status matched (ahead 34, the two planner doc edits only).
- YAML parse: OK. Diff: 2 insertions, 2 deletions in `ci.yml`.
- ruff format: 41 files already formatted. ruff check: passed. mypy: no issues in 30 files. pytest: 188 passed.
- Commit-msg hook: checked 35 commits. Status `[ahead 35]`, tree clean.
- Heads-up: as instructed, the commit also includes the planner's two doc edits (`docs/specs/...architecture.md`, `docs/plans/...build.md`, 11 lines total). I did not alter them, but they are now in the commit, not left as working-tree changes.
