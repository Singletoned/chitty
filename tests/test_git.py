import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from unittest import mock

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty import git
from chitty.errors import ChittyError
from tests import examples
from tests.conftest import RepoDirs

# Standard output for non-zero statuses: `true`, padded `true`, or any text.
STDOUTS = st.one_of(st.sampled_from(("true", " \ttrue ")), st.text())


COMMAND = ("git", "rev-parse", "--is-inside-work-tree")
NOT_REPOSITORY = "not a git repository"


@settings(max_examples=examples(30), deadline=None)
@given(st.text())
def test_success_requires_exact_true_output(repo: RepoDirs, stderr):
    """A successful `git rev-parse` counts as a repository only when it prints `true`, so near
    misses are never taken as yes.
    """
    assert git.repository_answer(COMMAND, repo.root, 0, " \ttrue\n", stderr)
    for stdout in ("false", "True", "TRUE", "truex", "xtrue", "true false", ""):
        assert not git.repository_answer(COMMAND, repo.root, 0, stdout, stderr)


@settings(max_examples=examples(30), deadline=None)
@given(st.text().filter(lambda text: text.strip() != "true"), st.text())
def test_success_other_output_is_false(repo: RepoDirs, stdout, stderr):
    """Any successful output other than `true` means not a work tree."""
    assert not git.repository_answer(COMMAND, repo.root, 0, stdout, stderr)


def assert_error_context(directory, stderr, code, stdout):
    with pytest.raises(ChittyError) as raised:
        git.repository_answer(COMMAND, directory, code, stdout, stderr)
    message = str(raised.value)
    assert "`git rev-parse --is-inside-work-tree`" in message
    assert str(directory) in message
    assert stderr.strip() in message


@settings(max_examples=examples(50), deadline=None)
@given(
    st.integers(min_value=-64, max_value=255).filter(lambda code: code != 0),
    st.text(),
    st.text(),
    STDOUTS,
    st.text(),
)
def test_phrase_only_classifies_status_128(
    repo: RepoDirs, code, before, after, stdout, directory_name
):
    """ "not a git repository" means no repository only with exit 128; other failures raise with
    context, so real git errors are not hidden.
    """
    stderr = before + NOT_REPOSITORY + after
    directory = repo.root / directory_name
    if code == 128:
        assert not git.repository_answer(COMMAND, directory, code, stdout, stderr)
    else:
        assert_error_context(directory, stderr, code, stdout)


@settings(max_examples=examples(50), deadline=None)
@given(st.text(), st.text(), STDOUTS, st.text())
def test_status_128_phrase_always_means_not_a_repository(
    repo: RepoDirs, before, after, stdout, directory_name
):
    """Exit 128 with "not a git repository" anywhere in stderr means no repository, whatever the
    stdout.
    """
    stderr = before + NOT_REPOSITORY + after
    answer = git.repository_answer(COMMAND, repo.root / directory_name, 128, stdout, stderr)
    assert not answer


@settings(max_examples=examples(30), deadline=None)
@given(
    st.sampled_from(("Not a git repository", "NOT A GIT REPOSITORY")),
    STDOUTS,
    st.text(),
)
def test_repository_phrase_is_case_sensitive(repo: RepoDirs, stderr, stdout, directory_name):
    """Only git's exact lower-case phrase means no repository, so other messages raise instead of
    being misread.
    """
    assert_error_context(repo.root / directory_name, stderr, 128, stdout)


@settings(max_examples=examples(100), deadline=None)
@given(
    st.integers(min_value=-64, max_value=255).filter(lambda code: code != 0),
    st.text().filter(lambda text: "not a git repository" not in text),
    STDOUTS,
    st.text(),
)
def test_other_failures_raise_with_context(repo: RepoDirs, code, stderr, stdout, directory_name):
    """Other git failures raise naming the command, folder and stderr, so the cause is clear."""
    assert_error_context(repo.root / directory_name, stderr, code, stdout)


def test_status_128_without_repository_phrase_raises(repo: RepoDirs):
    """Exit 128 without the phrase raises, since it is some other fatal git error."""
    assert_error_context(repo.root, "", 128, "true")


