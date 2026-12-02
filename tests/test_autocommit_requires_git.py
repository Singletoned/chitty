import shutil
import subprocess
from pathlib import Path

from click.testing import CliRunner

from chitty import git
from chitty.cli import cli
from chitty.config import CHITTY_VERSION
from tests.support import CONFIG, RepoTestCase


class TestAutocommitRequiresGit(RepoTestCase):
    def invoke(self, root, path, *args):
        return CliRunner().invoke(
            cli,
            list(args),
            env={"CHITTY_ROOT": str(root), "PATH": str(path), "CHITTY_ACTOR": "test-agent"},
        )

    def files(self, root):
        return {
            str(path.relative_to(root)): path.read_bytes()
            for path in root.rglob("*")
            if path.is_file() and ".git" not in path.relative_to(root).parts
        }

    def setUp(self):
        super().setUp()
        git_path = shutil.which("git")
        if git_path is None:
            raise AssertionError("git executable is required for this test")
        self.git_dir = Path(git_path).parent
        self.root = self.tmp / "other-writes"
        self.root.mkdir()
        (self.root / "chitty.toml").write_text(CONFIG)
        result = self.invoke(self.root, self.git_dir, "add", "Seed", "-d", "x")
        assert result.exit_code == 0, result.output
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))

    def assert_refused(self, *args):
        before = self.files(self.root)
        result = self.invoke(self.root, self.git_dir, *args)
        assert result.exit_code != 0, result.output
        assert "Traceback" not in result.output
        assert "autocommit" in result.output
        assert "git init" in result.output
        assert self.files(self.root) == before

    def test_move_refused(self):
        self.assert_refused("move", "TASK-1", "human")

    def test_fix_refused(self):
        self.assert_refused("fix")

    def test_show_succeeds(self):
        result = self.invoke(self.root, self.git_dir, "show", "TASK-1")
        assert result.exit_code == 0, result.output

    def test_list_succeeds(self):
        result = self.invoke(self.root, self.git_dir, "list")
        assert result.exit_code == 0, result.output

    def test_stale_setup_refused(self):
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace(CHITTY_VERSION, "0.0.1"))
        self.assert_refused("add", "Other", "-d", "x")

    def test_write_prerequisite_grid(self):
        git_path = shutil.which("git")
        if git_path is None:
            raise AssertionError("git executable is required for this test")
        path = Path(git_path).parent
        cases = (
            ("add", ("add", "Example", "-d", "Description")),
            ("edit", ("edit", "TASK-1", "-s", "planning")),
            ("note", ("note", "TASK-1", "x")),
        )
        for command, args in cases:
            for autocommit in (False, True):
                for has_git in (False, True):
                    for initialized in (False, True):
                        with self.subTest(
                            command=command,
                            autocommit=autocommit,
                            has_git=has_git,
                            initialized=initialized,
                        ):
                            root = self.tmp / f"{command}-{autocommit}-{has_git}-{initialized}"
                            root.mkdir()
                            (root / "chitty.toml").write_text(CONFIG)
                            baseline = self.invoke(root, path, "add", "Seed", "-d", "x")
                            assert baseline.exit_code == 0, baseline.output
                            if initialized:
                                subprocess.run([git_path, "init", "--quiet", str(root)], check=True)
                                subprocess.run(
                                    [
                                        git_path,
                                        "-C",
                                        str(root),
                                        "config",
                                        "user.email",
                                        "test@example.com",
                                    ],
                                    check=True,
                                )
                                subprocess.run(
                                    [git_path, "-C", str(root), "config", "user.name", "Test"],
                                    check=True,
                                )
                            else:
                                assert not git.is_repository(root)
                            config = root / "chitty.toml"
                            config.write_text(
                                config.read_text().replace(
                                    "autocommit = false", f"autocommit = {str(autocommit).lower()}"
                                )
                            )
                            before = self.files(root)
                            command_path = path if has_git else self.tmp / "empty-path"
                            command_path.mkdir(exist_ok=True)
                            result = self.invoke(root, command_path, *args)
                            should_succeed = (not autocommit and (not initialized or has_git)) or (
                                autocommit and initialized and has_git
                            )
                            if should_succeed:
                                assert result.exit_code == 0, result.output
                                if autocommit:
                                    subject = subprocess.run(
                                        [git_path, "-C", str(root), "log", "-1", "--format=%s"],
                                        check=True,
                                        capture_output=True,
                                        text=True,
                                    ).stdout
                                    assert subject.startswith("chitty:"), subject
                                    changed = subprocess.run(
                                        [
                                            git_path,
                                            "-C",
                                            str(root),
                                            "show",
                                            "--format=",
                                            "--name-only",
                                            "HEAD",
                                        ],
                                        check=True,
                                        capture_output=True,
                                        text=True,
                                    ).stdout.splitlines()
                                    ticket_id = "TASK-2" if command == "add" else "TASK-1"
                                    ticket = next(root.glob(f"chitty/tasks/{ticket_id}--*.md"))
                                    assert str(ticket.relative_to(root)) in changed
                            else:
                                assert result.exit_code != 0, result.output
                                assert "Traceback" not in result.output
                                if autocommit:
                                    assert "autocommit" in result.output
                                if autocommit and not has_git:
                                    assert "PATH" in result.output
                                elif autocommit:
                                    assert "git init" in result.output
                                else:
                                    assert "`git` is unavailable on PATH" in result.output
                                assert self.files(root) == before
