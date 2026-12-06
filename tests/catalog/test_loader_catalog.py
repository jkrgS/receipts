from receipts.catalog.loader import build_catalog
from receipts.domain.catalog import Analogue, GoalTemplate, Requirement, StepTemplate
from receipts.domain.profile import GoalKind
from receipts.domain.skills import SkillGraph
from tests.catalog.steps import FILE, STEP, edit_step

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
    catalog = build_catalog(graph, ROLES, TRANSFER, {}, "v1")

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
    catalog = build_catalog(graph, "", "", {}, "v1")

    assert (catalog.goals, catalog.analogues) == ((), ())


def test_build_catalog_groups_curated_steps_by_skill_and_level_in_file_order(
    graph: SkillGraph,
) -> None:
    second = STEP.replace("depends-and-routers", "second").replace("Dependencies and", "Second")
    other_level = edit_step("level = 3", "level = 1")
    steps = {"fastapi.toml": FILE + second, "python.toml": other_level.replace("FastAPI", "Python")}

    catalog = build_catalog(graph, "", "", steps, "v1")

    fastapi, python = graph.resolve("FastAPI").id, graph.resolve("Python").id
    assert list(catalog.steps) == [(fastapi, 3), (python, 1)]
    assert [template.key for template in catalog.steps[fastapi, 3]] == [
        "depends-and-routers",
        "second",
    ]
    assert catalog.steps[python, 1][0].skill_id == python


def test_build_catalog_turns_a_step_into_a_curated_template(graph: SkillGraph) -> None:
    catalog = build_catalog(graph, "", "", {"fastapi.toml": FILE}, "v1")

    fastapi = graph.resolve("FastAPI").id
    assert catalog.steps[fastapi, 3] == (
        StepTemplate(
            fastapi,
            3,
            "depends-and-routers",
            "Dependencies and routers",
            "Share resources across routes with dependency injection.",
            "Add a dependency and use it in two routes.",
            75,
            ("A dependency is injected", "The dependency cleans up", "Routes live in a router"),
            (Requirement("fastapi.depends", 2), Requirement("fastapi.router", 1, None)),
            curated=True,
        ),
    )
