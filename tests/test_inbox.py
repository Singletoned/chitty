import json
import os
import subprocess
from pathlib import Path
from unittest import mock

from click.testing import CliRunner

from chitty.cli import cli
from chitty.config import inbox_path, load_repo_config, register_project, registered_projects
from chitty.errors import ChittyError
from chitty.inbox import list_waiting, pull, suggest
from chitty.store import Repo, _default_project, init_repo
from tests.support import RepoTestCase


class TestInbox(RepoTestCase):
    def setUp(self):
        super().setUp()
        self._actor = mock.patch.dict(os.environ, {"CHITTY_ACTOR": "test-agent"})
        self._actor.start()
        self.addCleanup(self._actor.stop)

    def test_inbox_lists_named_project_and_path_outside_repo(self):
        suggest("external", "Waiting", None, True, self.root)
        suggest("external", "Observed", None, False, self.root, observation=True)
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
            )
        )
        suggest(str(self.root), "Repository item", None, False, self.root)
        runner = CliRunner()
        previous = Path.cwd()
        os.chdir(self.tmp)
        try:
            for args, title in (
                (["external"], "Waiting"),
                (["external", "--json"], "Waiting"),
                (["external", "--observations"], "Observed"),
                ([str(self.root)], "Repository item"),
            ):
                result = runner.invoke(cli, ["inbox", *args])
                self.assertEqual(result.exit_code, 0, result.output)
                self.assertIn(title, result.stdout)
                self.assertNotIn("--pull", result.stderr)
            unknown = runner.invoke(cli, ["inbox", "missing"])
            invalid = runner.invoke(cli, ["inbox", "--pull", "external"])
        finally:
            os.chdir(previous)
        self.assertEqual(unknown.exit_code, 1, unknown.output)
        self.assertIn("known projects: external, target", unknown.output)
        self.assertEqual(invalid.exit_code, 2, invalid.output)
        self.assertIn("--pull cannot be combined with PROJECT", invalid.output)

    def test_withdraw_paths_and_claim(self):
        from chitty.inbox import claim, withdraw

        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
            )
        )
        raw = "a" * 32
        with self.assertRaisesRegex(ChittyError, "no waiting suggestion"):
            withdraw(str(self.root), raw)
        self.assertFalse(inbox_path("target").exists())
        owner = inbox_path("target") / "repo"
        owner.parent.mkdir(parents=True)
        other = self.tmp / "other"
        other.mkdir()
        owner.write_text(str(other))
        with self.assertRaisesRegex(ChittyError, "is registered to"):
            withdraw(str(self.root), raw)
        owner.write_text(str(self.tmp / "deleted"))
        with self.assertRaisesRegex(ChittyError, "no waiting suggestion"):
            withdraw(str(self.root), raw)
        self.assertEqual(owner.read_text(), str(self.tmp / "deleted"))
        path = suggest("target", "Claim me", None, False, self.root)
        claimed = claim("target")
        with self.assertRaisesRegex(ChittyError, "no waiting suggestion"):
            withdraw("target", path.name)
        self.assertTrue(claimed[0][0].exists())

    def test_observation_cli(self):
        config = (
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
        )
        (self.root / "chitty.toml").write_text(config)
        register_project("target", self.root)
        runner = CliRunner()
        with mock.patch.dict(os.environ, {"CHITTY_ROOT": str(self.root)}):
            sent = runner.invoke(
                cli,
                ["suggest", "--observation", "target", "Slow setup", "-d", "x", "--task", "TASK-1"],
            )
            listed = runner.invoke(cli, ["inbox", "--observations", "--json"])
            waiting = runner.invoke(cli, ["inbox"])
            invalid = runner.invoke(cli, ["inbox", "--observations", "--pull"])
        self.assertEqual(sent.exit_code, 0, sent.output)
        self.assertEqual(listed.exit_code, 0, listed.output)
        self.assertEqual(json.loads(listed.stdout)[0]["title"], "Slow setup")
        self.assertEqual(json.loads(listed.stdout)[0]["task"], "TASK-1")
        self.assertIn("no suggestions waiting", waiting.stderr)
        self.assertEqual(invalid.exit_code, 2)

    def test_suggest_still_delivers_to_hidden_dead_registration(self):
        from chitty.config import registered_projects
        from chitty.inbox import resolve_project

        directory = inbox_path("gone")
        directory.mkdir(parents=True)
        (directory / "repo").write_text(str(self.tmp / "deleted"))
        self.assertNotIn("gone", registered_projects())
        self.assertEqual(resolve_project("gone"), "gone")
        path = suggest("gone", "Title", None, False, self.root)
        self.assertEqual(path.parent, directory)
        self.assertTrue(path.is_file())

    def test_pull_replaces_stale_registration(self):
        config = (
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
        )
        (self.root / "chitty.toml").write_text(config)
        old = self.tmp / "deleted"
        owner = inbox_path("target") / "repo"
        owner.parent.mkdir(parents=True)
        owner.write_text(f"{old}\n")

        with mock.patch.dict(os.environ, {"CHITTY_ROOT": str(self.root)}):
            result = CliRunner().invoke(cli, ["inbox", "--pull"])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(owner.read_text().strip(), str(self.root.resolve()))
        self.assertIn(
            f"warning: project target was registered to {old}, which no longer exists; "
            f"registered {self.root.resolve()} instead",
            result.stderr,
        )

    def test_pull_refuses_existing_other_repository(self):
        config = (
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
        )
        (self.root / "chitty.toml").write_text(config)
        other = self.tmp / "other"
        other.mkdir()
        subprocess.run(["git", "init", "-q", str(other)], check=True)
        owner = inbox_path("target") / "repo"
        owner.parent.mkdir(parents=True)
        owner.write_text(f"{other}\n")

        with mock.patch.dict(os.environ, {"CHITTY_ROOT": str(self.root)}):
            result = CliRunner().invoke(cli, ["inbox", "--pull"])

        self.assertNotEqual(result.exit_code, 0)
        self.assertIn("is registered to", result.output)
        self.assertEqual(owner.read_text().strip(), str(other))

    def test_suggestion_is_written_to_this_test_inbox(self):
        real_inbox = Path.home() / ".local/share/chitty/inbox"
        path = suggest("isolated", "Improve docs", None, True, self.root)

        self.assertTrue(path.exists())
        self.assertFalse(path.is_relative_to(real_inbox))

    def test_suggestion_description_escapes_literal_asterisks(self):
        path = suggest("target", "Inbox task", "files/*.jpg and `x*y`", True, self.root)
        expected = r"files/\*.jpg and `x*y`"
        self.assertIn(f"## Description\n\n{expected}\n", path.read_text())
        config = (
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
        )
        (self.root / "chitty.toml").write_text(config)
        repo = Repo(self.root, load_repo_config(self.root))
        self.assertEqual(pull(repo, ()), ["TASK-1"])
        self.assertEqual(repo.find(repo.resolve("TASK-1")).task.section("Description"), expected)

    def test_create_with_path_is_pulled_after_init(self):
        directory = self.tmp / "new-project"
        directory.mkdir()
        subprocess.run(["git", "init", "-q", str(directory)], check=True)
        suggest(str(directory), "A suggestion", None, True, self.root)
        init_repo(directory, False, None)
        repo = Repo(directory, load_repo_config(directory))
        ids = pull(repo, ())
        self.assertEqual(len(ids), 1)
        self.assertEqual(repo.find(repo.resolve(ids[0])).task.frontmatter.title, "A suggestion")

    def test_create_with_dot_uses_directory_name(self):
        directory = self.tmp / "new-project"
        directory.mkdir()
        previous = Path.cwd()
        try:
            os.chdir(directory)
            path = suggest(".", "Title", None, True, self.root)
        finally:
            os.chdir(previous)
        self.assertEqual(path.parent, inbox_path(_default_project(directory.name)))

    def test_path_errors_without_config_or_directory(self):
        directory = self.tmp / "new-project"
        directory.mkdir()
        file = self.tmp / "file"
        file.write_text("file")
        with self.assertRaisesRegex(ChittyError, "no Chitty configuration in .*; use --create"):
            suggest(str(directory), "Title", None, False, self.root)
        for target in (self.tmp / "missing", file):
            for create in (False, True):
                with (
                    self.subTest(target=target, create=create),
                    self.assertRaisesRegex(ChittyError, "is not a directory"),
                ):
                    suggest(str(target), "Title", None, create, self.root)
        self.assertEqual(registered_projects(), [])

    def test_create_writes_atomic_suggestion_with_origin(self):
        path = suggest("open-source", "Improve docs", "Explain setup.", True, self.root)

        self.assertTrue(path.exists())
        text = path.read_text()
        self.assertIn("title: Improve docs", text)
        self.assertIn("origin:", text)
        self.assertIn("## Description", text)

    def test_unknown_project_lists_known_names_and_create(self):
        suggest("known", "One", None, True, self.root)

        with self.assertRaisesRegex(ChittyError, "known projects: known; use --create"):
            suggest("unknown", "Two", None, False, self.root)

    def test_pull_keeps_sequential_default_context_with_backlog_configured(self):
        path = suggest("target", "Inbox task", None, True, self.root)
        config = (self.root / "chitty.toml").read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
        ) + '\n[contexts.backlog]\nprefix = "BACKLOG"\nrandom_ids = true\n'
        (self.root / "chitty.toml").write_text(config)

        repo = Repo(self.root, load_repo_config(self.root))
        self.assertEqual(pull(repo, ()), ["TASK-1"])
        self.assertFalse(path.exists())
        self.assertTrue((self.root / "chitty/tasks/TASK-1--inbox-task.md").exists())

    def test_pull_creates_backlog_task_and_removes_suggestion(self):
        path = suggest("target", "Inbox task", None, True, self.root)
        config = (
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
        )
        (self.root / "chitty.toml").write_text(config)

        repo = Repo(self.root, load_repo_config(self.root))
        ids = pull(repo, ())

        self.assertEqual(ids, ["TASK-1"])
        self.assertFalse(path.exists())
        task = repo.find(repo.resolve("TASK-1")).task
        self.assertEqual(task.frontmatter.status, "backlog")
        self.assertRegex(
            task.section("History") or "", r"^- [0-9-]{10}T[0-9:]{8}Z test-agent → backlog\n"
        )
        self.assertIn("Suggestion origin", task.render())

    def test_pull_releases_invalid_suggestion_and_restores_config(self):
        path = suggest("target", "Inbox task", None, True, self.root)
        path.write_text("invalid suggestion")
        config = (
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
        )
        (self.root / "chitty.toml").write_text(config)
        repo = Repo(self.root, load_repo_config(self.root))
        configured = repo.config

        with self.assertRaisesRegex(ChittyError, "invalid suggestion frontmatter"):
            pull(repo, ())

        self.assertTrue(path.exists())
        self.assertFalse(path.with_suffix(".processing").exists())
        self.assertIs(repo.config, configured)

    def test_pull_releases_suggestion_when_task_creation_fails(self):
        path = suggest("target", "Inbox task", None, True, self.root)
        config = (
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
        )
        (self.root / "chitty.toml").write_text(config)
        repo = Repo(self.root, load_repo_config(self.root))
        configured = repo.config

        with (
            mock.patch.object(repo, "add", side_effect=ChittyError("write failed")),
            self.assertRaisesRegex(ChittyError, "write failed"),
        ):
            pull(repo, ())

        self.assertTrue(path.exists())
        self.assertFalse(path.with_suffix(".processing").exists())
        self.assertIs(repo.config, configured)

    def test_pull_rolls_back_created_task_when_note_creation_fails(self):
        path = suggest("target", "Inbox task", None, True, self.root)
        config = (
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
        )
        (self.root / "chitty.toml").write_text(config)
        repo = Repo(self.root, load_repo_config(self.root))

        with (
            mock.patch.object(repo, "edit", side_effect=ChittyError("write failed")),
            self.assertRaisesRegex(ChittyError, "write failed"),
        ):
            pull(repo, ())

        self.assertTrue(path.exists())
        self.assertEqual(list((self.root / "chitty" / "tasks").glob("*.md")), [])

    def test_pull_keeps_imported_tasks_when_inbox_cleanup_fails(self):
        suggest("target", "One", None, True, self.root)
        suggest("target", "Two", None, True, self.root)
        config = (
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
        )
        (self.root / "chitty.toml").write_text(config)
        repo = Repo(self.root, load_repo_config(self.root))
        original_unlink = Path.unlink
        attempts = 0

        def fail_second_cleanup(path, *args, **kwargs):
            nonlocal attempts
            if path.suffix == ".done":
                attempts += 1
                if attempts == 2:
                    raise OSError("cleanup failed")
            return original_unlink(path, *args, **kwargs)

        with (
            mock.patch.object(Path, "unlink", fail_second_cleanup),
            self.assertRaisesRegex(OSError, "cleanup failed"),
        ):
            pull(repo, ())

        self.assertEqual(len(list((self.root / "chitty/tasks").glob("*.md"))), 2)

    def test_suggestion_title_with_yaml_punctuation_round_trips(self):
        title = 'Guide: a title, with: colons and "quotes"'
        suggest("target", title, None, True, self.root)
        config = (
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
        )
        (self.root / "chitty.toml").write_text(config)

        self.assertEqual(
            list_waiting(Repo(self.root, load_repo_config(self.root)))[0]["title"], title
        )

    def test_suggestion_title_with_newline_is_rejected_without_writing(self):
        with self.assertRaisesRegex(ChittyError, "one line"):
            suggest("target", "Two\nlines", None, True, self.root)
        self.assertEqual(list(inbox_path("target").glob("suggestion-*.md")), [])

    def test_list_waiting_names_file_for_invalid_yaml_or_missing_delimiters(self):
        config = (
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
        )
        (self.root / "chitty.toml").write_text(config)
        repo = Repo(self.root, load_repo_config(self.root))
        directory = inbox_path("target")
        directory.mkdir(parents=True, exist_ok=True)
        for name, content in (
            ("invalid", "---\ntitle: Guide: broken\n---\n"),
            ("missing", "title: broken\n"),
        ):
            path = directory / f"suggestion-{name}.md"
            path.write_text(content)
            with self.subTest(name=name), self.assertRaisesRegex(ChittyError, str(path)):
                list_waiting(repo)
            path.unlink()

    def enter_directory_containing_chitty(self):
        """Work from a directory with a `chitty/` folder, as every Chitty repo has."""
        (self.root / "chitty").mkdir()
        previous = Path.cwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)

    def test_registered_project_wins_over_same_named_local_directory(self):
        self.enter_directory_containing_chitty()
        register_project("chitty", self.root)

        path = suggest("chitty", "Improve docs", None, False, self.root)

        self.assertEqual(path.parent, self.tmp / "data" / "chitty" / "inbox" / "chitty")

    def test_bare_unregistered_local_directory_is_an_unknown_project(self):
        self.enter_directory_containing_chitty()
        with self.assertRaisesRegex(ChittyError, "unknown project 'chitty'.*use --create"):
            suggest("chitty", "Improve docs", None, False, self.root)

    def test_path_resolves_project_config(self):
        other = self.tmp / "other"
        other.mkdir()
        (other / "chitty.toml").write_text(
            (self.root / "chitty.toml")
            .read_text()
            .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "other"')
        )

        path = suggest(str(other), "By path", None, False, self.root)

        self.assertIn("other", str(path))
