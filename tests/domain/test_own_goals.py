import pytest

from receipts.domain.own_goals import (
    KEYWORD_LEVEL,
    MAX_OWN_SKILLS,
    OWN_PREFIX,
    is_own_key,
    match_words,
    own_goal,
    own_key,
)
from receipts.domain.profile import Goal, GoalKind
from receipts.domain.skills import Skill, SkillGraph

SLACK = "a Slack bot that summarizes threads"


def named(graph: SkillGraph, text: str) -> tuple[str, ...]:
    """Return the names of the skills the words name, in order."""
    return tuple(graph[skill_id].name for skill_id in match_words(text, graph))


def test_the_constants_are_the_specs() -> None:
    assert (OWN_PREFIX, KEYWORD_LEVEL, MAX_OWN_SKILLS) == ("own:", 2, 8)


def test_an_own_key_is_the_prefix_a_cut_slug_and_a_hash() -> None:
    key = own_key(SLACK)

    assert key.startswith("own:a-slack-bot-that-summarizes-thre-")
    assert len(key.removeprefix("own:a-slack-bot-that-summarizes-thre-")) == 6


def test_an_own_key_ignores_case() -> None:
    assert own_key(SLACK.upper()) == own_key(SLACK)


def test_texts_that_share_their_first_32_characters_get_different_keys() -> None:
    first = own_key("a Slack bot that summarizes threads daily")
    second = own_key("a Slack bot that summarizes threads weekly")

    assert first != second
    assert first.rsplit("-", 1)[0] == second.rsplit("-", 1)[0]


def test_the_slug_drops_a_trailing_dash_after_the_cut() -> None:
    # Character 32 is the dash between "word" and "x", which the cut must not leave behind.
    key = own_key("a" * 31 + " x")

    assert key.startswith(f"own:{'a' * 31}-")
    assert key.count("-") == 1


def test_a_text_without_ascii_letters_has_an_empty_slug() -> None:
    assert own_key("日本語の目標").startswith("own:-")


@pytest.mark.parametrize(("key", "expected"), [("own:a-b-123456", True), ("stack:python", False)])
def test_is_own_key_reads_the_prefix(key: str, expected: bool) -> None:
    assert is_own_key(key) is expected


def test_an_own_goal_is_a_project_with_its_words_as_the_title() -> None:
    goal = own_goal(SLACK, {3: 2, 1: 3})

    assert goal == Goal(GoalKind.PROJECT, own_key(SLACK), SLACK, {3: 2, 1: 3})
    assert list(goal.targets) == [3, 1]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("a FastAPI service with Redis and pytest", ("FastAPI", "Redis", "Automation Testing")),
        ("a Flask API with Postgres", ("Flask", "API", "PostgreSQL")),
        ("a REST API in Go", ("REST API",)),
        ("postgresql or sqlite", ("PostgreSQL", "SQLite")),
        ("a game in C#", ("C#",)),
        ("a nodejs backend", ("Node.js",)),
        ("a mobile app that suggests my next run", ()),
        ("a bot that can react to messages", ()),
        ("bootstrap a design system", ()),
        ("a project management app for my team", ()),
        (SLACK, ()),
    ],
)
def test_match_words_reads_the_specs_table(
    graph: SkillGraph, text: str, expected: tuple[str, ...]
) -> None:
    assert named(graph, text) == expected


@pytest.mark.parametrize(
    "text", ["a react app", "an express server", "the next step", "node and go"]
)
def test_match_words_leaves_out_aliases_that_are_ordinary_words(
    graph: SkillGraph, text: str
) -> None:
    assert named(graph, text) == ()


@pytest.mark.parametrize(
    "text", ["a Flask app", "a flask app", "a FLASK app", "a Pandas job", "a pandas job"]
)
def test_match_words_reads_flask_and_pandas_in_any_case(graph: SkillGraph, text: str) -> None:
    assert len(named(graph, text)) == 1


@pytest.mark.parametrize(
    ("cased", "lowered"),
    [
        ("Design", "design"),
        ("Mobile", "mobile"),
        ("API", "api"),
        ("Bootstrap", "bootstrap"),
        ("Project Management", "project management"),
    ],
)
def test_a_cased_name_matches_as_the_graph_spells_it(
    graph: SkillGraph, cased: str, lowered: str
) -> None:
    assert named(graph, f"learn {cased} well") == (cased,)
    assert named(graph, f"learn {lowered} well") == ()


def test_the_keyword_aliases_name_their_skills(graph: SkillGraph) -> None:
    assert named(graph, "k8s with gha and an LLM, tested by pytest") == (
        "Kubernetes",
        "GitHub Actions",
        "AI Engineering",
        "Automation Testing",
    )


def test_a_phrase_of_two_letters_is_left_out(graph: SkillGraph) -> None:
    assert named(graph, "an AI and QA tool in C#") == ("C#",)


def test_a_phrase_inside_a_word_does_not_match(graph: SkillGraph) -> None:
    assert named(graph, "javascripted gitlabs redisx 2sql") == ()


def test_a_phrase_next_to_punctuation_matches(graph: SkillGraph) -> None:
    assert named(graph, "(redis), docker; git/python.") == ("Redis", "Docker", "Git", "Python")


def test_the_longer_phrase_takes_the_overlap(graph: SkillGraph) -> None:
    assert named(graph, "postgresql") == ("PostgreSQL",)
    assert named(graph, "a REST API") == ("REST API",)
    assert named(graph, "azure devops") == ("Azure DevOps",)


def test_a_skill_named_twice_counts_once_at_its_first_mention(graph: SkillGraph) -> None:
    assert named(graph, "redis, then nodejs and redis, then Node.js") == ("Redis", "Node.js")


def test_a_text_that_names_ten_skills_gives_the_first_eight(graph: SkillGraph) -> None:
    text = "python sql redis docker git jwt json linux html css"

    assert named(graph, text) == (
        "Python",
        "SQL",
        "Redis",
        "Docker",
        "Git",
        "JWT",
        "JSON",
        "Linux",
    )


def test_equal_length_candidates_are_tried_in_alphabetical_order() -> None:
    skills = (Skill(1, "Foo Bar", "foo-bar", None), Skill(2, "Bar Baz", "bar-baz", None))
    graph = SkillGraph(skills, builds_on=(), extra={}, aliases={})

    assert match_words("foo bar baz", graph) == (2,)


def test_a_graph_without_the_keyword_aliases_still_matches_names() -> None:
    graph = SkillGraph((Skill(1, "Redis", "redis", None),), builds_on=(), extra={}, aliases={})

    assert match_words("redis and pytest", graph) == (1,)
