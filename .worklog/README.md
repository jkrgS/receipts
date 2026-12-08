# Work log

The decisions that shaped receipts, and why. Each `Dn` is logged with or before the first commit
that carries it out, and each such commit ends with a `Decision: Dn` trailer. To check the links:
`git log --grep="Decision: D4" --oneline` and `git log --oneline -- .worklog/README.md`.

## About your build

| | |
|---|---|
| Stack you built in | Python 3.13 |
| Interface (API, CLI, UI, other) | CLI (Typer + Rich), run inside the learner's repo, plus a git post-commit hook |
| Coding agent(s) and model(s) | opencode: Claude Opus 5.5 for the PRD, specs, plan and reviews; Claude Sonnet 5.5 for every implementation slice; Claude Haiku 5.5 for one-line fixes |
| LLM used in the agent feature | Claude Sonnet 5.5, falling back to Claude Haiku 5.5, through pydantic-ai |
| Extensions built, if any | Post-commit hook (E1), explain-back with `receipts defend` (E2), sandbox demo (E3), examiner evals (E4), proof portfolio export (E5), faults on demand with `RECEIPTS_LLM_FAULT` |

## Decisions

### D1. Prove progress with committed code, not checkboxes

- **When:** day 3 · **Area:** product
- **Context:** Every learning path ticks steps off by hand. That records intent, not ability, and
  with coding agents "I built it" no longer means "I learned it".
- **Options considered:** checkbox progress with an LLM quiz per step; self-assessment surveys;
  evidence from the learner's own commits, checked by detectors and an LLM examiner.
- **Choice:** evidence from commits ("receipts").
- **Why:** learners already commit, so the proof costs them nothing, and a receipt links to real
  code a reviewer can open. None of the 20 public rival entries checked does this. Trade-off:
  detectors only cover code skills, so the other skills use a written note as their artifact.
- **Agent's role:** I asked for three options that stand out from the crowd. The agent read the
  starter kit and checked 20 rival READMEs, proposed three concepts and recommended one. I chose it.
- **Commits:** `caa5264`, `7536431`, `bfe3f76`, `ddb27c7`, `8b7808f`, `12798fd`, `9b704f0`, `73ace99`, `4801a2d`, `2af4652`, `f6c5139`, `99365a9`, `b60a10e`, `9e9682a`, `1b0f4f9`, `65b2250`, `a5d827a`, `00f9ada`, `13d1010`, `d6545a9`, `02b65f4`, `cd2ffcb`, `55706f3`, `5ea9e8c`, `6bf1983`, `9a79815`, `482ab70`, `03cafff`, `f06efd0`, `f7c3299`, `9ca1a12`, `8f827da`, `1184a15`, `56e7b51`, `ede90fa`, `cbf8504`, `f1c6014`, `bcb4458`, `365ef13`, `693ca5e`, `2491de2`, `4310bab`, `e1c31f1`, `2627571`, `b290fd7`, `8041e07`, `ff97402`, `5f27404`, `8a09ce8`, `6b915c0`, `546ed65`, `52e3cd3`, `5a4d09e`, `46fc1b7`, `29f936b`, `ea5bcfe`, `4045bfc`, `43180be`, `bed869c`, `a404797`, `db62ba7`, `2d81a3e`, `251a71f`, `bc083e5`, `6dad0d1`, `5f6ec98`, `8da4ea1`, `a3e7002`, `126f289`, `cc90a55`, `d69786b`, `a7fb207`, `293908b`, `794edc8`, `cd43600`, `ce2f4ee`, `8b4e03e`, `0256fd2`
- **Looking back:** Held up: 48 detectors cover every curated step; notes cover the other skills.

### D2. Track proof as a ladder, not a done flag

- **When:** day 3 · **Area:** domain
- **Context:** once progress comes from evidence, "done" has degrees. A detector match is weaker
  than code a reviewer has checked, and that is weaker than the learner explaining it.
- **Options considered:** a done flag; a numeric confidence score; named proof levels.
- **Choice:** claimed < evidenced < examined < defended, plus rejected. A step counts as done from
  claimed upwards, and the ladder shows how strong the proof is.
