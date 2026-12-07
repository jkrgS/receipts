import os
import re
from pathlib import Path

import pytest
from rich.text import Text

from receipts.errors import format_path
from receipts.settings import Settings
from receipts.store.store import Store
from tests.cli.runner import run_cli, squash
from tests.personas import MAYA_SKILLS
from tests.practice import MAIN, UTIL
from tests.repos import TempRepo

INIT = [
    "init",
    "--handle",
    "maya",
    "--goal",
    "python-backend",
    "--daily-minutes",
    "20",
    "--years",
    "5",
]
SKILLS = [
    ["profile", "skill", "set", name, str(level), "--years", str(years)]
    for name, (level, years) in MAYA_SKILLS.items()
]
HITS = [
    "app/util.py:1-2 · python.typed_functions",
    "app/util.py:5-6 · python.typed_functions",
    "app/util.py:9-10 · python.typed_functions",
]
OFFLINE_EXAM = "Exam pending: examiner offline: ANTHROPIC_API_KEY is not set"
OFFLINE_BODY = "Your receipt counts as evidenced; run receipts exam --pending to try again."
DETECTORS = ["fastapi.app", "fastapi.route", "python.typed_functions"]

pytestmark = pytest.mark.usefixtures("fixed_today")


def start_maya(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Give Maya a receipts home with her ten skills and the repository around the cwd linked."""
    for name in [name for name in os.environ if name.startswith("RECEIPTS_")]:
        monkeypatch.delenv(name)
    home = tmp_path / "data"
    for command in (INIT, *SKILLS):
        assert run_cli(home, *command).exit_code == 0
    return home


def read_lines(home: Path, *command: str) -> list[str]:
    """Run a command that must succeed cleanly, and return its output squashed into lines."""
    result = run_cli(home, *command)
    assert (result.exit_code, result.stderr) == (0, "")
    return squash(result.stdout).splitlines()


def read_detectors(home: Path, commit_sha: str) -> list[str]:
    """Return the detectors of the hits a commit has in Maya's store, sorted."""
    with Store.open(Settings.from_env({"RECEIPTS_HOME": str(home)}).db_path) as store:
        profile = store.profiles.get("maya")
        assert profile is not None
        hits = store.hits.list_for(profile.id, DETECTORS)
    return sorted(hit.detector for hit in hits if hit.commit_sha == commit_sha)


def test_the_flow_from_the_first_commit_to_a_receipt_and_a_path_with_states(
    tmp_path: Path, git_repo_in_cwd: TempRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    maya_home = start_maya(tmp_path, monkeypatch)
    root = format_path(git_repo_in_cwd.root.resolve())
    util = git_repo_in_cwd.commit({"app/util.py": UTIL}, "Add util")

    first = read_lines(maya_home, "verify")

    assert first[:2] == [
        f"Scanned 1 commit in {root}: 3 new hits.",
        f"Receipt: Typed functions and modules (Python 1) · evidenced · {util[:7]}",
    ]
    assert [line.strip() for line in first[2:5]] == HITS
    assert first[5:7] == [OFFLINE_EXAM, OFFLINE_BODY]
    assert first[7] == "692 of 724 minutes to go · 35 sessions at 20 min a day · ETA 2027-01-11"
    assert first[8].startswith("Next: First endpoints. ")
    assert read_lines(maya_home, "next")[0] == "Next: First endpoints (FastAPI 1) · step 2 of 17"

    main = git_repo_in_cwd.commit({"app/main.py": MAIN}, "Add app")

    second = read_lines(maya_home, "verify")

    assert second[0] == f"Scanned 1 commit in {root}: 5 new hits."
    assert read_detectors(maya_home, main) == [
        "fastapi.app",
        "fastapi.route",
        "fastapi.route",
        "python.typed_functions",
        "python.typed_functions",
    ]
    assert second[1] == f"Receipt: First endpoints (FastAPI 1) · evidenced · {main[:7]}"
    assert [line.strip() for line in second[2:5]] == [
        "app/main.py:3 · fastapi.app",
        "app/main.py:6-8 · fastapi.route",
        "app/main.py:11-13 · fastapi.route",
    ]
    assert second[5:7] == [OFFLINE_EXAM, OFFLINE_BODY]
    assert read_lines(maya_home, "next")[0] == (
        "Next: Resource routes with the right verbs (REST API 1) · step 3 of 17"
    )

    assert read_lines(maya_home, "status")[1:] == [
        "Proof: claimed 0 · evidenced 2 · examined 0 · defended 0 · rejected 0",
        "Proven: Python 1, FastAPI 1",
        "665 of 724 minutes to go · 34 sessions at 20 min a day · ETA 2027-01-10",
        "Pending exams: 2",
    ]

    assert read_lines(maya_home, "claim", "4")[0].startswith("Claimed Your first pytest tests. ")
    assert read_lines(maya_home, "skip", "postgresql:1", "--reason", "I run Postgres at work.") == [
        "Skipped Run Postgres and connect: I run Postgres at work."
    ]

    assert read_lines(maya_home, "status")[1:] == [
        "Proof: claimed 1 · evidenced 2 · examined 0 · defended 0 · rejected 0",
        "Skipped: 1",
        "Proven: Python 1, FastAPI 1",
        "619 of 724 minutes to go · 31 sessions at 20 min a day · ETA 2027-01-07",
        "ETA 3 days earlier than at the last check.",
        "Pending exams: 2",
    ]

    shown = run_cli(maya_home, "receipt", "1")
    plain = Text.from_ansi(shown.stdout).plain.splitlines()
    assert plain[:3] == [
        f"Typed functions and modules (Python 1) · evidenced · {util[:7]}",
        "Exam: pending: examiner offline: ANTHROPIC_API_KEY is not set",
        "",
    ]
    assert plain[3:6] == [
        "app/util.py:1-2 · python.typed_functions",
        "   1 + | def add(a: int, b: int) -> int:",
        "   2 + |     return a + b",
    ]
    assert [line for line in plain if " · python." in line] == HITS
    numbered = [line for line in plain if re.match(r"\s+\d+ [ +] \|", line)]
    assert len(numbered) == 6
    assert all(" + |" in line for line in numbered)

    states = {
        position: row.split()[-1]
        for position, row in enumerate(read_lines(maya_home, "path")[2:19], start=1)
    }
    assert [position for position, word in states.items() if word == "done"] == [1, 2, 4]
    assert states[3] == "next"
    assert states[5] == "skipped"
    assert {
        word for position, word in states.items() if position not in {1, 2, 3, 4, 5}
    }.isdisjoint({"done", "next", "skipped"})
