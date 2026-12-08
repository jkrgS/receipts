import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols

TRY = "try:\n    call()\nexcept {}:\n    pass\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(TRY.format("anthropic.APIError"), ["<module>"], id="anthropic"),
        pytest.param(TRY.format("openai.RateLimitError"), ["<module>"], id="openai"),
        pytest.param(
            TRY.format("pydantic_ai.exceptions.UnexpectedModelBehavior"),
            ["<module>"],
            id="pydantic-ai-dotted-deeper",
        ),
        pytest.param(
            "def ask():\n    try:\n        call()\n    except openai.APIError:\n        pass\n",
            ["ask"],
            id="in-a-function",
        ),
        pytest.param(
            TRY.format("ValueError") + TRY.format("anthropic.APIError"),
            ["<module>"],
            id="a-later-handler",
        ),
        pytest.param(
            "from anthropic import APIError\n" + TRY.format("APIError"),
            ["<module>"],
            id="imported-from-the-package",
        ),
        pytest.param(
            "from anthropic.types import Overloaded\n" + TRY.format("Overloaded"),
            ["<module>"],
            id="imported-from-a-submodule",
        ),
        pytest.param(
            "from openai import RateLimitError as Limit\n" + TRY.format("Limit"),
            ["<module>"],
            id="imported-under-another-name",
        ),
        pytest.param(
            TRY.format("(ValueError, anthropic.APIError)"), ["<module>"], id="tuple-with-dotted"
        ),
        pytest.param(
            "from openai import APIError\n" + TRY.format("(ValueError, APIError)"),
            ["<module>"],
            id="tuple-with-imported",
        ),
        pytest.param(
            "from openai import APIError\n" + TRY.format("(APIError, ValueError)"),
            ["<module>"],
            id="tuple-with-imported-first",
        ),
        pytest.param(
            "try:\n    call()\nexcept* openai.APIError:\n    pass\n", ["<module>"], id="except-star"
        ),
        pytest.param("agent = FallbackModel(a, b)\n", ["<module>"], id="fallback-model-call"),
        pytest.param("m = models.ModelFallback(a, b)\n", ["<module>"], id="model-fallback-call"),
        pytest.param(
            "from pydantic_ai.models.fallback import FallbackModel\n",
            ["<module>"],
            id="fallback-model-import",
        ),
        pytest.param(
            "from x import ModelFallback as M\n", ["<module>"], id="model-fallback-import"
        ),
        pytest.param(TRY.format("ValueError"), [], id="another-exception"),
        pytest.param(TRY.format("(ValueError, KeyError)"), [], id="tuple-of-others"),
        pytest.param("try:\n    call()\nexcept:\n    pass\n", [], id="bare-except"),
        pytest.param(TRY.format("APIError"), [], id="a-name-the-file-never-imports"),
        pytest.param(
            "from requests import HTTPError\n" + TRY.format("HTTPError"),
            [],
            id="imported-from-another-package",
        ),
        pytest.param(
            "from .openai import APIError\n" + TRY.format("APIError"), [], id="relative-import"
        ),
        pytest.param("import anthropic\n" + TRY.format("Exception"), [], id="the-import-alone"),
        pytest.param("import openai as oa\n" + TRY.format("oa.APIError"), [], id="aliased-package"),
        pytest.param(
            "import anthropic as a\n" + TRY.format("(ValueError, a.APIError)"),
            [],
            id="aliased-package-in-a-tuple",
        ),
        pytest.param(TRY.format("openai_helpers.Error"), [], id="longer-package-name"),
        pytest.param(TRY.format("myopenai.APIError"), [], id="longer-prefix"),
        pytest.param(
            "from openai import APIError\ntry:\n    call()\nfinally:\n    pass\n",
            [],
            id="try-without-handlers",
        ),
        pytest.param(
            "import openai\nx = openai.APIError\ny = [ValueError]\n", [], id="a-mention-outside-try"
        ),
        pytest.param("agent = MyFallbackModel(a)\n", [], id="longer-call-name"),
        pytest.param("agent = FallbackModels(a)\n", [], id="longer-name"),
        pytest.param("agent = FallbackModel\n", [], id="fallback-not-called"),
        pytest.param("from x import FallbackModels\n", [], id="another-import"),
        pytest.param("try:\n    call()\nexcept openai.APIError\n", [], id="does-not-parse"),
    ],
)
def test_failure_handling(source: str, expected: list[str]) -> None:
    assert find_symbols("ai.failure_handling", "app/llm.py", source) == expected


def test_a_handled_try_spans_the_whole_statement() -> None:
    source = "x = 1\n" + TRY.format("openai.APIError") + "y = 2\n"

    assert find_spans("ai.failure_handling", "app/llm.py", source) == [(2, 5)]


def test_each_handled_try_and_fallback_matches_in_order() -> None:
    source = TRY.format("openai.APIError") + "m = FallbackModel(a)\n" + TRY.format("anthropic.X")

    assert find_spans("ai.failure_handling", "app/llm.py", source) == [(1, 4), (5, 5), (6, 9)]