- **Why:** named levels are easy to explain on screen and map to who decided (learner, detector,
  LLM). A score would hide the reason. The LLM can raise a receipt or void it but never create one,
  so the core stays deterministic and works offline.
- **Agent's role:** proposed by the agent while writing the PRD, which I asked to be detailed.
- **Commits:** `caa5264`, `795b321`, `921ba44`, `287ed1a`, `cbbce10`, `97bc27f`, `a2f3d20`, `bfe3f76`, `ddb27c7`, `658c489`, `65b2250`, `39d46e1`, `a71756e`, `5cd78d5`, `13cab54`, `e6382df`, `2b48cef`, `9862d08`, `61378cb`, `e1c31f1`, `2627571`, `44b53da`, `b290fd7`, `5d5ecea`, `f406b41`, `aea7278`, `faec30a`, `0f19d63`, `80fc448`, `499609a`, `c7d9439`, `5dc9db8`, `98687e8`, `3b9b3ea`, `deb0e49`, `4ccab63`, `9c598e8`, `a832638`, `e46e8bb`, `3386fcc`, `b298d0b`, `281153e`, `7dbd693`
- **Looking back:** It paid off: exam and defend each raise one rung, and a race can't lower one.

### D3. A CLI that runs in the learner's repo, plus a post-commit hook

- **When:** day 3 · **Area:** interface
- **Context:** the evidence lives in the learner's git repo, so the tool has to read it there.
- **Options considered:** a web UI (FastAPI + Jinja2 + HTMX); CLI + JSON API; CLI + git hook.
- **Choice:** a Typer + Rich CLI and a post-commit hook that issues receipts as you commit.
- **Why:** a receipt appearing the moment you commit is the strongest demo moment. Typer + Rich is
  idiomatic Python and the smallest surface to keep clean. Trade-off: less visual than a web UI;
  Rich tables and panels carry the video.
- **Agent's role:** the agent laid out the three options with their costs; I chose this one.
- **Commits:** `795b321`, `0470323`, `3ed3b6e`, `d135b3b`, `dae85fa`, `3d0bace`, `f1a3275`, `97ebf7b`, `fa47ec3`, `7ddd24f`, `b2244dd`, `8f41a49`, `d3d7457`, `c6a85e1`, `725cd49`, `41fda3f`, `856e6d6`, `01d246f`, `c4d3011`, `91e201c`, `2b72567`, `50e9697`, `ddb27c7`, `9227b32`, `00f4f92`, `5ca002b`, `a12503a`, `39d46e1`, `f24a1de`, `2ce498f`, `ad92d6c`, `59e565b`, `3270c04`, `1630478`, `dc465d6`, `2d2af55`, `579873a`, `e0da829`, `76384e3`, `cb84441`, `9fc5f06`, `2574788`, `99c1dfa`, `9fc5543`, `0c75d88`, `c8a29b0`, `cd5a8a9`, `1e6853a`, `88ab0a5`, `67477fd`, `9dd27fe`, `481b774`, `dc5ec75`, `afb94dd`, `2a3b092`, `a15f7d6`, `545d7b8`, `38145ed`, `21b31c4`, `95169d6`, `b033cd1`, `2551813`, `f62c4b4`, `c7d9439`, `3b9b3ea`, `9c598e8`, `a832638`, `dee0a10`, `fae6c70`, `6e54fbd`, `e411912`, `fe60150`, `59e4ec6`, `a4f3442`, `f6db2c1`, `856a330`, `3f3d991`, `47b1e94`, `cbf4bfb`, `9f0d827`, `ee1fe2c`, `5de1070`, `6c0d8b9`, `540396e`, `ea4d4c5`, `dd413d4`, `b911b4f`, `c636096`, `45b1799`, `7d0247e`, `546ed65`, `6dad0d1`, `8da4ea1`
- **Looking back:** Right call; the hook took most care: chaining, links, never failing a commit.

### D4. Python 3.13 with uv, ruff, mypy --strict and pytest; standard library first

