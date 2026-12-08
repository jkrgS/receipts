"""macOS's per-user folder, `/var/folders/<a>/<b>`: masked by step 1, refused by the check."""

from pathlib import Path

import pytest

from scripts.agent_logs.__main__ import run
from scripts.agent_logs.scrub import build_rules, find_leaks, scrub_text
from tests.agent_logs.fakes import export, fake_exporter, make_lists, user
from tests.agent_logs.private import VAR_FOLDERS

RULES = build_rules("maya", [])


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (f"/private{VAR_FOLDERS}r3/abc123/T/x", "/private/var/folders/…/T/x"),
        (f"{VAR_FOLDERS}r3/abc123/T/x", "/var/folders/…/T/x"),
        (f"{VAR_FOLDERS}_x/a+b-c/T/pytest-1/t0", "/var/folders/…/T/pytest-1/t0"),
        (f"{VAR_FOLDERS}r3/abc123", "/var/folders/…"),
        (
            f"cd {VAR_FOLDERS}r3/abc123/T; ls {VAR_FOLDERS}zz/yy/T",
            "cd /var/folders/…/T; ls /var/folders/…/T",
        ),
        ("/private/var/folders/…/T/x", "/private/var/folders/…/T/x"),
        ("/var/folders/…", "/var/folders/…"),
        (f"{VAR_FOLDERS}r3", f"{VAR_FOLDERS}r3"),
        ("/var/foldersx/a/b/T", "/var/foldersx/a/b/T"),
        ("/var/log/system.log", "/var/log/system.log"),
    ],
)
def test_the_per_user_folder_is_masked_with_or_without_private_before_it(
    text: str, expected: str
) -> None:
    assert scrub_text(text, RULES) == expected


def test_a_folder_is_masked_before_the_account_name_is_replaced() -> None:
    assert scrub_text(f"{VAR_FOLDERS}maya/maya/T by maya", RULES) == "/var/folders/…/T by <user>"


@pytest.mark.parametrize(
    ("text", "kinds"),
    [
        (f"{VAR_FOLDERS}r3/abc123/T/x", ["per-user folder"]),
        (f"/private{VAR_FOLDERS}_x/a+b-c/", ["per-user folder"]),
        ("/private/var/folders/…/T/x", []),
        (f"{VAR_FOLDERS}r3", []),
    ],
)
def test_the_check_names_a_per_user_folder_that_is_left(text: str, kinds: list[str]) -> None:
    assert find_leaks(text, RULES) == kinds


def test_the_check_refuses_to_write_for_a_per_user_folder_that_is_left(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("scripts.agent_logs.scrub.mask_patterns", lambda text, rules: text)  # noqa: ARG005
    session = export("ses_x", user("msg_u", f"ran in {VAR_FOLDERS}r3/abc123/T"), parent="ses_top")

    code = run(["ses_x"], tmp_path / "logs", fake_exporter(session), make_lists(tmp_path), "me")

    assert code == 1
    assert capsys.readouterr().err.splitlines() == [
        "agent-logs: ses_x: per-user folder",
        "agent-logs: nothing was written",
    ]
    assert not (tmp_path / "logs").exists()
