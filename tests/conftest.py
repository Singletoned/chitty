import json
import os
from dataclasses import dataclass
from pathlib import Path

import pytest
from click.testing import CliRunner, Result

from chitty.cli import cli as command
from tests.support import CONFIG, isolated_environ


@dataclass
class RepoDirs:
    tmp: Path
    root: Path
    config_home: Path


@dataclass
class CliRepo(RepoDirs):
    def run(self, *args: str, exit_code: int = 0) -> Result:
        result = CliRunner().invoke(command, list(args), catch_exceptions=False)
        assert result.exit_code == exit_code, result.output
        return result

    def json(self, *args: str):
        return json.loads(self.run(*args, "--json").stdout)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> RepoDirs:
    tmp = tmp_path.resolve()
    root = tmp / "repo"
    root.mkdir()
    (root / "chitty.toml").write_text(CONFIG)
    environ = isolated_environ(os.environ, tmp)
    for key in os.environ.keys() - environ.keys():
        monkeypatch.delenv(key)
    for key, value in environ.items():
        monkeypatch.setenv(key, value)
    return RepoDirs(tmp, root, tmp / "config")


@pytest.fixture
def cli(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> CliRepo:
    monkeypatch.setattr("chitty.cli._terminal_columns", lambda: 100)
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    monkeypatch.chdir(repo.root)
    return CliRepo(repo.tmp, repo.root, repo.config_home)
