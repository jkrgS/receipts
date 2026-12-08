import os
import subprocess
import sys
from pathlib import Path

import pytest

from receipts.examiner.failures import describe_offline
from receipts.settings import Settings

ROOT = Path(__file__).parents[2]
KEY_VARIABLES = ("ANTHROPIC_API_KEY", "OPENAI_API_KEY")


def test_the_module_run_as_the_workflow_runs_it_prints_the_offline_line_and_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in KEY_VARIABLES:
        monkeypatch.setenv(name, "sk-ant-" + "x" * 24)
    env = {name: value for name, value in os.environ.items() if name not in KEY_VARIABLES}
    env["RECEIPTS_HOME"] = str(tmp_path)
    missing = Settings.from_env(env).find_missing_key(env)
    assert missing is not None

    run = subprocess.run(
        [sys.executable, "-m", "evals.examiner"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert run.returncode == 1
    assert run.stdout == describe_offline(missing) + "\n"
