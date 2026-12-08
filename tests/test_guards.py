"""The check skill's guards over file texts: each kind, the exemptions, the order and the limit."""

import re
from pathlib import Path

import pytest

from scripts.guards import OTHER_STACK, WORKLOG_LIMIT, find_problems
from tests.agent_logs.private import AT, HOME, LINUX_HOME, SECRETS, VAR_FOLDERS

SKILL = Path(__file__).parents[1] / ".claude" / "skills" / "check" / "SKILL.md"


def _problems(files: dict[str, str], worklog_lines: int | None = None) -> list[str]:
    """Run the guards over files that were all listed and all read."""
    return find_problems(list(files), files, worklog_lines)


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        (f"key = {SECRETS['github']}", "a secret"),
        (f"mail bob{AT}corp.io now", "an email address"),
        (f"at {HOME}ana/code", "a home path"),
        (f"at {LINUX_HOME}ana/code", "a home path"),
        (f"at {VAR_FOLDERS}ab/cd_ef/T/x", "a per-user folder"),
    ],
)
def test_each_kind_is_reported_with_its_path_and_line_and_without_its_text(
    text: str, kind: str
) -> None:
    assert _problems({"a/b.txt": f"fine\n{text}\n"}) == [f"a/b.txt:2: {kind}"]


@pytest.mark.parametrize(
    "address",
    [
        f"ana{AT}example.com",
        f"a{AT}example.org",
        f"b{AT}example.net",
        f"git{AT}github.com",
        f"mail ana{AT}example.com.",
        f"mail git{AT}github.com.",
        f"mail ana{AT}example.com-",
    ],
)
def test_the_exempt_addresses_pass(address: str) -> None:
    assert _problems({"f.txt": address}) == []


@pytest.mark.parametrize(
    "address",
    [
        f"an{AT}example.community",
        f"an{AT}example.com.evil.io",
        f"an{AT}sub.example.com",
        f"xgit{AT}github.com",
        f"git{AT}github.com.evil.io",
        f"an{AT}example.com and bob{AT}corp.io",
    ],
)
def test_the_near_misses_are_reported(address: str) -> None:
    assert _problems({"f.txt": address}) == ["f.txt:1: an email address"]


def test_a_line_that_holds_two_kinds_reports_each_in_the_skills_order() -> None:
    line = f"{HOME}ana/x bob{AT}corp.io {SECRETS['aws']} {VAR_FOLDERS}ab/cd/"

    assert _problems({"f.txt": line}) == [
        "f.txt:1: a secret",
        "f.txt:1: an email address",
        "f.txt:1: a home path",
        "f.txt:1: a per-user folder",
    ]


def test_the_problems_come_in_order_other_stacks_then_lines_then_the_work_log() -> None:
    files = {
        "z.txt": f"bob{AT}corp.io\n",
        "a/app.ts": f"{SECRETS['aws']}\n",
        "package.json": "{}",
        "b.txt": f"x\n{SECRETS['slack']}\n{HOME}ana/x",
    }

    assert _problems(files, WORKLOG_LIMIT) == [
        "a/app.ts: another stack's file",
        "package.json: another stack's file",
        "a/app.ts:1: a secret",
        "b.txt:2: a secret",
        "b.txt:3: a home path",
        "z.txt:1: an email address",
        "the work log has 200 lines; it must stay under 200",
    ]


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        (None, []),
        (WORKLOG_LIMIT - 1, []),
        (WORKLOG_LIMIT, ["the work log has 200 lines; it must stay under 200"]),
        (WORKLOG_LIMIT + 1, ["the work log has 201 lines; it must stay under 200"]),
    ],
)
def test_the_work_log_must_stay_under_the_limit(lines: int | None, expected: list[str]) -> None:
    assert _problems({}, lines) == expected


def test_a_listed_path_with_no_text_is_still_checked_for_another_stack() -> None:
    assert find_problems(["z.ts", "a.py", "b.go"], {}, None) == [
        "b.go: another stack's file",
        "z.ts: another stack's file",
    ]


def test_the_other_stack_pattern_is_the_check_skills_own() -> None:
    quoted = re.findall(r"-E '([^']*)'", SKILL.read_text(encoding="utf-8"))

    assert next(p for p in quoted if "package" in p) == OTHER_STACK.pattern


@pytest.mark.parametrize(
    ("path", "other"),
    [
        ("app.js", True),
        ("src/app.tsx", True),
        ("a/main.go", True),
        ("go.mod", True),
        ("web/package.json", True),
        ("Cargo.toml", True),
        ("src/app.py", False),
        ("docs/notes.md", False),
        ("a/my-package.json", False),
        ("app.json", False),
        ("build.kts.txt", False),
    ],
)
def test_the_other_stack_pattern_matches_paths(path: str, *, other: bool) -> None:
    assert (OTHER_STACK.search(path) is not None) is other
