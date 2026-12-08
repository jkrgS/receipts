"""The demo's script: what Maya does in her sandbox, one step at a time."""

from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DemoFile:
    """A file a commit step writes into the practice repository."""

    path: str
    text: str


@dataclass(frozen=True, slots=True)
class DemoStep:
    """One step: a receipts command to run, or a commit to make, with a line to say first."""

    say: str | None
    env: Mapping[str, str]
    llm: bool
    run: tuple[str, ...] | None
    commit: str | None
    files: tuple[DemoFile, ...]
