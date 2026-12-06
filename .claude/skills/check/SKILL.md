---
name: check
description: Use before every commit, when asked to validate work, or when /check is run. Runs the gates CI runs (lock, format, lint, types, tests) with safe auto-fixes, then the hackathon guards (Python only, no secrets or personal data, decision trailers logged, work log under 200 lines), and reports a verdict.
---

# /check

"Is this ready to commit?" Run every gate from the repository root, fix what is safe to fix, and
report every result in one run. Never stop at the first failure.

## 1. Python gates

Until slice S1 adds `pyproject.toml`, report these as "n/a (no project yet)".

| Gate | Command | When it fails |
|---|---|---|
| lock | `uv sync --locked` | `pyproject.toml` changed: run `uv lock`, run the gate again, and say `uv.lock` must be committed |
| format | `uv run --locked ruff format --check .` | run `uv run --locked ruff format .`, then check again |
| lint | `uv run --locked ruff check .` | run `uv run --locked ruff check --fix .`, check again, and fix the rest by hand; never `--unsafe-fixes` |
| types | `uv run --locked mypy` | fix the code; a `# type: ignore[code]` needs a reason |
| tests | `uv run --locked pytest` | fix the code or the test, whichever the spec says is wrong |

## 2. Hackathon guards

These hold from the first commit. Each command prints locations only, never the matched text, so a
secret or a private name can't leak into the session log. Each passes when it prints nothing.

**Python only.** An entry built in another stack is discarded.

```bash
git ls-files -co --exclude-standard | grep -E '\.(js|mjs|cjs|jsx|ts|tsx|php|go|rb|java|kts?|rs|exs?|cs|swift|dart)$|(^|/)(package\.json|composer\.json|go\.mod|Cargo\.toml)$'
```

**No secrets.** Tests that need a fake key build it at runtime.

```bash
git grep --untracked -n -I -E 'sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' | cut -d: -f1,2
```

**No personal data:** email addresses (fixtures use `example.com`) and home paths.

```bash
git grep --untracked -n -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/' | grep -v -E '@example\.(com|org|net)|git@github\.com' | cut -d: -f1,2
```

**No private names.** `.git/info/denylist` lists names that must never appear, such as other
codebases and personal identifiers. It lives inside `.git`, so it is never committed. Report the
files only; the owner fixes them.

```bash
f="$(git rev-parse --git-common-dir)/info/denylist"; [ ! -s "$f" ] || git grep --untracked -l -i -I -F -f "$f"
```

**Commits.** Over the commits not pushed yet (all of them before the first push): every
`Decision: Dn` trailer has a `### Dn.` heading in `.worklog/README.md`, every subject is a
conventional commit, and no commit has a `Co-authored-by` trailer.

```bash
r=HEAD; git rev-parse -q --verify origin/main >/dev/null && r=origin/main..HEAD
git log --format='%(trailers:key=Decision,valueonly,separator=%x0A)' "$r" | sort -u | while read -r d; do [ -z "$d" ] || grep -q "^### $d\. " .worklog/README.md || echo "not logged: $d"; done
git log --format='%h %s' "$r" | grep -v -E '^[0-9a-f]+ (feat|fix|refactor|test|docs|chore|ci|build|perf)(\([a-z0-9-]+\))?!?: '
git log --format='%h %(trailers:key=Co-authored-by,valueonly)' "$r" | grep -v -E '^[0-9a-f]+ ?$'
```

**Work log under 200 lines.** `wc -l < .worklog/README.md` prints a number below 200.

## 3. Report

```markdown
## /check results

- [x] lock: passed | n/a | FAILED
- [x] format: passed (formatted N files) | n/a | FAILED
- [x] lint: passed (fixed N) | n/a | FAILED: <rule> at <path:line>
- [x] types: passed | n/a | FAILED (N errors)
- [x] tests: passed (N tests) | n/a | FAILED (N failed)
- [x] Python only: passed | FAILED: <files>
- [x] secrets: passed | FAILED: <path:line>
- [x] personal data: passed | FAILED: <path:line>
- [x] private names: passed | FAILED: <files>
- [x] commits: passed (trailers D…) | FAILED: <what>
- [x] work log: passed (N lines) | FAILED (N lines)

**Verdict: PASS** or **BLOCKED: N failures**
```

## Rules

- Run the commands as written, from the repository root.
- Never call a failure pre-existing or flaky: find its cause.
- A fix changes files, so run every gate again after fixing, and report the final run.
- While investigating, never print environment variables, `.env` files, or the text a guard matched.
- A blocked verdict means no commit.
