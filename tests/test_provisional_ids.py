import os
import re
import subprocess
from pathlib import Path
from unittest import mock

from tests.test_cli import CliTestCase


class TestProvisionalIds(CliTestCase):
    def setUp(self):
        super().setUp()
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.name", "Test")
        self.git("config", "user.email", "test@example.com")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "init")
        config = (self.root / "chitty.toml").read_text()
        (self.root / "chitty.toml").write_text(
            config + '\n[contexts.backlog]\nprefix = "BACKLOG"\nrandom_ids = true\n'
        )

    def git(self, *args: str, cwd: Path | None = None):
        return subprocess.run(
            ["git", *args], cwd=cwd or self.root, check=True, capture_output=True, text=True
        ).stdout.strip()

    def test_add_on_main_is_sequential_and_feature_is_provisional(self):
        main = self.json("add", "Main ticket", "-d", "Description.")
        assert main["id"] == "TASK-1"
        assert main["provisional"] is None
        assert "provisional:" not in (self.root / "chitty/tasks/TASK-1--main-ticket.md").read_text()
        self.git("switch", "-c", "feature")
        branch = self.json("add", "Branch ticket", "-d", "Description.")
        assert re.search(r"^TASK-[A-Z0-9]*[A-Z][A-Z0-9]*$", branch["id"])
        assert branch["provisional"]

    def test_main_checkout_switched_to_feature_and_detached_head_are_provisional(self):
        self.git("switch", "-c", "feature")
        switched = self.json("add", "Switched", "-d", "Description.")
        assert re.search(r"^TASK-[A-Z0-9]*[A-Z][A-Z0-9]*$", switched["id"])
        assert switched["provisional"]
        self.git("checkout", "--detach")
        detached = self.json("add", "Detached", "-d", "Description.")
        assert re.search(r"^TASK-[A-Z0-9]*[A-Z][A-Z0-9]*$", detached["id"])
        assert detached["provisional"]

    def test_linked_worktree_uses_default_context_with_provisional_id(self):
        worktree = self.tmp / "feature-worktree"
        self.git("worktree", "add", "--quiet", "-b", "feature", str(worktree))
        self.addCleanup(
            subprocess.run,
            ["git", "-C", str(self.root), "worktree", "remove", "--force", str(worktree)],
            check=True,
        )
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        result = subprocess.run(
            ["git", "-C", str(worktree), "status", "--porcelain"],
            check=True,
            capture_output=True,
            text=True,
        )
        assert result.stdout == ""
        previous = Path.cwd()
        try:
            os.chdir(worktree)
            ticket = self.json("add", "Linked", "-d", "Description.")
        finally:
            os.chdir(previous)
        assert re.search(r"^TASK-[A-Z0-9]*[A-Z][A-Z0-9]*$", ticket["id"])
        assert ticket["provisional"]

    def test_outside_git_keeps_sequential_ids(self):
        outside = self.tmp / "outside"
        outside.mkdir()
        (outside / "chitty.toml").write_text((self.root / "chitty.toml").read_text())
        previous = Path.cwd()
        try:
            os.chdir(outside)
            ticket = self.json("add", "Outside", "-d", "Description.")
        finally:
            os.chdir(previous)
        assert ticket["id"] == "TASK-1"
        assert ticket["provisional"] is None
        assert "provisional:" not in (outside / "chitty/tasks/TASK-1--outside.md").read_text()

    def test_move_provisional_off_main_then_promote_on_main(self):
        self.json("add", "Source", "-d", "Description.")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "source")
        worktree = self.tmp / "feature-worktree"
        self.git("worktree", "add", "--quiet", "-b", "feature", str(worktree))
        self.addCleanup(
            subprocess.run,
            ["git", "-C", str(self.root), "worktree", "remove", "--force", str(worktree)],
            check=True,
        )
        previous = Path.cwd()
        try:
            os.chdir(worktree)
            with mock.patch("chitty.store._provisional_draw", return_value=0):
                created = self.json("add", "Branch", "-d", "Description.")
                assert created["id"] == "TASK-AAAAAA"
                moved = self.json("move", "TASK-AAAAAA", "human")
            assert moved["id"] == "HUMAN-AAAAAA"
            assert moved["provisional"]
            self.git("add", "--all", cwd=worktree)
            self.git("commit", "--quiet", "-m", "move", cwd=worktree)
        finally:
            os.chdir(previous)
        self.git("merge", "--quiet", "feature")
        promoted = self.json("move", "HUMAN-AAAAAA", "tasks")
        assert promoted["id"] == "TASK-2"
        assert promoted["provisional"] is None

    def test_renumber_provisional_duplicate_on_main_clears_marker(self):
        self.git("switch", "-c", "feature")
        with mock.patch("chitty.store._provisional_draw", return_value=0):
            provisional = self.json("add", "Provisional", "-d", "Description.")
        assert provisional["provisional"]
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "provisional")
        self.git("switch", "main")
        self.git("merge", "--quiet", "feature")
        original = self.root / "chitty/tasks/TASK-AAAAAA--provisional.md"
        duplicate = self.root / "chitty/tasks/TASK-AAAAAA--duplicate.md"
        duplicate.write_text(original.read_text())
        result = self.run_cli("renumber", "chitty/tasks/TASK-AAAAAA--duplicate.md")
        assert "TASK-1" in result.stdout
        assert "provisional:" not in (self.root / "chitty/tasks/TASK-1--duplicate.md").read_text()

    def test_origin_main_ref_allows_provisional_ids_without_local_main(self):
        self.git("switch", "-c", "feature")
        self.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.git("branch", "-D", "main")
        ticket = self.json("add", "Single branch", "-d", "Description.")
        assert ticket["provisional"]

    def test_random_context_stays_numeric_off_main(self):
        self.git("switch", "-c", "feature")
        ticket = self.json("add", "Backlog ticket", "-c", "backlog")
        assert ticket["id"].startswith("BACKLOG-")
        assert ticket["id"].split("-")[1].isdigit()
        assert ticket["provisional"] is None

    def test_collision_retries_and_exhaustion(self):
        self.git("switch", "-c", "feature")
        with mock.patch("chitty.store._provisional_draw", return_value=0):
            first = self.json("add", "Existing", "-d", "Description.")
        assert first["id"] == "TASK-AAAAAA"
        with mock.patch("chitty.store._provisional_draw", side_effect=[0] * 6 + [1] * 6):
            second = self.json("add", "Next", "-d", "Description.")
        assert second["id"] == "TASK-BBBBBB"
        with mock.patch("chitty.store._provisional_draw", return_value=0):
            failed = self.run_cli("add", "Exhausted", "-d", "Description.", exit_code=1)
        assert "no unused provisional ID" in failed.stderr

    def test_missing_main_ref_fails_on_master(self):
        # Deliberately create a master-only repository with no main ref.
        self.git("branch", "-m", "master")
        self.git("update-ref", "refs/heads/other/main", "HEAD")
        result = self.run_cli("add", "No ticket", "-d", "Description.", exit_code=1)
        assert "main" in result.output
        assert "main_branch" in result.output
        assert list((self.root / "chitty" / "tasks").glob("*.md")) == []
