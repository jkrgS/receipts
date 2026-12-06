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

- `slug(name)`: special cases first: `{"C#": "csharp", "C++": "cpp", ".NET": "dotnet",
  ".NET Core": "dotnet-core"}`. Otherwise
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
  - alias keys are lowercase, and none equals a skill's slug or casefolded name;
  - prerequisites have no cycle: `graphlib.TopologicalSorter(...).prepare()` raises `CycleError`,
    and the message lists the cycle's skill names.

## 2. Catalog overlay (`data/catalog/*.toml`, validated with Pydantic in `catalog/loader.py`)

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
    version: str                         # see "Version" below; part of the path fingerprint (§6)
    goals: tuple[GoalTemplate, ...]      # roles.toml order
    analogues: tuple[Analogue, ...]      # transfer.toml order
    steps: Mapping[tuple[int, int], tuple[StepTemplate, ...]]   # S3: (skill_id, level) → curated, in file order
    def goal(self, text: str, graph: SkillGraph) -> Goal                       # §3
    def templates(self, skill: Skill, level: int) -> tuple[StepTemplate, ...]   # S3: curated, else (generic_step(skill, level),)
```

S2 builds `Catalog` without `steps` and `templates()`. S3 adds them, together with the step files,
`Requirement`, `StepTemplate` and `generic_step()`.

`catalog/loader.py` holds two pure builders and two cached loaders:

```python
def build_graph(skills_json: str, edges_toml: str) -> SkillGraph
def build_catalog(graph: SkillGraph, roles_toml: str, transfer_toml: str, version: str) -> Catalog
@functools.cache
def load_graph() -> SkillGraph           # reads importlib.resources.files("receipts") / "data"
@functools.cache
def load_catalog() -> Catalog            # uses load_graph()
```

Tests reach every `CatalogError` through the builders, with small inputs. The TOML is parsed with
`tomllib` and validated by Pydantic models with `ConfigDict(extra="forbid", frozen=True)`, kept in
the private module `catalog/_schema.py`. A `ValidationError` becomes a `CatalogError` that names
the file and each field path
at fault. `CatalogError` subclasses `ReceiptsError` and has no hint: packaged data isn't the user's
to fix.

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

The v1 set, in file order:

| Key | Kind | Title | Aliases | Targets |
|---|---|---|---|---|
| `python-backend` | role | Python backend engineer | python backend, backend python, fastapi developer | as above |
| `ai-engineer-python` | role | AI engineer (Python) | ai engineer, llm engineer, python ai engineer | Python 3, AI Engineering 3, OpenAI API 2, Prompt Engineering 2, RAG 2, LangChain 1, FastAPI 2, Docker 1, Git 2 |
| `data-engineer` | role | Data engineer | etl engineer, data pipeline engineer | Python 3, SQL 3, PostgreSQL 2, Pandas 3, Data Engineering 2, Docker 2, AWS 1, Git 2 |
| `typescript-fullstack` | role | Full-stack TypeScript | fullstack typescript, full stack typescript, typescript fullstack | TypeScript 3, React.js 3, Node.js 3, Next.js 2, REST API 2, PostgreSQL 2, Jest 2, Docker 1, Git 2 |
| `platform-engineer` | role | Platform engineer | devops engineer, sre, infrastructure engineer | Linux 3, Bash 2, Docker 3, Kubernetes 2, Terraform 2, GitHub Actions 3, AWS 2, Grafana 1, Git 3 |
| `rag-chatbot` | project | A RAG chatbot over your docs | rag chatbot, docs chatbot | Python 2, AI Engineering 2, RAG 3, OpenAI API 2, FastAPI 2, Docker 1 |
| `rest-api-service` | project | A REST API with auth and a database | rest api service, api with auth, crud api | REST API 3, FastAPI 2, Python 2, SQL 2, PostgreSQL 2, JWT 2, Automation Testing 2, Docker 1 |

The loader checks that keys are lowercase kebab-case (`[a-z0-9]+(-[a-z0-9]+)*`) and aliases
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
task = "Add a get_session dependency that yields a database session, use it in two routes through Depends, and move those routes into an APIRouter that the app includes."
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

| Skill | L | Key | Title | Proof | Min |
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

Every curated step gets real prose for `objective`, `task` (concrete and buildable in its minutes)
and a 3-item `rubric`, in the style of the FastAPI example.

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
3. Otherwise `UnknownGoalError(text: str, suggestions: Sequence[str])`, a `ReceiptsError` that
   keeps both as attributes, `suggestions` as a tuple. The suggestions are
   `difflib.get_close_matches(key, candidates, n=3, cutoff=0.6)`, where `key` is the casefolded
   text and the candidates are the goals' keys, casefolded titles and aliases, mapped back to goal
   keys, without duplicates. The message is `f"No goal matches '{text}'."`, and the hint
   `f"Did you mean {', '.join(suggestions)}? Run receipts goals to see them all."`, or
   `"Run receipts goals to see every goal, or use stack:<skill>."` when there are none. E7 later
   adds the LLM interpreter here.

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
3. **Items.** Every target above `profile.level(s)` gives a `GapItem` with `current =
   profile.level(s)` and the best transfer. Its `required_by` holds the recorded dependents, sorted
   by name, when the reason is PREREQUISITE, and is empty otherwise. The other targets go to
   `covered`, sorted by name.
4. **Best transfer.** The candidates are the analogues with `to == s` whose `from` skill is at
   level 3 or more in the profile. The effective discount is
   `min(0.6, base × {3: 1.0, 4: 1.15, 5: 1.3}[from_level])`. The highest wins; on a tie, the
   `from` skill whose name sorts first. `Transfer.discount` holds the effective discount,
   unrounded. It applies only to steps at levels 1 and 2 (§5): fundamentals transfer, depth
   doesn't.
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
    transfer: Transfer | None    # set when it reduced minutes
    depends_on: tuple[str, ...]

@dataclass(frozen=True, slots=True)
class LearningPath:
    goal: Goal; steps: tuple[Step, ...]
    @property
    def total_minutes(self) -> int: ...

def plan_path(gap: Gap, graph: SkillGraph, catalog: Catalog) -> LearningPath
```

