import subprocess

from chitty.errors import ChittyError
from chitty.store import Repo
from tests.test_cli import CliTestCase


class TestRunTriage(CliTestCase):
    def test_blank_triage_settings_are_rejected(self):
        config = self.root / "chitty.toml"
        original = config.read_text()
        for setting in ("error_source", "triage_model"):
            with self.subTest(setting=setting):
                config.write_text(
                    original.replace("autocommit = false", f'autocommit = false\n{setting} = "  "')
                )
                with self.assertRaisesRegex(ChittyError, setting):
                    Repo.open(self.root)

    def test_preflight_refuses_source_without_prompt_command(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                "autocommit = false", 'autocommit = true\nsetup = "true"\nerror_source = "errors"'
            )
        )
        for args in (
            ("init", "--quiet"),
            ("branch", "-M", "main"),
            ("config", "user.email", "test@example.com"),
            ("config", "user.name", "Test"),
            ("add", "--all"),
            ("commit", "--quiet", "-m", "setup"),
        ):
            subprocess.run(["git", *args], cwd=self.root, check=True)
        result = self.run_cli("run", exit_code=1)
        self.assertIn("error_source", result.stderr)
        self.assertIn("{prompt}", result.stderr)
        self.assertFalse((self.root / ".worktrees").exists())

    def test_preflight_uses_selected_agent(self):
        from chitty.run import _preflight

        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                "autocommit = false",
                'autocommit = true\nsetup = "true"\nerror_source = "errors"',
            )
            + '\n[agent_commands]\ngood = "pi -p {prompt}"\nbad = "pi {id}"\n'
        )
        subprocess.run(["git", "init", "--quiet"], cwd=self.root, check=True)
        repo = Repo.open(self.root)
        _preflight(repo, "good")
        with self.assertRaisesRegex(ChittyError, r"error_source.*\{prompt\}"):
            _preflight(repo, "bad")
