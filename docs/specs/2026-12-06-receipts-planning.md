---
status: ready
date: 2026-12-06
prd: ../prds/receipts.prd.md
siblings: ./2026-12-06-receipts-architecture.md
---

# receipts: skill graph, gap and path

Everything here is pure `domain/` code plus the packaged data in `catalog/`. No IO beyond reading
package resources, no clock (callers pass `today`).

## 1. Skill graph (`domain/skills.py`, `catalog/loader.py`)

`skills.json` holds 100 skills, each `{id, name, parent_id}`. Some parents appear after their
children: Jira comes before Project Management, and Microsoft Power Platform before MS 365.

```python
@dataclass(frozen=True, slots=True)
class Skill:
    id: int; name: str; slug: str; parent_id: int | None

@dataclass(frozen=True, slots=True)
class Prerequisite:
    skill_id: int; why: str          # "Python is the foundation of FastAPI" | the extra edge's `why`

class SkillGraph:
    def __init__(self, skills: Iterable[Skill], builds_on: Collection[int],
                 extra: Mapping[int, Sequence[Prerequisite]], aliases: Mapping[str, int]) -> None
    def __getitem__(self, skill_id: int) -> Skill
    def __iter__(self) -> Iterator[Skill]
    def prerequisites(self, skill_id: int) -> tuple[Prerequisite, ...]  # parent if in builds_on, then extras
    def resolve(self, text: str) -> Skill                               # raises UnknownSkillError
```

- `slug(name)`: special cases first:
  `{"C#": "csharp", "C++": "cpp", ".NET": "dotnet", ".NET Core": "dotnet-core"}`. Otherwise
  `re.sub(r"[^a-z0-9]+", "-", name.lower().replace(".js", "js").replace(".", "")).strip("-")`.
  Examples: `Node.js` → `nodejs`, `AWS S3` → `aws-s3`, `REST API` → `rest-api`. A test asserts all
  100 slugs are unique.
- Iterating the graph yields the skills in `skills.json` order. `prerequisites(skill_id)` returns
  the parent first, when the skill is in `builds_on`, with the `why`
  `f"{parent.name} is the foundation of {skill.name}."`; then the extra edges in `edges.toml`
  order, with their own `why`.
- Names compare with `str.casefold()`, in `resolve` and wherever this spec orders by name.
- `resolve(text)` strips `text` and casefolds it into `key`. It returns, in order: the skill whose
  id is `key`, when `key.isdecimal()`; the skill whose slug is `key`; the skill whose casefolded
  name is `key`; the skill that the alias `key` names. Anything else raises `UnknownSkillError`
  with the stripped text.
- `UnknownSkillError(text: str, suggestions: Sequence[str])` subclasses `ReceiptsError` and keeps
  both as attributes, `suggestions` as a tuple. `resolve` computes the suggestions as
  `difflib.get_close_matches(key, candidates, n=3, cutoff=0.6)` over every skill's casefolded name
  and slug, mapped back to skill names, without duplicates. The message is
  `f"No skill matches '{text}'."`, and the hint `f"Did you mean {', '.join(suggestions)}?"`, or
  `"Use a skill name from skills.json, such as Python or REST API."` when there are none.
- The loader (§2) validates, and raises `CatalogError` naming the file and the entry at fault:
  - ids, casefolded names and slugs are unique, and every `parent_id` exists;
  - every name in `edges.toml` is a skill, and every `builds_on` skill has a parent;
  - no skill gets the same prerequisite twice, from its `builds_on` parent and an `extra` edge or
    from two `extra` edges (from S3), so a step never depends on the same step twice (§5). The
    message is `f"edges.toml: extra: '{skill}' already requires '{required}'"`, with both names;
  - alias keys are lowercase, and none equals a skill's slug or casefolded name;
  - prerequisites have no cycle: `graphlib.TopologicalSorter(...).prepare()` raises `CycleError`,
    and the message lists the cycle's skill names.

## 2. Catalog overlay (`data/catalog/*.toml`, loaded by `catalog/loader.py`)

The loader turns `skills.json` and `edges.toml` into the `SkillGraph`, and the other files into one
`Catalog`. Both are domain types. The Pydantic models that validate the TOML stay private to the
`catalog` package, so `domain` never imports them (architecture §2).

```python
@dataclass(frozen=True, slots=True)
class GoalTemplate:                      # domain/catalog.py, from roles.toml
    key: str; kind: GoalKind; title: str; aliases: tuple[str, ...]; targets: Mapping[int, int]

@dataclass(frozen=True, slots=True)
class Analogue:                          # from transfer.toml
    from_skill: int; to_skill: int; discount: float; note: str

@dataclass(frozen=True, slots=True)
class Catalog:
    version: str                         # see "Version" below; part of the path fingerprint (§7)
    goals: tuple[GoalTemplate, ...]      # roles.toml order
    analogues: tuple[Analogue, ...]      # transfer.toml order
    # (skill_id, level) → the curated templates, in file order
    steps: Mapping[tuple[int, int], tuple[StepTemplate, ...]] = field(default_factory=dict)
    def goal(self, text: str, graph: SkillGraph) -> Goal                       # §3
    def templates(self, skill: Skill, level: int) -> tuple[StepTemplate, ...]   # §5
```

S2 built `Catalog` without `steps` and `templates()`. S3 adds them, together with the step files,
`Requirement`, `StepTemplate` and `generic_step()`. `templates(skill, level)` returns the curated
templates for that skill and level, in file order, or `(generic_step(skill, level),)` when there
are none. `steps` defaults to an empty mapping, so a catalog without step files, like the small
ones tests build, plans every step generically.

`catalog/loader.py` holds two pure builders and two cached loaders:

```python
def build_graph(skills_json: str, edges_toml: str) -> SkillGraph
def build_catalog(graph: SkillGraph, roles_toml: str, transfer_toml: str,
                  steps_toml: Mapping[str, str], version: str) -> Catalog
@functools.cache
def load_graph() -> SkillGraph           # reads importlib.resources.files("receipts") / "data"
@functools.cache
def load_catalog() -> Catalog            # uses load_graph(); reads every data/catalog/steps/*.toml
```

`steps_toml` maps each step file's name, such as `"fastapi.toml"`, to its text. S3 adds the
parameter, so the S2 tests that call `build_catalog` pass `{}` for it.

Tests reach every `CatalogError` through the builders, with small inputs. The TOML is parsed with
`tomllib` and validated by Pydantic models with `ConfigDict(extra="forbid", frozen=True)`, kept in
the private module `catalog/_schema.py`. A `ValidationError` becomes a `CatalogError` that names
the file and each field path at fault. `CatalogError` subclasses `ReceiptsError` and has no hint:
packaged data isn't the user's to fix.

**Version.** `hashlib.sha256` over every `*.toml` under `data/catalog/`, recursively, in the order
of each file's POSIX path relative to `data/catalog/`: for each file, that path in UTF-8, a NUL
byte, the file's bytes, and a NUL byte. `version` is the hex digest.

**`edges.toml`.** A parent in `skills.json` is either a foundation you learn first or just a filing
category. Only the skills listed in `builds_on` treat their parent as a prerequisite:

