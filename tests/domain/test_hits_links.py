from datetime import UTC, datetime

import pytest

from receipts.domain.hits import (
    Hit,
    build_commit_link,
    build_permalink,
    describe_lines,
    number_lines,
    parse_github_repo,
)

SHA = "a" * 40
BASE = f"https://github.com/maya/practice/blob/{SHA}"


def make_hit(path: str = "app/models.py", line_start: int = 3, line_end: int = 5) -> Hit:
    """Build a hit of commit `SHA` on the given path and lines."""
    return Hit(
        "python.dataclass",
        SHA,
        datetime(2026, 12, 7, tzinfo=UTC),
        path,
        line_start,
        line_end,
        "Item",
        "code",
        (line_start,),
    )


@pytest.mark.parametrize(
    "remote",
    [
        pytest.param("https://github.com/maya/practice", id="https"),
        pytest.param("https://github.com/maya/practice.git", id="dot-git"),
        pytest.param("https://github.com/maya/practice/", id="trailing-slash"),
        pytest.param("https://github.com/maya/practice.git/", id="slash-then-dot-git"),
        pytest.param("https://github.com:443/maya/practice.git", id="port"),
        pytest.param("ssh://git@github.com/maya/practice.git", id="ssh-url"),
        pytest.param("git@github.com:maya/practice.git", id="scp-style"),
        pytest.param("github.com:maya/practice", id="scp-style-without-user"),
        pytest.param("HTTPS://GitHub.COM/maya/practice.git", id="host-in-any-case"),
        pytest.param("GitHub.COM:maya/practice.git", id="scp-host-in-any-case"),
    ],
)
def test_a_github_remote_links_the_hits_lines_at_its_commit(remote: str) -> None:
    assert build_permalink(remote, make_hit()) == f"{BASE}/app/models.py#L3-L5"


def test_the_owner_and_repository_keep_their_case() -> None:
    link = build_permalink("https://GITHUB.com/Maya/Practice.git", make_hit())

    assert link == f"https://github.com/Maya/Practice/blob/{SHA}/app/models.py#L3-L5"


def test_a_one_line_hit_links_one_line() -> None:
    hit = make_hit(line_start=7, line_end=7)

    assert build_permalink("git@github.com:maya/practice.git", hit) == f"{BASE}/app/models.py#L7"


def test_a_path_that_needs_quoting_is_quoted_and_keeps_its_slashes() -> None:
    hit = make_hit("my app/naïve #1.py")

    assert build_permalink("https://github.com/maya/practice", hit) == (
        f"{BASE}/my%20app/na%C3%AFve%20%231.py#L3-L5"
    )


@pytest.mark.parametrize(
    "remote",
    [
        pytest.param(None, id="no-remote"),
        pytest.param("", id="blank"),
        pytest.param("https://gitlab.com/maya/practice.git", id="another-host"),
        pytest.param("git@example.com:maya/practice.git", id="another-scp-host"),
        pytest.param("https://github.example.com/maya/practice", id="lookalike-host"),
        pytest.param("https://github.com/maya", id="owner-only"),
        pytest.param("https://github.com/maya/practice/tree/main", id="deeper-path"),
        pytest.param("https://github.com/maya//", id="empty-repository"),
        pytest.param("git@github.com:practice", id="scp-without-owner"),
        pytest.param("git@github.com:maya/practice/extra.git", id="scp-deeper-path"),
        pytest.param("/srv/practice", id="local-path"),
    ],
)
def test_other_remotes_give_no_permalink(remote: str | None) -> None:
    assert build_permalink(remote, make_hit()) is None


def test_a_commit_hit_has_no_permalink() -> None:
    hit = make_hit("", 1, 1)

    assert build_permalink("https://github.com/maya/practice", hit) is None


def test_number_lines_counts_from_the_first_line_and_marks_the_added_ones() -> None:
    lines = ["def add(a: int, b: int) -> int:", "    return a + b", "", "x = 1"]

    assert number_lines(9, lines, {10, 12}) == [
        "   9   | def add(a: int, b: int) -> int:",
        "  10 + |     return a + b",
        "  11   | ",
        "  12 + | x = 1",
    ]


def test_number_lines_widens_past_four_digits_and_accepts_no_added_lines() -> None:
    assert number_lines(99999, ["a"], ()) == ["99999   | a"]


def test_number_lines_of_nothing_is_empty() -> None:
    assert number_lines(1, [], {1}) == []


@pytest.mark.parametrize(
    "remote",
    [
        pytest.param("https://github.com/maya/practice.git/", id="https"),
        pytest.param("git@github.com:maya/practice.git", id="scp-style"),
        pytest.param("HTTPS://GitHub.COM/maya/practice", id="host-in-any-case"),
    ],
)
def test_parse_github_repo_reads_the_owner_and_the_repository(remote: str) -> None:
    assert parse_github_repo(remote) == ("maya", "practice")


@pytest.mark.parametrize(
    "remote",
    [
        pytest.param(None, id="no-remote"),
        pytest.param("", id="blank"),
        pytest.param("https://gitlab.com/maya/practice.git", id="another-host"),
        pytest.param("https://github.com/maya/practice/tree/main", id="deeper-path"),
    ],
)
def test_parse_github_repo_reads_nothing_from_other_remotes(remote: str | None) -> None:
    assert parse_github_repo(remote) is None


def test_a_github_remote_links_the_commit() -> None:
    link = build_commit_link("git@github.com:Maya/Practice.git", SHA)

    assert link == f"https://github.com/Maya/Practice/commit/{SHA}"


@pytest.mark.parametrize(
    "remote",
    [
        pytest.param(None, id="no-remote"),
        pytest.param("https://gitlab.com/maya/practice.git", id="another-host"),
        pytest.param("/srv/practice", id="local-path"),
    ],
)
def test_other_remotes_give_no_commit_link(remote: str | None) -> None:
    assert build_commit_link(remote, SHA) is None


def test_describe_lines_gives_a_range_or_the_one_line() -> None:
    assert describe_lines(make_hit(line_start=3, line_end=5)) == "3-5"
    assert describe_lines(make_hit(line_start=7, line_end=7)) == "7"
