import importlib.util
import os
import string
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.model import STATUSES, parse

SCRIPT = Path(__file__).parents[1] / "scripts" / "release_version.py"
_spec = importlib.util.spec_from_file_location("release_version", SCRIPT)
assert _spec is not None and _spec.loader is not None
_release_version = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_release_version)


def parsed_ticket(status: str, labels: list[str], title: str):
    labels_line = f"labels: [{', '.join(labels)}]\n" if labels else ""
    return parse(
        "---\n"
        f"title: {title!r}\n"
        f"status: {status}\n"
        f"{labels_line}"
        "created: 2026-01-01\n"
        "---\n\n"
        "## Description\n\nExample.\n"
    )


@st.composite
def ticket_pairs(draw):
    status = draw(st.sampled_from(STATUSES))
    labels = draw(
        st.sets(
            st.sampled_from(
                [
                    "blocks-release",
                    "needs-minor",
                    "other",
                    "blocks-release-later",
                    "needs-minor-old",
                ]
            )
        )
    )
    title = draw(
        st.text(alphabet=string.ascii_letters + " ", min_size=1).filter(
            lambda value: any(char in string.ascii_letters for char in value)
        )
    )
    directory = draw(
        st.sampled_from(
            [
                "chitty/tasks",
                "chitty/human",
                "chitty/backlog",
                "chitty/tasks/archive",
            ]
        )
    )
    if directory.endswith("backlog"):
        identifier = f"BACKLOG-{draw(st.integers(min_value=1, max_value=99999999)):08d}"
    elif directory.endswith("human"):
        identifier = f"HUMAN-{draw(st.integers(min_value=1, max_value=999999))}"
    else:
        identifier = f"TASK-{draw(st.integers(min_value=1, max_value=999999))}"
    slug = draw(st.sampled_from(["example", "archive-notes"]))
    path = Path(directory) / f"{identifier}--{slug}.md"
    return path, parsed_ticket(status, sorted(labels), title)


class ReleaseRepo:
    def __init__(self, tmp_path: Path):
        self.root = tmp_path
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.write_version("0.1.9")
        self.commit("initial")
        self.git("tag", "v0.1.9")

    def git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=self.root, check=True, capture_output=True, text=True
        )
        return result.stdout

    def write(self, relative: str, content: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def write_version(self, version: str) -> None:
        self.write("src/chitty/__init__.py", f'__version__ = "{version}"\n')

    def commit(self, message: str) -> None:
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", message)

    def ticket(self, path: str, labels: str = "", status: str = "done") -> None:
        labels_line = f"labels: [{labels}]\n" if labels else ""
        self.write(
            path,
            "---\n"
            "title: Example\n"
            f"status: {status}\n"
            f"{labels_line}"
            "created: 2026-01-01\n"
            "---\n\n"
            "## Description\n\nExample.\n",
        )

    def run_script(self) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(Path(__file__).parents[1] / "src")
        return subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=self.root,
            check=False,
            capture_output=True,
            text=True,
            env=environment,
        )


@pytest.fixture
def release_repo(tmp_path: Path) -> ReleaseRepo:
    return ReleaseRepo(tmp_path)


@given(st.lists(ticket_pairs(), max_size=20))
def test_ticket_selectors_match_labels_status_and_archive_parts(tickets):
    """`release_blockers` picks open, unarchived `blocks-release` tickets and `minor_tickets` picks
    done `needs-minor` ones, and near-miss labels count as neither.
    """
    blockers = [
        pair
        for pair in tickets
        if "blocks-release" in pair[1].frontmatter.labels
        and pair[1].frontmatter.status not in {"done", "dropped"}
        and "archive" not in pair[0].parts
    ]
    minors = [
        pair
        for pair in tickets
        if "needs-minor" in pair[1].frontmatter.labels and pair[1].frontmatter.status == "done"
    ]
    assert _release_version.release_blockers(tickets) == blockers
    assert _release_version.minor_tickets(tickets) == minors


def test_patch_bump_without_label(release_repo: ReleaseRepo):
    """With no `needs-minor` ticket changed since the last tag, the release is a patch bump."""
    release_repo.ticket("chitty/tasks/TASK-1--example.md")
    release_repo.commit("ticket")
    result = release_repo.run_script()
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "0.1.10"
    assert result.stderr == ""


