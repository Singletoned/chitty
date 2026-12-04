from tests.conftest import CliRepo
from tests.support import call


def write_ticket(cli: CliRepo):
    path = cli.root / "chitty/other/OTHER-1--x.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        "---\ntitle: x\nstatus: todo\ncreated: 2026-11-11\n---\n\n## Description\n\nx\n"
    )
    return path


def test_mcp_list_and_check_cover_unconfigured_directories(cli: CliRepo):
    path = write_ticket(cli)
    assert any(task["id"] == "OTHER-1" for task in call("list"))
    path.write_text(path.read_text().replace("status: todo", "status: nope"))
    assert any("status" in problem["message"].lower() for problem in call("check"))


def test_failed_autoformat_restores_unconfigured_ticket(cli: CliRepo):
    path = write_ticket(cli)
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("[contexts.tasks]", 'autoformat = "false"\n\n[contexts.tasks]')
    )
    before = path.read_bytes()
    cli.run("edit", "OTHER-1", "-s", "doing", exit_code=1)
    assert path.read_bytes() == before
