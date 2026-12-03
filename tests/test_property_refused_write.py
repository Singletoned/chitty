import subprocess
from datetime import date
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.config import load_repo_config
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.store import Edit, Repo
from tests import examples
from tests.conftest import RepoDirs


def plain_note(text: str) -> bool:
    if not text.strip():
        return False
    for line in text.splitlines():
        content = line.lstrip(" ")
        if content.startswith(("#", "```", "~~~")):
            return False
        underline = content.rstrip(" ")
        if underline and (set(underline) == {"="} or set(underline) == {"-"}):
            return False
    return True


NOTES = st.text(
    alphabet=st.one_of(st.characters(min_codepoint=32, max_codepoint=126), st.just("\n")),
    min_size=1,
    max_size=80,
).filter(plain_note)
TITLES = st.text(
    alphabet=st.characters(min_codepoint=32, max_codepoint=126),
    min_size=1,
    max_size=40,
).filter(lambda title: any(character.isalnum() for character in title))


def test_rejects_section_boundaries_and_blank_text(subtests):
    """The `plain_note` filter rejects headings, setext underlines, fences and blank text, so the
    property test never feeds notes that would legitimately change ticket structure.
    """
    for text in (
        "0\n=",
        "x\n-",
        "x\n  ---",
        "x\n=  ",
        " # x",
        "x\n  ## y",
        " ```",
        "  ~~~",
        "   ",
    ):
        with subtests.test(text=text):
            assert not plain_note(text)


def test_accepts_plain_text(subtests):
    """The `plain_note` filter keeps ordinary text, so the property test still covers real notes."""
    for text in ("plain text", "a\nb = c", "x - y"):
        with subtests.test(text=text):
            assert plain_note(text)


@pytest.fixture
def store(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> Repo:
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    config = repo.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    for args in (
        ("init", "--quiet"),
        ("config", "user.email", "test@example.com"),
        ("config", "user.name", "Test"),
    ):
        subprocess.run(["git", *args], cwd=repo.root, check=True, capture_output=True)
    store = Repo(repo.root, load_repo_config(repo.root))
    tasks = store.context("tasks")
    store.add(tasks, "First", "Describe.", [], {}, date(2026, 10, 23))
    store.add(tasks, "Second", "Describe.", [], {"depends_on": ["TASK-1"]}, date(2026, 10, 23))
    subprocess.run(
        ["git", "add", "chitty.toml"],
        cwd=repo.root,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "commit", "--quiet", "-m", "test baseline"],
        cwd=repo.root,
        check=True,
        capture_output=True,
    )
    return store


def _snapshot(root: Path):
    files = {
        path.relative_to(root): path.read_bytes()
        for path in (root / "chitty").rglob("*")
        if path.is_file()
    }
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return files, status


@settings(max_examples=examples(30), deadline=None)
@given(
    invalid=st.sampled_from(("self-dependency", "cycle")),
    note=st.one_of(st.none(), NOTES),
    title=st.one_of(st.none(), TITLES),
)
def test_refused_edit_restores_repository(store: Repo, invalid, note, title):
    """An edit refused for a dependency cycle leaves ticket files and `git status` untouched,
    so a failed write never leaves half-written tickets or stray commits.
    """
    before = _snapshot(store.root)
    assert before[1] == ""
    kwargs = {"note": note, "title": title}
    if invalid == "self-dependency":
        kwargs["depends_on"] = ["TASK-1"]
    else:
        kwargs["depends_on"] = ["TASK-2"]
    with pytest.raises(ChittyError, match="cannot finalize task write"):
        store.edit(TaskId("TASK", 1), Edit(**kwargs))
    after = _snapshot(store.root)
    assert after[1] == ""
    assert after[0] == before[0]
