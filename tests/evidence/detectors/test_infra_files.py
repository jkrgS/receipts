import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols

SERVICE = 'FROM python:3.13-slim\nCOPY . /app\nCMD ["python", "/app/main.py"]\n'
WORKFLOW = "on: push\njobs:\n  test:\n    strategy:\n      matrix:\n        os: [a, b]\n"


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param("Dockerfile", SERVICE, ["Dockerfile"], id="cmd"),
        pytest.param("Dockerfile.dev", SERVICE, ["Dockerfile.dev"], id="dockerfile-dev"),
        pytest.param("api.Dockerfile", SERVICE, ["api.Dockerfile"], id="named-dockerfile"),
        pytest.param("docker/Dockerfile", SERVICE, ["docker/Dockerfile"], id="in-a-folder"),
        pytest.param("Dockerfile", 'FROM a\nENTRYPOINT ["run"]\n', ["Dockerfile"], id="entrypoint"),
        pytest.param("Dockerfile", "from a\ncmd run\n", ["Dockerfile"], id="lowercase"),
        pytest.param("Dockerfile", "  FROM a\n  CMD run\n", ["Dockerfile"], id="indented"),
        pytest.param("Dockerfile", "FROM a\nRUN x\n", [], id="no-command"),
        pytest.param("Dockerfile", "RUN x\nCMD run\n", [], id="no-from"),
        pytest.param("Dockerfile", "FROM a\nRUN echo CMD run\n", [], id="command-in-a-run"),
        pytest.param("Dockerfile", "FROM a\n# CMD run\n", [], id="commented-command"),
        pytest.param("Dockerfile", "# FROM a\nCMD run\n", [], id="commented-from"),
        pytest.param("Dockerfile", "FROM a\nCMDS run\n", [], id="longer-instruction"),
        pytest.param("Dockerfile", "", [], id="empty-file"),
        pytest.param("notes.txt", SERVICE, [], id="not-a-dockerfile"),
    ],
)
def test_dockerfile(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("docker.dockerfile", path, source) == expected


def test_a_dockerfile_matches_the_whole_file() -> None:
    assert find_spans("docker.dockerfile", "Dockerfile", "ARG V=1\n" + SERVICE) == [(1, 4)]


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            ".github/workflows/ci.yml", WORKFLOW, [".github/workflows/ci.yml"], id="matrix"
        ),
        pytest.param(
            ".github/workflows/ci.yaml", WORKFLOW, [".github/workflows/ci.yaml"], id="yaml"
        ),
        pytest.param(
            ".github/workflows/ci.yml",
            "      - uses: actions/cache@v4\n",
            [".github/workflows/ci.yml"],
            id="cache-action",
        ),
        pytest.param(
            ".github/workflows/ci.yml",
            "      - uses: actions/cache/restore@v4\n",
            [".github/workflows/ci.yml"],
            id="cache-restore-action",
        ),
        pytest.param(
            ".github/workflows/ci.yml",
            "      - uses: actions/setup-python@v5\n        with:\n          cache: pip\n",
            [".github/workflows/ci.yml"],
            id="setup-cache",
        ),
        pytest.param(
            ".github/workflows/ci.yml",
            "matrix:\ncache: pip\n      - uses: actions/cache@v4\n",
            [".github/workflows/ci.yml"] * 3,
            id="each-line",
        ),
        pytest.param(
            ".github/workflows/ci.yml",
            "on: push\njobs:\n  test:\n    runs-on: x\n",
            [],
            id="neither",
        ),
        pytest.param(
            ".github/workflows/ci.yml",
            "      - uses: actions/checkout@v4\n",
            [],
            id="another-action",
        ),
        pytest.param(
            ".github/workflows/ci.yml", "      - run: echo ${{ matrix.os }}\n", [], id="no-colon"
        ),
        pytest.param("ci.yml", WORKFLOW, [], id="not-in-the-workflows-folder"),
        pytest.param(".github/workflows/ci.txt", WORKFLOW, [], id="another-extension"),
        pytest.param(".github/workflows/ci.yml", "", [], id="empty-file"),
    ],
)
def test_matrix_or_cache(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("github_actions.matrix_or_cache", path, source) == expected


def test_a_matrix_or_cache_matches_each_line_that_holds_it() -> None:
    source = "on: push\njobs:\n  test:\n    strategy:\n      matrix:\n        os: [a]\n"
    source += "    steps:\n      - uses: actions/cache@v4\n"

    spans = find_spans("github_actions.matrix_or_cache", ".github/workflows/ci.yml", source)

    assert spans == [(5, 5), (8, 8)]


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(".gitignore", "a\nb\nc\n", [".gitignore"], id="three-patterns"),
        pytest.param("api/.gitignore", "a\nb\nc\nd\n", ["api/.gitignore"], id="in-a-folder"),
        pytest.param(".gitignore", "*.pyc\n__pycache__/\n.venv/\n", [".gitignore"], id="typical"),
        pytest.param(".gitignore", "a\n\nb\n\n\nc\n", [".gitignore"], id="blank-lines-between"),
        pytest.param(".gitignore", "# x\na\nb\nc\n", [".gitignore"], id="comment-above"),
        pytest.param(".gitignore", "a\nb\n  # note\nc\n", [".gitignore"], id="indented-comment"),
        pytest.param(".gitignore", "a\nb\nc # c\n", [".gitignore"], id="comment-after-code"),
        pytest.param(".gitignore", "a\nb\n", [], id="two-patterns"),
        pytest.param(".gitignore", "a\nb\n\n\n", [], id="two-patterns-and-blank-lines"),
        pytest.param(".gitignore", "a\nb\n# c\n# d\n# e\n", [], id="two-patterns-and-comments"),
        pytest.param(".gitignore", "# a\n# b\n# c\n", [], id="only-comments"),
        pytest.param(".gitignore", "a\n   \n\t\nb\n", [], id="whitespace-lines-are-blank"),
        pytest.param(".gitignore", "", [], id="empty-file"),
        pytest.param("gitignore", "a\nb\nc\n", [], id="no-dot"),
        pytest.param("x.gitignore", "a\nb\nc\n", [], id="longer-name"),
        pytest.param(".gitignore.bak", "a\nb\nc\n", [], id="another-extension"),
    ],
)
def test_gitignore(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("git.gitignore", path, source) == expected


def test_a_gitignore_matches_the_whole_file() -> None:
    assert find_spans("git.gitignore", ".gitignore", "# x\na\n\nb\nc\n") == [(1, 5)]