```toml
builds_on = ["PostgreSQL", "MySQL", "SQLite", "Oracle", "MSSQL", "TypeScript", "Node.js", "React.js",
  "Vue.js", "React Native", "jQuery", "Jest", "Cypress", "Angular", "Next.js", "Express.js", "Nest.js",
  "FastAPI", "Django", "Pandas", "NumPy", "Flask", "LangChain", "AWS S3", "AWS Lambda", "Azure DevOps",
  "Spring Boot", "Laravel", "WordPress", "Bootstrap", "Tailwind", "Flutter"]

extra = [                      # prerequisites the graph does not encode
  { skill = "Next.js", requires = "React.js", why = "Next.js is a React framework." },
  { skill = "React Native", requires = "React.js", why = "React Native builds apps from React components and hooks." },
  { skill = "Nest.js", requires = "TypeScript", why = "Nest.js is written in and for TypeScript." },
  { skill = "Kubernetes", requires = "Docker", why = "Kubernetes runs and schedules containers." },
  { skill = "GitHub Actions", requires = "Git", why = "GitHub Actions workflows run on git pushes and pull requests." },
  { skill = "GitLab", requires = "Git", why = "GitLab hosts git repositories and runs CI on them." },
  { skill = "Azure DevOps", requires = "Git", why = "Azure DevOps keeps its repos and pipelines in git." },
  { skill = "RAG", requires = "AI Engineering", why = "RAG feeds retrieved context into LLM calls." },
]

[aliases]                      # lowercase key → skill name
pytest = "Automation Testing"
postgres = "PostgreSQL"
js = "JavaScript"
ts = "TypeScript"
node = "Node.js"
react = "React.js"
vue = "Vue.js"
next = "Next.js"
express = "Express.js"
nest = "Nest.js"
go = "Golang"
k8s = "Kubernetes"
gha = "GitHub Actions"
llm = "AI Engineering"
```

So DevOps → Kubernetes, QA → Postman, API → REST API, Android → Kotlin, .NET → C# and similar links
are filing categories, not prerequisites.

**`roles.toml`.** Goal templates. TOML 1.0, which `tomllib` reads, keeps an inline table on one
line, so each goal's targets go in a `[goal.targets]` sub-table:

```toml
[[goal]]
key = "python-backend"
kind = "role"                   # role | project
title = "Python backend engineer"
aliases = ["python backend", "backend python", "fastapi developer"]

[goal.targets]
"Python" = 3
"FastAPI" = 3
"REST API" = 3
"SQL" = 2
"PostgreSQL" = 2
"Automation Testing" = 2
"Docker" = 2
"Git" = 2
"GitHub Actions" = 1
"JWT" = 1
"Redis" = 1
```

The set, in file order. The last five come from S11b (ruling 59):

| Key | Kind | Title | Aliases | Targets |
|---|---|---|---|---|
| `python-backend` | role | Python backend engineer | python backend, backend python, fastapi developer | as above |
| `ai-engineer-python` | role | AI engineer (Python) | ai engineer, llm engineer, python ai engineer | Python 3, AI Engineering 3, OpenAI API 2, Prompt Engineering 2, RAG 2, LangChain 1, FastAPI 2, Docker 1, Git 2 |
| `data-engineer` | role | Data engineer | etl engineer, data pipeline engineer | Python 3, SQL 3, PostgreSQL 2, Pandas 3, Data Engineering 2, Docker 2, AWS 1, Git 2 |
| `typescript-fullstack` | role | Full-stack TypeScript | fullstack typescript, full stack typescript, typescript fullstack | TypeScript 3, React.js 3, Node.js 3, Next.js 2, REST API 2, PostgreSQL 2, Jest 2, Docker 1, Git 2 |
| `platform-engineer` | role | Platform engineer | devops engineer, sre, infrastructure engineer | Linux 3, Bash 2, Docker 3, Kubernetes 2, Terraform 2, GitHub Actions 3, AWS 2, Grafana 1, Git 3 |
| `rag-chatbot` | project | A RAG chatbot over your docs | rag chatbot, docs chatbot | Python 2, AI Engineering 2, RAG 3, OpenAI API 2, FastAPI 2, Docker 1 |
| `rest-api-service` | project | A REST API with auth and a database | rest api service, api with auth, crud api | REST API 3, FastAPI 2, Python 2, SQL 2, PostgreSQL 2, JWT 2, Automation Testing 2, Docker 1 |
| `data-pipeline` | project | A data pipeline from files into PostgreSQL | data pipeline, etl pipeline, csv to postgres | Python 2, Pandas 2, SQL 2, PostgreSQL 2, Automation Testing 1, Git 1 |
| `cached-api` | project | An API with a Redis cache | cached api, redis cache, api with a cache | Python 2, FastAPI 2, REST API 2, Redis 1, Automation Testing 2, Docker 1 |
| `cli-tool` | project | A command-line tool with tests and CI | cli tool, command line tool, python cli | Python 3, Automation Testing 2, SQLite 1, Git 2, GitHub Actions 2 |
| `llm-assistant` | project | An LLM assistant behind an API | llm assistant, ai assistant, llm api | Python 2, AI Engineering 2, OpenAI API 1, FastAPI 2, REST API 1, Automation Testing 1 |
| `containerized-service` | project | A containerized service with CI | containerized service, dockerized service, ci pipeline | Docker 2, GitHub Actions 2, Git 2, Python 2, FastAPI 1, Automation Testing 2 |

S11b's projects target only levels whose steps are curated, and so do the prerequisites the gap adds
for them (§4), so a learner with none of the skills gets a path that commits can check from end to
end.

The loader checks that keys are lowercase kebab-case (`^[a-z0-9]+(-[a-z0-9]+)*$`) and aliases
lowercase; that no two keys, casefolded titles or aliases are equal, within a goal or across goals;
that none of them resolves to a skill, since §3 would never reach it; and that every goal has at
least one target, each a skill at level 1 to 5.

A stack goal needs no template. `stack:<skill>`, or a bare skill name, gives the goal with
`kind = STACK`, `key = f"stack:{skill.slug}"`, `title = f"New stack: {skill.name}"` and
`targets = {skill.id: 3}`. The gap adds the prerequisites (§4).

**`transfer.toml`.** Analogues between stacks:

```toml
[[analogue]]
from = "Express.js"
to = "FastAPI"
discount = 0.35
note = "Routing and middleware map directly; FastAPI adds type-driven validation and dependency injection."
```

The v1 pairs (with discount):

| From | To | Discount |
|---|---|---|
| Express.js | FastAPI | 0.35 |
| Express.js | Flask | 0.40 |
| Express.js | Nest.js | 0.35 |
| Jest | Automation Testing | 0.40 |
| TypeScript | Python | 0.25 |
| JavaScript | Python | 0.20 |
| MySQL | PostgreSQL | 0.50 |
| PostgreSQL | MySQL | 0.50 |
| SQLite | PostgreSQL | 0.30 |
| Flask | FastAPI | 0.45 |
| Django | FastAPI | 0.30 |
| Laravel | Django | 0.35 |
| React.js | Vue.js | 0.40 |
| Vue.js | React.js | 0.35 |
| Angular | React.js | 0.25 |
| Java | Kotlin | 0.45 |
| C# | Java | 0.40 |
| Java | C# | 0.40 |
| Jenkins | GitHub Actions | 0.35 |
| GitLab | GitHub Actions | 0.40 |
| AWS | Azure | 0.35 |
| AWS | Google Cloud | 0.35 |
| Cypress | Playwright | 0.50 |
| Selenium | Playwright | 0.40 |

