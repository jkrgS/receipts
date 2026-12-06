import pytest

from receipts.catalog.loader import CatalogError, build_catalog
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


def goal_with(*lines: str, key: str = "demo") -> str:
    """A roles.toml with one goal, whose lines come after the key."""
    head = f'[[goal]]\nkey = "{key}"\nkind = "role"\ntitle = "Demo goal"\n'
    return head + "\n".join(lines) + "\n"


TARGETS = '[goal.targets]\n"Python" = 3\n'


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


@pytest.mark.parametrize(
    ("roles", "message"),
    [
        ("[[goal]", "roles.toml: "),
        (goal_with('color = "blue"', TARGETS), "roles.toml: goal.0.color: Extra inputs"),
        (
            goal_with('kind = "stack"', TARGETS).replace('kind = "role"\n', ""),
            "roles.toml: goal.0.kind: ",
        ),
        (goal_with(TARGETS, key="Python_Backend"), "roles.toml: goal.0.key: "),
        (goal_with(TARGETS, key="-lead"), "roles.toml: goal.0.key: "),
        (goal_with(), "roles.toml: goal.0.targets: Field required"),
        (goal_with("[goal.targets]"), "roles.toml: goal.0.targets: "),
        (goal_with('[goal.targets]\n"Python" = 0'), "roles.toml: goal.0.targets.Python: "),
        (goal_with('[goal.targets]\n"Python" = 6'), "roles.toml: goal.0.targets.Python: "),
        (
            goal_with('[goal.targets]\n"Cobol" = 3'),
            "roles.toml: goal 'demo': 'Cobol' is not a skill",
        ),
        (
            goal_with('aliases = ["Demo Alias"]', TARGETS),
            "roles.toml: goal 'demo': alias 'Demo Alias' must be lowercase and trimmed",
        ),
        (
            goal_with('aliases = [" demo alias"]', TARGETS),
            "roles.toml: goal 'demo': alias ' demo alias' must be lowercase and trimmed",
        ),
        (
            goal_with('aliases = ["alias", "alias"]', TARGETS),
            "roles.toml: goal 'demo': 'alias' repeats a goal key, title or alias",
        ),
        (
            goal_with('aliases = ["demo"]', TARGETS),
            "roles.toml: goal 'demo': 'demo' repeats a goal key, title or alias",
        ),
        (
            goal_with('aliases = ["demo goal"]', TARGETS),
            "roles.toml: goal 'demo': 'demo goal' repeats a goal key, title or alias",
        ),
        (
            goal_with(TARGETS) + goal_with(TARGETS),
            "roles.toml: goal 'demo': 'demo' repeats a goal key, title or alias",
        ),
        (
            goal_with(TARGETS) + goal_with(TARGETS, key="other"),
            "roles.toml: goal 'other': 'demo goal' repeats a goal key, title or alias",
        ),
        (
            goal_with('aliases = ["shared"]', TARGETS)
            + goal_with('aliases = ["shared"]', TARGETS, key="other").replace(
                "Demo goal", "Other goal"
            ),
            "roles.toml: goal 'other': 'shared' repeats a goal key, title or alias",
        ),
        (
            goal_with('aliases = ["fastapi"]', TARGETS),
            "roles.toml: goal 'demo': 'fastapi' also names a skill",
        ),
        (
            goal_with(TARGETS).replace("Demo goal", "Docker"),
            "roles.toml: goal 'demo': 'docker' also names a skill",
        ),
        (
            goal_with(TARGETS, key="python"),
            "roles.toml: goal 'python': 'python' also names a skill",
        ),
    ],
)
def test_build_catalog_rejects_roles(graph: SkillGraph, roles: str, message: str) -> None:
    with pytest.raises(CatalogError) as caught:
        build_catalog(graph, roles, "", "v1")

    assert message in caught.value.message
    assert caught.value.hint is None


def analogue(*lines: str) -> str:
    base = {"from": '"Jest"', "to": '"Automation Testing"', "discount": "0.4", "note": '"Ok."'}
    for line in lines:
        key = line.split(" = ")[0]
        base[key] = line.split(" = ", 1)[1]
    return "[[analogue]]\n" + "\n".join(f"{key} = {value}" for key, value in base.items()) + "\n"


@pytest.mark.parametrize(
    ("transfer", "message"),
    [
        ("[[analogue]", "transfer.toml: "),
        (analogue('color = "blue"'), "transfer.toml: analogue.0.color: Extra inputs"),
        (analogue("discount = 0"), "transfer.toml: analogue.0.discount: "),
        (analogue("discount = 1"), "transfer.toml: analogue.0.discount: "),
        (analogue("discount = 1.5"), "transfer.toml: analogue.0.discount: "),
        (analogue('note = ""'), "transfer.toml: analogue.0.note: "),
        (analogue('note = "  "'), "transfer.toml: analogue.0.note: "),
        (
            analogue('from = "Cobol"'),
            "transfer.toml: analogue Cobol -> Automation Testing: 'Cobol' is not a skill",
        ),
        (
            analogue('to = "Cobol"'),
            "transfer.toml: analogue Jest -> Cobol: 'Cobol' is not a skill",
        ),
        (
            analogue('to = "Jest"'),
            "transfer.toml: analogue Jest -> Jest: both ends are the same skill",
        ),
        (
            analogue() + analogue(),
            "transfer.toml: analogue Jest -> Automation Testing: the pair is listed twice",
        ),
    ],
)
def test_build_catalog_rejects_transfer(graph: SkillGraph, transfer: str, message: str) -> None:
    with pytest.raises(CatalogError) as caught:
        build_catalog(graph, "", transfer, "v1")

    assert message in caught.value.message
    assert caught.value.hint is None


def test_a_pair_may_run_both_ways(graph: SkillGraph) -> None:
    transfer = analogue('from = "MySQL"', 'to = "PostgreSQL"') + analogue(
        'from = "PostgreSQL"', 'to = "MySQL"'
    )

    assert len(build_catalog(graph, "", transfer, "v1").analogues) == 2