def test_minor_bump_for_active_or_archived_labelled_ticket(release_repo: ReleaseRepo):
    """A done `needs-minor` ticket changed since the tag forces a minor bump even once archived, and
    is named so the release says why.
    """
    release_repo.ticket("chitty/tasks/TASK-1--active.md", "needs-minor")
    release_repo.ticket("chitty/tasks/archive/TASK-2--archived.md", "needs-minor")
    release_repo.commit("labelled tickets")
    result = release_repo.run_script()
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "0.2.0"
    assert "TASK-1" in result.stderr
    assert "TASK-2" in result.stderr


def test_label_before_tag_is_ignored(release_repo: ReleaseRepo):
    """A `needs-minor` ticket already released under an earlier tag does not bump the minor version
    again.
    """
    release_repo.ticket("chitty/tasks/TASK-1--example.md", "needs-minor")
    release_repo.commit("old ticket")
    release_repo.git("tag", "v0.1.10")
    release_repo.write("README.md", "changed\n")
    release_repo.commit("unrelated change")
    result = release_repo.run_script()
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "0.1.11"
    assert result.stderr == ""


def test_open_task_blocker_fails_even_when_unchanged_since_tag(release_repo: ReleaseRepo):
    """An open `blocks-release` task stops the release even if untouched since the last tag, and is
    named so someone can finish it.
    """
    release_repo.ticket("chitty/tasks/TASK-1--example.md", "blocks-release", "todo")
    release_repo.commit("blocker")
    release_repo.git("tag", "v0.1.10")
    release_repo.write("README.md", "changed\n")
    release_repo.commit("unrelated change")
    result = release_repo.run_script()
    assert result.returncode != 0
    assert result.stdout == ""
    assert "TASK-1: Example" in result.stderr


def test_human_blocker_fails_even_when_unchanged_since_tag(release_repo: ReleaseRepo):
    """An open `blocks-release` human ticket also stops the release, so human-only work can hold a
    release.
    """
    release_repo.ticket("chitty/human/HUMAN-12--example.md", "blocks-release", "doing")
    release_repo.commit("blocker")
    release_repo.git("tag", "v0.1.10")
    release_repo.write("README.md", "changed\n")
    release_repo.commit("unrelated change")
    result = release_repo.run_script()
    assert result.returncode != 0
    assert result.stdout == ""
    assert "HUMAN-12: Example" in result.stderr


def test_done_blocker_at_tag_does_not_block_release(release_repo: ReleaseRepo):
    """A finished `blocks-release` ticket no longer blocks, so a done blocker never holds releases
    forever.
    """
    release_repo.ticket("chitty/tasks/TASK-1--example.md", "blocks-release")
    release_repo.commit("done blocker")
    release_repo.git("tag", "v0.1.10")
    release_repo.write("README.md", "changed\n")
    release_repo.commit("unrelated change")
    result = release_repo.run_script()
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "0.1.11"
    assert result.stderr == ""


def test_malformed_ticket_filename_fails(release_repo: ReleaseRepo):
    """A ticket file with no valid ID fails the release loudly instead of being silently skipped as
    a possible blocker.
    """
    release_repo.ticket("chitty/tasks/not-a-ticket.md")
    release_repo.commit("malformed ticket filename")
    result = release_repo.run_script()
    assert result.returncode != 0
    assert result.stdout == ""
    assert "invalid task ID" in result.stderr


def test_todo_needs_minor_does_not_bump_minor(release_repo: ReleaseRepo):
    """A `needs-minor` ticket that is not yet done does not bump the minor version, since its change
    has not shipped.
    """
    release_repo.ticket("chitty/tasks/TASK-1--example.md", "needs-minor", "todo")
    release_repo.commit("ticket")
    result = release_repo.run_script()
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "0.1.10"
    assert result.stderr == ""


def test_current_version_ahead_of_tag_is_bump_base(release_repo: ReleaseRepo):
    """The bump starts from `__version__` when it is ahead of the newest tag, so a release never
    goes backwards.
    """
    release_repo.write_version("0.1.20")
    release_repo.commit("version ahead")
    result = release_repo.run_script()
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "0.1.21"


def test_missing_tag_fails(release_repo: ReleaseRepo):
    """With no `v*` tag, the script fails instead of guessing which changes are new."""
    release_repo.git("tag", "--delete", "v0.1.9")
    result = release_repo.run_script()
    assert result.returncode != 0
    assert "no v* tags" in result.stderr