Each `note` is one sentence under 140 characters: what carries over, then what is new, as in the
example. The four notes in Maya's demo:

- TypeScript → Python: "Typed code, modules and async/await carry over; Python adds
  indentation-based blocks, duck typing and its own tooling."
- Express.js → FastAPI: the example above.
- Jest → Automation Testing: "Test structure, assertions and mocks carry over; pytest adds
  fixtures, parametrize and plain assert statements."
- MySQL → PostgreSQL: "SQL, indexes and transactions carry over; Postgres adds stricter types,
  JSONB, RETURNING and its own tooling."

The loader checks that both skills of a pair exist and differ, that `0 < discount < 1`, that no
pair repeats, and that every note is non-empty.

**`steps/<skill-slug>.toml`.** Curated step templates:

```toml
skill = "FastAPI"

[[step]]
level = 3
key = "depends-and-routers"
title = "Dependencies and routers"
objective = "Share resources across routes with dependency injection, and split the app with routers."
task = "Add a get_session dependency that yields a database session and closes it after the request, use it in two routes through Depends, and move those routes into an APIRouter that the app includes."
minutes = 75
rubric = [
  "A dependency is injected with Depends in at least two route signatures",
  "The dependency cleans up after the request (yield or a context manager)",
  "Routes live in an APIRouter that the app includes",
]
proof = [
  { detector = "fastapi.depends", min_hits = 2 },
  { detector = "fastapi.router", min_hits = 1 },
]
```

The curated v1 set is in the table below. Every other (skill, level) pair falls back to
`generic_step()` (§5). `proof` uses detector ids from the evidence spec §3. `min_hits` defaults
to 1.

| Skill | L | Key | Title | Proof | Minutes |
|---|---|---|---|---|---|
| Python | 1 | typed-functions | Typed functions and modules | python.typed_functions ×3 | 45 |
| Python | 2 | data-and-errors | Model data: dataclasses, comprehensions, exceptions | python.dataclass, python.comprehension ×2, python.custom_exception | 60 |
| Python | 3 | idiomatic-flow | Generators, context managers, pattern matching | python.generator, python.context_manager, python.pattern_matching | 75 |
| FastAPI | 1 | first-endpoints | First endpoints | fastapi.app, fastapi.route ×2 | 45 |
| FastAPI | 2 | validated-input | Validate input with Pydantic models | fastapi.request_model, fastapi.http_exception | 60 |
| FastAPI | 3 | depends-and-routers | Dependencies and routers | fastapi.depends ×2, fastapi.router | 75 |
| REST API | 1 | resource-routes | Resource routes with the right verbs | rest.verbs | 40 |
| REST API | 2 | status-and-errors | Status codes and error bodies | rest.status_codes ×2 | 45 |
| REST API | 3 | pagination | Pagination and filtering | rest.pagination | 60 |
| Automation Testing | 1 | first-tests | Your first pytest tests | pytest.test_function ×3 | 40 |
| Automation Testing | 2 | fixtures-parametrize | Fixtures and parametrize | pytest.fixture, pytest.parametrize | 50 |
| Automation Testing | 3 | api-tests | Test the API end to end | fastapi.test_client, pytest.mock | 60 |
| SQL | 1 | schema-and-queries | Create and query a schema | sql.schema, sql.parameterized_query | 45 |
| SQL | 2 | joins-transactions | Joins and transactions | sql.join, sql.transaction | 60 |
| SQLite | 1 | sqlite3 | Persist with sqlite3 | sqlite.connect, sql.parameterized_query | 40 |
| PostgreSQL | 1 | connect | Run Postgres and connect | postgresql.driver | 45 |
| PostgreSQL | 2 | migrations-indexes | Migrations and indexes | sql.index, postgresql.migration | 60 |
| Docker | 1 | containerize | Containerize the app | docker.dockerfile | 40 |
| Docker | 2 | slim-and-compose | Slim, safe images and compose | docker.multistage, docker.non_root, docker.compose | 60 |
| Git | 1 | commit-messages | Commit messages that explain | git.conventional_commit ×5 | 20 |
| Git | 2 | repo-hygiene | Ignore files and keep history readable | git.gitignore, git.conventional_commit ×15 | 30 |
| GitHub Actions | 1 | ci | CI on every push | github_actions.workflow | 40 |
| GitHub Actions | 2 | matrix-cache | Matrix builds and caching | github_actions.matrix_or_cache | 45 |
| JWT | 1 | tokens | Issue and verify tokens | jwt.encode_decode ×2 | 45 |
| Redis | 1 | cache | Cache with Redis | redis.client | 40 |
| AI Engineering | 1 | llm-call | Call an LLM from code | ai.llm_call | 40 |
| AI Engineering | 2 | structured-output | Structured output and failure handling | ai.structured_output, ai.failure_handling | 60 |
| OpenAI API | 1 | openai-call | Call the OpenAI API | ai.openai_call | 30 |
| RAG | 1 | retrieve-generate | Retrieve, then generate | rag.retrieval | 60 |
| Pandas | 1 | dataframes | Load and shape a DataFrame | pandas.dataframe | 40 |
| Pandas | 2 | groupby-merge | Group, aggregate and merge | pandas.groupby, pandas.merge | 50 |

**Writing the steps.** Every curated step gets real prose, in the style of the FastAPI example:

- `title` is the table's. `objective` is one sentence under 140 characters: what the learner can
  do afterwards. One sentence means the rule the transfer notes' test applies: the text ends with
  a period, and no `.`, `!` or `?` inside it is followed by whitespace. S3 moves that test's
  `is_one_sentence` into a helper module, `tests/catalog/prose.py`, so both tests import it.
- `task` is one to three sentences naming what to build and commit, doable in the step's minutes
  before any transfer. It asks for exactly what the step's detectors look for: a step that needs
  `python.typed_functions ×3` asks for at least three fully annotated functions.
- `rubric` holds exactly three checks that an examiner can make from excerpts of the learner's
  commits, at the step's level. Each is a statement about the code, as in the example.
- Plain text only, because the terminal shows it as it is: no Markdown and no backticks. Name only
  the APIs that the step's detectors match (evidence §3), plus the standard library and the
  language features the task needs.

**Loading the steps.** `loader.py` is near its 200-line limit, and the step rules need its helpers.
So S3 first moves `CatalogError` and three helpers from `loader.py` into a private
`catalog/_read.py`, renamed with verbs: `read_file()` (was `_read`), `find_skill()` (was `_find`)
and `require_unique()` (was `_require_unique`). Public in their module now, each gets a one-line
docstring. `loader.py` declares `__all__` with its five public names, sorted as ruff's RUF022
wants (`CatalogError`, `build_catalog`, `build_graph`, `load_catalog`, `load_graph`), so
`from receipts.catalog.loader import CatalogError` keeps working. The step models (`StepsFile` and
its entries, with a `STEPS` adapter like the other files) go in `catalog/_schema.py`, and the
step rules in a private `catalog/_steps.py`:

```python
def build_steps(by_name: Mapping[str, Skill],
                steps_toml: Mapping[str, str]) -> dict[tuple[int, int], tuple[StepTemplate, ...]]
```