**Generic steps.** `generic_step(skill, level)` covers any (skill, level) without a curated
template:

- `key = f"practice-l{level}"`
- `title = f"{name}: {LEVEL_NAMES[level]} practice"`
- `objective = f"Reach {LEVEL_NAMES[level]} level in {name}."`
- `task`: "Build a small exercise that uses {name} and commit it. Then write
  `learning/{slug}/level-{level}.md` (at least 120 words): what you built, two {name} concepts it
  uses, and one thing that surprised you."
- `minutes = {1: 60, 2: 90, 3: 120, 4: 180, 5: 240}[level]`
- `proof = (Requirement("notes.level_note", 1, f"{slug}/level-{level}"),)`
- rubric: "Describes something concrete that was built"; "Names at least two {name} concepts
  correctly"; "Reflects on a difficulty or a surprise".

**Steps.** For each gap item `(s, c, t)` and each level `c+1 … t`, take the catalog's templates for
that skill and level (curated, in file order), or the generic one. The minutes are
`max(10, round(template.minutes × (1 − discount)))` when a transfer exists and the level is 1 or 2.

**Dependencies:**

- Within a skill: the first step of level `L` depends on the last step of level `L−1`. Steps at the
  same level depend on the previous one.
- Across skills: for each prerequisite `p` of `s` that has steps in this path, every step of
  `(s, L)` depends on the last step of `p` at level `min(L, target_p)`. The rule is "a skill never
  outruns its foundation". The dependency is skipped if `p` already covers that level.

**Order: core first, in waves.**

- `wave(step) = level + (3 − min(target_of_skill, 3))`. A core skill (target 3 or more) starts in
  wave 1, a supporting skill (target 2) one wave later, and an extra (target 1) two waves later.
- Run `graphlib.TopologicalSorter` with `prepare()`, `get_ready()` and `done()`. Ready steps sit in
  a heap keyed by `(wave, level, reason_rank, -target, skill name, template index)`, where
  `reason_rank` is 0 for GOAL and ADDED and 1 for PREREQUISITE.
- The order is deterministic. A golden test pins Maya's path.

