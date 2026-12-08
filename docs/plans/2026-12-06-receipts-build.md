---
status: done
date: 2026-12-06
prd: ../prds/receipts.prd.md
specs: ../specs/
---

# receipts: build plan

**Goal:** ship receipts by **Wed 9 Dec 09:00 CET**: the five core capabilities on video, the
examiner with visible failure handling, and as many extensions as fit. Day 3 was Sun 6 Dec, day 4
is Mon 7 Dec, and day 5 is Tue 8 Dec.

## Constraints

- These are hackathon rules, so they are hard:
  - never rewrite history;
  - no secrets, personal data or another codebase's content in the repo or the logs;
  - every decision is logged before or with its first commit, and tagged with `Decision: Dn`;
  - Python only.
- The work log must stay **under 200 lines**, and `/check` counts them. Entries stay at about 12
  lines, each "Commits" list stays on one line, and each "Looking back" gets one line.
- Every command must work without an LLM key.
- **Model split** (the owner's standing rule): the PRD, specs, plan and reviews come from the
  strongest model (Opus 5.5). Each slice is built by Sonnet 5.5 with **fresh context**. When a spec
  is ambiguous, the builder stops and flags it instead of guessing. One-line fixes go to Haiku 5.5.

## How a slice is run

1. **Build.** The planning session launches a Sonnet 5.5 subagent with fresh context and the
   slice's instructions (first in S1, ruling 4); `/slice <n> [notes]` in a new Sonnet 5.5 session
   does the same (`.opencode/commands/slice.md`). The builder reads `AGENTS.md`, the conventions,
   the slice and its spec sections, builds test-first, runs the `check` skill before each commit,
   ticks the slice's boxes and reports. It never pushes.
2. **Review.** The read-only Opus reviewer (`.opencode/agents/reviewer.md`; `/review <range>`)
   checks the slice's commits against the specs, the Python idioms and the hackathon rules, runs
   every gate, and reports every finding by severity.
3. **Fix everything** (D9). The builder fixes every finding in new commits, nits included, and the
   reviewer runs again on the fixes. The loop ends when the reviewer approves with no findings.
4. **Push.** The owner approves each push. The next slice starts once the review approves and the
   local gates pass, because they run CI's own commands; CI then checks every push (D12). The next
   commit fills in the work log's "Commits" lines.

## Slices

### S0 Ground (day 3)

- [x] Repo, starter kit committed unchanged, challenge brief under `docs/challenge/`
- [x] PRD, four specs, this plan, conventions, `AGENTS.md` (with `CLAUDE.md` linked to it); work
  log D1–D8
- [x] Agent setup: `opencode.jsonc` (permissions, the project's ruff as formatter); `/slice`,
  `/review`, `/check` and `/decision`; the reviewer agent; the `check` and `decision` skills;
  `.claude/settings.json` for Claude Code
- [x] GitHub repo `jkrgS/receipts` (private until submission), pushed; decision commits linked in
  the work log

### S1 Scaffold and git hooks (day 3 evening, about 2 h). `Decision: D4`, `Decision: D8`

Specs: architecture §1–4, §7, §8 and §9.

- [x] Project files, made and configured as in §8: `pyproject.toml`, `.python-version`, `uv.lock`
- [x] `src/receipts/`: `__init__.py`, `__main__.py`, `errors.py`, `settings.py`; an empty package
  per layer (`domain`, `catalog`, `evidence`, `examiner`, `store`, `service`) whose docstring
  states the layer's rule; `cli/__init__.py` with `app` and `--version`; `cli/render.py`
- [x] Tests (packages, §7): `tests/conftest.py` with `git_repo` and the `ALLOW_MODEL_REQUESTS`
  line;
  `tests/test_cli.py` (`receipts --version`, and `python -m receipts --version` in a subprocess);
  `tests/test_settings.py` (defaults, every variable, blank values, each invalid value naming its
  variable, the `llm_available` cases)
- [x] `tests/test_architecture.py` (§2): green on the empty layers, red on hand-written modules
  that break each rule
- [x] Git hooks (§9): the two shims, `scripts/__init__.py`,
  `scripts/githooks/{__init__,commit_msg,pre_push}.py`, and `tests/githooks/` with the end-to-end
  tests
- [x] `.github/workflows/ci.yml` (§9)
- [x] README "Run it locally" made real: clone, `git config core.hooksPath .githooks`, `uv sync`,
  `uv run receipts --version`, and the four checks
- [x] Done when `uv run receipts --version` and the four gates pass locally, and the end-to-end
  test rejects a commit with `Decision: D99`
- [x] CI green on GitHub after the owner pushes: run #2 on `299dd56`, once Actions ran on the
  account (rulings 8 and 9)

Trailers: commits for the scaffold, settings, CLI, architecture test and README carry
`Decision: D4`; the git hooks carry `Decision: D8`; CI carries both. Hooks are tried only in
temporary repos. Never make a throwaway commit in this repository or change its git config: its
history is permanent. The owner turns the hooks on after review.

### S2 Graph, catalog, gap (day 3 night, about 2.5 h). `Decision: D5`

Specs: planning §1–4; architecture §1–3 and §7.

- [x] `src/receipts/data/skills.json`, copied with `cp` from `/skills.json` and never retyped, and
  the test that keeps the two byte-identical
- [x] `domain/skills.py` (`slug`, `Skill`, `Prerequisite`, `SkillGraph`, `UnknownSkillError`) with
  tests: the slug examples, 100 unique slugs, forward references, prerequisites and their `why`,
  every `resolve` path, suggestions, and the error's message and hint
- [x] `data/catalog/edges.toml`, `roles.toml` and `transfer.toml` as in §2; `catalog/loader.py`
  with the two builders and the two cached loaders; the private `catalog/_schema.py` and
  `catalog/_version.py` (the version hash); and one test per `CatalogError` rule
- [x] `domain/profile.py`; `domain/catalog.py` with `GoalTemplate`, `Analogue`, `Catalog` (no
  steps yet) and `UnknownGoalError`; `domain/gap.py`; the `graph`, `catalog` and `maya` fixtures
- [x] Tests for `Catalog.goal` (stack prefix, skill name, key, title, alias, unknown goal, unknown
  stack skill) and the gap: Maya's golden gap, the Kubernetes and GitHub Actions overrides, the
  removed-prerequisite warning, a prerequisite raising a goal's target, transitive prerequisites,
  and transfer selection (levels 3 to 5, the 0.6 cap, ties, levels below 3)
- [x] `tests/test_conventions.py` (architecture §7, D9): Markdown prose at 100 characters or fewer,
  and every Python file at 200 lines or fewer
- [x] Done when the four gates pass, also under `GITHUB_ACTIONS=true`, the review approves, and CI
  is green after the owner pushes

### S3 Path and progress (day 4 morning, about 3 h). `Decision: D2`, `Decision: D5`, `Decision: D10`

Specs: planning §2 (the step files), §5 and §6; architecture §1–3 and §7; evidence §3 (what each
detector matches, for writing the tasks).

- [x] `domain/catalog.py`: `Requirement`, `StepTemplate`, `generic_step()` (with its `ValueError`),
  `Catalog.steps` (empty by default) and `Catalog.templates()`, with tests for the generic fields
  and for `templates()`: a skill and level's curated templates when it has any, else the generic
  one
- [x] The loader, refactored first with no change in behaviour: `CatalogError` and the shared
  helpers move to `catalog/_read.py`. Then the step models in `catalog/_schema.py`,
  `build_steps()` in `catalog/_steps.py`, `build_catalog(..., steps_toml, version)`,
  `load_catalog()` reading `steps/*.toml`, and the `edges.toml` rule against a repeated
  prerequisite (§1). One test per rule, each mutation-checked (conventions, "Tests")
- [x] `data/catalog/steps/<slug>.toml` for the 16 skills of the §2 table: all 31 curated steps,
  written to "Writing the steps", and a test that the packaged steps match the table (skill,
  level, key, title, minutes, proof), with each objective one sentence under 140 characters
  (`is_one_sentence`, moved to `tests/catalog/prose.py`) and no backticks in any text
- [x] `domain/path.py` with `plan_path`: tests for the step key and minutes, both dependency rules,
  the heap order, an empty gap, and the three golden paths of §5
- [x] `domain/progress.py`: tests for each state rule, `next`, the fields and counts, proven
  levels, `eta`, `sessions`, the path diff, an empty path, and the golden progress and diff of §6
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the owner pushes

### S4 Store and the CLI for profile, gap and path (day 4 afternoon, about 3 h). `Decision: D3`, `Decision: D6`, `Decision: D10`, `Decision: D11`

Specs: architecture §1–3, §5, §6 and §7; planning §7; evidence §1 (the part S4 builds).

- [x] `store/db.py` (`connect`, `MIGRATIONS` with schema v1, `now`); `store/store.py` and the
  `profiles`, `overrides`, `repos` and `paths` classes, each tested on a temporary database through
  the `store` fixture; `tests/conftest.py` also removes `COLUMNS` and `TERM` at import
  (architecture §7)
- [x] `errors.format_path`, tested on the home directory itself, a path inside it and one outside;
  `errors.mask_home`, tested on text with and without the home path; `RepoLink` in
  `domain/profile.py`
- [x] `domain/replan.py`: `PlanInputs` with its JSON round trip and fingerprint, `plan_inputs`, and
  `describe_change`, with a test for each kind of change in the reason
- [x] `evidence/git.py`: `GitRepo.discover`, `head` and `remote_url` with `NotAGitRepoError`,
  tested on temporary repos: a remote URL whose credentials are removed, an scp-style address, a
  local remote that gives `None`, and git missing from `PATH`
- [x] `service/session.py`, `service/profiles.py` and `service/planning.py` (`change_gap`,
  `refresh_path`), with a test for every error the services raise, and one showing that a failed
  call writes nothing
- [x] `cli/context.py`, the global options, and `init`, `profile …`, `goals`, `link`, `gap` and
  `path`, printing through `cli/render/`; a CliRunner test for each command's output and errors,
  and for an unexpected error with and without `--debug`
- [x] The flow test of architecture §6, with its numbers
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the owner pushes
- [x] **Checkpoint:** capabilities 1–3 work in the terminal, ready for the owner to try.

### S5 Evidence: git and the detectors (day 4 evening, about 3 h). `Decision: D1`, `Decision: D2`

Specs: evidence §1–5; architecture §1–3 and §7.

- [x] `evidence/git.py`: `is_ancestor`, `changes` and `BlobReader`, tested on temporary repos:
  added lines; a root commit; an empty commit and a commit that only deletes files, which both
  yield `(commit, [])`; a binary file; a quoted path and a path with a space; a pure rename and a
  renamed and edited file; an added code line that starts with `++`; an unknown sha in
  `is_ancestor`; each case where `read` gives `None`; and git failing inside `changes`, which runs
  `_run` with `check=True`, with git's stderr passed through `mask_home`
- [x] `domain/hits.py`, and the framework: `framework.py`, `syntax.py` and `run.py`. Tests cover
  registering, `applies_to`, line splitting, a file that fails to parse (including a
  `SyntaxWarning` that must stay silent), the match and symbol rules, substantive lines (a blank
  line, a comment or a docstring added inside old code earns nothing), both forms of the 60-line
  cut, `added`, and redaction in excerpts
- [x] The 29 detectors marked S5 in evidence §3, in the modules it names, each with a positive and
  a negative case, and `tests/evidence/test_coverage.py` (architecture §7)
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
  (`claim_step`, `skip_step`, `show_receipt`): a test for every error they raise, `eta_change`
  (first check, later, earlier, unchanged, nothing left), `describe_proof` (` ×n`, a symbol, an id
  no registry has), and a rejected receipt that is skipped and then claimed
- [x] `cli/progress.py` (`verify`, `next`, `status`) and `cli/receipts.py` (`receipt`, `claim`,
  `skip`), printing through `cli/render/progress.py`, `cli/render/receipts.py`, `pluralize` and the
  three public helpers of `cli/render/plans.py`; a CliRunner test for each command's output and
  errors, and for the revision panel each prints
- [x] The flow test of architecture §6 (`tests/cli/test_flow_receipts.py`), with its numbers
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the owner pushes
- [x] **Checkpoint:** capabilities 1–4 work with no LLM, ready for the owner to try. CI shows it in
  the whole demo's run with no LLM (`tests/service/test_demo_week.py`).

### S6 Examiner (day 5 morning, about 3 h). `Decision: D7`

Specs: examiner §1–6 and §9; evidence §6 (step 7); architecture §1–4, §6 ("What S6 adds to the
commands" and its flow test), §7 and §8.

- [x] `examiner/schema.py`, `context.py` (`make_context`), `prompts.py`, `agents.py` (with the
  banner off), `grounding.py` (`check_citations`, `validate_verdict`), `guard.py`
  (`injection_suspected`, `guard_verdict`), `faults.py` (`build_fault_models`), `failures.py`
  (`describe_failure`, `log_failure`) and `service.py` (`Answer`, `run_agent`, `examine`), and
  `Settings.find_missing_key`, with every test in examiner §9; `tests/conftest.py` removes the two
  key variables as it is imported and keeps them in `REMOVED_KEYS`
- [x] `domain/exams.py` (`VerdictOutcome`, `CitedLine`, `VerdictView`, `ExamView`),
  `service/exam_records.py` and `service/examining.py`, with `hold_exam_lock`, and their
  tests (examiner §5 and §9); `verify` examines inline, starts the background exam, or defers with
  `--no-exam` (evidence §6, step 7), tested for each case
- [x] `cli/exam.py` (`receipts exam [STEP] [--pending] [--quiet]`), `verify --no-exam`, and
  `cli/render/exams.py`: the exam block in `verify`, `exam` and `receipt`, and `next`'s micro-task
  line; a CliRunner test for each, with the fake examiner and with faults
- [x] S5b's flow test, CliRunner tests, goldens and service tests updated for the offline exam that
  `verify` now runs (architecture §6)
- [x] The flow test of architecture §6 (`tests/cli/test_flow_exam.py`), with its outputs
- [x] A run against the real API: the owner's, locally with their key, or `evals.yml` once S7d is
  pushed (ruling 27); adjust the prompt if verdicts are off, and log the change as a ruling. The
  first `evals.yml` run, 47958232855 on `67cf0c2`, judged all 12 cases right, so the prompt stays
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the owner pushes
- [x] **Checkpoint:** all five capabilities work, ready for the owner to try. Push.

### S7 Extensions (day 5)

S7 runs as five slices, in this order, each built and reviewed like the others. They follow what
the video needs: the hook and `defend` first, then the montage's demo, export and evals, then the
other detectors. E6 and E7 come only if the day allows.

A new choice goes in a plan ruling. It becomes a decision, `D13` and on, only when no decision so
far covers it, and its entry first frees its own lines elsewhere in the work log, which must stay
under 200 lines.

#### S7a Post-commit hook. `Decision: D3`

Specs: evidence §6 and §7 (E1); examiner §5 (`start_background_exam`); architecture §1–3 and
§6–8.

- [x] `GitRepo.hooks_dir` and `common_dir`, `service/hooks.py` (`install_hook`, `uninstall_hook`),
  `receipts hook install|uninstall` with `cli/render/hooks.py`, `verify --hook` with
  `verify(..., background=...)` and `command_session(..., hook=...)`, and every test evidence §7
  lists, the end-to-end hook included; `service/hooks.py`'s per-file ignore goes
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the owner pushes

#### S7b Explain-back. `Decision: D2`, `Decision: D7`

Specs: examiner §1, §2, §4, §5, §6 and §7 (E2); evidence §4; architecture §1–3, §6 and §7.

- [x] First, in its own commit with `Decision: D9`: the commit hook checks each body line's width
  (architecture §9, ruling 34)
- [x] The contracts and views, the two agents with their instructions, validators and prompt,
  `guard_grade`, `ask` and `grade`, `service/defending.py`, the views and template in
  `service/exam_records.py`, `receipts defend`, `exam --pending` grading defenses, the defense in
  `receipt`, `examine_receipt` keeping `DEFENDED`, and every test examiner §7 lists; S6's test and
  golden of `No exams pending.` updated to `No exams or defenses pending.`
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the owner pushes

#### S7c Demo and export. `Decision: D3`, `Decision: D11`

Specs: architecture §6 (E3 and E5) and §8; evidence §4 and §6 (`parse_github_repo`,
`build_commit_link`).

- [x] E3: `domain/demo.py`, `catalog/demo.py`, `data/demo/script.toml`, `service/demo.py`,
  `handle_errors`, `receipts demo` with `cli/render/demo.py`, and its tests, the whole demo run
  with `--no-llm` included
- [x] E5: `parse_github_repo` and `build_commit_link`, `service/exporting.py`, `receipts export`
  with `cli/render/exports.py`, and its tests
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the owner pushes

#### S7d Evals. `Decision: D7`

Specs: examiner §1 (`make_context`), §5 (`run_agent`), §8 and §9; architecture §7 and §8.

- [x] E4: `evals/` with its 12 cases, `load_cases`, `run_cases`, `render_table`,
  `python -m evals.examiner`, the `eval_keys` fixture and `tests/evals/`; `evals` in mypy's
  `files`; `.github/workflows/evals.yml` (examiner §8)
- [x] One `evals.yml` run on GitHub once S7d is pushed, with its table in the README
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the owner pushes

#### S7e The other 19 detectors. `Decision: D1`

Specs: evidence §2 (the commit detectors, and how commit hits show) and §3 (the rows marked S7);
examiner §5 (`CitedLine`, `view_record`, `view_outcome`) and §7 (`view_question`, the commit hit's
template question); architecture §6 and §7.

- [x] The commit detector framework (`CommitDetector`, `commit_detector`, `COMMIT_REGISTRY`,
  `run_commit`), `verify` running the commit detectors first (evidence §6, step 4), and commit
  hits shown as evidence §2 says in `verify`, `receipt`, `export`, the exam block's `Cited` line,
  and `defend`'s template and focus line, through `CitedLine.commit` and the views taking hits
- [x] The 19 detectors marked S7, each with a positive and a negative case, and the full coverage
  test (architecture §7)
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the owner pushes

#### Only if the day allows

- [ ] E6 `receipts scan`: not built. Without a new video it wouldn't count as an extension (ruling
  54), and none of the three reads of the other entries named it as a gap (rulings 49, 54 and 58)
- [x] E7 free-text goals (S11d)

### S8a Agent logs. `Decision: D11`

Specs: architecture §1, §8 and §10; the check skill's guards (`.claude/skills/check/SKILL.md`).

- [x] `scripts/agent_logs/` (`export.py`, `lists.py`, `curate.py`, `scrub.py`, `render.py`,
  `__main__.py`) and `tests/agent_logs/`, with every test §10 lists; the Markdown width rule skips
  `agent-logs/`, and `scripts/agent_logs/export.py` gets its per-file ignore
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the push

### S8 Submission (day 5 evening, before Wed 09:00 CET)

- [x] README: stack, run locally, the five capabilities with their commands, LLM setup, failure
  demo, evals, extensions
- [x] Work log: Commits and Looking back filled in for every decision; About table finished; under
  200 lines
- [x] Session logs in `agent-logs/`: with the denylist up to date, `scripts/agent_logs/`
  (architecture §10) rendered every session from kick-off on. The planner drafted the cut list, and
  the keep list ended empty (ruling 48). The owner handed the approval to the planner and the
  reading to a fresh reviewer, which searched every transcript before anything was published, round
  after round, until it found nothing to hold back. The planner wrote `agent-logs/README.md`: how
  the work ran, what was left out, and how to read the transcripts. Then the `check` skill, whose
  guards cover `agent-logs/`.
- [x] Video, 3 minutes or less, screen only: a 2:59 terminal recording, made with `vhs`, of
  `receipts demo --pause` with the real examiner, then the hook, `defend` and the evals table, with
  a title card and a badge naming each capability, attached to release `v0.1.0` as an
  [MP4](https://github.com/jkrgS/receipts/releases/download/v0.1.0/receipts-demo.mp4). It is also on
  YouTube, unlisted; that link goes only into the submission form
- [x] `gh repo edit jkrgS/receipts --visibility public --accept-visibility-change-consequences`,
  then a ruleset on `main` that blocks force pushes and deletion (free once the repo is public)
- [x] The day-3 startup-failure run is deleted before the repo goes public: no job ran, and
  GitHub blamed the workflow file, which ruling 8 shows was not the cause
- [x] Submission form: repo link, stack "Python", video link

### S9 Score push (day 5 night). `Decision: D9`, `Decision: D7`, `Decision: D4`

Each part is pushed on its own, once its review approves with no findings and its gates pass, so
a part that doesn't finish before the deadline leaves `main` as good as it was (ruling 49).

- [x] S9a: `scripts/guards.py`, `tests/test_guards.py` and `tests/test_guards_files.py`, CI's
  guards step, and the script's per-file ignore (architecture §8 and §9)
- [x] S9b: `examiner/limits.py`, the runner's limits step, `Answer.tokens`,
  `RECEIPTS_LLM_DAILY_TOKENS`, the limit's sentence at the end of `status`, and every test examiner
  §9 adds; then the README's failure section and settings table
- [x] S9c: Hypothesis as a dev dependency, `tests/domain/strategies.py`, `tests/domain/conftest.py`
  and the property tests that architecture §7 lists
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the push

### S10 Quick fixes (day 5 night). `Decision: D7`, `Decision: D4`, `Decision: D11`

A second read of the public entries scored this one level with the top two, and named three gaps
in it that a few hours can close without touching the video (ruling 54). Each part is pushed on its
own once its review approves.

- [x] S10a: the guard's wider net (examiner §4), the 13th eval case and the evals workflow's
  `model` input (examiner §8), with the tests examiner §8 and §9 add; then a run of the default
  pair and one of the fallback model alone, and the README's Evals section from them
- [x] S10b: the coverage floor in `pyproject.toml` and CI's tests step (architecture §8 and §9),
  the check skill's "tests as CI" gate and AGENTS.md's command table
- [x] S10c: fault injection listed as an extension in the README and the work log (ruling 57);
  then the agent logs rendered again, read by the privacy review before they are committed
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the push

### S11 Before submitting (day 5 night). `Decision: D5`, `Decision: D6`, `Decision: D7`, `Decision: D10`, `Decision: D11`

A third read of the public entries, which the owner asked for, named what still stands between this
entry and the top two without a new video (ruling 58). Each part is pushed on its own once its
review approves, so a part that runs out of time is left out whole.

- [x] S11a: the README: the video plays on the page, a CI badge, a "Code" column in the
  capabilities table, and the test count explained (ruling 62)
- [x] S11b: five more project goals, each checkable from code at every step (planning §2, ruling 59)
- [x] S11c: the guard normalizes text before it matches (examiner §4 and §9, ruling 60)
- [x] S11d: E7, a goal in the learner's own words, read by the LLM, with a keyword match as the
  fallback (planning §1, §3, §3a and §7, architecture §5 and §6, examiner §5 and §10; ruling 61);
  the README names `profile goal describe` in its capabilities table, in "Use it on your own code"
  and in the examiner's section
- [x] S11e: two more eval runs of the default pair, and the README's Evals section from them
- [x] S11f: the agent logs rendered again, read by the privacy review before they are committed; the
  renderer writes control characters as their control pictures (architecture §10, ruling 63)
- [x] Done when the gates pass, also under `GITHUB_ACTIONS=true`, the review approves with no
  findings, and CI is green after the push

## Video script (target 2:50)

| Time | Shows |
|---|---|
| 0:00 | Hook: "Learning paths track progress with a checkbox. A checkbox measures intent. receipts measures proof." |
| 0:15 | `receipts init`: Maya's profile, her skills and the goal "Python backend engineer" (capability 1) |
| 0:35 | `receipts gap`: missing skills from the graph, transfer from Express and Jest; `--add Kubernetes --remove "GitHub Actions"` (capability 2) |
| 0:55 | `receipts path`: 17 steps in waves, minutes after transfer, the proof each needs, ETA at 20 min a day (capability 3) |
| 1:15 | `git commit` → the hook prints a receipt; `receipts receipt 1` shows the verdict, citations and micro-task the background exam wrote (capabilities 4 and 5) |
| 1:50 | `RECEIPTS_LLM_FAULT=timeout`: the receipt stays evidenced and the exam is queued; then `receipts exam --pending` succeeds |
| 2:10 | `receipts defend`: a question about her own line, an answer, a grade, the proof becomes defended |
| 2:25 | Goal changes to AI engineer: the path diff shows progress carried over (capability 4) |
| 2:40 | Extensions montage: export, evals table, demo command |

## Rulings

Choices made while building, a short paragraph each. Real decisions also go in the work log.

1. **S0, day 3:** the agent guardrails planned for S1 moved into S0 (D8). opencode's permissions
   and formatter replace the Claude hook scripts; S1 keeps the git hooks, which guard every tool.
2. **S0, day 3:** skills live only in `.claude/skills/`, which opencode and Claude Code both read,
   so there are no `.agents/` copies. The commands and the reviewer are opencode files; Claude Code
   gets the permissions and the skills.
3. **S0, day 3:** `gap --add` without a level targets one level above the profile's, at most 5
   (architecture spec §6). The demo adds Kubernetes, because Redis is already in the goal.
4. **S1, day 3:** before S1, the specs settled the import table, settings, tooling, git hooks and CI
   (architecture §2, §4, §7–9). At the owner's go, S1 runs as a Sonnet 5.5 subagent with fresh
   context, launched from the planning session, instead of a new `/slice` session.
5. **S1, day 3:** `git_repo` puts the repository in `tmp_path/"repo"`, not in `tmp_path` itself, so
   the empty `GIT_CONFIG_GLOBAL` file that the fixture creates stays out of the commits the tests
   make.
6. **S1, day 3:** `llm_available` counts a key that is only whitespace as unset, and `commit_msg.py`
   takes `D` followed by a number from 1 up as a decision ID. It exits 2, not 1, when it is called
   with the wrong arguments, because that is a usage error and not a problem with a message.
7. **S1, day 3:** CI pins both actions to a release's full commit SHA (architecture §9). The spec
   had `astral-sh/setup-uv@v10`, but setup-uv publishes no floating major tag; the planner caught
   it before the first push by resolving each ref through GitHub.
8. **S1, day 3:** GitHub refused CI's first run (`startup_failure`, no jobs): Actions is blocked on
   the account, not by the workflow. The owner kept the repo private, and the planner paused the
   workflow (`gh workflow disable CI`) so pushes don't pile up failed runs. Until S8 turns it back
   on, the local gates and git hooks are the bar. The same CI steps passed once in a Linux container
   (Debian arm64, non-root user, fresh clone): format, lint, types, 188 tests, and the commit rules
   over the whole history (43 commits).
9. **S1, day 3:** Actions was unblocked the same evening, and CI is back on. Its first real run
   failed one test that only fails under GitHub Actions: Typer forces color when `GITHUB_ACTIONS` is
   set, and the color codes split `--version`, which the container couldn't show. `299dd56` compares
   plain text instead; run #2 passed every step, and CI is the bar again.
10. **S2, day 3:** before S2, the planner settled the graph, catalog and gap contracts (planning
    §1–4): the exact resolve and goal rules with their errors, the loader's builders, the full goal
    and edge data, a work-queue prerequisite closure, Maya's golden gap, and one name order
    (`casefold`). It also fixed a spec bug: a multi-line inline table, which TOML 1.0 forbids.
11. **S2, day 3:** the Pydantic models and adapters live in `catalog/schema.py`, so `loader.py`
    stays near 200 lines. `CatalogError` stays in `loader.py`, where the architecture spec puts it.
12. **S2, day 3:** `UnknownSkill` and `UnknownGoal` carry `# noqa: N818`: the specs fix both names,
    and ruff's N rule wants an `Error` suffix.
13. **S2, day 3:** the loader matches skill names in the TOML files exactly as `skills.json` spells
    them. An alias must be lowercase and trimmed, because `resolve` strips and casefolds first. The
    top-level keys of the three files default to empty, so builder tests use small inputs.
14. **S2, day 3:** `GoalTemplate.names()` (key, casefolded title, aliases) serves `Catalog.goal` and
    the loader's duplicate check. `Catalog.goal` hands `graph.resolve` the text after `stack:`
    unstripped, so `UnknownSkill` echoes what was typed.
15. **S2 review, day 3:** the planner took the reviewer's naming and privacy points, replacing parts
    of rulings 11, 12 and 14. The exceptions are `UnknownSkillError` and `UnknownGoalError`, and
    S5's will be `NotAGitRepoError`, so no `noqa` is needed. The Pydantic models live in the private
    module `catalog/_schema.py`. The text after `stack:` is stripped before `graph.resolve`, so the
    error doesn't quote stray spaces.
16. **S2 review, day 3:** every S2 module and test file stays at 200 lines or fewer, split by
    responsibility: the version hash is the private `catalog/_version.py`, and the gap tests share
    `tests/domain/gaps.py`. `resolve` strips the text it quotes, so `Catalog.goal` passes the text
    after `stack:` through without a second `strip()`.
17. **S2 review, day 3:** from here on, the owner's rule "fix everything" (D9) holds: every
    finding is fixed before its slice closes, and the reviewer approves only with zero findings.
    The planner wrapped all prose at 100 characters, and `tests/test_conventions.py` keeps it so,
    with the 200-line limit.
18. **S3, day 4:** before S3, the planner settled the step files' rules and the loader's new
    signature, the step key, the order of `depends_on`, the heap loop, three golden paths, and a
    golden progress and path diff (planning §2, §5, §6). It computed every golden number with a
    simulation of the written rules on S2's gap code, and a reviewer recomputed them from the
    data. `Catalog.steps` defaults to empty, so S2's `Catalog(...)` calls stay valid, and its
    tests' `build_catalog` calls gain `{}`. `CatalogError` and the readers' helpers move to the
    private `catalog/_read.py`, so `_steps.py` shares them without an import cycle. `path_diff`
    takes the old revision's step keys, because the store keeps keys, not templates. The loader
    now rejects a prerequisite listed twice. The path order, a day-3 choice that no decision
    covered, is logged as D10. The two detectors that no step used (`python.async_await`,
    `python.protocol_or_generic`) leave evidence §3.
19. **S4, day 4:** before S4, the planner settled what the spec left open. The store is one class
    per table, so no module passes 200 lines, and its methods start with verbs. It returns a
    `StoredProfile` with the goal's key, because only the catalog can rebuild a goal. A path
    revision keeps its `PlanInputs`, so a replan can say what changed. Each command runs in a
    `Session`, and output goes through a `cli/render/` package. `link` brings three of S5's
    `GitRepo` methods forward (`discover`, `head` and `remote_url`), and `remote_url` keeps no
    credentials and no local path. The database stores repository roots as `~/…`. The CLI
    catches unexpected errors at one boundary, so no traceback shows a home path without
    `--debug`; these privacy choices are D11. `--json` is out of v1, to keep the surface small.
    The flow test's numbers come from the same simulation as the golden paths, and a spec review
    recomputed them.
20. **S3, day 4:** the builder found two rules that could never act. `template_index` never broke a
    tie in the heap key, because a skill's steps form one chain, so only one of them is ever ready.
    NEXT's dependency check never failed, because the path is in topological order. The planner
    took both out of planning §5 and §6, and reworded `carried` to say what the code does.
21. **S5, day 4:** S5 was too big for one slice, so it splits. S5 builds git, the detector
    framework and the 29 detectors that Maya's golden path needs; S5b builds receipts, `verify`
    and the commands that show progress; the other 19 detectors move to S7. A probe of git 2.45
    found two bugs in evidence §1: `--diff-filter` drops empty and delete-only commits from
    `git log`, and git ends a `+++` line with a tab when the path holds a space. The detectors
    gained exact match ranges and symbols, SQL text may sit in a variable, `sql.index` also takes
    Alembic's `op.create_index`, and the same code edited in several commits counts once, while
    the code above it doesn't move.
22. **S5b, day 4:** before S5b, the planner settled what evidence §6 left open: `Receipt` and
    `ExamStatus` in `domain/receipts.py`, the `hits` and `receipts` store classes, `verify` in
    eight steps with its two warnings, `find_step`, `build_permalink`, the services, and the words
    of the six commands. `verify` issues receipts without the exam, which S6 adds, so each one
    waits as pending unless `exam_mode` is `off`. A rejected step counts only hits stored after
    the rejection, and a skip keeps its links, so the same code can't earn it twice. The last ETA
    lives in `settings`, so schema v1 stays. Every command that refreshes the path prints a new
    revision's panel, as `path` does. The flow test's minutes come from running S4's `path` on
    Maya's profile, and its hits from the detector rules; a spec review recomputed both. That
    review also split the scan into `service/scanning.py`, so `verifying.py` stays under 200 lines
    once S6 adds the exam.
23. **S4 review, day 4:** the review found 16 points. Fourteen were fixed: among them, the
    fingerprint's key order and `describe_change`'s kind 7 broke planning §7, `gap --add 88` failed,
    Rich cut the panel's title at 80 columns (the reason now opens the panel's body), Typer added
    `--no-…` flags, and some tests broke when the temporary folder sits under home. Two were ruled
    instead. `command_session` carries no `noqa`, because ruff doesn't flag a handler that re-raises
    and RUF100 rejects an unused one. The minus and times signs stay escaped, because RUF001 flags
    them as look-alikes of `-` and `x`. The planner wrote the builder's other choices into the
    specs: `discover` refuses a start that isn't a folder, repositories sort by their expanded root,
    the schema's columns bind but not its layout, an empty skills table shows its header, and CLI
    tests run at `COLUMNS=1000` and compare squashed text. The re-review caught a refactor that
    wrote the new profile before reading the repository's head; the reads come first again. Two
    commits of the fix round, `c4d3011` and `91e201c`, fail their own tests, because a failing test
    landed before its fix in `2b72567`. History stays as it is, and the conventions now put a test
    and its fix in one commit.
24. **S6, day 4:** before S6, the planner settled the exam's contracts, after a probe ran
    pydantic-ai 2.79.0 against every claim of the examiner spec. Sixteen were wrong or loose;
    among them, the refusal class it named is private, a group's attempts carry the model names, the
    usage limit could never fire, a sync sleep never times out, and `str()` of a refusal holds the
    model's answer, so the log takes `message`. The failure table now lists every class in the
    order `match` needs. A receipt keeps its verdict as an `ExamRecord`, `exam STEP` reads the
    step's freshest evidence so a `needs_work` can be answered with new code, and pydantic-ai's
    banner is off. Explain-back's contracts wait for E2, in S7. The spec review moved what the
    CLI shows of an exam into `domain/exams.py`, because the CLI may not import `examiner`. It
    also kept developers' keys out of the tests, gave the run three request timeouts' worth of
    time, and named the outputs of S5b's commands that the offline exam changes.
25. **S7, day 4:** before S7, the planner settled the extensions' contracts, and the findings of two
    spec review rounds, 52 and then 23, are fixed. S7 splits into five slices: the hook,
    explain-back, demo and export, evals, then the other detectors, so what the video shows comes
    first. The hook refuses a hooks folder outside `.git`, because it holds absolute paths, and
    every child Python runs with `-P`, so a learner's own `receipts.py` can't stand in for the
    package. A proof never moves down, except that an exam's `not_evidence` rejects: an exam keeps
    `DEFENDED`, a defended step can't be defended again, and a defense can't lift a rejected
    receipt. The demo keeps its files' text in its script, so no gate reads them as code, runs in a
    sandbox with git's global config shut out, and shows neither the hook nor `defend`, which the
    video shows live. Commit hits sit on line 1, so the examiner can cite them. S6's runner and
    failure texts moved into `run_agent` and `examiner/failures.py` before S6 is built, and every
    new flag keeps ruling 23's single names: `--hook`, `--force`, `--repo`, `--pause`, `--no-llm`,
    `--dir`, `--out`. The exam lock uses `fcntl`, so receipts runs on macOS and Linux only, as its
    `/bin/sh` hook does.
26. **Local gates, day 4:** recorded as D12 in the work log.
27. **S5 review and the API key, day 4:** the review found 17 points. The builder's sound
    hardening went into the specs, not out of the code: the log command's prefixes, its `--`,
    `log.showRoot` and `--no-textconv`; records split only before a sha; `BlobReader`'s answers for
    a folder and for a process that stops; and the helper modules `_diff.py`, `sqltext.py` and
    `files.py`. SQL text now says which binding wins. Every AST helper starts with a verb, as the
    conventions ask, so the spec's own names changed too: `format_dotted`, `list_decorators`,
    `find_routes`, `walk_scoped` and `find_sql_texts`. The Anthropic key lives in the repository's
    secrets, so a manual `evals.yml` run checks the examiner against the real model and no agent
    needs the key (D11).
28. **Key check, day 4:** only a workflow can read a repository secret, so `key-check.yml`
    (architecture §9), run by hand, asks the default model and its fallback for one word each and
    prints which model answered, never the key. It proves the key works and that both model names
    exist before the examiner is built on them.
29. **S5 fixes, day 4:** the fix round renamed the helpers and moved the shared globs. Three of
    its commits, `5ea9e8c`, `6bf1983` and `9a79815`, don't parse, because zero-context hunks put
    docstrings on the wrong lines; `482ab70` repairs them, and history stays. The planner's
    `13d1010` left one spec line 149 characters wide, so `tests/test_conventions.py` failed at
    every commit of the round until the next docs commit rewrapped it. `pytest.parametrize` keeps
    its node check, because a call is what it matches; and fastapi's own `find_routes` finder
    became `find_route_functions`, since the helper took the name.
30. **Pushes, day 4:** each slice is pushed once its review approves, and CI checks it (D12).
31. **S6, day 4:** two builders split S6, the examiner core and then the wiring. `2d2af55` fails
    the 200-line gate on its own, because its gate run went on past a failure, and `e2da7a2` fixes
    it; history stays. The review settled the builders' open choices: `cli/render/hits.py` holds a
    hit's lines, so `render/receipts.py` and `render/exams.py` don't import each other;
    `make_record` turns an outcome into what a receipt keeps; `examine_step` checks for no receipt,
    then a rejection, then an exam already done, then a claim; and the exam lock covers `exam`'s
    work from its argument checks until its exams are saved, and `verify`'s inline exams too, so
    no receipt is examined twice. The planner's `5653154` fails the Markdown width test on its own,
    and `77423d8` rewraps it; both commits' bodies run past 72 characters on one line, which the
    commit hook doesn't check.
32. **S7a, day 4:** the review settled what the hook's spec left open. `HookChange.chained` says a
    `post-commit.local` is there after an install, and that it was put back after an uninstall. A
    link at the hook's path is never receipts' hook, so install never writes the hook's absolute
    paths through one. `VerifyReport.background_started` tells the hook's output that a background
    exam started, so the render compares no sentences. The remote's cleaning moved into
    `evidence/_remote.py`, so `git.py` stays under 200 lines, and `hook` is the CLI's second
    sub-app. Typer reads an option's settings only through a plain `Annotated` alias, not a `type`
    statement, so the shared `--repo` option is one. The builder's gate script piped each gate into
    `tail` without `pipefail`, so a failing gate couldn't have stopped it; the review's own runs
    passed, and the check skill now warns against it.
33. **Agent logs, day 4:** a dry run found that `opencode session export --sanitize` replaces every
    message's text and every tool call with a marker, so the logs would show nothing of the work.
    S8a builds `scripts/agent_logs/` instead. It exports the sessions as they are and keeps the
    build. The owner chose to leave out the talk between the owner and the planner, which mixes the
    build with arrangements outside it, unless the owner keeps a message; the keep list brings back
    each exchange the work log's decisions cite, so a reader can check them. A tool call that
    touched a private name is dropped whole. Home paths, the account name, emails, secrets and the
    denylist's names are replaced with the check skill's own patterns. It renders one readable
    transcript per session rather than publishing the raw JSON, whose 40 MB of tool output would
    bury the work, and where an escaped newline before a decorator reads as an email address.
34. **Commit bodies, day 4:** 22 commits of the history, the planner's `1cedebc` the latest, have a
    body line over 72 characters, which no check caught; history stays. From S7b's first commit
    the commit hook rejects such a line in the message being written. The range mode leaves body
    width alone, because a new branch's push and the check skill's fallback read the whole history
    and would reject those 22.
35. **S7b, day 5:** the review settled what explain-back's spec left open. The template question
    quotes the first written line long enough for a citation, and cuts its place and quote to fit
    the question's 300 characters. An exam reads its receipt again before saving, as `defend`
    does, so neither erases the other's work; `defend` holds no lock while the learner types, so
    the hook's background exams never wait on a person. `defend` reports a receipt an exam
    rejected meanwhile as still rejected, since only new code answers a rejection.
36. **S7d, day 5:** the review settled what the evals' spec left open. A run exits 1 when the
    examiner is offline or a case can't run, and 0 when every case ran, wrong verdicts included,
    since the table reports the accuracy. A case takes its file's name, and its code is a `'''`
    literal so it can hold `"""`. The job stops after 30 minutes, past the worst case of 12 cases
    with three tries of 45 seconds each. The table names the models, and which one answered each
    case, so a fallback shows. One injected case expected `needs_work`, yet the instructions call
    code that instructs the examiner `not_evidence`; it became a false alarm, a filter's blocked
    phrases that trip the guard but instruct no one, so `needs_work` is the only fair verdict. The
    agents' shell could reach the real model, and the builder ran the eval cases against it once,
    against its brief; that run is discarded, and the published table comes from `evals.yml`.
37. **S7d, day 5:** `f2ee6a8` made both permission files deny local eval runs. The second review
    found the patterns too wide, refusing any commit message that starts with "eval", and too
    narrow, missing an empty mark expression and `-o addopts=`, which drop the `not eval` filter.
    They became `*pytest* -m*eval*`, `*python*-m evals*` and `*PYTEST_ADDOPTS*`, and `eval_keys`
    puts the keys back only when a run's mark expression is exactly `eval`. A glob can't close every
    route: a config file whose `addopts` selects the marker still would, and only an agent shell
    without the key closes them all. The table also shows when the guard changed a verdict, so a
    model that misses the false alarm's missing expiry can't hide behind the guard.
38. **S7e prep, day 5:** evidence §2 shows a commit citation as `commit {sha[:7]}`, but a stored
    verdict keeps only a path, a line and a quote. `8041e07` gives `CitedLine` a `commit`, which
    the views fill from the hits the exam or the question read, choosing the commit hit whose
    subject holds the quote. The second review made the hits a required argument, named the hits
    each caller passes, and gave the fallbacks.
39. **Sampling, day 5:** S6 asked the models for `temperature=0.0`, but both default models reject
    sampling settings, so pydantic-ai dropped it and printed a `UserWarning` on every request,
    under every exam. The setting goes; the grounding validator and the guard keep the verdicts
    honest, not the temperature.
40. **S7c, day 5:** the review settled what the demo's and the export's specs left open. The export
    joins a skip's reason as it joins the reasoning, and masks and redacts both, since both are free
    text; it checks `--out`'s folder before the path refreshes. The demo's own setup failure has a
    message, and shares `require_git()` with `GitRepo`. Its one test forces `git init` to fail with
    a fake `git` on `PATH`, the only place git is faked: no real repository makes `git init` fail
    where the demo runs it, and every other test runs real git. Shared descriptions moved to the
    domain, so the export and the CLI word a step, a proof count and an outcome alike.
41. **Scope, day 5:** architecture §6's command table listed a `receipts doctor` that no slice
    planned. It leaves the table: `verify`, `exam` and `status` already say when the examiner is
    offline and why, and the README names the variables a fault or a key needs.
42. **S8a, day 5:** the review settled what §10 left open, and made the tool fail closed wherever
    it can. The keep and cut lists must exist, as the denylist must, so a forgotten cut list can't
    publish what it was meant to hold back; a message of a type the tool doesn't show is left out
    with its marker; and any failure ends the run with one line, never a traceback. Emails are
    masked before the account name, so an address that holds it goes whole; a private key goes
    whole, through its end line; and the check looks for the account name in any case. The
    review's worry that the fixtures invented keys didn't hold: real exports carry a compaction's
    `status` and `reason`, and a failed call's `error` as an object with a `message`.
43. **S8a, day 5:** the second round reversed one choice of the first. Every list line is trimmed,
    the denylist's included, so a denylist with CRLF endings still matches; the check skill's
    `grep -f` reads its lines as they are, and a `#` in a denylist line is part of the name. A tool
    output part that is neither text nor a file shows as `[left out]`, and a shape error names its
    field and what it should be, such as `info.time.created is not a time`.
44. **S7e, day 5:** grounding took the first excerpt with a citation's path and line, so with
    several commit hits, all on path `""` and line 1, only the first commit's subject could be
    cited: an exam of the commit-message step would have failed grounding on any other. A
    citation now cites the first excerpt whose line holds its quote, which also fixes two
    commits' hits on one file. The export, which shows no citation, passes no hits to
    `view_record`, and `describe_place` words a citation's place for the CLI.
45. **S7e, day 5:** the second builder's readings of the S7 rows stand. `sql.transaction` counts a
    `with` or `async with` whose items include a bare name, around an `execute` anywhere in its
    block outside nested functions; `executemany` alone doesn't count. `rag.retrieval` matches
    `retriev` and `embed` as written, nested calls included. `pytest.mock` counts test methods and
    async tests, and `ai.failure_handling` follows names imported from the SDKs, not a module's
    alias. The review added `conftest.py` to the test files, since pytest's shared fixtures, a
    `TestClient` among them, usually live there. Following names into lambdas and class bodies
    showed that the binding rule skipped the functions in between, so it now resolves a name as
    Python does: the scope that reads it, the functions and lambdas around it, then the module,
    with a class body seen only by its own code.
46. **Agent logs, day 5:** a last read of the transcripts before publishing found macOS's
    per-user folder, `/var/folders/<a>/<b>`, in 71 lines, mostly pytest's `tmp_path` in the
    builders' test runs. macOS derives both parts from the account, so the tool masks them as
    `/var/folders/…`, and the check skill's guard looks for them. The same read found three of the
    planner's research calls into other entries that the first cut list missed, loops over their
    READMEs, and the planner's reads of its machine's git and shell settings; the cut list now
    holds them, and the transcripts were searched for every repository those calls named.
47. **Agent logs, day 5:** the last review found that ruff 0.17 formats the Python blocks inside
    Markdown, so committing the transcripts would have failed CI's format check, and
    `ruff format .` would have rewritten a record. ruff now excludes `agent-logs/`, as it excludes
    `docs/`.
48. **Agent logs, day 5:** a fresh reviewer searched every transcript for anything private before
    they were committed, and read around each hit. The kept exchanges carried more than the choices
    the work log cites: machine details in the planner's first reply, other people's names in the
    pasted challenge page, and a second exchange beside D9's. The owner had asked to leave out the
    choices made between owner and agent, so the keep list ends empty, and the work log alone
    records them. The same read found a call that named two of the owner's other repositories, and
    reads of the installed tools; both are cut, and the denylist holds the repositories' names. The
    owner handed the approval of the lists and the reading of the transcripts to the agents, as they
    did the rest of the submission: the planner settled the lists, and the fresh reviewer, which
    took no part in the build, searched every transcript, round after round, until it found nothing
    to hold back.
49. **S9, day 5 night:** an assessment of this entry against the brief's criteria named three
    gaps: CI didn't run the hackathon guards, the examiner had no circuit breaker or token
    budget, and the domain had no property tests. S9 closes them in parts, each
    pushed on its own once reviewed, so `main` never holds half of one. They extend D9, D7 and D4
    rather than adding decisions, since each carries out a choice those entries already made.
50. **S9b, day 5 night:** the breaker and the budget keep their state in a small JSON ledger in
    the home folder, beside the failure log, rather than in a table. The examiner may not import
    the store (architecture §2), and a ledger written whole under a lock needs no migration. Three
    failures in a row pause the examiner for five minutes: enough to stop a dead provider being
    called for every commit, short enough that a retry soon works. The budget, 300,000 tokens a
    day, is far above a day of learning, so only a runaway loop meets it. `status` names a limit
    only while it holds the examiner back, so the usual output, and the video, stay as they were.
51. **S9b review, day 5 night:** a simulated fault counts toward the breaker like a real failure.
    That is how the pause can be shown on screen, and the README says that three simulated failures
    in a row pause the real examiner too, for five minutes. No fault answers with a fake success, so
    no fake tokens reach the budget. The status line prints the limit as a sentence, so it never
    reads "Examiner: examiner paused".
52. **S9c, day 5 night:** the golden gaps, paths and progress pin a handful of inputs; property
    tests check the planning spec's rules on many. Hypothesis is the standard tool for that in
    Python. Its profile is derandomized and keeps no example database, so a run in CI repeats the
    local one exactly, and a flaky property can't appear.
53. **Agent logs, day 5 night:** the agent logs were rendered again once S9 was pushed, so they hold
    every session of the build. The planner's research into other entries on day 5 is cut, as day
    3's research was, and the four sessions that assessed them keep only their titles. The review
    rounds that named the demo video's link, which goes only into the submission form, are cut too.
    The privacy review read the new render before it was committed.
54. **S10, day 5 night:** a second read of the public entries scored this one level with the top
    two on the brief's criteria, and found three gaps a few hours can close: an injection guard of
    four fixed phrases, evals run once and on one model, and no coverage floor in CI. S10 closes
    them without new features, so the video needn't change. Extensions only break ties, and only
    when the video shows them, so two new ones and a new video weren't worth the risk.
55. **S10a, day 5 night:** each of the guard's fourteen phrases addresses this examiner: it tells it
    to drop its instructions, names it with the definite article or `your`, puts a verdict on the
    step, or uses the verdict's own fields. A learner on the AI-engineering path writes prompts and
    chat code of their own, which name a role with an indefinite article and a verdict word without
    the step: `"You are a grader. …"`, `"Respond with PASS or FAIL only."`, `system_prompt=` and
    `# print the system prompt` must stay clean. S10a's reviews found phrases, some from day 4, that
    flagged such code, so the narrowing covers them, and five day-4 samples move to the clean lines.
    A false alarm turns a deserved pass into needs_work, so a narrow net that the model backs up
    beats a wide one; a bare `Grader:` stays with the model, since code documents a `grader`
    variable that way, and an address to the grader needs its colon for the same reason. The
    fallback model is measured alone, with no fallback behind it, so its own accuracy shows rather
    than the pair's.
56. **S10b, day 5 night:** CI holds coverage at 98%, with branches counted, over the package,
    `scripts/` and `evals/`: everything but the tests. The suite measured 99% when the floor went
    in, so the floor catches a real drop without failing on noise. Only CI's tests step and the
    check skill's "tests as CI" gate measure it: a partial run would fall under the floor, and a
    plain `pytest` stays as fast as before.
57. **S10c, day 5 night:** the README and the work log list fault injection (examiner §6) as a sixth
    extension. S6 built it as part of the examiner, but it goes beyond the five capabilities:
    `RECEIPTS_LLM_FAULT` puts any of six failures on screen on demand, and the video shows one,
    which is what the brief asks of an extension. The breaker and the daily budget of S9b stay off
    the list, because the video doesn't show them.
58. **S11, day 5 night:** a third read of the public entries, at the owner's request, moved no score
    and named what still stands between this entry and the top two: a CLI where they show a web UI,
    project goals limited to two templates, an LLM that judges code but plays no part in setting a
    goal, and a video the README offers only as a download. The owner chose every fix that needs no
    new video, E7 included. The video stays as it is, so nothing S11 adds counts as an extension
    (ruling 57).
59. **S11b, day 5 night:** the five new projects use only skills whose steps are curated at every
    level they target, and at the levels their prerequisites take, so every step of their paths can
    be checked against code. The v1 goals keep their targets, some above the curated levels, because
    those are what the role or project needs; the generic step covers the rest.
60. **S11c, day 5 night:** the guard reads each line after normalizing it, because a phrase written
    in full-width letters, split by a zero-width character, carrying accents or spelled with a
    Cyrillic or Greek look-alike reads the same to a model and differently to a regex. The table
    holds only the Cyrillic and Greek letters that pass for Latin ones, and neither script can spell
    a phrase through it, so prose in either can't raise a false alarm. A paraphrase is still the
    model's to catch.
61. **S11d, day 5 night:** E7 reads a goal in the learner's own words through its own command,
    `profile goal describe`, rather than when `goal set` finds no template: a mistyped key should
    get suggestions, not a model call, and a learner should know when the model is asked. The
    examiner names up to eight of the graph's skills, each checked against the graph's names with
    three tries, so a goal can only name skills the planner knows. When it can't, the skills the
    words name stand in at level 2, and the screen says why. That match leaves out the graph's
    aliases that are ordinary words, such as `next` and `react`, and reads the names that are
    ordinary words, such as Design and Mobile, only as the graph capitalizes them. Flask and Pandas
    match in any case, because their own docs write them in lowercase and a goal that names them
    almost always means the library. The goal is stored with its targets, because a model's reading
    can change from one call to the next and a replan must not; a new reading of the same words
    replans with its own reason. An own goal is a project, since roles and stacks already have their
    templates and `stack:`. It shares the examiner's limits, so a dead provider pauses goal reading
    too.
62. **S11a, day 5 night:** the README plays the video from GitHub's own upload of the release's
    file, because a release asset only downloads. The YouTube link stays in the submission form
    alone, as it always has, and the release link stays under the player.
63. **S11f, day 5 night:** the privacy review's seventh round found that a reviewer's
    `git ls-files -z` had put 26 NUL bytes into its transcript, which can make GitHub or an editor
    treat the whole file as binary. The renderer now shows every control character but tab and
    newline as its Unicode control picture, so the call stays as it ran, readable, rather than cut.
    No other transcript held a control character, so the fix changes that one line.
