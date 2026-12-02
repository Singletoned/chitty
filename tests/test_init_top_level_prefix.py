import os
import subprocess
import tomllib

from click.testing import CliRunner

from chitty.cli import cli
from tests.support import RepoTestCase


class TestInitWritesPrefix(RepoTestCase):
    def test_empty_git_repository(self):
        (self.root / "chitty.toml").unlink()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        previous = os.getcwd()
        self.addCleanup(os.chdir, previous)
        os.chdir(self.root)
        result = CliRunner().invoke(cli, ["init"])
        assert result.exit_code == 0, result.output
        config = tomllib.loads((self.root / "chitty.toml").read_text())
        assert config["prefix"] == "TASK"
        assert "default_context" not in config
        assert "contexts" not in config
        assert (self.root / "chitty/tasks").is_dir()
        assert not (self.root / "chitty/human").exists()
        assert not (self.root / "chitty/backlog").exists()
