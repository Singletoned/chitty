import pytest

from tests.conftest import CliRepo

TICKET = (
    "---\ntitle: {title}\nstatus: {status}\ncreated: 2026-11-11\n{extra}---\n"
    "\n## Description\n\nx\n"
)


class UnconfiguredDirectoriesRepo(CliRepo):
    def write_ticket(self, path: str, title: str, status: str = "todo", extra: str = "") -> None:
        file = self.root / "chitty" / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(TICKET.format(title=title, status=status, extra=extra))


@pytest.fixture
def unconfigured_directories(cli: CliRepo) -> UnconfiguredDirectoriesRepo:
    case = UnconfiguredDirectoriesRepo(cli.tmp, cli.root, cli.config_home)
    return case


def test_ignores_directory_that_exists_only_on_an_unrelated_branch(
    unconfigured_directories: UnconfiguredDirectoriesRepo,
):
    """A ticket directory that exists only on an unrelated branch is not read, so stray
    branches cannot add tickets.
    """
    import subprocess

    def git(*args):
        subprocess.run(
            ["git", *args],
            cwd=unconfigured_directories.root,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    git("init", "--quiet", "-b", "main")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "Test")
    git("add", "chitty.toml")
    git("commit", "--quiet", "-m", "setup")
    git("switch", "--quiet", "-c", "ticket")
    unconfigured_directories.write_ticket("other/OTHER-1--x.md", "x")
    git("add", "chitty/other/OTHER-1--x.md")
    git("commit", "--quiet", "-m", "ticket")
    git("switch", "--quiet", "main")

    result = unconfigured_directories.run("show", "OTHER-1", exit_code=1)
    assert "no context" in result.output


def test_show_and_list_find_tickets_in_a_directory_without_a_context(
    unconfigured_directories: UnconfiguredDirectoriesRepo,
):
    """Tickets in a `chitty/` directory with no configured context still show and list,
    so nothing there is hidden.
    """
    unconfigured_directories.write_ticket("other/OTHER-1--x.md", "x")
    unconfigured_directories.write_ticket("other/archive/OTHER-2--y.md", "y", status="done")
    assert "OTHER-1" in unconfigured_directories.run("show", "OTHER-1").stdout
    assert "OTHER-2" in unconfigured_directories.run("show", "OTHER-2").stdout
    assert "OTHER-1" in unconfigured_directories.run("list").stdout


def test_configured_directory_accepts_ticket_with_another_prefix(
    unconfigured_directories: UnconfiguredDirectoriesRepo,
):
    """A context directory may hold a ticket with another prefix, and `chitty check` accepts it."""
    unconfigured_directories.write_ticket("tasks/OTHER-1--one.md", "One")
    assert "OTHER-1" in unconfigured_directories.run("show", "OTHER-1").stdout
    unconfigured_directories.run("check")


def test_dependency_check_and_next(unconfigured_directories: UnconfiguredDirectoriesRepo):
    """A dependency on a ticket in an unconfigured directory is valid and still blocks
    `chitty next` until it is done.
    """
    unconfigured_directories.write_ticket("other/OTHER-1--one.md", "One")
    unconfigured_directories.write_ticket(
        "tasks/TASK-1--two.md", "Two", extra="depends_on:\n  - OTHER-1\n"
    )
    unconfigured_directories.run("check")
    result = unconfigured_directories.run("next", exit_code=3)
    assert "TASK-1" not in result.stdout
    assert "dependency" not in result.stderr.lower()


def test_edit_and_done_follow_top_level_review(
    unconfigured_directories: UnconfiguredDirectoriesRepo,
):
    """Tickets in an unconfigured directory follow the same review rule before `done`."""
    unconfigured_directories.write_ticket("other/OTHER-1--x.md", "x")
    path = unconfigured_directories.root / "chitty/other/OTHER-1--x.md"
    unconfigured_directories.run("edit", "OTHER-1", "-s", "doing")
    assert "status: doing" in path.read_text()
    result = unconfigured_directories.run("edit", "OTHER-1", "-s", "done", exit_code=1)
    assert "setting status done requires -s review first" in result.output
    unconfigured_directories.run("edit", "OTHER-1", "-s", "review")
    unconfigured_directories.run(
        "edit",
        "OTHER-1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    assert "status: done" in path.read_text()


def test_archive_by_id_and_all_done(unconfigured_directories: UnconfiguredDirectoriesRepo):
    """Archiving moves tickets in an unconfigured directory to its `archive/`, by ID or in bulk."""
    unconfigured_directories.write_ticket("other/OTHER-1--x.md", "x", status="done")
    unconfigured_directories.run("archive", "OTHER-1")
    assert not (unconfigured_directories.root / "chitty/other/OTHER-1--x.md").exists()
    assert (unconfigured_directories.root / "chitty/other/archive/OTHER-1--x.md").exists()
    unconfigured_directories.write_ticket("other/OTHER-2--y.md", "y", status="done")
    unconfigured_directories.run("archive")
    assert not (unconfigured_directories.root / "chitty/other/OTHER-2--y.md").exists()
    assert (unconfigured_directories.root / "chitty/other/archive/OTHER-2--y.md").exists()


def test_delete_by_id_and_all_done(unconfigured_directories: UnconfiguredDirectoriesRepo):
    """Delete-mode archiving removes tickets in an unconfigured directory, by ID or in bulk."""
    config = unconfigured_directories.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
    )
    unconfigured_directories.write_ticket("other/OTHER-1--x.md", "x", status="done")
    unconfigured_directories.run("archive", "OTHER-1")
    assert not (unconfigured_directories.root / "chitty/other/OTHER-1--x.md").exists()
    unconfigured_directories.write_ticket("other/OTHER-2--y.md", "y", status="done")
    unconfigured_directories.run("archive")
    assert not (unconfigured_directories.root / "chitty/other/OTHER-2--y.md").exists()


def test_check_reports_duplicate_ids_across_directories(
    unconfigured_directories: UnconfiguredDirectoriesRepo,
):
    """`chitty check` reports one ID used in two directories, naming both files."""
    unconfigured_directories.write_ticket("other/OTHER-1--x.md", "One")
    unconfigured_directories.write_ticket("more/OTHER-1--x.md", "One")
    result = unconfigured_directories.run("check", exit_code=1)
    assert "chitty/other/OTHER-1--x.md" in result.stdout + result.stderr
    assert "chitty/more/OTHER-1--x.md" in result.stdout + result.stderr
