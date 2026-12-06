import pytest

from receipts.domain.catalog import Catalog, Requirement, StepTemplate, generic_step
from receipts.domain.skills import Skill

NODE = Skill(11, "Node.js", "nodejs", None)


def make_template(skill: Skill, level: int, key: str) -> StepTemplate:
    """Build a curated template with placeholder text."""
    return StepTemplate(
        skill.id, level, key, key.title(), "Do it.", "Build it.", 30, ("a", "b", "c"), (), True
    )


def test_a_requirement_needs_one_hit_of_any_symbol_by_default() -> None:
    requirement = Requirement("fastapi.route")

    assert (requirement.min_hits, requirement.symbol) == (1, None)


def test_the_generic_step_fills_every_field_from_the_skill_and_level() -> None:
    assert generic_step(NODE, 2) == StepTemplate(
        skill_id=11,
        level=2,
        key="practice-l2",
        title="Node.js: Working practice",
        objective="Reach Working level in Node.js.",
        task=(
            "Build a small exercise that uses Node.js and commit it. Then write "
            "learning/nodejs/level-2.md (at least 120 words): what you built, "
            "two Node.js concepts it uses, and one thing that surprised you."
        ),
        minutes=90,
        rubric=(
            "Describes something concrete that was built",
            "Names at least two Node.js concepts correctly",
            "Reflects on a difficulty or a surprise",
        ),
        proof=(Requirement("notes.level_note", 1, "nodejs/level-2"),),
        curated=False,
    )


@pytest.mark.parametrize(
    ("level", "title", "minutes"),
    [
        pytest.param(1, "Node.js: Basics practice", 60, id="basics"),
        pytest.param(2, "Node.js: Working practice", 90, id="working"),
        pytest.param(3, "Node.js: Practitioner practice", 120, id="practitioner"),
        pytest.param(4, "Node.js: Advanced practice", 180, id="advanced"),
        pytest.param(5, "Node.js: Expert practice", 240, id="expert"),
    ],
)
def test_the_generic_step_names_and_sizes_each_level(level: int, title: str, minutes: int) -> None:
    step = generic_step(NODE, level)

    assert (step.key, step.title, step.minutes) == (f"practice-l{level}", title, minutes)


@pytest.mark.parametrize("level", [pytest.param(0, id="zero"), pytest.param(6, id="six")])
def test_the_generic_step_rejects_a_level_outside_1_to_5(level: int) -> None:
    with pytest.raises(ValueError, match=f"^level must be 1 to 5, not {level}$"):
        generic_step(NODE, level)


def test_a_catalog_without_steps_has_none_by_default() -> None:
    assert Catalog("v1", (), ()).steps == {}


def test_templates_return_the_curated_ones_in_file_order() -> None:
    first, second = make_template(NODE, 1, "first"), make_template(NODE, 1, "second")
    catalog = Catalog("v1", (), (), {(NODE.id, 1): (first, second)})

    assert catalog.templates(NODE, 1) == (first, second)


@pytest.mark.parametrize(
    ("skill_id", "level"),
    [
        pytest.param(11, 2, id="another-level"),
        pytest.param(12, 1, id="another-skill"),
    ],
)
def test_templates_fall_back_to_the_generic_step(skill_id: int, level: int) -> None:
    catalog = Catalog("v1", (), (), {(NODE.id, 1): (make_template(NODE, 1, "first"),)})
    skill = Skill(skill_id, "Node.js", "nodejs", None)

    assert catalog.templates(skill, level) == (generic_step(skill, level),)
