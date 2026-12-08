"""Secrets and private keys: each becomes a marker, and a key goes whole."""

import pytest

from scripts.agent_logs.scrub import build_rules, scrub_text
from tests.agent_logs.private import AT, SECRETS, private_key


def test_an_address_with_a_secret_for_a_name_is_masked_whole_as_an_email() -> None:
    text = f"{SECRETS['anthropic']}{AT}corp.io"

    assert scrub_text(text, build_rules("", [])) == "<email>"


@pytest.mark.parametrize("secret", SECRETS.values(), ids=list(SECRETS))
def test_each_secret_becomes_a_marker(secret: str) -> None:
    assert scrub_text(f"key {secret} end", build_rules("", [])) == "key <secret> end"


def test_a_private_key_goes_whole_through_its_end_line() -> None:
    text = f"before\n{private_key(end=True)}\nafter\n"

    assert scrub_text(text, build_rules("", [])) == "before\n<secret>\nafter\n"


def test_a_private_key_with_no_end_line_goes_to_the_end_of_the_string() -> None:
    text = f"before\n{private_key(end=False)}\nafter\n"

    assert scrub_text(text, build_rules("", [])) == "before\n<secret>"


def test_each_of_two_private_keys_goes_with_the_text_between_them_kept() -> None:
    text = f"{private_key(end=True)} and {private_key(end=True)}"

    assert scrub_text(text, build_rules("", [])) == "<secret> and <secret>"
