import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            "tests/test_a.py", "def test_x():\n    assert 1\n", ["test_x"], id="test-prefix"
        ),
        pytest.param("a_test.py", "def test_x():\n    assert 1\n", ["test_x"], id="test-suffix"),
        pytest.param("test_a.py", "async def test_x():\n    assert 1\n", ["test_x"], id="async"),
        pytest.param(
            "test_a.py",
            "class TestA:\n    def test_x(self):\n        assert 1\n",
            ["test_x"],
            id="method",
        ),
        pytest.param(
            "test_a.py",
            "def test_x():\n for a in b:\n  with c:\n   if d:\n    assert a\n",
            ["test_x"],
            id="assert-at-depth",
        ),
        pytest.param(
            "test_a.py",
            "def test_x():\n    assert 1\ndef test_y():\n    assert 2\n",
            ["test_x", "test_y"],
            id="two",
        ),
        pytest.param("test_a.py", "def test_x():\n    pass\n", [], id="no-assert"),
        pytest.param(
            "test_a.py",
            "def test_x():\n    with pytest.raises(E):\n        f()\n",
            [],
            id="raises-only",
        ),
        pytest.param(
            "test_a.py",
            "def test_x():\n    def helper():\n        assert 1\n",
            [],
            id="assert-in-a-nested-function",
        ),
        pytest.param(
            "test_a.py",
            "def test_x():\n    class K:\n        assert 1\n",
            [],
            id="assert-in-a-nested-class",
        ),
        pytest.param(
            "test_a.py", "def check_x():\n    assert 1\n", [], id="name-without-test-prefix"
        ),
        pytest.param("test_a.py", "def testx():\n    assert 1\n", [], id="no-underscore"),
        pytest.param("app/a.py", "def test_x():\n    assert 1\n", [], id="not-a-test-file"),
        pytest.param("test_a/b.py", "def test_x():\n    assert 1\n", [], id="test-folder-only"),
        pytest.param("test_a.js", "def test_x():\n    assert 1\n", [], id="not-python"),
    ],
)
def test_test_function(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("pytest.test_function", path, source) == expected


def test_a_test_function_spans_its_decorators_and_body() -> None:
    source = "@mark\ndef test_x():\n    x = 1\n    assert x\n"

    assert find_spans("pytest.test_function", "test_a.py", source) == [(1, 4)]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("@pytest.fixture\ndef a(): ...\n", ["a"], id="dotted"),
        pytest.param("@fixture\ndef a(): ...\n", ["a"], id="bare-name"),
        pytest.param("@pytest.fixture(scope='module')\ndef a(): ...\n", ["a"], id="called"),
        pytest.param("@pytest_asyncio.fixture\nasync def a(): ...\n", ["a"], id="another-package"),
        pytest.param(
            "class T:\n    @pytest.fixture\n    def a(self): ...\n", ["a"], id="in-a-class"
        ),
        pytest.param("@pytest.mark.skip\ndef a(): ...\n", [], id="another-pytest-decorator"),
        pytest.param("@fixtures\ndef a(): ...\n", [], id="longer-name"),
        pytest.param("def fixture(): ...\n", [], id="function-named-fixture"),
    ],
)
def test_fixture(source: str, expected: list[str]) -> None:
    assert find_symbols("pytest.fixture", "conftest.py", source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            "@pytest.mark.parametrize('a', [1])\ndef test_a(a): ...\n", ["test_a"], id="dotted"
        ),
        pytest.param(
            "@mark.parametrize('a', [1])\ndef test_a(a): ...\n", ["test_a"], id="from-mark"
        ),
        pytest.param(
            "@m.mark.parametrize('a', [1])\ndef test_a(a): ...\n", ["test_a"], id="deeper"
        ),
        pytest.param("@pytest.mark.parametrize\ndef test_a(a): ...\n", [], id="not-called"),
        pytest.param("@pytest.mark.skip('x')\ndef test_a(a): ...\n", [], id="another-mark"),
        pytest.param("@parametrize('a', [1])\ndef test_a(a): ...\n", [], id="bare-name"),
        pytest.param("@pytest.parametrize('a', [1])\ndef test_a(a): ...\n", [], id="without-mark"),
        pytest.param("def test_a(a): ...\n", [], id="no-decorator"),
    ],
)
def test_parametrize(source: str, expected: list[str]) -> None:
    assert find_symbols("pytest.parametrize", "test_a.py", source) == expected
