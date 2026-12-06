from importlib.resources import files
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parents[2]


def test_packaged_skills_json_is_byte_identical_to_the_root_copy() -> None:
    root_copy = REPO_ROOT / "skills.json"
    if not root_copy.exists():
        pytest.skip("the repository root is not present")

    packaged = files("receipts") / "data" / "skills.json"

    assert packaged.read_bytes() == root_copy.read_bytes()
