import subprocess

import pytest

from tests.conftest import CliRepo


class CommitEmptyPathsRepo(CliRepo):
    def set_up(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace("autocommit = false", "autocommit = true")
            .replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
        )
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "init")

    def git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        )
        return result.stdout


@pytest.fixture
def empty_paths(cli: CliRepo) -> CommitEmptyPathsRepo:
    case = CommitEmptyPathsRepo(cli.tmp, cli.root, cli.config_home)
    case.set_up()
    return case


def test_deleting_archive_does_not_repair_unrelated_ticket(
    empty_paths: CommitEmptyPathsRepo,
):
    """Archiving by deletion commits only the archived ticket, so it never rewrites or commits
    unrelated tickets.
    """
    empty_paths.run("add", "-s", "todo", "Archived", "-d", "x")
    empty_paths.run("add", "-s", "todo", "Dependent", "-d", "x")
    archived = empty_paths.root / "chitty/tasks/TASK-1--archived.md"
    other = empty_paths.root / "chitty/tasks/TASK-2--dependent.md"
    empty_paths.run("edit", "1", "-s", "review")
    empty_paths.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    content = other.read_text().replace("created:", "depends_on: [task-1]\ncreated:")
    other.write_text(content)
    empty_paths.git("add", str(other.relative_to(empty_paths.root)))
    empty_paths.git("commit", "--quiet", "-m", "write lower-case dependency")
    original = other.read_bytes()

    empty_paths.run("archive", "1")

    assert not archived.exists()
    assert other.read_bytes() == original
    assert empty_paths.git("status", "--porcelain") == ""


def test_fix_without_paths_still_repairs_lowercase_reference(
    empty_paths: CommitEmptyPathsRepo,
):
    """`chitty fix` with no paths still checks every ticket and upper-cases a lower-case ID
    reference.
    """
    empty_paths.run("add", "-s", "todo", "First", "-d", "x")
    empty_paths.run("add", "-s", "todo", "Second", "-d", "x")
    path = empty_paths.root / "chitty/tasks/TASK-2--second.md"
    path.write_text(path.read_text().replace("created:", "depends_on: [task-1]\ncreated:"))
    empty_paths.run("fix")
    assert "TASK-1" in path.read_text()
    assert "task-1" not in path.read_text()
