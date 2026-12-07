import pytest

from receipts.catalog.loader import CatalogError, build_catalog
from receipts.domain.skills import SkillGraph
from tests.catalog.steps import FILE, HEAD, STEP, edit_step

BLANK = "String should have at least 1 character"
PATTERN = "String should match pattern"


@pytest.mark.parametrize(
    ("name", "text", "message"),
    [
        pytest.param(
            "fastapi.toml", "skill = [", "steps/fastapi.toml: Invalid value", id="bad-toml"
        ),
        pytest.param(
            "fastapi.toml", HEAD, "steps/fastapi.toml: step: Field required", id="no-step"
        ),
        pytest.param(
            "fastapi.toml",
            HEAD + "step = []",
            "steps/fastapi.toml: step: Tuple should have at least 1 item after validation, not 0",
            id="empty-step-list",
        ),
        pytest.param(
            "fastapi.toml",
            "surprise = 1\n" + FILE,
            "steps/fastapi.toml: surprise: Extra inputs are not permitted",
            id="unknown-file-key",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step("minutes = 75", "minutes = 75\ncolor = 1"),
            "steps/fastapi.toml: step.0.color: Extra inputs are not permitted",
            id="unknown-step-key",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step("level = 3", "level = 0"),
            "steps/fastapi.toml: step.0.level: Input should be greater than or equal to 1",
            id="level-below-1",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step("level = 3", "level = 6"),
            "steps/fastapi.toml: step.0.level: Input should be less than or equal to 5",
            id="level-above-5",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step('"depends-and-routers"', '"Depends_And"'),
            f"steps/fastapi.toml: step.0.key: {PATTERN}",
            id="key-not-kebab-case",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step('title = "Dependencies and routers"', 'title = "  "'),
            f"steps/fastapi.toml: step.0.title: {BLANK}",
            id="blank-title",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step(
                'objective = "Share resources across routes with dependency injection."',
                'objective = ""',
            ),
            f"steps/fastapi.toml: step.0.objective: {BLANK}",
            id="blank-objective",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step('task = "Add a dependency and use it in two routes."', 'task = " "'),
            f"steps/fastapi.toml: step.0.task: {BLANK}",
            id="blank-task",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step("minutes = 75", "minutes = 9"),
            "steps/fastapi.toml: step.0.minutes: Input should be greater than or equal to 10",
            id="minutes-below-10",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step('"A dependency is injected", ', ""),
            "steps/fastapi.toml: step.0.rubric: Tuple should have at least 3 items after"
            " validation, not 2",
            id="rubric-of-two",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step('"Routes live in a router"]', '"Routes live in a router", "More"]'),
            "steps/fastapi.toml: step.0.rubric: Tuple should have at most 3 items after"
            " validation, not 4",
            id="rubric-of-four",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step('"The dependency cleans up"', '" "'),
            f"steps/fastapi.toml: step.0.rubric.1: {BLANK}",
            id="blank-rubric-item",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step(
                'proof = [{ detector = "fastapi.depends", min_hits = 2 },'
                ' { detector = "fastapi.router" }]',
                "proof = []",
            ),
            "steps/fastapi.toml: step.0.proof: Tuple should have at least 1 item after"
            " validation, not 0",
            id="empty-proof",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step('"fastapi.depends"', '"fastapi"'),
            f"steps/fastapi.toml: step.0.proof.0.detector: {PATTERN}",
            id="detector-without-a-dot",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step('"fastapi.router"', '"FastAPI.router"'),
            f"steps/fastapi.toml: step.0.proof.1.detector: {PATTERN}",
            id="detector-not-lowercase",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step("min_hits = 2", "min_hits = 0"),
            "steps/fastapi.toml: step.0.proof.0.min_hits: Input should be greater than or equal"
            " to 1",
            id="min-hits-below-1",
        ),
        pytest.param(
            "fastapi.toml",
            edit_step('"fastapi.router"', '"fastapi.router", symbol = " "'),
            f"steps/fastapi.toml: step.0.proof.1.symbol: {BLANK}",
            id="blank-symbol",
        ),
        pytest.param(
            "fastapi.toml",
            'skill = "Cobol"\n' + STEP,
            "steps/fastapi.toml: skill: 'Cobol' is not a skill",
            id="unknown-skill",
        ),
        pytest.param(
            "python.toml",
            FILE,
            "steps/python.toml: skill: 'FastAPI' belongs in fastapi.toml",
            id="file-named-after-another-skill",
        ),
        pytest.param(
            "fastapi.toml",
            FILE + STEP.replace('title = "Dependencies', 'title = "Second Dependencies'),
            "steps/fastapi.toml: 'Second Dependencies and routers' repeats the step key"
            " 'depends-and-routers'",
            id="repeated-step-key",
        ),
    ],
)
def test_build_catalog_rejects_steps(graph: SkillGraph, name: str, text: str, message: str) -> None:
    with pytest.raises(CatalogError) as caught:
        build_catalog(graph, "", "", {name: text}, "v1")

    assert message in caught.value.message
    assert caught.value.hint is None
