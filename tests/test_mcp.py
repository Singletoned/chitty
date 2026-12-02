import asyncio
import os
import subprocess
from pathlib import Path
from typing import Any, get_args
from unittest import mock

from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import CallToolResult

from chitty.mcp import Status, create_server
from chitty.model import STATUSES
from chitty.store import repository_guide
from tests.test_cli import CliTestCase


def call(name: str, **arguments: Any) -> Any:
    result = asyncio.run(create_server(Path.cwd()).call_tool(name, arguments))
    assert isinstance(result, CallToolResult)
    content = result.structured_content
    assert content is not None
    return content.get("result", content)


class TestMcp(CliTestCase):
    def test_inbox_lists_named_project_and_refuses_pull_with_project(self):
        call("suggest", project="external", title="Waiting", create=True)
        os.chdir(self.tmp)
        self.assertEqual(call("inbox", project="external")[0]["title"], "Waiting")
        with self.assertRaisesRegex(ToolError, "pull cannot be combined with project"):
            call("inbox", project="external", pull=True)

    def test_inbox_pull_with_ids(self):
        self.run_cli("init")
        first = call("suggest", project=self.root.name, title="First").split("  ")[0]
        second = call("suggest", project=self.root.name, title="Second").split("  ")[0]
        with self.assertRaises(ToolError):
            call("inbox", ids=[second])
        self.assertEqual(call("inbox", pull=True, ids=[first]), ["TASK-1"])
        self.assertEqual([item["id"] for item in call("inbox")], [second])

    def test_suggest_withdraw(self):
        self.run_cli("init")
        sent = call("suggest", project=self.root.name, title="Waiting")
        ident, path = sent.split("  ")
        self.assertEqual(call("inbox")[0]["id"], ident)
        for kwargs in (
            {"title": ""},
            {"description": ""},
            {"task": ""},
            {"create": True},
            {"observation": True},
        ):
            with self.assertRaises(ToolError):
                call("suggest", project=self.root.name, withdraw=ident, **kwargs)
        self.assertEqual(
            call("suggest", project=self.root.name, withdraw=ident), f"withdrew {ident} {path}"
        )
        with self.assertRaises(ToolError):
            call("suggest", project=self.root.name)

    def test_parent_removed_from_tool_schemas(self):
        tools = asyncio.run(create_server(Path.cwd()).list_tools())
        for tool in tools:
            if tool.name in {"add", "edit", "list"}:
                with self.subTest(tool=tool.name):
                    self.assertNotIn("parent", tool.input_schema["properties"])

    def test_status_literal_matches_model(self):
        self.assertEqual(get_args(Status), STATUSES)

    def test_edit_dropped_with_summary(self):
        call("add", title="Task", description="x")
        edited = call("edit", id="1", status="dropped", summary="Superseded")
        self.assertEqual(edited["status"], "dropped")
        self.assertEqual(edited["summary"], "Superseded")
        self.assertIn("status: dropped", (self.root / "chitty/tasks/TASK-1--task.md").read_text())

    def test_edit_dropped_requires_summary_without_writing(self):
        call("add", title="Task", description="x")
        path = self.root / "chitty/tasks/TASK-1--task.md"
        before = path.read_bytes()
        with self.assertRaisesRegex(ToolError, "dropping TASK-1 needs a --summary saying why"):
            call("edit", id="1", status="dropped")
        self.assertEqual(path.read_bytes(), before)

    def test_list_dropped(self):
        call("add", title="Task", description="x")
        call("edit", id="1", status="dropped", summary="Superseded")
        dropped = call("list", status=["dropped"])
        cli_dropped = self.json("list", "-s", "dropped")
        for task in cli_dropped:
            self.assertEqual(task.pop("changed_on"), [])
        self.assertEqual(dropped, cli_dropped)
        self.assertEqual([task["id"] for task in dropped], ["TASK-1"])
        self.assertEqual(call("list"), [])

    def test_add_dropped_is_rejected_without_creating_file(self):
        before = set((self.root / "chitty").rglob("*.md"))
        with self.assertRaisesRegex(
            ToolError, "create the ticket, then drop it with chitty edit -s dropped --summary"
        ):
            call("add", title="Task", description="x", status="dropped")
        self.assertEqual(set((self.root / "chitty").rglob("*.md")), before)

    def test_plain_add_in_a_linked_worktree_uses_default_context(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text() + '\n[contexts.backlog]\nprefix = "BACKLOG"\nrandom_ids = true\n'
        )
        git = ["git", "-C", str(self.root)]
        for command in (
            ["init", "--quiet", "-b", "main"],
            ["config", "user.email", "test@example.com"],
            ["config", "user.name", "Test"],
            ["add", "--all"],
            ["commit", "--quiet", "-m", "setup"],
        ):
            subprocess.run([*git, *command], check=True)
        worktree = self.tmp / "worktree"
        subprocess.run(
            [*git, "worktree", "add", "--quiet", "-b", "worker", str(worktree)], check=True
        )
        self.addCleanup(
            subprocess.run,
            [*git, "worktree", "remove", "--force", str(worktree)],
            check=True,
        )
        os.chdir(worktree)

        with mock.patch("chitty.store._provisional_draw", return_value=0):
            task = call("add", title="Idea", description="Description.")

        self.assertEqual(task["id"], "TASK-AAAAAA")
        self.assertTrue(task["provisional"])

    def test_tools_mirror_the_cli(self):
        tools = asyncio.run(create_server(Path.cwd()).list_tools())
        self.assertEqual(
            sorted(t.name for t in tools),
            sorted(
                [
                    "add",
                    "suggest",
                    "whoami",
                    "inbox",
                    "list",
                    "next",
                    "show",
                    "edit",
                    "note",
                    "fix",
                    "move",
                    "renumber",
                    "archive",
                    "check",
                    "path",
                ]
            ),
        )

    def test_whoami_matches_the_cli(self):
        os.environ["PI_SESSION_ID"] = "session-123"
        self.assertEqual(call("whoami"), self.run_cli("whoami").stdout.strip())

    def test_inbox_without_a_project_name_is_actionable(self):
        self.run_cli("init")
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace(f'project = "{self.root.name}"\n', ""))

        with self.assertRaisesRegex(ToolError, "this repository has no project name"):
            call("inbox")

    def test_check_and_fix_include_problem_severity(self):
        call("add", title="Warning", description="static/photos/*.jpg")

        self.assertEqual(call("check"), self.json("check"))
        self.assertEqual(call("fix"), self.json("fix"))

    def test_add_difficulty(self):
        call("add", title="Difficulty", description="x", difficulty="medium")
        path = self.root / "chitty/tasks/TASK-1--difficulty.md"
        self.assertIn("difficulty: medium", path.read_text())

    def test_edit_unsets_difficulty(self):
        call("add", title="Difficulty", description="x")
        path = self.root / "chitty/tasks/TASK-1--difficulty.md"
        path.write_text(
            path.read_text().replace("status: todo", "status: todo\ndifficulty: medium")
        )
        call("edit", id="1", difficulty="")
        self.assertNotIn("difficulty:", path.read_text())

    def test_edit_rejects_invalid_difficulty_without_writing(self):
        call("add", title="Difficulty", description="x")
        path = self.root / "chitty/tasks/TASK-1--difficulty.md"
        before = path.read_bytes()
        with self.assertRaisesRegex(ToolError, "difficulty"):
            call("edit", id="1", difficulty="hard")
        self.assertEqual(path.read_bytes(), before)

    def test_edit_replaces_text_in_description(self):
        call("add", title="Description", description="Keep this phrase; retain that phrase.")
        edited = call(
            "edit",
            id="1",
            replace_in_description=[("this phrase", "that phrase"), ("retain", "preserve")],
        )
        self.assertEqual(
            edited["description"],
            "Keep that phrase; preserve that phrase.",
        )
        self.assertEqual(edited["history"].count("changed description"), 1)

    def test_edit_replaces_notes(self):
        call("add", title="Notes", description="x", note=["First", "Second"])
        edited = call("edit", id="1", set_notes="Only this")
        self.assertEqual(edited["notes"], "Only this")
        self.assertIn("replaced notes", edited["history"])

    def test_edit_replaces_criterion_in_place_and_unticks_it(self):
        call("add", title="Criteria", description="x", ac=["One", "Two", "Three"])
        call("edit", id="1", check=[2])

        edited = call("edit", id="1", set_ac=[(2, "Reworded")])

        self.assertEqual(
            [(c["checked"], c["text"]) for c in edited["acceptance_criteria"]],
            [(False, "One"), (False, "Reworded"), (False, "Three")],
        )

    def test_same_json_as_cli(self):
        added = call("add", title="Hi", description="x", ac=["One"], label=["cli"])
        shown = self.json("show", "1")
        shown.pop("running")
        self.assertIsNone(shown.pop("dependency_marker"))
        self.assertEqual(shown.pop("changed_on"), [])
        self.assertEqual(added, shown)
        edited = call("edit", id="1", status="doing", check=[1], plan="Do it.", note="Started.")
        self.assertIn("todo → doing", edited["history"])
        self.assertIn("ticked acceptance criteria", edited["history"])
        shown = self.json("show", "1")
        shown.pop("running")
        self.assertEqual(call("show", id="TASK-1"), {**shown, "running": None})
        call("note", id="1", text="Started.")
        noted = self.json("show", "1")
        noted.pop("running")
        self.assertEqual(call("show", id="1"), {**noted, "running": None})
        cli_list = self.json("list", "-s", "doing")
        for task in cli_list:
            self.assertEqual(task.pop("changed_on"), [])
        self.assertEqual(call("list", status=["doing"]), cli_list)
        self.assertEqual(call("path", id="1"), self.json("path", "1"))
        self.assertEqual(call("check"), [])
        self.assertEqual(call("move", id="1", context="human")["id"], "HUMAN-1")
        self.assertTrue(call("archive", id="HUMAN-1")["archived"])

    def test_archives_every_done_task_without_an_id(self):
        call("add", title="Done", description="x")
        call("add", title="Human done", description="x", context="human")
        call("edit", id="1", status="review")
        os.environ["CHITTY_ACTOR"] = "reviewer"
        call("edit", id="1", status="done", note="Reviewed: ready.")
        os.environ["CHITTY_ACTOR"] = "test-agent"
        call("edit", id="HUMAN-1", status="review")
        os.environ["CHITTY_ACTOR"] = "reviewer"
        call("edit", id="HUMAN-1", status="done", note="Reviewed: ready.")

        archived = call("archive")

        self.assertEqual([task["id"] for task in archived], ["TASK-1", "HUMAN-1"])

    def test_adds_backlog_without_a_description(self):
        with self.assertRaisesRegex(ToolError, "requires -s review first"):
            call("add", title="Done immediately", description="x", status="done")
        task = call("add", title="Explore sync", status="backlog")

        self.assertEqual(task["status"], "backlog")
        self.assertEqual(task["description"], "This ticket needs refining.")

    def test_review_verdict_is_required_and_complete(self):
        call("add", title="Review", description="x", ac=["One"])
        call("edit", id="1", status="review")
        os.environ["CHITTY_ACTOR"] = "reviewer"
        before = call("show", id="1")
        with self.assertRaisesRegex(ToolError, "missing 1"):
            call("edit", id="1", status="done", note="Reviewed: ready.")
        self.assertEqual(call("show", id="1"), before)
        completed = call("edit", id="1", status="done", note="Reviewed: ready.\n1: pass - complete")
        self.assertEqual(completed["status"], "done")

    def test_errors_reach_the_client(self):
        with self.assertRaisesRegex(ToolError, "no task TASK-9"):
            call("show", id="9")
        with self.assertRaisesRegex(ToolError, "nothing to change"):
            call("edit", id="9")
        call("add", title="Review", description="x")
        call("edit", id="1", status="review")
        with self.assertRaisesRegex(ToolError, "review → doing requires --note"):
            call("edit", id="1", status="doing")

    def test_cross_branch_write_error_matches_the_cli(self):
        def git(*args: str) -> None:
            subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True)

        commit_seconds = 0

        def commit(message: str) -> None:
            nonlocal commit_seconds
            commit_seconds += 1
            environment = {
                **os.environ,
                "GIT_AUTHOR_DATE": f"2026-10-23T00:00:{commit_seconds:02}+00:00",
                "GIT_COMMITTER_DATE": f"2026-10-23T00:00:{commit_seconds:02}+00:00",
            }
            git("add", "--all")
            subprocess.run(
                ["git", "commit", "--quiet", "-m", message],
                cwd=self.root,
                check=True,
                capture_output=True,
                env=environment,
            )

        git("init", "--quiet")
        git("config", "user.email", "test@example.com")
        git("config", "user.name", "Test")
        git("branch", "-M", "main")
        call("add", title="Task", description="x")
        commit("main task")
        git("checkout", "--quiet", "-b", "task-1")
        path = self.root / "chitty/tasks/TASK-1--task.md"
        path.write_text(path.read_text().replace("status: todo", "status: doing"))
        commit("claim task")
        git("checkout", "--quiet", "main")

        with self.assertRaisesRegex(ToolError, "task-1"):
            call("note", id="1", text="Blocked.")

    def test_guide_resource(self):
        server = create_server(Path.cwd())
        contents = asyncio.run(server.read_resource("chitty://guide"))
        self.assertEqual([c.content for c in contents], [repository_guide(Path.cwd())])  # type: ignore[union-attr]
        self.assertEqual(server.instructions, repository_guide(Path.cwd()))
