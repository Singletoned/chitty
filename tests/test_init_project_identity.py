import subprocess
import tomllib
from datetime import date
from pathlib import Path

import pytest
from click.testing import CliRunner

from chitty.cli import cli as command
from chitty.config import inbox_path, register_project, validate_repo_config
from chitty.errors import ChittyError
from chitty.ids import suggest_prefix
from chitty.model import new_task
from chitty.shared_state import record_project
from tests.conftest import CliRepo
from tests.test_init_workflow import prepare_init


def invoke(answers: str):
    return CliRunner().invoke(command, ["init"], input=answers, catch_exceptions=False)


def test_init_fresh_repository(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    prepare_init(cli)
    monkeypatch.setattr("chitty.cli._interactive", lambda: True)
    other = cli.tmp / "other"
    other.mkdir()
    register_project("taken-app", other)
    result = invoke("Bad!\ntaken-app\nmy-app\nMy App\nMYAP\n")
    assert result.exit_code == 0, result.output
    assert "registered" in result.output
    assert "lowercase" in result.output
    data = tomllib.loads((cli.root / "chitty.toml").read_text())
    assert (data["project"], data["title"], data["prefix"]) == ("my-app", "My App", "MYAP")


def files_under(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file() and ".git" not in path.relative_to(root).parts
    }


def test_init_interrupted_changes_nothing(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    prepare_init(cli)
    (cli.root / "chitty.toml").write_text(
        'format = 1\nprefix = "TASK"\nproject = "my-app"\nautocommit = true\n'
    )
    (cli.root / "existing.txt").write_text("keep this content\n")
    subprocess.run(["git", "add", "."], cwd=cli.root, check=True)
    subprocess.run(
        ["git", "commit", "-m", "existing"], cwd=cli.root, check=True, capture_output=True
    )
    other = cli.tmp / "other"
    other.mkdir()
    register_project("other", other)
    registry = inbox_path("_").parent
    before_files = files_under(cli.root)
    before_registry = files_under(registry)
    before_commits = subprocess.check_output(["git", "rev-list", "--all"], cwd=cli.root)
    monkeypatch.setattr("chitty.cli._interactive", lambda: True)
    result = invoke("my-app\n")
    assert result.exit_code != 0
    assert files_under(cli.root) == before_files
    assert files_under(registry) == before_registry
    assert subprocess.check_output(["git", "rev-list", "--all"], cwd=cli.root) == before_commits


@pytest.mark.parametrize("existing", [False, True])
def test_init_without_terminal_does_not_prompt(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch, existing: bool
):
    prepare_init(cli)
    if existing:
        (cli.root / "chitty.toml").write_text(
            'format = 1\nprefix = "CIRC"\nold_prefixes = ["OLD"]\n'
            'project = "my-app"\nautocommit = false\n'
        )
    monkeypatch.setattr("chitty.cli._interactive", lambda: False)
    result = invoke("")
    assert result.exit_code == 0, result.output
    assert (
        "run chitty init in a terminal to set the project title and ticket prefix" in result.output
    )
    data = tomllib.loads((cli.root / "chitty.toml").read_text())
    assert data["prefix"] == ("CIRC" if existing else "TASK")
    assert data.get("old_prefixes", []) == (["OLD"] if existing else [])
    assert "title" not in data


def test_init_prompts_for_identity(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    prepare_init(cli)
    (cli.root / "chitty.toml").write_text(
        'format = 1\nprefix = "TASK"\nold_prefixes = ["OLD"]\n'
        'project = "circuitry-lol"\nautocommit = true\n'
    )
    for directory in ("circuitry", "notes"):
        (cli.tmp / directory).mkdir()
    (cli.tmp / "README.md").write_text("not a directory")
    monkeypatch.setenv("XDG_DATA_HOME", str(cli.root / ".data"))
    record_project("other", "PLTH")
    record_project("another", "TASK")
    tasks = cli.root / "chitty" / "tasks"
    tasks.mkdir(parents=True)
    (tasks / "TASK-1--example.md").write_text(
        new_task("Example", date(2026, 1, 1), "Example", (), {}).render()
    )
    subprocess.run(["git", "add", "chitty.toml", "chitty"], cwd=cli.root, check=True)
    subprocess.run(["git", "commit", "-m", "config"], cwd=cli.root, check=True, capture_output=True)
    monkeypatch.setattr("chitty.cli._interactive", lambda: True)
    calls = []

    def chooser(title, taken, group):
        calls.append((title, taken, group))
        return suggest_prefix(title, taken, group)

    monkeypatch.setattr("chitty.cli.ids.suggest_prefix", chooser)
    result = invoke("\n\n\n")
    assert result.exit_code == 0, result.output
    data = tomllib.loads((cli.root / "chitty.toml").read_text())
    taken = frozenset({"PLTH", "TASK", "OLD", "REQ"})
    group = frozenset({"circuitry", "notes"})
    assert calls == [("Circuitry Lol", taken, group)]
    assert data["title"] == "Circuitry Lol"
    assert data["prefix"] == suggest_prefix("Circuitry Lol", taken, group)
    assert data["old_prefixes"] == ["OLD", "TASK"]
    committed = tomllib.loads(
        subprocess.check_output(["git", "show", "HEAD:chitty.toml"], cwd=cli.root, text=True)
    )
    assert committed["title"] == data["title"]
    assert committed["prefix"] == data["prefix"]
    assert committed["old_prefixes"] == data["old_prefixes"]
    assert "Example" in cli.run("show", "TASK-1").output
    assert "Project slug" not in invoke("").output


def test_init_refuses_bad_answers(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    prepare_init(cli)
    (cli.root / "chitty.toml").write_text(
        'format = 1\nprefix = "TASK"\nold_prefixes = ["OLD"]\n'
        'project = "my-app"\nautocommit = false\n'
    )
    monkeypatch.setattr("chitty.cli._interactive", lambda: True)
    record_project("other", "PLTH")
    result = invoke("other\nmy-app\n   \nMy App\nPLTH\nOLD\nbad1\nCIRC\n")
    assert result.exit_code == 0, result.output
    assert "renaming a project is not supported" in result.output
    assert "not be blank" in result.output
    assert result.output.count("already taken") == 2
    assert "upper-case" in result.output
    data = tomllib.loads((cli.root / "chitty.toml").read_text())
    assert data["prefix"] == "CIRC"


def test_current_prefix_remains_available(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    prepare_init(cli)
    (cli.root / "chitty.toml").write_text(
        'format = 1\nprefix = "CIRC"\nproject = "my-app"\nautocommit = false\n'
    )
    monkeypatch.setattr("chitty.cli._interactive", lambda: True)
    result = invoke("\n\n\n")
    assert result.exit_code == 0, result.output
    data = tomllib.loads((cli.root / "chitty.toml").read_text())
    assert data["prefix"] == "CIRC"
    assert data["old_prefixes"] == []


def test_no_suggested_prefix(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    prepare_init(cli)
    monkeypatch.setattr("chitty.cli._interactive", lambda: True)

    def no_suggestion(*args):
        raise ChittyError("no prefix available")

    monkeypatch.setattr("chitty.cli.ids.suggest_prefix", no_suggestion)
    result = invoke("my-app\nMy App\nMYAP\n")
    assert result.exit_code == 0, result.output
    assert "Ticket prefix: " in result.output


def test_blank_config_title_is_invalid(cli: CliRepo):
    with pytest.raises(ChittyError, match="must not be blank"):
        validate_repo_config(
            'format = 1\nprefix = "TASK"\nautocommit = false\ntitle = " "\n',
            cli.root / "chitty.toml",
        )
