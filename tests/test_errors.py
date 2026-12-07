from pathlib import Path

import pytest

from receipts.errors import ReceiptsError, format_path, mask_home


def test_receipts_error_carries_message_and_hint() -> None:
    error = ReceiptsError("No profile.", "Run receipts init.")

    assert str(error) == "No profile."
    assert error.message == "No profile."
    assert error.hint == "Run receipts init."


def test_receipts_error_hint_is_optional() -> None:
    assert ReceiptsError("No profile.").hint is None


@pytest.mark.parametrize(
    ("relative", "expected"),
    [
        pytest.param("", "~", id="home-itself"),
        pytest.param("code/practice", "~/code/practice", id="inside-home"),
    ],
)
def test_format_path_shows_the_home_directory_as_a_tilde(
    home: Path, relative: str, expected: str
) -> None:
    assert format_path(home / relative) == expected


@pytest.mark.usefixtures("home")
def test_format_path_leaves_a_path_outside_home_alone() -> None:
    assert format_path(Path("/opt/practice")) == "/opt/practice"


def test_format_path_leaves_a_sibling_that_shares_the_home_prefix_alone(home: Path) -> None:
    sibling = Path(f"{home}2") / "code"

    assert format_path(sibling) == str(sibling)


def test_mask_home_replaces_every_home_path(home: Path) -> None:
    text = f"fatal: {home}/a is not {home}/b"

    assert mask_home(text) == "fatal: ~/a is not ~/b"


@pytest.mark.usefixtures("home")
def test_mask_home_leaves_text_without_the_home_path_alone() -> None:
    assert mask_home("fatal: not a git repository") == "fatal: not a git repository"
