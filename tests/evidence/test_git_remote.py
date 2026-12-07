import pytest

from receipts.evidence.git import GitRepo
from tests.repos import TempRepo


@pytest.mark.parametrize(
    ("address", "expected"),
    [
        pytest.param(
            "https://example.com/owner/repo.git",
            "https://example.com/owner/repo.git",
            id="https-without-credentials",
        ),
        pytest.param(
            "https://user:token@example.com/owner/repo.git",
            "https://example.com/owner/repo.git",
            id="https-user-and-password",
        ),
        pytest.param(
            "https://token@example.com/owner/repo.git",
            "https://example.com/owner/repo.git",
            id="https-token-only",
        ),
        pytest.param(
            "https://user:token@example.com:8443/owner/repo.git",
            "https://example.com:8443/owner/repo.git",
            id="https-keeps-the-port",
        ),
        pytest.param(
            "ssh://git@example.com/owner/repo.git",
            "ssh://example.com/owner/repo.git",
            id="ssh-url",
        ),
        pytest.param(
            "git@example.com:owner/repo.git",
            "git@example.com:owner/repo.git",
            id="scp-style-with-user",
        ),
        pytest.param(
            "example.com:owner/repo.git", "example.com:owner/repo.git", id="scp-style-without-user"
        ),
        pytest.param(
            "git@example.com:/srv/git/repo.git",
            "git@example.com:/srv/git/repo.git",
            id="scp-style-absolute-path",
        ),
        pytest.param("../elsewhere/repo.git", None, id="relative-path"),
        pytest.param("/srv/git/repo.git", None, id="absolute-path"),
        pytest.param("file:///srv/git/repo.git", None, id="file-url"),
        pytest.param("file://localhost/srv/git/repo.git", None, id="file-url-with-host"),
    ],
)
def test_remote_url_keeps_only_a_network_address_without_credentials(
    git_repo: TempRepo, address: str, expected: str | None
) -> None:
    git_repo.git("remote", "add", "origin", address)

    assert GitRepo.discover(git_repo.root).remote_url() == expected


def test_remote_url_is_none_without_a_remote(git_repo: TempRepo) -> None:
    assert GitRepo.discover(git_repo.root).remote_url() is None


def test_remote_url_reads_only_origin(git_repo: TempRepo) -> None:
    git_repo.git("remote", "add", "upstream", "https://example.com/owner/repo.git")

    assert GitRepo.discover(git_repo.root).remote_url() is None
