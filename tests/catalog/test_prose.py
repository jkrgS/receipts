import pytest

from tests.catalog.prose import is_one_sentence


@pytest.mark.parametrize(
    ("note", "expected"),
    [
        pytest.param("Carries over; adds .NET and Node.js tooling.", True, id="dots-in-names"),
        pytest.param("Carries over; adds more.", True, id="plain-sentence"),
        pytest.param("Carries over. Adds more.", False, id="two-sentences"),
        pytest.param("Carries over! Adds more.", False, id="exclamation-then-sentence"),
        pytest.param("Does it carry over? Yes.", False, id="question-then-sentence"),
        pytest.param("Carries over.\nAdds more.", False, id="newline-between-sentences"),
        pytest.param("Carries over; adds more", False, id="no-final-period"),
        pytest.param("Carries over; adds more!", False, id="exclamation-final"),
    ],
)
def test_is_one_sentence_reads_dots_inside_names_as_part_of_the_sentence(
    note: str, expected: bool
) -> None:
    assert is_one_sentence(note) is expected
