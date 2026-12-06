import pytest

from receipts.catalog.loader import CatalogError, build_catalog
from receipts.domain.skills import SkillGraph


def make_roles_toml(*lines: str, key: str = "demo", kind: str | None = "role") -> str:
    """Build a roles.toml with one goal; no kind line when `kind` is None."""
    kind_line = f'kind = "{kind}"\n' if kind is not None else ""
    head = f'[[goal]]\nkey = "{key}"\n{kind_line}title = "Demo goal"\n'
    return head + "\n".join(lines) + "\n"


TARGETS = '[goal.targets]\n"Python" = 3\n'


@pytest.mark.parametrize(
    ("roles", "message"),
    [
        pytest.param("[[goal]", "roles.toml: ", id="bad-toml"),
        pytest.param(
            make_roles_toml('color = "blue"', TARGETS),
            "roles.toml: goal.0.color: Extra inputs",
            id="extra-field",
        ),
        pytest.param(
            make_roles_toml(TARGETS, kind=None),
            "roles.toml: goal.0.kind: Field required",
            id="kind-missing",
        ),
        pytest.param(
            make_roles_toml(TARGETS, kind="stack"), "roles.toml: goal.0.kind: ", id="kind-stack"
        ),
        pytest.param(
            make_roles_toml(TARGETS, key="Python_Backend"),
            "roles.toml: goal.0.key: ",
            id="key-uppercase",
        ),
        pytest.param(
            make_roles_toml(TARGETS, key="-lead"),
            "roles.toml: goal.0.key: ",
            id="key-leading-hyphen",
        ),
        pytest.param(
            make_roles_toml(TARGETS, key="lead-"),
            "roles.toml: goal.0.key: ",
            id="key-trailing-hyphen",
        ),
        pytest.param(
            make_roles_toml(TARGETS, key="python_backend"),
            "roles.toml: goal.0.key: ",
            id="key-underscore",
        ),
        pytest.param(
            make_roles_toml(), "roles.toml: goal.0.targets: Field required", id="no-targets-table"
        ),
        pytest.param(
            make_roles_toml("[goal.targets]"), "roles.toml: goal.0.targets: ", id="empty-targets"
        ),
        pytest.param(
            make_roles_toml('[goal.targets]\n"Python" = 0'),
            "roles.toml: goal.0.targets.Python: ",
            id="level-zero",
        ),
        pytest.param(
            make_roles_toml('[goal.targets]\n"Python" = 6'),
            "roles.toml: goal.0.targets.Python: ",
            id="level-six",
        ),
        pytest.param(
            make_roles_toml('[goal.targets]\n"Cobol" = 3'),
            "roles.toml: goal 'demo': 'Cobol' is not a skill",
            id="target-unknown-skill",
        ),
        pytest.param(
            make_roles_toml('aliases = ["Demo Alias"]', TARGETS),
            "roles.toml: goal 'demo': alias 'Demo Alias' must be lowercase and trimmed",
            id="alias-uppercase",
        ),
        pytest.param(
            make_roles_toml('aliases = [" demo alias"]', TARGETS),
            "roles.toml: goal 'demo': alias ' demo alias' must be lowercase and trimmed",
            id="alias-padded",
        ),
        pytest.param(
            make_roles_toml('aliases = ["alias", "alias"]', TARGETS),
            "roles.toml: goal 'demo': 'alias' repeats a goal key, title or alias",
            id="alias-twice-in-a-goal",
        ),
        pytest.param(
            make_roles_toml('aliases = ["demo"]', TARGETS),
            "roles.toml: goal 'demo': 'demo' repeats a goal key, title or alias",
            id="alias-equals-key",
        ),
        pytest.param(
            make_roles_toml('aliases = ["demo goal"]', TARGETS),
            "roles.toml: goal 'demo': 'demo goal' repeats a goal key, title or alias",
            id="alias-equals-title",
        ),
        pytest.param(
            make_roles_toml(TARGETS) + make_roles_toml(TARGETS),
            "roles.toml: goal 'demo': 'demo' repeats a goal key, title or alias",
            id="key-repeated-across-goals",
        ),
        pytest.param(
            make_roles_toml(TARGETS) + make_roles_toml(TARGETS, key="other"),
            "roles.toml: goal 'other': 'demo goal' repeats a goal key, title or alias",
            id="title-repeated-across-goals",
        ),
        pytest.param(
            make_roles_toml('aliases = ["shared"]', TARGETS)
            + make_roles_toml('aliases = ["shared"]', TARGETS, key="other").replace(
                "Demo goal", "Other goal"
            ),
            "roles.toml: goal 'other': 'shared' repeats a goal key, title or alias",
            id="alias-repeated-across-goals",
        ),
        pytest.param(
            make_roles_toml('aliases = ["fastapi"]', TARGETS),
            "roles.toml: goal 'demo': 'fastapi' also names a skill",
            id="alias-names-a-skill",
        ),
        pytest.param(
            make_roles_toml(TARGETS).replace("Demo goal", "Docker"),
            "roles.toml: goal 'demo': 'docker' also names a skill",
            id="title-names-a-skill",
        ),
        pytest.param(
            make_roles_toml(TARGETS, key="python"),
            "roles.toml: goal 'python': 'python' also names a skill",
            id="key-names-a-skill",
        ),
    ],
)
def test_build_catalog_rejects_roles(graph: SkillGraph, roles: str, message: str) -> None:
    with pytest.raises(CatalogError) as caught:
        build_catalog(graph, roles, "", "v1")

    assert message in caught.value.message
    assert caught.value.hint is None


def test_a_validation_error_in_roles_names_every_field_at_fault(graph: SkillGraph) -> None:
    roles = make_roles_toml('[goal.targets]\n"Python" = 9\n"Docker" = 0', key="Bad_Key")

    with pytest.raises(CatalogError) as caught:
        build_catalog(graph, roles, "", "v1")

    message = caught.value.message
    assert all(
        path in message
        for path in ("goal.0.key:", "goal.0.targets.Python:", "goal.0.targets.Docker:")
    )
