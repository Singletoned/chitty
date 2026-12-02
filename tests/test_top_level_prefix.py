from chitty.config import CHITTY_VERSION
from tests.test_cli import CliTestCase


class TestTopLevelPrefixAdd(CliTestCase):
    def test_add_with_minimal_config(self):
        import subprocess

        subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=self.root, check=True)
        (self.root / "chitty.toml").write_text(
            f'format = 1\nchitty_version = "{CHITTY_VERSION}"\n'
            'prefix = "WORK"\nautocommit = false\n'
        )
        self.run_cli("add", "x", "-d", "y")
        self.assertTrue((self.root / "chitty/tasks/WORK-1--x.md").is_file())
