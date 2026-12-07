"""Redaction: secrets and email addresses leave a text before it is stored or sent."""

import re

_REDACTED = "«redacted»"
_PATTERNS = (
    re.compile(r"\bsk-[\w-]{20,}"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}"),
    re.compile(r"\bgithub_pat_\w{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[abprs]-[\w-]{10,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
ASSIGNED_SECRET = re.compile(
    r"(?i)([\w-]*(?:api[_-]?key|secret|token|passw(?:or)?d)[\w-]*['\"]?\s*"
    r"(?::\s*[\w\[\]., |]+\s*)?[:=,]\s*)(['\"])([^'\"\n]{6,})\2"
)


def redact(text: str) -> str:
    """Replace each secret and email address with `«redacted»`, keeping the line count."""
    for pattern in _PATTERNS:
        text = pattern.sub(_redact_lines, text)
    text = ASSIGNED_SECRET.sub(lambda found: f"{found[1]}{found[2]}{_REDACTED}{found[2]}", text)
    return _EMAIL.sub(_redact_lines, text)


def _redact_lines(found: re.Match[str]) -> str:
    """Return one `«redacted»` for each line the match spans."""
    return "\n".join([_REDACTED] * (found[0].count("\n") + 1))
