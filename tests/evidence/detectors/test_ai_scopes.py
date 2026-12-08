import pytest

from tests.evidence.detectors.cases import find_symbols

PYDANTIC = "from pydantic_ai import Agent\n"


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nh = lambda q: agent.run_sync(q)\n",
            ["<module>"],
            id="lambda-runs-the-modules-agent",
        ),
        pytest.param(
            PYDANTIC + "h = lambda q: Agent('m').run_sync(q)\n",
            ["<module>"],
            id="lambda-runs-an-agent-call",
        ),
        pytest.param(
            PYDANTIC + "def f():\n    a = Agent('m')\n    return lambda q: a.run_sync(q)\n",
            ["f"],
            id="lambda-runs-the-functions-agent",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nh = lambda a: lambda q: agent.run_sync(q)\n",
            ["<module>"],
            id="lambda-in-a-lambda",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nh = lambda agent: agent.run_sync('x')\n",
            [],
            id="lambda-parameter-hides-the-agent",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nh = lambda *agent: agent.run_sync('x')\n",
            [],
            id="lambda-star-parameter-hides-the-agent",
        ),
        pytest.param(
            PYDANTIC + "h = lambda q: agent.run_sync(q)\n", [], id="lambda-on-a-name-never-bound"
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nclass K:\n    r = agent.run_sync('x')\n",
            ["K"],
            id="class-body-runs-the-modules-agent",
        ),
        pytest.param(
            PYDANTIC + "class K:\n    a = Agent('m')\n    r = a.run_sync('x')\n",
            ["K"],
            id="class-body-runs-its-own-agent",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nclass K:\n    agent = make()\n    r = agent.run('x')\n",
            [],
            id="class-binding-hides-the-modules-agent",
        ),
        pytest.param(
            PYDANTIC
            + "agent = Agent('m')\nclass K:\n    agent = make()\n    h = lambda: agent.run('x')\n",
            ["K"],
            id="lambda-in-a-class-reads-the-modules-agent",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\n" + "@agent.run_sync('x')\ndef f(agent):\n    pass\n",
            ["f"],
            id="decorator-reads-the-scope-around",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\ndef f(agent, r=agent.run_sync('x')):\n    pass\n",
            ["f"],
            id="default-reads-the-scope-around",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nclass K(Base, flag=agent.run_sync('x')):\n    pass\n",
            ["K"],
            id="class-keyword",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nclass K(agent.run('x')):\n    agent = make()\n",
            ["K"],
            id="class-base-ignores-the-class-body",
        ),
        pytest.param(
            PYDANTIC + "def f(agent, r=agent.run_sync('x')):\n    pass\n",
            [],
            id="default-never-sees-the-parameter",
        ),
        pytest.param(
            PYDANTIC
            + "agent = Agent('m')\ndef f(x=(agent := make())):\n    pass\nagent.run('x')\n",
            [],
            id="walrus-in-a-default-rebinds-the-agent",
        ),
        pytest.param(
            PYDANTIC + "agent = Agent('m')\nh = lambda r=agent.run_sync('x'): r\n",
            ["<module>"],
            id="lambda-default",
        ),
        pytest.param(
            PYDANTIC + "class K:\n    a = Agent('m')\n    h = lambda: a.run('x')\n",
            [],
            id="lambda-in-a-class-never-sees-the-class-agent",
        ),
        pytest.param(
            PYDANTIC + "def f():\n    a = Agent('m')\n    def g():\n        return a.run('x')\n",
            ["g"],
            id="nested-function-runs-the-agent-of-the-function-around",
        ),
        pytest.param(
            PYDANTIC
            + "agent = Agent('m')\ndef f():\n    agent = make()\n    def g():\n"
            + "        agent.run(1)\n",
            [],
            id="the-function-around-hides-the-modules-agent",
        ),
        pytest.param(
            PYDANTIC + "class K:\n    a = Agent('m')\n    def f(self):\n        a.run('x')\n",
            [],
            id="method-never-sees-the-class-agent",
        ),
    ],
)
def test_llm_call_in_lambdas_and_class_bodies(source: str, expected: list[str]) -> None:
    assert find_symbols("ai.llm_call", "app/llm.py", source) == expected
