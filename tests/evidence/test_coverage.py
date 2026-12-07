import re

import pytest

from receipts.domain.catalog import Catalog
from receipts.domain.profile import Profile
from receipts.domain.skills import SkillGraph
from receipts.evidence.detectors import REGISTRY
from tests.domain.paths import plan_for

# The detectors of evidence spec §3 that are marked S5.
S5_DETECTORS = frozenset(
    {
        "python.typed_functions",
        "python.dataclass",
        "python.comprehension",
        "python.generator",
        "python.context_manager",
        "python.custom_exception",
        "python.pattern_matching",
        "fastapi.app",
        "fastapi.route",
        "fastapi.request_model",
        "fastapi.http_exception",
        "fastapi.depends",
        "fastapi.router",
        "rest.verbs",
        "rest.status_codes",
        "rest.pagination",
        "pytest.test_function",
        "pytest.fixture",
        "pytest.parametrize",
        "sql.index",
        "postgresql.driver",
        "postgresql.migration",
        "docker.multistage",
        "docker.non_root",
        "docker.compose",
        "github_actions.workflow",
        "jwt.encode_decode",
        "redis.client",
        "notes.level_note",
    }
)


def test_the_29_detectors_of_slice_s5_are_registered() -> None:
    assert len(S5_DETECTORS) == 29
    assert REGISTRY.keys() >= S5_DETECTORS


@pytest.mark.parametrize("overridden", [False, True], ids=["golden-path", "override-variant"])
def test_every_detector_a_planned_step_needs_exists(
    maya: Profile, graph: SkillGraph, catalog: Catalog, overridden: bool
) -> None:
    path = plan_for(maya, graph, catalog, overridden=overridden)

    needed = {req.detector for step in path.steps for req in step.template.proof}

    assert needed
    assert needed - REGISTRY.keys() == set()


def test_the_notes_detector_serves_the_generic_steps_of_the_override_variant(
    maya: Profile, graph: SkillGraph, catalog: Catalog
) -> None:
    path = plan_for(maya, graph, catalog, overridden=True)
    generic = [step for step in path.steps if not step.template.curated]

    assert [step.key for step in generic] == ["kubernetes:1:practice-l1"]
    assert {req.detector for step in generic for req in step.template.proof} == {"notes.level_note"}


def test_every_detector_has_a_short_noun_phrase_for_the_learner() -> None:
    for registered in REGISTRY.values():
        assert re.fullmatch(r"[a-z_]+\.[a-z_]+", registered.id), registered.id
        assert 0 < len(registered.description) < 60, registered.id
        assert not registered.description.endswith("."), registered.id
        assert registered.paths, registered.id


def test_every_finder_says_in_one_line_what_it_matches() -> None:
    for registered in REGISTRY.values():
        doc = (registered.find.__doc__ or "").strip()
        assert doc, registered.id
        assert "\n" not in doc, registered.id
