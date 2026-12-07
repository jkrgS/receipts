import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("with open(p) as f:\n    pass\n", ["<module>"], id="with"),
        pytest.param("async def f():\n    async with a:\n        pass\n", ["f"], id="async-with"),
        pytest.param(
            "class C:\n    def __enter__(self): ...\n    def __exit__(self, *a): ...\n",
            ["C"],
            id="enter-and-exit",
        ),
        pytest.param(
            "class C:\n    async def __aenter__(self): ...\n    async def __aexit__(self): ...\n",
            ["C"],
            id="async-enter-and-exit",
        ),
        pytest.param("@contextmanager\ndef f():\n    yield\n", ["f"], id="contextmanager"),
        pytest.param(
            "@contextlib.asynccontextmanager\nasync def f():\n    yield\n", ["f"], id="async-dotted"
        ),
        pytest.param("@contextmanager()\ndef f():\n    yield\n", ["f"], id="called-decorator"),
        pytest.param("class C:\n    def __enter__(self): ...\n", [], id="enter-only"),
        pytest.param("class C:\n    def __exit__(self, *a): ...\n", [], id="exit-only"),
        pytest.param(
            "class C:\n    def __enter__(self): ...\n    async def __aexit__(self, *a): ...\n",
            [],
            id="sync-enter-with-async-exit",
        ),
        pytest.param("@other\ndef f():\n    yield\n", [], id="other-decorator"),
        pytest.param("@mycontextmanager\ndef f():\n    yield\n", [], id="longer-name"),
        pytest.param("from contextlib import contextmanager\n", [], id="import-only"),
        pytest.param(
            "with a:\n    with b:\n        pass\n", ["<module>", "<module>"], id="nested-with-twice"
        ),
    ],
)
def test_context_manager(source: str, expected: list[str]) -> None:
    assert find_symbols("python.context_manager", "a.py", source) == expected


def test_a_with_statement_spans_its_whole_block() -> None:
    source = "x = 1\nwith a:\n    y = 2\n    z = 3\nw = 4\n"

    assert find_spans("python.context_manager", "a.py", source) == [(2, 4)]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("class E(Exception):\n    pass\n", ["E"], id="exception"),
        pytest.param("class E(ValueError):\n    pass\n", ["E"], id="builtin-error"),
        pytest.param("class E(app.errors.AppError):\n    pass\n", ["E"], id="dotted-error"),
        pytest.param("class E(Base, MyException):\n    pass\n", ["E"], id="second-base"),
        pytest.param(
            "class E(requests.RequestException):\n    pass\n", ["E"], id="ends-in-exception"
        ),
        pytest.param("class E(Mixin, Error):\n    pass\n", ["E"], id="bare-error"),
        pytest.param("class K(Base):\n    pass\n", [], id="other-base"),
        pytest.param("class K:\n    pass\n", [], id="no-base"),
        pytest.param("class K(ErrorHandler):\n    pass\n", [], id="error-at-the-start"),
        pytest.param("class K(Generic[Error]):\n    pass\n", [], id="subscripted-base"),
        pytest.param("def E(Exception):\n    pass\n", [], id="function"),
        pytest.param("raise ValueError('x')\n", [], id="raise-only"),
    ],
)
def test_custom_exception(source: str, expected: list[str]) -> None:
    assert find_symbols("python.custom_exception", "a.py", source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            "match x:\n    case 1:\n        pass\n    case _:\n        pass\n",
            ["<module>"],
            id="two-cases",
        ),
        pytest.param(
            "def f(x):\n match x:\n  case 1: ...\n  case 2: ...\n  case _: ...\n",
            ["f"],
            id="three-cases-in-a-function",
        ),
        pytest.param("match x:\n    case _:\n        pass\n", [], id="one-case"),
        pytest.param("match = 1\ncase = 2\n", [], id="soft-keywords-as-names"),
        pytest.param("if x:\n    pass\nelif y:\n    pass\n", [], id="if-chain"),
    ],
)
def test_pattern_matching(source: str, expected: list[str]) -> None:
    assert find_symbols("python.pattern_matching", "a.py", source) == expected
