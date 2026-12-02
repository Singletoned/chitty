from unittest.mock import patch

from chitty.ids import TaskId
from chitty.store import Repo
from tests.test_source_copy_errors import SourceCopyErrorChecks


class TestAuthoritativeListing(SourceCopyErrorChecks):
    def test_standalone_does_not_read_history(self):
        self.file(1)
        repo = Repo.open(self.root)
        tasks = repo.tasks(repo.default_context, "active")
        assert [str(task.id) for task in tasks] == ["TASK-1"]

    def test_branch_placement(self):
        self.init_git()
        first = self.file(1)
        self.file(2)
        self.commit()
        self.git("checkout", "-b", "task-1")
        archive = first.parent / "archive"
        archive.mkdir()
        first.rename(archive / first.name)
        (archive / first.name).write_text(
            (archive / first.name).read_text().replace("original", "archived branch")
        )
        self.commit()
        self.git("checkout", "main")
        self.git("checkout", "-b", "task-2")
        self.file(2, "branch two")
        self.commit()
        self.git("checkout", "main")
        self.git("checkout", "-b", "task-3")
        self.file(3, "branch three")
        self.commit()
        self.git("checkout", "main")
        self.file(2).write_text("not frontmatter")
        self.check_placement()

    def check_placement(self):
        repo = Repo.open(self.root)
        for number, title in [(1, "archived branch"), (2, "branch two"), (3, "branch three")]:
            found = repo.lookup(TaskId.parse(f"TASK-{number}"))
            assert found is not None
            assert found.task.frontmatter.title == title
        assert {t.task.frontmatter.title for t in repo.tasks(repo.default_context, "active")} == {
            "branch two",
            "branch three",
        }
        assert [t.task.frontmatter.title for t in repo.tasks(repo.default_context, "archived")] == [
            "archived branch"
        ]

        expected = {"archived branch", "branch two", "branch three"}
        assert len(repo.all_tasks()) == 3
        assert {t.task.frontmatter.title for t in repo.all_tasks()} == expected
        assert {t["title"] for t in self.json("list")} == {"branch two", "branch three"}

    def test_duplicate_across_locations(self):
        first = self.file(1)
        archive = first.parent / "archive"
        archive.mkdir()
        other = archive / first.name
        other.write_text(first.read_text())
        result = self.run_cli("list", "--json", exit_code=1)
        assert "more than one file" in result.output
        assert str(first) in result.output
        assert str(other) in result.output

    def test_identical_edits_on_both_branches(self):
        self.setup_base()
        self.git("checkout", "-b", "task-1")
        self.file(1, "same edit")
        self.commit()
        self.git("checkout", "main")
        self.file(1, "same edit")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "main edit")
        assert self.git("rev-parse", "main") != self.git("rev-parse", "task-1")

        listed = self.json("list")
        ticket = next(t for t in listed if t["id"] == "TASK-1")
        assert ticket["title"] == "same edit"
        assert "conflict" not in ticket
        shown = self.run_cli("show", "TASK-1")
        assert "same edit" in shown.output

    def test_conflict_falls_back_to_main(self):
        self.setup_changed_both()
        base = self.git("rev-parse", "main^")
        self.git("update-ref", "refs/remotes/origin/task-1", self.git("rev-parse", "task-1"))
        self.git("branch", "-D", "task-1")
        self.git("checkout", "-b", "task-2", base)

        ticket = next(t for t in self.json("list") if t["id"] == "TASK-1")
        assert ticket["title"] == "main"
        assert "changed on both" in ticket["conflict"]

    def test_conflict_and_isolated_allocation(self):
        self.setup_changed_both()
        self.git("update-ref", "refs/remotes/origin/task-1", self.git("rev-parse", "task-1"))
        self.git("branch", "-D", "task-1")
        listed = self.json("list")
        assert "changed on both" in next(t for t in listed if t["id"] == "TASK-1")["conflict"]
        for args in [("archive",)]:
            before = {p: p.read_bytes() for p in (self.root / "chitty").rglob("*.md")}
            head = self.git("rev-parse", "HEAD")
            index = self.git("ls-files", "--stage")
            result = self.run_cli(*args, exit_code=1)
            assert "TASK-1" in result.output
            assert "changed on both" in result.output
            assert before == {p: p.read_bytes() for p in (self.root / "chitty").rglob("*.md")}
            assert head == self.git("rev-parse", "HEAD")
            assert index == self.git("ls-files", "--stage")
        occupied = self.file("AAAAAA")
        self.commit()
        original = occupied.read_bytes()
        self.git("checkout", "-b", "feature")
        self.file(4).write_text("not frontmatter")
        with patch("chitty.store._provisional_draw", side_effect=[0] * 6 + [1] + [0] * 5):
            added = self.json("add", "new ticket", "-d", "description")
        assert added["id"] == "TASK-BAAAAA"
        assert occupied.read_bytes() == original
