from pathlib import Path

import pytest

from receipts.domain.gap import GapOverrides, compute_gap
from receipts.domain.profile import Profile
from receipts.domain.skills import SkillGraph, UnknownSkillError
from receipts.errors import ReceiptsError
from receipts.service.planning import change_gap
from receipts.service.profiles import load_profile, set_skill
from receipts.service.session import Session
from tests.domain.gaps import NO_OVERRIDES, make_overrides
from tests.service.maya import add_maya

KUBERNETES, GITHUB_ACTIONS = 88, 1183


def read_overrides(session: Session, profile: Profile) -> GapOverrides:
    """Return the overrides the store holds for the profile."""
    return session.store.overrides.get(profile.id)


def test_change_gap_without_flags_returns_the_gap_of_the_stored_overrides(
    session: Session, stored_maya: Profile, graph: SkillGraph
) -> None:
    gap = change_gap(session, stored_maya)

    assert stored_maya.goal is not None
    assert gap == compute_gap(stored_maya, stored_maya.goal, graph, session.catalog, NO_OVERRIDES)


def test_change_gap_stores_additions_and_removals_and_applies_them(
    session: Session, stored_maya: Profile, graph: SkillGraph
) -> None:
    gap = change_gap(session, stored_maya, add=["Kubernetes"], remove=["GitHub Actions"])

    overrides = make_overrides(graph, {"Kubernetes": 1}, ("GitHub Actions",))
    assert stored_maya.goal is not None
    assert gap == compute_gap(stored_maya, stored_maya.goal, graph, session.catalog, overrides)
    assert read_overrides(session, stored_maya) == GapOverrides(
        {KUBERNETES: 1}, frozenset({GITHUB_ACTIONS})
    )


def test_change_gap_keeps_the_overrides_for_the_next_call(
    session: Session, stored_maya: Profile
) -> None:
    first = change_gap(session, stored_maya, add=["Kubernetes"])

    assert change_gap(session, stored_maya) == first


@pytest.mark.parametrize(
    ("text", "name", "level"),
    [
        pytest.param("Kubernetes", "Kubernetes", 1, id="unknown-skill-starts-at-one"),
        pytest.param("Docker", "Docker", 2, id="one-above-the-profile"),
        pytest.param("Git", "Git", 4, id="one-above-a-practitioner"),
        pytest.param("Kubernetes:3", "Kubernetes", 3, id="explicit-level"),
        pytest.param("Docker:1", "Docker", 1, id="explicit-level-below-the-profile"),
        pytest.param("88", "Kubernetes", 1, id="skill-id"),
        pytest.param("88:2", "Kubernetes", 2, id="skill-id-with-level"),
        pytest.param("k8s:2", "Kubernetes", 2, id="alias-with-level"),
        pytest.param("Node.js:5", "Node.js", 5, id="dotted-name-with-level"),
    ],
)
def test_change_gap_reads_the_level_of_an_addition(
    session: Session, stored_maya: Profile, text: str, name: str, level: int
) -> None:
    change_gap(session, stored_maya, add=[text])

    assert read_overrides(session, stored_maya).added == {session.graph.resolve(name).id: level}


def test_change_gap_caps_the_default_level_at_five(session: Session, stored_maya: Profile) -> None:
    set_skill(session, stored_maya, "Redis", 5, 3)

    change_gap(session, load_profile(session, "maya"), add=["Redis"])

    assert read_overrides(session, stored_maya).added == {session.graph.resolve("Redis").id: 5}


@pytest.mark.parametrize(
    "level",
    [pytest.param("0", id="zero"), pytest.param("6", id="six"), pytest.param("12", id="twelve")],
)
def test_change_gap_rejects_a_level_outside_one_to_five(
    session: Session, stored_maya: Profile, level: str
) -> None:
    with pytest.raises(ReceiptsError) as failure:
        change_gap(session, stored_maya, add=[f"Kubernetes:{level}"])

    assert failure.value.message == f"A level is 1 to 5, not {level}."
    assert read_overrides(session, stored_maya) == NO_OVERRIDES


@pytest.mark.parametrize(
    "text",
    [pytest.param("Kubernetes:x", id="letter"), pytest.param("Kubernetes:²", id="superscript")],
)
def test_change_gap_reads_a_tail_that_is_not_decimal_as_part_of_the_name(
    session: Session, stored_maya: Profile, text: str
) -> None:
    with pytest.raises(UnknownSkillError) as failure:
        change_gap(session, stored_maya, add=[text])

    assert failure.value.text == text


@pytest.mark.parametrize(
    ("add", "remove"),
    [
        pytest.param(["Kubernetes", "Nonsense"], [], id="unknown-addition"),
        pytest.param(["Kubernetes"], ["Nonsense"], id="unknown-removal"),
        pytest.param(["Kubernetes", "Redis:9"], [], id="bad-level"),
        pytest.param(["Kubernetes"], ["k8s"], id="added-and-removed"),
    ],
)
def test_a_failed_change_gap_writes_nothing(
    session: Session, stored_maya: Profile, add: list[str], remove: list[str]
) -> None:
    with pytest.raises(ReceiptsError):
        change_gap(session, stored_maya, add=add, remove=remove, reset=True)

    assert read_overrides(session, stored_maya) == NO_OVERRIDES


def test_change_gap_names_a_skill_that_is_both_added_and_removed(
    session: Session, stored_maya: Profile
) -> None:
    with pytest.raises(ReceiptsError) as failure:
        change_gap(session, stored_maya, add=["k8s:2"], remove=["Kubernetes"])

    assert (failure.value.message, failure.value.hint) == (
        "Kubernetes can't be both added and removed.",
        None,
    )


def test_change_gap_flips_a_removed_skill_when_it_is_added_later(
    session: Session, stored_maya: Profile
) -> None:
    change_gap(session, stored_maya, remove=["GitHub Actions"])
    change_gap(session, stored_maya, add=["GitHub Actions"])

    assert read_overrides(session, stored_maya) == GapOverrides({GITHUB_ACTIONS: 1}, frozenset())


def test_reset_clears_the_stored_overrides_before_applying_the_new_ones(
    session: Session, stored_maya: Profile
) -> None:
    change_gap(session, stored_maya, add=["Kubernetes"], remove=["GitHub Actions"])

    change_gap(session, stored_maya, add=["Redis:2"], reset=True)

    assert read_overrides(session, stored_maya) == GapOverrides(
        {session.graph.resolve("Redis").id: 2}, frozenset()
    )


def test_reset_alone_returns_the_plain_gap(session: Session, stored_maya: Profile) -> None:
    plain = change_gap(session, stored_maya)
    change_gap(session, stored_maya, add=["Kubernetes"])

    assert change_gap(session, stored_maya, reset=True) == plain
    assert read_overrides(session, stored_maya) == NO_OVERRIDES


def test_change_gap_without_a_goal_asks_for_one(session: Session, plain_folder: Path) -> None:
    blank = add_maya(session, plain_folder, None)

    with pytest.raises(ReceiptsError) as failure:
        change_gap(session, blank, add=["Kubernetes"])

    assert (failure.value.message, failure.value.hint) == (
        "maya has no goal yet.",
        "Run receipts profile goal set GOAL; receipts goals lists them.",
    )
    assert read_overrides(session, blank) == NO_OVERRIDES
