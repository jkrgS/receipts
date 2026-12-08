"""A transcript and the index hold only text: control characters show as their pictures."""

import pytest

from scripts.agent_logs.curate import Call, Said
from scripts.agent_logs.render import CONTROL_PICTURES, render_index, render_page
from tests.agent_logs.fakes import make_page


def _render(*items: Call | Said, title: str = "Plan the slice") -> str:
    return render_page(make_page(*items, title=title), {1: "01-plan-the-slice.md"})


def test_a_nul_byte_in_a_calls_output_shows_as_its_picture() -> None:
    shown = _render(Call("bash", (), "README.md\x00pyproject.toml\x00"))

    assert "README.md\u2400pyproject.toml\u2400" in shown
    assert "\x00" not in shown


def test_an_escape_and_a_del_in_a_messages_text_show_as_their_pictures() -> None:
    shown = _render(Said("red \x1b[31mtext\x1b[0m\x7f"))

    assert shown.splitlines()[-1] == "red \u241b[31mtext\u241b[0m\u2421"


def test_a_carriage_return_in_a_messages_text_shows_as_its_picture() -> None:
    assert _render(Said("one\rtwo")).splitlines()[-1] == "one\u240dtwo"


def test_a_control_character_in_a_calls_input_shows_as_its_picture() -> None:
    shown = _render(Call("write", (("content", "a\x07b"),), ""))

    assert "content: a\u2407b" in shown


def test_a_control_character_in_a_title_shows_in_the_heading_and_the_index() -> None:
    page = make_page(title="Plan\x00the\x1fslice\x7f")

    assert render_page(page, {}).startswith("# Plan\u2400the\u241fslice\u2421\n")
    assert "[Plan\u2400the\u241fslice\u2421](" in render_index([page])
    assert not any(ord(char) < 0x20 and char != "\n" for char in render_index([page]))


def test_tabs_and_newlines_stay_as_they_are() -> None:
    shown = _render(Said("a\tb\nc"), Call("bash", (), "x\ty\nz"))

    assert "a\tb\nc" in shown
    assert "x\ty\nz" in shown


@pytest.mark.parametrize("code", [*sorted({*range(0x20)} - {0x09, 0x0A}), 0x7F])
def test_every_control_character_but_tab_and_newline_has_a_picture(code: int) -> None:
    picture = "\u2421" if code == 0x7F else chr(0x2400 + code)

    assert _render(Said(f"[{chr(code)}]")).splitlines()[-1] == f"[{picture}]"


def test_the_table_maps_only_the_controls_but_tab_and_newline() -> None:
    assert set(CONTROL_PICTURES) == {*range(0x20), 0x7F} - {0x09, 0x0A}
