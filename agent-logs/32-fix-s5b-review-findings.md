# Fix S5b review findings

general · anthropic/claude-sonnet-5-5 · 2026-12-07 16:44 UTC · parent: 15-continuing-a-stalled-plan-from-prior-session.md

**User**

> You are a subagent spawned by another session.
> You are the Sonnet builder for `receipts`, with fresh context. Fix the review findings on slice S5b, test-first, in new commits, and report. Never push.
>
> Repository: `~/projects/proxify-hackathon-2026` (Python 3.13, uv). HEAD is `c14b55c`. S5b was built in `bcb4458..ad92d6c`.
>
> Read first: `AGENTS.md`, `docs/conventions.md` and `.claude/skills/check/SKILL.md`, then the S5b specs as committed at HEAD (the plan's S5b "Specs:" line names them).
>
> **Overnight.** Don't run `git config`, `git -c`, `git reset`, `git clean` or `git push`. Don't touch any path outside the repository (`/tmp` included), and don't mention `ANTHROPIC_API_KEY` in a shell command. Each of these asks the owner and stalls the night.
>
> **Rules**
> - Never amend, rebase or reset.
> - Never edit, stage or commit anything under `docs/` or `.worklog/`. Stage only your own files, by path.
> - Conventional commits with subjects of 72 characters or fewer, each ending with its `Decision:` trailer: D2 for the services and domain, D3 for the CLI, D6 for the store, D1 for verify and the flow.
> - A failing test lands in the same commit as its fix.
> - Every module and test file stays at 200 lines or fewer.
>
> **Before each commit**, run the whole `check` skill, gates and guards:
> - `uv run --locked ruff format .`
> - `uv run --locked ruff check --fix .`
> - `uv run --locked mypy`
> - `uv run --locked pytest`
> - `GITHUB_ACTIONS=true uv run --locked pytest`
> - the Python-only, secrets, personal-data and denylist guards
> - after committing, `uv run --quiet --script scripts/githooks/commit_msg.py --range c14b55c..HEAD`
>
> **The findings**
> 1. **Missing error tests.** `skip_step` and `show_receipt` raise the no-goal error through `refresh_path`, and neither `tests/service/test_receipts_skip.py` nor `test_receipts_show.py` tests it. Add a `blank_maya` test to each, as `test_receipts_claim.py` does around line 126.
> 2. **`tests/cli/test_flow_receipts.py`:**
>    - In step 2, about line 77, check that the five new hits are one `fastapi.app`, two `fastapi.route` and two `python.typed_functions`: read the stored hits' detectors and compare.
>    - In step 6, about lines 116–121, check that every numbered line of all three hits' excerpts carries the `+` mark, not just the first hit's.
> 3. **`Receipt` arguments.** `service/verifying.py` (about lines 80–92) and `service/receipts.py` (about 108–120) build `Receipt` from 11 positional arguments. Use keyword arguments, as `store/receipts.py`'s `_read_receipt` does.
> 4. **One `describe_step`.** It is in `cli/render/receipts.py` (about line 12) and repeats the `{title} ({skill} {level})` format of `cli/render/plans.py` (about line 140), plus the skill-and-level part (about line 63). Move `describe_step` into `plans.py`, and use it in all of those places.
> 5. **`service/receipts.py`**, about lines 57–65: rewrite the claim-rule checks as one `match` on `(receipt.proof, receipt.skipped_reason)`, keeping every behaviour and error.
> 6. **A rejected receipt with no id.** In `service/verifying.py`, about line 105, it gets no hits, but evidence §6 says a rejected receipt that links nothing counts every hit. Use `linked = list_hits(receipt.id) if receipt.id is not None else []`, then the watermark rule. Add a test that drives the branch.
> 7. **`tests/store/hits.py`:** `**changes: Any` lets `Any` into a test helper; spell out the keyword arguments. The module holds `make_receipt` and `link_maya`, so rename it to `tests/store/records.py` and update the imports.
> 8. **Nits:**
>    - `domain/path.py` (about lines 137–139): return early with `if folded in keys:` instead of the `or` expression.
>    - `service/progress.py` (about line 12): give `_TIMES` the same RUF001 comment that `cli/render/plans.py` has.
>    - Widen two signatures: `print_hit_lines` takes `Iterable[Hit]`, and `service/verifying.py`'s `hits` parameter (about line 99) takes `Sequence[StoredHit]`.
>    - `cli/render/receipts.py` (about line 44): `if receipt.exam_note is not None`, like the skip reason two lines above.
>    - `cli/render/progress.py` (about line 46): `view.path.steps.index(step) + 1`.
>    - `tests/service/test_receipts_claim.py` (about line 128): pass `blank_maya` directly, without `dataclasses.replace`.
>    - `tests/store/test_receipts.py` (about lines 53–55): patch `now`, as line 62 does, instead of reading the clock's year.
>    - `tests/service/test_verifying_repo.py` (about lines 78 and 85): commit `UTIL` (from `tests/practice.py`), so "no hits stored" means something.
>    - Tests that write `receipt.id or 0` (`test_verifying.py` about lines 43 and 127, `test_verifying_rejected.py` about 55 and 69, and any others): assert the id is not `None` first, then use it.
>    - Drop the redundant parentheses at `tests/domain/test_hits_links.py` (about line 54) and `tests/cli/test_next.py` (about line 67).
>
> Group the commits by finding. If a fix conflicts with the spec, stop and report. Report in under 40 lines: each commit (sha, subject, trailer), the final line of every gate and guard, and anything you stopped on.

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git status --short | head && git log --oneline | head -5 && cat .claude/skills/check/SKILL.md && grep -n "S5b" docs/plans/2026-12-06-receipts-build.md | head
```

```
c14b55c docs(plan): tick the S5b boxes the build completed
ad92d6c test(cli): add the flow from the first commit to a path with states
2ce498f feat(cli): add verify, next, status, receipt, claim and skip
f24a1de refactor(cli): make path's progress parts public; add pluralize
e6382df feat(service): add claim_step, skip_step and show_receipt
---
name: check
description: Use before every commit, when asked to validate work, or when /check is run. Runs the gates CI runs (lock, format, lint, types, tests, and the tests as CI runs them) with safe auto-fixes, then the hackathon guards (Python only, no secrets or personal data, the commit rules, work log under 200 lines), and reports a verdict.
---

# /check

"Is this ready to commit?" Run every gate from the repository root, fix what is safe to fix, and
report every result in one run. Never stop at the first failure.

## 1. Python gates

| Gate | Command | When it fails |
|---|---|---|
| lock | `uv sync --locked` | `pyproject.toml` changed: run `uv lock`, run the gate again, and say `uv.lock` must be committed |
| format | `uv run --locked ruff format --check .` | run `uv run --locked ruff format .`, then check again |
| lint | `uv run --locked ruff check .` | run `uv run --locked ruff check --fix .`, check again, and fix the rest by hand; never `--unsafe-fixes` |
| types | `uv run --locked mypy` | fix the code; a `# type: ignore[code]` needs a reason |
| tests | `uv run --locked pytest` | fix the code or the test, whichever the spec says is wrong |
| tests as CI | `GITHUB_ACTIONS=true uv run --locked pytest` | Typer forces color in CI: compare output as plain text (`docs/conventions.md`) |

## 2. Hackathon guards

These hold from the first commit. Each command prints locations only, never the matched text, so a
secret or a private name can't leak into the session log. Each guard passes when it prints
```

… 74 more lines

→ `read`

```
path: ~/projects/proxify-hackathon-2026/docs/conventions.md
```

````
Read file ~/projects/proxify-hackathon-2026/docs/conventions.md, lines 1-100
1: # Conventions
2: 
3: ## Git
4: 
5: - **One branch, `main`.** Commits stay small, and pushes follow each slice once the owner approves.
6: - **History is never rewritten.** That means no rebase, squash, amend, force-push, `filter-branch`
7:   or `filter-repo`. This is a hackathon rule: judges trace decisions through the history.
8:   `.githooks/pre-push` rejects non-fast-forward pushes, and the agent permissions
9:   (`opencode.jsonc`, `.claude/settings.json`) deny the commands themselves.
10: - **Conventional commits:** `type(scope): description`, imperative, with the scope optional. The
11:   whole first line is at most 72 characters, and a body follows a blank line, wrapped at 72
12:   characters too.
13:   - Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`, `build`, `perf`.
14:   - Scopes: `cli`, `service`, `domain`, `catalog`, `evidence`, `examiner`, `store`, `data`, `agent`,
15:     `ci`, `deps`, `docs`, `specs`, `plan`, `worklog`, `settings`, `githooks`.
16: - **Decision trailers.** A commit that carries out a decision ends with one `Decision: Dn` line per
17:   decision. `Dn` must already exist in `.worklog/README.md` in that same commit: log it first or
18:   together, never after. `.githooks/commit-msg` checks this.
19: - **No AI attribution (no "Generated with …" line) and no `Co-authored-by` trailers.** How agents
20:   were used is recorded in the work log's "Agent's role" field.
21: - **Identity.** This repo commits with the GitHub noreply address, set in the local git config.
22: - **Hooks.** After cloning, run `git config core.hooksPath .githooks` once.
23: 
24: ## Work log entry
25: 
26: The `decision` skill writes this block into `.worklog/README.md` for each decision. Keep it to
27: about 12 lines: the whole log must stay under 200 lines.
28: 
29: ```markdown
````

… 71 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sed -n 180,245p docs/plans/2026-12-06-receipts-build.md; cat src/receipts/service/verifying.py src/receipts/service/receipts.py; cat src/receipts/cli/render/receipts.py
```

```
- [x] `evidence/redact.py` and `evidence/match.py`, with tests for line-keeping redaction, the
  value-only secret, recency, the same code counted once, and `pick_evidence`
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the owner pushes

### S5b Receipts (day 4 night, about 3 h). `Decision: D1`, `Decision: D2`, `Decision: D6`

Specs: evidence §2 (`Hit` and `added`), §5 (`requirements_met`, recency) and §6; planning §5
("Finding a step"), §6 and §7; architecture §1–3, §5 ("S5b's store"), §6 (S5b's services, output
and flow test) and §7.

- [x] `domain/receipts.py` (`ExamStatus`, `Receipt`, `view_receipts`), `find_step` in
  `domain/path.py`, and `build_permalink` and `number_lines` in `domain/hits.py`. Tests:
  `view_receipts`; each `find_step` rule and error, casefolding included; each permalink case (a
  URL with a scheme, an scp-style address, any case, a trailing `/` and `.git`, a one-line hit, a
  path that needs quoting, another host, another path shape, no remote, a commit hit); and
  `number_lines` with added and context lines
- [x] `store/hits.py` (with `read_hit`) and `store/receipts.py`, and the ETA methods on `Profiles`,
  each tested on a temporary database: `INSERT OR IGNORE` and the rows it adds, `added` and
  `committed_at` read back as saved, `list_for` across the profile's repositories and detectors, a
  receipt inserted and then updated with its `created_at` kept, links replaced by `()` and kept by
  `None`, `list_hits`, and the ETA's round trip, with `None` deleting the key
- [x] `refresh_path` reads the stored receipts (planning §7), tested for the progress and `carried`
  they give, and `require_goal` turns public; `service/scanning.py` (`scan_repo`) and
  `service/verifying.py` (`find_repo`, `verify`), tested on temporary repos: each range rule and
  its warning, no commits, an unlinked root, no goal, a change whose text is `None`, receipts
  issued in path order, a claimed step backed by evidence, a skipped step left alone, both
  rejected-step rules, a rejected receipt that is skipped and then earned by new code, and
  `exam_mode` off
- [x] `service/progress.py` (`show_status`, `describe_proof`) and `service/receipts.py`
```

… 331 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat src/receipts/domain/receipts.py | head -60; grep -n "_read_receipt" -A18 src/receipts/store/receipts.py | head -40; sed -n 125,150p src/receipts/cli/render/plans.py; sed -n 50,75p src/receipts/cli/render/plans.py; grep -n "describe_step\|^from\|^import" src/receipts/cli/render/plans.py; grep -rn "describe_step" src tests
```

```
"""A receipt: the stored record that a step has proof, and the view that progress reads of it."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum, auto

from receipts.domain.progress import Proof, ReceiptView


class ExamStatus(StrEnum):
    """Whether a receipt's exam has not been asked for, is waiting, or has run."""

    NONE = auto()
    PENDING = auto()
    DONE = auto()


@dataclass(frozen=True, slots=True)
class Receipt:
    """A step's proof: its level on the ladder, the commit behind it and the state of its exam."""

    id: int | None
    profile_id: int
    step_key: str
    skill_id: int
    level: int
    proof: Proof
    repo_id: int | None
    commit_sha: str | None
```

… 131 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && grep -rn "\.name} \|_TIMES\|×" src --include=*.py; cat src/receipts/cli/render/progress.py; sed -n 120,145p src/receipts/domain/path.py; sed -n 1,25p src/receipts/service/progress.py; sed -n 1,30p src/receipts/cli/render/plans.py
```

```
src/receipts/cli/render/receipts.py:15:    return f"{template.title} ({graph[template.skill_id].name} {template.level})"
src/receipts/cli/render/plans.py:20:_TIMES = "\u00d7"
src/receipts/cli/render/plans.py:63:            f"{graph[step.template.skill_id].name} {step.template.level}",
src/receipts/cli/render/plans.py:111:        f"{graph[transfer.from_skill].name} L{transfer.from_level} {_describe_discount(transfer)}"
src/receipts/cli/render/plans.py:130:        return f"{requirement.detector} {_TIMES}{requirement.min_hits}"
src/receipts/cli/render/plans.py:140:        lines.append(f"+ {template.title} ({graph[template.skill_id].name} {template.level})")
src/receipts/cli/render/progress.py:74:        f"{graph[skill_id].name} {level}" for skill_id, level in state.proven_levels.items()
src/receipts/cli/render/profiles.py:70:    console.print(f"{skill.name} set to level {level} ({LEVEL_NAMES[level]}).")
src/receipts/cli/render/profiles.py:75:    console.print(f"Removed {skill.name} from {handle}'s skills.")
src/receipts/cli/render/profiles.py:93:            f"{graph[skill_id].name} {level}" for skill_id, level in template.targets.items()
src/receipts/service/progress.py:12:_TIMES = "\u00d7"
src/receipts/service/progress.py:43:        text += f" {_TIMES}{requirement.min_hits}"
src/receipts/service/profiles.py:102:        raise ReceiptsError(f"{profile.handle} has no {skill.name} skill.")
src/receipts/domain/skills.py:86:            why = f"{parent.name} is the foundation of {skill.name}."
src/receipts/domain/gap.py:144:                    f"which {graph[skill_id].name} builds on."
"""Output for `verify`, `next` and `status`."""

from receipts.cli.render import console, pluralize
from receipts.cli.render.plans import print_next_line, print_progress_line, print_revision_panel
from receipts.cli.render.receipts import describe_step, print_hit_lines
from receipts.domain.profile import Profile
from receipts.domain.progress import Proof, StepState, sessions
from receipts.domain.skills import SkillGraph
from receipts.errors import format_path
from receipts.service.planning import PathView
from receipts.service.progress import StatusView, describe_proof
from receipts.service.verifying import VerifyReport


def print_verify(report: VerifyReport, profile: Profile, graph: SkillGraph) -> None:
```

… 156 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat tests/service/test_receipts_skip.py tests/service/test_receipts_show.py; sed -n 1,40p tests/service/test_receipts_claim.py; sed -n 115,140p tests/service/test_receipts_claim.py; grep -n "blank_maya" -r tests/conftest.py tests/service/conftest.py 2>/dev/null
```

```
import dataclasses
from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus
from receipts.errors import ReceiptsError
from receipts.service.receipts import RejectedStepError, claim_step, skip_step
from receipts.service.session import Session
from tests.service.receipts import KEY, save_proof
from tests.store.hits import make_hit


@pytest.fixture
def repo_id(session: Session, stored_maya: Profile, home: Path) -> int:
    """The id of a repository Maya linked, for hits to belong to."""
    return session.store.repos.link(stored_maya.id, home / "practice", None, None).id


def test_a_step_with_no_receipt_gets_a_claim_with_the_stripped_reason(
    session: Session, stored_maya: Profile
) -> None:
    change = skip_step(session, stored_maya, "5", "  I run Postgres at work.  ")

    assert change.step.template.title == "Run Postgres and connect"
    receipt = change.receipt
    assert (receipt.proof, receipt.exam_status) == (Proof.CLAIMED, ExamStatus.NONE)
    assert receipt.skipped_reason == "I run Postgres at work."
```

… 220 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && wc -l tests/service/test_receipts_*.py tests/cli/test_flow_receipts.py tests/service/test_verifying*.py tests/store/*.py tests/cli/test_next.py tests/domain/test_hits_links.py; grep -n "blank_maya" -B3 -A10 tests/conftest.py | head -30
```

```
     128 tests/service/test_receipts_claim.py
      68 tests/service/test_receipts_show.py
     125 tests/service/test_receipts_skip.py
     132 tests/cli/test_flow_receipts.py
     101 tests/service/test_verifying_rejected.py
      98 tests/service/test_verifying_repo.py
     188 tests/service/test_verifying.py
       0 tests/store/__init__.py
      58 tests/store/hits.py
      12 tests/store/rows.py
      98 tests/store/test_db.py
     127 tests/store/test_hits.py
      68 tests/store/test_overrides.py
     124 tests/store/test_paths.py
      60 tests/store/test_profiles_eta.py
     138 tests/store/test_profiles.py
      86 tests/store/test_receipts_hits.py
     128 tests/store/test_receipts.py
      93 tests/store/test_repos.py
      28 tests/store/test_store.py
     102 tests/cli/test_next.py
     107 tests/domain/test_hits_links.py
    2069 total
132-
133-
<email>
135:def blank_maya(session: Session, plain_folder: Path) -> Profile:
136-    """Maya's profile with no skills, no goal and no linked repository."""
137-    profile, _ = create_maya(session, plain_folder, None)
138-    return profile
```

… 7 more lines

Finding 1.

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat >> tests/service/test_receipts_skip.py <<'EOF'


def test_skipping_without_a_goal_raises(session: Session, blank_maya: Profile) -> None:
    with pytest.raises(ReceiptsError, match=r"maya has no goal yet\."):
        skip_step(session, blank_maya, "1", "At work.")
EOF
cat >> tests/service/test_receipts_show.py <<'EOF'


def test_showing_without_a_goal_raises(session: Session, blank_maya: Profile) -> None:
    with pytest.raises(ReceiptsError, match=r"maya has no goal yet\."):
        show_receipt(session, blank_maya, "1")
EOF
# finding 8 claim test
python3 - <<'EOF'
p='tests/service/test_receipts_claim.py'
s=open(p).read()
s=s.replace("claim_step(session, dataclasses.replace(blank_maya), \"1\")","claim_step(session, blank_maya, \"1\")")
open(p,'w').write(s)
… 2 more lines
```

```
1:import dataclasses
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git checkout -- tests/service/test_receipts_claim.py && cat > /tmp/null 2>&1; uv run --locked ruff format . && uv run --locked ruff check --fix . && uv run --locked mypy | tail -1 && uv run --locked pytest -q 2>&1 | tail -2 && GITHUB_ACTIONS=true uv run --locked pytest -q 2>&1 | tail -2
```

```
247 files left unchanged
All checks passed!
Success: no issues found in 236 source files
........................................................................ [ 97%]
......................................                                   [100%]
........................................................................ [ 97%]
......................................                                   [100%]
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && ls -la /tmp/null; cat > .git/gates.sh 2>/dev/null; ls .git | head -3; grep -n "addopts" pyproject.toml
```

```
-rw-r--r--  1 <user>  wheel  0 Dec  7 18:45 /tmp/null
COMMIT_EDITMSG
config
description
58:addopts = "-q --strict-markers -m 'not eval'"
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && rm .git/gates.sh && uv run --locked pytest -o addopts="--strict-markers -m 'not eval'" -q 2>&1 | tail -2
```

```
......................................                                   [100%]
1766 passed in 40.30s
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat > .git/gate.zsh <<'EOF'
O="--strict-markers -m 'not eval'"
echo "lock: $(uv sync --locked 2>&1 | tail -1)"
uv run --locked ruff format . | tail -1
uv run --locked ruff check --fix . | tail -1
uv run --locked mypy | tail -1
echo "pytest: $(uv run --locked pytest -o addopts="$O" -q 2>&1 | tail -1)"
echo "pytest CI: $(GITHUB_ACTIONS=true uv run --locked pytest -o addopts="$O" -q 2>&1 | tail -1)"
echo "pyonly: [$(git ls-files -co --exclude-standard | grep -E '\.(js|mjs|cjs|jsx|ts|tsx|php|go|rb|java|kts?|rs|exs?|cs|swift|dart)$|(^|/)(package\.json|composer\.json|go\.mod|Cargo\.toml)$')]"
echo "secrets: [$(git grep --untracked -n -I -E 'sk-ant-[A-Za-z0-9_-]{20,}|sk-[A-Za-z0-9]{20,}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|xox[abprs]-[A-Za-z0-9-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----' | cut -d: -f1,2)]"
echo "personal: [$(git grep --untracked -n -I -E '[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z0-9.-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/' | grep -v -E '@example\.(com|org|net)|git@github\.com' | cut -d: -f1,2)]"
f="$(git rev-parse --git-common-dir)/info/denylist"; echo "denylist: [$([ ! -s "$f" ] || git grep --untracked -l -i -I -F -f "$f")]"
echo "worklog: $(wc -l < .worklog/README.md)"
echo "long files: [$(git ls-files -co --exclude-standard 'src/*.py' 'tests/*.py' | xargs wc -l | awk '$1>200 && $2!="total"')]"
EOF
zsh .git/gate.zsh
```

```
lock: Checked 42 packages in 1ms
247 files left unchanged
All checks passed!
Success: no issues found in 236 source files
pytest: 1766 passed in 38.12s
pytest CI: 1766 passed in 38.05s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add tests/service/test_receipts_skip.py tests/service/test_receipts_show.py && git commit -q -m "test(service): cover the no-goal error of skip and show

Decision: D2" && git log --oneline | head -1
```

```
2b48cef test(service): cover the no-goal error of skip and show
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sed -n 55,132p tests/cli/test_flow_receipts.py; cat tests/store/hits.py
```

```
def test_the_flow_from_the_first_commit_to_a_receipt_and_a_path_with_states(
    tmp_path: Path, git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    maya_home = start_maya(tmp_path, monkeypatch)
    root = format_path(git_repo_in_cwd.root.resolve())
    util = git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")

    first = read_lines(maya_home, "verify")

    assert first[:2] == [
        f"Scanned 1 commit in {root}: 3 new hits.",
        f"Receipt: Typed functions and modules (Python 1) · evidenced · {util[:7]}",
    ]
    assert [line.strip() for line in first[2:5]] == HITS
    assert first[5] == "692 of 724 minutes to go · 35 sessions at 20 min a day · ETA 2027-01-11"
    assert first[6].startswith("Next: First endpoints. ")
    assert read_lines(maya_home, "next")[0] == "Next: First endpoints (FastAPI 1) · step 2 of 17"

    main = git_repo_in_cwd.commit({"app/main.py": MAIN}, "Add app")

    second = read_lines(maya_home, "verify")

    assert second[0] == f"Scanned 1 commit in {root}: 5 new hits."
    assert second[1] == f"Receipt: First endpoints (FastAPI 1) · evidenced · {main[:7]}"
    assert [line.strip() for line in second[2:5]] == [
        "app/main.py:3 · fastapi.app",
        "app/main.py:6-8 · fastapi.route",
        "app/main.py:11-13 · fastapi.route",
    ]
    assert read_lines(maya_home, "next")[0] == (
```

… 106 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sed -n 1,55p tests/cli/test_flow_receipts.py; grep -rn "Store\|open_store\|def run_cli\|def read_lines" tests/cli/*.py tests/conftest.py | grep -v "^tests/cli/test_flow_receipts" | head -20
```

```
import os
from pathlib import Path

import pytest
from rich.text import Text

from receipts.errors import format_path
from tests.cli.runner import run_cli, squash
from tests.personas import MAYA_SKILLS
from tests.practice import MAIN, UTIL
from tests.repos import TempRepo

INIT = [
    "init",
    "--handle",
    "maya",
    "--goal",
    "python-backend",
    "--daily-minutes",
    "20",
    "--years",
    "5",
]
SKILLS = [
    ["profile", "skill", "set", name, str(level), "--years", str(years)]
    for name, (level, years) in MAYA_SKILLS.items()
]
HITS = [
    "app/util.py:1-2 · python.typed_functions",
    "app/util.py:5-6 · python.typed_functions",
```

… 30 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && cat tests/cli/runner.py; sed -n 60,75p tests/conftest.py; grep -n "def \|class " src/receipts/store/store.py src/receipts/store/hits.py | head -30; grep -n "database\|db_path\|receipts.db" src/receipts/settings.py src/receipts/cli/context.py | head
```

```
"""Helpers the CLI tests share: run a command against a data folder, and read its output."""

from pathlib import Path

from rich.text import Text
from typer.testing import CliRunner, Result

from receipts.cli import app


def run_cli(home: Path, *args: str, stdin: str | None = None, columns: int = 1000) -> Result:
    """Run `receipts --home HOME ARGS` on a terminal `columns` wide, by default too wide to wrap."""
    return CliRunner().invoke(
        app, ["--home", str(home), *args], input=stdin, env={"COLUMNS": str(columns)}
    )


def squash(output: str) -> str:
    """Return output as plain text: spaces collapsed, blank lines and table rules dropped."""
    lines = (" ".join(line.split()) for line in Text.from_ansi(output).plain.splitlines())
    return "\n".join(line for line in lines if line.strip("─"))


def read_golden(name: str) -> str:
    """Return a golden output from `tests/cli/golden/`, without its final newline."""
    return (Path(__file__).parent / "golden" / name).read_text(encoding="utf-8").rstrip("\n")
    path = tmp_path / "home"
    path.mkdir()
    monkeypatch.setenv("HOME", str(path))
    return path
```

… 25 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && grep -n "    def " src/receipts/store/profiles.py | head -20; sed -n 1,30p src/receipts/store/hits.py; grep -n "class StoredHit" -A12 src/receipts/domain/hits.py
```

```
47:    def __init__(self, connection: sqlite3.Connection) -> None:
50:    def create(
63:    def get(self, handle: str) -> StoredProfile | None:
79:    def list_all(self) -> list[StoredProfile]:
92:    def get_active_handle(self) -> str | None:
99:    def set_active(self, handle: str) -> None:
108:    def update(
125:    def set_skill(self, profile_id: int, skill_id: int, level: int, years: float) -> None:
135:    def remove_skill(self, profile_id: int, skill_id: int) -> bool:
144:    def get_last_eta(self, profile_id: int) -> date | None:
151:    def set_last_eta(self, profile_id: int, eta: date | None) -> None:
"""The hits that detectors found in a profile's repositories."""

import json
import sqlite3
from collections.abc import Collection, Iterable
from datetime import datetime

from receipts.domain.hits import Hit, StoredHit


def read_hit(row: sqlite3.Row) -> StoredHit:
    """Turn a `hits` row back into a stored hit."""
    return StoredHit(
        detector=row["detector"],
        commit_sha=row["commit_sha"],
        committed_at=datetime.fromisoformat(row["committed_at"]),
        path=row["path"],
        line_start=row["line_start"],
        line_end=row["line_end"],
```

… 24 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && grep -n "REGISTRY" src/receipts/evidence/detectors/__init__.py | head -5; grep -rn "REGISTRY" tests | head -3; sed -n 58,75p src/receipts/store/hits.py
```

```
15:    REGISTRY,
25:    "REGISTRY",
tests/conftest.py:16:from receipts.evidence.detectors import REGISTRY, Detector
tests/conftest.py:92:    saved = dict(REGISTRY)
tests/conftest.py:93:    REGISTRY.clear()
    def list_for(self, profile_id: int, detectors: Collection[str]) -> list[StoredHit]:
        """Return the hits of the profile's repositories made by these detectors, by id."""
        marks = ", ".join("?" * len(detectors))  # only placeholders reach the query text
        rows = self._connection.execute(
            "SELECT hits.* FROM hits JOIN repos ON repos.id = hits.repo_id"  # noqa: S608
            f" WHERE repos.profile_id = ? AND hits.detector IN ({marks}) ORDER BY hits.id",
            (profile_id, *detectors),
        )
        return [read_hit(row) for row in rows]
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
p='tests/cli/test_flow_receipts.py'
s=open(p).read()
s=s.replace("""from receipts.errors import format_path
""","""from receipts.errors import format_path
from receipts.store.store import Store
""")
s=s.replace('''pytestmark = pytest''','''DETECTORS = ["fastapi.app", "fastapi.route", "python.typed_functions"]

pytestmark = pytest''',1)
s=s.replace('''def test_the_flow_from''','''def read_detectors(home: Path, commit_sha: str) -> list[str]:
    """Return the detectors of the hits a commit has in Maya's store, sorted."""
    with Store.open(home / "receipts.db") as store:
        profile = store.profiles.get("maya")
        assert profile is not None
        hits = store.hits.list_for(profile.id, DETECTORS)
    return sorted(hit.detector for hit in hits if hit.commit_sha == commit_sha)


def test_the_flow_from''',1)
… 27 more lines
```

```
1 file left unchanged
.                                                                        [100%]
1 passed in 1.26s
def number_lines(line_start: int, lines: Sequence[str], added: Collection[int]) -> list[str]:
    """Number an excerpt's lines from `line_start`, marking with `+` those the commit added."""
    return [
        f"{number:>4} {'+' if number in added else ' '} | {text}"
        for number, text in enumerate(lines, start=line_start)
    ]


def _read_github_repo(remote_url: str | None) -> tuple[str, str] | None:
    """Read the owner and repository from a remote on github.com, in URL or scp-style form."""
    if not remote_url:
        return None
    text = remote_url.removesuffix("/").removesuffix(".git")
    parts = urlsplit(text)
    if parts.scheme and parts.hostname:
        host, path = parts.hostname, parts.path.removeprefix("/")
    elif scp := _SCP_GITHUB.fullmatch(text):
        host, path = "github.com", scp.group(1)
    else:
        return None
    match path.split("/"):
        case [owner, name] if host == "github.com" and owner and name:
            return owner, name
        case _:
            return None
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
p='tests/cli/test_flow_receipts.py'
s=open(p).read()
s=s.replace('''    assert read_detectors(maya_home, main) == [
        *["fastapi.app", "fastapi.route", "fastapi.route"],
        *["python.typed_functions"] * 2,
    ]
''','''    assert read_detectors(maya_home, main) == [
        "fastapi.app",
        "fastapi.route",
        "fastapi.route",
        "python.typed_functions",
        "python.typed_functions",
    ]
''')
open(p,'w').write(s)
EOF
zsh .git/gate.zsh
```

```
lock: Checked 42 packages in 1ms
247 files left unchanged
All checks passed!
Success: no issues found in 236 source files
pytest: 1766 passed in 38.42s
pytest CI: 1766 passed in 38.19s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add tests/cli/test_flow_receipts.py && git commit -q -m "test(cli): check the detectors and every excerpt in the receipts flow

Decision: D1" && uv run --quiet --script scripts/githooks/commit_msg.py --range c14b55c..HEAD; git log --oneline | head -2
```

```
commit-msg: checked 2 commits
2491de2 test(cli): check the detectors and every excerpt in the receipts flow
2b48cef test(service): cover the no-goal error of skip and show
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
p='src/receipts/service/verifying.py'
s=open(p).read()
old=s[s.index("        receipt = Receipt(\n"):s.index("        saved = store")]
new='''        receipt = Receipt(
            id=None,
            profile_id=profile.id,
            step_key=step.key,
            skill_id=step.template.skill_id,
            level=step.template.level,
            proof=Proof.EVIDENCED,
            repo_id=newest.repo_id,
            commit_sha=newest.commit_sha,
            exam_status=status,
            exam_note=None,
            skipped_reason=None,
        )
'''
s=s.replace(old,new)
open(p,'w').write(s)
… 21 more lines
```

```
 src/receipts/service/receipts.py  | 22 +++++++++++-----------
 src/receipts/service/verifying.py | 22 +++++++++++-----------
 2 files changed, 22 insertions(+), 22 deletions(-)
src/receipts/service/receipts.py:108:    claim = Receipt(
src/receipts/service/verifying.py:81:        receipt = Receipt(
src/receipts/service/verifying.py:95:        issued.append(IssuedReceipt(step, saved, met))
src/receipts/store/receipts.py:16:    return Receipt(
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && zsh .git/gate.zsh && git add src/receipts/service/receipts.py src/receipts/service/verifying.py && git commit -q -m "refactor(service): build Receipt from keyword arguments

Decision: D2" && uv run --quiet --script scripts/githooks/commit_msg.py --range c14b55c..HEAD
```

```
lock: Checked 42 packages in 1ms
247 files left unchanged
All checks passed!
Success: no issues found in 236 source files
pytest: 1766 passed in 37.47s
pytest CI: 1766 passed in 37.81s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
commit-msg: checked 3 commits
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
import re
p='src/receipts/cli/render/plans.py'
s=open(p).read()
s=s.replace('''            f"{graph[step.template.skill_id].name} {step.template.level}",
            _describe_minutes''','''            _describe_skill(step, graph),
            _describe_minutes''')
s=s.replace('''        template = steps[key].template
        lines.append(f"+ {template.title} ({graph[template.skill_id].name} {template.level})")
''','''        lines.append(f"+ {describe_step(steps[key], graph)}")
''')
s=s.replace('''def _describe_requirement(''','''def describe_step(step: Step, graph: SkillGraph) -> str:
    """Return a step's title with its skill and level, as `Typed functions (Python 1)`."""
    return f"{step.template.title} ({_describe_skill(step, graph)})"


def _describe_skill(step: Step, graph: SkillGraph) -> str:
    """Return a step's skill and level, as `Python 1`."""
    return f"{graph[step.template.skill_id].name} {step.template.level}"

… 23 more lines
```

```
lock: Checked 42 packages in 1ms
247 files left unchanged
All checks passed!
Success: no issues found in 236 source files
pytest: 1766 passed in 38.51s
pytest CI: 1766 passed in 37.65s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
 src/receipts/cli/render/plans.py    | 15 ++++++++++++---
 src/receipts/cli/render/progress.py |  9 +++++++--
 src/receipts/cli/render/receipts.py |  9 +--------
 3 files changed, 20 insertions(+), 13 deletions(-)
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add src/receipts/cli/render && git commit -q -m "refactor(cli): share one describe_step in render/plans

Decision: D3" && uv run --quiet --script scripts/githooks/commit_msg.py --range c14b55c..HEAD
```

```
commit-msg: checked 4 commits
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
p='src/receipts/service/receipts.py'
s=open(p).read()
old=s[s.index("    if receipt is not None and not ("):s.index("    return StepChange(view, step, _save_claim(session, profile, step, None))")]
new='''    if receipt is not None:
        match (receipt.proof, receipt.skipped_reason):
            case (Proof.CLAIMED, None):
                raise ReceiptsError(f"{title} is already claimed.")
            case (Proof.CLAIMED, _):
                pass  # a skipped step can still be claimed
            case (Proof.REJECTED, _):
                raise RejectedStepError(title)
            case _:
                raise ReceiptsError(f"{title} already has a receipt: {receipt.proof}.")
'''
s=s.replace(old,new)
open(p,'w').write(s)
EOF
zsh .git/gate.zsh; git diff
```

```
lock: Checked 42 packages in 1ms
247 files left unchanged
All checks passed!
Success: no issues found in 236 source files
pytest: 1766 passed in 38.40s
pytest CI: 1766 passed in 39.10s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
diff --git a/src/receipts/service/receipts.py b/src/receipts/service/receipts.py
index 1ddee38..f47ee0b 100644
--- a/src/receipts/service/receipts.py
+++ b/src/receipts/service/receipts.py
@@ -55,14 +55,16 @@ def claim_step(session: Session, profile: Profile, step_text: str) -> StepChange
     """Mark a step done without evidence."""
     view, step, receipt = _find_receipt(session, profile, step_text)
     title = step.template.title
-    if receipt is not None and not (
-        receipt.proof is Proof.CLAIMED and receipt.skipped_reason is not None
-    ):
-        if receipt.proof is Proof.CLAIMED:
-            raise ReceiptsError(f"{title} is already claimed.")
-        if receipt.proof is Proof.REJECTED:
-            raise RejectedStepError(title)
-        raise ReceiptsError(f"{title} already has a receipt: {receipt.proof}.")
+    if receipt is not None:
+        match (receipt.proof, receipt.skipped_reason):
```

… 11 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add src/receipts/service/receipts.py && git commit -q -m "refactor(service): match the claim rules on proof and skip reason

Decision: D2" && uv run --quiet --script scripts/githooks/commit_msg.py --range c14b55c..HEAD; sed -n 1,100p tests/service/test_verifying_rejected.py; cat tests/service/receipts.py
```

```
commit-msg: checked 5 commits
import dataclasses

import pytest

from receipts.domain.profile import Profile
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.service.session import Session
from tests.practice import MATH, UTIL
from tests.repos import TempRepo
from tests.service.repos import link_practice, verify_repo

PYTHON_1 = "python:1:typed-functions"


@pytest.fixture
def rejected(session: Session, stored_maya: Profile, git_repo: TempRepo) -> tuple[Session, Receipt]:
    """Maya's python:1 receipt, issued for `app/util.py` and then rejected, links kept."""
    link_practice(session, stored_maya, git_repo)
    git_repo.commit({"app/util.py": UTIL}, "Add util")
    [issued] = verify_repo(session, stored_maya, git_repo).issued
    receipt = dataclasses.replace(
        issued.receipt,
        proof=Proof.REJECTED,
        exam_status=ExamStatus.DONE,
        exam_note="The functions are trivial.",
    )
    return session, session.store.receipts.save(receipt, None)

```

… 156 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sed -n 1,40p src/receipts/store/store.py; grep -n "class Receipts" -A6 src/receipts/store/receipts.py; sed -n 1,30p tests/service/repos.py
```

```
"""The store: one connection and one object per table."""

import sqlite3
from pathlib import Path
from types import TracebackType
from typing import Self

from receipts.store.db import connect
from receipts.store.hits import Hits
from receipts.store.overrides import Overrides
from receipts.store.paths import Paths
from receipts.store.profiles import Profiles
from receipts.store.receipts import Receipts
from receipts.store.repos import Repos


class Store:
    """Typed reads and writes, grouped by table; closing it closes the connection."""

    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection
        self.profiles = Profiles(connection)
        self.overrides = Overrides(connection)
        self.repos = Repos(connection)
        self.paths = Paths(connection)
        self.hits = Hits(connection)
        self.receipts = Receipts(connection)

    @classmethod
    def open(cls, path: Path) -> Self:
```

… 40 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
p='src/receipts/service/verifying.py'
s=open(p).read()
s=s.replace('''    if receipt.proof is not Proof.REJECTED or receipt.id is None:
        return []
    linked = session.store.receipts.list_hits(receipt.id)
''','''    if receipt.proof is not Proof.REJECTED:
        return []
    linked = session.store.receipts.list_hits(receipt.id) if receipt.id is not None else []
''')
open(p,'w').write(s)
p='tests/service/test_verifying_rejected.py'
s=open(p).read()
s=s.replace('''def test_a_rejected_receipt_that_is_skipped_is_earned''','''def test_a_rejected_receipt_with_no_id_counts_every_hit(
    rejected: tuple[Session, Receipt],
    stored_maya: Profile,
    git_repo: TempRepo,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    session, receipt = rejected
… 14 more lines
```

```
tests/service/test_verifying_rejected.py:97: ValueError
=========================== short test summary info ============================
FAILED tests/service/test_verifying_rejected.py::test_a_rejected_receipt_with_no_id_counts_every_hit
1 failed, 5 passed in 2.83s
 M src/receipts/service/verifying.py
 M tests/service/test_verifying_rejected.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && zsh .git/gate.zsh
```

```
lock: Checked 42 packages in 1ms
247 files left unchanged
All checks passed!
Success: no issues found in 236 source files
pytest: 1767 passed in 37.96s
pytest CI: 1767 passed in 36.20s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add src/receipts/service/verifying.py tests/service/test_verifying_rejected.py && git commit -q -m "fix(service): count every hit for a rejected receipt with no id

Decision: D1" && uv run --quiet --script scripts/githooks/commit_msg.py --range c14b55c..HEAD; grep -rn "tests.store.hits\|store/hits\|store import hits" tests | head -30; grep -rn "make_receipt(" tests | head -30
```

```
commit-msg: checked 6 commits
Binary file tests/cli/__pycache__/test_receipt.cpython-313-pytest-9.2.0.pyc matches
tests/cli/test_receipt.py:15:from tests.store.hits import make_hit
tests/service/test_receipts_skip.py:13:from tests.store.hits import make_hit
tests/service/test_receipts_claim.py:13:from tests.store.hits import make_hit
tests/service/test_receipts_show.py:12:from tests.store.hits import make_hit
Binary file tests/service/__pycache__/test_receipts_show.cpython-313-pytest-9.2.0.pyc matches
Binary file tests/service/__pycache__/test_receipts_skip.cpython-313-pytest-9.2.0.pyc matches
Binary file tests/service/__pycache__/test_receipts_claim.cpython-313-pytest-9.2.0.pyc matches
tests/store/test_receipts.py:11:from tests.store.hits import KEY, link_maya, make_receipt
Binary file tests/store/__pycache__/hits.cpython-313.pyc matches
Binary file tests/store/__pycache__/test_receipts.cpython-313-pytest-9.2.0.pyc matches
Binary file tests/store/__pycache__/test_hits.cpython-313-pytest-9.2.0.pyc matches
Binary file tests/store/__pycache__/test_receipts_hits.cpython-313-pytest-9.2.0.pyc matches
tests/store/test_receipts_hits.py:8:from tests.store.hits import KEY, link_maya, make_hit, make_receipt, seed_hits
tests/store/test_hits.py:6:from tests.store.hits import link_maya, make_hit
tests/domain/golden_progress.py:7:    "python:1:typed-functions": make_receipt(Proof.EVIDENCED),
tests/domain/golden_progress.py:8:    "fastapi:1:first-endpoints": make_receipt(Proof.EXAMINED),
tests/domain/golden_progress.py:9:    "rest-api:1:resource-routes": make_receipt(
tests/domain/golden_progress.py:12:    "automation-testing:1:first-tests": make_receipt(
tests/domain/golden_progress.py:15:    "postgresql:1:connect": make_receipt(Proof.CLAIMED),
tests/domain/golden_progress.py:16:    "python:2:data-and-errors": make_receipt(Proof.EVIDENCED, exam_pending=True),
tests/domain/test_receipts.py:5:def make_receipt(
tests/domain/test_receipts.py:22:    receipt = make_receipt("python:1:typed-functions")
tests/domain/test_receipts.py:30:        "a:1:x": make_receipt("a:1:x", Proof.CLAIMED, skipped_reason="Done at work."),
tests/domain/test_receipts.py:31:        "b:1:y": make_receipt("b:1:y", Proof.REJECTED, ExamStatus.DONE, note="Only GET routes."),
tests/domain/test_receipts.py:42:        status.value: make_receipt(status.value, exam_status=status) for status in ExamStatus
tests/domain/test_progress_proven.py:26:    result = progress(path, {DOCKER[0]: make_receipt(proof)}, 30, TODAY)
tests/domain/test_progress_proven.py:34:        pytest.param(make_receipt(Proof.CLAIMED), id="claimed"),
tests/domain/test_progress_proven.py:35:        pytest.param(make_receipt(Proof.REJECTED), id="rejected"),
```

… 16 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && grep -rn "make_receipt(" tests/store; grep -rn "hits import\|\.hits\b" tests --include=*.py | grep "import" ; grep -n "make_receipt" -B2 -A3 tests/store/test_receipts.py | head -60
```

```
tests/store/test_receipts.py:25:    receipt = make_receipt(
tests/store/test_receipts.py:49:    saved = store.receipts.save(make_receipt(maya.id, id=999, created_at=stamp, updated_at=stamp))
tests/store/test_receipts.py:64:    saved = store.receipts.save(make_receipt(maya.id))
tests/store/test_receipts.py:77:    first = store.receipts.save(make_receipt(maya.id, skill_id=7))
tests/store/test_receipts.py:79:    changed = make_receipt(
tests/store/test_receipts.py:105:        make_receipt(maya.id, repo_id=repo.id, commit_sha=SHA, exam_note="Old.", skipped_reason="x")
tests/store/test_receipts.py:108:    saved = store.receipts.save(make_receipt(maya.id, proof=Proof.CLAIMED))
tests/store/test_receipts.py:123:    first = store.receipts.save(make_receipt(maya.id, "a:1:x"))
tests/store/test_receipts.py:124:    second = store.receipts.save(make_receipt(maya.id, "b:1:y"))
tests/store/test_receipts.py:125:    theirs = store.receipts.save(make_receipt(sam.id, "a:1:x", proof=Proof.CLAIMED))
tests/store/hits.py:47:def make_receipt(profile_id: int, step_key: str = KEY, **changes: Any) -> Receipt:
tests/store/test_receipts_hits.py:15:    saved = store.receipts.save(make_receipt(maya.id))
tests/store/test_receipts_hits.py:24:    saved = store.receipts.save(make_receipt(maya.id), ids[:2])
tests/store/test_receipts_hits.py:29:    store.receipts.save(make_receipt(maya.id), [ids[2], ids[0]])
tests/store/test_receipts_hits.py:39:    saved = store.receipts.save(make_receipt(maya.id), ids)
tests/store/test_receipts_hits.py:42:    store.receipts.save(make_receipt(maya.id, proof=Proof.CLAIMED), ())
tests/store/test_receipts_hits.py:50:    saved = store.receipts.save(make_receipt(maya.id), ids)
tests/store/test_receipts_hits.py:53:    store.receipts.save(make_receipt(maya.id, proof=Proof.REJECTED), None)
tests/store/test_receipts_hits.py:61:    saved = store.receipts.save(make_receipt(maya.id), [ids[2], ids[0]])
tests/store/test_receipts_hits.py:62:    other = store.receipts.save(make_receipt(maya.id, "b:1:y"), [ids[1]])
tests/store/test_receipts_hits.py:79:    saved = store.receipts.save(make_receipt(maya.id), ids)
tests/store/test_receipts_hits.py:83:        store.receipts.save(make_receipt(maya.id, proof=Proof.CLAIMED), [ids[0], 12345])
tests/evidence/stored.py:5:from receipts.domain.hits import StoredHit
tests/evidence/test_match.py:4:from receipts.domain.hits import StoredHit
tests/evidence/test_match_pick.py:2:from receipts.domain.hits import StoredHit
tests/evidence/detectors/test_run_substantive.py:3:from receipts.domain.hits import Hit
tests/evidence/detectors/test_run_substantive.py:5:from tests.evidence.detectors.hits import register_spans, register_whole_file
tests/evidence/detectors/test_run_hits.py:5:from tests.evidence.detectors.hits import register_spans, register_whole_file
tests/evidence/detectors/cases.py:5:from receipts.domain.hits import Hit
tests/cli/test_receipt.py:15:from tests.store.hits import make_hit
```

… 66 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sed -n 20,100p tests/store/test_receipts.py; grep -rn "make_receipt(" tests/store/test_receipts_hits.py | grep -o "make_receipt([^)]*)" | sort -u
```

```
    assert store.receipts.list_for(maya.id) == {}


def test_save_inserts_a_new_receipt_and_returns_it_as_stored(store: Store, home: Path) -> None:
    maya, repo = link_maya(store, home)
    receipt = make_receipt(
        maya.id,
        repo_id=repo.id,
        commit_sha=SHA,
        exam_status=ExamStatus.PENDING,
        exam_note="Waiting.",
        skipped_reason="At work.",
        verdict_json='{"outcome": "pass"}',
        defense_json='{"mark": "solid"}',
    )

    saved = store.receipts.save(receipt)

    assert saved.id is not None
    assert saved.created_at is not None
    assert saved.updated_at is not None
    assert dataclasses.replace(saved, id=None, created_at=None, updated_at=None) == receipt
    assert store.receipts.list_for(maya.id) == {KEY: saved}


def test_save_ignores_the_receipts_own_id_and_times(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    stamp = datetime(2001, 1, 1, tzinfo=UTC)

    saved = store.receipts.save(make_receipt(maya.id, id=999, created_at=stamp, updated_at=stamp))
```

… 55 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git mv tests/store/hits.py tests/store/records.py && grep -rln "tests.store.hits" tests --include=*.py | xargs sed -i '' 's/tests\.store\.hits/tests.store.records/' && python3 - <<'EOF'
p='tests/store/records.py'
s=open(p).read()
i=s.index("def make_receipt"); j=s.index("def seed_hits")
new='''def make_receipt(
    profile_id: int,
    step_key: str = KEY,
    *,
    id: int | None = None,  # noqa: A002
    skill_id: int = 7,
    level: int = 1,
    proof: Proof = Proof.EVIDENCED,
    repo_id: int | None = None,
    commit_sha: str | None = None,
    exam_status: ExamStatus = ExamStatus.NONE,
    exam_note: str | None = None,
    skipped_reason: str | None = None,
    verdict_json: str | None = None,
    defense_json: str | None = None,
    created_at: datetime | None = None,
… 28 more lines
```

```
"""Helpers the store tests share: hits, receipts, and a profile with a linked repository."""

from datetime import UTC, datetime
from pathlib import Path

from receipts.domain.hits import Hit
from receipts.domain.profile import RepoLink
from receipts.domain.progress import Proof
from receipts.domain.receipts import ExamStatus, Receipt
from receipts.store.profiles import StoredProfile
from receipts.store.store import Store

KEY = "python:1:typed-functions"


def make_hit(
    detector: str = "python.typed_functions",
    *,
    commit: int = 1,
    path: str = "app/util.py",
docs/plans/2026-12-06-receipts-build.md:197:- [x] `store/hits.py` (with `read_hit`) and `store/receipts.py`, and the ETA methods on `Profiles`,
docs/specs/2026-12-06-receipts-architecture.md:352:class Hits:                                      # store/hits.py
docs/specs/2026-12-06-receipts-architecture.md:356:def read_hit(row: sqlite3.Row) -> StoredHit                      # store/hits.py; receipts.py too
lock: Checked 42 packages in 1ms
247 files left unchanged
Found 2 errors (1 fixed, 1 remaining).
Success: no issues found in 236 source files
pytest: 1767 passed in 36.64s
pytest CI: 1767 passed in 37.24s
pyonly: []
```

… 5 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && uv run --locked ruff check . 2>&1 | head -30; git status --short
```

```
PLR0913 Too many arguments in function definition (15 > 8)
  --> tests/store/records.py:45:5
   |
45 | def make_receipt(
   |     ^^^^^^^^^^^^
46 |     profile_id: int,
47 |     step_key: str = KEY,
   |

Found 1 error.
 M tests/cli/test_receipt.py
 M tests/service/test_receipts_claim.py
 M tests/service/test_receipts_show.py
 M tests/service/test_receipts_skip.py
RM tests/store/hits.py -> tests/store/records.py
 M tests/store/test_hits.py
 M tests/store/test_receipts.py
 M tests/store/test_receipts_hits.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sed -n '/tool.ruff/,/^\[tool.mypy/p' pyproject.toml; grep -rn "noqa: PLR0913" src tests | head
```

```
[tool.ruff]
line-length = 100
target-version = "py313"
# ruff 0.17 also formats the Python blocks in Markdown, which would rewrite the specs.
extend-exclude = ["docs"]

[tool.ruff.lint]
select = ["E", "W", "F", "I", "UP", "B", "SIM", "C4", "RUF", "PT", "PTH", "RET", "ARG", "N", "PL", "S", "BLE", "TC"]

[tool.ruff.lint.pylint]
max-args = 8

[tool.ruff.lint.per-file-ignores]
# These run git with argument lists and a fixed executable name, so S603 and S607 don't apply.
"src/receipts/evidence/git.py" = ["S603", "S607"]
"src/receipts/service/hooks.py" = ["S603", "S607"]
"scripts/githooks/*.py" = ["S603", "S607"]
# Tests assert, compare with literal values, and drive git and the CLI in subprocesses.
"tests/**/*.py" = ["S101", "PLR2004", "S603", "S607"]

[tool.mypy]
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
p='tests/store/records.py'
s=open(p).read()
i=s.index("def make_receipt"); j=s.index("def seed_hits")
new='''def make_receipt(
    profile_id: int,
    step_key: str = KEY,
    *,
    proof: Proof = Proof.EVIDENCED,
    repo_id: int | None = None,
    commit_sha: str | None = None,
    exam_status: ExamStatus = ExamStatus.NONE,
    exam_note: str | None = None,
    skipped_reason: str | None = None,
) -> Receipt:
    """Build a receipt for a step, for skill 7 at level 1, with any of these fields replaced."""
    return Receipt(
        id=None,
        profile_id=profile_id,
        step_key=step_key,
… 79 more lines
```

```
    assert store.receipts.list_for(maya.id) == {KEY: saved}


def test_save_ignores_the_receipts_own_id_and_times(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    stamp = datetime(2001, 1, 1, tzinfo=UTC)

    stamped = dataclasses.replace(
        make_receipt(maya.id), id=999, created_at=stamp, updated_at=stamp
    )

    saved = store.receipts.save(stamped)

    assert saved.id != 999
    assert saved.created_at is not None
    assert saved.created_at.year == datetime.now(UTC).year
    assert saved.updated_at is not None
    assert saved.updated_at.year == datetime.now(UTC).year

```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sed -i '' 's/^uv run --locked ruff check --fix . | tail -1/uv run --locked ruff check --fix . | tail -3/' .git/gate.zsh && zsh .git/gate.zsh
```

```
lock: Checked 42 packages in 2ms
1 file reformatted, 246 files left unchanged
All checks passed!
Success: no issues found in 236 source files
pytest: 1767 passed in 36.58s
pytest CI: 1767 passed in 37.45s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add -A tests/store tests/cli/test_receipt.py tests/service/test_receipts_claim.py tests/service/test_receipts_show.py tests/service/test_receipts_skip.py && git status --short && git commit -q -m "refactor(store): rename the store test helpers and type make_receipt

Decision: D6" && uv run --quiet --script scripts/githooks/commit_msg.py --range c14b55c..HEAD
```

```
M  tests/cli/test_receipt.py
M  tests/service/test_receipts_claim.py
M  tests/service/test_receipts_show.py
M  tests/service/test_receipts_skip.py
R  tests/store/hits.py -> tests/store/records.py
M  tests/store/test_hits.py
M  tests/store/test_receipts.py
M  tests/store/test_receipts_hits.py
commit-msg: checked 7 commits
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && sed -n 134,160p src/receipts/domain/path.py; sed -n 50,58p tests/domain/test_hits_links.py; sed -n 62,70p tests/cli/test_next.py; sed -n 70,98p tests/service/test_verifying_repo.py; grep -rn "id or 0\|\.id or" tests src
```

```
                f"Step {position} is not in the path.", "Run receipts path to see its steps."
            )
        return path.steps[position - 1]
    folded = text.casefold()
    matches = [key for key in keys if key == folded] or (
        [key for key in keys if key.startswith(folded)] if folded else []
    )
    if not matches:
        raise ReceiptsError(
            f"No step matches '{text}'.",
            "Use a step's number from receipts path, or the start of its key, such as fastapi:1.",
        )
    if len(matches) > 1:
        raise ReceiptsError(
            f"'{text}' matches {len(matches)} steps: {', '.join(matches)}.", "Type more of the key."
        )
    return path.steps[keys.index(matches[0])]

def test_a_one_line_hit_links_one_line() -> None:
    hit = make_hit(line_start=7, line_end=7)

    assert build_permalink("git@github.com:maya/practice.git", hit) == (f"{BASE}/app/models.py#L7")


def test_a_path_that_needs_quoting_is_quoted_and_keeps_its_slashes() -> None:
    hit = make_hit("my app/naïve #1.py")
def test_next_counts_one_session_in_the_singular(tmp_path: Path) -> None:
    run_cli(tmp_path, "profile", "daily", "40")

    result = run_cli(tmp_path, "next")
```

… 40 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && for f in "tests/service/test_receipts_skip.py:60:69" "tests/service/test_receipts_claim.py:66:77" "tests/service/test_verifying.py:30:44" "tests/service/test_verifying.py:112:128" "tests/service/test_verifying_rejected.py:45:70"; do IFS=: read p a b <<< "$f"; echo "--- $p"; sed -n "${a},${b}p" $p; done; sed -n 1,15p tests/service/test_verifying_repo.py
```

```
--- tests/service/test_receipts_skip.py
    rejected = save_proof(session, stored_maya, Proof.REJECTED, note="Trivial.", hit_ids=tuple(ids))

    change = skip_step(session, stored_maya, KEY, "I know it.")

    assert change.receipt == dataclasses.replace(
        rejected, skipped_reason="I know it.", updated_at=change.receipt.updated_at
    )
    assert change.receipt.proof is Proof.REJECTED
    assert [hit.id for hit in session.store.receipts.list_hits(rejected.id or 0)] == ids

--- tests/service/test_receipts_claim.py
) -> None:
    repo = session.store.repos.link(stored_maya.id, home / "practice", None, None)
    session.store.hits.save(repo.id, [make_hit()])
    [hit] = session.store.hits.list_for(stored_maya.id, ["python.typed_functions"])
    skipped = save_proof(
        session, stored_maya, Proof.CLAIMED, skipped_reason="At work.", hit_ids=(hit.id,)
    )

    claim_step(session, stored_maya, KEY)

    assert session.store.receipts.list_hits(skipped.id or 0) == []

--- tests/service/test_verifying.py
) -> None:
    sha = git_repo.commit({"app/util.py": UTIL}, "Add util")

    report = verify_repo(linked, stored_maya, git_repo)

```

… 70 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
import re
def sub(p, pairs):
    s=open(p).read()
    for a,b in pairs:
        assert a in s,(p,a)
        s=s.replace(a,b)
    open(p,'w').write(s)
sub('tests/service/test_receipts_skip.py',[('''    assert [hit.id for hit in session.store.receipts.list_hits(rejected.id or 0)] == ids''','''    assert rejected.id is not None
    assert [hit.id for hit in session.store.receipts.list_hits(rejected.id)] == ids''')])
sub('tests/service/test_receipts_claim.py',[('''    assert session.store.receipts.list_hits(skipped.id or 0) == []''','''    assert skipped.id is not None
    assert session.store.receipts.list_hits(skipped.id) == []''')])
sub('tests/service/test_verifying.py',[('''    assert linked.store.receipts.list_hits(receipt.id or 0) == list(issued.hits)''','''    assert receipt.id is not None
    assert linked.store.receipts.list_hits(receipt.id) == list(issued.hits)'''),('''    assert len(linked.store.receipts.list_hits(claimed.id or 0)) == 3''','''    assert claimed.id is not None
    assert len(linked.store.receipts.list_hits(claimed.id)) == 3''')])
sub('tests/service/test_verifying_rejected.py',[('''    assert session.store.receipts.list_hits(receipt.id or 0) == list(issued.hits)''','''    assert receipt.id is not None
    assert session.store.receipts.list_hits(receipt.id) == list(issued.hits)'''),('''    assert len(session.store.receipts.list_hits(receipt.id or 0)) == 3''','''    assert receipt.id is not None
    assert len(session.store.receipts.list_hits(receipt.id)) == 3''')])
EOF
grep -rn "or 0" tests src --include=*.py | head
… 1 more lines
```

```
src/receipts/domain/profile.py:50:        """Return the level of a skill, or 0 when the profile lacks it."""
lock: Checked 42 packages in 1ms
247 files left unchanged
All checks passed!
Success: no issues found in 236 source files
pytest: 1767 passed in 37.63s
pytest CI: 1767 passed in 40.04s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add tests/service/test_receipts_skip.py tests/service/test_receipts_claim.py tests/service/test_verifying.py tests/service/test_verifying_rejected.py && git commit -q -m "test(service): assert a receipt id is set before using it

Decision: D1
Decision: D2" && uv run --quiet --script scripts/githooks/commit_msg.py --range c14b55c..HEAD
```

```
commit-msg: checked 8 commits
```

Now claim test + verifying_repo test.

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
def sub(p, pairs):
    s=open(p).read()
    for a,b in pairs:
        assert a in s,(p,a)
        s=s.replace(a,b)
    open(p,'w').write(s)
sub('tests/service/test_receipts_claim.py',[('claim_step(session, dataclasses.replace(blank_maya), "1")','claim_step(session, blank_maya, "1")')])
sub('tests/service/test_verifying_repo.py',[('''    git_repo.commit({"a.py": "x = 1\\n"}, "Add a")
    link = link_practice(session, blank_maya, git_repo)''','''    git_repo.commit({"app/util.py": UTIL}, "Add util")
    link = link_practice(session, blank_maya, git_repo)'''),("from tests.repos import TempRepo","from tests.practice import UTIL\nfrom tests.repos import TempRepo")])
EOF
git diff tests/service/test_verifying_repo.py | head -30; grep -n "dataclasses" tests/service/test_receipts_claim.py
```

```
diff --git a/tests/service/test_verifying_repo.py b/tests/service/test_verifying_repo.py
index 0b54162..2289cfb 100644
--- a/tests/service/test_verifying_repo.py
+++ b/tests/service/test_verifying_repo.py
@@ -8,6 +8,7 @@ from receipts.errors import ReceiptsError, format_path
 from receipts.evidence.git import NotAGitRepoError
 from receipts.service.session import Session
 from receipts.service.verifying import find_repo, verify
+from tests.practice import UTIL
 from tests.repos import TempRepo
 from tests.service.repos import link_practice
 
@@ -75,7 +76,7 @@ def test_find_repo_reads_the_cursor_the_store_holds_now(
 def test_verify_without_a_goal_raises_before_scanning(
     session: Session, blank_maya: Profile, git_repo: TempRepo
 ) -> None:
-    git_repo.commit({"a.py": "x = 1\n"}, "Add a")
+    git_repo.commit({"app/util.py": UTIL}, "Add util")
     link = link_practice(session, blank_maya, git_repo)
 
     with pytest.raises(ReceiptsError, match=r"maya has no goal yet\."):
1:import dataclasses
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && zsh .git/gate.zsh && git diff --stat
```

```
lock: Checked 42 packages in 2ms
247 files left unchanged
Found 1 error (1 fixed, 0 remaining).
Success: no issues found in 236 source files
pytest: 1767 passed in 39.40s
pytest CI: 1767 passed in 39.48s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
 tests/service/test_receipts_claim.py | 3 +--
 tests/service/test_verifying_repo.py | 3 ++-
 2 files changed, 3 insertions(+), 3 deletions(-)
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add tests/service/test_receipts_claim.py tests/service/test_verifying_repo.py && git commit -q -m "test(service): tighten the no-goal tests of claim and verify

Decision: D1
Decision: D2" && python3 - <<'EOF'
def sub(p, pairs):
    s=open(p).read()
    for a,b in pairs:
        assert a in s,(p,a)
        s=s.replace(a,b)
    open(p,'w').write(s)
sub('tests/store/test_receipts.py',[('''    stamped = dataclasses.replace(
        make_receipt(maya.id), id=999, created_at=stamp, updated_at=stamp
    )

    saved = store.receipts.save(stamped)

    assert saved.id != 999
    assert saved.created_at is not None
    assert saved.created_at.year == datetime.now(UTC).year
    assert saved.updated_at is not None
… 14 more lines
```

```
Traceback (most recent call last):
  File "<stdin>", line 7, in <module>
  File "<stdin>", line 4, in sub
AssertionError: ('tests/store/test_receipts.py', '    stamped = dataclasses.replace(\n        make_receipt(maya.id), id=999, created_at=stamp, updated_at=stamp\n    )\n\n    saved = store.receipts.save(stamped)\n\n    assert saved.id != 999\n    assert saved.created_at is not None\n    assert saved.created_at.year == datetime.now(UTC).year\n    assert saved.updated_at is not None\n    assert saved.updated_at.year == datetime.now(UTC).year\n')

def test_save_ignores_the_receipts_own_id_and_times(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    stamp = datetime(2001, 1, 1, tzinfo=UTC)

    stamped = dataclasses.replace(make_receipt(maya.id), id=999, created_at=stamp, updated_at=stamp)

    saved = store.receipts.save(stamped)

    assert saved.id != 999
    assert saved.created_at is not None
    assert saved.created_at.year == datetime.now(UTC).year
    assert saved.updated_at is not None
    assert saved.updated_at.year == datetime.now(UTC).year


def test_save_stores_times_as_iso_text_from_now(
    store: Store, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git log --oneline | head -1 && python3 - <<'EOF'
p='tests/store/test_receipts.py'
s=open(p).read()
a='''def test_save_ignores_the_receipts_own_id_and_times(store: Store) -> None:
    maya = store.profiles.create("maya", 5, 20, None)
    stamp = datetime(2001, 1, 1, tzinfo=UTC)

    stamped = dataclasses.replace(make_receipt(maya.id), id=999, created_at=stamp, updated_at=stamp)

    saved = store.receipts.save(stamped)

    assert saved.id != 999
    assert saved.created_at is not None
    assert saved.created_at.year == datetime.now(UTC).year
    assert saved.updated_at is not None
    assert saved.updated_at.year == datetime.now(UTC).year
'''
b='''def test_save_ignores_the_receipts_own_id_and_times(
    store: Store, monkeypatch: pytest.MonkeyPatch
) -> None:
… 15 more lines
```

```
2627571 test(service): tighten the no-goal tests of claim and verify
lock: Checked 42 packages in 1ms
247 files left unchanged
All checks passed!
Success: no issues found in 236 source files
pytest: 1767 passed in 38.59s
pytest CI: 1767 passed in 37.41s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add tests/store/test_receipts.py && git commit -q -m "test(store): patch the clock instead of reading the year

Decision: D6" && python3 - <<'EOF'
def sub(p, pairs):
    s=open(p).read()
    for a,b in pairs:
        assert a in s,(p,a)
        s=s.replace(a,b)
    open(p,'w').write(s)
sub('src/receipts/domain/path.py',[('''    matches = [key for key in keys if key == folded] or (
        [key for key in keys if key.startswith(folded)] if folded else []
    )
''','''    if folded in keys:
        return path.steps[keys.index(folded)]
    matches = [key for key in keys if key.startswith(folded)] if folded else []
''')])
sub('tests/domain/test_hits_links.py',[('== (f"{BASE}/app/models.py#L7")','== f"{BASE}/app/models.py#L7"')])
sub('tests/cli/test_next.py',[('== ("About 32 minutes: 1 session at 40 min a day.")','== "About 32 minutes: 1 session at 40 min a day."')])
EOF
sed -n 126,150p src/receipts/domain/path.py
```

```
def find_step(path: LearningPath, text: str) -> Step:
    """Return the step that `text` names: its 1-based position, a key, or the start of one."""
    text = text.strip()
    keys = [step.key for step in path.steps]
    if text.isdecimal():
        position = int(text)
        if not 1 <= position <= len(keys):
            raise ReceiptsError(
                f"Step {position} is not in the path.", "Run receipts path to see its steps."
            )
        return path.steps[position - 1]
    folded = text.casefold()
    if folded in keys:
        return path.steps[keys.index(folded)]
    matches = [key for key in keys if key.startswith(folded)] if folded else []
    if not matches:
        raise ReceiptsError(
            f"No step matches '{text}'.",
            "Use a step's number from receipts path, or the start of its key, such as fastapi:1.",
        )
    if len(matches) > 1:
        raise ReceiptsError(
            f"'{text}' matches {len(matches)} steps: {', '.join(matches)}.", "Type more of the key."
        )
    return path.steps[keys.index(matches[0])]
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && python3 - <<'EOF'
def sub(p, pairs):
    s=open(p).read()
    for a,b in pairs:
        assert a in s,(p,a)
        s=s.replace(a,b)
    open(p,'w').write(s)
sub('src/receipts/service/progress.py',[('_TIMES = "\\u00d7"','# Escaped: ruff\'s RUF001 flags this as a look-alike of x.\n_TIMES = "\\u00d7"')])
sub('src/receipts/service/verifying.py',[('''    session: Session, receipt: Receipt | None, hits: list[StoredHit]
) -> list[StoredHit]:''','''    session: Session, receipt: Receipt | None, hits: Sequence[StoredHit]
) -> Sequence[StoredHit]:'''),("import dataclasses\n","import dataclasses\nfrom collections.abc import Sequence\n")])
sub('src/receipts/cli/render/receipts.py',[('''        note = f": {receipt.exam_note}" if receipt.exam_note else ""''','''        note = f": {receipt.exam_note}" if receipt.exam_note is not None else ""'''),('''def print_hit_lines(hits: tuple[Hit, ...]) -> None:''','''def print_hit_lines(hits: Iterable[Hit]) -> None:'''),('from receipts.cli.render import console','from collections.abc import Iterable\n\nfrom receipts.cli.render import console')])
sub('src/receipts/cli/render/progress.py',[('''    position = 1 + [candidate.step.key for candidate in view.progress.steps].index(step.key)''','''    position = view.path.steps.index(step) + 1''')])
EOF
grep -n "_list_counted_hits" -B2 -A12 src/receipts/service/verifying.py | sed -n 1,40p; sed -n 1,8p src/receipts/cli/render/receipts.py
```

```
75-    issued: list[IssuedReceipt] = []
76-    for step in planned.path.steps:
77:        counted = _list_counted_hits(session, receipts.get(step.key), hits)
78-        met = requirements_met(step.template.proof, counted)
79-        if met is None:
80-            continue
81-        newest = max(met, key=lambda hit: (hit.committed_at, hit.id))
82-        receipt = Receipt(
83-            id=None,
84-            profile_id=profile.id,
85-            step_key=step.key,
86-            skill_id=step.template.skill_id,
87-            level=step.template.level,
88-            proof=Proof.EVIDENCED,
89-            repo_id=newest.repo_id,
--
98-
99-
100:def _list_counted_hits(
101-    session: Session, receipt: Receipt | None, hits: Sequence[StoredHit]
102-) -> Sequence[StoredHit]:
103-    """Return the hits that may earn a step: all of them, none, or those after a rejection."""
104-    if receipt is None or (receipt.proof is Proof.CLAIMED and receipt.skipped_reason is None):
105-        return hits
106-    if receipt.proof is not Proof.REJECTED:
107-        return []
108-    linked = session.store.receipts.list_hits(receipt.id) if receipt.id is not None else []
109-    newest_id = max((hit.id for hit in linked), default=0)
110-    return [hit for hit in hits if hit.id > newest_id]
"""Output for one receipt: its proof, its hits and the commands that change it."""
```

… 7 more lines

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && zsh .git/gate.zsh; git status --short
```

```
lock: Checked 42 packages in 1ms
247 files left unchanged
All checks passed!
Success: no issues found in 236 source files
pytest: 1767 passed in 39.30s
pytest CI: 1767 passed in 38.37s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
 M src/receipts/cli/render/progress.py
 M src/receipts/cli/render/receipts.py
 M src/receipts/domain/path.py
 M src/receipts/service/progress.py
 M src/receipts/service/verifying.py
 M tests/cli/test_next.py
 M tests/domain/test_hits_links.py
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && git add src/receipts/domain/path.py tests/domain/test_hits_links.py && git commit -q -m "refactor(domain): return an exact step key before prefix matching

Decision: D2" && git add src/receipts/service/progress.py src/receipts/service/verifying.py && git commit -q -m "refactor(service): comment _TIMES; take a Sequence of hits

Decision: D1
Decision: D2" && git add src/receipts/cli/render/progress.py src/receipts/cli/render/receipts.py tests/cli/test_next.py && git commit -q -m "refactor(cli): widen print_hit_lines and tidy two render lines

Decision: D3" && uv run --quiet --script scripts/githooks/commit_msg.py --range c14b55c..HEAD; git log --oneline c14b55c..HEAD; git status --short
```

```
commit-msg: checked 13 commits
3270c04 refactor(cli): widen print_hit_lines and tidy two render lines
b290fd7 refactor(service): comment _TIMES; take a Sequence of hits
44b53da refactor(domain): return an exact step key before prefix matching
ddf2af7 test(store): patch the clock instead of reading the year
2627571 test(service): tighten the no-goal tests of claim and verify
e1c31f1 test(service): assert a receipt id is set before using it
0b1731c refactor(store): rename the store test helpers and type make_receipt
4310bab fix(service): count every hit for a rejected receipt with no id
61378cb refactor(service): match the claim rules on proof and skip reason
59e565b refactor(cli): share one describe_step in render/plans
9862d08 refactor(service): build Receipt from keyword arguments
2491de2 test(cli): check the detectors and every excerpt in the receipts flow
2b48cef test(service): cover the no-goal error of skip and show
```

→ `shell`

```
command: cd ~/projects/proxify-hackathon-2026 && zsh .git/gate.zsh | tail -9; rm .git/gate.zsh; git status --short | wc -l
```

```
Success: no issues found in 236 source files
pytest: 1767 passed in 38.53s
pytest CI: 1767 passed in 38.91s
pyonly: []
secrets: []
personal: []
denylist: []
worklog:      196
long files: []
       0
```

All eight findings are fixed in 13 new commits, `c14b55c..3270c04`. Nothing was pushed. The final gate run at HEAD passes and the working tree is clean.

**Commits** (subject, sha, trailer)
1. `2b48cef` test(service): cover the no-goal error of skip and show. D2
2. `2491de2` test(cli): check the detectors and every excerpt in the receipts flow. D1
3. `9862d08` refactor(service): build Receipt from keyword arguments. D2
4. `59e565b` refactor(cli): share one describe_step in render/plans. D3
5. `61378cb` refactor(service): match the claim rules on proof and skip reason. D2
6. `4310bab` fix(service): count every hit for a rejected receipt with no id. D1
7. `0b1731c` refactor(store): rename the store test helpers and type make_receipt. D6
8. `e1c31f1` test(service): assert a receipt id is set before using it. D1, D2
9. `2627571` test(service): tighten the no-goal tests of claim and verify. D1, D2
10. `ddf2af7` test(store): patch the clock instead of reading the year. D6
11. `44b53da` refactor(domain): return an exact step key before prefix matching. D2
12. `b290fd7` refactor(service): comment _TIMES; take a Sequence of hits. D1, D2
13. `3270c04` refactor(cli): widen print_hit_lines and tidy two render lines. D3

**Gates at HEAD**
- lock: `Checked 42 packages in 1ms`
- format: `247 files left unchanged`
- lint: `All checks passed!`
- types: `Success: no issues found in 236 source files`
- tests: `1767 passed in 38.53s`
- tests as CI: `1767 passed in 38.91s`
- Python only: nothing printed
- secrets: nothing printed
- personal data: nothing printed
- private names: nothing printed
- work log: 196 lines
- module and test files: none over 200 lines
- commit rules: `commit-msg: checked 13 commits`

**Notes**
- **Test-first:** I ran finding 6's new test against the old code and it failed (`ValueError` unpacking an empty `issued`). The test is `test_a_rejected_receipt_with_no_id_counts_every_hit`. A saved receipt always has an id, so it monkeypatches `receipts.list_for` to return one without an id.
- **Finding 7:** the old `make_receipt` took `**changes`, so it couldn't become fully explicit. 15 keyword arguments tripped ruff's too-many-arguments rule (PLR0913). `make_receipt` now takes the 6 fields most tests set: `proof`, `repo_id`, `commit_sha`, `exam_status`, `exam_note` and `skipped_reason`. Tests that need `skill_id`, `level`, `id`, the times or the JSON fields use `dataclasses.replace` on the result.
- **Finding 2:** the flow test now opens Maya's store read-only to read the stored hits' detectors (new `read_detectors` helper).
- **Finding 4:** I added a private `_describe_skill` in `plans.py`. It returns `Python 1`, which both `describe_step` and the path table's Skill column use.
- **Finding 5:** the claim `match` has a bare `pass` arm for a skipped claim, with a short comment.
- **Return type:** `_list_counted_hits` now returns `Sequence[StoredHit]` as well as taking one, which the spec didn't ask for. It follows from returning `hits` unchanged.
- **Finding 8:** `exam_note is not None` now prints `Exam: done: ` for an empty note, where it used to print nothing after the status.
- **Mutation check:** I did not run one for the `test_verifying_repo.py` UTIL change.
- **Stray files:** early on I wrongly ran `cat > /tmp/null`, which left an empty `/tmp/null` outside the repo. I left it, so you can delete it. I also made a scratch `.git/gate.zsh` for the gate commands and have removed it.
- **Nothing blocked:** no fix conflicted with the specs, and I made no edits under `docs/` or `.worklog/`.
