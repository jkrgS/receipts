import ast

import pytest

from receipts.evidence.detectors.syntax import (
    calls_method,
    get_receiver,
    imports,
    map_scopes,
    match_imports,
    walk_nodes,
    walk_own_nodes,
)
from tests.evidence.detectors.syntax import parse_expression


@pytest.mark.parametrize(
    ("source", "names", "expected"),
    [
        pytest.param("x.run()", ("run",), True, id="method"),
        pytest.param("a.b.run(1)", ("run",), True, id="deeper-receiver"),
        pytest.param("make().run()", ("run",), True, id="call-receiver"),
        pytest.param("x[0].run()", ("run",), True, id="subscript-receiver"),
        pytest.param("x.run()", ("go", "run"), True, id="any-of-several"),
        pytest.param("run()", ("run",), False, id="bare-function"),
        pytest.param("x.go()", ("run",), False, id="another-method"),
        pytest.param("x.run_sync()", ("run",), False, id="longer-method"),
        pytest.param("x.run", ("run",), False, id="not-called"),
        pytest.param("x.run()()", ("run",), False, id="call-of-a-call"),
        pytest.param("x.y()", (), False, id="no-names"),
    ],
)
def test_calls_method(source: str, names: tuple[str, ...], expected: bool) -> None:
    assert calls_method(parse_expression(source), *names) is expected


def test_get_receiver_gives_what_a_method_is_called_on() -> None:
    call = parse_expression("a.b.run(1)")

    assert isinstance(call, ast.Call)
    receiver = get_receiver(call)
    assert receiver is not None
    assert ast.unparse(receiver) == "a.b"


def test_get_receiver_gives_none_for_a_plain_call() -> None:
    call = parse_expression("run(1)")

    assert isinstance(call, ast.Call)
    assert get_receiver(call) is None


@pytest.mark.parametrize(
    ("source", "modules", "expected"),
    [
        pytest.param("import jwt", ("jwt", "jose"), True, id="first-of-two"),
        pytest.param("from jose import jws", ("jwt", "jose"), True, id="second-of-two"),
        pytest.param("import jose.jwt", ("jwt", "jose"), True, id="submodule-of-the-second"),
        pytest.param("import os", ("jwt", "jose"), False, id="neither"),
        pytest.param("import jwt_utils", ("jwt", "jose"), False, id="longer-name"),
        pytest.param("import jwt", (), False, id="no-modules"),
    ],
)
def test_imports_takes_several_modules(
    source: str, modules: tuple[str, ...], expected: bool
) -> None:
    assert imports(ast.parse(source), *modules) is expected


def test_map_scopes_names_the_scope_of_every_node_by_id() -> None:
    tree = ast.parse("a = 1\ndef f():\n    b = 2\nclass K:\n    c = 3\n")
    scopes = map_scopes(tree)
    names = {node.id: scopes[id(node)] for node in ast.walk(tree) if isinstance(node, ast.Name)}

    assert names == {"a": "<module>", "b": "f", "c": "K"}


def test_match_imports_matches_each_import_of_the_modules_in_order_with_its_scope() -> None:
    source = "import b\nimport a.x\ndef f():\n    from a import y\nimport c\n"

    found = [
        (match.line_start, match.line_end, match.symbol)
        for match in match_imports(ast.parse(source), "a", "b")
    ]

    assert found == [(1, 1, "<module>"), (2, 2, "<module>"), (4, 4, "f")]


def test_match_imports_spans_a_statement_over_several_lines() -> None:
    tree = ast.parse("from a import (\n    x,\n    y,\n)\n")

    assert [(m.line_start, m.line_end) for m in match_imports(tree, "a")] == [(1, 4)]


def test_match_imports_skips_relative_imports_and_other_modules() -> None:
    tree = ast.parse("from .a import x\nimport ab\nimport os\n")

    assert list(match_imports(tree, "a")) == []


def test_walk_own_nodes_of_a_lambda_walks_its_body_but_never_a_lambda_inside() -> None:
    lam = parse_expression("lambda q: agent.run(q, lambda: inner.deep())")
    assert isinstance(lam, ast.Lambda)

    attributes = [node.attr for node in walk_own_nodes(lam) if isinstance(node, ast.Attribute)]

    assert attributes == ["run"]


def test_walk_nodes_walks_each_root_and_what_is_under_it_in_order() -> None:
    roots = [parse_expression("a.b(c)"), parse_expression("d")]

    names = [node.id for node in walk_nodes(roots) if isinstance(node, ast.Name)]

    assert names == ["a", "c", "d"]


def test_walk_nodes_yields_a_nested_lambda_but_never_enters_it() -> None:
    root = parse_expression("f(lambda q: agent.run(q), g)")

    nodes = list(walk_nodes([root]))

    assert any(isinstance(node, ast.Lambda) for node in nodes)
    assert [node.id for node in nodes if isinstance(node, ast.Name)] == ["f", "g"]


def test_walk_nodes_stops_at_a_root_that_is_itself_a_lambda() -> None:
    root = parse_expression("lambda q: agent.run(q)")

    assert list(walk_nodes([root])) == [root]


def test_walk_nodes_takes_no_roots() -> None:
    assert list(walk_nodes([])) == []