- **When:** day 3 · **Area:** tooling
- **Context:** judges score how idiomatic the Python is, and I come from TypeScript.
- **Options considered:** Poetry with black, flake8 and pyright; plain pip and venv; uv with ruff
  and mypy in strict mode.
- **Choice:** uv (project, lock, scripts), ruff (format and lint), mypy `--strict`, pytest. The
  standard library covers ordering (`graphlib`), parsing (`ast`, `tomllib`) and storage (`sqlite3`).
  From day 5, Hypothesis checks the planning rules as properties; CI holds coverage at 98%.
- **Why:** current Python defaults in one fast toolchain. Strict typing catches agent mistakes
  early, the way `tsc` does for me. Fewer dependencies, less to justify.
- **Agent's role:** proposed by the agent; I accepted it as part of the spec.
- **Commits:** `795b321`, `259c7ee`, `01e5275`, `02a0a3d`, `e2addc5`, `e2a8568`, `42af864`, `69cb515`, `e7d73f7`, `aed1595`, `6946210`, `2a09461`, `c78a2df`, `046d668`, `24a37c6`, `994a40f`, `b3da3dd`, `614812a`, `4b023cc`, `a949289`, `f1a1066`, `b287545`, `299dd56`, `232c05d`, `4abc78a`, `fe86ee2`, `0696670`, `43ed205`, `52b44ea`, `e319fff`, `643d901`, `6329632`, `5724b77`, `dfe26aa`, `a617d16`, `5360aaf`, `1c57f5a`, `e93f363`, `b3c86a2`, `55fa5c4`, `e9e01bf`, `3525d9d`, `e03dd5f`, `cbdac1a`, `896f8d0`, `67c57f4`, `b832a6c`, `38b605a`, `23683ba`
- **Looking back:** mypy --strict caught agent slips early, as tsc does; uv made setup one command.

### D5. Keep skills.json unchanged and curate an overlay

- **When:** day 3 · **Area:** data
- **Context:** the graph's parent links mean two things. Some are "learn this first" (Python →
  FastAPI) and some are only "filed under" (DevOps → Kubernetes). The graph also has no goals, no
  levels and no prerequisites across branches (Next.js needs React).
- **Options considered:** edit skills.json; let the LLM infer prerequisites at runtime; a curated
  TOML overlay beside an unchanged copy.
- **Choice:** the overlay: which parent links are prerequisites, eight extra edges, goal templates,
  transfer pairs and step templates. A test keeps skills.json byte-identical.
- **Why:** the graph stays the source of truth, as the brief asks. The overlay is reviewable data,
  deterministic and testable; planning needs no LLM. Trade-off: only 16 skills get curated steps.
- **Agent's role:** the agent found the two meanings of the parent links while reading the graph
  and proposed the overlay.
- **Commits:** `795b321`, `1678d65`, `253a1db`, `9464190`, `9f50b51`, `7cf7bbb`, `3d59b78`, `09988d7`, `cb7cbfc`, `6daeda4`, `14f2560`, `a22a0bc`, `75f77d9`, `75c3b03`, `7209292`, `d6994da`, `efb2b13`, `cb9e366`, `9882877`, `dea9097`, `739aab0`, `46fbfdb`, `cb796cf`, `08a38cb`, `dbb39e4`, `9aa3282`, `0d9cf9e`, `faded47`, `8f54bd6`, `c4c445a`, `759cbe7`, `52f0174`, `b7f3fcb`, `921ba44`, `93fe0cf`, `ff0159f`, `edfb0de`, `1585780`, `8ceafb0`, `df85233`, `73bd473`, `9a9dc4e`, `c4e9357`, `d5f4755`, `6eef380`, `ea9bd06`, `9dc1bdc`, `33791ad`, `33e46bd`, `9750f18`, `1c858ac`, `3a4bdad`, `e61fee6`, `f53050c`, `5c125a3`, `6a4cf64`, `7dd9ebb`, `0a9d542`, `d309f3a`
- **Looking back:** Right call: skills.json never changed; 12 goal templates, and E7 for the rest.

### D6. SQLite through the standard library

