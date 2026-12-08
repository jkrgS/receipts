"""The five scrubbing steps, in order, and the check's patterns, which are the check skill's."""

import re
from pathlib import Path

import pytest

from scripts.agent_logs.curate import Call, Left, Said
from scripts.agent_logs.scrub import (
    EMAIL,
    EXEMPT_EMAILS,
    HOME_PATH,
    SECRET,
    build_rules,
    find_leaks,
    read_denylist,
    scrub_items,
    scrub_text,
)

SKILL = Path(__file__).parents[2] / ".claude" / "skills" / "check" / "SKILL.md"
HOME = "/" + "Users" + "/"
LINUX_HOME = "/" + "home" + "/"
AT = "@"
SECRETS = {
    "anthropic": "sk-ant-" + "x" * 24,
    "openai": "sk-" + "y" * 24,
    "github": "ghp_" + "z" * 36,
    "github token": "github_pat_" + "q" * 24,
    "aws": "AKIA" + "A" * 16,
    "slack": "xoxb-" + "1" * 12,
    "key": "-----BEGIN RSA " + "PRIVATE KEY-----",
}


def _call(value: str = "x", output: str = "ok") -> Call:
    return Call("read", (("path", value),), output)


def test_the_patterns_are_the_check_skills_own() -> None:
    quoted = re.findall(r"-E '([^']*)'", SKILL.read_text(encoding="utf-8"))
    by_start = {next(p for p in quoted if marker in p) for marker in ("sk-ant-", "Users")}

    assert by_start == {SECRET.pattern, f"{EMAIL.pattern}|{HOME_PATH.pattern}"}
    assert EXEMPT_EMAILS in quoted


def test_home_paths_become_a_tilde_before_the_account_name_is_replaced() -> None:
    rules = build_rules("maya", [])

    assert scrub_text(f"{HOME}maya/code and {LINUX_HOME}maya, by maya", rules) == (
        "~/code and ~, by <user>"
    )


def test_the_account_name_is_replaced_only_where_nothing_touches_it() -> None:
    rules = build_rules("maya", [])
    text = "maya (maya) maya.x mayas xmaya maya_dev maya9 9maya _maya"

    assert (
        scrub_text(text, rules) == "<user> (<user>) <user>.x mayas xmaya maya_dev maya9 9maya _maya"
    )


def test_the_account_name_is_replaced_in_any_case() -> None:
    rules = build_rules("maya", [])

    assert scrub_text("MAYA Maya mAyA MAYAS xMAYA", rules) == "<user> <user> <user> MAYAS xMAYA"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (f"maya{AT}corp.io", "<email>"),
        (f"write MAYA{AT}corp.io now", "write <email> now"),
        (f"123456+maya{AT}users.noreply.github.com", "<email>"),
        (f"maya{AT}example.com", f"<user>{AT}example.com"),
    ],
)
def test_an_address_that_holds_the_account_name_goes_whole_before_the_name_is_replaced(
    text: str, expected: str
) -> None:
    assert scrub_text(text, build_rules("maya", [])) == expected


def test_an_account_name_with_regex_characters_is_taken_literally() -> None:
    assert scrub_text("a.b and axb", build_rules("a.b", [])) == "<user> and axb"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (f"mail bob{AT}corp.io now", "mail <email> now"),
        (f"mail bob{AT}corp.io.", "mail <email>."),
        (f"keep maya{AT}example.com, a{AT}example.org, b{AT}example.net", None),
        (f"clone git{AT}github.com:team/repo.git", None),
        (f"noreply 123456+maya{AT}users.noreply.github.com", "noreply <email>"),
        (f"an{AT}example.community", "<email>"),
    ],
)
def test_emails_are_masked_whole_except_the_exempt_ones(text: str, expected: str | None) -> None:
    assert scrub_text(text, build_rules("", [])) == (text if expected is None else expected)


def test_an_address_with_a_secret_for_a_name_is_masked_whole_as_an_email() -> None:
    text = f"{SECRETS['anthropic']}{AT}corp.io"

    assert scrub_text(text, build_rules("", [])) == "<email>"


@pytest.mark.parametrize("secret", SECRETS.values(), ids=list(SECRETS))
def test_each_secret_becomes_a_marker(secret: str) -> None:
    assert scrub_text(f"key {secret} end", build_rules("", [])) == "key <secret> end"


def test_a_denylisted_name_becomes_a_marker_in_any_case() -> None:
    rules = build_rules("", ["Quillfeather", "Quillfeather Labs"])
    items = [Said("QUILLFEATHER Labs and quillfeather", "About quillfeather", quoted=True)]

    assert scrub_items(items, rules) == [
        Said("[private] and [private]", "About [private]", quoted=True)
    ]


@pytest.mark.parametrize(
    "call",
    [_call(value="a/Quillfeather/b"), _call(output="found QUILLFEATHER")],
    ids=["input", "output"],
)
def test_a_tool_call_that_holds_a_denylisted_name_is_dropped_whole(call: Call) -> None:
    assert scrub_items([Said("before"), call], build_rules("", ["quillfeather"])) == [
        Said("before"),
        Left(),
    ]


def test_a_noreply_address_is_masked_whole_so_its_account_id_drops_no_call() -> None:
    address = f"123456+maya{AT}users.noreply.github.com"
    rules = build_rules("", ["123456"])

    assert scrub_items([_call(output=address)], rules) == [_call(output="<email>")]


def test_the_account_name_is_replaced_before_the_denylist_is_read() -> None:
    assert scrub_items([_call(value="maya")], build_rules("maya", ["maya"])) == [_call("<user>")]


def test_a_secret_is_replaced_before_the_denylist_is_read() -> None:
    secret = SECRETS["aws"]

    assert scrub_items([_call(output=secret)], build_rules("", ["AKIA"])) == [
        _call(output="<secret>")
    ]


def test_a_call_that_holds_no_name_keeps_its_scrubbed_strings() -> None:
    rules = build_rules("maya", ["quillfeather"])

    assert scrub_items([_call(f"{HOME}maya/x", "maya")], rules) == [_call("~/x", "<user>")]


def test_nothing_is_replaced_without_an_account_or_names() -> None:
    assert scrub_text("maya and quillfeather", build_rules("", [])) == "maya and quillfeather"


@pytest.mark.parametrize(
    ("text", "kinds"),
    [
        (f"bob{AT}corp.io", ["email"]),
        (f"maya{AT}example.com and git{AT}github.com", []),
        (f"at {HOME}maya/x", ["home path"]),
        (f"at {LINUX_HOME}maya/x", ["home path"]),
        (SECRETS["github"], ["secret"]),
        ("a QUILLFEATHER", ["denylisted name"]),
        (f"bob{AT}corp.io {SECRETS['aws']}", ["email", "secret"]),
        ("~/x <user> <email> <secret> [private]", []),
    ],
)
def test_the_check_names_the_kinds_of_pattern_that_still_match(text: str, kinds: list[str]) -> None:
    assert find_leaks(text, build_rules("", ["quillfeather"])) == kinds


def test_the_denylist_skips_blank_lines_and_trims_names(tmp_path: Path) -> None:
    path = tmp_path / "denylist"
    path.write_text("first\n\n  second name \n   \n", encoding="utf-8")

    assert read_denylist(path) == ("first", "second name")
