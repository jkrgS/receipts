from receipts.evidence.git import GitRepo
from tests.repos import TempRepo


def test_an_older_commit_is_an_ancestor_of_a_newer_one(git_repo: TempRepo) -> None:
    first = git_repo.commit({"a.txt": "one\n"}, "feat: first")
    second = git_repo.commit({"a.txt": "two\n"}, "feat: second")

    repo = GitRepo(git_repo.root)

    assert repo.is_ancestor(first, second)
    assert not repo.is_ancestor(second, first)


def test_a_commit_is_its_own_ancestor(git_repo: TempRepo) -> None:
    only = git_repo.commit({"a.txt": "one\n"}, "feat: first")

    assert GitRepo(git_repo.root).is_ancestor(only, only)


def test_a_commit_on_another_branch_is_not_an_ancestor(git_repo: TempRepo) -> None:
    base = git_repo.commit({"a.txt": "one\n"}, "feat: base")
    git_repo.git("checkout", "-b", "topic")
    topic = git_repo.commit({"b.txt": "two\n"}, "feat: topic")
    git_repo.git("checkout", "main")
    main = git_repo.commit({"c.txt": "three\n"}, "feat: main")

    repo = GitRepo(git_repo.root)

    assert repo.is_ancestor(base, topic)
    assert not repo.is_ancestor(topic, main)


def test_an_unknown_sha_is_not_an_ancestor_either_way(git_repo: TempRepo) -> None:
    known = git_repo.commit({"a.txt": "one\n"}, "feat: first")
    repo = GitRepo(git_repo.root)

    assert not repo.is_ancestor("0" * 40, known)
    assert not repo.is_ancestor(known, "0" * 40)


def test_a_commit_that_history_rewriting_removed_is_not_an_ancestor(git_repo: TempRepo) -> None:
    git_repo.commit({"a.txt": "one\n"}, "feat: first")
    doomed = git_repo.commit({"a.txt": "two\n"}, "feat: doomed")
    git_repo.git("reset", "--hard", "HEAD~1")
    git_repo.git("reflog", "expire", "--expire=now", "--all")
    git_repo.git("gc", "--prune=now", "--quiet")
    head = git_repo.commit({"a.txt": "three\n"}, "feat: replacement")

    assert not GitRepo(git_repo.root).is_ancestor(doomed, head)