It reads the files in sorted name order, gives every template `curated=True`, and keeps each
skill and level's templates in file order. A file breaks the rules when:

- `skill` isn't a skill as `skills.json` spells it, or the file isn't named after that skill's
  slug, as in `fastapi.toml`;
- the file has no `[[step]]`, or a key the schema doesn't know;
- a step's `level` isn't 1 to 5, its `key` doesn't match `^[a-z0-9]+(-[a-z0-9]+)*$`, or the key
  repeats another step's key in the file;
- `title`, `objective` or `task` is blank, `minutes` is below 10, or `rubric` doesn't hold exactly
  three non-blank items;
- `proof` is empty; a `detector` isn't two lowercase names joined by a dot,
  `^[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$`; `min_hits` is below 1; or a `symbol` is blank.

Each message starts with `steps/<file>: `. A rule that a Pydantic constraint can express is one,
so `read_file` reports it with Pydantic's location, as in
`steps/fastapi.toml: step.0.minutes: Input should be greater than or equal to 10` (0-based). The
other three rules use the helpers: `find_skill` with `where = "skill"`, `require_unique` with the
label `"step key"` and each step's title as its name, and for the file name,
`f"steps/{file}: skill: '{name}' belongs in {slug}.toml"`.

Whether each detector exists is checked once the registries do, in S5 (architecture §7).

## 3. Profile and goal (`domain/profile.py`)

```python
LEVEL_NAMES = {1: "Basics", 2: "Working", 3: "Practitioner", 4: "Advanced", 5: "Expert"}
class GoalKind(StrEnum): ROLE, PROJECT, STACK     # auto(): "role", "project", "stack"

@dataclass(frozen=True, slots=True)
class Goal:
    kind: GoalKind; key: str; title: str; targets: Mapping[int, int]   # skill_id → level, in order

@dataclass(frozen=True, slots=True)
class SkillLevel:
    skill_id: int; level: int; years: float

@dataclass(frozen=True, slots=True)
class Profile:
    id: int; handle: str; experience_years: float; daily_minutes: int
    skills: Mapping[int, SkillLevel]; goal: Goal | None
    def level(self, skill_id: int) -> int: ...   # 0 when absent
```

`Catalog.goal(text, graph) -> Goal` strips `text`, then resolves it in this order:

1. With a `stack:` prefix, in any case, the rest goes to `graph.resolve` as it is (`resolve`
   strips it, §1), and an `UnknownSkillError` propagates. Without one, text that `graph.resolve`
   accepts also gives a stack goal (§2).
2. A goal template whose key, casefolded title or alias equals the casefolded text.
3. Otherwise `UnknownGoalError(text: str, suggestions: Sequence[str])`, a `ReceiptsError` that keeps
   both as attributes, `suggestions` as a tuple. The suggestions are
   `difflib.get_close_matches(key, candidates, n=3, cutoff=0.6)`, where `key` is the casefolded text
   and the candidates are the goals' keys, casefolded titles and aliases, mapped back to goal keys,
   without duplicates. The message is `f"No goal matches '{text}'."`, and the hint
   `f"Did you mean {', '.join(suggestions)}? Run receipts goals to see them all."`, or
   `"Run receipts goals, use stack:<skill>, or describe yours with receipts profile goal describe."`
   when there are none; S11d added the last clause. E7 doesn't read free text here: a mistyped key
   should get suggestions, not a model call, so a goal in the learner's own words has its own
   command (§3a).

### 3a. A goal in the learner's own words (E7, from S11d)

A goal that no template fits can be described:
`receipts profile goal describe "a Slack bot that summarizes threads"`. The examiner reads the words
onto the graph's skills (examiner §10). When it can't, the skills the words name stand in, and the
screen says why (ruling 61). Either way the result is an ordinary `Goal` of kind PROJECT, so the
gap, the path and replanning treat it like a template's.

`domain/own_goals.py` is pure:

```python
OWN_PREFIX = "own:"
KEYWORD_LEVEL = 2                       # the target of each skill the words name
MAX_OWN_SKILLS = 8
KEYWORD_ALIASES = ("pytest", "postgres", "k8s", "gha", "llm")
CASED_NAMES = frozenset({"Agile", "Angular", "API", "Bash", "Bootstrap", "Cypress", "Dart",
                         "Design", "Flutter", "Jest", "Mobile", "Oracle", "Playwright", "Postman",
                         "Project Management", "Scrum", "Selenium", "Tableau", "Tailwind", "Vite"})

def own_key(text: str) -> str
def is_own_key(key: str) -> bool
def own_goal(text: str, targets: Mapping[int, int]) -> Goal
def match_words(text: str, graph: SkillGraph) -> tuple[int, ...]
```

- `own_key(text)` is `OWN_PREFIX`, the text's slug, `-`, and the first 6 hex digits of the SHA-256
  of the casefolded text in UTF-8. The slug is the casefolded text with each run of characters other
  than `a` to `z` and `0` to `9` turned into one `-`, stripped of `-` at both ends, cut to 32
  characters, and stripped of a trailing `-` again. So
  `own_key("a Slack bot that summarizes threads")` starts `own:a-slack-bot-that-summarizes-thre-`,
  the same text in any case gives the same key, and two texts that share their first 32 characters
  don't. `is_own_key(key)` is `key.startswith(OWN_PREFIX)`.
- `own_goal(text, targets)` returns `Goal(GoalKind.PROJECT, own_key(text), text, dict(targets))`.
- `match_words(text, graph)` returns the ids of the skills the text names, in the order of their
  first mention, at most `MAX_OWN_SKILLS`. The candidates are every skill's name, its slug unless
  the name is in `CASED_NAMES`, and the aliases in `KEYWORD_ALIASES`, each resolved through
  `graph.resolve`. The graph's other aliases, such as `next`, `react`, `node` and `express`, are
  ordinary words too often, and so are the names in `CASED_NAMES`, which match only as the graph
  spells them; every other candidate matches in any case. A candidate of fewer than three characters
  that is all letters is left out, such as the names AI and QA, so `C#` stays. A candidate matches
  where it appears with no ASCII letter or digit right before or after it. Candidates are tried
  longest first, then in alphabetical order, and a match that overlaps one already taken doesn't
  count, so `a REST API` names REST API and not API, and `postgresql` never names SQL. A skill named
  twice counts once, at its first mention.

| Text | Skills |
|---|---|
| `a FastAPI service with Redis and pytest` | FastAPI, Redis, Automation Testing |
| `a Flask API with Postgres` | Flask, API, PostgreSQL |
| `a REST API in Go` | REST API |
| `postgresql or sqlite` | PostgreSQL, SQLite |
| `a game in C#` | C# |
| `a nodejs backend` | Node.js |
| `a mobile app that suggests my next run` | none |
| `a bot that can react to messages` | none |
| `bootstrap a design system` | none |
| `a project management app for my team` | none |
| `a Slack bot that summarizes threads` | none |

`service/own_goals.py` holds the use case:

```python
@dataclass(frozen=True, slots=True)
class GoalDescribed:
    goal: Goal
    reasons: Mapping[int, str]          # skill id → the examiner's why; empty for a word match
    model: str | None                   # the model that read it; None for a word match
    failed_models: tuple[str, ...]      # the models that failed before `model` answered
    failure: str | None                 # why the examiner didn't read it; None when it did

def describe_goal(session: Session, profile: Profile, text: str, *,
                  agent: Agent[GoalContext, GoalReading] | None = None) -> GoalDescribed
```

