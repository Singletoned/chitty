import asyncio
import io
import json
import os
import stat
import subprocess
import sys
import tomllib
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch
from uuid import UUID

from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import CallToolResult

from chitty import store
from chitty.config import CHITTY_VERSION
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.inbox import suggest
from chitty.mcp import create_server
from chitty.run import _record_usage, run_loop
from chitty.store import Repo, guide, next_action, ticket_action
from tests.test_cli import CliTestCase


class TestNext(CliTestCase):
    def install_fake_pi(self, body: str) -> None:
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir(exist_ok=True)
        fake.write_text("#!" + sys.executable + "\n" + body)
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        environment = patch.dict(
            os.environ, {"PATH": f"{fake.parent}:{os.environ.get('PATH', '')}"}
        )
        environment.start()
        self.addCleanup(environment.stop)

    def add(self, title: str, *, status: str = "todo", **fields: object) -> str:
        args = ["add", title, "-d", "Description.", "-s", status]
        if priority := fields.get("priority"):
            args.extend(["--priority", str(priority)])
        labels = fields.get("labels", [])
        assert isinstance(labels, list)
        for label in labels:
            args.extend(["-l", str(label)])
        if owner := fields.get("owner"):
            args.extend(["--owner", str(owner)])
        depends_on = fields.get("depends_on", [])
        assert isinstance(depends_on, list)
        for dependency in depends_on:
            args.extend(["--depends-on", str(dependency)])
        context = fields.get("context")
        if context:
            args.extend(["-c", str(context)])
        return self.json(*args)["id"]

    def test_selection_order_and_exclusions(self):
        cases = (
            (
                "review before all work",
                (("Todo", {}), ("Review", {"status": "review"})),
                ("review", "TASK-2"),
            ),
            (
                "doing before todo",
                (("Todo", {}), ("Doing", {"status": "doing"})),
                ("work", "TASK-2"),
            ),
            (
                "bug before higher priority",
                (("High", {"priority": "high"}), ("Bug", {"labels": ["bug"], "priority": "low"})),
                ("work", "TASK-2"),
            ),
            (
                "status before bug",
                (("Bug", {"labels": ["bug"]}), ("Review", {"status": "review"})),
                ("review", "TASK-2"),
            ),
            (
                "priority within bugs",
                (
                    ("Bug low", {"labels": ["bug"], "priority": "low"}),
                    ("Bug high", {"labels": ["bug"], "priority": "high"}),
                ),
                ("work", "TASK-2"),
            ),
            (
                "priority before identifier",
                (("Low", {"priority": "low"}), ("High", {"priority": "high"})),
                ("work", "TASK-2"),
            ),
            (
                "unset priority before low",
                (("Low", {"priority": "low"}), ("Unset", {})),
                ("work", "TASK-2"),
            ),
            (
                "medium priority before unset",
                (("Unset", {}), ("Medium", {"priority": "medium"})),
                ("work", "TASK-2"),
            ),
        )
        for name, tasks, expected in cases:
            with self.subTest(name):
                try:
                    for title, fields in tasks:
                        options = dict(fields)
                        status = options.pop("status", "todo")
                        assert isinstance(status, str)
                        self.add(title, status=status, **options)
                    action = next_action(Repo.open(self.root))
                    self.assertEqual((action.mode, str(action.id)), expected)
                finally:
                    for path in (self.root / "chitty/tasks").glob("*.md"):
                        path.unlink()

    def test_configured_job_order_and_omitted_status(self):
        self.add("Review", status="review")
        todo = self.add("Todo")
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                "autocommit = false", 'job_order = ["todo", "review"]\nautocommit = false'
            )
        )
        self.assertEqual(str(next_action(Repo.open(self.root)).id), todo)
        config.write_text(config.read_text().replace('["todo", "review"]', '["todo"]'))
        for path in (self.root / "chitty/tasks").glob("*.md"):
            if path.name.startswith(f"{todo}--"):
                path.unlink()
        with self.assertRaisesRegex(ChittyError, "no next ticket"):
            next_action(Repo.open(self.root))

    def test_numeric_id_ordering_and_unmet_doing_dependency(self):
        for number in range(1, 13):
            self.add(f"Task {number}", status="blocked" if number < 9 else "todo")
        first = next_action(Repo.open(self.root))
        self.assertEqual(str(first.id), "TASK-9")
        dependency = self.add("Dependency")
        doing = self.add("Started", status="doing", depends_on=[dependency])
        self.assertEqual(str(next_action(Repo.open(self.root)).id), "TASK-14")
        self.assertEqual(doing, "TASK-14")

    def test_tie_breaks_across_contexts_by_task_id(self):
        config = self.root / "chitty.toml"
        config.write_text(config.read_text() + '\n[contexts.alpha]\nprefix = "ALPHA"\n')
        self.add("Task")
        self.add("Alpha", context="alpha")
        self.assertEqual(str(next_action(Repo.open(self.root)).id), "ALPHA-1")

    def test_selection_excludes_each_ineligible_ticket(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("[contexts.tasks]", "review = false\n\n[contexts.tasks]")
        )
        cases = (
            ("backlog", {"status": "backlog"}),
            ("blocked", {"status": "blocked"}),
            ("done", {"status": "done"}),
            ("human context", {"context": "human"}),
            ("human owner", {"owner": "human"}),
        )
        for title, fields in cases:
            with self.subTest(title):
                fallback = self.add("Fallback")
                self.add(title, **fields)
                self.assertEqual(str(next_action(Repo.open(self.root)).id), fallback)
                for path in (self.root / "chitty").glob("*/*.md"):
                    path.unlink()
        dependency = self.add("Unfinished", status="blocked")
        fallback = self.add("Fallback")
        self.add("Waiting", depends_on=[dependency])
        self.assertEqual(str(next_action(Repo.open(self.root)).id), fallback)
        for path in (self.root / "chitty/tasks").glob("*.md"):
            path.unlink()
        completed = self.add("Complete", status="done")
        ready = self.add("Ready", depends_on=[completed])
        self.assertEqual(str(next_action(Repo.open(self.root)).id), ready)
        for path in (self.root / "chitty/tasks").glob("*.md"):
            path.unlink()
        archived = self.add("Archived dependency")
        Repo.open(self.root).archive(Repo.open(self.root).resolve(archived))
        ready = self.add("Ready after archive", depends_on=[archived])
        self.assertEqual(str(next_action(Repo.open(self.root)).id), ready)

    def test_unselected_owner_dependency_influences_ranking(self):
        dependency = self.add("Dependency", priority="low")
        self.add("Agent-owned", owner="agent", priority="high", depends_on=[dependency])
        self.add("Ready", priority="medium")
        self.assertEqual(str(next_action(Repo.open(self.root)).id), dependency)

    def test_todo_dependency_must_be_done_on_main(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
        )
        dependency = self.add("Dependency")
        waiting = self.add("Waiting", depends_on=[dependency])
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "test")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        self.git("branch", "task-1")
        self.git("checkout", "--quiet", "task-1")
        self.run_cli("edit", dependency, "-s", "done")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "finish dependency")
        self.git("checkout", "--quiet", "main")

        with self.assertRaisesRegex(ChittyError, "no next ticket"):
            next_action(Repo.open(self.root))

        self.git("merge", "--quiet", "task-1")
        self.git("branch", "-D", "task-1")
        self.assertEqual(str(next_action(Repo.open(self.root)).id), waiting)

        self.git("checkout", "--quiet", "-b", "task-1")
        self.run_cli("edit", dependency, "--title", "Renamed dependency")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "rename dependency")
        self.git("checkout", "--quiet", "main")
        self.git("merge", "--quiet", "task-1")
        self.git("branch", "-D", "task-1")
        self.assertEqual(str(next_action(Repo.open(self.root)).id), waiting)

    def commit_done_tickets_on_main(self, count: int) -> list[str]:
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
        )
        done = [self.add(f"Done {number}", status="done") for number in range(count)]
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "test")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        return done

    def test_dependency_check_parses_only_the_dependency(self):
        done = self.commit_done_tickets_on_main(10)
        repo = Repo.open(self.root)
        dependency_id = TaskId.parse(done[3])
        dependency = repo.find(dependency_id)
        with patch("chitty.store.parse", wraps=store.parse) as counted:
            self.assertTrue(store._dependency_is_done(repo, dependency_id, dependency))
        self.assertEqual(counted.call_count, 1)

    def test_malformed_other_ticket_on_main_does_not_break_a_dependency(self):
        done = self.commit_done_tickets_on_main(2)
        other = next((self.root / "chitty/tasks").glob(f"{done[1]}--*.md"))
        good = other.read_text()
        repo = Repo.open(self.root)
        dependency_id = TaskId.parse(done[0])
        dependency = repo.find(dependency_id)
        other.write_text("---\ntitle: [unclosed\n---\n")
        self.git("commit", "--quiet", "--all", "-m", "break another ticket")
        other.write_text(good)
        self.assertTrue(store._dependency_is_done(repo, dependency_id, dependency))

    def test_unmerged_archive_does_not_complete_dependency(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
        )
        dependency = self.add("Dependency", status="blocked")
        waiting = self.add("Waiting", depends_on=[dependency])
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "test")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        self.git("branch", "task-1")
        self.git("checkout", "--quiet", "task-1")
        self.run_cli("edit", dependency, "-s", "done")
        self.run_cli("archive", dependency)
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "archive dependency")
        self.git("checkout", "--quiet", "main")
        with self.assertRaisesRegex(ChittyError, "no next ticket"):
            next_action(Repo.open(self.root))
        self.git("merge", "--quiet", "task-1")
        self.git("branch", "-D", "task-1")
        self.assertEqual(str(next_action(Repo.open(self.root)).id), waiting)

    def test_no_main_keeps_dependency_behavior_and_human_context_works(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
        )
        dependency = self.add("Dependency", status="done")
        waiting = self.add("Waiting", depends_on=[dependency])
        human_dependency = self.add("Human dependency", context="human", status="done")
        human_waiting = self.add("Human waiting", depends_on=[human_dependency])
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "test")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        self.assertEqual(str(next_action(Repo.open(self.root)).id), waiting)
        self.assertNotEqual(waiting, human_waiting)

    def test_dependencies_human_and_ids(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("[contexts.tasks]", "review = false\n\n[contexts.tasks]")
        )
        completed = self.add("Complete", status="done")
        ready = self.add("Ready", depends_on=[completed])
        dangling = self.add("Blocked")
        path = self.root / "chitty/tasks" / f"{dangling}--blocked.md"
        path.write_text(path.read_text().replace("created:", "depends_on:\n  - TASK-99\ncreated:"))
        self.add("Human context", context="human")
        self.add("Human owner", owner="human")
        self.assertEqual(str(next_action(Repo.open(self.root)).id), ready)

    def test_cli_and_mcp_return_the_same_action(self):
        self.add("Todo")
        cli = self.json("next")
        result = asyncio.run(create_server(Path.cwd()).call_tool("next", {}))
        assert isinstance(result, CallToolResult)
        content = result.structured_content
        assert content is not None
        self.assertEqual(content.get("result", content), cli)

    def test_explicit_ticket_action_validates_status_and_dependencies(self):
        cases = (
            ("blocked", {"status": "blocked"}, "status is blocked"),
            ("human owner", {"owner": "human"}, "owner is human"),
        )
        for title, fields, message in cases:
            with self.subTest(title):
                task_id = self.add(title, **fields)
                with self.assertRaisesRegex(ChittyError, message):
                    ticket_action(Repo.open(self.root), Repo.open(self.root).resolve(task_id))
                path = self.root / "chitty/tasks" / f"{task_id}--{title.lower().replace(' ', '-')}"
                path = path.with_suffix(".md")
                path.unlink()
        human_ticket = self.add("Human ticket", context="human")
        with self.assertRaisesRegex(ChittyError, "human ticket"):
            ticket_action(Repo.open(self.root), Repo.open(self.root).resolve(human_ticket))
        dependency = self.add("Unfinished", status="blocked")
        waiting = self.add("Waiting", depends_on=[dependency])
        with self.assertRaisesRegex(ChittyError, "unfinished dependencies"):
            ticket_action(Repo.open(self.root), Repo.open(self.root).resolve(waiting))
        repo = Repo.open(self.root)
        archived = self.add("Archived")
        repo.archive(repo.resolve(archived))
        with self.assertRaisesRegex(ChittyError, "archived"):
            ticket_action(repo, repo.resolve(archived))
        with self.assertRaisesRegex(ChittyError, "unknown ticket"):
            ticket_action(repo, repo.resolve("99"))

    def test_run_help_describes_explicit_ticket(self):
        result = self.run_cli("run", "--help")
        self.assertIn("--ticket ID", result.stdout)
        self.assertIn("or the one named by --ticket", result.stdout)

    def test_next_explains_empty_queue_on_stderr(self):
        first = self.add("First blocker", status="blocked")
        second = self.add("Second blocker", status="planning")
        self.add("Waiting one", depends_on=[first, second])
        self.add("Waiting two", depends_on=[first])
        self.add("Human", owner="human")
        self.add("Untestable", owner="untestable")
        expected = (
            "no next ticket for --mode work\n"
            f"2 waiting: {first} (blocked) blocks 2, {second} (planning) blocks 1\n"
            "1 human, 1 untestable\n"
        )
        for extra in ((), ("--json",)):
            result = self.run_cli("next", "--mode", "work", *extra, exit_code=3)
            self.assertEqual(result.stdout, "")
            self.assertEqual(result.stderr, expected)

    def test_next_output_and_empty_queue(self):
        for number in range(1, 12):
            self.add(f"Blocked {number}", status="blocked")
        self.add("Todo")
        self.assertEqual(self.run_cli("next").stdout, "work TASK-12\n")
        self.assertEqual(
            self.run_cli("next", "--json").stdout, '{\n  "mode": "work",\n  "id": "TASK-12"\n}\n'
        )
        for path in (self.root / "chitty/tasks").glob("*.md"):
            path.unlink()
        # An idle queue is not an error, so it gets no `Error:` prefix.
        result = self.run_cli("next", exit_code=3)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "no next ticket\n")
        result = self.run_cli("next", "--json", exit_code=3)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "no next ticket\n")
        with self.assertRaisesRegex(ToolError, "no next ticket"):
            asyncio.run(create_server(Path.cwd()).call_tool("next", {}))

    def test_next_mode_selects_only_its_own_tickets(self):
        self.add("Todo")
        review = self.add("Review", status="review")
        doing = self.add("Doing", status="doing")
        self.assertEqual(self.run_cli("next").stdout, f"review {review}\n")
        self.assertEqual(self.run_cli("next", "--mode", "review").stdout, f"review {review}\n")
        self.assertEqual(self.run_cli("next", "--mode", "work").stdout, f"work {doing}\n")
        self.assertEqual(self.json("next", "--mode", "work"), {"mode": "work", "id": doing})
        self.assertIn("'work'", self.run_cli("next", "--mode", "other", exit_code=2).stderr)

        # A bad reference on a ticket in the other mode does not stop this mode.
        path = next((self.root / "chitty/tasks").glob(f"{review}--*.md"))
        path.write_text(
            path.read_text().replace(
                "status: review\n", "status: review\ndepends_on:\n  - TASK-99\n"
            )
        )
        self.assertEqual(self.run_cli("next").stdout, f"review {review}\n")
        self.assertEqual(self.run_cli("next", "--mode", "work").stdout, f"work {doing}\n")
        path.unlink()

        result = self.run_cli("next", "--mode", "review", exit_code=3)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "no next ticket for --mode review\n")

    def test_next_repeated_modes_include_both_modes(self):
        todo = self.add("Todo")
        review = self.add("Review", status="review")
        self.assertEqual(
            self.run_cli("next", "--mode", "review", "--mode", "work").stdout,
            f"review {review}\n",
        )
        self.assertEqual(self.run_cli("next", "--mode", "work").stdout, f"work {todo}\n")
        for path in (self.root / "chitty/tasks").glob("*.md"):
            path.unlink()
        result = self.run_cli("next", "--mode", "review", "--mode", "work", exit_code=3)
        self.assertEqual(result.stderr, "no next ticket for --mode review or work\n")

    def test_owner_filter_reserves_work_and_review(self):
        unowned = self.add("Unowned")
        opus_todo = self.add("Opus todo", owner="opus")
        opus_review = self.add("Opus review", status="review", owner="opus")
        self.assertEqual(self.run_cli("next").stdout, f"work {unowned}\n")
        self.assertEqual(self.run_cli("next", "--mode", "work").stdout, f"work {unowned}\n")
        self.assertEqual(self.run_cli("next", "--owner", "opus").stdout, f"review {opus_review}\n")
        self.assertEqual(
            self.run_cli("next", "--owner", "opus", "--mode", "work").stdout,
            f"work {opus_todo}\n",
        )
        result = asyncio.run(create_server(Path.cwd()).call_tool("next", {"owner": "opus"}))
        assert isinstance(result, CallToolResult)
        self.assertEqual(
            result.structured_content.get("result", result.structured_content),
            {
                "mode": "review",
                "id": opus_review,
            },
        )

    def test_run_owner_refusals_happen_before_preflight(self):
        for args, message in (
            (("--owner", "human"), "human or empty"),
            (("--owner", ""), "human or empty"),
            (("--ticket", "1", "--owner", "opus"), "--ticket"),
        ):
            with self.subTest(args=args):
                result = self.run_cli("run", *args, exit_code=1)
                self.assertIn(message, result.stderr)

    def test_run_explicit_ticket_accepts_agent_owner_but_not_human(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(
                'agent_command = "pi --chitty-{mode} {id}"',
                'agent_command = "fake {mode} {id}"',
            )
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        opus = self.add("Opus work", owner="opus")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")

        fake = self.root / "bin" / "fake"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import subprocess, sys\n"
            "from pathlib import Path\n"
            "path = next(Path('chitty/tasks').glob(sys.argv[2] + '--*.md'))\n"
            "path.write_text(path.read_text().replace('status: doing', 'status: blocked'))\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'agent'], "
            "check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{old_path}"
        try:
            result = self.run_cli("run", "--ticket", opus)
        finally:
            os.environ["PATH"] = old_path
        self.assertEqual(result.stdout, f"{opus}: doing → blocked\n")

        human = self.add("Human work", owner="human")
        result = self.run_cli("run", "--ticket", human, exit_code=1)
        self.assertIn("owner is human", result.stderr)

    def test_run_mode_selects_only_its_own_tickets_and_is_not_forwarded(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(
                'agent_command = "pi --chitty-{mode} {id}"', 'agent_command = "fake {mode} {id}"'
            )
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        todo = self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "fake"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import subprocess, sys\n"
            "from pathlib import Path\n"
            "Path('invocation').write_text(' '.join(sys.argv[1:]))\n"
            "path = next(Path('chitty/tasks').glob(sys.argv[2] + '--*.md'))\n"
            "text = path.read_text()\n"
            "for status in ('doing', 'review'):\n"
            "    text = text.replace(f'status: {status}\\n', 'status: blocked\\n')\n"
            "path.write_text(text)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-am', 'agent'], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{old_path}"
        try:
            idle = self.run_cli("run", "--mode", "review", exit_code=3)
            self.assertEqual(idle.stdout, "")
            self.assertEqual(idle.stderr.splitlines()[-1], "no next ticket for --mode review")

            review = self.add("Review", status="review")
            self.git("add", "--all")
            self.git("commit", "--quiet", "-m", "review")
            self.git("branch", review.lower())
            worked = self.run_cli("run", "--mode", "work", "--", "--forwarded")
            self.assertEqual(worked.stdout, f"{todo}: doing → blocked\n")
            invocation = (self.root / f".worktrees/{todo.lower()}/invocation").read_text()
            self.assertEqual(invocation, f"work {todo} --forwarded")

            self.add("Another todo")  # `autocommit` commits it on `main`.
            reviewed = self.run_cli("run", "--mode", "review", "--", "--forwarded")
            self.assertEqual(reviewed.stdout, f"{review}: review → blocked\n")
            invocation = (self.root / f".worktrees/{review.lower()}/invocation").read_text()
            self.assertEqual(invocation, f"review {review} --forwarded")

            idle = self.run_cli("run", "--mode", "review", exit_code=3)
            self.assertEqual(idle.stdout, "")
            self.assertEqual(idle.stderr.splitlines()[-1], "no next ticket for --mode review")
        finally:
            os.environ["PATH"] = old_path

    def test_run_repeated_modes_selects_available_work(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(
                'agent_command = "pi --chitty-{mode} {id}"', 'agent_command = "fake {mode} {id}"'
            )
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        todo = self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "fake"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import subprocess, sys\n"
            "from pathlib import Path\n"
            "path = next(Path('chitty/tasks').glob(sys.argv[2] + '--*.md'))\n"
            "path.write_text(path.read_text().replace('status: doing\\n', 'status: blocked\\n'))\n"
            "subprocess.run(['git', 'commit', '--quiet', '-am', 'agent'], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        try:
            result = self.run_cli("run", "--mode", "review", "--mode", "work")
        finally:
            os.environ["PATH"] = previous
        self.assertEqual(result.stdout, f"{todo}: doing → blocked\n")

    def test_run_loop_forwards_every_mode(self):
        with (
            patch("chitty.run.Path.is_file", return_value=True),
            patch(
                "chitty.run.subprocess.run", return_value=subprocess.CompletedProcess([], 1)
            ) as run,
        ):
            self.assertEqual(run_loop(("--mode", "review", "--mode", "work")), 1)
        self.assertEqual(run.call_args.args[0][-4:], ["--mode", "review", "--mode", "work"])

    def test_run_overlaps_one_worker_and_one_reviewer(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(
                'agent_command = "pi --chitty-{mode} {id}"',
                'agent_command = "fake-agent {mode} {id}"',
            )
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        exclude = self.root / ".git" / "info" / "exclude"
        exclude.write_text(exclude.read_text() + "\n/bin/\n")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        worker_id = self.add("Work")
        reviewer_id = self.add("Review", status="review")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        self.git("branch", reviewer_id.lower())

        fake = self.root / "bin" / "fake-agent"
        fake.parent.mkdir()
        chitty = str(Path(sys.executable).parent / "chitty")
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, pathlib, subprocess, sys\n"
            "root = pathlib.Path.cwd()\n"
            "mode, ticket = sys.argv[1:3]\n"
            f"chitty = {chitty!r}\n"
            "if mode == 'work':\n"
            "    subprocess.run([chitty, 'run', '--mode', 'review'], check=True,\n"
            "                    stdout=subprocess.DEVNULL)\n"
            "    command = [chitty, 'edit', ticket, '--status', 'blocked',\n"
            "               '--note', 'worker finished']\n"
            "else:\n"
            "    command = [chitty, 'edit', ticket, '--status', 'done',\n"
            "               '--note', 'Reviewed: overlap test']\n"
            "subprocess.run(command, check=True, stdout=subprocess.DEVNULL)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        self.addCleanup(
            self.git,
            "worktree",
            "remove",
            "--force",
            str(self.root / ".worktrees" / worker_id.lower()),
        )
        reviewer_worktree = self.root / ".worktrees" / reviewer_id.lower()
        self.addCleanup(
            lambda: (
                self.git("worktree", "remove", "--force", str(reviewer_worktree))
                if reviewer_worktree.exists()
                else None
            )
        )
        previous_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous_path}"
        try:
            result = self.run_cli("run", "--mode", "work")
        finally:
            os.environ["PATH"] = previous_path

        self.assertEqual(result.stdout, f"{worker_id}: doing → blocked\n")
        worker = self.root / ".worktrees" / worker_id.lower()
        self.assertTrue(worker.exists())
        worker_task = Repo.open(worker).find(Repo.open(worker).resolve(worker_id)).task
        review_task = Repo.open(self.root).find(Repo.open(self.root).resolve(reviewer_id)).task
        self.assertEqual(worker_task.frontmatter.status, "blocked")
        self.assertEqual(review_task.frontmatter.status, "done")
        worker_history = worker_task.section("History") or ""
        review_history = review_task.section("History") or ""
        worker_actors = {
            line.split()[2]
            for line in worker_history.splitlines()
            if "todo → doing" in line or "doing → blocked" in line
        }
        review_actors = {
            line.split()[2] for line in review_history.splitlines() if "review → done" in line
        }
        self.assertEqual(len(worker_actors), 1)
        self.assertEqual(len(review_actors), 1)
        self.assertNotEqual(worker_actors, review_actors)

    def test_run_refuses_mode_with_ticket_before_anything_else(self):
        # Outside Git, so any later step would fail with a different error.
        self.add("Todo")
        result = self.run_cli("run", "--mode", "work", "--ticket", "1", exit_code=1)
        self.assertIn("--mode cannot be used with --ticket", result.stderr)
        self.assertEqual(list(self.root.glob(".worktrees")), [])

    def test_run_uses_committed_change_from_ticket_worktree(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        worker = self.tmp / "ticket-worktree"
        self.git("worktree", "add", "--quiet", "-b", "task-1", str(worker))
        self.addCleanup(self.git, "worktree", "remove", "--force", str(worker))
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, pathlib, subprocess, time\n"
            "assert pathlib.Path.cwd() == pathlib.Path(os.environ['WORKER'])\n"
            "path = pathlib.Path(os.environ['WORKER']) / 'chitty/tasks/TASK-1--todo.md'\n"
            "path.write_text(path.read_text().replace('status: doing', 'status: blocked'))\n"
            "time.sleep(1)\n"
            "subprocess.run(['git', 'add', str(path)], cwd=os.environ['WORKER'], check=True)\n"
            "subprocess.run(\n"
            "    ['git', 'commit', '--quiet', '-m', 'worker change'],\n"
            "    cwd=os.environ['WORKER'], check=True,\n"
            ")\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{old_path}"
        os.environ["WORKER"] = str(worker)
        try:
            result = self.run_cli("run")
        finally:
            os.environ["PATH"] = old_path
            os.environ.pop("WORKER", None)
        self.assertEqual(result.stdout, "TASK-1: doing → blocked\n")
        self.assertEqual(self.git("-C", str(worker), "branch", "--show-current").strip(), "task-1")
        self.assertIn(
            "status: todo",
            (self.root / "chitty/tasks/TASK-1--todo.md").read_text(),
        )
        self.assertIn("not landed TASK-1:", result.stderr)
        self.assertIn("status: blocked", self.git("show", "task-1:chitty/tasks/TASK-1--todo.md"))

    def test_run_reports_success_when_agent_merges_and_removes_worktree(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        exclude = self.root / ".git" / "info" / "exclude"
        exclude.write_text(exclude.read_text() + "\n/bin/\n")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        worker = self.root / ".worktrees" / "task-1"
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, pathlib, subprocess\n"
            "worker = pathlib.Path.cwd()\n"
            "path = worker / 'chitty/tasks/TASK-1--todo.md'\n"
            "path.write_text(path.read_text().replace('status: doing', 'status: done'))\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'finish'], check=True)\n"
            "main = pathlib.Path(os.environ['MAIN'])\n"
            "(main / 'main-change.txt').write_text('new main commit\\n')\n"
            "subprocess.run(['git', '-C', str(main), 'add', 'main-change.txt'], check=True)\n"
            "subprocess.run(['git', '-C', str(main), 'commit', '--quiet', "
            "'-m', 'move main'], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        os.environ["MAIN"] = str(self.root)
        try:
            result = self.run_cli("run")
        finally:
            os.environ["PATH"] = previous
            os.environ.pop("MAIN", None)
        self.assertEqual(result.stdout, "TASK-1: doing → done\n")
        self.assertFalse(worker.exists())
        self.assertEqual(self.git("branch", "--list", "task-1"), "")
        self.assertEqual((self.root / "main-change.txt").read_text(), "new main commit\n")

    def test_run_reports_status_when_agent_removes_worktree_but_keeps_branch(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Work")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, pathlib, subprocess, sys\n"
            "worker = pathlib.Path.cwd()\n"
            "path = next((worker / 'chitty/tasks').glob(sys.argv[2] + '--*.md'))\n"
            "status = os.environ['TARGET_STATUS']\n"
            "text = path.read_text().replace('status: doing', f'status: {status}')\n"
            "text = text.replace('status: review', f'status: {status}')\n"
            "path.write_text(text)\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'finish'], check=True)\n"
            "subprocess.run([\n"
            "    'git', '-C', os.environ['MAIN'], 'worktree', 'remove', '--force', str(worker)\n"
            "], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        os.environ["MAIN"] = str(self.root)
        os.environ["TARGET_STATUS"] = "blocked"
        try:
            result = self.run_cli("run")
        finally:
            os.environ["PATH"] = previous
            os.environ.pop("MAIN", None)
            os.environ.pop("TARGET_STATUS", None)
        self.assertEqual(result.stdout, "TASK-1: doing → blocked\n")

        self.add("Review", status="review")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "review")
        self.git("branch", "task-2")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        os.environ["MAIN"] = str(self.root)
        os.environ["TARGET_STATUS"] = "done"
        try:
            result = self.run_cli("run")
        finally:
            os.environ["PATH"] = previous
            os.environ.pop("MAIN", None)
            os.environ.pop("TARGET_STATUS", None)
        self.assertEqual(result.stdout, "TASK-2: review → done\n")

    def test_run_rejects_lost_ticket_when_worktree_and_branch_are_removed(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Work")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, pathlib, subprocess\n"
            "main = pathlib.Path(os.environ['MAIN'])\n"
            "worker = pathlib.Path.cwd()\n"
            "branch = subprocess.check_output(\n"
            "    ['git', 'branch', '--show-current'], text=True\n"
            ").strip()\n"
            "subprocess.run([\n"
            "    'git', '-C', str(main), 'worktree', 'remove', '--force', str(worker)\n"
            "], check=True)\n"
            "subprocess.run(['git', '-C', str(main), 'branch', '-D', branch], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        os.environ["MAIN"] = str(self.root)
        try:
            result = self.run_cli("run", exit_code=1)
        finally:
            os.environ["PATH"] = previous
            os.environ.pop("MAIN", None)
        self.assertIn("TASK-1", result.stderr)
        self.assertIn("worktree and branch were removed", result.stderr)

        self.add("Review", status="review")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "review")
        self.git("branch", "task-2")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        os.environ["MAIN"] = str(self.root)
        try:
            result = self.run_cli("run", exit_code=1)
        finally:
            os.environ["PATH"] = previous
            os.environ.pop("MAIN", None)
        self.assertIn("TASK-2", result.stderr)
        self.assertIn("worktree and branch were removed", result.stderr)

    def test_run_uses_runner_chitty_and_drops_usage_file(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(
                'agent_command = "pi --chitty-{mode} {id}"',
                'agent_command = "fake-agent {mode} {id}"',
            )
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        exclude = self.root / ".git" / "info" / "exclude"
        exclude.write_text(exclude.read_text() + "\n/bin/\n")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")

        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        report = self.tmp / "agent-environment.json"
        fake_chitty = bin_dir / "chitty"
        fake_chitty.write_text(
            "#!" + sys.executable + "\n"
            "import pathlib, sys\n"
            f"pathlib.Path({str(report)!r}).write_text('fake chitty')\n"
            "sys.exit(99)\n"
        )
        fake_chitty.chmod(fake_chitty.stat().st_mode | stat.S_IXUSR)
        agent = bin_dir / "fake-agent"
        runner_chitty = Path(sys.executable).parent / "chitty"
        agent.write_text(
            "#!" + sys.executable + "\n"
            "import json, os, pathlib, shutil, subprocess, sys\n"
            f"report = pathlib.Path({str(report)!r})\n"
            "report.write_text(json.dumps({\n"
            "    'chitty': os.path.realpath(shutil.which('chitty')),\n"
            "    'usage_file': os.environ.get('CHITTY_USAGE_FILE'),\n"
            "}))\n"
            "task = next(pathlib.Path('chitty/tasks').glob('TASK-1--*.md'))\n"
            "task.write_text(task.read_text().replace('status: doing', 'status: done'))\n"
            "subprocess.run(['git', 'add', str(task)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'agent'], "
            "check=True)\n"
        )
        agent.chmod(agent.stat().st_mode | stat.S_IXUSR)
        previous = {key: os.environ.get(key) for key in ("PATH", "CHITTY_USAGE_FILE")}
        os.environ["PATH"] = f"{bin_dir}:{os.environ.get('PATH', '')}"
        os.environ["CHITTY_USAGE_FILE"] = "/parent/usage.jsonl"
        try:
            result = self.run_cli("run")
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
        self.assertEqual(result.stdout, "TASK-1: doing → done\n")
        environment = json.loads(report.read_text())
        self.assertEqual(environment["chitty"], str(runner_chitty.resolve()))
        self.assertIsNone(environment["usage_file"])

    def test_run_inherits_stdin(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import sys\n"
            "assert sys.stdin.read() == 'inherited input\\n'\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        command = [str(Path(sys.executable).parent / "chitty"), "run"]
        environment = os.environ | {"PATH": f"{fake.parent}:{os.environ.get('PATH', '')}"}
        result = subprocess.run(
            command,
            cwd=self.root,
            env=environment,
            input="inherited input\n",
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 1)
        self.assertIn("TASK-1 left at todo", result.stderr)

    def test_run_refreshes_setup_before_starting_pi(self):
        self.add("Todo")
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "base")
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace(CHITTY_VERSION, "0.0.0"))
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "stale setup")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        seen = self.tmp / "seen-version"
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, pathlib, tomllib\n"
            "config = tomllib.loads(pathlib.Path('chitty.toml').read_text())\n"
            "pathlib.Path(os.environ['SEEN']).write_text(config['chitty_version'])\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        old_path = os.environ.get("PATH", "")
        os.environ.update(PATH=f"{fake.parent}:{old_path}", SEEN=str(seen))
        try:
            result = self.run_cli("run", exit_code=1)
        finally:
            os.environ["PATH"] = old_path
            os.environ.pop("SEEN", None)

        self.assertEqual(seen.read_text(), CHITTY_VERSION)
        self.assertIn(str(config), result.stderr)
        self.assertNotIn("re-run `chitty init`", result.stderr)
        self.assertIn(
            "chitty: upgrade repository setup",
            self.git("log", "-3", "--format=%s"),
        )
        changed = self.git("show", "--format=", "--name-only", "HEAD").splitlines()
        self.assertTrue(
            set(changed)
            <= {
                "chitty.toml",
                "AGENTS.md",
                ".gitignore",
                "CLAUDE.md",
                "chitty/tasks/TASK-1--todo.md",
            }
        )

    def test_run_stops_before_pi_when_refresh_fails_or_setup_is_dirty(self):
        self.add("Todo")
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure")
        self.run_cli("init")
        (self.root / "AGENTS.md").write_text("# Agents\n")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "base")
        marker = self.tmp / "pi-started"
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, pathlib\npathlib.Path(os.environ['MARKER']).touch()\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        old_path = os.environ.get("PATH", "")
        os.environ.update(PATH=f"{fake.parent}:{old_path}", MARKER=str(marker))
        try:
            config = self.root / "chitty.toml"
            config.write_text(config.read_text().replace(CHITTY_VERSION, "99.0.0"))
            self.git("add", "chitty.toml")
            self.git("commit", "--quiet", "-m", "newer setup")
            newer = self.run_cli("run", exit_code=1)
            self.assertIn("needs Chitty 99.0.0 or later", newer.stderr)
            self.assertFalse(marker.exists())
            config.write_text(config.read_text().replace("99.0.0", CHITTY_VERSION))
            self.git("add", "chitty.toml")
            self.git("commit", "--quiet", "-m", "current setup")
            agents = self.root / "AGENTS.md"
            agents.write_text(agents.read_text() + "local edit\n")
            dirty = self.run_cli("run", exit_code=1)
            self.assertIn("AGENTS.md", dirty.stderr)
            self.assertFalse(marker.exists())
            self.assertIn("local edit", agents.read_text())
            self.assertIn(" M AGENTS.md", self.git("status", "--short"))
        finally:
            os.environ["PATH"] = old_path
            os.environ.pop("MARKER", None)

    def test_run_refresh_is_silent_when_current_or_in_a_worktree(self):
        self.add("Todo")
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure")
        self.run_cli("init")
        self.git("add", "--all")
        self.git("commit", "--allow-empty", "--quiet", "-m", "base")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text("#!" + sys.executable + "\n")
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{old_path}"
        try:
            before = self.git("rev-parse", "HEAD")
            current = self.run_cli("run", exit_code=1)
            self.assertEqual(self.git("rev-parse", "HEAD"), before)
            self.assertNotIn("setup", current.stderr)
            worktree = self.tmp / "worktree"
            self.git("worktree", "add", "--quiet", "-b", "worker", str(worktree))
            self.addCleanup(self.git, "worktree", "remove", "--force", str(worktree))
            previous = Path.cwd()
            os.chdir(worktree)
            try:
                linked = self.run_cli("run", exit_code=1)
            finally:
                os.chdir(previous)
            self.assertEqual(self.git("rev-parse", "HEAD"), before)
            self.assertNotIn("setup", linked.stderr)
        finally:
            os.environ["PATH"] = old_path

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        ).stdout

    def test_run_reports_all_missing_preflight_settings_together(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace("autocommit = false", "autocommit = true")
            .replace('check = "true"\n', "")
            .replace('agent_command = "pi --chitty-{mode} {id}"\n', "")
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")

        result = self.run_cli("run", exit_code=1)

        self.assertIn("`chitty run` configuration is incomplete in chitty.toml", result.stderr)
        self.assertIn('setup = "make install"', result.stderr)
        self.assertIn('check = "make check"', result.stderr)
        self.assertIn("agent_command = ", result.stderr)
        self.assertIn("requires `setup`", result.stderr)
        self.assertIn("requires `check`", result.stderr)
        self.assertFalse((self.root / ".worktrees").exists())

    def test_run_refuses_preflight_without_mutating(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        cases = (
            (
                "autocommit",
                lambda text: text.replace("autocommit = true", "autocommit = false"),
                None,
            ),
            ("setup", lambda text: text.replace('setup = "true"\n', ""), None),
            ("check", lambda text: text.replace('check = "true"\n', ""), None),
            (
                "unset",
                lambda text: text.replace('agent_command = "pi --chitty-{mode} {id}"\n', ""),
                None,
            ),
            (
                "blank",
                lambda text: text.replace(
                    'agent_command = "pi --chitty-{mode} {id}"', 'agent_command = " "'
                ),
                None,
            ),
            (
                "quotes",
                lambda text: text.replace(
                    'agent_command = "pi --chitty-{mode} {id}"',
                    'agent_command = "pi \' --chitty-{mode} {id}"',
                ),
                None,
            ),
            ("mode", lambda text: text.replace("{mode}", "work"), None),
            ("id", lambda text: text.replace("{id}", "TASK-1"), None),
            ("relative", lambda text: text.replace("pi --chitty", "bin/pi --chitty"), None),
            ("missing", lambda text: text.replace("pi --chitty", "missing-agent --chitty"), None),
            ("branch", lambda text: text, None),
        )
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        original = config.read_text()
        for name, change, path in cases:
            with self.subTest(name):
                config.write_text(change(original))
                if name != "branch":
                    self.git("add", "chitty.toml")
                    self.git("commit", "--quiet", "-m", f"invalid {name} agent command")
                if name == "branch":
                    self.git("branch", "-M", "wrong")
                previous = os.environ.get("PATH")
                if path is not None:
                    os.environ["PATH"] = path
                try:
                    result = self.run_cli("run", exit_code=1)
                finally:
                    if path is not None:
                        if previous is None:
                            os.environ.pop("PATH")
                        else:
                            os.environ["PATH"] = previous
                    if name == "branch":
                        self.git("branch", "-M", "main")
                expected = {
                    "autocommit": (
                        "`chitty run` requires `autocommit = true` in chitty.toml, "
                        "so ticket changes reach every branch; `chitty init --autocommit` sets it"
                    ),
                    "setup": (
                        "`chitty run` requires `setup` in chitty.toml: the command that installs "
                        "a new ticket worktree's environment before the agent starts, for example "
                        'setup = "make install"'
                    ),
                    "check": "requires `check` in chitty.toml",
                    "unset": "agent_command",
                    "blank": "agent_command",
                    "quotes": "agent_command",
                    "mode": "agent_command",
                    "id": "agent_command",
                    "relative": "agent_command",
                    "missing": "agent_command",
                    "branch": "must be on branch main",
                }[name]
                self.assertIn(expected, result.stderr)
                self.assertFalse((self.root / ".worktrees").exists())
                self.assertEqual(
                    Repo.open(self.root)
                    .find(Repo.open(self.root).resolve("TASK-1"))
                    .task.frontmatter.status,
                    "todo",
                )
                config.write_text(original)

    def test_run_preflight_message_names_pyproject_config(self):
        config = self.root / "chitty.toml"
        pyproject = self.root / "pyproject.toml"
        config_text = config.read_text().replace(
            "autocommit = false", 'autocommit = true\nsetup = "true"'
        )
        config.unlink()
        pyproject.write_text(
            "[tool.chitty]\n" + config_text.replace("[contexts.", "[tool.chitty.contexts.")
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        pyproject.write_text(pyproject.read_text().replace('setup = "true"\n', ""))
        self.git("add", "pyproject.toml")
        self.git("commit", "--quiet", "-m", "remove setup")

        result = self.run_cli("run", exit_code=1)

        self.assertIn(
            "`chitty run` requires `setup` in pyproject.toml: the command that installs "
            "a new ticket worktree's environment before the agent starts, for example "
            'setup = "make install"',
            result.stderr,
        )

    def test_run_setup_failure_does_not_start_pi_or_claim_ticket(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "false"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure setup")
        marker = self.root / "started"
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!"
            + sys.executable
            + "\nfrom pathlib import Path\nPath('started').write_text('yes')\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        try:
            result = self.run_cli("run")
        finally:
            os.environ["PATH"] = previous
        self.assertIn("todo → error", result.stdout)
        self.assertFalse(marker.exists())
        worktree = self.root / ".worktrees" / "task-1"
        self.assertTrue(worktree.is_dir())
        self.assertEqual(
            Repo.open(worktree).find(Repo.open(worktree).resolve("TASK-1")).task.frontmatter.status,
            "error",
        )

    def test_run_check_failure_on_todo_ticket_stops_run(self):
        config = self.root / "chitty.toml"
        checker = self.root / "check.py"
        checker.write_text(
            "from pathlib import Path\n"
            "import sys\n"
            "ticket = next(Path('chitty/tasks').glob('*.md'))\n"
            "Path('check-args').write_text(repr(sys.argv[1:]) + '\\n' + ticket.read_text())\n"
            "for number in range(1, 41): print(f'check line {number}')\n"
            "raise SystemExit(1)\n"
        )
        config.write_text(
            config.read_text()
            .replace('check = "true"', f"check = \"{sys.executable} {checker} 'quoted argument'\"")
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "configure")
        self.run_cli("init")
        self.git("add", "--all")
        self.git("commit", "--allow-empty", "--quiet", "-m", "setup")

        self.install_fake_pi("from pathlib import Path\nPath('started').write_text('yes')\n")
        main_before = self.git("rev-parse", "main").strip()
        result = self.run_cli("run", exit_code=1)

        self.assertEqual(result.stderr.count("main fails the check"), 1)
        checked = (self.root / ".worktrees/task-1/check-args").read_text()
        self.assertIn("['quoted argument']", checked)
        self.assertIn("status: doing", checked)
        self.assertIn("running check in", result.stderr)
        self.assertFalse((self.root / ".worktrees/task-1/started").exists())
        repo = Repo.open(self.root)
        task = repo.find(repo.resolve("TASK-1")).task
        self.assertEqual(task.frontmatter.status, "todo")
        self.assertEqual(str(next_action(repo).id), "TASK-1")
        worktree = self.root / ".worktrees/task-1"
        detail = self.assert_saved_main_check(result, worktree)
        ticket_path = next((worktree / "chitty/tasks").glob("TASK-1--*.md"))
        relative_ticket_path = str(ticket_path.relative_to(worktree))
        main_ticket = self.git("show", f"main:{relative_ticket_path}")
        self.assertIn("status: todo", main_ticket)
        self.assertEqual(self.git("rev-parse", "main").strip(), main_before)
        branch_commits = self.git("rev-list", "--reverse", "main..task-1").splitlines()
        self.assertIn(
            "status: doing", self.git("show", f"{branch_commits[0]}:{relative_ticket_path}")
        )
        branch_ticket = self.git("show", f"task-1:{relative_ticket_path}")
        self.assertIn("status: todo", branch_ticket)
        self.assertNotIn("Runner error (check)", branch_ticket)
        self.assertIn(detail, branch_ticket)
        self.assertIn(
            str(next((self.root / ".git/chitty/run").glob("TASK-1-*.log"))), branch_ticket
        )
        self.assertIn("Not started: `main` fails the check", branch_ticket)
        self.assertNotIn("check line", branch_ticket)
        log_path = worktree / ".chitty/check.log"
        log = log_path.read_text()
        self.assertEqual(len(log.splitlines()), 42)
        self.assertNotIn("check line 11\n", result.stderr)
        self.assertTrue(log.startswith("# chitty check: "))
        self.assertIn("check line 6\n", log)
        self.assertTrue(log.endswith("# exit 1\n"))
        status = self.git("-C", str(worktree), "status", "--short", "--untracked-files=all")
        self.assertEqual(status, "?? check-args\n")
        self.git("-C", str(worktree), "check-ignore", "-q", ".chitty/check.log")
        log_path.write_text("old\n")
        from chitty.commands import run_logged

        command = tomllib.loads((self.root / "chitty.toml").read_text())["check"]
        self.assertEqual(run_logged("check", command, worktree, 0), 1)
        self.assertFalse(log_path.read_text().startswith("old\n"))
        self.assertIn("check line 6\n", log_path.read_text())
        self.assertEqual(self.git("rev-list", "--count", "main..task-1").strip(), "2")
        changed_paths = self.git("show", "--pretty=format:", "--name-only", "task-1").splitlines()
        self.assertEqual(changed_paths, [relative_ticket_path])

    def test_run_check_failure_names_uncommitted_worktree_changes(self):
        self.write_failing_checker()
        self.commit_ticket("Todo", "todo")
        self.git("worktree", "add", "-b", "task-1", ".worktrees/task-1", "main")
        (self.root / ".worktrees/task-1/left.py").write_text("unfinished = True\n")
        marker = self.tmp / "agent-started"
        self.install_fake_pi(f"from pathlib import Path\nPath({str(marker)!r}).write_text('yes')\n")

        self.run_cli("run")

        repo = Repo.open(self.root)
        task = repo.find(repo.resolve("TASK-1")).task
        self.assertEqual(task.frontmatter.status, "error")
        notes = task.section("Notes") or ""
        self.assertIn("uncommitted changes", notes)
        self.assertIn("`left.py`", notes)
        self.assertNotIn("no work yet", notes)
        self.assertFalse(marker.exists())

    def test_run_check_failure_records_markdown_like_output(self):
        config = self.root / "chitty.toml"
        checker = self.root / "check.py"
        checker.write_text(
            "import sys\n"
            "print('FAIL: test_something')\n"
            "print('-' * 70)\n"
            "print('```')\n"
            "print('# not a heading')\n"
            "sys.stdout.write('tail without newline')\n"
            "raise SystemExit(1)\n"
        )
        config.write_text(
            config.read_text()
            .replace('check = "true"', f'check = "{sys.executable} {checker}"')
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")

        self.install_fake_pi("from pathlib import Path\nPath('started').write_text('yes')\n")
        self.run_cli("run", exit_code=1)

        repo = Repo.open(self.root / ".worktrees/task-1")
        task = repo.find(repo.resolve("TASK-1")).task
        self.assertEqual(task.frontmatter.status, "todo")
        notes = task.section("Notes") or ""
        self.assertNotIn("FAIL: test_something", notes)
        self.assertNotIn("# not a heading", notes)
        log = (self.root / ".worktrees/task-1/.chitty/check.log").read_text()
        self.assertIn("FAIL: test_something\n", log)
        self.assertIn("```\n", log)
        self.assertIn("# not a heading\n", log)
        self.assertTrue(log.endswith("tail without newline\n# exit 1\n"))

    def check_project(self, check: str) -> None:
        """Set up a git repository whose configured check runs `check`."""
        (self.root / "chitty.toml").write_text(
            (self.root / "chitty.toml")
            .read_text()
            .replace('check = "true"', f"check = {json.dumps(check)}")
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")

    def write_failing_checker(self) -> None:
        checker = self.root / "check.py"
        checker.write_text(
            "for number in range(1, 26): print(f'check line {number}')\nraise SystemExit(1)\n"
        )
        self.check_project(f"{sys.executable} {checker}")

    def commit_ticket(self, title: str, status: str) -> None:
        self.add(title, status=status)
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")

    def test_run_check_failure_on_todo_ticket_with_work_starts_agent(self):
        self.write_failing_checker()
        self.commit_ticket("Todo", "todo")
        self.git("switch", "-c", "task-1")
        (self.root / "work.py").write_text("unfinished = True\n")
        self.git("add", "work.py")
        self.git("commit", "--quiet", "-m", "unfinished work")
        self.git("switch", "main")
        seen = self.root / "seen"
        self.install_fake_pi(
            "from pathlib import Path\n"
            "import subprocess\n"
            f"seen = Path({str(seen)!r})\n"
            "path = next(Path('chitty/tasks').glob('*.md'))\n"
            "seen.write_text(path.read_text())\n"
            "path.write_text(path.read_text().replace('status: doing', 'status: review'))\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'review'], check=True)\n"
        )
        result = self.run_cli("run")
        self.assertEqual(result.stdout, "TASK-1: doing → review\n", result.stderr)
        self.assertIn("Check failed before this session", seen.read_text())

    def assert_saved_main_check(self, result, worktree):
        paths = list((self.root / ".git/chitty/run").glob("TASK-1-*.log"))
        self.assertEqual(len(paths), 1)
        run_log = paths[0]
        check_log = worktree / ".chitty/check.log"
        output = check_log.read_bytes()
        self.assertEqual(run_log.read_bytes(), output)
        qualified = ".worktrees/task-1/.chitty/check.log"
        detail = f"check exited with status 1; output in `{qualified}`"
        self.assertIn(detail, result.stderr)
        self.assertIn(str(run_log), result.stderr)
        self.assertIn("\n".join(output.decode().splitlines()[-30:]), result.stderr)
        check_log.write_bytes(b"overwritten\n")
        self.assertEqual(run_log.read_bytes(), output)
        check_log.write_bytes(output)
        return detail

    def test_run_check_failure_on_todo_ticket_with_only_ticket_commits_stops_run(self):
        self.write_failing_checker()
        self.commit_ticket("Todo", "todo")
        self.run_cli("init")
        self.git("add", "--all")
        self.git("commit", "--allow-empty", "--quiet", "-m", "initialize")
        self.git("switch", "-c", "task-1")
        ticket = next((self.root / "chitty/tasks").glob("TASK-1--*.md"))
        ticket.write_text(
            ticket.read_text().replace("## History", "## Notes\n\nPrior planning.\n\n## History")
        )
        self.git("add", str(ticket))
        self.git("commit", "--quiet", "-m", "planning")
        self.git("switch", "main")
        marker = self.tmp / "agent-started"
        self.install_fake_pi(f"from pathlib import Path\nPath({str(marker)!r}).write_text('yes')\n")
        main_before = self.git("rev-parse", "main").strip()
        result = self.run_cli("run", exit_code=1)
        self.assertEqual(result.stderr.count("main fails the check"), 1, result.stderr)
        detail = self.assert_saved_main_check(result, self.root / ".worktrees/task-1")
        self.assertFalse(marker.exists())
        self.assertEqual(self.git("rev-parse", "main").strip(), main_before)
        repo = Repo.open(self.root)
        self.assertEqual(repo.find(repo.resolve("TASK-1")).task.frontmatter.status, "todo")
        self.assertEqual(str(next_action(repo).id), "TASK-1")
        branch_ticket = self.git("show", f"task-1:{ticket.relative_to(self.root)}")
        self.assertIn("status: todo", branch_ticket)
        self.assertIn("Not started: `main` fails the check", branch_ticket)
        self.assertIn(detail, branch_ticket)
        self.assertIn(
            str(next((self.root / ".git/chitty/run").glob("TASK-1-*.log"))), branch_ticket
        )
        self.assertNotIn("check line", branch_ticket)
        self.assertNotIn("Runner error (check)", branch_ticket)

    def test_passing_check_writes_the_log_and_ignores_it_once(self):
        self.check_project("true")
        self.commit_ticket("Doing", "doing")
        self.git("branch", "task-1")
        self.install_fake_pi(
            "from pathlib import Path\n"
            "import subprocess\n"
            "path = next(Path('chitty/tasks').glob('*.md'))\n"
            "path.write_text(path.read_text().replace('status: doing', 'status: review'))\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'review'], check=True)\n"
        )
        result = self.run_cli("run")
        self.assertEqual(result.stdout, "TASK-1: doing → review\n", result.stderr)
        worktree = self.root / ".worktrees/task-1"
        log = worktree / ".chitty/check.log"
        self.assertEqual(log.read_text(), "# chitty check: true\n# exit 0\n")
        exclude_path = Path(
            self.git("-C", str(worktree), "rev-parse", "--git-path", "info/exclude").strip()
        )
        if not exclude_path.is_absolute():
            exclude_path = worktree / exclude_path
        self.assertEqual(exclude_path.read_text().splitlines().count("/.chitty/"), 1)
        from chitty.commands import ignore_run_log

        ignore_run_log(worktree)
        self.assertEqual(exclude_path.read_text().splitlines().count("/.chitty/"), 1)

    def test_run_logged_keeps_output_ending_in_a_multibyte_character(self):
        from chitty.commands import run_logged

        worktree = self.root / "plain"
        worktree.mkdir()
        self.git("-C", str(worktree), "init", "--quiet")
        self.assertEqual(run_logged("check", "printf é", worktree, 0), 0)
        log = (worktree / ".chitty/check.log").read_text(encoding="utf-8")
        self.assertEqual(log, "# chitty check: printf é\né\n# exit 0\n")

    def test_run_check_failure_on_doing_ticket_starts_agent(self):
        self.write_failing_checker()
        self.commit_ticket("Doing", "doing")
        self.git("branch", "task-1")
        seen = self.root / "seen"
        self.install_fake_pi(
            "from pathlib import Path\n"
            "import subprocess\n"
            f"seen = Path({str(seen)!r})\n"
            "path = next(Path('chitty/tasks').glob('*.md'))\n"
            "seen.write_text(path.read_text())\n"
            "path.write_text(path.read_text().replace('status: doing', 'status: review'))\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'review'], check=True)\n"
        )
        result = self.run_cli("run")

        self.assertEqual(result.stdout, "TASK-1: doing → review\n", result.stderr)
        recorded = seen.read_text()
        self.assertIn("status: doing", recorded)
        self.assertIn("Check failed before this session", recorded)
        self.assertIn("check exited with status 1; output in `.chitty/check.log`", recorded)
        self.assertNotIn("check line", recorded)
        log = (self.root / ".worktrees/task-1/.chitty/check.log").read_text()
        for number in range(1, 26):
            self.assertIn(f"check line {number}\n", log)
        self.assertEqual(self.json("show", "TASK-1")["status"], "review")

    def test_run_check_failure_on_error_ticket_starts_repair_agent(self):
        self.write_failing_checker()
        self.commit_ticket("Broken", "error")
        seen = self.root / "seen"
        self.install_fake_pi(
            "from pathlib import Path\n"
            "import subprocess\n"
            f"seen = Path({str(seen)!r})\n"
            "path = next(Path('chitty/tasks').glob('*.md'))\n"
            "seen.write_text(path.read_text())\n"
            "path.write_text(path.read_text().replace('status: error', 'status: review'))\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'repair'], check=True)\n"
            "Path('repair.py').write_text('fixed = True\\n')\n"
            "subprocess.run(['git', 'add', 'repair.py'], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'Task: TASK-1'], check=True)\n"
        )
        result = self.run_cli("run", "--errors")

        self.assertEqual(result.stdout, "TASK-1: error → review\n", result.stderr)
        recorded = seen.read_text()
        self.assertIn("status: error", recorded)
        self.assertIn("Check failed before this session", recorded)
        self.assertIn("check exited with status 1; output in `.chitty/check.log`", recorded)
        self.assertNotIn("check line", recorded)
        log = (self.root / ".worktrees/task-1/.chitty/check.log").read_text()
        for number in range(1, 26):
            self.assertIn(f"check line {number}\n", log)
        self.assertEqual(self.json("show", "TASK-1")["status"], "review")

    def test_run_check_command_not_found_on_doing_ticket_errors_without_agent(self):
        self.check_project("no-such-chitty-check-command")
        self.commit_ticket("Doing", "doing")
        self.git("branch", "task-1")
        self.install_fake_pi("from pathlib import Path\nPath('started').write_text('yes')\n")
        result = self.run_cli("run")

        self.assertIn("doing → error", result.stdout)
        self.assertFalse((self.root / ".worktrees/task-1/started").exists())
        repo = Repo.open(self.root)
        task = repo.find(repo.resolve("TASK-1")).task
        self.assertEqual(task.frontmatter.status, "error")
        self.assertIn("check command not found", task.section("Notes") or "")

    def test_run_adds_worktree_for_existing_branch_and_refuses_unbranched_review(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        self.git("branch", "task-1")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os\n"
            "assert os.getcwd() == os.environ['EXPECTED_ROOT']\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        previous_root = os.environ.get("EXPECTED_ROOT")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        os.environ["EXPECTED_ROOT"] = str(self.root / ".worktrees" / "task-1")
        try:
            unchanged = self.run_cli("run", exit_code=1)
        finally:
            os.environ["PATH"] = previous
            if previous_root is None:
                os.environ.pop("EXPECTED_ROOT", None)
            else:
                os.environ["EXPECTED_ROOT"] = previous_root
        self.assertIn("TASK-1 left at todo", unchanged.stderr)
        worktree = self.root / ".worktrees" / "task-1"
        self.assertEqual(
            self.git("-C", str(worktree), "branch", "--show-current").strip(), "task-1"
        )
        branch_ticket = next((worktree / "chitty/tasks").glob("TASK-1--*.md"))
        self.assertIn(
            "status: todo", self.git("show", f"task-1:{branch_ticket.relative_to(worktree)}")
        )

        self.git("worktree", "remove", "--force", str(worktree))
        self.git("branch", "-D", "task-1")
        self.git("add", "bin/pi")
        self.git("commit", "--quiet", "-m", "install test agent")
        self.run_cli("edit", "TASK-1", "--status", "review")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        try:
            result = self.run_cli("run")
        finally:
            os.environ["PATH"] = previous
        self.assertEqual(result.stdout, "TASK-1: review → error\n")
        ticket = Repo.open(self.root).find(Repo.open(self.root).resolve("TASK-1")).task
        self.assertIn("TASK-1", ticket.section("Notes") or "")
        self.assertIn("task-1", ticket.section("Notes") or "")
        self.assertFalse(worktree.exists())

    def test_run_reviews_branch_with_changed_config(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure")
        self.run_cli("init")
        self.add("Review me")
        self.git("add", "--all")
        self.git("commit", "--allow-empty", "--quiet", "-m", "setup")
        self.run_cli("edit", "TASK-1", "--status", "review")
        self.git("branch", "task-1")
        branch_worktree = self.root / ".worktrees" / "prepare-task-1"
        self.git("worktree", "add", "--quiet", str(branch_worktree), "task-1")
        branch_config = branch_worktree / "chitty.toml"
        branch_config.write_text(branch_config.read_text() + "\n# branch change\n")
        self.git("-C", str(branch_worktree), "add", "chitty.toml")
        self.git("-C", str(branch_worktree), "commit", "--quiet", "-m", "change config")
        self.git("worktree", "remove", "--force", str(branch_worktree))
        marker = self.root / "started"
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\nfrom pathlib import Path\nPath('started').touch()\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        try:
            result = self.run_cli("run", "--mode", "review")
        finally:
            os.environ["PATH"] = previous

        self.assertEqual(
            result.stdout,
            "TASK-1: review → doing\n",
        )
        task = Repo.open(self.root).find(Repo.open(self.root).resolve("TASK-1")).task
        self.assertEqual(
            (task.section("Notes") or "").split("\n\n", 1)[1],
            "Review failed (work): the branch changes `chitty.toml`; "
            "only `chitty init` on the main checkout may change it.",
        )
        self.assertFalse(marker.exists())

    def test_run_reviews_branch_with_deleted_config(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure")
        self.run_cli("init")
        self.add("Review me")
        self.git("add", "--all")
        self.git("commit", "--allow-empty", "--quiet", "-m", "setup")
        self.run_cli("edit", "TASK-1", "--status", "review")
        self.git("branch", "task-1")
        branch_worktree = self.root / ".worktrees" / "prepare-task-1"
        self.git("worktree", "add", "--quiet", str(branch_worktree), "task-1")
        (branch_worktree / "chitty.toml").unlink()
        self.git("-C", str(branch_worktree), "add", "--all")
        self.git("-C", str(branch_worktree), "commit", "--quiet", "-m", "delete config")
        self.git("worktree", "remove", "--force", str(branch_worktree))
        marker = self.root / "started"
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\nfrom pathlib import Path\nPath('started').touch()\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        try:
            result = self.run_cli("run", "--mode", "review")
        finally:
            os.environ["PATH"] = previous

        self.assertEqual(result.stdout, "TASK-1: review → doing\n")
        task = Repo.open(self.root).find(Repo.open(self.root).resolve("TASK-1")).task
        self.assertEqual(
            (task.section("Notes") or "").split("\n\n", 1)[1],
            "Review failed (work): the branch changes `chitty.toml`; "
            "only `chitty init` on the main checkout may change it.",
        )
        self.assertFalse(marker.exists())

    def test_run_review_compares_only_tool_chitty_in_pyproject(self):
        config = self.root / "chitty.toml"
        pyproject = self.root / "pyproject.toml"
        pyproject.write_text(
            "[tool.chitty]\n"
            + config.read_text().replace("[contexts.", "[tool.chitty.contexts.")
            + "\n[tool.other]\nvalue = 1\n"
        )
        config.unlink()
        self.run_cli("init")
        pyproject.write_text(
            pyproject.read_text().replace(
                "autocommit = false", 'autocommit = true\nreview = true\nsetup = "true"'
            )
        )
        self.git("init", "--quiet")
        exclude = self.root / ".git" / "info" / "exclude"
        exclude.write_text(exclude.read_text() + "\n/bin/\n")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Unrelated change")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        self.run_cli("edit", "TASK-1", "--status", "review")
        self.git("branch", "task-1")
        branch_worktree = self.root / ".worktrees" / "prepare-task-1"
        self.git("worktree", "add", "--quiet", str(branch_worktree), "task-1")
        branch_pyproject = branch_worktree / "pyproject.toml"
        branch_pyproject.write_text(branch_pyproject.read_text().replace("value = 1", "value = 2"))
        self.git("-C", str(branch_worktree), "add", "pyproject.toml")
        self.git("-C", str(branch_worktree), "commit", "--quiet", "-m", "change other tool")
        self.git("worktree", "remove", "--force", str(branch_worktree))
        self.install_fake_pi(
            "import subprocess, sys\n"
            "path = next(\n"
            "    __import__('pathlib').Path('chitty/tasks').glob(sys.argv[-1] + '--*.md')\n"
            ")\n"
            "path.write_text(path.read_text().replace('status: review', 'status: done'))\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'finish'], check=True)\n"
        )
        passed = self.run_cli("run", "--ticket", "TASK-1")
        self.assertEqual(passed.stdout, "TASK-1: review → done\n")

        self.add("Config change")
        self.run_cli("edit", "TASK-2", "--status", "review")
        self.git("branch", "task-2")
        branch_worktree = self.root / ".worktrees" / "prepare-task-2"
        self.git("worktree", "add", "--quiet", str(branch_worktree), "task-2")
        branch_pyproject = branch_worktree / "pyproject.toml"
        branch_pyproject.write_text(
            branch_pyproject.read_text().replace("review = true", "review = false")
        )
        self.git("-C", str(branch_worktree), "add", "pyproject.toml")
        self.git("-C", str(branch_worktree), "commit", "--quiet", "-m", "change chitty config")
        self.git("worktree", "remove", "--force", str(branch_worktree))
        result = self.run_cli("run", "--ticket", "TASK-2")
        self.assertEqual(result.stdout, "TASK-2: review → doing\n")
        task = Repo.open(self.root).find(Repo.open(self.root).resolve("TASK-2")).task
        self.assertEqual(
            (task.section("Notes") or "").split("\n\n", 1)[1],
            "Review failed (work): the branch changes `pyproject.toml`; "
            "only `chitty init` on the main checkout may change it.",
        )

    def test_run_agent_rejects_unknown_and_invalid_without_claiming(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(
                'agent_command = "pi --chitty-{mode} {id}"',
                'agent_command = "pi --chitty-{mode} {id}"\n\n[agent_commands]\nclaude = "pi"',
            )
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")

        unknown = self.run_cli("run", "--agent", "missing", exit_code=1)
        self.assertIn("available names: claude", unknown.stderr)
        self.assertFalse((self.root / ".worktrees").exists())
        self.assertEqual(
            Repo.open(self.root)
            .find(Repo.open(self.root).resolve("TASK-1"))
            .task.frontmatter.status,
            "todo",
        )

        invalid = self.run_cli("run", "--agent", "claude", exit_code=1)
        self.assertIn("agent_commands.claude", invalid.stderr)
        self.assertFalse((self.root / ".worktrees").exists())
        self.assertEqual(
            Repo.open(self.root)
            .find(Repo.open(self.root).resolve("TASK-1"))
            .task.frontmatter.status,
            "todo",
        )

    def test_run_agent_selects_command_and_forwards_arguments(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(
                'agent_command = "pi --chitty-{mode} {id}"',
                'agent_command = "fake-agent default {mode} {id}"\n\n'
                '[agent_commands]\nchosen = "fake-agent chosen {mode} {id}"',
            )
            .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("First")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "fake-agent"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import subprocess, sys\n"
            "from pathlib import Path\n"
            "Path('invocation').write_text(' '.join(sys.argv[1:]))\n"
            # `glob` order depends on the filesystem, so pick the ticket being
            # worked rather than the first file.
            "path, = [p for p in Path('chitty/tasks').glob('*.md') "
            "if 'status: doing' in p.read_text()]\n"
            "path.write_text(path.read_text().replace('status: doing', 'status: blocked'))\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'agent'], "
            "check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{old_path}"
        try:
            self.run_cli("run", "--agent", "chosen", "--", "--forwarded", "value")
        finally:
            os.environ["PATH"] = old_path
        invocation = (self.root / ".worktrees/task-1/invocation").read_text()
        self.assertIn("chosen work TASK-1 --forwarded value", invocation)
        self.assertNotIn("--agent", invocation)

        self.add("Second")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "second")
        os.environ["PATH"] = f"{fake.parent}:{old_path}"
        try:
            self.run_cli("run")
        finally:
            os.environ["PATH"] = old_path
        default_invocation = (self.root / ".worktrees/task-2/invocation").read_text()
        self.assertIn("default work TASK-2", default_invocation)

    def test_run_cases(self):
        # The fake agent reads descriptor 0; keep this test independent of the
        # caller's potentially open stdin while restoring it after the test.
        saved_stdin = os.dup(0)
        devnull = os.open(os.devnull, os.O_RDONLY)
        os.dup2(devnull, 0)
        self.addCleanup(os.close, saved_stdin)
        self.addCleanup(os.dup2, saved_stdin, 0)
        self.addCleanup(os.close, devnull)

        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure")
        self.run_cli("init")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--allow-empty", "--quiet", "-m", "setup")
        main_head = self.git("rev-parse", "main").strip()
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, signal, subprocess, sys\n"
            "assert os.getcwd() == os.environ['EXPECTED_ROOT']\n"
            "assert sys.stdin.read() == ''\n"
            "if os.environ.get('CHANGE'):\n"
            "    path = os.environ['TASK_PATH']\n"
            "    text = open(path).read()\n"
            "    text = text.replace('status: doing', 'status: blocked')\n"
            "    text = text.replace('status: error', 'status: blocked')\n"
            "    open(path, 'w').write(text)\n"
            "    subprocess.run(['git', 'add', path], check=True)\n"
            "    subprocess.run(['git', 'commit', '--quiet', '-m', 'worker change'], check=True)\n"
            "if os.environ.get('PI_SIGNAL'):\n"
            "    signal.signal(signal.SIGINT, signal.SIG_DFL)\n"
            "    os.kill(os.getpid(), signal.SIGINT)\n"
            "if os.environ.get('PI_EXIT') or not "
            "(os.environ.get('CHANGE') or os.environ.get('PI_SIGNAL')):\n"
            "    subprocess.run(['git', 'commit', '--allow-empty', '--quiet', '-m', 'agent'], "
            "check=True)\n"
            "sys.exit(int(os.environ.get('PI_EXIT', '0')))\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        old_path = os.environ.get("PATH", "")
        main_status = self.git("status", "--porcelain")
        os.environ["PATH"] = f"{fake.parent}:{old_path}"
        os.environ["EXPECTED_ROOT"] = str(self.root / ".worktrees" / "task-1")
        try:
            unchanged = self.run_cli("run")
            self.assertEqual(unchanged.stdout, "TASK-1: doing → error\n")
            worktree = self.root / ".worktrees" / "task-1"
            self.assertEqual(
                self.git("-C", str(worktree), "branch", "--show-current").strip(), "task-1"
            )
            self.assertEqual(
                Repo.open(worktree)
                .find(Repo.open(worktree).resolve("TASK-1"))
                .task.frontmatter.status,
                "error",
            )
            main_after_claim = self.git("rev-parse", "main").strip()
            self.assertEqual(self.git("rev-list", "--count", f"{main_head}..main").strip(), "0")
            self.assertEqual(self.git("status", "--porcelain"), main_status)
            self.assertEqual(self.git("rev-list", "--count", "main..task-1").strip(), "3")
            invalid = self.run_cli("run", "--errors")
            self.assertEqual(invalid.stdout, "TASK-1: error → blocked\n")
            subprocess.run(
                [str(Path(sys.executable).parent / "chitty"), "edit", "TASK-1", "-s", "error"],
                cwd=worktree,
                check=True,
                capture_output=True,
                text=True,
            )
            os.environ["PI_EXIT"] = "3"
            failed = self.run_cli("run", "--errors")
            self.assertEqual(failed.stdout, "TASK-1: error → error\n")
            os.environ["PI_EXIT"] = "7"
            failed = self.run_cli("run", "--errors")
            self.assertEqual(failed.stdout, "TASK-1: error → error\n")
            self.assertNotIn("cannot read usage file", failed.stderr)
            self.assertGreater(int(self.git("rev-list", "--count", "main..task-1").strip()), 1)
            self.assertEqual(self.git("rev-parse", "main").strip(), main_after_claim)
            os.environ.pop("PI_EXIT")
            os.environ["PI_SIGNAL"] = "1"
            interrupted = self.run_cli("run", "--errors", exit_code=130)
            self.assertIn("interrupted during agent", interrupted.stderr)
            os.environ.pop("PI_SIGNAL")
            os.environ["CHANGE"] = "1"
            os.environ["TASK_PATH"] = str(
                self.root / ".worktrees" / "task-1" / "chitty/tasks/TASK-1--todo.md"
            )
            changed = self.run_cli("run", "--errors")
            self.assertEqual(changed.stdout, "TASK-1: error → blocked\n")
            log = self.tmp / "data" / "chitty" / "usage" / "repo.jsonl"
            records = [json.loads(line) for line in log.read_text().splitlines()]
            self.assertEqual(records[-1]["status_after"], "blocked")
            self.assertTrue(all("models" not in record for record in records))
            no_next = self.run_cli("run", exit_code=3)
            self.assertEqual(no_next.stdout, "")
            self.assertEqual(no_next.stderr, "no next ticket\n")
            self.add("Again")
            os.environ["PATH"] = "/usr/bin:/bin"
            missing = self.run_cli("run", exit_code=1)
            self.assertIn("agent_command executable is not on PATH", missing.stderr)
            os.environ["PATH"] = f"{fake.parent}:{old_path}"
        finally:
            os.environ["PATH"] = old_path
            os.environ.pop("EXPECTED_ROOT", None)
            os.environ.pop("PI_EXIT", None)
            os.environ.pop("CHANGE", None)
            os.environ.pop("TASK_PATH", None)

    def test_run_records_usage_outside_repository_and_appends_runs(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("First")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import pathlib, subprocess, sys\n"
            "root = pathlib.Path.cwd()\n"
            # Glob order differs between filesystems; pick the ticket being run.
            "(ticket,) = (root / 'chitty/tasks').glob(sys.argv[-1] + '--*.md')\n"
            "ticket.write_text(ticket.read_text().replace('status: doing', 'status: blocked'))\n"
            "subprocess.run(['git', 'add', str(ticket)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'worker change'], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        old_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{old_path}"
        try:
            self.assertEqual(self.run_cli("run").stdout, "TASK-1: doing → blocked\n")
            self.add("Second")
            self.git("add", "--all")
            self.git("commit", "--quiet", "-m", "second ticket")
            self.assertEqual(self.run_cli("run").stdout, "TASK-2: doing → blocked\n")
        finally:
            os.environ["PATH"] = old_path

        log = self.tmp / "data" / "chitty" / "usage" / "repo.jsonl"
        records = [json.loads(line) for line in log.read_text().splitlines()]
        self.assertEqual(len(records), 2)
        self.assertEqual(
            set(records[0]),
            {
                "ticket",
                "mode",
                "actor",
                "started",
                "seconds",
                "status_before",
                "status_after",
            },
        )
        self.assertEqual(records[0]["status_before"], "doing")
        self.assertEqual(records[0]["status_after"], "blocked")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_run_without_usage_file_is_silent_and_logs_no_models(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("First")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, pathlib, subprocess\n"
            "report = pathlib.Path(os.environ['REPORT'])\n"
            "report.write_text(str('CHITTY_USAGE_FILE' in os.environ))\n"
            "root = pathlib.Path.cwd()\n"
            "ticket = next((root / 'chitty/tasks').glob('*.md'))\n"
            "ticket.write_text(ticket.read_text().replace('status: doing', 'status: blocked'))\n"
            "subprocess.run(['git', 'add', str(ticket)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'worker change'], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        report = self.tmp / "report.txt"
        previous = {key: os.environ.get(key) for key in ("PATH", "REPORT")}
        os.environ["PATH"] = f"{fake.parent}:{previous['PATH'] or ''}"
        os.environ["REPORT"] = str(report)
        try:
            result = self.run_cli("run")
        finally:
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

        self.assertEqual(result.stdout, "TASK-1: doing → blocked\n")
        self.assertNotIn("cannot read usage file", result.stderr)
        self.assertEqual(report.read_text(), "False")
        log = self.tmp / "data" / "chitty" / "usage" / "repo.jsonl"
        records = [json.loads(line) for line in log.read_text().splitlines()]
        self.assertEqual(len(records), 1)
        self.assertNotIn("models", records[0])

    def test_usage_log_write_failure_warns_without_raising(self):
        stderr = io.StringIO()
        with (
            patch("chitty.run._append_usage", side_effect=OSError("disk full")),
            redirect_stderr(stderr),
        ):
            _record_usage("repo", {})
        self.assertIn("warning: cannot write usage log: disk full", stderr.getvalue())

    def test_run_write_failure_warns_and_keeps_agent_exit_code(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Failure")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\nimport subprocess, sys\n"
            "subprocess.run(['git', 'commit', '--allow-empty', '--quiet', '-m', 'agent'], "
            "check=True)\n"
            "sys.exit(7)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        stderr = io.StringIO()
        try:
            with (
                patch("chitty.run._append_usage", side_effect=OSError("disk full")),
                redirect_stderr(stderr),
            ):
                result = self.run_cli("run")
        finally:
            os.environ["PATH"] = previous
        self.assertIn("doing → error", result.stdout)
        self.assertIn("warning: cannot write usage log: disk full", result.stderr)

    def test_run_logs_under_project_added_by_setup_refresh(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("First")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import pathlib, subprocess, sys\n"
            "root = pathlib.Path.cwd()\n"
            # Glob order differs between filesystems; pick the ticket being run.
            "(ticket,) = (root / 'chitty/tasks').glob(sys.argv[-1] + '--*.md')\n"
            "ticket.write_text(ticket.read_text().replace('status: doing', 'status: blocked'))\n"
            "subprocess.run(['git', 'add', str(ticket)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'worker change'], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        try:
            self.assertIsNone(Repo.open(self.root).config.project)
            self.assertEqual(self.run_cli("run").stdout, "TASK-1: doing → blocked\n")
        finally:
            os.environ["PATH"] = previous

        self.assertEqual(Repo.open(self.root).config.project, "repo")
        log = self.tmp / "data" / "chitty" / "usage" / "repo.jsonl"
        self.assertEqual(len(log.read_text().splitlines()), 1)

    def test_run_forwards_arguments_and_uses_a_fresh_actor_per_invocation(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(
                "autocommit = false",
                'autocommit = true\nsetup = "true"',
            )
            .replace(
                'agent_command = "pi --chitty-{mode} {id}"',
                'agent_command = "pi -p {prompt}"',
            )
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("First")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        with (self.root / ".git" / "info" / "exclude").open("a") as exclude:
            exclude.write("\npi-arguments\nrun-actor\nchild-actor\npi-session-id\n")
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, pathlib, re, subprocess, sys\n"
            "root = pathlib.Path(os.getcwd())\n"
            "(root / 'pi-arguments').write_text(repr(sys.argv[1:]))\n"
            "(root / 'run-actor').write_text(os.environ['CHITTY_ACTOR'])\n"
            "subprocess.run([sys.executable, '-c', \"import os,pathlib; "
            "pathlib.Path('child-actor').write_text(os.environ['CHITTY_ACTOR'])\"], check=True)\n"
            "(root / 'pi-session-id').write_text(os.environ.get('CHITTY_PI_SESSION_ID', ''))\n"
            "os.environ['CLAUDE_CODE_SESSION_ID'] = 'agent-session'\n"
            "chitty = str(pathlib.Path(sys.executable).with_name('chitty'))\n"
            "ticket = re.search(r'TASK-\\d+', sys.argv[2]).group()\n"
            "subprocess.run([chitty, 'edit', ticket, '--status', 'blocked', "
            "'--note', 'fake agent write'], check=True, stdout=subprocess.DEVNULL)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = {
            name: os.environ.get(name)
            for name in ("PATH", "CHITTY_ACTOR", "CLAUDE_CODE_SESSION_ID")
        }
        os.environ["PATH"] = f"{fake.parent}:{previous['PATH']}"
        os.environ["CHITTY_ACTOR"] = "fixed-actor"
        os.environ["CLAUDE_CODE_SESSION_ID"] = "fixed-session"
        try:
            with patch(
                "chitty.run.uuid4",
                side_effect=[
                    UUID("00000000-0000-0000-0000-000000000001"),
                    UUID("00000000-0000-0000-0000-000000000002"),
                ],
            ):
                self.assertEqual(
                    self.run_cli("run", "--", "--from-test").stdout,
                    "TASK-1: doing → blocked\n",
                )
                worktree = self.root / ".worktrees" / "task-1"
                pi_arguments = (worktree / "pi-arguments").read_text()
                self.assertIn("['-p',", pi_arguments)
                self.assertIn("Work only on Chitty ticket TASK-1", pi_arguments)
                self.assertIn("'--from-test'", pi_arguments)
                history = (
                    Repo.open(worktree)
                    .find(Repo.open(worktree).resolve("TASK-1"))
                    .task.section("History")
                )
                assert history is not None
                actors = {
                    line.split()[2]
                    for line in history.splitlines()
                    if "todo → doing" in line or "doing → blocked" in line
                }
                self.assertEqual(len(actors), 1)
                first_actor = (worktree / "run-actor").read_text()
                self.assertEqual(first_actor, next(iter(actors)))
                self.assertEqual((worktree / "child-actor").read_text(), first_actor)
                self.assertEqual((worktree / "pi-session-id").read_text(), "")

                os.environ["CHITTY_ACTOR"] = "test-agent"
                self.add("Second")
                self.git("add", "--all")
                self.git("commit", "--quiet", "-m", "add second ticket")
                os.environ["CHITTY_ACTOR"] = "fixed-actor"
                os.environ["CLAUDE_CODE_SESSION_ID"] = "fixed-session"
                self.assertEqual(self.run_cli("run").stdout, "TASK-2: doing → blocked\n")
                second = self.root / ".worktrees" / "task-2"
                second_history = (
                    Repo.open(second)
                    .find(Repo.open(second).resolve("TASK-2"))
                    .task.section("History")
                )
                assert second_history is not None
                second_actor = second_history.splitlines()[-1].split()[2]
                second_run_actor = (second / "run-actor").read_text()
                self.assertEqual(second_actor, second_run_actor)
                self.assertEqual((second / "child-actor").read_text(), second_run_actor)
                self.assertNotEqual(first_actor, second_run_actor)
                self.assertNotIn("fixed-actor", {second_actor})
                self.assertEqual((second / "pi-session-id").read_text(), "")
        finally:
            for name, value in previous.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value

    def test_run_leaves_pending_inbox_suggestions_unpulled(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace('project = "chitty"\n', "")
            .replace("autocommit = false", 'autocommit = true\nproject = "demo"\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        pending = suggest("demo", "Pending suggestion", None, True, self.root)
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text("#!" + sys.executable + "\n")
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        try:
            self.run_cli("run", exit_code=1)
        finally:
            os.environ["PATH"] = previous
        self.assertTrue(pending.exists())
        titles = [item.task.frontmatter.title for item in Repo.open(self.root).all_tasks()]
        self.assertEqual(titles, ["Todo"])

    def test_run_runs_setup_before_claim_and_leaves_review_unchanged(self):
        setup = self.root / "setup.py"
        setup.write_text(
            "from pathlib import Path\n"
            "import sys\n"
            "assert sys.argv[1:] == ['&&', 'touch', 'interpreted']\n"
            "ticket = Path('chitty/tasks/TASK-1--todo.md')\n"
            "if 'status: todo' in ticket.read_text():\n"
            "    assert ticket.read_text().count('status: todo') == 1\n"
            "count = int(Path('setup-ran').read_text()) if Path('setup-ran').exists() else 0\n"
            "Path('setup-ran').write_text(str(count + 1))\n"
        )
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(
                "autocommit = false",
                f'autocommit = true\nsetup = "{sys.executable} {setup} && touch interpreted"',
            )
            .replace(
                'agent_command = "pi --chitty-{mode} {id}"',
                'agent_command = "~/bin/fake-agent \\"{prompt}\\""',
            )
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        (self.root / ".gitignore").write_text("setup-ran\npi-ran\nagent-arguments-*\ninterpreted\n")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.tmp / "home" / "bin" / "fake-agent"
        fake.parent.mkdir(parents=True)
        fake.write_text(
            "#!" + sys.executable + "\n"
            "from pathlib import Path\n"
            "import os, sys\n"
            "status = Path('chitty/tasks/TASK-1--todo.md').read_text()\n"
            "name = 'work' if 'status: doing' in status else 'review'\n"
            # A continued session appends `-c` after a continuation prompt.
            "if sys.argv[2:] == ['-c']:\n"
            "    assert sys.argv[1].startswith('Continue ')\n"
            "else:\n"
            "    assert sys.argv[2:] == []\n"
            "    assert '\\n' in sys.argv[1]\n"
            "    Path('agent-arguments-' + name).write_text(repr(sys.argv[1:]))\n"
            "assert os.getcwd() == os.environ['EXPECTED_ROOT']\n"
            "assert Path('setup-ran').read_text() in {'1', '2', '3'}\n"
            "Path('pi-ran').write_text('yes')\n"
            "import subprocess\n"
            "subprocess.run(['git', 'commit', '--allow-empty', '-qm', 'agent'], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous = os.environ.get("PATH", "")
        previous_root = os.environ.get("EXPECTED_ROOT")
        worktree = self.root / ".worktrees" / "task-1"
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        os.environ["EXPECTED_ROOT"] = str(worktree)
        try:
            result = self.run_cli("run")
            repeated = self.run_cli("run", exit_code=3)
        finally:
            os.environ["PATH"] = previous
            if previous_root is None:
                os.environ.pop("EXPECTED_ROOT", None)
            else:
                os.environ["EXPECTED_ROOT"] = previous_root
        self.assertEqual(result.stdout, "TASK-1: doing → error\n")
        self.assertEqual(repeated.stderr, "no next ticket\n")
        self.assertTrue((worktree / "pi-ran").exists())
        self.assertEqual(
            (worktree / "agent-arguments-work").read_text(),
            repr([guide("work", "TASK-1", directory=Path.cwd(), workflow="runner")]),
        )
        self.assertEqual((worktree / "setup-ran").read_text(), "1")
        self.assertFalse((worktree / "interpreted").exists())

        self.git("worktree", "remove", "--force", str(worktree))
        self.git("branch", "-D", "task-1")
        self.run_cli("edit", "TASK-1", "--status", "review")
        self.git("worktree", "add", "--quiet", "-b", "task-1", str(worktree))
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        os.environ["EXPECTED_ROOT"] = str(worktree)
        try:
            review = self.run_cli("run")
        finally:
            os.environ["PATH"] = previous
            os.environ.pop("EXPECTED_ROOT", None)
        self.assertEqual(review.stdout, "TASK-1: review → error\n")
        review_prompt = (worktree / "agent-arguments-review").read_text()
        self.assertEqual(
            review_prompt,
            repr([guide("review", "TASK-1", directory=Path.cwd(), workflow="runner")]),
        )
        self.assertIn('"', review_prompt)
        self.assertEqual(
            Repo.open(worktree).find(Repo.open(worktree).resolve("TASK-1")).task.frontmatter.status,
            "error",
        )

    def test_run_from_linked_worktree_refuses_older_main_setup(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        worktree = self.tmp / "worker"
        self.git("worktree", "add", "--quiet", "-b", "worker", str(worktree))
        self.addCleanup(self.git, "worktree", "remove", "--force", str(worktree))
        config.write_text(config.read_text().replace(CHITTY_VERSION, "0.0.1"))
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "older setup")
        before = self.git("rev-parse", "HEAD")
        main_config = config.read_text()
        marker = self.tmp / "agent-started"
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "from pathlib import Path\n"
            "Path(" + repr(str(marker)) + ").touch()\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous_path = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous_path}"
        previous_cwd = os.getcwd()
        os.chdir(worktree)
        try:
            result = self.run_cli("run", exit_code=1)
        finally:
            os.chdir(previous_cwd)
            os.environ["PATH"] = previous_path
        self.assertIn(CHITTY_VERSION, result.stderr)
        self.assertIn("0.0.1", result.stderr)
        self.assertIn("from the main checkout", result.stderr)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.assertEqual(config.read_text(), main_config)
        self.assertFalse(marker.exists())

    def test_run_from_another_worktree_uses_the_branch_not_main(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        self.git("checkout", "--quiet", "-b", "task-1")
        self.run_cli("edit", "TASK-1", "--note", "newer copy on task-1")
        self.git("checkout", "--quiet", "main")
        other = self.tmp / "other"
        self.git("worktree", "add", "--quiet", "-b", "other", str(other))
        self.addCleanup(self.git, "worktree", "remove", "--force", str(other))
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text(
            "#!" + sys.executable + "\n"
            "import os, subprocess\n"
            "assert os.getcwd() == os.environ['EXPECTED_ROOT']\n"
            "path = 'chitty/tasks/TASK-1--todo.md'\n"
            "text = open(path).read().replace('status: doing', 'status: blocked')\n"
            "open(path, 'w').write(text)\n"
            "subprocess.run(['git', 'add', path], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'worker change'], check=True)\n"
        )
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        previous_path = os.environ.get("PATH", "")
        previous_root = os.environ.get("EXPECTED_ROOT")
        target = self.root / ".worktrees" / "task-1"
        os.environ["PATH"] = f"{fake.parent}:{previous_path}"
        os.environ["EXPECTED_ROOT"] = str(target)
        previous_cwd = os.getcwd()
        os.chdir(other)
        try:
            result = self.run_cli("run")
        finally:
            os.chdir(previous_cwd)
            os.environ["PATH"] = previous_path
            if previous_root is None:
                os.environ.pop("EXPECTED_ROOT", None)
            else:
                os.environ["EXPECTED_ROOT"] = previous_root
        self.assertNotIn("latest committed version is on branch main", result.stderr)
        self.assertEqual(self.git("-C", str(target), "branch", "--show-current").strip(), "task-1")

    def test_run_leaves_an_uncommitted_ticket_in_main_alone(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Todo")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        fake = self.root / "bin" / "pi"
        fake.parent.mkdir()
        fake.write_text("#!" + sys.executable + "\n")
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
        ticket = self.root / "chitty/tasks/TASK-1--todo.md"
        ticket.write_text(ticket.read_text().replace("Description.", "Description changed."))
        previous = os.environ.get("PATH", "")
        os.environ["PATH"] = f"{fake.parent}:{previous}"
        try:
            self.run_cli("run", exit_code=1)
        finally:
            os.environ["PATH"] = previous
        self.assertIn("Description changed.", ticket.read_text())
        self.assertIn("status: todo", ticket.read_text())
        self.assertTrue((self.root / ".worktrees/task-1").exists())

    def test_error_tickets_need_explicit_repair_and_repair_updates_main_state(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", 'autocommit = true\nsetup = "true"')
        )
        self.git("init", "--quiet")
        self.git("branch", "-M", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.add("Broken", status="error")
        self.git("add", "--all")
        self.git("commit", "--quiet", "-m", "setup")
        self.assertEqual(self.run_cli("next", exit_code=3).stderr, "no next ticket\n")
        self.run_cli("run", "--ticket", "TASK-1", exit_code=1)

        self.install_fake_pi(
            "from pathlib import Path\n"
            "import subprocess\n"
            "path = next(Path('chitty/tasks').glob('*.md'))\n"
            "path.write_text(path.read_text().replace('status: error', 'status: review'))\n"
            "subprocess.run(['git', 'add', str(path)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'repair'], check=True)\n"
            "Path('repair.py').write_text('fixed = True\\n')\n"
            "subprocess.run(['git', 'add', 'repair.py'], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'Task: TASK-1'], check=True)\n"
        )
        result = self.run_cli("run", "--errors")
        self.assertEqual(result.stdout, "TASK-1: error → review\n", result.stderr)
        self.assertEqual(self.json("show", "TASK-1")["status"], "review")
