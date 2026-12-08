import pytest

from tests.evidence.detectors.probe import resolve_at_call


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            "x = 1\ndef f(x, y=probe()):\n    pass\n", 1, id="default-ignores-a-parameter"
        ),
        pytest.param(
            "x = 1\n@probe()\ndef f(x):\n    pass\n", 1, id="decorator-ignores-a-parameter"
        ),
        pytest.param("x = 1\ndef f(x, *, y=probe()):\n    pass\n", 1, id="keyword-only-default"),
        pytest.param("x = 1\nasync def f(x, y=probe()):\n    pass\n", 1, id="async-default"),
        pytest.param(
            "x = 1\ndef f(x):\n    x = 2\n    pass\n@probe()\nclass K: ...\n",
            1,
            id="class-decorator",
        ),
        pytest.param("x = 1\nclass K(probe()):\n    x = 2\n", 1, id="base-ignores-the-class-body"),
        pytest.param(
            "x = 1\nclass K(meta=probe()):\n    x = 2\n", 1, id="keyword-ignores-the-class-body"
        ),
        pytest.param("x = 1\nh = lambda x, y=probe(): 0\n", 1, id="lambda-default"),
        pytest.param(
            "def f():\n    x = 2\n    @probe()\n    def g(x):\n        pass\n",
            2,
            id="decorator-in-a-function",
        ),
        pytest.param(
            "def f():\n    x = 2\n    def g(y=probe()):\n        pass\n",
            2,
            id="default-in-a-function",
        ),
        pytest.param(
            "x = 1\nclass K:\n    x = 2\n    @probe()\n    def f(self):\n        pass\n",
            2,
            id="decorator-in-a-class-body-reads-the-class",
        ),
        pytest.param(
            "x = 1\nclass K:\n    x = 2\n    def f(self, y=probe()):\n        pass\n",
            2,
            id="default-in-a-class-body-reads-the-class",
        ),
        pytest.param(
            "x = 1\nclass K:\n    x = 2\n    def f(self, y=lambda: probe()):\n        pass\n",
            1,
            id="lambda-in-a-default-in-a-class-body-never-sees-the-class",
        ),
        pytest.param(
            "x = 1\ndef f(y=lambda: probe()):\n    x = 2\n",
            1,
            id="lambda-in-a-default-reads-the-scope-around",
        ),
        pytest.param(
            "x = 1\ndef f(y=lambda x: probe()):\n    pass\n",
            None,
            id="lambda-parameter-in-a-default",
        ),
        pytest.param(
            "x = 1\n@(lambda g: probe())\ndef f():\n    pass\n", 1, id="lambda-in-a-decorator"
        ),
        pytest.param(
            "x = 1\ndef f(y=(x := 2)):\n    pass\nprobe()\n", None, id="walrus-in-a-default"
        ),
        pytest.param(
            "x = 1\ndef f(*, y=(x := 2)):\n    pass\nprobe()\n",
            None,
            id="walrus-in-a-keyword-only-default",
        ),
        pytest.param(
            "x = 1\n@(x := deco)\ndef f():\n    pass\nprobe()\n", None, id="walrus-in-a-decorator"
        ),
        pytest.param(
            "x = 1\n@(x := deco)\nclass K:\n    pass\nprobe()\n",
            None,
            id="walrus-in-a-class-decorator",
        ),
        pytest.param(
            "x = 1\nclass K((x := Base)):\n    pass\nprobe()\n", None, id="walrus-in-a-base"
        ),
        pytest.param(
            "x = 1\nclass K(meta=(x := Meta)):\n    pass\nprobe()\n",
            None,
            id="walrus-in-a-class-keyword",
        ),
        pytest.param(
            "x = 1\nh = lambda y=(x := 2): y\nprobe()\n", None, id="walrus-in-a-lambda-default"
        ),
        pytest.param(
            "def f():\n    x = 1\n    def g(y=(x := 2)):\n        pass\n    probe()\n",
            None,
            id="walrus-in-a-default-rebinds-the-function-around",
        ),
        pytest.param(
            "x = 1\nclass K:\n    def f(self, y=(x := 2)):\n        pass\nprobe()\n",
            1,
            id="walrus-in-a-default-binds-the-class-not-the-module",
        ),
        pytest.param(
            "x = 1\ndef f(y=lambda z=(x := 2): z):\n    pass\nprobe()\n",
            None,
            id="walrus-in-the-default-of-a-lambda-in-a-default",
        ),
        pytest.param(
            "x = 1\nh = lambda: (x := 2)\nprobe()\n", 1, id="walrus-in-a-lambda-body-is-its-own"
        ),
        pytest.param(
            "x = 1\ndef f(y=lambda: (x := 2)):\n    pass\nprobe()\n",
            1,
            id="walrus-in-a-lambda-in-a-default-is-its-own",
        ),
        pytest.param(
            "x = 1\ndef f():\n    y = (x := 2)\nprobe()\n", 1, id="walrus-in-a-body-is-its-own"
        ),
    ],
)
def test_the_parts_of_a_definition_outside_its_body_read_the_scope_around_it(
    source: str, expected: int | None
) -> None:
    assert resolve_at_call(source) == expected
