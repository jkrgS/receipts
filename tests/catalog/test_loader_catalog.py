from receipts.catalog.loader import build_catalog
from receipts.domain.catalog import Analogue, GoalTemplate
from receipts.domain.profile import GoalKind
from receipts.domain.skills import SkillGraph

ROLES = """
[[goal]]
key = "python-backend"
kind = "role"
title = "Python backend engineer"
aliases = ["python backend", "fastapi developer"]

[goal.targets]
"Python" = 3
"FastAPI" = 2
"Docker" = 1

[[goal]]
key = "rag-chatbot"
kind = "project"
title = "A RAG chatbot"

[goal.targets]
"RAG" = 3
"""

TRANSFER = """
[[analogue]]
from = "Jest"
to = "Automation Testing"
discount = 0.4
note = "Test structure carries over."

[[analogue]]
from = "MySQL"
to = "PostgreSQL"
discount = 0.5
note = "SQL carries over."
"""


def test_build_catalog_turns_roles_and_transfer_into_domain_types(graph: SkillGraph) -> None:
    catalog = build_catalog(graph, ROLES, TRANSFER, "v1")

    ids = {name: graph.resolve(name).id for name in ("Python", "FastAPI", "Docker", "RAG")}
    assert catalog.version == "v1"
    assert catalog.goals == (
        GoalTemplate(
            "python-backend",
            GoalKind.ROLE,
            "Python backend engineer",
            ("python backend", "fastapi developer"),
            {ids["Python"]: 3, ids["FastAPI"]: 2, ids["Docker"]: 1},
        ),
        GoalTemplate("rag-chatbot", GoalKind.PROJECT, "A RAG chatbot", (), {ids["RAG"]: 3}),
    )
    assert list(catalog.goals[0].targets) == [ids["Python"], ids["FastAPI"], ids["Docker"]]
    assert catalog.analogues == (
        Analogue(
            graph.resolve("Jest").id,
            graph.resolve("Automation Testing").id,
            0.4,
            "Test structure carries over.",
        ),
        Analogue(
            graph.resolve("MySQL").id, graph.resolve("PostgreSQL").id, 0.5, "SQL carries over."
        ),
    )


def test_empty_files_give_an_empty_catalog(graph: SkillGraph) -> None:
    catalog = build_catalog(graph, "", "", "v1")

    assert (catalog.goals, catalog.analogues) == ((), ())
