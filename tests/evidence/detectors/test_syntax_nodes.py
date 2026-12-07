import ast
from textwrap import dedent

import pytest

from receipts.evidence.detectors.syntax import (
    get_status_code,
    holds_depends,
    list_parameters,
    match_definition,
    match_statement,
    split_annotated,
    walk_own_nodes,
)
from tests.evidence.detectors.syntax import first_function, parse_expression


def test_walk_own_nodes_never_enters_a_nested_function_class_or_lambda() -> None:
    function = first_function(
        "def f():\n    a = 1\n    def g():\n        b = 2\n    class C:\n        c = 3\n"
        "    d = lambda: e\n    return a\n"
    )

    names = {node.id for node in walk_own_nodes(function) if isinstance(node, ast.Name)}

    assert names == {"a", "d"}


def test_list_parameters_pair_each_one_with_its_default() -> None:
    function = first_function("def f(a, b=1, /, c=2, *args, d, e=3, **kwargs): pass")

    found = [
        (arg.arg, ast.unparse(default) if default else None)
        for arg, default in list_parameters(function)
    ]

    assert found == [("a", None), ("b", "1"), ("c", "2"), ("d", None), ("e", "3")]


@pytest.mark.parametrize(
    ("source", "base", "metadata"),
    [
        pytest.param("int", "int", [], id="plain"),
        pytest.param("Annotated[int, Depends(f)]", "int", ["Depends(f)"], id="annotated"),
        pytest.param("typing.Annotated[Item, A, B]", "Item", ["A", "B"], id="dotted-and-many"),
        pytest.param("Annotated[int]", "Annotated[int]", [], id="no-metadata"),
        pytest.param("list[int]", "list[int]", [], id="other-subscript"),
    ],
)
def test_split_annotated(source: str, base: str, metadata: list[str]) -> None:
    found_base, found_metadata = split_annotated(parse_expression(source))

    assert found_base is not None
    assert (ast.unparse(found_base), [ast.unparse(item) for item in found_metadata]) == (
        base,
        metadata,
    )


def test_split_annotated_of_no_annotation_is_nothing() -> None:
    assert split_annotated(None) == (None, [])


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("Annotated[Session, Depends(get_session)]", True, id="depends"),
        pytest.param("Annotated[Session, x.Depends(get_session)]", True, id="dotted-depends"),
        pytest.param("Annotated[Session, Wrap(Depends(f))]", True, id="nested-in-metadata"),
        pytest.param("Annotated[Session, Body()]", False, id="other-metadata"),
        pytest.param("Session", False, id="plain"),
        pytest.param("Depends(f)", False, id="not-annotated"),
    ],
)
def test_holds_depends(source: str, expected: bool) -> None:
    assert holds_depends(parse_expression(source)) is expected


def test_match_definition_starts_at_the_first_decorator_and_is_named_after_the_function() -> None:
    function = first_function(
        dedent(
            """\
            @a
            @b(
                1)
            def f():
                pass
            """
        )
    )

    match = match_definition(function)

    assert (match.line_start, match.line_end, match.symbol) == (1, 5, "f")


def test_match_definition_without_decorators_starts_at_its_own_line() -> None:
    tree = ast.parse("x = 1\n\nclass K:\n    y = 2\n")

    match = match_definition(tree.body[1])  # type: ignore[arg-type]  # a class, as the source above says

    assert (match.line_start, match.line_end, match.symbol) == (3, 4, "K")


def test_match_statement_spans_the_node_and_takes_the_given_scope() -> None:
    node = ast.parse("a = f(\n    1,\n)\n").body[0]

    match = match_statement(node, "outer")

    assert (match.line_start, match.line_end, match.symbol) == (1, 3, "outer")


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("E(404)", "404", id="first-argument"),
        pytest.param("E(404, status_code=500)", "404", id="argument-before-keyword"),
        pytest.param("E(detail='x', status_code=404)", "404", id="keyword"),
        pytest.param("E(detail='x')", None, id="neither"),
        pytest.param("E()", None, id="no-arguments"),
    ],
)
def test_get_status_code(source: str, expected: str | None) -> None:
    call = parse_expression(source)
    assert isinstance(call, ast.Call)

    code = get_status_code(call)

    assert (ast.unparse(code) if code else None) == expected
