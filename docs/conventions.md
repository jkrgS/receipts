# Conventions

## Git

- **One branch, `main`.** Commits stay small, and pushes follow each slice once the owner approves.
- **History is never rewritten.** That means no rebase, squash, amend, force-push, `filter-branch`
  or `filter-repo`. This is a hackathon rule: judges trace decisions through the history.
  `.githooks/pre-push` rejects non-fast-forward pushes, and the agent permissions
  (`opencode.jsonc`, `.claude/settings.json`) deny the commands themselves.
- **Conventional commits:** `type(scope): description`, imperative, with the scope optional. The
  whole first line is at most 72 characters, and a body follows a blank line, wrapped at 72
  characters too.
  - Types: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`, `ci`, `build`, `perf`.
  - Scopes: `cli`, `service`, `domain`, `catalog`, `evidence`, `examiner`, `store`, `data`, `agent`,
    `ci`, `deps`, `docs`, `specs`, `plan`, `worklog`, `settings`, `githooks`.
- **Decision trailers.** A commit that carries out a decision ends with one `Decision: Dn` line per
  decision. `Dn` must already exist in `.worklog/README.md` in that same commit: log it first or
  together, never after. `.githooks/commit-msg` checks this.
- **No AI attribution (no "Generated with …" line) and no `Co-authored-by` trailers.** How agents
  were used is recorded in the work log's "Agent's role" field.
- **Identity.** This repo commits with the GitHub noreply address, set in the local git config.
- **Hooks.** After cloning, run `git config core.hooksPath .githooks` once.

## Work log entry

The `decision` skill writes this block into `.worklog/README.md` for each decision. Keep it to
about 12 lines: the whole log must stay under 200 lines.

```markdown
### Dn. Imperative title

- **When:** day N · **Area:** …
- **Context:** the problem, in one or two sentences.
- **Options considered:** at least two.
- **Choice:** what we went with.
- **Why:** the reasons and the trade-off accepted.
- **Agent's role:** what the agent did; where the owner steered or overruled it.
- **Commits:** filled in after pushing.
- **Looking back:** filled in on day 5.
```

## Code style

- Ruff does the formatting (line length 100) and the lint rule set in `pyproject.toml`.
- mypy runs in strict mode. A `# type: ignore[code]` always carries a reason.
- Naming: modules and functions in `snake_case`, functions start with a verb, types in
  `PascalCase`, constants in `UPPER_CASE`.
- Docstrings are one line on public functions and classes, and say what they do, not how. Comments
  only explain a non-obvious why.
- Prefer a frozen dataclass over a dict, an enum over string flags, and early returns over nesting.
- Keep modules to one responsibility and 200 lines at most, tests included. Split before growing.

## Markdown

- Prose wraps at 100 characters, as the code does. Table rows (lines that start with `|`), `#`
  headings, fenced code blocks and frontmatter are exempt, because they can't always break without
  changing what they say. So are the work log's "Commits" lines: they list hashes, and its 200-line
  cap counts every line. The starter kit's files under `docs/challenge/` keep their text as it came,
  and the session transcripts under `agent-logs/` are records, not prose: this rule skips them, and
  ruff's formatter, which also formats Python blocks in Markdown, leaves them alone.
- Headings start with `#` and code goes in fenced blocks: no underlined headings and no indented
  code blocks, so `tests/test_conventions.py` can tell them from prose.
- A long expression goes in a fenced code block rather than an overflowing inline code span.

## Tests

- `tests/` mirrors `src/receipts/`, and `tests/githooks/` mirrors `scripts/githooks/`. Checks that
  span the whole repository, such as `tests/test_architecture.py` and `tests/test_conventions.py`,
  sit at the top of `tests/`. Name files `test_<unit>.py`, or `test_<unit>_<aspect>.py` when
  a unit's tests outgrow one file. Put tables of cases in `pytest.mark.parametrize`. Shared
  fixtures live in `tests/conftest.py`; shared helpers that aren't fixtures live in a plain module
  beside the tests that use them, such as `tests/domain/gaps.py`.
- Tests never import an `_underscore` name. A private module's public names, such as
  `hash_toml_files` in `receipts.catalog._version`, belong to its package, and that package's
  tests may import them to test what no public entry point can reach.
- No network: `pydantic_ai.models.ALLOW_MODEL_REQUESTS = False`, and the LLM is replaced with
  `FunctionModel`.
- Git behaviour is tested against real temporary repos, never mocked.
- CLI output is compared as plain text: `Text.from_ansi(result.output).plain`. Typer forces color
  when `GITHUB_ACTIONS`, `FORCE_COLOR` or `PY_COLORS` is set, so raw output differs in CI. To see
  the suite as CI does, run `GITHUB_ACTIONS=true uv run pytest`.
- A bug fix starts with a test that fails. The test lands in the same commit as its fix, so the
  gates pass at every commit.
- A **mutation check** shows that a test guards its rule: break the rule in the code under test
  (delete or invert its check), run the tests, see at least one fail, then restore the code and
  confirm the file is exactly as it was before the mutation (`git diff -- <file>` shows the same
  as before). Slices report these checks as a table: rule, mutation, failing test.

## Data files

- The catalog is TOML in `src/receipts/data/catalog/`. Skills are named exactly as in
  `skills.json`, and there is one step file per skill slug.
- `src/receipts/data/skills.json` never changes. A test keeps it identical to `/skills.json`.

## Privacy

- Never store or log a secret, an email address or an absolute home path.
- Excerpts are redacted before they are stored or sent.
- `receipts.log` records failure reasons, not prompts or code.
- Examples, fixtures and the demo use the fictional persona Maya, never real people or other
  codebases.
