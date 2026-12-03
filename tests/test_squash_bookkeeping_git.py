import os
import string
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from unittest.mock import patch

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.git import _git, squash_bookkeeping
from chitty.ids import TaskId
from tests import examples

DIRECTORIES = (PurePosixPath("chitty/tasks"), PurePosixPath("chitty/human"))
TASK = TaskId.parse("TASK-1")
letters = st.text(string.ascii_letters + string.digits + " ", max_size=20)
names = st.text(string.ascii_lowercase + string.digits, min_size=1, max_size=20)
subjects = st.text(string.printable[:95], min_size=1, max_size=20).filter(lambda s: bool(s.strip()))
authors = st.text(string.ascii_letters + string.digits, min_size=1, max_size=20)


def setup_repo(tmp):
    main = Path(tmp) / "main"
    main.mkdir()
    git(main, "init", "-b", "main")
    git(main, "config", "user.name", "Test")
    git(main, "config", "user.email", "test@example.com")
    put(main, "chitty/tasks/TASK-1--t.md", "initial")
    put(main, "src/a.py", "initial")
    git(main, "add", ".")
    git(main, "commit", "-m", "initial")
    branch = Path(tmp) / "branch"
    git(main, "worktree", "add", "-b", "task-1", str(branch))
    return main, branch


def git(root, *args, env=None):
    return subprocess.run(
        ["git", *args], cwd=root, env=env, text=True, capture_output=True, check=True
    ).stdout.strip()


def put(root, path, text):
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text)


def commit(root, subject, index, author="Test"):
    git(root, "add", "-A")
    env = os.environ | {
        "GIT_AUTHOR_NAME": author,
        "GIT_AUTHOR_EMAIL": "author@example.com",
        "GIT_AUTHOR_DATE": f"2020-01-01T00:00:{index:02d}+00:00",
    }
    git(root, "-c", "commit.cleanup=verbatim", "commit", "-m", subject, env=env)


def squash(root):
    return squash_bookkeeping(root, "main", "task-1", TASK, DIRECTORIES)


@settings(max_examples=examples(20), deadline=None)
@given(
    st.lists(
        st.tuples(st.booleans(), st.booleans(), letters, names, subjects, authors),
        min_size=2,
        max_size=6,
    )
)
def test_histories(draws):
    """Squashing keeps the branch tree and each implementation commit's subject, author, date
    and `src` tree, and folds two or more bookkeeping commits into one landing commit.
    """
    with tempfile.TemporaryDirectory() as tmp:
        _, root = setup_repo(tmp)
        ticket = "chitty/tasks/TASK-1--t.md"
        expected = []
        count = 0
        for i, (book, rename, text, name, subject, author) in enumerate(draws):
            if book:
                count += 1
                if rename:
                    new = f"chitty/tasks/TASK-1--{name}{i}.md"
                    (root / ticket).rename(root / new)
                    ticket = new
                put(root, ticket, f"{text} {i}")
                commit(root, "chitty: edit TASK-1", i, author)
            else:
                put(root, f"src/{name}{i}.py", f"{text} {i}")
                commit(root, subject.strip(), i, author)
                expected.append(
                    (
                        git(root, "show", "-s", "--format=%s%n%an%n%aI", "HEAD"),
                        git(root, "rev-parse", "HEAD:src"),
                    )
                )
        old = git(root, "rev-parse", "HEAD")
        tree = git(root, "rev-parse", "HEAD^{tree}")
        assert squash(root) == (count if count >= 2 else 0)
        assert git(root, "rev-parse", "HEAD^{tree}") == tree
        if count < 2:
            assert git(root, "rev-parse", "HEAD") == old
            return
        shas = git(root, "rev-list", "--reverse", "main..HEAD").splitlines()
        assert len(shas) == len(expected) + 1
        for sha, (metadata, src_tree) in zip(shas, expected):
            assert git(root, "show", "-s", "--format=%s%n%an%n%aI", sha) == metadata
            assert git(root, "rev-parse", f"{sha}:src") == src_tree
        assert (
            git(root, "show", "-s", "--format=%B", "HEAD")
            == f"chitty: land TASK-1\n\nSquashed {count} Chitty bookkeeping commits."
            "\n\nTask: TASK-1"
        )
        paths = git(root, "diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD").splitlines()
        assert all(p.startswith("chitty/tasks/") for p in paths)


def test_not_rebased(tmp_path):
    """Squashing refuses a branch not rebased onto `main` and leaves it untouched,
    so it never rewrites history it cannot replay cleanly.
    """
    main, root = setup_repo(tmp_path)
    old = git(root, "rev-parse", "HEAD")
    put(main, "src/b.py", "change")
    commit(main, "main change", 1)
    with pytest.raises(ChittyError, match="rebase.*main"):
        squash(root)
    assert git(root, "rev-parse", "HEAD") == old


def test_mixed_commit(tmp_path):
    """A commit mixing ticket and code edits stops the squash, so ticket edits stay with
    their code.
    """
    _, root = setup_repo(tmp_path)
    for i in range(2):
        put(root, "chitty/tasks/TASK-1--t.md", str(i))
        commit(root, "chitty: edit TASK-1", i)
    put(root, "chitty/tasks/TASK-1--t.md", "mixed")
    put(root, "src/a.py", "mixed")
    commit(root, "implementation", 2)
    old = git(root, "rev-parse", "HEAD")
    assert squash(root) == 0
    assert git(root, "rev-parse", "HEAD") == old


def test_restore_failure_rolls_back(tmp_path):
    """A failure mid-squash restores the original `HEAD` and a clean worktree,
    so a branch is never left half rewritten.
    """
    _, root = setup_repo(tmp_path)
    for i in range(2):
        put(root, "chitty/tasks/TASK-1--t.md", str(i))
        commit(root, "chitty: edit TASK-1", i)
    put(root, "src/a.py", "implementation")
    commit(root, "implementation", 2)
    old = git(root, "rev-parse", "HEAD")

    def fail_restore(path, *args):
        if "restore" in args:
            raise ChittyError("injected")
        return _git(path, *args)

    with (
        patch("chitty.git._git", side_effect=fail_restore),
        pytest.raises(ChittyError, match="restore"),
    ):
        squash(root)
    assert git(root, "rev-parse", "HEAD") == old
    assert git(root, "status", "--porcelain") == ""