- **When:** day 3 · **Area:** data
- **Context:** profiles, paths, hits and receipts must survive between runs on one machine.
- **Options considered:** SQLAlchemy or SQLModel with Alembic; JSON files; stdlib `sqlite3` with
  `PRAGMA user_version` migrations.
- **Choice:** stdlib `sqlite3`, a typed `Store` class, and migrations as ordered SQL scripts.
- **Why:** a local single-user tool with nine tables doesn't need an ORM. It adds no dependency and
  gives transactions and constraints for free. Trade-off: hand-written SQL and row mapping.
- **Agent's role:** proposed by the agent in the architecture spec.
- **Commits:** `795b321`, `0470323`, `934efb0`, `7e461f5`, `8f938b0`, `771dafe`, `4979e2c`, `94eeefc`, `ddb27c7`, `d49d221`, `0b1731c`, `ddf2af7`, `5cca8fc`, `f53050c`
- **Looking back:** Enough: nine tables, no ORM, and the migrations never got in the way.

### D7. pydantic-ai with typed, grounded output; the LLM is optional

- **When:** day 3 · **Area:** agent feature
- **Context:** the examiner's verdicts must be trustworthy, and it must fail safely; judges score
  what happens when an LLM call fails.
- **Options considered:** the raw Anthropic SDK with hand-parsed JSON; LangChain; pydantic-ai.
- **Choice:** pydantic-ai agents with Pydantic output models. An output validator rejects citations
  that aren't in the evidence. Sonnet 5.5 falls back to Haiku 5.5 with request and run timeouts.
  Any failure leaves the receipt evidenced and queues the exam; `exam STEP` reads the newest code.
  From day 5, 3 failed calls in a row pause the examiner for 5 min; a daily token budget caps it.
- **Why:** typed outputs and validators are idiomatic Python and testable with `FunctionModel`.
  Grounding stops invented praise. Trade-off: one more dependency, pinned.
- **Agent's role:** the agent read the current pydantic-ai docs (fallback, timeouts, testing) first.
- **Commits:** `795b321`, `7536431`, `658c489`, `39d46e1`, `13d1010`, `496df98`, `3468e34`, `60ea669`, `bd17b53`, `a172c8b`, `896bbb7`, `7035720`, `695d07b`, `533360e`, `5d5ecea`, `dc465d6`, `2d2af55`, `e2da7a2`, `9c94545`, `d3b1645`, `dbd736d`, `579873a`, `e0da829`, `29257be`, `76384e3`, `abfcf97`, `a5bfb29`, `15bb647`, `09cc1c6`, `9dc3483`, `cdee25d`, `cb84441`, `51d11e8`, `9d5aa7b`, `ff31d6c`, `5653154`, `77423d8`, `ea37326`, `1cedebc`, `f406b41`, `6b8ce9c`, `5c41359`, `c89e4e4`, `fcf1ee5`, `aea7278`, `faec30a`, `0f19d63`, `80fc448`, `499609a`, `c7d9439`, `5dc9db8`, `98687e8`, `3b9b3ea`, `deb0e49`, `4ccab63`, `9c598e8`, `a832638`, `23586d1`, `ce30547`, `e46e8bb`, `047c0f9`, `d6dd6ab`, `3386fcc`, `b298d0b`, `281153e`, `7dbd693`, `af23a84`, `d99b680`, `abb6ff8`, `12c691e`, `1eac983`, `54d1836`, `27d11a1`, `8041e07`, `ac2397c`, `b365c17`, `bcc088b`, `abb0b88`, `04b1c52`, `8ab311b`, `969c042`, `2426ce6`, `ffeb390`, `9f85949`, `ff97402`, `dd7ef24`, `78bba97`, `92b9645`, `83f30f4`, `363187f`, `e69fb71`, `22d504a`, `67cf0c2`, `31d909e`, `6b915c0`, `52e3cd3`, `5a4d09e`, `6dad0d1`, `5f6ec98`, `8da4ea1`, `17669d7`, `2b2af0a`, `32ca4d0`, `1d1d97a`, `a6b48e4`, `790a27d`, `84884cc`, `0a54744`, `b697c99`, `5bf22c5`, `1f85480`, `618b2de`, `4ae1ed2`, `6faeaf2`, `c4f89f1`, `9940ab3`, `62dc10d`, `976ee10`, `1aa890e`, `b23220d`, `5ca954c`, `83cd5dd`, `2a11ab5`, `9750f18`, `57940be`, `1c858ac`, `8b0b25d`, `b493cc2`, `5c125a3`, `0a9d542`, `a4c4c7f`, `d309f3a`
- **Looking back:** Paid off: 13 of 13 evals in each of 3 runs; Haiku alone also scored 13.

