"""The slug and the file name of a transcript, and the index of the sessions."""

from dataclasses import replace

import pytest

from scripts.agent_logs.render import render_index, slugify
from tests.agent_logs.fakes import MODEL, make_page


@pytest.mark.parametrize(
    ("title", "slug"),
    [
        ("Plan the slice", "plan-the-slice"),
        ("Fix [private] & <user>'s Thing!", "fix-private-user-s-thing"),
        ("  --Edges--  ", "edges"),
        ("日本語", "session"),
    ],
)
def test_a_slug_is_the_lowercase_title_with_a_dash_for_each_run_of_other_characters(
    title: str, slug: str
) -> None:
    assert slugify(title) == slug


def test_the_file_name_counts_from_one_with_two_digits() -> None:
    assert make_page(number=7).name == "07-plan-the-slice.md"
    assert make_page(number=12, title="Review").name == "12-review.md"


def test_a_bracket_or_a_bar_in_a_cell_is_escaped() -> None:
    page = make_page(title="Fix [WIP] | retry", parent=None)
    page = replace(page, agent="a|b", model="m[1]")

    assert render_index([page]).splitlines()[-1] == (
        r"| 01 | [Fix \[WIP\] \| retry](01-fix-wip-retry.md) | a\|b | m\[1\] | none |"
    )


def test_the_index_lists_the_sessions_in_order_with_links_and_parents() -> None:
    pages = [make_page(), make_page(number=2, title="Review", parent=1)]

    assert render_index(pages) == (
        "# Sessions\n\n"
        "| # | Session | Agent | Model | Parent |\n"
        "|---|---|---|---|---|\n"
        f"| 01 | [Plan the slice](01-plan-the-slice.md) | plan | {MODEL} | none |\n"
        f"| 02 | [Review](02-review.md) | plan | {MODEL} | 01 |\n"
    )
