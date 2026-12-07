import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols

MULTISTAGE = "FROM node:20 AS build\nRUN npm ci\nFROM nginx:1\nCOPY --from=build /app /srv\n"


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param("Dockerfile", MULTISTAGE, ["Dockerfile"], id="two-stages"),
        pytest.param("Dockerfile.dev", MULTISTAGE, ["Dockerfile.dev"], id="dockerfile-dev"),
        pytest.param("api.Dockerfile", MULTISTAGE, ["api.Dockerfile"], id="named-dockerfile"),
        pytest.param("docker/Dockerfile", MULTISTAGE, ["docker/Dockerfile"], id="in-a-folder"),
        pytest.param(
            "Dockerfile", MULTISTAGE.lower().replace("node", "Node"), ["Dockerfile"], id="lowercase"
        ),
        pytest.param(
            "Dockerfile",
            "FROM python:3 AS deps\nFROM python:3\nCOPY --chown=a:b --from=deps /x /y\n",
            ["Dockerfile"],
            id="copy-with-another-flag",
        ),
        pytest.param(
            "Dockerfile",
            "FROM --platform=linux/amd64 a AS b\nFROM c\nCOPY --from=b /x /y\n",
            ["Dockerfile"],
            id="from-with-a-flag",
        ),
        pytest.param("Dockerfile", "FROM a AS b\nCOPY --from=b /x /y\n", [], id="one-from"),
        pytest.param(
            "Dockerfile", "FROM a\nFROM b\nCOPY --from=a /x /y\n", [], id="no-named-stage"
        ),
        pytest.param("Dockerfile", "FROM a AS b\nFROM c\nCOPY . .\n", [], id="no-copy-from"),
        pytest.param(
            "Dockerfile", "FROM a AS b\nFROM c\nRUN echo COPY --from=b\n", [], id="copy-in-a-run"
        ),
        pytest.param(
            "Dockerfile", "# FROM a AS b\n# FROM c\n# COPY --from=b /x /y\n", [], id="comments"
        ),
        pytest.param(
            "Dockerfile", "COPY --from=x /a /b\nFROM a AS b\nFROM c\n", [], id="copy-before-from"
        ),
        pytest.param("notes.txt", MULTISTAGE, [], id="not-a-dockerfile"),
    ],
)
def test_multistage(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("docker.multistage", path, source) == expected


def test_multistage_runs_from_the_first_from_to_the_last_copy_from() -> None:
    source = "ARG V=1\n" + MULTISTAGE + "CMD x\n"

    assert find_spans("docker.multistage", "Dockerfile", source) == [(2, 5)]


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            "docker/Dockerfile.prod",
            "FROM a\nUSER app\n",
            ["docker/Dockerfile.prod"],
            id="named-user",
        ),
        pytest.param("Dockerfile", "FROM a\nUSER app:app\n", ["Dockerfile"], id="user-and-group"),
        pytest.param("api.Dockerfile", "FROM a\nUSER 1000\n", ["api.Dockerfile"], id="numeric-id"),
        pytest.param("Dockerfile", "FROM a\nuser app\n", ["Dockerfile"], id="lowercase"),
        pytest.param("Dockerfile", "FROM a\nUSER ${APP_USER}\n", ["Dockerfile"], id="variable"),
        pytest.param(
            "Dockerfile",
            "FROM a\nUSER root\nRUN x\nUSER app\n",
            ["Dockerfile"],
            id="only-the-non-root-line",
        ),
        pytest.param("Dockerfile", "FROM a\nUSER root\n", [], id="root"),
        pytest.param("Dockerfile", "FROM a\nUSER 0\n", [], id="zero"),
        pytest.param("Dockerfile", "FROM a\nUSER root:root\n", [], id="root-and-group"),
        pytest.param("Dockerfile", "FROM a\nUSER 0:0\n", [], id="zero-and-group"),
        pytest.param("Dockerfile", "FROM a\n# USER app\n", [], id="comment"),
        pytest.param("Dockerfile", "FROM a\nRUN useradd app\n", [], id="no-user-line"),
        pytest.param("Dockerfile", "FROM a\nRUN echo USER app\n", [], id="user-in-a-run"),
    ],
)
def test_non_root(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("docker.non_root", path, source) == expected


def test_non_root_matches_the_user_line() -> None:
    assert find_spans("docker.non_root", "Dockerfile", "FROM a\nUSER root\nUSER app\n") == [(3, 3)]


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            "compose.yml", "services:\n  web:\n    image: x\n", ["compose.yml"], id="compose-yml"
        ),
        pytest.param("compose.yaml", "services:\n  web: {}\n", ["compose.yaml"], id="compose-yaml"),
        pytest.param(
            "docker-compose.yml",
            "version: '3'\nservices:\n  web: {}\n",
            ["docker-compose.yml"],
            id="after-version",
        ),
        pytest.param(
            "deploy/docker-compose.yaml",
            "services:\n  web: {}\n",
            ["deploy/docker-compose.yaml"],
            id="in-a-folder",
        ),
        pytest.param("compose.yml", "  services:\n    web: {}\n", [], id="indented-key"),
        pytest.param("compose.yml", "services_x:\n  web: {}\n", [], id="another-key"),
        pytest.param("compose.yml", "version: '3'\n", [], id="no-services"),
        pytest.param("compose.yml", "", [], id="empty"),
        pytest.param("ci.yml", "services:\n  web: {}\n", [], id="not-a-compose-file"),
    ],
)
def test_compose(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("docker.compose", path, source) == expected


def test_compose_matches_the_whole_file() -> None:
    assert find_spans("docker.compose", "compose.yml", "version: 3\nservices:\n  a: {}\n") == [
        (1, 3)
    ]


WORKFLOW = "name: CI\non:\n  push:\njobs:\n  test:\n    runs-on: ubuntu-latest\n"


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(".github/workflows/ci.yml", WORKFLOW, [".github/workflows/ci.yml"], id="yml"),
        pytest.param(
            ".github/workflows/ci.yaml", WORKFLOW, [".github/workflows/ci.yaml"], id="yaml"
        ),
        pytest.param(
            ".github/workflows/ci.yml",
            WORKFLOW.replace("on:", '"on":'),
            [".github/workflows/ci.yml"],
            id="double-quoted-on",
        ),
        pytest.param(
            ".github/workflows/ci.yml",
            WORKFLOW.replace("on:", "'on':"),
            [".github/workflows/ci.yml"],
            id="single-quoted-on",
        ),
        pytest.param(
            ".github/workflows/ci.yml",
            WORKFLOW.replace("on:\n  push:", "on: push"),
            [".github/workflows/ci.yml"],
            id="inline-on",
        ),
        pytest.param(".github/workflows/ci.yml", "name: CI\njobs:\n  t: {}\n", [], id="no-on"),
        pytest.param(".github/workflows/ci.yml", "name: CI\non: push\n", [], id="no-jobs"),
        pytest.param(
            ".github/workflows/ci.yml", "name: CI\n  on: push\n  jobs:\n", [], id="indented-keys"
        ),
        pytest.param(
            ".github/workflows/ci.yml", "name: CI\nonly: 1\njobs:\n", [], id="longer-key-than-on"
        ),
        pytest.param("ci.yml", WORKFLOW, [], id="outside-the-workflows-folder"),
        pytest.param(".github/ci.yml", WORKFLOW, [], id="wrong-folder"),
    ],
)
def test_workflow(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("github_actions.workflow", path, source) == expected


def test_workflow_matches_the_whole_file() -> None:
    assert find_spans("github_actions.workflow", ".github/workflows/ci.yml", WORKFLOW) == [(1, 6)]
