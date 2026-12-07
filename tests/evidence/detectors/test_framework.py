from collections.abc import Iterator

import pytest

from receipts.evidence.detectors import Detector, FileContext, Match, build_context, detector


def no_matches(_: FileContext) -> Iterator[Match]:
    return iter(())


def test_detector_registers_and_returns_the_finder_unchanged(
    empty_registry: dict[str, Detector],
) -> None:
    returned = detector("demo.one", description="a demo thing")(no_matches)

    assert returned is no_matches
    assert empty_registry == {
        "demo.one": Detector("demo.one", "a demo thing", ("*.py",), no_matches)
    }


@pytest.mark.parametrize(
    ("paths", "expected"),
    [
        pytest.param("*.sql", ("*.sql",), id="one-string-becomes-a-tuple"),
        pytest.param(("*.py", "*.sql"), ("*.py", "*.sql"), id="a-tuple-stays"),
    ],
)
def test_paths_are_kept_as_a_tuple(
    empty_registry: dict[str, Detector], paths: str | tuple[str, ...], expected: tuple[str, ...]
) -> None:
    detector("demo.paths", description="a demo thing", paths=paths)(no_matches)

    assert empty_registry["demo.paths"].paths == expected


def test_a_repeated_id_is_refused(empty_registry: dict[str, Detector]) -> None:
    detector("demo.twice", description="first")(no_matches)

    with pytest.raises(ValueError, match=r"detector 'demo\.twice' is registered twice"):
        detector("demo.twice", description="second")(no_matches)

    assert empty_registry["demo.twice"].description == "first"


@pytest.mark.parametrize(
    ("globs", "path", "expected"),
    [
        pytest.param(("*.py",), "app/main.py", True, id="glob-on-the-whole-path"),
        pytest.param(("*.py",), "main.js", False, id="other-extension"),
        pytest.param(("test_*.py",), "tests/test_a.py", True, id="glob-on-the-last-part"),
        pytest.param(("*.sql",), "db/schema.SQL", False, id="case-counts"),
        pytest.param(("Dockerfile*",), "docker/Dockerfile.dev", True, id="last-part-prefix"),
        pytest.param(("migrations/*",), "migrations/001.py", True, id="folder-at-the-root"),
        pytest.param(("migrations/*",), "app/migrations/001.py", False, id="folder-not-at-root"),
        pytest.param(("*/migrations/*",), "app/migrations/001.py", True, id="folder-anywhere"),
        pytest.param(("*/migrations/*",), "a/b/migrations/x/y.py", True, id="star-crosses-slashes"),
        pytest.param((".github/workflows/*.y*ml",), ".github/workflows/ci.yml", True, id="yaml"),
        pytest.param((".github/workflows/*.y*ml",), ".github/ci.yml", False, id="wrong-folder"),
        pytest.param(("*.sql", "*.py"), "a.py", True, id="any-glob-will-do"),
    ],
)
def test_applies_to(globs: tuple[str, ...], path: str, expected: bool) -> None:
    assert Detector("demo", "a demo thing", globs, no_matches).applies_to(path) is expected


def test_the_context_of_a_file_is_what_run_file_gives_finders() -> None:
    context = build_context("a.py", "x = 1\n")

    assert context == FileContext("a.py", "x = 1\n", ("x = 1",), context.tree)
    assert context.tree is not None
