from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.errors import ReceiptsError, format_path
from receipts.service.exporting import export_portfolio
from receipts.service.profiles import load_profile, set_goal
from receipts.service.session import Session


def test_out_writes_the_portfolio_it_returns(
    session: Session, stored_maya: Profile, tmp_path: Path
) -> None:
    out = tmp_path / "portfolio.md"

    text = export_portfolio(session, stored_maya, out)

    assert out.read_text(encoding="utf-8") == text + "\n"
    assert text == export_portfolio(session, stored_maya)


def test_out_overwrites_a_file_that_is_there(
    session: Session, stored_maya: Profile, tmp_path: Path
) -> None:
    out = tmp_path / "portfolio.md"
    out.write_text("old text that is longer than nothing\n", encoding="utf-8")

    export_portfolio(session, stored_maya, out)

    assert out.read_text(encoding="utf-8").startswith("# Proof portfolio: maya\n")
    assert "old text" not in out.read_text(encoding="utf-8")


@pytest.mark.parametrize("kind", ["missing", "file"])
def test_out_in_no_folder_raises_before_anything_is_saved(
    session: Session, stored_maya: Profile, tmp_path: Path, kind: str
) -> None:
    parent = tmp_path / "parent"
    if kind == "file":
        parent.write_text("not a folder", encoding="utf-8")

    with pytest.raises(ReceiptsError) as raised:
        export_portfolio(session, stored_maya, parent / "portfolio.md")

    assert raised.value.message == f"{format_path(parent)} isn't a folder."
    assert parent.is_file() is (kind == "file")
    assert session.store.paths.get_current(stored_maya.id) is None


def test_out_that_can_not_be_written_raises_with_the_reason(
    session: Session, stored_maya: Profile, tmp_path: Path
) -> None:
    with pytest.raises(ReceiptsError, match=r"Can't write .*: Is a directory\.$"):
        export_portfolio(session, stored_maya, tmp_path)


def test_a_profile_with_no_goal_raises(session: Session, blank_maya: Profile) -> None:
    with pytest.raises(ReceiptsError) as raised:
        export_portfolio(session, blank_maya)

    assert raised.value.message == "maya has no goal yet."
    assert raised.value.hint == "Run receipts profile goal set GOAL; receipts goals lists them."


def test_an_empty_path_gives_a_head_with_no_steps(session: Session, stored_maya: Profile) -> None:
    set_goal(session, stored_maya, "stack:Git")

    text = export_portfolio(session, load_profile(session, "maya"))

    assert text == (
        "# Proof portfolio: maya\n\n"
        "Goal: New stack: Git · path revision 1 · exported 2026-12-07\n\n"
        "0 of 0 steps done. Proof: claimed 0 · evidenced 0 · examined 0 · defended 0 · rejected 0"
    )


def test_a_write_error_with_no_reason_is_named_by_its_class(
    session: Session, stored_maya: Profile, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_args: object, **_kwargs: object) -> int:
        """Fail the way a refused write does, with no reason given."""
        raise PermissionError("no reason given")

    monkeypatch.setattr(Path, "write_text", refuse)
    out = tmp_path / "portfolio.md"

    with pytest.raises(ReceiptsError) as raised:
        export_portfolio(session, stored_maya, out)

    assert raised.value.message == f"Can't write {format_path(out)}: PermissionError."
