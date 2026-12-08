from pathlib import Path

import pytest

from receipts.domain.profile import Profile
from receipts.service.profiles import remove_skill
from receipts.service.session import Session
from tests.cli.runner import read_plain, run_cli
from tests.practice import COMMIT_SUBJECTS
from tests.repos import TempRepo, commit_subjects
from tests.service.repos import link_practice

pytestmark = pytest.mark.usefixtures("fixed_today")

TITLE = "Commit messages that explain (Git 1)"


def test_verify_shows_each_commit_hit_as_its_sha_and_subject(
    commits: tuple[Path, list[str]],
) -> None:
    home, shas = commits

    lines = read_plain(home, "verify")

    assert lines[1] == f"Receipt: {TITLE} · evidenced · {shas[-1][:7]}"
    assert lines[2:7] == [
        f"  commit {sha[:7]}: {subject}" for sha, subject in zip(shas, COMMIT_SUBJECTS, strict=True)
    ]


def test_receipt_shows_each_commit_hit_as_its_sha_and_subject_with_no_excerpt_or_link(
    commits: tuple[Path, list[str]],
) -> None:
    home, shas = commits
    run_cli(home, "verify")

    lines = read_plain(home, "receipt", "git:1")

    assert lines[:3] == [
        f"{TITLE} · evidenced · {shas[-1][:7]}",
        "Exam: pending: examiner offline: ANTHROPIC_API_KEY is not set",
        "",
    ]
    hits = [
        f"commit {sha[:7]}: {subject}" for sha, subject in zip(shas, COMMIT_SUBJECTS, strict=True)
    ]
    assert lines[3:] == [line for hit in hits[:-1] for line in (hit, "")] + hits[-1:]
    assert not any("github.com" in line or " | " in line for line in lines)


def test_a_subject_is_printed_as_written_with_no_markup_or_emoji_read_into_it(
    session: Session, stored_maya: Profile, git_repo_in_cwd: TempRepo, tmp_path: Path
) -> None:
    remove_skill(session, stored_maya, "Git")
    link_practice(session, stored_maya, git_repo_in_cwd)
    subjects = ["feat: add [bold]x[/bold] :smile:", *COMMIT_SUBJECTS[1:]]
    commit_subjects(git_repo_in_cwd, subjects)

    lines = read_plain(tmp_path, "verify")

    assert lines[2].endswith(": feat: add [bold]x[/bold] :smile:")