1. It turns each run of whitespace in `text` into one space and strips it, then masks the home
   folder (`mask_home`) and redacts secrets and email addresses (`evidence/redact.py`), so neither
   reaches the prompt, the store, a screen or the export (ruling 40). A text that is then under 3 or
   over 200 characters, or has no letter, raises the first error below, so the limits hold for the
   title the store keeps.
2. It calls `read_goal(GoalContext(text, names), session.settings, agent=agent)` (examiner §10),
   where `names` holds every skill's name in the graph's order.
3. With a reading, the targets map each skill it names, through `graph.resolve`, to its level, in
   the reading's order, and `reasons` keeps each one's `why`.
4. Without one, the targets are `match_words(text, graph)`, each at `KEYWORD_LEVEL`. When the words
   name no skill either, it raises the second error below and stores nothing.
5. It saves `own_goal(text, targets)` with `store.own_goals.save` (architecture §5), then makes it
   the profile's goal with `store.profiles.update(profile.id, goal_key=goal.key)`, in that order, so
   a profile never points at a goal the store lacks. Describing the same text again replaces the
   stored goal, and the next `path` replans: with the reason `goal changed to {text}` after another
   goal, or `the goal's skills changed` when the same words read differently this time (§7).

```python
ReceiptsError("Describe the goal in 3 to 200 characters.",
              'For example: receipts profile goal describe "a FastAPI service with Redis"')
ReceiptsError(f"No skill in the graph matches '{text}'.",
              f"The examiner couldn't read it ({failure}). Name a tool or two, such as FastAPI or "
              "Redis, or run receipts goals.")
```

`service/profiles.py` turns a stored goal key into a goal through `is_own_key`: an own key comes
from `store.own_goals.get(profile_id, key)`, and any other key from `catalog.goal` as before. An own
key the store doesn't hold, which only a damaged database can have, reads as no goal: the profile
still loads, `profile goal set` or `describe` sets a new goal, and every command that needs one says
so (§7). An own key typed to `goal set` or `init --goal` still raises `UnknownGoalError`, since only
`describe` makes own goals.

Tests (`tests/domain/`, `tests/service/`, `tests/store/`, `tests/cli/`):

- `own_key`: the example's prefix; the same key for the same text in another case; different keys
  for two texts that share their first 32 characters. `match_words`: every row of the table above;
  an alias the list leaves out, such as `react`; a cased name in its own case and in lowercase; a
  text that names ten skills gives the first eight.
- `describe_goal` with a reader on `FunctionModel`s: the goal is stored and set, with the reading's
  targets, levels and reasons in order, and its model. With no key: the words' skills at level 2,
  and the failure. With no key and no skill named: the error above, nothing stored, and the old goal
  kept. Text too short, too long, or without a letter. A home folder path and a secret in the text
  are masked before the reader sees them. The same text described twice keeps one stored goal, the
  second reading's.
- A profile whose goal is an own goal loads with it, and `gap` and `path` work on it; describing a
  goal makes a path revision whose reason is `goal changed to {text}`, and describing it again with
  a different reading makes one whose reason is `the goal's skills changed`. A profile whose own
  goal is missing loads with no goal, and `profile goal set` gives it one.
- The store: a database at schema v1 opens at v2 with its rows kept; `save` and `get` keep the
  targets' order; `save` replaces; `get` of an unknown key returns `None`.
- The CLI, faking the reader as the `exam` tests fake the examiner (examiner §9): both outputs of
  `profile goal describe` (architecture §6), its error, and the line under `goals`.

## 4. Gap (`domain/gap.py`)

```python
@dataclass(frozen=True, slots=True)
class GapOverrides:
    added: Mapping[int, int]            # skill_id → target level
    removed: frozenset[int]

@dataclass(frozen=True, slots=True)
class Transfer:
    from_skill: int; from_level: int; discount: float; note: str

class Reason(StrEnum): GOAL, PREREQUISITE, ADDED     # auto(): "goal", "prerequisite", "added"

@dataclass(frozen=True, slots=True)
class GapItem:
    skill_id: int; current: int; target: int; reason: Reason
    required_by: tuple[int, ...]        # for prerequisites; empty otherwise
    transfer: Transfer | None

@dataclass(frozen=True, slots=True)
class Gap:
    goal: Goal; items: tuple[GapItem, ...]; covered: tuple[int, ...]
    removed: tuple[int, ...]; warnings: tuple[str, ...]

def compute_gap(profile: Profile, goal: Goal, graph: SkillGraph, catalog: Catalog,
                overrides: GapOverrides) -> Gap
```

1. **Targets.** Start from `goal.targets`, each with reason GOAL. Each `added` skill's target
   becomes `max(existing, level)`, with reason ADDED unless it already has GOAL. Then drop every
   `removed` skill. A skill is never both added and removed: the store keeps one override per
   skill.
2. **Prerequisite closure.** A work queue starts with the targets, in order. For each skill `s`
   taken from the queue, and each prerequisite `p` in `graph.prerequisites(s)`:
   - If `p` was removed, it stays out, and the warning `f"You removed {p}, which {s} builds on."`,
     with skill names, is added unless it is already there.
   - Otherwise `s` is recorded in `required_by[p]`, and `need = min(2, target of s)`. When `need`
     is above `p`'s target (0 when absent), `p`'s target becomes `need`, `p` takes the reason
     PREREQUISITE unless it already has one, and `p` goes back on the queue, so that its own
     prerequisites see the new target.

   A prerequisite the profile already covers stays a target, and goes to `covered` in step 3.
3. **Items.** Every target above `profile.level(s)` gives a `GapItem` with
   `current = profile.level(s)` and the best transfer. Its `required_by` holds the recorded
   dependents, sorted by name, when the reason is PREREQUISITE, and is empty otherwise. The other
   targets go to `covered`, sorted by name.
4. **Best transfer.** The candidates are the analogues with `to == s` whose `from` skill is at level
   3 or more in the profile. The effective discount is
   `min(0.6, base × {3: 1.0, 4: 1.15, 5: 1.3}[from_level])`. The highest wins; on a tie, the `from`
   skill whose casefolded name sorts first. `Transfer.discount` holds the effective discount,
   unrounded. It applies only to steps at levels 1 and 2 (§5): fundamentals transfer, depth doesn't.
5. **Order.** Items sort by reason (GOAL, then ADDED, then PREREQUISITE), then by target
   descending, then by name. `removed` lists the removed skills that the goal or a prerequisite
   edge would otherwise have brought in, sorted by name. `warnings` keep the order they were added
   in.

**Maya's golden gap.** The `maya` fixture is the persona's domain profile: id 1, handle `maya`, 5
years' experience, 20 minutes a day, the goal `python-backend`, and these skills as level and years:
TypeScript 4/4, JavaScript 4/5, Node.js 4/4, Express.js 4/4, Jest 3/3, React.js 3/3, MySQL 3/3,
SQL 2/3, Git 3/5 and Docker 1/1. With no overrides, her gap is:

