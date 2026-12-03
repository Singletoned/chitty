import json
from unittest.mock import patch

import pytest

from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.store import Repo
from tests import support
from tests.conftest import CliRepo


def git(cli: CliRepo, *args: str) -> str:
    return support.git(cli.root, *args)


def init_git(cli: CliRepo) -> None:
    support.init_git(cli.root)


def commit(cli: CliRepo) -> None:
    support.commit_all(cli.root)


def ticket(cli: CliRepo, context: str, task_id: str, parent: str = ""):
    path = cli.root / "chitty" / context / f"{task_id}--example.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "---\ntitle: example\nstatus: todo\ncreated: 2026-01-01\n"
        f"{f'parent: {parent}\n' if parent else ''}---\n"
        "\n## Description\n\nFixture.\n"
    )
    return path


def fixture(cli: CliRepo, conflict: bool) -> str:
    init_git(cli)
    unreadable = ticket(cli, "tasks", "TASK-1")
    selected = ticket(cli, "tasks", "TASK-2")
    ticket(cli, "tasks", "TASK-10", "TASK-2")
    ticket(cli, "tasks", "TASK-3", "task-2")
    ticket(cli, "human", "HUMAN-1", "TASK-2")
    commit(cli)
    git(cli, "switch", "-c", "task-2")
    selected.write_text(selected.read_text().replace("title: example", "title: branch parent"))
    commit(cli)
    git(cli, "switch", "main")
    git(cli, "switch", "-c", "task-1")
    unreadable.write_text(
        unreadable.read_text().replace("title: example", "title: branch")
        if conflict
        else "not frontmatter\n"
    )
    commit(cli)
    git(cli, "switch", "main")
    if conflict:
        unreadable.write_text(unreadable.read_text().replace("title: example", "title: main"))
        commit(cli)
        git(cli, "update-ref", "refs/remotes/origin/task-1", git(cli, "rev-parse", "task-1"))
        git(cli, "branch", "-D", "task-1")
    selected.write_text("not frontmatter\n")
    ticket(cli, "unconfigured", "MISC-1").write_text("not frontmatter\n")
    repo = Repo.open(cli.root)
    assert repo.find(TaskId.parse("TASK-2")).branch == "task-2"
    match = "changed on both" if conflict else "task-1:chitty/tasks/TASK-1--example.md:"
    with pytest.raises(ChittyError) as failure:
        repo.find(TaskId.parse("TASK-1"))
    assert match in str(failure.value)
    return str(failure.value)


def check_show(cli: CliRepo, subtests: pytest.Subtests, conflict: bool):
    error = fixture(cli, conflict)
    original_parse = Repo._parse_source_copy
    original_resolve = Repo._source_files

    def parse(repo, task_id, ref, copies):
        assert str(task_id) != "MISC-1"
        return original_parse(repo, task_id, ref, copies)

    def resolve(repo, task_id):
        assert str(task_id) == "TASK-2"
        return original_resolve(repo, task_id)

    with patch.object(Repo, "_parse_source_copy", parse):
        plain = cli.run("show", "TASK-2")
    assert "title: branch parent" in plain.stdout.splitlines()
    assert "children:" not in plain.stdout
    assert "MISC-1" not in plain.stderr
    assert "TASK-2" not in plain.stderr

    with patch.object(Repo, "_source_files", resolve):
        output = cli.run("show", "TASK-2", "--json")
    data = json.loads(output.stdout)
    assert data["title"] == "branch parent"
    assert "children" not in data
    assert output.stderr == ""

    for flags in ((), ("--json",)):
        with subtests.test(flags=flags):
            if conflict:
                shown = cli.run("show", "TASK-1", *flags)
                assert "changed on both" in shown.stdout
            else:
                failed = cli.run("show", "TASK-1", *flags, exit_code=1)
                assert error in failed.stderr
                assert "incomplete" not in failed.stderr


def test_changed_on_both_candidate(cli: CliRepo, subtests: pytest.Subtests):
    """`show` reads one ticket from its branch without parsing others, and shows a changed-on-both
    ticket as a conflict rather than failing.
    """
    check_show(cli, subtests, conflict=True)


def test_malformed_candidate(cli: CliRepo, subtests: pytest.Subtests):
    """`show` of a ticket whose branch copy is malformed fails with the parse error, while other
    tickets still show.
    """
    check_show(cli, subtests, conflict=False)
