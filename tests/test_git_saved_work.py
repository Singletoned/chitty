import subprocess
import tempfile
from pathlib import Path

import pytest
from hypothesis import assume, given, settings
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.git import restore_work, save_work
from tests import examples


def run_git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def root(tmp_path: Path) -> Path:
    run_git(tmp_path, "init", "-b", "main")
    run_git(tmp_path, "config", "user.name", "Test")
    run_git(tmp_path, "config", "user.email", "test@example.com")
    (tmp_path / "a.txt").write_text("original")
    (tmp_path / ".gitignore").write_text("ign.log\n")
    run_git(tmp_path, "add", "-A")
    run_git(tmp_path, "commit", "-m", "initial")
    return tmp_path


def test_invalid_refs(root: Path, subtests: pytest.Subtests):
    """`save_work` refuses refs outside `refs/chitty/stash/` and touches nothing, so it never
    overwrites the user's stash or branches.
    """
    (root / "a.txt").write_text("edited")
    refs = run_git(root, "for-each-ref")
    stash = run_git(root, "stash", "list")
    for ref in (
        "refs/stash",
        "refs/heads/x",
        "refs/chitty/stash/",
        "refs/chitty/stashX/TASK-1",
    ):
        with subtests.test(ref=ref):
            with pytest.raises(
                ChittyError, match="saved work must use a ref under refs/chitty/stash/"
            ):
                save_work(root, ref, "message")
            assert run_git(root, "for-each-ref") == refs
            assert run_git(root, "stash", "list") == stash
            assert (root / "a.txt").read_text() == "edited"


def test_clean_ignored(root: Path):
    """With only ignored files changed, `save_work` saves nothing and makes no ref, so there is
    nothing to restore later.
    """
    (root / "ign.log").write_text("ignored")
    assert not save_work(root, "refs/chitty/stash/TASK-1", "message")
    assert "refs/chitty/stash/" not in run_git(root, "for-each-ref")


def test_changes(root: Path):
    """`save_work` saves staged, unstaged and untracked changes to its own ref and cleans the tree,
    leaving ignored files and the user's stash alone.
    """
    for name in ("a.txt", "s.txt", "u.txt", "ign.log"):
        (root / name).write_text(name)
    run_git(root, "add", "s.txt")
    stash = run_git(root, "stash", "list")
    assert save_work(root, "refs/chitty/stash/TASK-1", "message")
    assert (root / "ign.log").read_text() == "ign.log"
    assert run_git(root, "status", "--porcelain") == ""
    for name in ("a.txt", "s.txt", "u.txt"):
        assert run_git(root, "show", f"refs/chitty/stash/TASK-1:{name}") == name
    assert run_git(root, "stash", "list") == stash


def test_hidden_untracked(root: Path):
    """Untracked files are saved even when git config hides them from `status`, so no new file is
    lost during a rebase.
    """
    run_git(root, "config", "status.showUntrackedFiles", "no")
    (root / "n.txt").write_text("new")
    assert save_work(root, "refs/chitty/stash/TASK-1", "message")
    assert run_git(root, "show", "refs/chitty/stash/TASK-1:n.txt") == "new"


def test_existing_ref(root: Path):
    """`save_work` refuses to overwrite an existing saved-work ref, so earlier saved work is never
    lost.
    """
    ref = "refs/chitty/stash/TASK-1"
    run_git(root, "update-ref", ref, "HEAD")
    commit = run_git(root, "rev-parse", ref)
    (root / "a.txt").write_text("edited")
    with pytest.raises(ChittyError, match="already exists; apply it with git stash apply"):
        save_work(root, ref, "message")
    assert run_git(root, "rev-parse", ref) == commit
    assert (root / "a.txt").read_text() == "edited"


def test_restore_round_trip(root: Path):
    """`restore_work` brings back saved edits and new files and deletes the ref, so work set aside
    for a rebase returns.
    """
    ref = "refs/chitty/stash/TASK-1"
    (root / "a.txt").write_bytes(b"edited")
    (root / "u.txt").write_bytes(b"new")
    save_work(root, ref, "message")
    assert restore_work(root, ref)
    assert (root / "a.txt").read_bytes() == b"edited"
    assert (root / "u.txt").read_bytes() == b"new"
    assert ref not in run_git(root, "for-each-ref")


def test_restore_conflict(root: Path):
    """A restore that conflicts leaves the tree clean and keeps the ref, so the saved work can still
    be applied by hand.
    """
    ref = "refs/chitty/stash/TASK-1"
    (root / "a.txt").write_text("saved\n")
    save_work(root, ref, "message")
    commit = run_git(root, "rev-parse", ref)
    (root / "a.txt").write_text("head\n")
    run_git(root, "add", "a.txt")
    run_git(root, "commit", "-m", "head")
    assert not restore_work(root, ref)
    assert run_git(root, "status", "--porcelain") == ""
    assert run_git(root, "rev-parse", ref) == commit