| Skill | Current | Target | Reason | Transfer |
|---|---|---|---|---|
| FastAPI | 0 | 3 | goal | Express.js at level 4, 0.4025 |
| Python | 0 | 3 | goal | TypeScript at level 4, 0.2875 |
| REST API | 0 | 3 | goal | |
| Automation Testing | 0 | 2 | goal | Jest at level 3, 0.40 |
| Docker | 1 | 2 | goal | |
| PostgreSQL | 0 | 2 | goal | MySQL at level 3, 0.50 |
| GitHub Actions | 0 | 1 | goal | |
| JWT | 0 | 1 | goal | |
| Redis | 0 | 1 | goal | |

Covered: Git and SQL. No removed skills, no warnings, and no item has `required_by`. With
`added = {Kubernetes: 1}` and `removed = {GitHub Actions}`, GitHub Actions leaves the items and
appears in `removed`, and Kubernetes follows Redis as the only ADDED item, with no transfer. Its
prerequisite Docker stays a GOAL item at target 2. If the implementation disagrees with this table,
the implementer stops and flags it.

## 5. Path (`domain/path.py`; templates and `generic_step()` in `domain/catalog.py`)

```python
@dataclass(frozen=True, slots=True)
class Requirement:                       # domain/catalog.py
    detector: str; min_hits: int = 1; symbol: str | None = None   # symbol filters hits (notes)

@dataclass(frozen=True, slots=True)
class StepTemplate:                      # domain/catalog.py
    skill_id: int; level: int; key: str; title: str; objective: str; task: str
    minutes: int; rubric: tuple[str, ...]; proof: tuple[Requirement, ...]; curated: bool

@dataclass(frozen=True, slots=True)
class Step:
    key: str                     # "<skill-slug>:<level>:<template key>"
    template: StepTemplate
    minutes: int                 # after transfer
    transfer: Transfer | None    # the gap item's transfer on levels 1 and 2, else None
    depends_on: tuple[str, ...]  # step keys, in the order of "Dependencies" below

@dataclass(frozen=True, slots=True)
class LearningPath:
    goal: Goal; steps: tuple[Step, ...]
    @property
    def total_minutes(self) -> int: ...   # the sum of its steps' minutes

def plan_path(gap: Gap, graph: SkillGraph, catalog: Catalog) -> LearningPath
```

`Requirement` and `StepTemplate` sit above `Catalog` in `domain/catalog.py`, because Python 3.13
evaluates a dataclass's annotations when the class is created.

**Generic steps.** `generic_step(skill: Skill, level: int) -> StepTemplate`, in `domain/catalog.py`,
covers any skill and level without a curated template. For a level outside 1 to 5 it raises
`ValueError(f"level must be 1 to 5, not {level}")`. Otherwise it returns a template with
`curated=False`, the skill's id, the level, and these fields, where `name` and `slug` are the
skill's:

```python
key = f"practice-l{level}"
title = f"{name}: {LEVEL_NAMES[level]} practice"
objective = f"Reach {LEVEL_NAMES[level]} level in {name}."
task = (f"Build a small exercise that uses {name} and commit it. Then write "
        f"learning/{slug}/level-{level}.md (at least 120 words): what you built, "
        f"two {name} concepts it uses, and one thing that surprised you.")
minutes = {1: 60, 2: 90, 3: 120, 4: 180, 5: 240}[level]
rubric = ("Describes something concrete that was built",
          f"Names at least two {name} concepts correctly",
          "Reflects on a difficulty or a surprise")
proof = (Requirement("notes.level_note", 1, f"{slug}/level-{level}"),)
```

**Steps.** `plan_path` returns `LearningPath(gap.goal, steps)`, and an empty gap gives a path with
no steps. For each gap item, in the gap's order, and each level from `current + 1` to `target`, it
takes `catalog.templates(skill, level)` in order. Each template gives one `Step`:

- `key = f"{skill.slug}:{level}:{template.key}"`. The level is part of the key, and template keys
  don't repeat within a step file, so step keys are unique within a path.
- On levels 1 and 2, when the gap item has a transfer, `transfer` is that transfer and the minutes
  are `max(10, round(template.minutes * (1 - transfer.discount)))`, with Python's `round`, which
  sends halves to the even number (45 × 0.5 = 22.5 → 22). Otherwise `transfer` is `None` and the
  minutes are the template's.

**Dependencies.** A step's `depends_on` lists, in this order:

1. The step before it in the same skill, if there is one: the previous template at its level, or
   else the last step of the level below.
2. For each prerequisite `p` of the skill that is also a gap item, in `graph.prerequisites` order:
   the last step of `p` at level `min(L, p's target)`, where `L` is the step's level. When that
   level is at or below `p`'s current level, the profile already covers it, and there is no
   dependency.

Covered and removed prerequisites aren't gap items, so they add nothing. The rule is "a skill never
outruns its foundation". No key repeats in `depends_on`, because the loader rejects a prerequisite
listed twice (§1).

**Order: core first, in waves.**

- `wave = level + 3 - min(target, 3)`, with the gap item's target. A core skill (target 3 or more)
  starts in wave 1, a supporting skill (target 2) one wave later, and an extra (target 1) two waves
  later.
- `graphlib.TopologicalSorter` orders the steps by `depends_on`. After `prepare()`, push every step
  that `get_ready()` returns onto a heap, pop the smallest, append it to the path and mark it
  `done()`; repeat while the sorter `is_active()`. The heap key is this tuple:

  ```python
  (wave, level, reason_rank, -target, skill.name.casefold())
  ```

  `reason_rank` is 0 for GOAL and ADDED and 1 for PREREQUISITE.
- Rule 1 of "Dependencies" chains every step of a skill, so at most one step per skill is ready at
  a time, and casefolded skill names are unique. So no two ready steps share a heap key, and the
  order is deterministic. Three golden paths pin it.

**Maya's golden path.** Maya's gap (§4), with no overrides, planned on the packaged catalog. The
"Depends on" column gives row numbers, in `depends_on` order, and the transfer column gives the
`from` skill, its level and the effective discount:

| # | Key | Minutes | Transfer | Depends on |
|---|---|---|---|---|
| 1 | `python:1:typed-functions` | 32 | TypeScript L4, 0.2875 | |
| 2 | `fastapi:1:first-endpoints` | 27 | Express.js L4, 0.4025 | 1 |
| 3 | `rest-api:1:resource-routes` | 40 | | |
| 4 | `automation-testing:1:first-tests` | 24 | Jest L3, 0.40 | |
| 5 | `postgresql:1:connect` | 22 | MySQL L3, 0.50 | |
| 6 | `python:2:data-and-errors` | 43 | TypeScript L4, 0.2875 | 1 |
| 7 | `fastapi:2:validated-input` | 36 | Express.js L4, 0.4025 | 2, 6 |
| 8 | `rest-api:2:status-and-errors` | 45 | | 3 |
| 9 | `github-actions:1:ci` | 40 | | |
| 10 | `jwt:1:tokens` | 45 | | |
| 11 | `redis:1:cache` | 40 | | |
| 12 | `automation-testing:2:fixtures-parametrize` | 30 | Jest L3, 0.40 | 4 |
| 13 | `docker:2:slim-and-compose` | 60 | | |
| 14 | `postgresql:2:migrations-indexes` | 30 | MySQL L3, 0.50 | 5 |
| 15 | `python:3:idiomatic-flow` | 75 | | 6 |
| 16 | `fastapi:3:depends-and-routers` | 75 | | 7, 15 |
| 17 | `rest-api:3:pagination` | 60 | | 8 |

