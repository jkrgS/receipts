import pytest

from receipts.catalog.loader import CatalogError, build_catalog
from receipts.domain.skills import SkillGraph


def goal_with(*lines: str, key: str = "demo") -> str:
    """A roles.toml with one goal, whose lines come after the key."""
    head = f'[[goal]]\nkey = "{key}"\nkind = "role"\ntitle = "Demo goal"\n'
    return head + "\n".join(lines) + "\n"


TARGETS = '[goal.targets]\n"Python" = 3\n'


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
        (goal_with(TARGETS, key="lead-"), "roles.toml: goal.0.key: "),
        (goal_with(TARGETS, key="python_backend"), "roles.toml: goal.0.key: "),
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


def test_a_validation_error_in_roles_names_every_field_at_fault(graph: SkillGraph) -> None:
    roles = goal_with('[goal.targets]\n"Python" = 9\n"Docker" = 0', key="Bad_Key")

    with pytest.raises(CatalogError) as caught:
        build_catalog(graph, roles, "", "v1")

    message = caught.value.message
    assert all(
        path in message
        for path in ("goal.0.key:", "goal.0.targets.Python:", "goal.0.targets.Docker:")
    )
