import re
import sys
import tomllib

from chitty.ids import TaskId
from chitty.store import Edit, Repo
from tests.test_review_merge import ReviewMergeTestCase


class TestReviewCheck(ReviewMergeTestCase):
    def configure_check(self, command):
        config = self.root / "chitty.toml"
        config.write_text(
            re.sub(r"^check = .*$", f'check = "{command}"', config.read_text(), flags=re.MULTILINE)
        )
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure check")

    def prepare(self, command):
        self.configure_check(command)
        self.git("switch", "--quiet", "-c", "task-1")
        self.run_cli("edit", "1", "-s", "doing")
        self.git("commit", "--allow-empty", "--quiet", "-m", "work")

    def test_runner_main_skips_check(self):
        marker = self.tmp / "marker"
        self.configure_check(
            self.script(
                f"from pathlib import Path\nPath({str(marker)!r}).write_text('x')\n"
                "raise SystemExit(3)\n"
            )
        )
        self.run_cli("edit", "1", "-s", "doing")
        result = self.run_cli("edit", "1", "-s", "review")
        assert (
            "status: review" in next((self.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
        )
        assert not marker.exists()
        assert "skipped check: HEAD is already on main" in result.stderr
        assert "running check" not in result.stderr
        assert "check finished in" not in result.stderr

    def test_merge_only_runs_check(self):
        self.configure_check(self.script("raise SystemExit(3)\n"))
        self.git("switch", "--quiet", "-c", "side")
        (self.root / "side.txt").write_text("side")
        self.git("add", "side.txt")
        self.git("commit", "--quiet", "-m", "side")
        self.git("switch", "--quiet", "main")
        self.run_cli("edit", "1", "-s", "doing")
        self.git("branch", "task-1")
        self.git("switch", "--quiet", "task-1")
        self.git("merge", "--quiet", "--no-ff", "side", "-m", "merge side")
        result = self.run_cli("edit", "1", "-s", "review", exit_code=1)
        assert "check failed with status 3" in result.output

    def test_tickets_workflow_runs_check(self):
        config = self.root / "chitty.toml"
        text = config.read_text().replace('workflow = "runner"', 'workflow = "tickets"')
        config.write_text(text.replace('prefix = "TASK"', 'prefix = "TASK"\nreview = true'))
        self.configure_check(self.script("raise SystemExit(3)\n"))
        self.run_cli("edit", "1", "-s", "doing")
        result = self.run_cli("edit", "1", "-s", "review", exit_code=1)
        assert "check failed with status 3" in result.output

    def script(self, body):
        script = self.tmp / "check.py"
        script.write_text(body)
        return f"{sys.executable} {script}"

    def assert_doing(self):
        assert (
            "status: doing" in next((self.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
        )

    def test_check_progress_passes(self):
        command = self.script("")
        self.prepare(command)
        result = self.run_cli("edit", "1", "-s", "review")
        start = result.stderr.index("running check")
        command_pos = result.stderr.index(command, start)
        assert result.stderr.index("check finished in", command_pos) > command_pos
        assert (
            f"running check {command} before review (output in .chitty/check.log)" in result.stderr
        )
        assert re.search(r"check finished in \d+s\n", result.stderr)

    def test_check_progress_fails(self):
        self.prepare(self.script("raise SystemExit(3)\n"))
        result = self.run_cli("edit", "1", "-s", "review", exit_code=1)
        assert re.search(r"check finished in \d+s\n", result.stderr)

    def assert_refused_review(self, result):
        assert "Nothing from this edit was saved." in result.output
        text = next((self.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
        assert "status: doing" in text
        assert "## Summary" not in text

    def test_already_dirty(self):
        self.prepare(self.script(""))
        (self.root / "untracked").write_text("dirty")
        result = self.run_cli("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
        self.assert_refused_review(result)
        assert "the worktree has uncommitted changes" in result.output
        assert "never set up" not in result.output

    def test_passing_review_dirty(self):
        self.prepare(self.script(""))
        self.run_cli("edit", "1", "-s", "review")
        (self.root / "untracked").write_text("dirty")
        result = self.run_cli("edit", "1", "-s", "done", "--note", "Reviewed.", exit_code=1)
        assert "Nothing from this edit was saved." in result.output
        assert (
            "status: review" in next((self.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
        )

    def test_timeout(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                "autocommit = true", "autocommit = true\ncommand_timeout = 1"
            )
        )
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure timeout")
        self.prepare(self.script("import time\ntime.sleep(5)\n"))
        result = self.run_cli("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
        self.assert_refused_review(result)
        assert "never set up" not in result.output

    def test_failure_without_setup(self):
        config = self.root / "chitty.toml"
        config.write_text(re.sub(r"^setup = .*\n", "", config.read_text(), flags=re.MULTILINE))
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "remove setup")
        self.prepare(self.script("raise SystemExit(3)\n"))
        result = self.run_cli("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
        self.assert_refused_review(result)
        assert "never set up" not in result.output

    def test_failure(self):
        self.prepare(self.script("print('boom')\nraise SystemExit(3)\n"))
        before = self.git("rev-parse", "HEAD")
        setup = tomllib.loads((self.root / "chitty.toml").read_text())["setup"]
        result = self.run_cli("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
        self.assert_refused_review(result)
        assert f"If this worktree was never set up, run `{setup}` first." in result.output
        assert "check failed with status 3" in result.output
        assert "boom" in (self.root / ".chitty/check.log").read_text()
        self.assert_doing()
        assert before == self.git("rev-parse", "HEAD")

    def test_missing(self):
        self.prepare("nonexistent-chitty-check-command")
        result = self.run_cli("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
        assert "check command not found" in result.output
        self.assert_refused_review(result)
        assert "never set up" not in result.output

    def test_dirty(self):
        self.prepare(self.script("from pathlib import Path\nPath('made.txt').write_text('x')\n"))
        result = self.run_cli("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
        assert (
            "cannot move TASK-1 to review; the check command changed files: `made.txt`. "
            "They are probably unformatted or generated on main; fix them there." in result.output
        )
        self.assert_refused_review(result)
        assert "never set up" not in result.output

    def test_check_changes_tracked_file(self):
        self.prepare(
            self.script("from pathlib import Path\nPath('tracked.txt').write_text('changed')\n")
        )
        (self.root / "tracked.txt").write_text("original")
        self.git("add", "tracked.txt")
        self.git("commit", "--quiet", "-m", "add tracked file")
        result = self.run_cli("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
        assert (
            "cannot move TASK-1 to review; the check command changed files: `tracked.txt`. "
            "They are probably unformatted or generated on main; fix them there." in result.output
        )
        self.assert_refused_review(result)

    def test_skip(self):
        marker = self.tmp / "marker"
        self.prepare(
            self.script(
                f"from pathlib import Path\nPath({str(marker)!r}).write_text('x')\n"
                "raise SystemExit(3)\n"
            )
        )
        Repo.open(self.root).edit(
            TaskId.parse("TASK-1"), Edit(status="review", skip_current_version=True)
        )
        assert not marker.exists()
        assert (
            "status: review" in next((self.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
        )
