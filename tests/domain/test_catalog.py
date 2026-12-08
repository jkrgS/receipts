import pytest

from receipts.domain.catalog import Catalog, GoalTemplate, UnknownGoalError
from receipts.domain.profile import Goal, GoalKind
from receipts.domain.skills import SkillGraph, UnknownSkillError
from receipts.errors import ReceiptsError


@pytest.fixture
def small_catalog(graph: SkillGraph) -> Catalog:
    """A catalog with two goal templates, built over the packaged graph."""

    def resolve_ids(*names: str) -> dict[str, int]:
        """Map each skill name to its id in the packaged graph."""
        return {name: graph.resolve(name).id for name in names}

    backend = resolve_ids("Python", "FastAPI", "Docker")
    chatbot = resolve_ids("Python", "RAG")
    return Catalog(
        version="test",
        goals=(
            GoalTemplate(
                "python-backend",
                GoalKind.ROLE,
                "Python backend engineer",
                ("python backend", "fastapi developer"),
                {backend["Python"]: 3, backend["FastAPI"]: 3, backend["Docker"]: 2},
            ),
            GoalTemplate(
                "rag-chatbot",
                GoalKind.PROJECT,
                "A RAG chatbot over your docs",
                ("rag chatbot", "docs chatbot"),
                {chatbot["Python"]: 2, chatbot["RAG"]: 3},
            ),
        ),
        analogues=(),
    )


@pytest.mark.parametrize(
    "text",
    [
        "python-backend",
        "PYTHON-BACKEND",
        "  python backend engineer ",
        "Python Backend",
        "fastapi developer",
    ],
)
def test_goal_finds_a_template_by_key_title_or_alias(
    small_catalog: Catalog, graph: SkillGraph, text: str
) -> None:
    goal = small_catalog.goal(text, graph)

    assert goal.kind is GoalKind.ROLE
    assert goal.key == "python-backend"
    assert goal.title == "Python backend engineer"


def test_goal_keeps_the_template_targets_in_order(
    small_catalog: Catalog, graph: SkillGraph
) -> None:
    goal = small_catalog.goal("rag-chatbot", graph)

    assert goal.kind is GoalKind.PROJECT
    assert list(goal.targets.items()) == [
        (graph.resolve("Python").id, 2),
        (graph.resolve("RAG").id, 3),
    ]


@pytest.mark.parametrize(
    "text",
    [
        "stack:FastAPI",
        "STACK:fastapi",
        "Stack: FastAPI",
        "  stack:430 ",
        "FastAPI",
        "fastapi",
        "430",
    ],
)
def test_goal_gives_a_stack_goal_for_a_skill(
    small_catalog: Catalog, graph: SkillGraph, text: str
) -> None:
    assert small_catalog.goal(text, graph) == Goal(
        GoalKind.STACK, "stack:fastapi", "New stack: FastAPI", {graph.resolve("FastAPI").id: 3}
    )


def test_goal_resolves_a_stack_skill_by_alias(small_catalog: Catalog, graph: SkillGraph) -> None:
    goal = small_catalog.goal("stack:k8s", graph)

    assert (goal.key, goal.title) == ("stack:kubernetes", "New stack: Kubernetes")


def test_a_stack_prefix_sends_only_a_skill_name_to_the_graph(
    small_catalog: Catalog, graph: SkillGraph
) -> None:
    with pytest.raises(UnknownSkillError) as caught:
        small_catalog.goal("stack:python-backend", graph)

    assert caught.value.text == "python-backend"


@pytest.mark.parametrize("text", ["stack:Pyhton", "stack: Pyhton", "STACK:  Pyhton  "])
def test_an_unknown_stack_skill_raises_unknown_skill_error(
    small_catalog: Catalog, graph: SkillGraph, text: str
) -> None:
    with pytest.raises(UnknownSkillError) as caught:
        small_catalog.goal(text, graph)

    assert caught.value.message == "No skill matches 'Pyhton'."
    assert caught.value.suggestions == ("Python",)


def test_an_unknown_goal_raises_unknown_goal_with_suggestions(
    small_catalog: Catalog, graph: SkillGraph
) -> None:
    with pytest.raises(UnknownGoalError) as caught:
        small_catalog.goal("  Python Backend Engeneer ", graph)

    error = caught.value
    assert isinstance(error, ReceiptsError)
    assert error.text == "Python Backend Engeneer"
    assert error.suggestions == ("python-backend",)
    assert error.message == "No goal matches 'Python Backend Engeneer'."
    assert error.hint == "Did you mean python-backend? Run receipts goals to see them all."


def test_an_unknown_goal_without_a_close_match_points_at_goals_and_stacks(
    small_catalog: Catalog, graph: SkillGraph
) -> None:
    with pytest.raises(UnknownGoalError) as caught:
        small_catalog.goal("zzzzzz", graph)

    assert caught.value.suggestions == ()
    assert caught.value.hint == (
        "Run receipts goals, use stack:<skill>, "
        "or describe yours with receipts profile goal describe."
    )


def test_goal_suggestions_name_at_most_three_distinct_goal_keys(graph: SkillGraph) -> None:
    goals = tuple(
        GoalTemplate(f"data-{suffix}", GoalKind.ROLE, f"Data {suffix}", (), {1: 1})
        for suffix in ("alpha", "beta", "gamma", "delta")
    )
    catalog = Catalog(version="test", goals=goals, analogues=())

    with pytest.raises(UnknownGoalError) as caught:
        catalog.goal("data-omega", graph)

    assert len(caught.value.suggestions) == 3
    assert len(set(caught.value.suggestions)) == 3
