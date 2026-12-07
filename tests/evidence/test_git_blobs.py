import subprocess
import sys
from contextlib import suppress
from pathlib import Path

import pytest

from receipts.errors import ReceiptsError
from receipts.evidence.git import BlobReader, GitRepo
from tests.repos import TempRepo


def commit_bytes(repo: TempRepo, files: dict[str, bytes]) -> str:
    for name, content in files.items():
        (repo.root / name).write_bytes(content)
    repo.git("add", "--all")
    repo.git("commit", "--message", "feat: files")
    return repo.git("rev-parse", "HEAD").stdout.strip()


def start_process(script: str) -> subprocess.Popen[bytes]:
    """Start a Python script that stands in for `git cat-file --batch`."""
    return subprocess.Popen(
        [sys.executable, "-c", script], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    )


def read_twice_from_a_dead_process() -> None:
    process = start_process("pass")
    process.wait()
    with BlobReader(process) as blobs:
        with suppress(ReceiptsError):
            blobs.read("HEAD", "a.py")
        blobs.read("HEAD", "a.py")


def test_read_returns_the_text_as_committed(git_repo: TempRepo) -> None:
    sha = git_repo.commit({"a.py": "one\ntwo\n"}, "feat: first")
    git_repo.commit({"a.py": "changed\n"}, "feat: second")

    with GitRepo(git_repo.root).blobs() as blobs:
        assert blobs.read(sha, "a.py") == "one\ntwo\n"
        assert blobs.read("HEAD", "a.py") == "changed\n"


def test_read_keeps_the_text_of_an_empty_file(git_repo: TempRepo) -> None:
    sha = git_repo.commit({"empty.py": ""}, "feat: empty")

    with GitRepo(git_repo.root).blobs() as blobs:
        assert blobs.read(sha, "empty.py") == ""


def test_read_gives_none_for_a_file_that_is_not_there(git_repo: TempRepo) -> None:
    sha = git_repo.commit({"a.py": "one\n"}, "feat: first")

    with GitRepo(git_repo.root).blobs() as blobs:
        assert blobs.read(sha, "missing.py") is None
        assert blobs.read(sha, "with space.py") is None
        assert blobs.read("0" * 40, "a.py") is None


def test_read_gives_none_for_a_folder(git_repo: TempRepo) -> None:
    sha = git_repo.commit({"pkg/a.py": "one\n"}, "feat: package")

    with GitRepo(git_repo.root).blobs() as blobs:
        assert blobs.read(sha, "pkg") is None
        assert blobs.read(sha, "pkg/a.py") == "one\n"


def test_read_gives_none_for_binary_and_non_utf8_bytes(git_repo: TempRepo) -> None:
    sha = commit_bytes(
        git_repo,
        {"data.bin": b"ab\x00cd", "latin.txt": b"caf\xe9\n", "good.txt": "café\n".encode()},
    )

    with GitRepo(git_repo.root).blobs() as blobs:
        assert blobs.read(sha, "data.bin") is None
        assert blobs.read(sha, "latin.txt") is None
        assert blobs.read(sha, "good.txt") == "café\n"


@pytest.mark.parametrize(
    ("size", "kept"),
    [
        pytest.param(524_288, True, id="exactly-512-KiB"),
        pytest.param(524_289, False, id="one-byte-over"),
        pytest.param(2_000_000, False, id="far-over"),
    ],
)
def test_read_gives_none_above_512_kib_and_stays_in_step(
    git_repo: TempRepo, size: int, kept: bool
) -> None:
    sha = commit_bytes(git_repo, {"big.txt": b"x" * size, "small.txt": b"after\n"})

    with GitRepo(git_repo.root).blobs() as blobs:
        assert (blobs.read(sha, "big.txt") is not None) is kept
        assert blobs.read(sha, "small.txt") == "after\n"


def test_a_path_with_a_newline_is_never_asked_for(git_repo: TempRepo) -> None:
    sha = git_repo.commit({"a.py": "one\n", "odd\nname.py": "two\n"}, "feat: odd name")

    with GitRepo(git_repo.root).blobs() as blobs:
        assert blobs.read(sha, "odd\nname.py") is None
        assert blobs.read(sha, "a.py") == "one\n"


def test_leaving_the_block_ends_the_git_process(git_repo: TempRepo) -> None:
    git_repo.commit({"a.py": "one\n"}, "feat: first")

    with GitRepo(git_repo.root).blobs() as blobs:
        pass

    with pytest.raises(ValueError, match="closed file"):
        blobs.read("HEAD", "a.py")


def test_a_git_that_stops_answering_is_an_error(
    git_repo: TempRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = tmp_path / "bin"
    fake.mkdir()
    (fake / "git").write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    (fake / "git").chmod(0o755)
    monkeypatch.setenv("PATH", str(fake))

    with GitRepo(git_repo.root).blobs() as blobs, pytest.raises(ReceiptsError) as failure:
        blobs.read("HEAD", "a.py")

    assert failure.value.message == "git cat-file stopped unexpectedly."


def test_a_broken_pipe_never_replaces_the_error_when_the_block_ends() -> None:
    with pytest.raises(ReceiptsError) as failure:
        read_twice_from_a_dead_process()

    assert failure.value.message == "git cat-file stopped unexpectedly."


def test_an_answer_that_ends_short_of_its_size_is_an_error() -> None:
    script = (
        "import sys; sys.stdin.readline(); "
        "sys.stdout.write('abc blob 10\\nshort'); sys.stdout.flush()"
    )

    with BlobReader(start_process(script)) as blobs, pytest.raises(ReceiptsError) as failure:
        blobs.read("HEAD", "a.py")

    assert failure.value.message == "git cat-file stopped unexpectedly."
