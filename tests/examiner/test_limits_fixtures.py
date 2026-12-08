import pytest

INNER_TEST = """
import os

import pytest


@pytest.fixture
def watch(monkeypatch):
    yield
    assert os.environ["MARK"] == "kept"  # still set when the earlier fixtures tear down


def test_inner(watch, set_timezone, monkeypatch):
    monkeypatch.setenv("MARK", "kept")
    set_timezone("JST-9")
    assert os.environ["TZ"] == "JST-9"
"""


def test_the_timezone_fixture_leaves_the_tests_own_patches_to_their_owner(
    pytester: pytest.Pytester,
) -> None:
    pytester.makeconftest('pytest_plugins = ["tests.examiner.limits"]')
    pytester.makepyfile(INNER_TEST)

    result = pytester.runpytest_inprocess()

    result.assert_outcomes(passed=1)
