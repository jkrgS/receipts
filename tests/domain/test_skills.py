import json
from importlib.resources import files

import pytest

from receipts.domain.skills import Prerequisite, Skill, SkillGraph, UnknownSkillError, slug
from receipts.errors import ReceiptsError

# Parents come after their children, as Jira and Project Management do in skills.json.
SKILLS = (
    Skill(id=2, name="FastAPI", slug="fastapi", parent_id=1),
    Skill(id=1, name="Python", slug="python", parent_id=None),
    Skill(id=3, name="REST API", slug="rest-api", parent_id=4),
    Skill(id=4, name="API", slug="api", parent_id=None),
    Skill(id=5, name="Node.js", slug="nodejs", parent_id=None),
    Skill(id=6, name="Docker", slug="docker", parent_id=None),
)
EXTRA = {2: (Prerequisite(skill_id=6, why="FastAPI apps ship in containers."),)}


@pytest.fixture
def small_graph() -> SkillGraph:
    """A graph of six hand-built skills, with one extra edge and two aliases."""
    return SkillGraph(
        SKILLS,
        builds_on={2},
        extra=EXTRA,
        aliases={"fast": 2, "node": 5},
    )


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Node.js", "nodejs"),
        ("AWS S3", "aws-s3"),
        ("REST API", "rest-api"),
        ("React.js", "reactjs"),
        ("MS 365", "ms-365"),
        ("C#", "csharp"),
        ("C++", "cpp"),
        (".NET", "dotnet"),
        (".NET Core", "dotnet-core"),
        ("  Dart!  ", "dart"),
    ],
)
def test_slug(name: str, expected: str) -> None:
    assert slug(name) == expected


def test_the_hundred_packaged_skills_have_unique_slugs() -> None:
    rows = json.loads((files("receipts") / "data" / "skills.json").read_text(encoding="utf-8"))
    slugs = [slug(row["name"]) for row in rows]

    assert len(slugs) == 100
    assert len(set(slugs)) == 100


def test_iterating_yields_the_skills_in_input_order(small_graph: SkillGraph) -> None:
    assert tuple(small_graph) == SKILLS


def test_indexing_returns_the_skill_with_that_id(small_graph: SkillGraph) -> None:
    assert small_graph[4].name == "API"
    with pytest.raises(KeyError):
        small_graph[99]


def test_a_builds_on_skill_has_its_parent_first_then_its_extra_edges(
    small_graph: SkillGraph,
) -> None:
    assert small_graph.prerequisites(2) == (
        Prerequisite(skill_id=1, why="Python is the foundation of FastAPI."),
        Prerequisite(skill_id=6, why="FastAPI apps ship in containers."),
    )


def test_a_parent_before_its_child_in_the_input_still_resolves() -> None:
    graph = SkillGraph(SKILLS[::-1], builds_on={2}, extra={}, aliases={})

    assert graph.prerequisites(2)[0].skill_id == 1


def test_a_filing_category_parent_is_not_a_prerequisite(small_graph: SkillGraph) -> None:
    assert small_graph.prerequisites(3) == ()


def test_a_skill_without_a_parent_has_only_its_extra_edges() -> None:
    graph = SkillGraph(SKILLS, builds_on={1}, extra=EXTRA | {1: EXTRA[2]}, aliases={})

    assert graph.prerequisites(1) == EXTRA[2]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("4", "API"),
        (" 4 ", "API"),
        ("rest-api", "REST API"),
        ("REST-API", "REST API"),
        ("nodejs", "Node.js"),
        ("node.js", "Node.js"),
        ("  rest api ", "REST API"),
        ("FASTAPI", "FastAPI"),
        ("fast", "FastAPI"),
        ("Node", "Node.js"),
    ],
)
def test_resolve(small_graph: SkillGraph, text: str, expected: str) -> None:
    assert small_graph.resolve(text).name == expected


@pytest.mark.parametrize(
    ("text", "expected_id"),
    [("7", 7), ("c", 9), ("eee", 11)],
    ids=["id over slug", "slug over name", "name over alias"],
)
def test_resolve_tries_id_then_slug_then_name_then_alias(text: str, expected_id: int) -> None:
    skills = (
        Skill(id=7, name="A", slug="a", parent_id=None),
        Skill(id=8, name="B", slug="7", parent_id=None),
        Skill(id=9, name="C", slug="c", parent_id=None),
        Skill(id=10, name="c", slug="other", parent_id=None),
        Skill(id=11, name="Eee", slug="eee-slug", parent_id=None),
        Skill(id=12, name="F", slug="f", parent_id=None),
    )
    graph = SkillGraph(skills, builds_on=(), extra={}, aliases={"eee": 12})

    assert graph.resolve(text).id == expected_id


def test_an_id_that_names_no_skill_falls_through_to_the_other_lookups() -> None:
    skills = (Skill(id=1, name="42", slug="forty-two", parent_id=None),)
    graph = SkillGraph(skills, builds_on=(), extra={}, aliases={})

    assert graph.resolve("42").id == 1


def test_resolve_raises_unknown_skill_with_suggestions(small_graph: SkillGraph) -> None:
    with pytest.raises(UnknownSkillError) as caught:
        small_graph.resolve("Pyhton")

    error = caught.value
    assert isinstance(error, ReceiptsError)
    assert error.text == "Pyhton"
    assert error.suggestions == ("Python",)
    assert error.message == "No skill matches 'Pyhton'."
    assert error.hint == "Did you mean Python?"


def test_suggestions_are_skill_names_without_duplicates(small_graph: SkillGraph) -> None:
    with pytest.raises(UnknownSkillError) as caught:
        small_graph.resolve("nod-js")

    assert caught.value.suggestions == ("Node.js",)


def test_suggestions_hold_at_most_three_names() -> None:
    skills = tuple(
        Skill(id=index, name=f"Skill {letter}", slug=f"skill-{letter.lower()}", parent_id=None)
        for index, letter in enumerate("ABCDE", start=1)
    )
    graph = SkillGraph(skills, builds_on=(), extra={}, aliases={})

    with pytest.raises(UnknownSkillError) as caught:
        graph.resolve("skill x")

    assert len(caught.value.suggestions) == 3


def test_unknown_skill_without_a_close_match_points_at_skills_json(
    small_graph: SkillGraph,
) -> None:
    with pytest.raises(UnknownSkillError) as caught:
        small_graph.resolve("zzzzzz")

    assert caught.value.suggestions == ()
    assert caught.value.hint == "Use a skill name from skills.json, such as Python or REST API."


def test_resolve_quotes_the_stripped_text_in_the_error(small_graph: SkillGraph) -> None:
    with pytest.raises(UnknownSkillError) as caught:
        small_graph.resolve("  Cobol ")

    assert caught.value.text == "Cobol"
    assert caught.value.message == "No skill matches 'Cobol'."


def test_unknown_skill_error_joins_the_suggestions_in_the_hint() -> None:
    error = UnknownSkillError("Cobol", ["Python", "Perl"])

    assert error.suggestions == ("Python", "Perl")
    assert error.hint == "Did you mean Python, Perl?"