### D8. Specs first, then a fresh Sonnet session per slice, guarded by tools

- **When:** day 3 · **Area:** agent setup
- **Context:** 2.5 days in a stack I don't use at work, and rules that disqualify an entry: another
  stack, rewritten history, secrets in the repo.
- **Options considered:** one long session that plans and codes; one model for everything; specs
  from the strongest model, then each slice built by a cheaper model in a fresh session.
- **Choice:** the last. Opus 5.5 writes the specs; `/slice N` builds on Sonnet 5.5; `/review` runs a
  read-only Opus reviewer. Permissions and git hooks block history rewrites and check trailers.
- **Why:** a fresh session reads the spec instead of a long, drifting history, and costs less.
  Rules that tools enforce don't depend on memory. Trade-off: specs must be exact; day 3 went there.
- **Agent's role:** the model split is my standing rule. The agent designed the slices, commands and
  guardrails after checking the opencode docs, and caught five spec gaps before handing over.
- **Commits:** `a243fd2`, `b700ec1`, `259c7ee`, `9c7dad0`, `61f546c`, `321ad89`, `e7d73f7`, `4b023cc`, `eb269c0`, `4c932d1`, `d25f641`, `5831382`, `2470d85`, `5c991a0`, `7f4623f`, `e577443`, `19bbb6f`, `a90dbac`, `f69966d`, `b287545`, `7b4dd24`, `33be6ad`, `d210169`, `d087783`, `1b3fe36`, `f26461c`, `1413504`, `56a929e`, `8be50c4`, `59be0e0`, `02d21b0`, `f2ee6a8`, `77f56b6`, `be019b3`
- **Looking back:** It scaled: specs kept builders on track, and reviews found what specs left open.

### D9. Fix every finding before a slice closes, and let tools enforce it

- **When:** day 3 · **Area:** agent setup
- **Context:** reviews kept finding small things, and some were waved through as nits or as
  "about 200 lines". Judges score how idiomatic the Python is.
- **Options considered:** fix blockers and majors and list the rest; fix every finding first.
- **Choice:** fix everything, nits included. The reviewer approves only with zero findings and
  every gate run, and `tests/test_conventions.py` checks Markdown width and the 200-line limit.
  From day 5, CI runs the hackathon guards on every push too.
- **Why:** small misses compound over eight slices and cost little while fresh. Trade-off: more
  review rounds per slice.
- **Agent's role:** the agent had let some minors through; I overruled it ("fix everything,
  always"). It wrote the rule into `AGENTS.md`, the reviewer, `/check` and a test.
- **Commits:** `7b4dd24`, `faded47`, `b2e4c7b`, `8f54bd6`, `6ca4e21`, `092a777`, `5d607bf`, `7449b75`, `a12503a`, `9883a33`, `8f827da`, `0375927`, `3466443`, `2551813`, `421c8ab`, `9d5bd8b`, `c06ef67`, `da6c11f`, `d5a763d`, `6eb0871`, `f6ac258`, `c67e9cb`
- **Looking back:** Costly but right: three to five review rounds a slice, and clean code each time.

### D10. Order the path core first, in waves, and replan by fingerprint

- **When:** day 3 · **Area:** domain
- **Context:** the gap says what to learn, not in which order, and receipts must survive a change
  of goal or skills.
- **Options considered:** one skill at a time; a plain topological sort; an LLM-ordered path; waves.
- **Choice:** a topological sort feeding a heap keyed by wave, so core skills start first and
  supporting skills a wave later. Steps are keyed `slug:level:template`; changed inputs replan.
