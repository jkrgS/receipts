"""Case files for the evals' tests, written to a folder."""

from pathlib import Path

STEP = "python:1:typed-functions"
CODE = "def add(a: int, b: int) -> int:\n    return a + b\n"


def make_case_text(
    *,
    step: str = STEP,
    expected: str = "pass",
    code: str = CODE,
    extra: str = "",
    quote: str = "'''",
) -> str:
    """Return the TOML of a one-excerpt case; `extra` adds lines to the excerpt's table."""
    return (
        f'step = "{step}"\nexpected = "{expected}"\nnote = "a small case"\n\n'
        f'[[excerpt]]\npath = "app/util.py"\nline_start = 1\n{extra}code = {quote}\n{code}{quote}\n'
    )


def write_case(folder: Path, name: str, text: str | None = None) -> Path:
    """Write `name`.toml into `folder`, a valid case unless `text` says otherwise."""
    path = folder / f"{name}.toml"
    path.write_text(make_case_text() if text is None else text, encoding="utf-8")
    return path
