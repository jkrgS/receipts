import ast
from textwrap import dedent

from receipts.evidence.detectors.scopes import (
    walk_scoped,
)


def test_walk_scoped_names_the_nearest_function_or_class_around_every_node() -> None:
    tree = ast.parse(
        dedent(
            """\
            x = 1
            @deco
            def outer(a: int = DEFAULT):
                y = 2
                def inner():
                    z = 3
            class K:
                w = 4
            """
        )
    )
    scopes = {
        node.id: scope
        for node, scope in walk_scoped(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store | ast.Load)
    }

    assert scopes == {
        "x": "<module>",
        "deco": "outer",
        "int": "outer",
        "DEFAULT": "outer",
        "y": "outer",
        "z": "inner",
        "w": "K",
    }


def test_walk_scoped_gives_a_definition_the_scope_around_it_and_visits_in_source_order() -> None:
    tree = ast.parse("def a():\n    def b(): pass\nclass C: pass\n")

    visited = [(node.name, scope) for node, scope in walk_scoped(tree) if hasattr(node, "name")]

    assert visited == [("a", "<module>"), ("b", "a"), ("C", "<module>")]
