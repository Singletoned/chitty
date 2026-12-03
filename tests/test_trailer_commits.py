import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.git import TRAILER_LOG_OPTIONS, TrailerCommit, parse_trailer_log, trailer_commits
from chitty.ids import TaskId
from tests.conftest import RepoDirs

sha = st.text(alphabet="0123456789abcdef", min_size=40, max_size=40)
subject = st.text(alphabet=st.characters(blacklist_categories=("C",)), max_size=20).filter(
    lambda value: value == value.strip() and value.isprintable() or value == ""
)
part = st.text(
    alphabet=st.characters(blacklist_characters="/\0\x1e", blacklist_categories=("Cs",)),
    min_size=1,
    max_size=10,
).filter(lambda x: x not in (".", ".."))
path = st.one_of(
    st.lists(part, min_size=1, max_size=3).map(lambda parts: PurePosixPath("/".join(parts))),
    st.sampled_from([PurePosixPath("\nleading"), PurePosixPath("a\x1f\r\n é'\"")]),
)
ids = st.tuples(st.sampled_from(["TASK", "HUMAN"]), st.integers(1, 10000)).map(lambda v: TaskId(*v))
commit = st.builds(
    TrailerCommit,
    sha,
    subject,
    st.lists(ids, max_size=3).map(tuple),
    st.lists(path, max_size=3).map(tuple),
)


def render(commits, junk):
    return "".join(
        "\x1e"
        + c.sha
        + "\x1f"
        + c.subject
        + "\x1f"
        + ",".join([*(str(i) for i in c.task_ids), *junk])
        + "\x1f\0"
        + ("\n" + "".join(str(p) + "\0" for p in c.paths) if c.paths else "")
        for c in commits
    )


def run_git(root: Path, *args, input=None):
    return subprocess.run(
        ["git", *args], cwd=root, input=input, capture_output=True, check=True
    ).stdout


@dataclass
class Trailers:
    root: Path
    expected: list[TrailerCommit]


@pytest.fixture
def trailers(repo: RepoDirs) -> Trailers:
    root = repo.root
    run_git(root, "init")
    run_git(root, "config", "user.name", "Test")
    run_git(root, "config", "user.email", "test@example.com")
    (root / "src").mkdir()
    (root / "src/a.py").write_text("a")
    (root / "src/b\rc.py").write_text("b")
    run_git(root, "add", "src")
    run_git(root, "commit", "-m", "Add ü", "-m", "Task: TASK-1\nTask: TASK-2")
    first = run_git(root, "rev-parse", "HEAD").decode().strip()
    path = 'chitty/tasks/TASK-1 ü "q".md'
    (root / path).parent.mkdir(parents=True)
    (root / path).write_text("ticket")
    run_git(root, "add", path)
    run_git(root, "commit", "-m", "Ticket")
    second = run_git(root, "rev-parse", "HEAD").decode().strip()
    run_git(root, "commit", "--allow-empty", "-m", "chitty: edit TASK-1")
    third = run_git(root, "rev-parse", "HEAD").decode().strip()
    expected = [
        TrailerCommit(third, "chitty: edit TASK-1", (), ()),
        TrailerCommit(second, "Ticket", (), (PurePosixPath(path),)),
        TrailerCommit(
            first,
            "Add ü",
            (TaskId.parse("TASK-1"), TaskId.parse("TASK-2")),
            (PurePosixPath("src/a.py"), PurePosixPath("src/b\rc.py")),
        ),
    ]
    return Trailers(root, expected)


def test_log(trailers: Trailers):
    """`trailer_commits` reads each commit's subject, `Task:` trailers and paths, odd
    characters included, so landed work maps to its tickets.
    """
    assert (
        run_git(trailers.root, "log", "main", *TRAILER_LOG_OPTIONS)
        == render(trailers.expected, []).encode()
    )
    assert trailer_commits(trailers.root, "main") == trailers.expected


def test_config(trailers: Trailers):
    """User Git settings that change `git log` output do not change what `trailer_commits` reads."""
    for key, value in [
        ("log.showSignature", "true"),
        ("i18n.logOutputEncoding", "ISO-8859-1"),
        ("log.showRoot", "false"),
    ]:
        run_git(trailers.root, "config", key, value)
    assert trailer_commits(trailers.root, "main") == trailers.expected


def test_invalid_utf8(trailers: Trailers):
    """A path that is not UTF-8 fails loudly instead of being misread."""
    blob = run_git(trailers.root, "hash-object", "-w", "--stdin", input=b"data").strip()
    tree = (
        run_git(trailers.root, "mktree", input=b"100644 blob " + blob + b"\tbad\xff\n")
        .strip()
        .decode()
    )
    commit = run_git(trailers.root, "commit-tree", tree, "-p", "main", "-m", "bad").strip().decode()
    with pytest.raises(ChittyError):
        trailer_commits(trailers.root, commit)


def test_unknown_ref(trailers: Trailers):
    """An unknown ref fails naming `git log` and the repository, so the cause is clear."""
    with pytest.raises(ChittyError) as caught:
        trailer_commits(trailers.root, "nope")
    assert "git log" in str(caught.value)
    assert str(trailers.root) in str(caught.value)


@given(
    st.lists(commit, max_size=5),
    st.lists(st.sampled_from(["x", "TASK-", "TASK-1-2", "1"]), max_size=2),
)
def test_round_trip(commits, junk):
    """`parse_trailer_log` reads back any rendered log, ignoring trailer values that are not IDs."""
    assert parse_trailer_log(render(commits, junk)) == commits


@given(sha, subject)
def test_malformed(digest, title):
    """Malformed log output fails loudly rather than yielding wrong commits."""
    c = TrailerCommit(digest, title, (), (PurePosixPath("ab"),))
    text = render([c], [])
    cases = [
        text.replace(title + "\x1f", title + "\x1fX\x1f", 1),
        text.replace("ab\0", "a\x1eb\0"),
        "junk" + text,
        text + "\0",
        text.replace(digest, digest[:-1]),
        text.replace(digest, digest[:-1] + "g"),
        text[:-1],
    ]
    for case in cases:
        with pytest.raises(ChittyError):
            parse_trailer_log(case)


@given(st.lists(commit, min_size=1, max_size=5))
def test_without_z(commits):
    """Log output without NUL separators is refused, since paths could then be split wrongly."""
    with pytest.raises(ChittyError):
        parse_trailer_log(render(commits, []).replace("\0", "\n"))