@settings(max_examples=examples(100), deadline=None)
@given(st.integers(), st.text(), st.text())
def test_arbitrary_results_return_bool_or_raise_chitty_error(repo: RepoDirs, code, stdout, stderr):
    """`repository_answer` returns a real `bool` or raises `ChittyError` for any input, never
    anything else.
    """
    try:
        result = git.repository_answer(COMMAND, repo.root, code, stdout, stderr)
    except ChittyError:
        return
    assert type(result) is bool


@settings(max_examples=examples(30), deadline=None)
@given(
    depth=st.integers(min_value=1, max_value=4),
    marker=st.one_of(st.none(), st.integers(min_value=0, max_value=4)),
    kind=st.sampled_from(("directory", "file", "symlink")),
)
def test_missing_git_distinguishes_repository_markers(
    repo: RepoDirs, depth: int, marker: int | None, kind: str
):
    """Without `git` on `PATH`, a folder with no `.git` above it is not a repository, but one with a
    `.git` raises naming it, so a missing tool is not mistaken for no repo.
    """
    with tempfile.TemporaryDirectory() as temporary:
        base = Path(temporary).resolve()
        assert not any(os.path.lexists(parent / ".git") for parent in base.parents)
        directories = [base]
        for _ in range(depth):
            child = directories[-1] / "nested"
            child.mkdir()
            directories.append(child)
        if marker is not None:
            level = min(marker, depth)
            marker_path = directories[level] / ".git"
            if kind == "directory":
                marker_path.mkdir()
            elif kind == "file":
                marker_path.touch()
            else:
                marker_path.symlink_to(base / "missing-target")
        empty_path = base / "empty-path"
        empty_path.mkdir()
        with mock.patch.dict(os.environ, {"PATH": str(empty_path)}):
            if marker is None:
                assert not git.is_repository(directories[-1])
            else:
                with pytest.raises(ChittyError) as raised:
                    git.is_repository(directories[-1])
                message = str(raised.value)
                assert "`git`" in message
                assert "PATH" in message
                assert str(directories[min(int(marker), depth)] / ".git") in message


def test_invalid_directories_raise_with_or_without_git(repo: RepoDirs):
    """`is_repository` refuses a missing path or a file, naming it, whether or not `git` is
    installed.
    """
    path = repo.tmp / "missing"
    regular_file = repo.tmp / "file"
    regular_file.touch()
    empty_path = repo.tmp / "empty-path"
    empty_path.mkdir()
    for git_path in (os.environ["PATH"], str(empty_path)):
        with mock.patch.dict(os.environ, {"PATH": git_path}):
            for invalid in (path, regular_file):
                with pytest.raises(ChittyError, match=str(invalid.resolve())):
                    git.is_repository(invalid)


def test_repository_detection_without_missing_git(repo: RepoDirs):
    """`is_repository` is true in a repo and its subfolders, and false inside `.git` or outside any
    repo.
    """
    git_init(repo.root)
    nested = repo.root / "nested"
    nested.mkdir()
    assert git.is_repository(repo.root)
    assert git.is_repository(nested)
    assert not git.is_repository(repo.root / ".git")
    with tempfile.TemporaryDirectory() as temporary:
        assert not git.is_repository(Path(temporary))


def test_invalid_repository_format_raises(repo: RepoDirs):
    """An unsupported repository format raises with git's error rather than reading as no
    repository.
    """
    git_init(repo.root)
    config = repo.root / ".git" / "config"
    config.write_text(
        config.read_text().replace("repositoryformatversion = 0", "repositoryformatversion = 99")
    )
    with pytest.raises(ChittyError, match="found 99"):
        git.is_repository(repo.root)


def test_not_repository_detection_uses_c_locale(repo: RepoDirs):
    """Git runs in the C locale, so a translated error still reads as no repository."""
    fake_bin = repo.tmp / "fake-bin"
    fake_bin.mkdir()
    fake_git = fake_bin / "git"
    fake_git.write_text(
        "#!/bin/sh\n"
        'if [ "$LC_ALL" = C ]; then\n'
        '  echo "fatal: not a git repository" >&2\n'
        "else\n"
        '  echo "Schwerwiegend: Kein Git-Repository" >&2\n'
        "fi\n"
        "exit 128\n"
    )
    fake_git.chmod(0o755)
    with (
        tempfile.TemporaryDirectory() as temporary,
        mock.patch.dict(os.environ, {"PATH": str(fake_bin), "LANG": "de_DE.UTF-8"}),
    ):
        os.environ.pop("LC_ALL", None)
        assert not git.is_repository(Path(temporary))


