import re

from tests.repos import TempRepo


def test_commit_returns_the_full_sha_of_head(git_repo: TempRepo) -> None:
    sha = git_repo.commit({"src/app.py": "print('hi')\n", "README.md": "# app\n"}, "feat: add app")

    assert re.fullmatch(r"[0-9a-f]{40}", sha)
    assert sha == git_repo.git("rev-parse", "HEAD").stdout.strip()
    assert git_repo.git("ls-files").stdout.split() == ["README.md", "src/app.py"]
