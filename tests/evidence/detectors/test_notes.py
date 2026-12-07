import pytest

from tests.evidence.detectors.cases import find_spans, find_symbols

NOTE = ("word " * 120).strip() + "\n"
SHORT = ("word " * 119).strip() + "\n"


@pytest.mark.parametrize(
    ("path", "text", "expected"),
    [
        pytest.param("learning/python/level-1.md", NOTE, ["python/level-1"], id="level-1"),
        pytest.param("learning/fastapi/level-5.md", NOTE, ["fastapi/level-5"], id="level-5"),
        pytest.param(
            "proj/learning/github-actions/level-2.md", NOTE, ["github-actions/level-2"], id="nested"
        ),
        pytest.param(
            "learning/python/level-1.md", "word\n" * 150, ["python/level-1"], id="many-lines"
        ),
        pytest.param("learning/python/level-1.md", SHORT, [], id="119-words"),
        pytest.param("learning/python/level-1.md", "  \n\n", [], id="blank"),
        pytest.param("learning/python/level-1.md", "", [], id="empty"),
        pytest.param("learning/python/level-0.md", NOTE, [], id="level-0"),
        pytest.param("learning/python/level-6.md", NOTE, [], id="level-6"),
        pytest.param("learning/python/level-10.md", NOTE, [], id="level-10"),
        pytest.param("learning/python/notes.md", NOTE, [], id="another-name"),
        pytest.param("learning/level-1.md", NOTE, [], id="no-skill-folder"),
        pytest.param("learning/a/b/level-1.md", NOTE, [], id="too-deep"),
        pytest.param("mylearning/python/level-1.md", NOTE, [], id="folder-with-a-longer-name"),
        pytest.param("learning/python/level-1.txt", NOTE, [], id="another-extension"),
    ],
)
def test_level_note(path: str, text: str, expected: list[str]) -> None:
    assert find_symbols("notes.level_note", path, text) == expected


def test_a_note_matches_the_whole_file() -> None:
    text = "one two\n" * 60 + "\n"

    assert find_spans("notes.level_note", "learning/sql/level-3.md", text) == [(1, 61)]
