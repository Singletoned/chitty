from tests.conftest import CliRepo
from tests.support import git
from tests.test_init_moves_old_folders import ticket


def test_check_reports_tickets_in_other_folders(cli: CliRepo):
    ticket(cli.root, "other", "OLD-1--one.md", "todo", None)
    ticket(cli.root, "more/archive", "OLD-2--two.md", "done", None)
    cli.run("show", "OLD-1", exit_code=1)
    cli.run("show", "OLD-2", exit_code=1)
    output = cli.run("check", exit_code=1).output
    assert "chitty/other" in output and "chitty/more" in output
    assert output.count("chitty init") >= 2
    cli.run("init")
    cli.run("check")
    cli.run("show", "OLD-1")
    cli.run("show", "OLD-2")


def test_check_ignores_folders_without_tickets(cli: CliRepo):
    (cli.root / "chitty/other").mkdir(parents=True)
    folder = cli.root / "chitty/more"
    folder.mkdir()
    (folder / ".DS_Store").write_text("ignored")
    cli.run("check")


def test_check_ignores_non_ticket_files_in_other_folders(cli: CliRepo):
    folder = cli.root / "chitty/other"
    folder.mkdir(parents=True)
    (folder / "notes.txt").write_text("not a ticket")
    (folder / "TASK-01--bad.md").write_text("invalid ticket filename")
    (folder / "archive").mkdir()
    (folder / "archive" / "readme.md").write_text("not a ticket")
    cli.run("check")


def test_branch_copy_in_old_folder_is_not_read(cli: CliRepo):
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace('prefix = "TASK"', 'prefix = "TASK"\nold_prefixes = ["HUMAN"]')
    )
    path = ticket(cli.root, "tasks", "HUMAN-1--one.md", "todo", None)
    git(cli.root, "init", "--quiet", "-b", "main")
    git(cli.root, "config", "user.name", "Test")
    git(cli.root, "config", "user.email", "test@example.com")
    git(cli.root, "add", ".")
    git(cli.root, "commit", "--quiet", "-m", "main")
    git(cli.root, "switch", "--quiet", "-c", "human-1")
    old = cli.root / "chitty/human"
    old.mkdir()
    path.rename(old / path.name)
    (old / path.name).write_text(
        (old / path.name).read_text().replace("\nDescription\n", "\nBranch text\n")
    )
    git(cli.root, "add", "-A")
    git(cli.root, "commit", "--quiet", "-m", "move")
    git(cli.root, "switch", "--quiet", "main")
    git(cli.root, "switch", "--quiet", "-c", "human-2")
    ticket(cli.root, "human", "HUMAN-2--two.md", "todo", None)
    git(cli.root, "add", ".")
    git(cli.root, "commit", "--quiet", "-m", "old ticket")
    git(cli.root, "switch", "--quiet", "main")
    output = cli.run("show", "HUMAN-1").output
    assert "## Description\n\nDescription" in output
    assert "Branch text" not in output
    cli.run("show", "HUMAN-2", exit_code=1)


def test_branch_with_both_copies_reads_tasks_copy(cli: CliRepo):
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace('prefix = "TASK"', 'prefix = "TASK"\nold_prefixes = ["HUMAN"]')
    )
    git(cli.root, "init", "--quiet", "-b", "main")
    git(cli.root, "config", "user.name", "Test")
    git(cli.root, "config", "user.email", "test@example.com")
    git(cli.root, "add", ".")
    git(cli.root, "commit", "--quiet", "-m", "main")
    git(cli.root, "switch", "--quiet", "-c", "human-3")
    ticket(cli.root, "tasks", "HUMAN-3--current.md", "todo", None)
    ticket(cli.root, "human", "HUMAN-3--old.md", "todo", None)
    git(cli.root, "add", ".")
    git(cli.root, "commit", "--quiet", "-m", "both copies")
    git(cli.root, "switch", "--quiet", "main")
    result = cli.run("show", "HUMAN-3")
    assert "title: current" in result.output
