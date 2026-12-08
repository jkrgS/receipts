import re

import pytest

from receipts.evidence.detectors import COMMIT_REGISTRY

CONVENTIONAL = "git.conventional_commit"


@pytest.mark.parametrize(
    ("subject", "expected"),
    [
        pytest.param("feat: add a health route", True, id="feat"),
        pytest.param("fix: handle an empty body", True, id="fix"),
        pytest.param("docs: explain the setup", True, id="docs"),
        pytest.param("refactor: split the module", True, id="refactor"),
        pytest.param("test: cover the parser", True, id="test"),
        pytest.param("chore: update the lockfile", True, id="chore"),
        pytest.param("perf: cache the lookup", True, id="perf"),
        pytest.param("ci: run the tests", True, id="ci"),
        pytest.param("build: pin the base image", True, id="build"),
        pytest.param("style: format the code", True, id="style"),
        pytest.param("revert: undo the rename", True, id="revert"),
        pytest.param("fix(api): handle an empty body", True, id="scope"),
        pytest.param("feat(core/db.v2_x-y): add a table", True, id="scope-with-path-characters"),
        pytest.param("feat!: drop the v1 routes", True, id="breaking"),
        pytest.param("feat(api)!: drop the v1 routes", True, id="breaking-with-scope"),
        pytest.param("chore(deps): bump", True, id="description-of-four-characters"),
        pytest.param("Add util", False, id="no-type"),
        pytest.param("", False, id="empty"),
        pytest.param("feat add a thing", False, id="no-colon"),
        pytest.param("feat:add a thing", False, id="no-space-after-the-colon"),
        pytest.param("feat : add a thing", False, id="space-before-the-colon"),
        pytest.param("feat: add", False, id="description-of-three-characters"),
        pytest.param("feat: ", False, id="no-description"),
        pytest.param("Feat: add a thing", False, id="capital-type"),
        pytest.param("feature: add a thing", False, id="unknown-type"),
        pytest.param("wip: add a thing", False, id="wip-is-no-type"),
        pytest.param(" feat: add a thing", False, id="leading-space"),
        pytest.param("feat(): add a thing", False, id="empty-scope"),
        pytest.param("feat(a b): add a thing", False, id="space-in-the-scope"),
        pytest.param("feat(api: add a thing", False, id="unclosed-scope"),
        pytest.param("feat(api)!!: add a thing", False, id="two-bangs"),
        pytest.param("feat!(api): add a thing", False, id="bang-before-the-scope"),
        pytest.param("Merge branch 'feat: add a thing'", False, id="type-inside-the-subject"),
    ],
)
def test_conventional_commit_subjects(subject: str, expected: bool) -> None:
    assert COMMIT_REGISTRY[CONVENTIONAL].matches(subject) is expected


def test_every_commit_detector_has_a_short_noun_phrase_and_a_one_line_test() -> None:
    for registered in COMMIT_REGISTRY.values():
        assert re.fullmatch(r"[a-z_]+\.[a-z_]+", registered.id), registered.id
        assert 0 < len(registered.description) < 60, registered.id
        assert not registered.description.endswith("."), registered.id
        doc = (registered.matches.__doc__ or "").strip()
        assert doc, registered.id
        assert "\n" not in doc, registered.id
