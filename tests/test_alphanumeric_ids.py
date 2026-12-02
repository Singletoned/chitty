import pytest

from tests.conftest import CliRepo

TICKET = """---
title: x
status: todo
created: 2026-11-11
---

## Description

Written directly by a test.
"""


class AlphanumericIdsRepo(CliRepo):
    def set_up(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(config.read_text() + '\n[contexts.backlog]\nprefix = "BACKLOG"\n')
        directory = self.root / "chitty" / "backlog"
        directory.mkdir(parents=True)
        (directory / "BACKLOG-K3F9X2AB--x.md").write_text(TICKET)


@pytest.fixture
def backlog(cli: CliRepo) -> AlphanumericIdsRepo:
    case = AlphanumericIdsRepo(cli.tmp, cli.root, cli.config_home)
    case.set_up()
    return case


def test_show_edit_and_dependency_accept_suffix(backlog: AlphanumericIdsRepo):
    shown = backlog.json("show", "backlog-k3f9x2ab")
    assert shown["id"] == "BACKLOG-K3F9X2AB"
    backlog.run("note", "backlog-k3f9x2ab", "Looked at it.")
    backlog.run(
        "add",
        "Dependent",
        "-c",
        "tasks",
        "-d",
        "x",
        "--depends-on",
        "backlog-k3f9x2ab",
    )
    backlog.run("check")


def test_order_check_and_add_ignore_alphanumeric_for_allocation(
    backlog: AlphanumericIdsRepo,
):
    (backlog.root / "chitty" / "backlog" / "BACKLOG-12--x.md").write_text(TICKET)
    backlog.run("check")
    listed = backlog.run("list", "-c", "backlog").stdout
    assert listed.index("BACKLOG-12") < listed.index("BACKLOG-K3F9X2AB")
    backlog.run("add", "Next", "-c", "backlog", "-s", "backlog")
    backlog.run("check")


def test_show_reports_updated_invalid_id_error(backlog: AlphanumericIdsRepo):
    result = backlog.run("show", "backlog-013", exit_code=1)
    assert "expected PREFIX-N or PREFIX-SUFFIX" in result.stderr