def git_init(root: Path) -> None:
    subprocess.run(["git", "init", "--quiet"], cwd=root, check=True)


def test_non_repository_surfaces_git_failure(repo: RepoDirs):
    """`worktree_for_branch` outside a repo raises naming the failed git command, not an empty
    answer.
    """
    with pytest.raises(ChittyError, match="git worktree list"):
        git.worktree_for_branch(repo.root, "task-1")


def run_git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)
    return result.stdout


def commit(root: Path, message: str) -> str:
    run_git(root, "add", "--all")
    run_git(root, "commit", "--quiet", "-m", message)
    return run_git(root, "rev-parse", "HEAD").strip()


def init_main(root: Path) -> None:
    run_git(root, "init", "--quiet", "-b", "main")
    run_git(root, "config", "user.email", "test@example.com")
    run_git(root, "config", "user.name", "Test")


@pytest.fixture
def rebase_root(repo: RepoDirs) -> Path:
    root = repo.root
    init_main(root)
    (root / "shared.txt").write_text("base\n")
    commit(root, "base")
    run_git(root, "checkout", "-b", "task-1")
    return root


def test_clean_rebase_returns_empty(rebase_root: Path):
    """A clean `rebase_onto` returns no conflicts and leaves the branch on top of `main`."""
    root = rebase_root
    (root / "branch.txt").write_text("branch\n")
    commit(root, "branch change")
    run_git(root, "checkout", "main")
    (root / "main.txt").write_text("main\n")
    commit(root, "main change")
    run_git(root, "checkout", "task-1")

    assert git.rebase_onto(root, "main") == []
    assert not git.rebase_in_progress(root)
    assert git.is_ancestor(root, "main", "task-1")


def test_conflicting_rebase_preserves_paths_containing_spaces(rebase_root: Path):
    """A conflicting rebase reports exact conflicted paths, spaces included, and leaves the rebase
    open to resolve.
    """
    root = rebase_root
    (root / "shared.txt").rename(root / "shared file.txt")
    commit(root, "rename shared file")
    path = root / "shared file.txt"
    path.write_text("branch\n")
    commit(root, "branch change")
    run_git(root, "checkout", "main")
    (root / "shared file.txt").write_text("main\n")
    commit(root, "main change")
    run_git(root, "checkout", "task-1")

    assert git.rebase_onto(root, "main") == ["shared file.txt"]
    assert git.rebase_in_progress(root)
    assert run_git(root, "diff", "--name-only", "--diff-filter=U").splitlines() == [
        "shared file.txt"
    ]


@pytest.fixture
def tips_root(repo: RepoDirs) -> Path:
    init_main(repo.root)
    return repo.root