**Maya's golden path** (goal `python-backend`; profile TypeScript 4, JavaScript 4, Node.js 4,
Express.js 4, Jest 3, React.js 3, MySQL 3, SQL 2, Git 3, Docker 1):

| # | Step | Minutes | Transfer |
|---|---|---|---|
| 1 | Python 1 | 32 | TypeScript L4: −29% |
| 2 | FastAPI 1 | 27 | Express.js L4: −40% |
| 3 | REST API 1 | 40 | |
| 4 | Automation Testing 1 | 24 | Jest L3: −40% |
| 5 | PostgreSQL 1 | 22 | MySQL L3: −50% |
| 6 | Python 2 | 43 | TypeScript L4: −29% |
| 7 | FastAPI 2 | 36 | Express.js L4: −40% |
| 8 | REST API 2 | 45 | |
| 9 | GitHub Actions 1 | 40 | |
| 10 | JWT 1 | 45 | |
| 11 | Redis 1 | 40 | |
| 12 | Automation Testing 2 | 30 | Jest L3: −40% |
| 13 | Docker 2 | 60 | |
| 14 | PostgreSQL 2 | 30 | MySQL L3: −50% |
| 15 | Python 3 | 75 | |
| 16 | FastAPI 3 | 75 | |
| 17 | REST API 3 | 60 | |

The total is 724 minutes, so at 20 minutes a day the ETA is 37 days out. SQL and Git are covered.
Minutes use Python's `round`, which sends halves to the even number (45 × 0.5 = 22.5 → 22). The
percentages are the effective discounts, rounded for display (0.25 × 1.15 = 0.2875 → 29%). If the
implementation disagrees with this table, the implementer stops and flags it; the rule doesn't bend
to fit the code.

## 6. Progress and change (`domain/progress.py`)

```python
class Proof(StrEnum): CLAIMED, EVIDENCED, EXAMINED, DEFENDED, REJECTED
class StepState(StrEnum): TODO, NEXT, DONE, SKIPPED

@dataclass(frozen=True, slots=True)
class StepProgress:
    step: Step; state: StepState; proof: Proof | None; exam_pending: bool; note: str | None

@dataclass(frozen=True, slots=True)
class Progress:
    steps: tuple[StepProgress, ...]; next: StepProgress | None
    by_proof: Mapping[Proof, int]; done_minutes: int; remaining_minutes: int; eta: date | None
    proven_levels: Mapping[int, int]             # skill_id → highest level with every step ≥ evidenced

def progress(path: LearningPath, receipts: Mapping[str, ReceiptView], daily_minutes: int, today: date) -> Progress
def path_diff(old: LearningPath | None, new: LearningPath, receipts: Mapping[str, ReceiptView]) -> PathDiff
def eta(remaining_minutes: int, daily_minutes: int, today: date) -> date | None
def sessions(minutes: int, daily_minutes: int) -> int                # ceil
```

`ReceiptView` is a small protocol or dataclass with `proof`, `exam_pending`, `skipped_reason` and
`note`. It keeps `domain` free of `store`.

- **State.** A step is DONE when its receipt's proof is claimed, evidenced, examined or defended. It
  is SKIPPED when the receipt has a `skipped_reason`. REJECTED reopens it: the state is TODO with a
  note.
- **Next.** NEXT is the first TODO step, in path order, whose dependencies are all DONE or SKIPPED.
- **ETA.** `eta = today + ceil(remaining / daily_minutes) days`, or `None` when nothing remains.
  There is no calendar to break: missing a day only moves the ETA. `status` prints how far it moved
  since the last check, using the previous ETA stored in `settings`.
- **Path diff.** `PathDiff(added, removed, kept, carried)` matches steps by `key`. `carried` lists
  the added or kept steps that are already DONE through an existing receipt. That line answers
  "what happens if the path changes".
- **Replanning.** The service computes this fingerprint:

  ```python
  sha256(json.dumps([goal.key, targets, overrides, profile levels, catalog version], sort_keys=True))
  ```

  When it differs from the current path's fingerprint, `path`, `next`, `status` and `verify` save a
  new revision with a reason ("goal changed to …", "added Redis", "Python level set to 2") and
  print the diff once.
