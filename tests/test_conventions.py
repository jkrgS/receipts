"""Holds the repository to the conventions a tool can check, and the checkers to their own word."""

import subprocess
from pathlib import Path

import pytest

from tests.conventions import MAX_LINES, MAX_WIDTH, WORKLOG, find_long_modules, find_wide_lines

ROOT = Path(__file__).parents[1]
LONG = "a" * (MAX_WIDTH + 1)
EXACT = "a" * MAX_WIDTH
COMMITS = f"- **Commits:** {LONG}"


def _list_files(pattern: str) -> list[str]:
    """List the files git tracks or would track that match, skipping those gone from disk."""
    if not (ROOT / ".git").exists():
        pytest.skip("not a git checkout (an sdist or an exported tree), so there is no index")
    listing = subprocess.run(
        ["git", "ls-files", "-co", "--exclude-standard", "-z", "--", pattern],
        cwd=ROOT,
        check=True,
        capture_output=True,
        encoding="utf-8",
    ).stdout
    return [
        name
        for name in listing.split("\0")
        if name and (ROOT / name).is_file() and not (ROOT / name).is_symlink()
    ]


def test_every_markdown_file_wraps_its_prose() -> None:
    files = {name: (ROOT / name).read_text(encoding="utf-8") for name in _list_files("*.md")}

    assert [wide for name, text in files.items() for wide in find_wide_lines(name, text)] == []


def test_every_python_file_stays_within_its_line_cap() -> None:
    files = {name: (ROOT / name).read_text(encoding="utf-8") for name in _list_files("*.py")}

    assert find_long_modules(files) == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(f"short\n{LONG}\n", ["a.md:2 (101)"], id="wide-line"),
        pytest.param(f"{LONG}\n{EXACT}\n{LONG}\n", ["a.md:1 (101)", "a.md:3 (101)"], id="in-order"),
        pytest.param(f"{EXACT}\n", [], id="exactly-100"),
        pytest.param(f"| {LONG} |\n", [], id="table-row"),
        pytest.param(f"  | {LONG} |\n", [], id="indented-table-row"),
        pytest.param(f"## {LONG}\n", [], id="heading"),
        pytest.param(f"#\t{LONG}\n", [], id="heading-after-tab"),
        pytest.param(f"#{LONG}\n", ["a.md:1 (102)"], id="hash-without-space"),
        pytest.param(f"####### {LONG}\n", ["a.md:1 (109)"], id="seven-hashes"),
        pytest.param(f"```\n{LONG}\n```\n", [], id="backtick-fence"),
        pytest.param(f"~~~\n{LONG}\n~~~\n", [], id="tilde-fence"),
        pytest.param(
            f"- item\n\n  ```\n  {LONG}\n  ```\n  {LONG}\n",
            ["a.md:6 (103)"],
            id="indented-fence-closes-when-indented",
        ),
        pytest.param(f"- item\n\n  ```\n  {LONG}\n  ```\n", [], id="indented-fence"),
        pytest.param(f"``\n{LONG}\n``\n", ["a.md:2 (101)"], id="two-backticks-do-not-open"),
        pytest.param(f"---\ntitle: {LONG}\n---\nbody\n", [], id="frontmatter"),
        pytest.param(f"```\n```text\n{LONG}\n```\n", [], id="info-string-does-not-close"),
        pytest.param(f"```\n``` text\n{LONG}\n```\n", [], id="trailing-text-does-not-close"),
        pytest.param(f"````\n```\n{LONG}\n````\n", [], id="shorter-fence-does-not-close"),
        pytest.param(f"~~~\n```\n{LONG}\n~~~\n", [], id="other-fence-does-not-close"),
        pytest.param(f"```\n~~~\n{LONG}\n```\n", [], id="tildes-do-not-close-backticks"),
        pytest.param(f"```\ncode\n```\n{LONG}\n", ["a.md:4 (101)"], id="after-closed-fence"),
        pytest.param(f"~~~\ncode\n~~~\n{LONG}\n", ["a.md:4 (101)"], id="after-closed-tilde-fence"),
        pytest.param(f"---\na: b\n---\n{LONG}\n", ["a.md:4 (101)"], id="after-frontmatter"),
        pytest.param(f"intro\n---\n{LONG}\n---\n", ["a.md:3 (101)"], id="rule-is-not-frontmatter"),
    ],
)
def test_the_width_rule_holds_prose_to_the_limit_and_exempts_the_rest(
    text: str, expected: list[str]
) -> None:
    assert find_wide_lines("a.md", text) == expected


@pytest.mark.parametrize(
    ("path", "expected"),
    [(WORKLOG, []), ("docs/log.md", [f"docs/log.md:1 ({len(COMMITS)})"])],
    ids=["work-log", "other-file"],
)
def test_commit_lists_are_exempt_only_in_the_work_log(path: str, expected: list[str]) -> None:
    assert find_wide_lines(path, COMMITS) == expected


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("docs/challenge/README.md", []),
        ("docs/challenge/notes/brief.md", []),
        ("docs/challenges.md", ["docs/challenges.md:1 (101)"]),
        ("docs/other.md", ["docs/other.md:1 (101)"]),
    ],
    ids=["starter-kit", "starter-kit-subfolder", "similar-name", "other-file"],
)
def test_the_starter_kit_is_exempt_and_nothing_near_it(path: str, expected: list[str]) -> None:
    assert find_wide_lines(path, f"{LONG}\n") == expected


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("agent-logs/01-plan.md", []),
        ("agent-logs/README.md", []),
        ("agent-logs/notes/deep.md", []),
        ("agent-logs-extra.md", ["agent-logs-extra.md:1 (101)"]),
        ("docs/agent-logs/01-plan.md", ["docs/agent-logs/01-plan.md:1 (101)"]),
    ],
    ids=["transcript", "readme", "subfolder", "similar-name", "nested"],
)
def test_the_transcripts_are_exempt_and_nothing_near_them(path: str, expected: list[str]) -> None:
    assert find_wide_lines(path, f"{LONG}\n") == expected


def test_the_work_log_keeps_the_width_rule_for_every_other_line() -> None:
    assert find_wide_lines(WORKLOG, f"- **Why:** {LONG}\n") == [f"{WORKLOG}:1 (112)"]


def test_a_module_is_reported_above_the_line_cap_only() -> None:
    files = {
        "at_cap.py": "x\n" * MAX_LINES,
        "over_cap.py": "x\n" * (MAX_LINES + 1),
        "empty.py": "",
        "also_over.py": "x\n" * (MAX_LINES + 50),
    }

    assert find_long_modules(files) == ["over_cap.py (201 lines)", "also_over.py (250 lines)"]
