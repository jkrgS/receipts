"""The prose rule that the packaged notes and step objectives share."""

import re


def is_one_sentence(note: str) -> bool:
    """True when the note ends with a period and no earlier .!? is followed by whitespace."""
    return note.endswith(".") and re.search(r"[.!?]\s", note) is None
