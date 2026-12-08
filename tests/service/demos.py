"""Helpers the demo tests share: small scripts and a recorder for what the demo shows."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from receipts.domain.demo import DemoFile, DemoStep
from receipts.service.demo import run_demo


def make_run(
    *run: str, say: str | None = None, env: Mapping[str, str] | None = None, llm: bool = False
) -> DemoStep:
    """Return a step that runs a receipts command; `llm` marks it as needing the model."""
    return DemoStep(say, env or {}, llm, run, None, ())


def make_commit(path: str, text: str, message: str, *, say: str | None = None) -> DemoStep:
    """Return a step that commits one file."""
    return DemoStep(say, {}, False, None, message, (DemoFile(path, text),))


@dataclass(slots=True)
class Recorder:
    """What the demo showed, and when it waited, in order."""

    events: list[str] = field(default_factory=list)

    def show(self, line: str) -> None:
        """Record a line the demo showed."""
        self.events.append(line)

    def wait(self) -> None:
        """Record that the demo waited."""
        self.events.append("<wait>")


def play(
    script: Sequence[DemoStep],
    folder: Path,
    recorder: Recorder | None = None,
    *,
    no_llm: bool = True,
) -> Path:
    """Run the script in the folder, recording what it shows and when it waits."""
    recorder = recorder or Recorder()
    return run_demo(script, folder, no_llm=no_llm, show=recorder.show, wait=recorder.wait)
