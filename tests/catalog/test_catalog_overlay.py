from receipts.domain.catalog import Catalog
from receipts.domain.profile import GoalKind
from receipts.domain.skills import SkillGraph
from tests.catalog.prose import is_one_sentence

GOALS = [
    ("python-backend", GoalKind.ROLE, "Python backend engineer"),
    ("ai-engineer-python", GoalKind.ROLE, "AI engineer (Python)"),
    ("data-engineer", GoalKind.ROLE, "Data engineer"),
    ("typescript-fullstack", GoalKind.ROLE, "Full-stack TypeScript"),
    ("platform-engineer", GoalKind.ROLE, "Platform engineer"),
    ("rag-chatbot", GoalKind.PROJECT, "A RAG chatbot over your docs"),
    ("rest-api-service", GoalKind.PROJECT, "A REST API with auth and a database"),
    ("data-pipeline", GoalKind.PROJECT, "A data pipeline from files into PostgreSQL"),
    ("cached-api", GoalKind.PROJECT, "An API with a Redis cache"),
    ("cli-tool", GoalKind.PROJECT, "A command-line tool with tests and CI"),
    ("llm-assistant", GoalKind.PROJECT, "An LLM assistant behind an API"),
    ("containerized-service", GoalKind.PROJECT, "A containerized service with CI"),
]

TARGETS = {
    "python-backend": "Python 3, FastAPI 3, REST API 3, SQL 2, PostgreSQL 2, Automation Testing 2,"
    " Docker 2, Git 2, GitHub Actions 1, JWT 1, Redis 1",
    "ai-engineer-python": "Python 3, AI Engineering 3, OpenAI API 2, Prompt Engineering 2, RAG 2,"
    " LangChain 1, FastAPI 2, Docker 1, Git 2",
    "data-engineer": "Python 3, SQL 3, PostgreSQL 2, Pandas 3, Data Engineering 2, Docker 2, AWS 1,"
    " Git 2",
    "typescript-fullstack": "TypeScript 3, React.js 3, Node.js 3, Next.js 2, REST API 2,"
    " PostgreSQL 2, Jest 2, Docker 1, Git 2",
    "platform-engineer": "Linux 3, Bash 2, Docker 3, Kubernetes 2, Terraform 2, GitHub Actions 3,"
    " AWS 2, Grafana 1, Git 3",
    "rag-chatbot": "Python 2, AI Engineering 2, RAG 3, OpenAI API 2, FastAPI 2, Docker 1",
    "rest-api-service": "REST API 3, FastAPI 2, Python 2, SQL 2, PostgreSQL 2, JWT 2,"
    " Automation Testing 2, Docker 1",
    "data-pipeline": "Python 2, Pandas 2, SQL 2, PostgreSQL 2, Automation Testing 1, Git 1",
    "cached-api": "Python 2, FastAPI 2, REST API 2, Redis 1, Automation Testing 2, Docker 1",
    "cli-tool": "Python 3, Automation Testing 2, SQLite 1, Git 2, GitHub Actions 2",
    "llm-assistant": "Python 2, AI Engineering 2, OpenAI API 1, FastAPI 2, REST API 1,"
    " Automation Testing 1",
    "containerized-service": "Docker 2, GitHub Actions 2, Git 2, Python 2, FastAPI 1,"
    " Automation Testing 2",
}

PAIRS = [
    ("Express.js", "FastAPI", 0.35),
    ("Express.js", "Flask", 0.40),
    ("Express.js", "Nest.js", 0.35),
    ("Jest", "Automation Testing", 0.40),
    ("TypeScript", "Python", 0.25),
    ("JavaScript", "Python", 0.20),
    ("MySQL", "PostgreSQL", 0.50),
    ("PostgreSQL", "MySQL", 0.50),
    ("SQLite", "PostgreSQL", 0.30),
    ("Flask", "FastAPI", 0.45),
    ("Django", "FastAPI", 0.30),
    ("Laravel", "Django", 0.35),
    ("React.js", "Vue.js", 0.40),
    ("Vue.js", "React.js", 0.35),
    ("Angular", "React.js", 0.25),
    ("Java", "Kotlin", 0.45),
    ("C#", "Java", 0.40),
    ("Java", "C#", 0.40),
    ("Jenkins", "GitHub Actions", 0.35),
    ("GitLab", "GitHub Actions", 0.40),
    ("AWS", "Azure", 0.35),
    ("AWS", "Google Cloud", 0.35),
    ("Cypress", "Playwright", 0.50),
    ("Selenium", "Playwright", 0.40),
]


def test_the_packaged_goals_are_the_set_in_file_order(catalog: Catalog) -> None:
    assert [(goal.key, goal.kind, goal.title) for goal in catalog.goals] == GOALS


def test_the_packaged_goals_have_the_specified_targets(catalog: Catalog, graph: SkillGraph) -> None:
    def format_targets(targets: dict[int, int]) -> str:
        """Write targets as `Name level, ...`, in order."""
        return ", ".join(f"{graph[skill_id].name} {level}" for skill_id, level in targets.items())

    assert {goal.key: format_targets(dict(goal.targets)) for goal in catalog.goals} == TARGETS


def test_the_packaged_aliases_find_their_goals(catalog: Catalog, graph: SkillGraph) -> None:
    assert catalog.goal("fastapi developer", graph).key == "python-backend"
    assert catalog.goal("SRE", graph).key == "platform-engineer"
    assert catalog.goal("crud api", graph).key == "rest-api-service"
    assert catalog.goal("csv to postgres", graph).key == "data-pipeline"
    assert catalog.goal("redis cache", graph).key == "cached-api"
    assert catalog.goal("python cli", graph).key == "cli-tool"
    assert catalog.goal("ai assistant", graph).key == "llm-assistant"
    assert catalog.goal("dockerized service", graph).key == "containerized-service"


def test_the_packaged_analogues_are_the_v1_pairs_in_file_order(
    catalog: Catalog, graph: SkillGraph
) -> None:
    pairs = [
        (graph[a.from_skill].name, graph[a.to_skill].name, a.discount) for a in catalog.analogues
    ]

    assert pairs == PAIRS


def test_every_packaged_note_is_one_sentence_under_140_characters(catalog: Catalog) -> None:
    for analogue in catalog.analogues:
        assert 0 < len(analogue.note) < 140, analogue.note
        assert is_one_sentence(analogue.note), analogue.note


def test_the_notes_in_the_demo_are_the_specified_ones(catalog: Catalog, graph: SkillGraph) -> None:
    notes = {(graph[a.from_skill].name, graph[a.to_skill].name): a.note for a in catalog.analogues}

    assert notes["TypeScript", "Python"] == (
        "Typed code, modules and async/await carry over; Python adds indentation-based blocks,"
        " duck typing and its own tooling."
    )
    assert notes["Express.js", "FastAPI"] == (
        "Routing and middleware map directly; FastAPI adds type-driven validation and"
        " dependency injection."
    )
    assert notes["Jest", "Automation Testing"] == (
        "Test structure, assertions and mocks carry over; pytest adds fixtures, parametrize and"
        " plain assert statements."
    )
    assert notes["MySQL", "PostgreSQL"] == (
        "SQL, indexes and transactions carry over; Postgres adds stricter types, JSONB,"
        " RETURNING and its own tooling."
    )