The total is 724 minutes, so at 20 minutes a day the ETA is 37 days out. SQL and Git are covered,
so GitHub Actions and PostgreSQL wait on nothing. The discounts are floats: tests compare them with
`pytest.approx`, because `0.35 * 1.15` isn't exactly `0.4025`.

With `added = {Kubernetes: 1}` and `removed = {GitHub Actions}` (§4), row 9 goes, and
`kubernetes:1:practice-l1`, a generic step of 60 minutes with no dependencies, comes between
`jwt:1:tokens` and `redis:1:cache`: still 17 steps, now 744 minutes, 38 days at 20 minutes a day.
Kubernetes needs Docker, but Maya covers Docker's level 1.

**Maya's AI path.** For the goal `ai-engineer-python`, Maya covers Docker and Git, and her path has
15 steps and 913 minutes, 46 days at 20 minutes a day:

| # | Key | Minutes | Transfer | Depends on |
|---|---|---|---|---|
| 1 | `ai-engineering:1:llm-call` | 40 | | |
| 2 | `python:1:typed-functions` | 32 | TypeScript L4, 0.2875 | |
| 3 | `fastapi:1:first-endpoints` | 27 | Express.js L4, 0.4025 | 2 |
| 4 | `openai-api:1:openai-call` | 30 | | |
| 5 | `prompt-engineering:1:practice-l1` | 60 | | |
| 6 | `rag:1:retrieve-generate` | 60 | | 1 |
| 7 | `ai-engineering:2:structured-output` | 60 | | 1 |
| 8 | `python:2:data-and-errors` | 43 | TypeScript L4, 0.2875 | 2 |
| 9 | `langchain:1:practice-l1` | 60 | | 2 |
| 10 | `fastapi:2:validated-input` | 36 | Express.js L4, 0.4025 | 3, 8 |
| 11 | `openai-api:2:practice-l2` | 90 | | 4 |
| 12 | `prompt-engineering:2:practice-l2` | 90 | | 5 |
| 13 | `rag:2:practice-l2` | 90 | | 6, 7 |
| 14 | `ai-engineering:3:practice-l3` | 120 | | 7 |
| 15 | `python:3:idiomatic-flow` | 75 | | 8 |

These three paths were computed from the rules above by a simulation run on S2's gap code. If the
implementation disagrees with one, the implementer stops and flags it; the rule doesn't bend to
fit the code.

**Finding a step** (from S5b). The commands that take a STEP find it with
`find_step(path: LearningPath, text: str) -> Step`. It strips `text`, matches on its casefolded
form, so `FastAPI:1` finds `fastapi:1:first-endpoints` (keys are lowercase), and quotes the
stripped text as typed in its errors:

- Digits (`isdecimal()`) are a 1-based position in the path. A position outside the path raises
  `ReceiptsError(f"Step {n} is not in the path.", "Run receipts path to see its steps.")`.
- Other text is a step key, or the start of one. A key equal to the text wins; otherwise the one
  key that starts with it does. Blank text, or text no key starts with, raises the first error
  below; text that several keys start with raises the second, with the keys in path order,
  joined by `, `:

  ```python
  ReceiptsError(f"No step matches '{text}'.", "Use a step's number from receipts path, or the start of its key, such as fastapi:1.")
  ReceiptsError(f"'{text}' matches {k} steps: {keys}.", "Type more of the key.")
  ```

## 6. Progress and change (`domain/progress.py`)

```python
class Proof(StrEnum): CLAIMED, EVIDENCED, EXAMINED, DEFENDED, REJECTED   # auto(): "claimed", …
class StepState(StrEnum): TODO, NEXT, DONE, SKIPPED                      # auto(): "todo", …

@dataclass(frozen=True, slots=True)
class ReceiptView:                       # what progress needs from a receipt; view_receipts() maps them
    proof: Proof; exam_pending: bool; skipped_reason: str | None; note: str | None

@dataclass(frozen=True, slots=True)
class StepProgress:
    step: Step; state: StepState; proof: Proof | None; exam_pending: bool; note: str | None

@dataclass(frozen=True, slots=True)
class Progress:
    steps: tuple[StepProgress, ...]      # in path order
    next: StepProgress | None            # the NEXT step's progress
    by_proof: Mapping[Proof, int]        # every Proof, in enum order
    done_minutes: int; remaining_minutes: int; eta: date | None
    proven_levels: Mapping[int, int]     # skill_id → level, ordered by each skill's first step

@dataclass(frozen=True, slots=True)
class PathDiff:                          # step keys
    added: tuple[str, ...]; removed: tuple[str, ...]; kept: tuple[str, ...]; carried: tuple[str, ...]

def progress(path: LearningPath, receipts: Mapping[str, ReceiptView], daily_minutes: int,
             today: date) -> Progress
def path_diff(old_keys: Sequence[str], new: LearningPath,
              receipts: Mapping[str, ReceiptView]) -> PathDiff
def eta(remaining_minutes: int, daily_minutes: int, today: date) -> date | None
def sessions(minutes: int, daily_minutes: int) -> int
```

`receipts` maps step keys to receipts. `ReceiptView` keeps `domain` free of `store`. Receipts whose
keys aren't in the path are ignored: that is how a goal change keeps them for later.

- **State.** A step with no receipt is TODO. A receipt with a `skipped_reason` makes it SKIPPED.
  Otherwise a claimed, evidenced, examined or defended receipt makes it DONE, and a rejected one
  reopens it: TODO.
- **Next.** The first TODO step in path order becomes NEXT, and `next` is its progress; with no TODO
  step, `next` is `None`. A path from `plan_path` is in topological order, so that step's
  dependencies are all DONE or SKIPPED.
- **Fields.** A step's `proof`, `exam_pending` and `note` are its receipt's; without a receipt they
  are `None`, `False` and `None`.
- **Counts.** `by_proof` counts the path's steps by their receipt's proof, leaving out skipped
  steps, with 0 for a proof no step has. `done_minutes` adds up the minutes of DONE and SKIPPED
  steps, and `remaining_minutes` those of the rest.
- **Proven levels.** A skill proves a level `L` when it has steps at `L` in the path, and every one
  of its steps at level `L` or below has a receipt whose proof is evidenced, examined or defended,
  with no `skipped_reason`. `proven_levels` maps each skill to the highest level it proves, and
  leaves out skills that prove none.
- **ETA.** `eta()` is `None` when nothing remains, and otherwise `today` plus
  `ceil(remaining_minutes / daily_minutes)` days; `Progress.eta` is
  `eta(remaining_minutes, daily_minutes, today)`. There is no calendar to break: a missed day only
  moves the ETA. `sessions()` is `ceil(minutes / daily_minutes)`. Both take `daily_minutes` above
  0, as the profile guarantees.
- **Empty path.** A path with no steps gives empty `steps`, no `next`, no ETA, every count 0 and no
  proven levels.
