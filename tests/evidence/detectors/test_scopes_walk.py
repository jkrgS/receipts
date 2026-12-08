import ast

from receipts.evidence.detectors.scopes import map_scopes, walk_nodes, walk_own_nodes
from tests.evidence.detectors.syntax import first_function, parse_expression


def test_map_scopes_names_the_scope_of_every_node_by_id() -> None:
    tree = ast.parse("a = 1\ndef f():\n    b = 2\nclass K:\n    c = 3\n")
    scopes = map_scopes(tree)
    names = {node.id: scopes[id(node)] for node in ast.walk(tree) if isinstance(node, ast.Name)}

    assert names == {"a": "<module>", "b": "f", "c": "K"}


def test_walk_own_nodes_never_enters_a_nested_function_class_or_lambda() -> None:
    function = first_function(
        "def f():\n    a = 1\n    def g():\n        b = 2\n    class C:\n        c = 3\n"
        "    d = lambda: e\n    return a\n"
    )

    names = {node.id for node in walk_own_nodes(function) if isinstance(node, ast.Name)}

    assert names == {"a", "d"}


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
