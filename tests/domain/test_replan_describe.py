from typing import Any

import pytest

from receipts.domain.replan import describe_change
from receipts.domain.skills import SkillGraph
from tests.domain.replans import make_inputs

OLD: dict[str, Any] = {
    "added": {"Redis": 1, "Docker": 2},
    "removed": ("Git",),
    "levels": {"Python": 2, "SQL": 2},
}


def test_first_plan_has_no_previous_inputs(graph: SkillGraph) -> None:
    assert describe_change(None, make_inputs(graph, **OLD), graph) == "first plan"


def test_unchanged_inputs_are_a_replan_on_request(graph: SkillGraph) -> None:
    same = make_inputs(graph, **OLD)

    assert describe_change(same, make_inputs(graph, **OLD), graph) == "replanned on request"


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        pytest.param(
            {"goal_key": "ai-engineer-python", "goal_title": "AI engineer (Python)"},
            "goal changed to AI engineer (Python)",
            id="goal-changed",
        ),
        pytest.param(
            {"targets": {"Python": 2, "Redis": 2}},
            "the goal's skills changed",
            id="same-key-other-targets",
        ),
        pytest.param(
            {"added": {"Redis": 1, "Docker": 2, "Kubernetes": 1}}, "added Kubernetes", id="added"
        ),
        pytest.param(
            {"added": {"Redis": 1, "Docker": 3}}, "Docker target set to 3", id="retargeted"
        ),
        pytest.param({"added": {"Redis": 1}}, "no longer adding Docker", id="no-longer-adding"),
        pytest.param({"removed": ("Git", "JWT")}, "removed JWT", id="removed"),
        pytest.param({"removed": ()}, "brought back Git", id="brought-back"),
        pytest.param({"levels": {"Python": 3, "SQL": 2}}, "Python level set to 3", id="level-set"),
        pytest.param(
            {"levels": {"Python": 2, "SQL": 2, "Jest": 3}}, "Jest level set to 3", id="skill-gained"
        ),
        pytest.param({"levels": {"Python": 2}}, "SQL dropped from your skills", id="skill-dropped"),
        pytest.param({"version": "v2"}, "the catalog changed", id="catalog-changed"),
    ],
)
def test_describe_change_names_each_kind_of_change(
    graph: SkillGraph, change: dict[str, Any], expected: str
) -> None:
    new = make_inputs(graph, **{**OLD, **change})

    assert describe_change(make_inputs(graph, **OLD), new, graph) == expected


def test_describe_change_lists_the_kinds_in_order(graph: SkillGraph) -> None:
    old = make_inputs(
        graph,
        added={"Redis": 1, "Docker": 2, "JWT": 1},
        removed=("Git",),
        levels={"Python": 2, "AWS": 3},
    )
    new = make_inputs(
        graph,
        goal_key="ai-engineer-python",
        goal_title="AI engineer (Python)",
        added={"Kubernetes": 1, "Docker": 3, "JWT": 1},
        removed=("GitHub Actions",),
        levels={"Python": 3},
        version="v2",
    )

    assert describe_change(old, new, graph) == (
        "goal changed to AI engineer (Python); added Kubernetes; Docker target set to 3; "
        "no longer adding Redis; removed GitHub Actions; brought back Git; "
        "AWS dropped from your skills; Python level set to 3; the catalog changed"
    )


def test_describe_change_orders_skills_by_casefolded_name(graph: SkillGraph) -> None:
    old = make_inputs(graph)
    new = make_inputs(graph, added={"Redis": 1, "jQuery": 1, "Docker": 1})

    assert describe_change(old, new, graph) == "added Docker; added jQuery; added Redis"


def test_describe_change_merges_level_changes_and_dropped_skills_by_name(
    graph: SkillGraph,
) -> None:
    old = make_inputs(graph, levels={"Python": 2, "AWS": 3, "SQL": 1})
    new = make_inputs(graph, levels={"Python": 3, "Jest": 2, "SQL": 1})

    assert describe_change(old, new, graph) == (
        "AWS dropped from your skills; Jest level set to 2; Python level set to 3"
    )


def test_a_new_goal_key_names_the_goal_not_its_skills(graph: SkillGraph) -> None:
    old = make_inputs(graph, targets={"Python": 2})
    new = make_inputs(graph, goal_key="own:x", goal_title="x", targets={"Redis": 2})

    assert describe_change(old, new, graph) == "goal changed to x"


def test_the_same_targets_in_another_order_are_no_change(graph: SkillGraph) -> None:
    old = make_inputs(graph, targets={"Python": 2, "Redis": 2})
    new = make_inputs(graph, targets={"Redis": 2, "Python": 2})

    assert describe_change(old, new, graph) == "replanned on request"