- **Path diff.** `old_keys` are the previous revision's step keys, in its order, or empty when there
  is none: the store keeps step keys, not templates (architecture §5). Steps match by key. `added`
  lists the new path's steps whose keys aren't in `old_keys`, and `kept` those whose keys are, both
  in the new path's order. `removed` lists the keys in `old_keys` that the new path lacks, in their
  order. With no old keys, every step is added. `carried` lists the new path's steps whose receipt
  makes them DONE or SKIPPED, in its order: it answers "what happens to my progress if the path
  changes".

**Maya's golden progress.** Maya's golden path (§5), at 20 minutes a day, on 2026-12-07, with these
receipts:

| Step | Proof | Also |
|---|---|---|
| `python:1:typed-functions` | evidenced | |
| `fastapi:1:first-endpoints` | examined | |
| `rest-api:1:resource-routes` | rejected | note "The routes only use GET and POST." |
| `automation-testing:1:first-tests` | claimed | skipped: "I write pytest tests at work." |
| `postgresql:1:connect` | claimed | |
| `python:2:data-and-errors` | evidenced | exam pending |

- Rows 1, 2, 5 and 6 are DONE and row 4 is SKIPPED. Row 3 is NEXT, with the rejection's note, and
  the rest are TODO. Row 6 has `exam_pending`.
- `by_proof`: claimed 1, evidenced 2, examined 1, defended 0, rejected 1.
- 148 minutes are done and 576 remain, so the ETA is 2027-01-05.
- Proven levels: Python 2, FastAPI 1.

With the same receipts, her AI path (§5) has rows 2, 3 and 8 DONE and row 1 NEXT. `by_proof` is
claimed 0, evidenced 2, examined 1, defended 0, rejected 0; 102 minutes are done and 811 remain,
so the ETA is 2027-01-17; the proven levels are the same. The diff from her golden path to her AI
path, with the golden path's keys as `old_keys`, is:

- `added` (10): `ai-engineering:1:llm-call`, `openai-api:1:openai-call`,
  `prompt-engineering:1:practice-l1`, `rag:1:retrieve-generate`,
  `ai-engineering:2:structured-output`, `langchain:1:practice-l1`, `openai-api:2:practice-l2`,
  `prompt-engineering:2:practice-l2`, `rag:2:practice-l2`, `ai-engineering:3:practice-l3`.
- `removed` (12): the golden path's rows 3, 4, 5, 8 to 14, 16 and 17, in that order.
- `kept` (5): `python:1:typed-functions`, `fastapi:1:first-endpoints`, `python:2:data-and-errors`,
  `fastapi:2:validated-input`, `python:3:idiomatic-flow`.
- `carried` (3): `python:1:typed-functions`, `fastapi:1:first-endpoints`,
  `python:2:data-and-errors`.

These numbers come from the same simulation as §5, and bind the same way.

From S5b, `status` also prints how far the ETA moved since the last check, using the previous ETA
stored in `settings` (architecture §5 and §6).

## 7. Replanning (`domain/replan.py`, `service/planning.py`)

The store keeps each path as a revision, with the inputs it was planned from. When the inputs
change, the next command that shows the path plans again, saves a new revision, and says why.

```python
@dataclass(frozen=True, slots=True)
class PlanInputs:
    goal_key: str; goal_title: str
    targets: Mapping[int, int]           # the goal's skill_id → level
    added: Mapping[int, int]             # the gap overrides: skill_id → level
    removed: frozenset[int]
    levels: Mapping[int, int]            # the profile's skills: skill_id → level
    catalog_version: str
    def to_json(self) -> str
    @classmethod
    def from_json(cls, text: str) -> Self
    def fingerprint(self) -> str

def plan_inputs(profile: Profile, goal: Goal, overrides: GapOverrides, catalog: Catalog) -> PlanInputs
def describe_change(old: PlanInputs | None, new: PlanInputs, graph: SkillGraph) -> str
```

- `to_json()` dumps an object with the seven fields under the same names, with `sort_keys=True`.
  Skill ids become decimal-string keys, and `removed` a sorted list of ids. `from_json` reverses
  it exactly: `PlanInputs.from_json(inputs.to_json()) == inputs`.
- `fingerprint()` is `hashlib.sha256(self.to_json().encode()).hexdigest()`. Daily minutes and
  years are not inputs: they move the ETA, not the path.
- `describe_change` returns `"first plan"` when `old` is `None`. Otherwise it lists the changes
  below, kind by kind in this order, and joins them with `"; "`. Within a kind, skills come in
  casefolded name order, and `name` is the skill's name in `graph`:
  1. the goal key changed: `f"goal changed to {new.goal_title}"`; from S11d, the same key with other
     `targets`, which an own goal described again can have (§3a): `"the goal's skills changed"`;
  2. a skill new in `added`: `f"added {name}"`;
  3. a skill in both `added` maps with another level: `f"{name} target set to {level}"`;
  4. a skill gone from `added`: `f"no longer adding {name}"`;
  5. a skill new in `removed`: `f"removed {name}"`;
  6. a skill gone from `removed`: `f"brought back {name}"`;
  7. a skill in `new.levels` whose level differs from `old.levels` (absent counts as 0):
     `f"{name} level set to {level}"`; a skill in `old.levels` but not in `new.levels`:
     `f"{name} dropped from your skills"`;
  8. the catalog version changed: `"the catalog changed"`.

  With no change, it returns `"replanned on request"`. Apart from an own goal described again,
  `targets` changes only with the goal or the catalog, so it needs no other kind.

The service, built in S4:

```python
@dataclass(frozen=True, slots=True)
class PathView:
    path: LearningPath; revision: int; reason: str; diff: PathDiff | None; progress: Progress
    sessions: int                        # sessions(progress.remaining_minutes, daily minutes)

def refresh_path(session: Session, profile: Profile, *, force: bool = False) -> PathView
```

1. A profile without a goal raises `ReceiptsError(f"{handle} has no goal yet.", hint)`, with the
   hint `"Run receipts profile goal set GOAL; receipts goals lists them."`. `change_gap` raises
   the same (architecture §6). From S5b, `require_goal(profile) -> Goal` is public in
   `service/planning.py`, so `verify` can check the goal before it scans.
2. Compute the gap with the stored overrides, plan the path, and build its `PlanInputs`.
3. Read the current revision. Save a new one when there is none, when its fingerprint differs from
   the new inputs', when its step keys differ from the new path's (in order), or when `force` is
   set. Its reason is `describe_change(current.inputs if current else None, inputs, graph)`,
   except when the fingerprints match and the step keys differ: then it is
   `"the planner changed"`, because a new version of receipts can plan the same inputs
   differently. The new revision's diff is `path_diff(current's step keys, path, receipts)`; the
   first revision has no diff.
4. Otherwise the view takes the current revision's number and reason, with no diff.
5. The view always shows the path just planned, whose step keys match the current revision's.
   `progress` uses the profile's daily minutes and `session.today`. In S4, `path_diff` and
   `progress` get no receipts. From S5b, both get the profile's stored receipts, as
   `view_receipts(session.store.receipts.list_for(profile.id))` (architecture §5), read once.

`path` calls it in S4. From S5b, `verify`, `next`, `status`, `receipt`, `claim` and `skip` call it
too, and each prints the revision panel when the view has a diff: `verify` after its scan line and
warnings, the others first, as `path` does (architecture §6). So whichever command runs first
after a change saves the revision and prints its diff once.
