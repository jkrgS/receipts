from textwrap import dedent

import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols


@pytest.mark.parametrize(
    ("path", "source", "expected"),
    [
        pytest.param("a.py", "def f(a: int, b: str) -> bool:\n    ...\n", ["f"], id="typed"),
        pytest.param("a.py", "def f() -> None:\n    ...\n", ["f"], id="no-parameters"),
        pytest.param("a.py", "async def f(a: int) -> int:\n    ...\n", ["f"], id="async"),
        pytest.param(
            "a.py",
            "def f(a: int, /, b: int, *args: int, c: int, **kw: int) -> int:\n    ...\n",
            ["f"],
            id="every-kind-of-parameter",
        ),
        pytest.param(
            "a.py", "class K:\n    def m(self, a: int) -> int:\n        ...\n", ["m"], id="self"
        ),
        pytest.param(
            "a.py",
            "class K:\n    @classmethod\n    def m(cls, a: int) -> int:\n        ...\n",
            ["m"],
            id="cls",
        ),
        pytest.param(
            "a.py",
            "def outer():\n    def inner(a: int) -> int:\n        ...\n",
            ["inner"],
            id="nested",
        ),
        pytest.param("a.py", "def f(a: int):\n    ...\n", [], id="missing-return"),
        pytest.param("a.py", "def f(a, b: int) -> int:\n    ...\n", [], id="missing-parameter"),
        pytest.param(
            "a.py", "def f() -> int:\n    ...\n\nx = f()\n", ["f"], id="call-is-not-a-def"
        ),
        pytest.param("a.py", "def f(*args) -> int:\n    ...\n", [], id="untyped-vararg"),
        pytest.param("a.py", "def f(**kw) -> int:\n    ...\n", [], id="untyped-kwarg"),
        pytest.param("a.py", "def f(*, c) -> int:\n    ...\n", [], id="untyped-keyword-only"),
        pytest.param("a.py", "def f(a, self: int) -> int:\n    ...\n", [], id="self-not-first"),
        pytest.param(
            "a.py", "def f(self, a) -> int:\n    ...\n", [], id="self-exempt-but-a-is-not"
        ),
        pytest.param("a.py", "f = lambda a: a\n", [], id="lambda"),
        pytest.param("a.js", "def f(a: int) -> int:\n", [], id="not-a-python-file"),
        pytest.param("a.py", "def (:\n", [], id="does-not-parse"),
        pytest.param(
            "a.py", "def f(a: int) -> int:\n    ...\ndef g(b) -> int:\n    ...\n", ["f"], id="mixed"
        ),
    ],
)
def test_typed_functions(path: str, source: str, expected: list[str]) -> None:
    assert find_symbols("python.typed_functions", path, source) == expected


def test_a_typed_function_spans_from_its_first_decorator_to_its_end() -> None:
    source = dedent(
        """\
        x = 1
        @deco
        @other(1)
        def f(a: int) -> int:
            return a
        """
    )

    assert find_spans("python.typed_functions", "a.py", source) == [(2, 5)]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("@dataclass\nclass A:\n    x: int\n", ["A"], id="bare"),
        pytest.param("@dataclass(frozen=True)\nclass A:\n    x: int\n", ["A"], id="called"),
        pytest.param("@dataclasses.dataclass\nclass A:\n    x: int\n", ["A"], id="dotted"),
        pytest.param("@dataclasses.dataclass(slots=True)\nclass A: ...\n", ["A"], id="dotted-call"),
        pytest.param(
            dedent(
                """\
                @other
                @dataclass
                class A: ...
                """
            ),
            ["A"],
            id="among-decorators",
        ),
        pytest.param("class A:\n    x: int\n", [], id="plain-class"),
        pytest.param("@other\nclass A: ...\n", [], id="other-decorator"),
        pytest.param("@mydataclass\nclass A: ...\n", [], id="longer-name"),
        pytest.param("@dataclass\ndef f(): ...\n", [], id="function-not-class"),
        pytest.param("from dataclasses import dataclass\n", [], id="import-only"),
    ],
)
def test_dataclass(source: str, expected: list[str]) -> None:
    assert find_symbols("python.dataclass", "a.py", source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("x = [a for a in b]\n", ["<module>"], id="list"),
        pytest.param("x = {a for a in b}\n", ["<module>"], id="set"),
        pytest.param("x = {a: 1 for a in b}\n", ["<module>"], id="dict"),
        pytest.param("x = sum(a for a in b)\n", ["<module>"], id="generator-expression"),
        pytest.param("def f():\n    return [a for a in b]\n", ["f"], id="in-a-function"),
        pytest.param("class K:\n    xs = [a for a in b]\n", ["K"], id="in-a-class"),
        pytest.param(
            "x = [[b for b in a] for a in c]\n", ["<module>", "<module>"], id="nested-gives-two"
        ),
        pytest.param("x = [a for a in b] + [c for c in d]\n", ["<module>"] * 2, id="two-on-a-line"),
        pytest.param("x = [1, 2]\ny = (1, 2)\nz = {1: 2}\n", [], id="literals"),
        pytest.param("# [a for a in b]\ns = '[a for a in b]'\n", [], id="comment-and-string"),
        pytest.param("for a in b:\n    pass\n", [], id="for-loop"),
    ],
)
def test_comprehension(source: str, expected: list[str]) -> None:
    assert find_symbols("python.comprehension", "a.py", source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("def f():\n    yield 1\n", ["f"], id="yield"),
        pytest.param("def f():\n    yield from g()\n", ["f"], id="yield-from"),
        pytest.param("async def f():\n    yield 1\n", ["f"], id="async-generator"),
        pytest.param("def f():\n    if x:\n        yield 1\n", ["f"], id="yield-in-a-branch"),
        pytest.param("def f():\n    x = yield\n", ["f"], id="yield-as-an-expression"),
        pytest.param("def f():\n    return 1\n", [], id="return-only"),
        pytest.param("def f():\n    def g():\n        yield 1\n", ["g"], id="only-the-inner-one"),
        pytest.param(
            "def f():\n    class K:\n        def m(self):\n            yield 1\n",
            ["m"],
            id="only-the-method",
        ),
        pytest.param("def f():\n    g = lambda: (yield)\n    return g\n", [], id="lambda-yield"),
        pytest.param("def f():\n    return (a for a in b)\n", [], id="generator-expression"),
        pytest.param("def f():\n    '''yield 1'''\n", [], id="docstring"),
    ],
)
def test_generator(source: str, expected: list[str]) -> None:
    assert find_symbols("python.generator", "a.py", source) == expected
