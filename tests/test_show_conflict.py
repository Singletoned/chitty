import json
import os
import re
import tempfile
from pathlib import Path
from unittest.mock import patch

from hypothesis import given, settings
from hypothesis import strategies as st

from chitty import mcp
from chitty.store import Repo
from tests import examples
from tests.test_source_copy_errors import SourceCopyErrorChecks


class ShowConflict(SourceCopyErrorChecks):
    def test_diverged_text(self):
        self.setup_diverged()
        output = self.run_cli("show", "TASK-1").stdout
        for text in (
            "title: original",
            "conflict: ticket `TASK-1` has diverged refs:",
            "merge them into one branch",
            "changes on origin/task-1:",
            "+title: branch",
            "changes on task-1:",
            "+title: local",
        ):
            self.assertIn(text, output)

    @settings(max_examples=examples(25), deadline=None)
    @given(
        states=st.lists(
            st.sampled_from(["plain", "local", "remote", "diverged"]), min_size=1, max_size=4
        )
    )
    def test_show_matches_list(self, states):
        original_root, original_cwd = self.root, Path.cwd()
        with tempfile.TemporaryDirectory() as temp:
            self.root = Path(temp)
            os.chdir(self.root)
            try:
                (self.root / "chitty.toml").write_text((original_root / "chitty.toml").read_text())
                self.init_git()
                for number in range(1, len(states) + 1):
                    self.file(number)
                self.commit()
                for number, state in enumerate(states, 1):
                    if state == "plain":
                        continue
                    branch = f"task-{number}"
                    self.git("checkout", "-b", branch)
                    self.file(number, "branch")
                    self.commit()
                    if state in ("remote", "diverged"):
                        self.git(
                            "update-ref",
                            f"refs/remotes/origin/{branch}",
                            self.git("rev-parse", "HEAD"),
                        )
                    if state == "diverged":
                        self.git("reset", "--hard", "main")
                        self.file(number, "local")
                        self.commit()
                    self.git("checkout", "main")
                    if state == "remote":
                        self.git("branch", "-D", branch)
                    if state in ("remote", "local"):
                        self.file(number, "main")
                        self.commit()
                for item in self.json("list"):
                    shown = self.json("show", item["id"])
                    self.assertEqual(shown.get("conflict"), item.get("conflict"))
                    if "conflict" in item:
                        refs = re.findall(r"`([^`]+)`", item["conflict"])[1:]
                        self.assertEqual([c["ref"] for c in shown["conflict_changes"]], refs)
                    else:
                        self.assertNotIn("conflict_changes", shown)
            finally:
                os.chdir(original_cwd)
                self.root = original_root

    def test_no_common_history(self):
        self.setup_orphan()
        self.git("update-ref", "refs/remotes/origin/task-1", self.git("rev-parse", "task-1"))
        self.git("branch", "-D", "task-1")
        self.git("checkout", "-b", "task-1")
        self.file(1, "local")
        self.commit()
        self.git("checkout", "main")
        self.assertIn("no common history", self.run_cli("show", "TASK-1", exit_code=1).stderr)

    def test_writes_still_refused(self):
        self.setup_diverged()
        self.assertIn(
            "has diverged refs", self.run_cli("edit", "TASK-1", "--note", "x", exit_code=1).stderr
        )

    def test_changed_both_json_and_mcp(self):
        self.setup_changed_both()
        self.git("update-ref", "refs/remotes/origin/task-1", self.git("rev-parse", "task-1"))
        self.git("branch", "-D", "task-1")
        data = json.loads(self.run_cli("show", "TASK-1", "--json").stdout)
        with patch.object(mcp, "_repo", return_value=Repo.open(self.root)):
            other = mcp.show("TASK-1")
        for key in ("conflict", "conflict_hint", "conflict_changes"):
            self.assertEqual(data[key], other[key])
        self.assertEqual([c["ref"] for c in data["conflict_changes"]], ["origin/task-1", "main"])
        self.assertIn("+title: branch", data["conflict_changes"][0]["diff"])
        self.assertIn("+title: main", data["conflict_changes"][1]["diff"])
