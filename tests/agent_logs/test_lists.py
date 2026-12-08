"""Reading the denylist, the keep list and the cut list."""

from pathlib import Path

import pytest

from scripts.agent_logs.lists import ListError, read_denylist, read_ids


def test_a_list_skips_blank_lines_and_notes(tmp_path: Path) -> None:
    path = tmp_path / "keep"
    path.write_text("# why\nmsg_1\n\n  msg_2  # the decision\n", encoding="utf-8")

    assert read_ids(path) == {"msg_1", "msg_2"}


def test_a_missing_list_is_an_error_and_an_empty_one_is_no_ids(tmp_path: Path) -> None:
    (tmp_path / "empty").touch()

    assert read_ids(tmp_path / "empty") == frozenset()
    with pytest.raises(ListError, match="there is no absent in git's info folder"):
        read_ids(tmp_path / "absent")


def test_the_denylist_skips_blank_lines_and_trims_names(tmp_path: Path) -> None:
    path = tmp_path / "denylist"
    path.write_text("first\n\n  second name \n   \n", encoding="utf-8")

    assert read_denylist(path) == ("first", "second name")


def test_the_denylist_is_read_as_the_check_skill_reads_it_so_a_hash_is_part_of_a_name(
    tmp_path: Path,
) -> None:
    path = tmp_path / "denylist"
    path.write_text("name # not a note\n", encoding="utf-8")

    assert read_denylist(path) == ("name # not a note",)


def test_a_list_with_crlf_endings_comes_back_clean(tmp_path: Path) -> None:
    keep, denylist = tmp_path / "keep", tmp_path / "denylist"
    keep.write_bytes(b"# note\r\nmsg_1\r\n\r\n  msg_2  # why\r\ntoolu_3\r\n")
    denylist.write_bytes(b"first\r\n\r\nsecond name \r\n  \r\n")

    assert read_ids(keep) == {"msg_1", "msg_2", "toolu_3"}
    assert read_denylist(denylist) == ("first", "second name")


def test_a_list_that_cannot_be_read_names_the_file_and_the_reason(tmp_path: Path) -> None:
    (tmp_path / "cut").write_bytes(b"\xff\xfe")

    with pytest.raises(ListError, match=r"^cannot read cut \(UnicodeDecodeError\)$"):
        read_ids(tmp_path / "cut")
