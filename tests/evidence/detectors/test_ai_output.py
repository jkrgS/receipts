import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols

OPENAI = "import openai\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param("agent = Agent('m', output_type=Report)\n", ["<module>"], id="agent"),
        pytest.param(
            "import pydantic_ai\ndef f():\n    return pydantic_ai.Agent('m', output_type=R)\n",
            ["f"],
            id="dotted-agent-in-a-function",
        ),
        pytest.param(
            OPENAI + "r = client.responses.parse(model='x', text_format=Report)\n",
            ["<module>"],
            id="responses-parse",
        ),
        pytest.param(
            OPENAI + "r = client.responses.create(model='x', text_format=Report)\n",
            ["<module>"],
            id="responses-create",
        ),
        pytest.param(
            OPENAI + "r = client.beta.chat.completions.parse(response_format=Report)\n",
            ["<module>"],
            id="chat-parse",
        ),
        pytest.param(
            OPENAI + "def f(c):\n    return c.chat.completions.create(response_format={})\n",
            ["f"],
            id="chat-create",
        ),
        pytest.param(
            OPENAI + "r = client.responses.parse(model='x', **options, text_format=R)\n",
            ["<module>"],
            id="keyword-among-others",
        ),
        pytest.param("agent = Agent('m')\n", [], id="agent-without-the-keyword"),
        pytest.param("agent = Agent('m', result_type=R)\n", [], id="another-keyword"),
        pytest.param("agent = Agent('m', R)\n", [], id="positional"),
        pytest.param("agent = MyAgent('m', output_type=R)\n", [], id="longer-name"),
        pytest.param("agent = Agent\n", [], id="agent-not-called"),
        pytest.param(OPENAI + "r = client.responses.parse(model='x')\n", [], id="parse-alone"),
        pytest.param(OPENAI + "r = client.responses.create(**options)\n", [], id="only-unpacked"),
        pytest.param(
            OPENAI + "r = client.messages.create(response_format=R)\n", [], id="another-call"
        ),
        pytest.param(
            OPENAI + "r = client.responses.list(text_format=R)\n", [], id="another-method"
        ),
        pytest.param(
            "import anthropic\nr = client.responses.parse(text_format=R)\n",
            [],
            id="a-file-without-openai",
        ),
        pytest.param("r = client.responses.parse(text_format=R)\n", [], id="no-import"),
        pytest.param("agent = Agent('m', output_type=R\n", [], id="does-not-parse"),
    ],
)
def test_structured_output(source: str, expected: list[str]) -> None:
    assert find_symbols("ai.structured_output", "app/llm.py", source) == expected


def test_a_structured_output_spans_the_call() -> None:
    source = "x = 1\nagent = Agent(\n    'm',\n    output_type=R,\n)\n"

    assert find_spans("ai.structured_output", "app/llm.py", source) == [(2, 5)]
