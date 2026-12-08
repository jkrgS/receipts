import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param("tests/test_api.py", "client = TestClient(app)\n", ["<module>"], id="module"),
        pytest.param("api_test.py", "client = TestClient(app)\n", ["<module>"], id="test-suffix"),
        pytest.param(
            "tests/test_api.py",
            "def test_root():\n    client = TestClient(app)\n    assert client.get('/')\n",
            ["test_root"],
            id="in-a-test",
        ),
        pytest.param(
            "tests/conftest_test.py",
            "@pytest.fixture\ndef client():\n    return TestClient(app)\n",
            ["client"],
            id="in-a-fixture",
        ),
        pytest.param(
            "tests/test_api.py",
            "from fastapi import testclient\nc = testclient.TestClient(app)\n",
            ["<module>"],
            id="dotted",
        ),
        pytest.param(
            "tests/test_api.py",
            "with TestClient(app) as client:\n    pass\n",
            ["<module>"],
            id="with-statement",
        ),
        pytest.param("app/main.py", "client = TestClient(app)\n", [], id="not-a-test-file"),
        pytest.param(
            "tests/conftest.py", "client = TestClient(app)\n", ["<module>"], id="conftest"
        ),
        pytest.param("conftest/a.py", "client = TestClient(app)\n", [], id="conftest-folder-only"),
        pytest.param("test_a/b.py", "client = TestClient(app)\n", [], id="test-folder-only"),
        pytest.param("tests/test_api.js", "client = TestClient(app)\n", [], id="not-python"),
        pytest.param("tests/test_api.py", "client = httpx.Client(app)\n", [], id="another-client"),
        pytest.param("tests/test_api.py", "client = MyTestClient(app)\n", [], id="longer-name"),
        pytest.param("tests/test_api.py", "client = TestClient\n", [], id="not-called"),
        pytest.param("tests/test_api.py", "client = TestClient(app\n", [], id="does-not-parse"),
    ],
)
def test_test_client(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("fastapi.test_client", path, source) == expected


def test_a_test_client_spans_the_call() -> None:
    source = "x = 1\nclient = TestClient(\n    app,\n)\n"

    assert find_spans("fastapi.test_client", "test_a.py", source) == [(2, 4)]
