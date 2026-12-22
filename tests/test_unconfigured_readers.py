from tests.conftest import CliRepo


def write_ticket(cli: CliRepo):
    path = cli.root / "chitty/tasks/OTHER-1--x.md"
    path.parent.mkdir(parents=True)
    path.write_text(
        "---\ntitle: x\nstatus: todo\ncreated: 2026-11-11\n---\n\n## Description\n\nx\n"
    )
    return path


def test_failed_autoformat_restores_ticket(cli: CliRepo):
    path = write_ticket(cli)
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("[contexts.tasks]", 'autoformat = "false"\n\n[contexts.tasks]')
    )
    before = path.read_bytes()
    cli.run("edit", "OTHER-1", "-s", "doing", exit_code=1)
    assert path.read_bytes() == before
