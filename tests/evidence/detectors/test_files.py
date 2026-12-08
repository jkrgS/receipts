import pytest

from receipts.evidence.detectors import REGISTRY
from receipts.evidence.detectors.files import (
    COMPOSE_FILES,
    DOCKERFILES,
    is_dockerfile,
    is_test_file,
)


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        pytest.param("test_a.py", True, id="prefix"),
        pytest.param("tests/a_test.py", True, id="suffix-in-a-folder"),
        pytest.param("conftest.py", True, id="conftest"),
        pytest.param("tests/api/conftest.py", True, id="conftest-in-a-folder"),
        pytest.param("a.py", False, id="plain"),
        pytest.param("my_conftest.py", False, id="longer-conftest-name"),
        pytest.param("conftest.pyi", False, id="conftest-other-extension"),
        pytest.param("conftest/a.py", False, id="conftest-folder-only"),
        pytest.param("test_a.txt", False, id="other-extension"),
        pytest.param("tests/a.py", False, id="folder-name-only"),
    ],
)
def test_is_test_file(path: str, expected: bool) -> None:
    assert is_test_file(path) is expected


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        pytest.param("Dockerfile", True, id="bare"),
        pytest.param("docker/Dockerfile.dev", True, id="suffix-after-dot"),
        pytest.param("api.Dockerfile", True, id="named-prefix"),
        pytest.param("dockerfile", False, id="case-counts"),
        pytest.param("Dockerfile/readme.md", False, id="folder-name-only"),
    ],
)
def test_is_dockerfile(path: str, expected: bool) -> None:
    assert is_dockerfile(path) is expected


@pytest.mark.parametrize(
    ("detector_id", "globs"),
    [
        pytest.param("docker.multistage", DOCKERFILES, id="multistage"),
        pytest.param("docker.non_root", DOCKERFILES, id="non-root"),
        pytest.param("docker.compose", COMPOSE_FILES, id="compose"),
        pytest.param("postgresql.driver", ("*.py", *COMPOSE_FILES), id="postgres-image"),
    ],
)
def test_detectors_share_the_dockerfile_and_compose_globs(
    detector_id: str, globs: tuple[str, ...]
) -> None:
    assert REGISTRY[detector_id].paths == globs
