"""Finding a session's subagents through `parentID`, and reading opencode's output."""

from pathlib import Path

import pytest

from scripts.agent_logs.export import (
    ExportError,
    GitError,
    find_info_dir,
    find_sessions,
    model_name,
    run_opencode,
)
from tests.agent_logs.fakes import assistant, export, fake_exporter, text, user
from tests.repos import TempRepo


def _ids(exports: list[str], *given: str) -> list[str]:
    return [session.id for session in find_sessions(given, fake_exporter(*exports))]


def test_sessions_are_found_through_parent_ids_in_start_order() -> None:
    root = export("ses_root", assistant("msg_1", text("see ses_child, and ses_stray")), created=10)
    child = export(
        "ses_child", user("msg_2", "go on to ses_grandchild"), parent="ses_root", created=30
    )
    grandchild = export("ses_grandchild", parent="ses_child", created=20)
    stray = export("ses_stray", parent="ses_other")

    assert _ids([root, child, grandchild, stray], "ses_root") == [
        "ses_root",
        "ses_grandchild",
        "ses_child",
    ]


def test_an_id_that_is_not_a_child_is_left_out() -> None:
    root = export("ses_root", user("msg_1", "compare ses_loner and ses_missing"))
    loner = export("ses_loner")

    assert _ids([root, loner], "ses_root") == ["ses_root"]


def test_a_child_named_first_by_another_session_is_still_found_under_its_parent() -> None:
    root = export("ses_root", user("msg_1", "ses_late then ses_early"), created=1)
    late = export("ses_late", parent="ses_early", created=4)
    early = export("ses_early", user("msg_2", "see ses_late"), parent="ses_root", created=3)

    assert _ids([root, late, early], "ses_root") == ["ses_root", "ses_early", "ses_late"]


def test_each_export_is_asked_for_once() -> None:
    root = export("ses_root", user("msg_1", "ses_a ses_b ses_loner ses_gone ses_root"), created=1)
    a = export("ses_a", user("msg_2", "ses_b ses_loner ses_gone"), parent="ses_root", created=2)
    b = export("ses_b", user("msg_3", "ses_a ses_loner"), parent="ses_a", created=3)
    asked: list[str] = []
    serve = fake_exporter(root, a, b, export("ses_loner"))

    def counting(session_id: str) -> str:
        asked.append(session_id)
        return serve(session_id)

    found = find_sessions(["ses_root", "ses_root"], counting)

    assert [session.id for session in found] == ["ses_root", "ses_a", "ses_b"]
    assert sorted(asked) == ["ses_a", "ses_b", "ses_gone", "ses_loner", "ses_root"]


def test_a_session_given_twice_comes_once() -> None:
    assert _ids([export("ses_root")], "ses_root", "ses_root") == ["ses_root"]


def test_a_given_id_that_cannot_be_exported_stops_the_search() -> None:
    with pytest.raises(ExportError, match="ses_gone"):
        find_sessions(["ses_gone"], fake_exporter())


@pytest.mark.parametrize("output", ["not json", "", '{"info": '])
def test_output_that_is_not_json_is_refused_naming_the_session(output: str) -> None:
    with pytest.raises(ExportError, match=r"^ses_root: the export is not valid JSON$"):
        find_sessions(["ses_root"], lambda _: output)


@pytest.mark.parametrize(
    "output",
    [
        "[]",
        "null",
        '{"info": {}, "messages": []}',
        '{"info": {"id": "ses_root", "time": {}}, "messages": []}',
        '{"info": {"id": "ses_root", "time": {"created": 1}}, "messages": {}}',
        '{"info": {"id": "ses_root", "time": {"created": 1}}, "messages": ["text"]}',
        '{"info": {"id": 7, "time": {"created": 1}}, "messages": []}',
    ],
)
def test_output_of_another_shape_is_refused_naming_the_session(output: str) -> None:
    with pytest.raises(ExportError, match=r"^ses_root: the export is not shaped like a session$"):
        find_sessions(["ses_root"], lambda _: output)


def test_git_info_folder_is_in_the_common_folder(git_repo: TempRepo) -> None:
    assert find_info_dir(git_repo.root) == git_repo.root / ".git" / "info"


def test_git_info_folder_of_a_plain_folder_is_a_git_error(plain_folder: Path) -> None:
    with pytest.raises(GitError, match="not inside a git repository"):
        find_info_dir(plain_folder)


def test_a_missing_git_is_a_git_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(GitError, match=r"^git was not found$"):
        find_info_dir(tmp_path)


def test_a_git_error_is_not_an_export_error() -> None:
    assert not issubclass(GitError, ExportError)


def test_the_agent_and_the_model_fall_back_to_unknown() -> None:
    root = export("ses_root", user("msg_1", "no answer yet"))

    (session,) = find_sessions(["ses_root"], fake_exporter(root))

    assert (session.agent, session.model) == ("unknown", "unknown")


def test_the_session_takes_its_agent_and_model_from_the_first_answer_when_info_lacks_them() -> None:
    root = export("ses_root", assistant("msg_1", text("hi"), agent="build"))

    (session,) = find_sessions(["ses_root"], fake_exporter(root))

    assert (session.agent, session.model) == ("build", "anthropic/claude-opus-5-5")


@pytest.mark.parametrize(
    ("reference", "expected"),
    [
        ({"providerID": "anthropic", "id": "claude-opus-5-5"}, "anthropic/claude-opus-5-5"),
        ({"id": "local"}, "local"),
        ({"providerID": "anthropic"}, "unknown"),
        (None, "unknown"),
    ],
)
def test_a_model_is_named_by_provider_and_id(reference: object, expected: str) -> None:
    assert model_name(reference) == expected


def _fake_opencode(directory: Path, body: str) -> None:
    script = directory / "opencode"
    script.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    script.chmod(0o755)


def test_opencode_is_run_with_the_session_and_without_sanitizing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_opencode(tmp_path, 'printf "%s|" "$@"')
    monkeypatch.setenv("PATH", str(tmp_path))

    assert run_opencode("ses_root") == "session|export|ses_root|"


def test_a_failing_opencode_is_an_export_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_opencode(tmp_path, "exit 3")
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(ExportError, match="ses_root"):
        run_opencode("ses_root")


def test_a_missing_opencode_is_an_export_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(ExportError, match=r"^opencode was not found$"):
        run_opencode("ses_root")


def test_an_export_that_is_not_utf8_is_an_export_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_opencode(tmp_path, "printf '\\377\\376'")
    monkeypatch.setenv("PATH", str(tmp_path))

    with pytest.raises(ExportError, match=r"^ses_root: the export is not UTF-8$"):
        run_opencode("ses_root")
