import os
import subprocess
import sys
from pathlib import Path

from receipts.examiner.failures import describe_offline
from receipts.settings import Settings
from tests.conftest import REMOVED_KEYS

ROOT = Path(__file__).parents[2]


def test_the_module_run_as_the_workflow_runs_it_prints_the_offline_line_and_exits_1(
    tmp_path: Path,
) -> None:
    env = {name: value for name, value in os.environ.items() if name not in REMOVED_KEYS}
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
