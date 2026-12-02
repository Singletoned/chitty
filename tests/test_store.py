import os
import re
import subprocess
from datetime import date

import pytest

from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.store import GUIDE_BEGIN, GUIDE_END, Edit, Repo, managed_block
from tests.support import RepoTestCase

TODAY = date(2026, 10, 23)


class StoreTestCase(RepoTestCase):
    def setUp(self):
        super().setUp()
        os.environ["CHITTY_ACTOR"] = "test-agent"
        self.repo = Repo.open(self.root)
        self.tasks = self.repo.context("tasks")
        self.human = self.repo.context("human")

    def add(self, title, context=None, **fields):
        context = context or self.tasks
        return self.repo.add(context, title, "Describe.", [], fields, TODAY).task


class TestStore(StoreTestCase):
    def test_managed_block_reads_marked_and_legacy_files(self):
        marked = f"Before\n{GUIDE_BEGIN}\ncontent\n{GUIDE_END}\nAfter\n"
        assert managed_block(marked) == f"{GUIDE_BEGIN}\ncontent\n{GUIDE_END}\n"
        legacy = "Before\n## Chitty\nlegacy\n## Other\nAfter\n"
        assert managed_block(legacy) == "## Chitty\nlegacy\n"
        assert managed_block("Before\n## Other\n") is None

    def test_missing_directory_is_empty(self):
        assert self.repo.tasks(self.human, "all") == []
        assert not self.human.directory.exists()

    def test_add_numbers_sequentially_and_names_files(self):
        first = self.add("Add search!")
        second = self.add("日本語")
        assert first.id == TaskId("TASK", 1)
        assert first.path == self.root / "chitty/tasks/TASK-1--add-search.md"
        assert second.path.name == "TASK-2.md"
        assert [t.id.number for t in self.repo.tasks(self.tasks, "active")] == [1, 2]
        assert re.search(
            r"^- \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z test-agent → todo$",
            first.task.section("History") or "",
        )

    def test_delete_mode_requires_git_history_for_new_ids(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
        )
        repo = Repo.open(self.root)

        with pytest.raises(ChittyError, match="git history is unavailable"):
            repo.add(repo.context("tasks"), "One", "Describe.", [], {}, TODAY)

    def test_numbers_count_archived_tasks(self):
        self.add("One")
        self.repo.archive(TaskId("TASK", 1))
        assert self.add("Two").id.number == 2

    def test_sequential_numbers_refuse_non_main_git_checkouts(self):
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "setup")
        self.git("switch", "--quiet", "-c", "feature")
        with pytest.raises(ChittyError, match="only be allocated on main"):
            self.repo.next_number(self.tasks)

    def test_sequential_numbers_work_outside_git(self):
        assert self.repo.next_number(self.tasks) == 1

    def test_numbers_ignore_committed_tasks_on_another_branch(self):
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("branch", "-M", "main")
        self.commit("initial setup", "2026-10-23T00:00:00+00:00")

        worktree = self.tmp / "other-branch"
        self.git("worktree", "add", "--quiet", "-b", "other", str(worktree))
        self.addCleanup(self.remove_worktree, worktree)
        branch_tasks = worktree / "chitty/tasks"
        (branch_tasks / "archive").mkdir(parents=True, exist_ok=True)
        ticket = (
            "---\ntitle: {}\nstatus: {}\ncreated: 2026-10-23\n---\n\n## Description\n\nDescribe.\n"
        )
        (branch_tasks / "archive/TASK-1--archived-branch-task.md").write_text(
            ticket.format("Archived branch task", "done")
        )
        (branch_tasks / "TASK-2--active-branch-task.md").write_text(
            ticket.format("Active branch task", "todo")
        )
        self.commit("branch tasks", "2026-10-23T00:00:01+00:00", cwd=worktree)
        self.git("worktree", "remove", "--force", str(worktree))

        main_repo = Repo.open(self.root)
        task = main_repo.add(
            main_repo.context("tasks"), "Main branch task", "Describe.", [], {}, TODAY
        ).task
        assert task.id.number == 1

    def test_add_checks_dependencies(self):
        with pytest.raises(ChittyError, match="no task HUMAN-1"):
            self.add("Blocked", depends_on=["HUMAN-1"])
        self.add("Password", context=self.human)
        assert self.add("Blocked", depends_on=["HUMAN-1"]).task.frontmatter.depends_on == [
            "HUMAN-1"
        ]

    def test_reads_newer_task_state_from_another_branch_at_the_same_second(self):
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("branch", "-M", "main")
        stored = self.add("One")
        timestamp = "2026-10-23T00:00:00+00:00"
        self.commit("main task", timestamp)
        worktree = self.tmp / "task-1"
        self.git("worktree", "add", "--quiet", "-b", "task-1", str(worktree))
        self.addCleanup(self.git, "worktree", "remove", "--force", str(worktree))
        path = worktree / stored.path.relative_to(self.root)
        path.write_text(path.read_text().replace("status: todo", "status: doing"))
        self.commit("claim task", timestamp, cwd=worktree)

        task = Repo.open(self.root).find(stored.id)
        assert task.task.frontmatter.status == "doing"
        assert task.branch == "task-1"

        task = Repo.open(worktree).find(stored.id)
        assert task.task.frontmatter.status == "doing"
        assert task.path == path

    def git(self, *args: str) -> None:
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

    def remove_worktree(self, path):
        if path.exists():
            self.git("worktree", "remove", "--force", str(path))

    def commit(self, message: str, timestamp: str, cwd=None) -> None:
        cwd = cwd or self.root
        environment = {
            **os.environ,
            "GIT_AUTHOR_DATE": timestamp,
            "GIT_COMMITTER_DATE": timestamp,
        }
        subprocess.run(["git", "add", "--all"], cwd=cwd, check=True, env=environment)
        subprocess.run(
            ["git", "commit", "--quiet", "-m", message],
            cwd=cwd,
            check=True,
            env=environment,
        )

    def test_find_and_resolve(self):
        self.add("One")
        assert self.repo.find(self.repo.resolve("1")).task.frontmatter.title == "One"
        with pytest.raises(ChittyError, match="no task TASK-9"):
            self.repo.find(TaskId("TASK", 9))
        with pytest.raises(ChittyError, match="prefix 'NOPE'"):
            self.repo.find(TaskId("NOPE", 1))

    def test_description_replacement_records_history(self):
        stored = self.add("One")
        changed = self.repo.edit(stored.id, Edit(replace_in_description=[("Describe", "Explain")]))
        assert "test-agent: changed description" in (changed.task.task.section("History") or "")

    def test_save_skips_unchanged(self):
        stored = self.add("One")
        mtime = stored.path.stat().st_mtime_ns
        change = self.repo.edit(stored.id, Edit(status="todo"))
        assert change.paths == ()
        assert stored.path.stat().st_mtime_ns == mtime
        change = self.repo.edit(stored.id, Edit(status="doing"))
        assert change.paths == (stored.path,)
        timestamp = rf"{date.today().isoformat()}T\d{{2}}:\d{{2}}:\d{{2}}Z"
        assert re.search(
            rf"^- {timestamp} test-agent → todo\n- {timestamp} test-agent todo → doing$",
            change.task.task.section("History") or "",
        )
        with pytest.raises(ChittyError, match="nothing to change"):
            self.repo.edit(stored.id, Edit(add_labels=[]))

    def test_review_must_be_independent_and_can_be_explicitly_overridden(self):
        stored = self.add("One")
        self.repo.edit(stored.id, Edit(plan="Implement it."))
        self.repo.edit(stored.id, Edit(status="review"))

        with pytest.raises(
            ChittyError,
            match="test-agent cannot review this task: wrote the plan, moved the task to review;",
        ) as refusal:
            self.repo.edit(
                stored.id,
                Edit(status="done", note="Reviewed: looks good\n1: pass - looks good"),
            )
        message = str(refusal.value)
        for phrase in ("subagent", "self-check", "different session"):
            assert phrase in message
        assert "leave the review to another agent" not in message

        completed = self.repo.edit(
            stored.id,
            Edit(
                status="done",
                note="Reviewed: emergency approval\n1: pass - looks good",
                override_review_independence=True,
            ),
        ).task
        assert "test-agent: changed notes; overrode review independence\n" in (
            completed.task.section("History") or ""
        )

    def test_combined_edit_history_still_marks_review_involvement(self):
        stored = self.add("One")
        self.repo.edit(stored.id, Edit(add_criteria=["Works"]))
        self.repo.edit(stored.id, Edit(plan="Implement it.", check=[1], note="Done."))
        os.environ["CHITTY_ACTOR"] = "worker"
        self.repo.edit(stored.id, Edit(status="review"))
        os.environ["CHITTY_ACTOR"] = "test-agent"

        with pytest.raises(
            ChittyError,
            match="test-agent cannot review this task: wrote the plan, ticked acceptance criteria;",
        ):
            self.repo.edit(
                stored.id,
                Edit(status="done", note="Reviewed: looks good\n1: pass - looks good"),
            )

    def test_tick_made_during_review_does_not_block_the_reviewers_verdict(self):
        stored = self.add("One")
        self.repo.edit(stored.id, Edit(add_criteria=["Works"]))
        os.environ["CHITTY_ACTOR"] = "author"
        self.repo.edit(stored.id, Edit(status="review"))
        os.environ["CHITTY_ACTOR"] = "reviewer"
        self.repo.edit(stored.id, Edit(check=[1]))

        changed = self.repo.edit(stored.id, Edit(status="doing", note="Review\n1: fail - bad"))
        assert changed.task.task.frontmatter.status == "doing"

    def test_tick_made_during_doing_still_blocks_the_reviewer(self):
        stored = self.add("One")
        self.repo.edit(stored.id, Edit(add_criteria=["Works"]))
        self.repo.edit(stored.id, Edit(status="doing"))
        os.environ["CHITTY_ACTOR"] = "reviewer"
        self.repo.edit(stored.id, Edit(check=[1]))
        os.environ["CHITTY_ACTOR"] = "author"
        self.repo.edit(stored.id, Edit(status="review"))
        os.environ["CHITTY_ACTOR"] = "reviewer"

        with pytest.raises(ChittyError, match="ticked acceptance criteria"):
            self.repo.edit(
                stored.id,
                Edit(status="done", note="Reviewed: looks good\n1: pass - looks good"),
            )

    def test_plan_written_during_review_still_blocks_the_reviewer(self):
        stored = self.add("One")
        self.repo.edit(stored.id, Edit(add_criteria=["Works"]))
        os.environ["CHITTY_ACTOR"] = "author"
        self.repo.edit(stored.id, Edit(status="review"))
        os.environ["CHITTY_ACTOR"] = "reviewer"
        self.repo.edit(stored.id, Edit(plan="Second thoughts."))

        with pytest.raises(ChittyError, match="wrote the plan"):
            self.repo.edit(
                stored.id,
                Edit(status="done", note="Reviewed: looks good\n1: pass - looks good"),
            )

    def test_review_criteria_are_immutable_through_repo_edit(self):
        stored = self.add("One")
        self.repo.edit(stored.id, Edit(status="review"))
        original = stored.path.read_text()
        for mutation, message in (
            (Edit(add_criteria=["New"]), "--ac is not allowed"),
            (Edit(rm_criteria=[1]), "--rm-ac is not allowed"),
        ):
            with pytest.raises(ChittyError, match=message):
                self.repo.edit(stored.id, mutation)
            assert stored.path.read_text() == original

    def test_edit_that_changes_nothing_records_no_history(self):
        stored = self.add("One", priority="high")
        before = stored.path.read_text()

        change = self.repo.edit(stored.id, Edit(priority="high"))

        assert change.paths == ()
        assert stored.path.read_text() == before

    def test_review_completion_requires_a_review_note(self):
        stored = self.add("One")
        self.repo.edit(stored.id, Edit(status="review"))
        os.environ["CHITTY_ACTOR"] = "reviewer"

        with pytest.raises(ChittyError, match="requires --note starting 'Reviewed:'"):
            self.repo.edit(stored.id, Edit(status="done"))

        self.repo.edit(
            stored.id,
            Edit(status="done", note="Reviewed: looks good\n1: pass - looks good"),
        )

    def test_status_change_adds_history_to_an_existing_task(self):
        stored = self.add("One")
        stored.path.write_text(stored.task.with_section("History", "").render())

        changed = self.repo.edit(stored.id, Edit(status="doing")).task

        assert re.search(
            rf"^- {date.today().isoformat()}T\d{{2}}:\d{{2}}:\d{{2}}Z test-agent todo → doing$",
            changed.task.section("History") or "",
        )

    def test_archive_and_restore(self):
        stored = self.add("One")
        archived = self.repo.archive(stored.id).task
        assert archived.path == self.root / "chitty/tasks/archive/TASK-1--one.md"
        assert self.repo.tasks(self.tasks, "active") == []
        assert len(self.repo.tasks(self.tasks, "archived")) == 1
        timestamp = rf"{date.today().isoformat()}T\d{{2}}:\d{{2}}:\d{{2}}Z"
        assert re.search(
            rf"^- {timestamp} test-agent → todo\n- {timestamp} test-agent todo → archived$",
            archived.task.section("History") or "",
        )
        with pytest.raises(ChittyError, match="already archived"):
            self.repo.archive(stored.id)
        restored = self.repo.restore(stored.id).task
        assert restored.path == stored.path
        assert "archived → todo" in (restored.task.section("History") or "")

    def test_move_rewrites_references(self):
        self.add("First")
        self.add("Second")
        blocker = self.add("Needs a person")
        dependent = self.add("Blocked", depends_on=[str(blocker.id)])
        dependent_history = dependent.task.section("History")
        self.add("Human thing", context=self.human)
        change = self.repo.move(blocker.id, self.human)
        moved = change.task
        assert moved.id == TaskId("HUMAN", 2)
        assert moved.path.name == "HUMAN-2--needs-a-person.md"
        assert moved.task.frontmatter.moved_from == "TASK-3"
        assert not blocker.path.exists()
        rewritten = self.repo.find(dependent.id)
        assert rewritten.task.frontmatter.depends_on == ["HUMAN-2"]
        assert rewritten.task.section("History") == dependent_history
        assert set(change.paths) == {blocker.path, moved.path, dependent.path}

    def test_unexpected_files_are_errors(self):
        self.add("One")
        (self.tasks.directory / "notes.txt").write_text("hi")
        with pytest.raises(ChittyError, match="notes.txt"):
            self.repo.tasks(self.tasks, "active")

    def test_another_prefix_is_allowed_in_a_context_directory(self):
        self.tasks.directory.mkdir(parents=True)
        path = self.tasks.directory / "HUMAN-1--person-needed.md"
        path.write_text(
            "---\ntitle: Person needed\nstatus: todo\ncreated: 2026-11-11\n---\n"
            "\n## Description\n\nHelp\n"
        )
        tasks = self.repo.tasks(self.tasks, "active")
        assert [str(task.id) for task in tasks] == ["HUMAN-1"]

    def test_malformed_file_error_names_path(self):
        stored = self.add("One")
        stored.path.write_text("nope\n")
        with pytest.raises(ChittyError, match="TASK-1--one.md: file must start"):
            self.repo.find(stored.id)
