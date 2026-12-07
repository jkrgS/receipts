import os
import re
from pathlib import Path

import pytest

from tests.cli.runner import read_golden, run_cli, squash
from tests.personas import MAYA_SKILLS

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
COMMANDS = [
    INIT,
    *SKILLS,
    ["gap", "--add", "Kubernetes", "--remove", "GitHub Actions"],
    ["path"],
    ["profile", "goal", "set", "ai-engineer-python"],
    ["path"],
    ["path"],
]
EXPECTED = [
    "Created profile maya and made it active.\n"
    "Next: receipts profile skill set SKILL LEVEL for each skill you have, then receipts gap.",
    "TypeScript set to level 4 (Advanced).",
    "JavaScript set to level 4 (Advanced).",
    "Node.js set to level 4 (Advanced).",
    "Express.js set to level 4 (Advanced).",
    "Jest set to level 3 (Practitioner).",
    "React.js set to level 3 (Practitioner).",
    "MySQL set to level 3 (Practitioner).",
    "SQL set to level 2 (Working).",
    "Git set to level 3 (Practitioner).",
    "Docker set to level 1 (Basics).",
    read_golden("gap_flow.txt"),
    read_golden("path_flow_1.txt"),
    "Goal set to AI engineer (Python).",
    read_golden("path_flow_2.txt"),
    read_golden("path_flow_3.txt"),
]


@pytest.mark.usefixtures("fixed_today")
def test_the_flow_from_init_to_a_replanned_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "work"
    folder.mkdir()
    monkeypatch.chdir(folder)
    for name in [name for name in os.environ if name.startswith("GIT_")]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))

    results = [run_cli(folder, *command) for command in COMMANDS]

    assert [result.exit_code for result in results] == [0] * len(COMMANDS)
    assert [result.stderr for result in results] == [""] * len(COMMANDS)
    assert [squash(result.stdout) for result in results] == EXPECTED


@pytest.mark.parametrize(
    ("golden", "steps", "last_line"),
    [
        pytest.param(
            "path_flow_1.txt",
            17,
            "744 of 744 minutes to go · 38 sessions at 20 min a day · ETA 2027-01-14",
            id="first-path",
        ),
        pytest.param(
            "path_flow_2.txt",
            16,
            "973 of 973 minutes to go · 49 sessions at 20 min a day · ETA 2027-01-25",
            id="replanned-path",
        ),
    ],
)
def test_the_golden_paths_hold_the_numbers_of_the_spec(
    golden: str, steps: int, last_line: str
) -> None:
    lines = read_golden(golden).splitlines()

    assert len([line for line in lines if re.match(r"\d+ [A-Z]", line)]) == steps
    assert last_line in lines


def test_the_replanned_golden_opens_with_the_panel_the_spec_gives() -> None:
    assert read_golden("path_flow_2.txt").splitlines()[:2] == [
        "Revision 2: goal changed to AI engineer (Python)",
        "10 added · 11 removed · 6 kept · 0 carried over",
    ]
    assert not read_golden("path_flow_1.txt").startswith("Revision")
    assert read_golden("path_flow_2.txt").endswith(read_golden("path_flow_3.txt"))