def test_branch_tips_keep_full_refs_distinct(tips_root: Path):
    """`branch_tips` keys by full ref and skips `origin/HEAD`, so a local branch named `origin/x` is
    not confused with a remote one.
    """
    root = tips_root
    (root / "base").write_text("base")
    commit(root, "base")
    run_git(root, "branch", "origin/task-5")
    run_git(root, "checkout", "-b", "task-5")
    (root / "different").write_text("different")
    remote = commit(root, "different tip")
    local = run_git(root, "rev-parse", "refs/heads/origin/task-5").strip()
    run_git(root, "update-ref", "refs/remotes/origin/task-5", remote)
    run_git(root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/task-5")
    tips = git.branch_tips(root)
    assert tips["refs/heads/origin/task-5"] == local
    assert tips["refs/remotes/origin/task-5"] == remote
    assert tips["refs/heads/origin/task-5"] != tips["refs/remotes/origin/task-5"]
    assert "refs/remotes/origin/HEAD" not in tips


def test_ref_resolution_and_ancestry(tips_root: Path):
    """`is_ancestor` and `ref_commit` handle self, missing, unborn and annotated-tag refs, and raise
    on unknown refs.
    """
    root = tips_root
    (root / "one").write_text("one")
    first = commit(root, "one")
    run_git(root, "checkout", "-b", "worker")
    (root / "two").write_text("two")
    second = commit(root, "two")
    assert git.is_ancestor(root, first, second)
    assert git.is_ancestor(root, first, first)
    assert not git.is_ancestor(root, second, first)
    assert git.ref_commit(root, "worker") == second
    assert git.ref_commit(root, "missing") is None
    run_git(root, "checkout", "--orphan", "unborn")
    assert git.ref_commit(root, "unborn") is None
    run_git(root, "checkout", "worker")
    run_git(root, "tag", "-a", "annotated", "-m", "tag")
    assert git.ref_commit(root, "annotated") == second
    with pytest.raises(ChittyError):
        git.is_ancestor(root, "unknown", second)


@settings(max_examples=examples(8), deadline=None)
@given(
    st.dictionaries(
        st.tuples(
            st.sampled_from(("chitty/tasks", "chitty/tasks/archive")),
            st.integers(min_value=0, max_value=20),
        ),
        st.text(alphabet="abcé", min_size=1, max_size=12),
        min_size=1,
        max_size=8,
    )
)
def test_files_at_preserves_odd_paths_and_content(tips_root: Path, tree):
    """Reading tickets from a commit keeps paths with quotes, tabs, newlines and non-ASCII text, so
    no ticket is lost or misnamed.
    """
    root = tips_root
    shutil.rmtree(root / ".git", ignore_errors=True)
    shutil.rmtree(root / "chitty", ignore_errors=True)
    run_git(root, "init", "--quiet", "-b", "main")
    run_git(root, "config", "user.email", "test@example.com")
    run_git(root, "config", "user.name", "Test")
    expected = {}
    for (directory, index), content in tree.items():
        filename = f'{index}"quote\ttab\nnewline-é[x].md'
        path = Path(directory) / filename
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(content)
        expected[path] = content
    commit(root, "tickets")
    entries = git.tree_entries(root, "main", [Path("chitty/tasks")])
    contents = git.read_blobs(root, [(object_id, path) for path, object_id in entries])
    assert {path: contents[object_id, path][1] for path, object_id in entries} == expected


def test_files_at_rejects_non_utf8(tips_root: Path):
    """A ticket blob that is not UTF-8 raises naming its path, not a decode traceback."""
    root = tips_root
    path = Path("chitty/tasks/TASK-1.md")
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_bytes(b"\xff")
    commit(root, "invalid utf8")
    with pytest.raises(ChittyError, match=str(path)):
        entries = git.tree_entries(root, "main", [Path("chitty/tasks")])
        git.read_blobs(root, [(object_id, path) for path, object_id in entries])


def test_changed_since_split_point(tips_root: Path):
    """`changed_since_split_point` sees only changes on `ref` since the merge base, treats paths
    literally and refuses unrelated histories.
    """
    root = tips_root
    path = Path("ticket[x].md")
    (root / path).write_text("base")
    commit(root, "base")
    run_git(root, "checkout", "-b", "ref")
    (root / path).write_text("changed")
    commit(root, "change")
    assert git.changed_since_split_point(root, "ref", "main", [path])
    assert not git.changed_since_split_point(root, "main", "ref", [path])
    assert not git.changed_since_split_point(root, "invalid", "invalid", [])
    run_git(root, "checkout", "--orphan", "other")
    run_git(root, "rm", "-rf", ".")
    (root / "other").write_text("other")
    commit(root, "unrelated")
    with pytest.raises(ChittyError, match="unrelated histories"):
        git.changed_since_split_point(root, "other", "main", [path])


def test_changed_since_split_literal_path_and_unrelated_history(tips_root: Path):
    """`changed_since_split` treats paths literally, ignores changes on the other side and refuses
    unrelated histories.
    """
    root = tips_root
    path = Path("ticket[x].md")
    (root / path).write_text("base")
    commit(root, "base")
    run_git(root, "checkout", "-b", "against")
    (root / path).write_text("against")
    commit(root, "against change")
    run_git(root, "checkout", "-b", "ref", "main")
    assert not git.changed_since_split(root, "ref", "against", [path])
    (root / path).write_text("ref")
    commit(root, "ref change")
    assert git.changed_since_split(root, "ref", "against", [path])
    run_git(root, "checkout", "--orphan", "other")
    run_git(root, "rm", "-rf", ".")
    (root / "other").write_text("other")
    commit(root, "unrelated")
    with pytest.raises(ChittyError, match="unrelated histories"):
        git.changed_since_split(root, "other", "main", [path])
