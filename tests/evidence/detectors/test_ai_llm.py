import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols

ANTHROPIC = "import anthropic\n"
PYDANTIC = "from pydantic_ai import Agent\n"
OPENAI = "import openai\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            ANTHROPIC + "m = client.messages.create(model='x', messages=[])\n",
            ["<module>"],
            id="messages-create",
        ),
        pytest.param(
            OPENAI + "def ask(c):\n    return c.responses.create(model='x')\n",
            ["ask"],
            id="responses-create",
        ),
        pytest.param(
            OPENAI + "r = client.chat.completions.create(model='x')\n",
            ["<module>"],
            id="chat-completions-create",
        ),
        pytest.param(
            "from openai import OpenAI\nr = chat.completions.create(model='x')\n",
            ["<module>"],
            id="from-import-and-short-name",
        ),
        pytest.param(
            ANTHROPIC + "class A:\n    def ask(self):\n        self.c.beta.messages.create()\n",
            ["ask"],
            id="deeper-name-in-a-method",
        ),
        pytest.param(
            PYDANTIC + "r = Agent('m').run_sync('hi')\n", ["<module>"], id="run-on-an-agent-call"
        ),
        pytest.param(
            "import pydantic_ai\nr = pydantic_ai.Agent('m').run_sync('hi')\n",
            ["<module>"],
            id="run-on-a-dotted-agent-call",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nr = agent.run_sync('hi')\n",
            ["<module>"],
            id="run-on-a-module-name",
        ),
        pytest.param(
            PYDANTIC + "agent: Agent = Agent('m')\nr = agent.run_sync('hi')\n",
            ["<module>"],
            id="run-on-an-annotated-module-name",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nasync def f():\n    return await agent.run('hi')\n",
            ["f"],
            id="run-in-a-function-on-the-modules-agent",
        ),
        pytest.param(
            PYDANTIC + "def f():\n    a = Agent('m')\n    return a.run_sync('hi')\n",
            ["f"],
            id="run-on-the-functions-agent",
        ),
        pytest.param(
            PYDANTIC
            + "agent = make()\ndef f():\n    agent = Agent('m')\n    agent.run_sync('x')\n",
            ["f"],
            id="the-function-binds-an-agent-over-the-module",
        ),
        pytest.param(
            PYDANTIC
            + "async def f(a):\n    async with Agent('m').run_stream('x') as r:\n        pass\n",
            ["f"],
            id="run-stream",
        ),
        pytest.param(
            PYDANTIC + "class K:\n    def f(self):\n        a = Agent('m')\n        a.run('x')\n",
            ["f"],
            id="in-a-method",
        ),
        pytest.param(
            PYDANTIC + "agent = make()\ndef f(agent):\n    agent.run_sync('x')\n",
            [],
            id="a-parameter-hides-the-name",
        ),
        pytest.param(
            PYDANTIC
            + "agent = Agent('m')\ndef f():\n    agent = make()\n    agent.run_sync('x')\n",
            [],
            id="the-function-binds-another-value-over-the-modules-agent",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nagent = Agent('n')\nagent.run_sync('x')\n",
            [],
            id="a-name-bound-twice",
        ),
        pytest.param(
            PYDANTIC + "def f():\n    a = Agent('m')\n    a = None\n    a.run_sync('x')\n",
            [],
            id="a-name-rebound",
        ),
        pytest.param(PYDANTIC + "agent.run_sync('x')\n", [], id="a-name-never-bound"),
        pytest.param(
            PYDANTIC + "runner = Runner('m')\nrunner.run_sync('x')\n", [], id="not-an-agent"
        ),
        pytest.param(PYDANTIC + "r = Runner('m').run_sync('x')\n", [], id="run-on-another-call"),
        pytest.param(PYDANTIC + "agent = Agent('m')\nagent.iter('x')\n", [], id="another-method"),
        pytest.param(PYDANTIC + "agent = Agent('m')\n", [], id="an-agent-never-run"),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nx = agent.run_sync\n", [], id="run-not-called"
        ),
        pytest.param("m = client.messages.create(model='x')\n", [], id="no-llm-import"),
        pytest.param(
            "import requests\nm = client.messages.create(model='x')\n", [], id="another-import"
        ),
        pytest.param(
            "from .anthropic import x\nm = client.messages.create()\n", [], id="relative-import"
        ),
        pytest.param(ANTHROPIC + "m = client.messages.create_x()\n", [], id="longer-method"),
        pytest.param(
            ANTHROPIC + "m = db.messages.insert(x)\n", [], id="another-method-of-messages"
        ),
        pytest.param(ANTHROPIC + "m = client.create(x)\n", [], id="create-alone"),
        pytest.param(ANTHROPIC + "m = client.messages.create(\n", [], id="does-not-parse"),
    ],
)
def test_llm_call(source: str, expected: list[str]) -> None:
    assert find_symbols("ai.llm_call", "app/llm.py", source) == expected


def test_an_agent_run_spans_the_call() -> None:
    source = PYDANTIC + "agent = Agent('m')\nr = agent.run_sync(\n    'hi',\n)\n"

    assert find_spans("ai.llm_call", "app/llm.py", source) == [(3, 5)]


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            OPENAI + "r = client.responses.create(model='x')\n", ["<module>"], id="responses"
        ),
        pytest.param(
            OPENAI + "def f(c):\n    return c.chat.completions.create(model='x')\n",
            ["f"],
            id="chat-completions",
        ),
        pytest.param(
            "from openai import OpenAI\nr = client.responses.create()\n", ["<module>"], id="from"
        ),
        pytest.param(
            "import openai.types\nr = client.responses.create()\n", ["<module>"], id="submodule"
        ),
        pytest.param(ANTHROPIC + "r = client.responses.create()\n", [], id="a-file-without-openai"),
        pytest.param(
            OPENAI + "r = client.messages.create()\n", [], id="anthropics-call-in-an-openai-file"
        ),
        pytest.param(OPENAI + "r = client.responses.parse()\n", [], id="parse"),
        pytest.param(OPENAI + "r = client.chat.completions.list()\n", [], id="another-method"),
        pytest.param(OPENAI + "r = client.completions.create()\n", [], id="completions-alone"),
        pytest.param("r = client.responses.create()\n", [], id="no-import"),
        pytest.param(OPENAI + "r = client.responses.create(\n", [], id="does-not-parse"),
    ],
)
def test_openai_call(source: str, expected: list[str]) -> None:
    assert find_symbols("ai.openai_call", "app/llm.py", source) == expected
