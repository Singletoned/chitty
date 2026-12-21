import tempfile
from pathlib import Path

import pytest
from click.testing import CliRunner
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.cli import cli
from chitty.config import load_repo_config
from chitty.errors import ChittyError
from tests import examples
from tests.config_strategies import valid_configs
from tests.conftest import RepoDirs

VALUES = st.sampled_from([None, True, False])


def with_value(text, pyproject, value):
    if value is None:
        return text
    line = f"push_tickets = {str(value).lower()}\n"
    if pyproject:
        pos = text.index("\n", text.index("[tool.chitty]")) + 1
        return text[:pos] + line + text[pos:]
    return line + text


@given(valid_configs(), VALUES)
def test_push_tickets_loads_by_source(repo: RepoDirs, case, value):
    text, pyproject = case
    (repo.root / "chitty.toml").unlink(missing_ok=True)
    (repo.root / "pyproject.toml").unlink(missing_ok=True)
    path = repo.root / ("pyproject.toml" if pyproject else "chitty.toml")
    path.write_text(with_value(text, pyproject, value))
    if pyproject and value is False:
        with pytest.raises(ChittyError, match="push_tickets.*chitty.toml"):
            load_repo_config(repo.root)
    else:
        assert load_repo_config(repo.root).push_tickets is (True if value is None else value)


@settings(max_examples=examples(30), deadline=None)
@given(st.one_of(st.none(), valid_configs().filter(lambda case: not case[1])), VALUES)
def test_init_no_push_tickets(repo: RepoDirs, monkeypatch, case, value):
    with tempfile.TemporaryDirectory(dir=repo.tmp) as temp:
        root = Path(temp)
        plain = root / "plain" / "example"
        flagged = root / "flagged" / "example"
        for directory in (plain, flagged):
            directory.mkdir(parents=True)
            if case is not None:
                (directory / "chitty.toml").write_text(with_value(case[0], False, value))
        runner = CliRunner()
        monkeypatch.setenv("XDG_DATA_HOME", str(root / "data-plain"))
        monkeypatch.chdir(plain)
        result = runner.invoke(cli, ["init"], catch_exceptions=False)
        assert result.exit_code == 0, result.output
        plain_config = load_repo_config(plain)
        assert plain_config.push_tickets is (True if case is None or value is None else value)
        monkeypatch.setenv("XDG_DATA_HOME", str(root / "data-flagged"))
        monkeypatch.chdir(flagged)
        result = runner.invoke(cli, ["init", "--no-push-tickets"], catch_exceptions=False)
        assert result.exit_code == 0, result.output
        assert load_repo_config(flagged) == plain_config.model_copy(update={"push_tickets": False})
        before = (flagged / "chitty.toml").read_bytes()
        result = runner.invoke(cli, ["init", "--no-push-tickets"], catch_exceptions=False)
        assert result.exit_code == 0, result.output
        assert (flagged / "chitty.toml").read_bytes() == before
        monkeypatch.chdir(repo.root)


def test_init_no_push_tickets_refuses_pyproject(cli):
    path = cli.root / "chitty.toml"
    text = path.read_text()
    path.unlink()
    (cli.root / "pyproject.toml").write_text(
        "[tool.chitty]\n" + text.replace("[contexts.", "[tool.chitty.contexts.")
    )
    before = {p.relative_to(cli.root): p.read_bytes() for p in cli.root.rglob("*") if p.is_file()}
    result = CliRunner().invoke(globals()["cli"], ["init", "--no-push-tickets"])
    assert result.exit_code != 0
    assert "push_tickets" in result.output and "chitty.toml" in result.output
    assert {
        p.relative_to(cli.root): p.read_bytes() for p in cli.root.rglob("*") if p.is_file()
    } == before
