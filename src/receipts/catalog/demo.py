"""Reads the demo's script, validates it, and builds the domain's steps."""

import functools
import tomllib
from importlib.resources import files

from receipts.catalog._read import read_file
from receipts.catalog._schema import DEMO_SCRIPT
from receipts.domain.demo import DemoFile, DemoStep

FILE = "demo/script.toml"


def build_demo_script(script_toml: str) -> tuple[DemoStep, ...]:
    """Validate the script's text and build its steps."""
    entries = read_file(FILE, DEMO_SCRIPT, tomllib.loads, script_toml).step
    return tuple(
        DemoStep(
            entry.say,
            entry.env,
            entry.llm,
            entry.run,
            entry.commit,
            tuple(DemoFile(file.path, file.text) for file in entry.file),
        )
        for entry in entries
    )


@functools.cache
def load_demo_script() -> tuple[DemoStep, ...]:
    """Build the packaged demo script once."""
    path = files("receipts") / "data" / "demo" / "script.toml"
    return build_demo_script(path.read_text(encoding="utf-8"))
