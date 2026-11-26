import itertools
import os
import shutil
import subprocess

from click.testing import CliRunner

from chitty.cli import cli
from chitty.config import CHITTY_VERSION
from chitty.model import ChittyError
from chitty.store import Repo
from tests.support import RepoTestCase

SETUP_FILES = ("chitty.toml", "pyproject.toml", "AGENTS.md", ".gitignore")
EDIT = "\n# local edit\n"


class SetupUpgradeDirtyTest(RepoTestCase):
    def setUp(self):
        super().setUp()
        os.environ["CHITTY_ACTOR"] = "test-agent"
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout

    def run_cli(self, *args):
        result = CliRunner().invoke(cli, args, catch_exceptions=False)
        self.assertEqual(result.exit_code, 0, result.output)
        return result

    def setup_repo(self, tracked_pyproject):
        (self.root / "chitty.toml").unlink()
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        if tracked_pyproject:
            (self.root / "pyproject.toml").write_text('[project]\nname = "x"\n')
            self.git("add", "pyproject.toml")
            self.git("commit", "-qm", "project")
        else:
            self.git("commit", "--allow-empty", "-qm", "initial")
        self.run_cli("init", "--autocommit")
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "0.0.0"'
            )
        )
        self.git("add", "chitty.toml")
        self.git("commit", "-qm", "stale setup")

    def count(self):
        return int(self.git("rev-list", "--count", "HEAD"))

    def warning(self, names):
        return (
            "warning: repository setup files have uncommitted changes: "
            + ", ".join(names)
            + "; skipping repository setup upgrade until they are committed or stashed"
        )

    def test_nonempty_subsets(self):
        for size in range(1, len(SETUP_FILES) + 1):
            for names in itertools.combinations(SETUP_FILES, size):
                with self.subTest(names=names):
                    # Each subset has a fresh repository, including its Git history.
                    if (self.root / ".git").exists():
                        os.chdir(self.tmp)
                        shutil.rmtree(self.root)
                        self.root.mkdir()
                        os.chdir(self.root)
                        (self.root / "chitty.toml").touch()
                    self.setup_repo(True)
                    for name in names:
                        path = self.root / name
                        path.write_text(path.read_text() + EDIT)
                    before = self.count()
                    result = self.run_cli("add", "T", "-d", "x")
                    self.assertIn(self.warning(names), result.stderr)
                    self.assertEqual(self.count() - before, 1)
                    self.assertEqual(
                        set(self.git("status", "--porcelain").splitlines()),
                        {f" M {name}" for name in names},
                    )
                    for name in names:
                        self.assertTrue((self.root / name).read_text().endswith(EDIT))

    def test_untracked_pyproject(self):
        self.setup_repo(False)
        (self.root / "pyproject.toml").write_text('[project]\nname = "x"\n')
        before = self.count()
        result = self.run_cli("add", "T", "-d", "x")
        self.assertIn(self.warning(("pyproject.toml",)), result.stderr)
        self.assertEqual(self.count() - before, 1)
        self.assertEqual(self.git("status", "--porcelain"), "?? pyproject.toml\n")

    def test_clean_setup_upgrades(self):
        self.setup_repo(True)
        before = self.count()
        self.run_cli("add", "T", "-d", "x")
        self.assertEqual(self.count() - before, 2)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_unrelated_dirty_file_does_not_block_upgrade(self):
        self.setup_repo(True)
        notes = self.root / "NOTES.md"
        notes.write_text("original\n")
        self.git("add", "NOTES.md")
        self.git("commit", "-qm", "notes")
        notes.write_text("changed\n")
        before = self.count()
        self.run_cli("add", "T", "-d", "x")
        self.assertEqual(self.count() - before, 2)
        self.assertNotIn("NOTES.md", self.git("show", "--format=", "--name-only", "HEAD^"))
        self.assertEqual(self.git("status", "--porcelain"), " M NOTES.md\n")

    def test_refresh_setup_refuses_dirty_agents(self):
        self.setup_repo(True)
        agents = self.root / "AGENTS.md"
        agents.write_text(agents.read_text() + EDIT)
        with self.assertRaises(ChittyError) as raised:
            Repo.open(self.root).refresh_setup()
        self.assertEqual(
            str(raised.exception),
            "repository setup files have uncommitted changes; "
            "commit or stash these first: AGENTS.md",
        )