def test_restore_add_collision(root: Path):
    """A restore whose new file now exists on the branch leaves the branch's file and keeps the ref,
    so neither copy is lost.
    """
    ref = "refs/chitty/stash/TASK-1"
    (root / "n.txt").write_text("saved")
    save_work(root, ref, "message")
    commit = run_git(root, "rev-parse", ref)
    (root / "n.txt").write_text("head")
    run_git(root, "add", "n.txt")
    run_git(root, "commit", "-m", "head")
    assert not restore_work(root, ref)
    assert run_git(root, "status", "--porcelain") == ""
    assert (root / "n.txt").read_text() == "head"
    assert run_git(root, "rev-parse", ref) == commit


def test_restore_missing(root: Path):
    """`restore_work` raises naming a missing ref, rather than silently doing nothing."""
    with pytest.raises(ChittyError, match="refs/chitty/stash/TASK-1 does not exist"):
        restore_work(root, "refs/chitty/stash/TASK-1")


def test_restore_dirty(root: Path):
    """`restore_work` refuses a dirty tree and keeps the ref, so it never mixes saved work into new
    changes.
    """
    ref = "refs/chitty/stash/TASK-1"
    (root / "a.txt").write_text("saved")
    save_work(root, ref, "message")
    commit = run_git(root, "rev-parse", ref)
    (root / "precious.txt").write_text("precious")
    with pytest.raises(
        ChittyError, match=f"cannot restore {ref}: the worktree has uncommitted changes"
    ):
        restore_work(root, ref)
    assert (root / "precious.txt").read_text() == "precious"
    assert run_git(root, "rev-parse", ref) == commit


def test_restore_invalid_ref(root: Path):
    """`restore_work` refuses refs outside `refs/chitty/stash/`, so it never pops the user's own
    stash.
    """
    with pytest.raises(ChittyError, match="saved work must use a ref under refs/chitty/stash/"):
        restore_work(root, "refs/stash")


REF = "refs/chitty/stash/TASK-1"
TRACKED_POOL = tuple(f"f{i}.txt" for i in range(6))
UNTRACKED_POOL = tuple(f"n{i}.txt" for i in range(3))
IGNORED_POOL = tuple(f"i{i}.log" for i in range(2))


@st.composite
def scenario(draw):
    count = draw(st.integers(1, 6))
    changes = draw(
        st.lists(
            st.sampled_from(("keep", "unstaged", "staged", "restaged", "delete")),
            min_size=count,
            max_size=count,
        )
    )
    untracked = draw(st.integers(0, 3))
    ignored = draw(st.integers(0, 2))
    assume(untracked or any(change != "keep" for change in changes))
    contents = draw(
        st.lists(
            st.text(alphabet=st.characters(min_codepoint=32, max_codepoint=126), max_size=30),
            min_size=count + untracked + ignored,
            max_size=count + untracked + ignored,
        )
    )
    return changes, untracked, ignored, contents, draw(st.booleans())


@settings(max_examples=examples(25), deadline=None)
@given(scenario())
def test_save_then_restore_round_trips(case):
    """Any mix of staged, unstaged, deleted, untracked and ignored files survives save and restore,
    even after the branch moves on, leaving the user's stash alone.
    """
    changes, untracked, ignored, contents, advance = case
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)

        def git(*args):
            return subprocess.run(
                ["git", *args], cwd=root, check=True, capture_output=True, text=True
            ).stdout

        git("init", "-b", "main")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.com")
        (root / ".gitignore").write_text("*.log\n")
        (root / "base.txt").write_text("base")
        for name in TRACKED_POOL[: len(changes)]:
            (root / name).write_text("original")
        git("add", "-A")
        git("commit", "-m", "initial")
        (root / "base.txt").write_text("stashed")
        git("stash", "push")
        stash = git("stash", "list")
        for name, change, content in zip(TRACKED_POOL, changes, contents):
            path = root / name
            if change == "delete":
                path.unlink()
            elif change != "keep":
                path.write_text("edited:" + content)
                if change in ("staged", "restaged"):
                    git("add", name)
                if change == "restaged":
                    path.write_text("again:" + content)
        names = UNTRACKED_POOL[:untracked] + IGNORED_POOL[:ignored]
        for name, content in zip(names, contents[len(changes) :]):
            (root / name).write_text(content)

        def snapshot(names):
            return {
                name: (root / name).read_bytes() if (root / name).exists() else None
                for name in names
            }

        expected = snapshot(TRACKED_POOL + UNTRACKED_POOL + IGNORED_POOL)
        assert save_work(root, REF, "m")
        assert git("status", "--porcelain") == ""
        assert REF in git("for-each-ref")
        assert snapshot(IGNORED_POOL) == {name: expected[name] for name in IGNORED_POOL}
        if advance:
            (root / "main-only.txt").write_text("main")
            git("add", "main-only.txt")
            git("commit", "-m", "advance")
        assert restore_work(root, REF)
        assert snapshot(TRACKED_POOL + UNTRACKED_POOL + IGNORED_POOL) == expected
        assert REF not in git("for-each-ref")
        assert git("stash", "list") == stash
