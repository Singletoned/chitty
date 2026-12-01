import subprocess
import tempfile
import unittest
from pathlib import Path

from hypothesis import given, settings

from tests import examples
from tests.test_git_saved_work import IGNORED_POOL, TRACKED_POOL, UNTRACKED_POOL, scenario

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/tree_hash.sh"


class TestTreeHash(unittest.TestCase):
    def make_repo(self, root, count):
        def git(*args):
            return subprocess.run(
                ["git", *args], cwd=root, check=True, capture_output=True, text=True
            ).stdout

        git("init", "-b", "main")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.com")
        (root / ".gitignore").write_text("*.log\n")
        for name in TRACKED_POOL[:count]:
            (root / name).write_text("original")
        git("add", "-A")
        git("commit", "-m", "initial")
        return git

    def tree_hash(self, root):
        return subprocess.run(
            ["sh", str(SCRIPT)], cwd=root, check=True, capture_output=True, text=True
        ).stdout

    @settings(max_examples=examples(25), deadline=None)
    @given(scenario())
    def test_matches_staging_everything(self, case):
        changes, untracked, ignored, contents, _ = case
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            git = self.make_repo(root, len(changes))
            for name, change, content in zip(TRACKED_POOL, changes, contents):
                path = root / name
                if change == "delete":
                    path.unlink()
                elif change != "keep":
                    path.write_text("edited:" + content)
                    if change in ("staged", "restaged"):
                        git("add", name)
                    if change == "restaged":
                        path.write_text("again:" + content)
            names = UNTRACKED_POOL[:untracked] + IGNORED_POOL[:ignored]
            for name, content in zip(names, contents[len(changes) :]):
                (root / name).write_text(content)
            status = git("status", "--porcelain")
            actual = self.tree_hash(root)
            self.assertEqual(git("status", "--porcelain"), status)
            git("add", "-A")
            self.assertEqual(actual, git("write-tree"))

    def test_clean_tree_is_head_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            git = self.make_repo(root, 1)
            self.assertEqual(self.tree_hash(root), git("rev-parse", "HEAD^{tree}"))