- **Why:** early wins across the goal's core instead of one long grind. A tie-free key makes the
  order reproducible, so golden paths pin it. Trade-off: a fixed heuristic, no learner choice.
- **Agent's role:** proposed by the agent in the planning spec; I accepted it. Before S3 it checked
  every golden number with a simulation of the written rules.
- **Commits:** `921ba44`, `80661fb`, `8f1712c`, `cbbce10`, `0470323`, `97bc27f`, `60ae2ae`, `e9de9a8`, `4979e2c`, `f1a3275`, `b2244dd`, `8f41a49`, `ae915cb`, `c236ba2`, `54b5eaf`, `e61fee6`
- **Looking back:** Held: golden paths pinned the order, and every replan kept the progress made.

### D11. Keep home paths and tokens off every screen, table and log

- **When:** day 4 · **Area:** privacy
- **Context:** the video and session logs go public; a home path names me and a token grants access.
- **Options considered:** crop them by hand; mask them on screen only; keep them out at every edge.
- **Choice:** the last. Paths show and store as `~/…`, remotes keep no credentials or local paths,
  and an unexpected error prints a message and a hint, with the traceback only under `--debug`.
- **Why:** the rules forbid personal data, and a path in a public video can't be taken back.
  Trade-off: a second blind `except`, at the CLI's boundary.
- **Agent's role:** the spec review found three leaks; the agent chose to close them at the edges.
- **Commits:** `0470323`, `02d21b0`, `bfe3f76`, `833717c`, `771dafe`, `d135b3b`, `3d0bace`, `fa47ec3`, `7ddd24f`, `dc6cca9`, `73ace99`, `39d46e1`, `13d1010`, `496df98`, `9ca1a12`, `3468e34`, `60ea669`, `9fc5f06`, `2574788`, `c8a29b0`, `4e0f753`, `67477fd`, `6ae1cf9`, `a15f7d6`, `80fc448`, `c7d9439`, `1eac983`, `ff67c87`, `f2ee6a8`, `77f56b6`, `be019b3`, `dee0a10`, `fae6c70`, `6e54fbd`, `fe60150`, `59e4ec6`, `a4f3442`, `f6db2c1`, `cbf4bfb`, `730d393`, `a4fb17d`, `2da2fd0`, `5ec9e86`, `c4fbb87`, `0bbe0f0`, `2dc4211`, `1e197b1`, `35d9802`, `01bfe67`, `55abb93`, `db4bb70`, `770ad16`, `2bffbb6`, `2adb4ff`, `6e60fc2`, `356983f`, `b4bb168`, `c0642b9`, `10b4d7d`, `654b769`, `e3b61ea`, `6771fbb`, `b76881b`, `d1d3a80`, `e876d04`, `ce0db81`, `e81f434`, `b18c82a`, `11cf3da`, `5f27404`, `6dfd2dc`, `cc59f6f`, `eab98d0`, `dc8cfb7`, `31458bd`, `55523fe`, `de458a7`, `6924309`, `8a1f96a`, `2266fff`, `78b5441`, `3b35d17`, `83ed0f3`, `d383319`, `d8458e4`, `64879cd`, `1012d63`, `efd0edf`, `d3c6863`
- **Looking back:** Held: no home path or token reached a screen, and the logs tool fails closed.

### D12. Let the local gates stand in for CI between pushes

- **When:** day 4 · **Area:** process
- **Context:** pushes go out in batches, and a slice shouldn't wait for CI after every one.
- **Options considered:** wait for CI after each slice; start the next slice on the local gates.
- **Choice:** a slice starts once its review approves and the local gates pass; CI checks each push.
- **Why:** the local gates run CI's own commands, and the git hooks guard every commit. Trade-off: a
  failure that only CI sees shows up one push later.
- **Agent's role:** the planner proposed it; the owner approved.
- **Commits:** `39d46e1`, `1184a15`, `a95d98c`, `37b19de`
- **Looking back:** Held: every push after it was green on CI, as the local gates had said.

## Anything else

The smaller choices are the rulings in the
[build plan](../docs/plans/2026-12-06-receipts-build.md), slice by slice.
