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
    assert "no task OTHER-1 in" in result.output


def test_configured_directory_accepts_ticket_with_another_prefix(
    unconfigured_directories: UnconfiguredDirectoriesRepo,
):
    """A context directory may hold a ticket with another prefix, and `chitty check` accepts it."""
    unconfigured_directories.write_ticket("tasks/OTHER-1--one.md", "One")
    assert "OTHER-1" in unconfigured_directories.run("show", "OTHER-1").stdout
    unconfigured_directories.run("check")
