import subprocess
import tomllib

import pytest
from click.testing import CliRunner

from chitty.cli import cli
from tests.conftest import RepoDirs


def test_empty_git_repository(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    """`chitty init` in an empty Git repo writes a single-context config and only
    the `tasks` folder, so a new project starts with the simplest setup.
    """
    (repo.root / "chitty.toml").unlink()
    subprocess.run(["git", "init", "-q", str(repo.root)], check=True)
    monkeypatch.chdir(repo.root)
    result = CliRunner().invoke(cli, ["init"])
    assert result.exit_code == 0, result.output
    config = tomllib.loads((repo.root / "chitty.toml").read_text())
    assert config["prefix"] == "TASK"
    assert "default_context" not in config
    assert "contexts" not in config
    assert (repo.root / "chitty/tasks").is_dir()
    assert not (repo.root / "chitty/human").exists()
    assert not (repo.root / "chitty/backlog").exists()
