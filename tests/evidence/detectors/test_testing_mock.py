import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param(
            "test_a.py",
            "def test_x(monkeypatch):\n    monkeypatch.setenv('A', '1')\n",
            ["test_x"],
            id="monkeypatch",
        ),
        pytest.param("test_a.py", "def test_x(mocker):\n    pass\n", ["test_x"], id="mocker"),
        pytest.param("a_test.py", "def test_x(a, mocker):\n    pass\n", ["test_x"], id="second"),
        pytest.param("test_a.py", "async def test_x(mocker):\n    pass\n", ["test_x"], id="async"),
        pytest.param("test_a.py", "def test_x(*, mocker):\n    pass\n", ["test_x"], id="keyword"),
        pytest.param(
            "test_a.py",
            "class TestA:\n    def test_x(self, monkeypatch):\n        pass\n",
            ["test_x"],
            id="method",
        ),
        pytest.param(
            "test_a.py", "@mark\ndef test_x(mocker):\n    pass\n", ["test_x"], id="decorated"
        ),
        pytest.param("test_a.py", "import unittest.mock\n", ["<module>"], id="import-module"),
        pytest.param(
            "test_a.py", "import unittest.mock as um\n", ["<module>"], id="import-module-as"
        ),
        pytest.param(
            "test_a.py", "from unittest.mock import patch\n", ["<module>"], id="from-module"
        ),
        pytest.param(
            "test_a.py", "from unittest.mock import *\n", ["<module>"], id="from-module-star"
        ),
        pytest.param("test_a.py", "from unittest import mock\n", ["<module>"], id="from-package"),
        pytest.param(
            "test_a.py", "from unittest import TestCase, mock as m\n", ["<module>"], id="among"
        ),
        pytest.param(
            "test_a.py", "def test_x():\n    from unittest import mock\n", ["test_x"], id="inside"
        ),
        pytest.param(
            "test_a.py",
            "import unittest.mock\n\ndef test_x(mocker):\n    pass\n",
            ["<module>", "test_x"],
            id="import-and-parameter",
        ),
        pytest.param("test_a.py", "def test_x(tmp_path):\n    pass\n", [], id="another-fixture"),
        pytest.param("test_a.py", "def test_x(mockers):\n    pass\n", [], id="longer-name"),
        pytest.param("test_a.py", "def helper(mocker):\n    pass\n", [], id="not-a-test"),
        pytest.param("test_a.py", "def test_x(a=mocker):\n    pass\n", [], id="default-only"),
        pytest.param("test_a.py", "import unittest\n", [], id="unittest-only"),
        pytest.param("test_a.py", "from unittest import TestCase\n", [], id="another-name"),
        pytest.param("test_a.py", "import mock\n", [], id="third-party-mock"),
        pytest.param("test_a.py", "from . import mock\n", [], id="relative-import"),
        pytest.param("test_a.py", "from x.unittest import mock\n", [], id="another-package"),
        pytest.param("test_a.py", "# import unittest.mock\n", [], id="comment"),
        pytest.param(
            "tests/conftest.py", "def test_x(mocker):\n    pass\n", ["test_x"], id="conftest"
        ),
        pytest.param(
            "conftest.py", "from unittest import mock\n", ["<module>"], id="conftest-import"
        ),
        pytest.param("app/a.py", "def test_x(mocker):\n    pass\n", [], id="not-a-test-file"),
        pytest.param("app/a.py", "import unittest.mock\n", [], id="import-in-a-source-file"),
        pytest.param("test_a.js", "import unittest.mock\n", [], id="not-python"),
        pytest.param("test_a.py", "def test_x(mocker\n", [], id="does-not-parse"),
    ],
)
def test_mock(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("pytest.mock", path, source) == expected


def test_a_mocking_test_spans_its_decorators_and_body() -> None:
    source = "x = 1\n@mark\ndef test_x(mocker):\n    y = 1\n"

    assert find_spans("pytest.mock", "test_a.py", source) == [(2, 4)]


def test_a_mock_import_spans_the_statement() -> None:
    assert find_spans(
        "pytest.mock", "test_a.py", "x = 1\nfrom unittest.mock import (\n    patch,\n)\n"
    ) == [(2, 4)]
