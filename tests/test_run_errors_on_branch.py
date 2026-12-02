"""Runner failures are recorded on their ticket branch, not on main."""

import re
import stat

from tests.test_run_claims_on_branch import TestRunClaimsOnBranch


class TestRunErrorsOnBranch(TestRunClaimsOnBranch):
    def make_doing_branch(self) -> None:
        self.run_cli("edit", "TASK-1", "-s", "doing")
        self.git("branch", "task-1", "main")

    def set_setup_failure_on_main(self) -> str:
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace('setup = "true"', 'setup = "false"'))
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "fail setup")
        return self.git("rev-parse", "main").strip()

    def test_work_setup_failure_is_only_recorded_on_branch(self):
        self.make_doing_branch()
        before = self.set_setup_failure_on_main()

        self.run_cli("run", "--ticket", "TASK-1")

        assert self.git("rev-parse", "main").strip() == before
        tip = self.assert_branch_error("setup", "setup exited with status 1")
        assert tip.count("setup exited with status 1") == 1
        assert "Error output:" not in tip
        self.assert_main_error_visible()
        assert "status: doing" in self.main_ticket()

    def test_missing_setup_command_is_recorded_on_branch(self):
        self.make_doing_branch()
        config = self.root / "chitty.toml"
        config.write_text(
            re.sub(
                r"^setup = .*$",
                'setup = "no-such-chitty-setup-command"',
                config.read_text(),
                flags=re.MULTILINE,
            )
        )
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure missing setup")

        self.run_cli("run", "--ticket", "TASK-1")

        self.assert_branch_error("setup", "setup command not found: no-such-chitty-setup-command")

    def test_agent_failure_keeps_error_and_message_on_branch(self):
        self.make_doing_branch()
        fake = self.root / "bin" / "fake"
        fake.write_text(
            "#!/bin/sh\necho AGENT_LINE_1\necho AGENT_LINE_2\n"
            "echo work > work.txt\ngit add work.txt\ngit commit --quiet -m work\nexit 7\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        before = self.git("rev-parse", "main").strip()

        result = self.run_cli("run", "--ticket", "TASK-1")

        assert self.git("rev-parse", "main").strip() == before
        tip = self.assert_branch_error("agent", "agent exited with status 7")
        for text in (
            "Runner error (agent): agent exited with status 7:",
            "AGENT_LINE_1",
            "AGENT_LINE_2",
        ):
            with self.subTest(text=text):
                assert tip.count(text) == 1
        assert tip.index("Error output:") < tip.index("AGENT_LINE_1")
        self.assert_main_error_visible()
        assert "status: doing" in self.main_ticket()
        assert "doing → error" in result.stdout

    def failing_fake(self):
        fake = self.root / "bin" / "fake"
        fake.write_text(
            "#!/bin/sh\necho scratch > scratch.txt\necho 'Error: Model \"x\" not found'\nexit 7\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)

    def test_agent_start_failure_on_todo_stops_and_leaves_todo(self):
        before = self.git("rev-parse", "main").strip()
        self.failing_fake()
        result = self.run_cli("run", "--ticket", "TASK-1", exit_code=1)
        assert (
            "agent failed before committing anything; TASK-1 left at todo: "
            "agent exited with status 7:" in result.stderr
        )
        assert 'Error: Model "x" not found' in result.stderr
        tip = self.git("show", "task-1:chitty/tasks/TASK-1--claim-me.md")
        assert "status: todo" in tip
        assert "Runner error" not in tip
        assert self.git("rev-parse", "main").strip() == before
        assert self.json("show", "TASK-1")["status"] == "todo"
        assert (self.root / ".worktrees/task-1/scratch.txt").exists()
        assert self.git("rev-list", "--count", "main..task-1").strip() == "2"

    def test_agent_start_failure_on_doing_leaves_doing(self):
        self.make_doing_branch()
        before = self.git("rev-parse", "task-1").strip()
        self.failing_fake()
        self.run_cli("run", "--ticket", "TASK-1", exit_code=1)
        assert self.git("rev-parse", "task-1").strip() == before
        tip = self.git("show", "task-1:chitty/tasks/TASK-1--claim-me.md")
        assert "status: doing" in tip
        assert "Runner error" not in tip

    def test_repair_start_failure_stops_and_leaves_error(self):
        self.test_agent_failure_keeps_error_and_message_on_branch()
        self.failing_fake()
        before = self.git("rev-parse", "task-1").strip()
        result = self.run_cli("run", "--errors", exit_code=1)
        assert "agent failed before committing anything; TASK-1 left at error:" in result.stderr
        assert self.git("rev-parse", "task-1").strip() == before

    def assert_branch_error(self, phase: str, message: str) -> str:
        """The newest commit on `task-1` is the one that records the error."""
        path = "chitty/tasks/TASK-1--claim-me.md"
        tip = self.git("show", f"task-1:{path}")
        assert "status: error" in tip
        assert f"Runner error ({phase})" in tip
        assert message in tip
        parent = self.git("show", f"task-1~1:{path}")
        assert "status: error" not in parent
        assert f"Runner error ({phase})" not in parent
        return tip

    def main_ticket(self) -> str:
        return self.git("show", "main:chitty/tasks/TASK-1--claim-me.md")

    def assert_main_error_visible(self) -> None:
        from chitty.store import Repo, next_action

        assert self.json("show", "TASK-1")["status"] == "error"
        assert str(next_action(Repo.open(self.root), modes=("errors",)).id) == "TASK-1"
