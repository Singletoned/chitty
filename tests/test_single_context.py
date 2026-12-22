import pytest

from chitty.config import CHITTY_VERSION
from tests.conftest import CliRepo
from tests.support import init_git, ticket_file


@pytest.fixture
def single_context(cli: CliRepo) -> CliRepo:
    (cli.root / "chitty.toml").write_text(
        f'''format = 1
chitty_version = "{CHITTY_VERSION}"
prefix = "WORK"
workflow = "runner"
autocommit = false
review = true
default_context = "backlog"

[contexts.backlog]
random_ids = true

[contexts.other]
review = false
'''
    )
    init_git(cli.root)
    return cli


def test_one_tasks_context(single_context: CliRepo):
    single_context.run("add", "-s", "todo", "x", "-d", "y")
    path = single_context.root / "chitty/tasks/WORK-1--x.md"
    assert "status: todo" in path.read_text()
    result = single_context.run("edit", "WORK-1", "-s", "done", exit_code=1)
    assert "setting status done requires -s review first" in result.output


def test_backlog_ticket_leaves_backlog(single_context: CliRepo):
    path = ticket_file(
        single_context.root, "backlog", "BACKLOG-12345678", title="y", status="backlog"
    )
    single_context.run("edit", "BACKLOG-12345678", "-s", "todo")
    assert "status: todo" in path.read_text()
