import json

from click.testing import CliRunner
from hypothesis import given
from hypothesis import strategies as st

from chitty.cli import cli
from chitty.config import load_repo_config
from tests.conftest import RepoDirs

FIELDS = ("agent_command", "work_model", "review_model", "rebase_model")
VALUE = st.text(alphabet="abcXYZ012 -", min_size=1, max_size=12).filter(str.strip)
SETTINGS = st.fixed_dictionaries({}, optional={name: VALUE for name in FIELDS})
COMMANDS = st.dictionaries(st.sampled_from(["alpha", "beta", "gamma"]), VALUE, max_size=3)
BASE = (
    'format = 1\ndefault_context = "tasks"\nautocommit = false\n[contexts.tasks]\nprefix = "TASK"\n'
)


def render(settings, commands):
    return "".join(f"{key} = {json.dumps(value)}\n" for key, value in settings.items()) + (
        "[agent_commands]\n"
        + "".join(f"{key} = {json.dumps(value)}\n" for key, value in commands.items())
    )


@given(SETTINGS, SETTINGS, COMMANDS, COMMANDS, st.booleans())
def test_precedence(
    repo: RepoDirs, repo_settings, machine, repo_commands, machine_commands, has_file
):
    """Repository settings and agent commands override the machine config key by key, so a
    repository can pin what it needs while each machine fills in the rest.
    """
    repo_path = repo.root / "chitty.toml"
    machine_path = repo.config_home / "chitty" / "config.toml"
    repo_path.unlink(missing_ok=True)
    machine_path.unlink(missing_ok=True)
    repo_path.write_text(
        render(repo_settings, {}).split("[agent_commands]")[0] + BASE + render({}, repo_commands)
    )
    if has_file:
        machine_path.parent.mkdir(parents=True, exist_ok=True)
        machine_path.write_text(render(machine, machine_commands))
    config = load_repo_config(repo.root)
    for name in FIELDS:
        assert getattr(config, name) == repo_settings.get(
            name, machine.get(name) if has_file else None
        )
    assert config.agent_commands == {**(machine_commands if has_file else {}), **repo_commands}


def test_invalid_machine_file_fails_cli(repo: RepoDirs, subtests):
    """A bad machine config makes the CLI fail and name the file, so a broken personal setting is
    fixed rather than silently ignored.
    """
    path = repo.config_home / "chitty" / "config.toml"
    path.parent.mkdir(parents=True)
    for text in (
        'check = "x"',
        "invalid = [",
        'agent_command = " "',
        '[agent_commands]\n"" = "x"',
        '[agent_commands]\na = " "',
    ):
        with subtests.test(text=text):
            path.write_text(text)
            result = CliRunner().invoke(cli, ["list"], env={"CHITTY_ROOT": str(repo.root)})
            assert result.exit_code != 0
            assert str(path) in result.output
