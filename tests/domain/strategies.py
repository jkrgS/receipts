"""Hypothesis strategies over the packaged data: profiles, goals, overrides and receipts."""

from collections.abc import Sequence
from dataclasses import dataclass

from hypothesis import strategies as st

from receipts.catalog.loader import load_catalog, load_graph
from receipts.domain.gap import Gap, GapOverrides, compute_gap
from receipts.domain.path import LearningPath, plan_path
from receipts.domain.profile import Goal, Profile, SkillLevel
from receipts.domain.progress import Proof, ReceiptView

GRAPH = load_graph()
CATALOG = load_catalog()

_SKILL_IDS = sorted(skill.id for skill in GRAPH)
# The skills the planning rules act on: goal targets, their prerequisites and the transfer pairs.
_FOCUS_IDS = sorted(
    {skill_id for template in CATALOG.goals for skill_id in template.targets}
    | {
        prerequisite.skill_id
        for template in CATALOG.goals
        for skill_id in template.targets
        for prerequisite in GRAPH.prerequisites(skill_id)
    }
    | {
        skill_id
        for analogue in CATALOG.analogues
        for skill_id in (analogue.from_skill, analogue.to_skill)
    }
)
_LEVELS = st.integers(min_value=1, max_value=5)
_SKILLS = st.sampled_from(_SKILL_IDS) | st.sampled_from(_FOCUS_IDS)


@dataclass(frozen=True, slots=True)
class Plan:
    """A generated profile and overrides, with the gap and the path planned from them."""

    profile: Profile
    overrides: GapOverrides
    gap: Gap
    path: LearningPath


@st.composite
def profiles(draw: st.DrawFn) -> Profile:
    """A profile with up to 12 skills at levels 1 to 5, and 20 to 120 minutes a day."""
    levels = draw(st.dictionaries(_SKILLS, _LEVELS, max_size=12))
    skills = {skill_id: SkillLevel(skill_id, level, 1) for skill_id, level in levels.items()}
    return Profile(1, "prop", 5, draw(st.integers(min_value=20, max_value=120)), skills, None)


def goals() -> st.SearchStrategy[Goal]:
    """One of the catalog's goals."""
    return st.sampled_from([CATALOG.goal(template.key, GRAPH) for template in CATALOG.goals])


@st.composite
def overrides(draw: st.DrawFn) -> GapOverrides:
    """Added skills at levels 1 to 5 and removed skills, with no skill in both."""
    chosen = draw(st.dictionaries(_SKILLS, st.none() | _LEVELS, max_size=8))
    added = {skill_id: level for skill_id, level in chosen.items() if level is not None}
    removed = frozenset(skill_id for skill_id, level in chosen.items() if level is None)
    return GapOverrides(added, removed)


@st.composite
def plans(draw: st.DrawFn) -> Plan:
    """A profile, a goal and overrides, planned into a gap and a path on the packaged data."""
    profile, goal, chosen = draw(profiles()), draw(goals()), draw(overrides())
    gap = compute_gap(profile, goal, GRAPH, CATALOG, chosen)
    return Plan(profile, chosen, gap, plan_path(gap, GRAPH, CATALOG))


def receipt_views() -> st.SearchStrategy[ReceiptView]:
    """A receipt with any proof, an exam pending or not, and a skip or not."""
    return st.builds(
        ReceiptView,
        st.sampled_from(Proof),
        st.booleans(),
        st.none() | st.just("Already know it."),
        st.none() | st.just("A note."),
    )


@st.composite
def receipts_for(draw: st.DrawFn, path: LearningPath) -> dict[str, ReceiptView]:
    """A receipt for each of some steps of the path, and for some keys that aren't on it."""
    pool = [step.key for step in path.steps] + [f"off:{number}:path" for number in range(3)]
    held = draw(st.lists(st.sampled_from(pool), unique=True))
    return {key: draw(receipt_views()) for key in held}


@st.composite
def old_keys_for(draw: st.DrawFn, path: LearningPath) -> Sequence[str]:
    """The step keys of a previous revision: some of the path's, some it lacks, in any order."""
    pool = [step.key for step in path.steps] + [f"old:{number}:step" for number in range(5)]
    return draw(st.lists(st.sampled_from(pool), unique=True))


@dataclass(frozen=True, slots=True)
class ProgressCase:
    """A plan with the receipts held, on its path or not, and the keys of an older revision."""

    plan: Plan
    receipts: dict[str, ReceiptView]
    old_keys: Sequence[str]


@st.composite
def progress_cases(draw: st.DrawFn) -> ProgressCase:
    """A generated plan, receipts for some of its steps and some keys off it, and old step keys."""
    plan = draw(plans())
    return ProgressCase(plan, draw(receipts_for(plan.path)), draw(old_keys_for(plan.path)))
