import ast
from textwrap import dedent

import pytest

from receipts.evidence.detectors.bindings import walk_bound


def read_number(node: ast.expr) -> int | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, int) else None


def resolve_at_call(source: str, name: str = "x") -> int | None:
    """Return what the name resolves to at the call of `probe()` in the source."""
    for node, resolve in walk_bound(ast.parse(dedent(source)), read_number):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "probe":
            return resolve(name)
    raise AssertionError("no probe call")


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("x = 1\nprobe()\n", 1, id="module-binding"),
        pytest.param("x: int = 2\nprobe()\n", 2, id="annotated"),
        pytest.param("x = y = 3\nprobe()\n", 3, id="chained"),
        pytest.param("x = 1\ndef f():\n    probe()\n", 1, id="function-falls-back-to-module"),
        pytest.param("x = 1\ndef f():\n    x = 2\n    probe()\n", 2, id="function-binding-wins"),
        pytest.param("x = 1\ndef f(x):\n    probe()\n", None, id="parameter-hides-module"),
        pytest.param("x = 1\ndef f():\n    x = 2\n    x = 3\n    probe()\n", None, id="rebound"),
        pytest.param("x = 1\nx = 1\nprobe()\n", None, id="bound-twice-to-the-same-value"),
        pytest.param("x = f()\nprobe()\n", None, id="not-a-value-the-reader-takes"),
        pytest.param("x = 1\nx += 1\nprobe()\n", None, id="augmented"),
        pytest.param("probe()\n", None, id="never-bound"),
        pytest.param("def f():\n    x = 1\nprobe()\n", None, id="another-function-binds-it"),
        pytest.param("x = 1\nh = lambda: probe()\n", 1, id="lambda-falls-back-to-module"),
        pytest.param(
            "def f():\n    x = 2\n    return lambda: probe()\n", 2, id="lambda-sees-the-function"
        ),
        pytest.param("x = 1\nh = lambda x: probe()\n", None, id="lambda-parameter-hides-module"),
        pytest.param(
            "def f():\n    x = 2\n    return lambda *x: probe()\n",
            None,
            id="lambda-star-parameter-hides-function",
        ),
        pytest.param("x = 1\nh = lambda a: lambda b: probe()\n", 1, id="nested-lambda"),
        pytest.param(
            "x = 1\nh = lambda x: lambda b: probe()\n", None, id="outer-lambda-parameter-hides"
        ),
        pytest.param("x = 1\nclass K:\n    probe()\n", 1, id="class-body-falls-back-to-module"),
        pytest.param("x = 1\nclass K:\n    x = 2\n    probe()\n", 2, id="class-binding-wins"),
        pytest.param(
            "class K:\n    x = 2\n    def f(self):\n        probe()\n",
            None,
            id="method-never-sees-the-class",
        ),
        pytest.param(
            "x = 1\nclass K:\n    x = 2\n    h = lambda: probe()\n", 2, id="lambda-in-a-class-body"
        ),
    ],
)
def test_a_name_resolves_to_the_value_it_is_bound_to_once(
    source: str, expected: int | None
) -> None:
    assert resolve_at_call(source) == expected


def test_a_nested_function_falls_back_to_the_module_not_to_the_function_around_it() -> None:
    source = "x = 1\ndef outer():\n    x = 2\n    def inner():\n        probe()\n"

    assert resolve_at_call(source) == 1
