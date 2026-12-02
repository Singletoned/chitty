import json
import os
import re
import subprocess
import tomllib
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner, Result

from chitty.cli import _complete_context, _complete_task_id, cli
from chitty.config import CHITTY_VERSION, resolve_workflow
from chitty.store import _add_missing_settings, guide, managed_guide
from tests.support import RepoTestCase

LEGACY_MANAGED_GUIDE = """## Chitty

Tasks live in `chitty/`. Use the `chitty` CLI (or MCP tools); do not hand-edit
task files. `chitty --help` is the full command reference.

On a ticket branch, never edit `chitty.toml` or Chitty's block in `AGENTS.md`, or run `chitty init`.

- Put paths, globs, commands, IDs and code in backticks in titles, descriptions,
  criteria and notes.
- Work on one task per session. Start with `chitty inbox --pull`, then `chitty show <ID>`.
- Backlog tasks need refinement; promote them to `todo` before taking them on.
- Writing or refining tickets? Run `chitty guide plan` first: it says how to write\
 them and cold-read them.
- Use a task's optional `parent` field to group flat task IDs under one goal.
- Unless your own instructions say otherwise, create a branch and worktree at
  `.worktrees/` in the repository root from the main branch for each new ticket; never
  implement in the main checkout. Resume the existing worktree for a `doing`
  ticket. Run the repository's setup command in a new worktree before coding so
  it creates that worktree's environment. Commit the `doing` claim on its
  branch before implementation starts, and use `autocommit = true` or commit
  after every Chitty write so other branches can see task state. Run ticket
  writes from the branch holding its latest committed version; Chitty refuses
  to route a write across branches and tells you where to run it.
- Before writing code, write your approach with `chitty edit <ID> --plan` and
  set `-s doing`. Wait for approval if the human asked for it.
- Tick a criterion only after verifying it: `chitty edit <ID> --check N`
  (numbers are shown by `chitty show`). Re-check every criterion before setting
  `-s review`.
- Record anything surprising with `--note`. When work is ready, set `-s review`.
  Never review a ticket you worked on: review promptly in the ticket's branch
  worktree, rather than at merge-request time. Review every criterion; list
  every failure in one note and `--uncheck` each failed criterion. Pass it with
  `-s done --note "Reviewed: ..."`; fail it with `-s doing --note "reason"`.
  On a pass, merge the branch into the main branch, then remove the branch and its
  worktree. Create new tickets for out-of-scope findings. The third failed
  review sets `blocked` and owner `human` instead; leave it for a person to
  unblock.
- Set `-s done` when every criterion is ticked and the work is verified; write
  `--summary` with the handoff, verification, and follow-ups. Run `chitty fix`
  to apply safe repairs; it fails loudly when a problem remains.
- Before preparing a merge request, run `chitty archive` with no ID to process
  completed tasks in one batch. The default moves them to `archive/`; with
  `archive = "delete"`, Git history retains the record instead.
- End commits for task work with `Task: <ID>` lines using the ticket's own ID
  (for example, `Task: TASK-12`) so `git log --grep <ID>` finds a ticket's
  code. This is a convention; no hook enforces it.
- When a question has a sensible default that is cheap to change later, choose
  it and carry on instead of blocking. Record the choice and why with `--note`
  for the reviewer, and comment the code where the default applies, saying how
  and why it was chosen. Block only when the choice is costly to reverse or
  needs a person.
- When work cannot proceed, set `-s blocked --note "reason"` and move on; do
  not pick up blocked work. If a person must act outside the repo, add a
  `-c human` task and depend on it. Leave `human` tasks in `todo` for people;
  never pick them up or block them.
- Found unrelated work on a ticket's branch? Use plain `chitty add`, which files
  it as `BACKLOG` for the planning session. A person planning should do this from
  the main checkout to get normal numbers. Use `-c human` if a person must act.
  Suggest work for another project without touching its checkout using
  `chitty suggest PROJECT "title" -d "why"`. Don't do it in this session.
"""


class CliTestCase(RepoTestCase):
    def setUp(self):
        super().setUp()
        terminal = patch("chitty.cli._terminal_columns", return_value=100)
        terminal.start()
        self.addCleanup(terminal.stop)
        os.environ["CHITTY_ACTOR"] = "test-agent"
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)

    def run_cli(self, *args: str, exit_code: int = 0) -> Result:
        result = CliRunner().invoke(cli, list(args), catch_exceptions=False)
        assert result.exit_code == exit_code, result.output
        return result

    def json(self, *args: str):
        return json.loads(self.run_cli(*args, "--json").stdout)


class TestSetupVersion(CliTestCase):
    def test_warns_for_missing_older_and_newer_setup_versions(self):
        config = self.root / "chitty.toml"
        original = config.read_text()
        # Derive "newer" from the running version: a fixed one goes stale on release.
        newer = f"{int(CHITTY_VERSION.split('.')[0]) + 1}.0.0"
        cases = (
            (None, "re-run `chitty init`"),
            ("0.1.9", "re-run `chitty init`"),
            (newer, "upgrade chitty"),
            ("1.0rc1", "recorded version cannot be read"),
        )
        line = f'chitty_version = "{CHITTY_VERSION}"\n'
        for recorded, warning in cases:
            with self.subTest(recorded=recorded):
                replacement = "" if recorded is None else f'chitty_version = "{recorded}"\n'
                config.write_text(original.replace(line, replacement))
                result = self.run_cli("list")
                assert warning in result.stderr
        config.write_text(original)
        assert "warning:" not in self.run_cli("list").stderr


class TestInit(CliTestCase):
    def test_warns_for_agent_command_without_prompt(self):
        result = self.run_cli("init")
        assert "warning: agent_command has no {prompt}" in result.stderr
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                'agent_command = "pi --chitty-{mode} {id}"',
                'agent_command = "pi -p {prompt}"',
            )
        )
        result = self.run_cli("init")
        assert "has no {prompt}" not in result.stderr

    def test_init_without_autocommit_does_not_commit(self):
        import subprocess

        subprocess.run(["git", "init"], cwd=self.root, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=self.root, check=True)
        subprocess.run(
            ["git", "config", "user.email", "test@example.com"], cwd=self.root, check=True
        )
        subprocess.run(
            ["git", "commit", "--allow-empty", "-m", "base"],
            cwd=self.root,
            check=True,
            capture_output=True,
        )
        before = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout.strip()
        result = self.run_cli("init")
        assert result.exit_code == 0, result.output
        after = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=self.root,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        assert after == before
        assert status != ""

    def test_stale_setup_allows_reads_but_blocks_writes_without_autocommit(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "0.0.0"'
            )
        )

        self.run_cli("list")
        result = self.run_cli("add", "Blocked", "-d", "x", exit_code=1)

        assert "run `chitty init`" in result.stderr

    def test_newer_unknown_config_key_keeps_json_reads_valid(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                f'chitty_version = "{CHITTY_VERSION}"',
                'chitty_version = "99.0.0"\nnew_setting = "supported later"',
            )
        )

        result = self.run_cli("list", "--json")

        assert json.loads(result.stdout) == []
        assert "new_setting" in result.stderr

    def test_init_refuses_newer_config_without_changing_it(self):
        config = self.root / "chitty.toml"
        original = config.read_text().replace(
            f'chitty_version = "{CHITTY_VERSION}"',
            'chitty_version = "99.0.0"\nnew_setting = "supported later"',
        )
        config.write_text(original)

        result = self.run_cli("init", exit_code=1)

        assert "needs Chitty 99.0.0 or later" in result.stderr
        assert config.read_text() == original

    def test_newer_setup_blocks_writes(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace(
                f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "99.0.0"'
            )
        )

        result = self.run_cli("add", "Blocked", "-d", "x", exit_code=1)

        assert "needs Chitty 99.0.0 or later" in result.stderr

    def test_init_writes_main_branch_for_new_non_main_repository(self):
        target = self.tmp / "fresh"
        target.mkdir()
        os.chdir(target)
        with patch("chitty.store.git.current_branch", return_value="master"):
            self.run_cli("init")
        config = (target / "chitty.toml").read_text()
        assert 'main_branch = "master"' in config
        assert config.count("main_branch") == 1

    def test_init_does_not_add_main_branch_to_existing_config(self):
        config = self.root / "chitty.toml"
        with patch("chitty.store.git.current_branch", return_value="master"):
            self.run_cli("init")
        assert "main_branch" not in config.read_text()

    def test_init_does_not_write_main_branch_on_main_or_detached_head(self):
        for name, branch in (("main", "main"), ("detached", None)):
            with self.subTest(name=name):
                target = self.tmp / name
                target.mkdir()
                os.chdir(target)
                with patch("chitty.store.git.current_branch", return_value=branch):
                    self.run_cli("init")
                assert "main_branch" not in (target / "chitty.toml").read_text()

    def test_init_does_not_write_main_branch_outside_git(self):
        target = self.tmp / "outside-git"
        target.mkdir()
        os.chdir(target)

        self.run_cli("init")

        assert "main_branch" not in (target / "chitty.toml").read_text()

    def test_init(self):
        target = self.tmp / "fresh"
        target.mkdir()
        (target / "AGENTS.md").write_text("# Agents\n\nBe nice.\n")
        os.chdir(target)
        self.run_cli("init")
        config = (target / "chitty.toml").read_text()
        assert 'prefix = "TASK"' in config
        assert '# autoformat = "taidy format" # run on every written task file' in config
        assert (
            '# setup = "make install" # run in every ticket worktree before the agent starts'
            in config
        )
        assert (
            '# check = "make check" # validate the ticket worktree before the agent starts'
            in config
        )
        assert '# agent_command = "pi -p {prompt}"' in config
        assert 'archive = "move" # or "delete"; retain completed files or delete them' in config
        assert "  #" not in config
        assert f'chitty_version = "{CHITTY_VERSION}"' in config
        assert "main_branch" not in config
        assert "review = true" in config
        assert (target / "chitty" / "tasks").is_dir()
        agents = (target / "AGENTS.md").read_text()
        assert agents.startswith(
            "# Agents\n\nBe nice.\n\n<!-- chitty:begin - managed by `chitty init`; "
            "edits here are replaced -->\n\n## Chitty\n"
        )
        if resolve_workflow(None, CHITTY_VERSION) == "runner":
            assert "chitty guide work" in agents
            assert "chitty guide review" in agents
            assert "chitty guide plan" in agents
        else:
            assert "chitty guide work" not in agents
            assert "chitty guide review" not in agents
            assert "chitty guide plan" not in agents
        assert "Run `chitty --help` for the command reference." in agents
        result = self.run_cli("init")
        assert result.stdout == "already up to date\n"
        (target / "chitty.toml").unlink()
        self.run_cli("init")
        refreshed_agents = (target / "AGENTS.md").read_text()
        assert refreshed_agents == agents
        assert self.json("add", "First", "-d", "x")["id"] == "TASK-1"

    def test_init_marks_and_migrates_the_managed_guide(self):
        agents = self.root / "AGENTS.md"
        self.run_cli("init")
        marked = agents.read_text()
        assert (
            "<!-- chitty:begin - managed by `chitty init`; edits here are replaced -->\n\n"
            in marked
        )
        assert "\n\n<!-- chitty:end -->\n" in marked
        assert "chitty:begin" not in managed_guide("runner")

        agents.write_text("# Before\n\n" + LEGACY_MANAGED_GUIDE + "\n## After\n\nKeep this.\n")
        result = self.run_cli("init")
        migrated = agents.read_text()
        assert "migrated Chitty guide markers" in result.stderr
        assert "\n<!-- chitty:end -->\n\n## After\n" in migrated
        assert "Keep this.\n" in migrated

    def test_init_replaces_only_a_marked_guide(self):
        agents = self.root / "AGENTS.md"
        self.run_cli("init")
        original = agents.read_text()
        agents.write_text("Before\n\n" + original + "\nAfter\n\nUnheaded text\n")
        marked_guide = "A backslash: \\ path\n\n" + managed_guide("runner").rstrip("\n")
        with patch("chitty.store.managed_guide", return_value=marked_guide):
            self.run_cli("init")
            updated = agents.read_text()
            assert updated.startswith("Before\n\n")
            assert updated.endswith("After\n\nUnheaded text\n")
            assert updated.count("chitty:begin") == 1
            assert updated.count("chitty:end") == 1
            assert "A backslash: \\ path" in updated
            assert self.run_cli("init").stdout == "already up to date\n"
            assert agents.read_text() == updated

        prettier = Path(__file__).resolve().parent.parent / "node_modules" / ".bin" / "prettier"
        if not prettier.exists():
            raise AssertionError(f"{prettier} is missing: run `make install`")
        subprocess.run(
            [str(prettier), "--no-config", "--write", str(agents)],
            check=True,
            capture_output=True,
        )
        assert agents.read_text() == updated

    def test_init_rejects_damaged_guide_markers(self):
        agents = self.root / "AGENTS.md"
        for content in (
            "<!-- chitty:begin - managed by `chitty init`; edits here are replaced -->\n",
            "<!-- chitty:end -->\n",
            (
                "<!-- chitty:end -->\n"
                "<!-- chitty:begin - managed by `chitty init`; edits here are replaced -->\n"
            ),
            (
                "<!-- chitty:begin - managed by `chitty init`; edits here are replaced -->\n"
                "<!-- chitty:end -->\n"
                "<!-- chitty:begin - managed by `chitty init`; edits here are replaced -->\n"
                "<!-- chitty:end -->\n"
            ),
        ):
            agents.write_text(content)
            result = self.run_cli("init", exit_code=1)
            assert "AGENTS.md" in result.stderr
            assert agents.read_text() == content

    def test_stale_writes_warn_and_skip_damaged_guide_upgrade(self):
        agents = self.root / "AGENTS.md"
        agents.write_text("<!-- chitty:end -->\n")
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace(f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "0.0.0"')
            .replace("autocommit = false", "autocommit = true")
        )
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        result = self.run_cli("add", "Allowed", "-d", "x")
        assert "skipping repository setup upgrade" in result.stderr
        assert "Allowed" in (self.root / "chitty" / "tasks" / "TASK-1--allowed.md").read_text()
        assert 'chitty_version = "0.0.0"' in config.read_text()

    def test_init_adds_missing_runner_settings(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace('check = "true"\n', "")
            .replace('agent_command = "pi --chitty-{mode} {id}"\n', "")
        )

        self.run_cli("init")
        settings = tomllib.loads(config.read_text())
        assert "review" not in settings["contexts"]["human"]
        assert '# setup = "make install"' in config.read_text()
        assert '# check = "make check"' in config.read_text()
        assert '# agent_command = "pi -p {prompt}"' in config.read_text()
        assert settings.get("setup") is None
        assert settings.get("agent_command") is None
        assert self.run_cli("init").stdout == "already up to date\n"

    def test_init_refuses_a_linked_worktree_without_changes(self):
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "configure")
        self.run_cli("init")
        self.git("add", "--all")
        self.git("commit", "--allow-empty", "--quiet", "-m", "setup")
        worktree = self.tmp / "worktree"
        self.git("worktree", "add", "--quiet", "-b", "worker", str(worktree))
        self.addCleanup(
            subprocess.run,
            ["git", "worktree", "remove", "--force", str(worktree)],
            cwd=self.root,
            check=True,
        )
        config = worktree / "chitty.toml"
        agents = worktree / "AGENTS.md"
        original_config = config.read_bytes()
        original_agents = agents.read_bytes()

        previous = Path.cwd()
        os.chdir(worktree)
        try:
            result = self.run_cli("init", exit_code=1)
        finally:
            os.chdir(previous)

        assert str(self.root) in result.stderr
        assert config.read_bytes() == original_config
        assert agents.read_bytes() == original_agents

    def test_init_adds_worktrees_to_gitignore(self):
        target = self.tmp / "worktrees"
        target.mkdir()
        (target / ".gitignore").write_text(".env\n")
        os.chdir(target)

        self.run_cli("init")

        assert (target / ".gitignore").read_text() == ".env\n.worktrees/\n"
        self.run_cli("init")
        assert (target / ".gitignore").read_text() == ".env\n.worktrees/\n"

    def test_init_autocommit_commits_only_setup_files_and_is_idempotent(self):
        target = self.tmp / "autocommit"
        target.mkdir()
        os.chdir(target)
        subprocess.run(["git", "init", "--quiet"], cwd=target, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=target, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=target, check=True)
        self.run_cli("init", "--autocommit")

        config = tomllib.loads((target / "chitty.toml").read_text())
        assert config["autocommit"]
        committed = subprocess.run(
            ["git", "show", "--name-only", "--format=", "HEAD"],
            cwd=target,
            capture_output=True,
            check=True,
            text=True,
        ).stdout.splitlines()
        assert committed == [".gitignore", "AGENTS.md", "CLAUDE.md", "chitty.toml"]
        assert (
            subprocess.run(
                ["git", "log", "-1", "--format=%B"],
                cwd=target,
                capture_output=True,
                check=True,
                text=True,
            ).stdout.strip()
            == "chitty: initialize and enable autocommit"
        )
        assert (target / "CLAUDE.md").is_symlink()
        assert (target / "CLAUDE.md").readlink() == Path("AGENTS.md")
        assert self.git_status(target) == ""

        commits = subprocess.run(
            ["git", "rev-list", "--count", "HEAD"],
            cwd=target,
            capture_output=True,
            check=True,
            text=True,
        ).stdout
        assert self.run_cli("init", "--autocommit").stdout == "already up to date\n"
        assert (
            subprocess.run(
                ["git", "rev-list", "--count", "HEAD"],
                cwd=target,
                capture_output=True,
                check=True,
                text=True,
            ).stdout
            == commits
        )

    def test_init_autocommit_stages_ignored_claude_without_other_ignored_files(self):
        target = self.tmp / "ignored-claude"
        target.mkdir()
        os.chdir(target)
        subprocess.run(["git", "init", "--quiet"], cwd=target, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=target, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=target, check=True)
        (target / ".gitignore").write_text("CLAUDE.md\nignored.txt\n")
        subprocess.run(["git", "add", ".gitignore"], cwd=target, check=True)
        subprocess.run(
            ["git", "commit", "--quiet", "-m", "ignore generated files"], cwd=target, check=True
        )
        (target / "ignored.txt").write_text("leave untracked and ignored\n")

        self.run_cli("init", "--autocommit")

        committed = subprocess.run(
            ["git", "show", "--name-only", "--format=", "HEAD"],
            cwd=target,
            capture_output=True,
            check=True,
            text=True,
        ).stdout.splitlines()
        assert "CLAUDE.md" in committed
        assert "ignored.txt" not in committed
        assert (target / "ignored.txt").exists()
        assert (
            "ignored.txt"
            not in subprocess.run(
                ["git", "status", "--short"],
                cwd=target,
                capture_output=True,
                check=True,
                text=True,
            ).stdout
        )

    def test_init_autocommit_refuses_a_dirty_working_tree(self):
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "initial")
        config = self.root / "chitty.toml"
        original = config.read_text() + "# user change\n"
        config.write_text(original)

        result = self.run_cli("init", "--autocommit", exit_code=1)

        assert "working tree is dirty" in result.stderr
        assert config.read_text() == original
        assert not (self.root / "AGENTS.md").exists()

    def test_init_autocommit_enables_a_commented_setting(self):
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", "autocommit = false # off")
        )
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "initial")

        self.run_cli("init", "--autocommit")

        assert "autocommit = true # off" in config.read_text()

    def test_init_autocommit_failure_is_loud(self):
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        config = self.root / "chitty.toml"
        original = config.read_text()
        self.git("add", "chitty.toml")
        self.git("commit", "--quiet", "-m", "initial")
        hook = self.root / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\necho nope >&2\nexit 1\n")
        hook.chmod(0o755)

        result = self.run_cli("init", "--autocommit", exit_code=1)

        assert "autocommit failed" in result.stderr
        assert "nope" in result.stderr
        assert config.read_text() == original
        assert not (self.root / "AGENTS.md").exists()
        assert not (self.root / "CLAUDE.md").exists()

    def git(self, *args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, check=True, text=True
        ).stdout

    @staticmethod
    def git_status(directory: Path) -> str:
        return subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=directory,
            capture_output=True,
            check=True,
            text=True,
        ).stdout

    def test_init_refreshes_guide_after_default_prefix_changes(self):
        target = self.tmp / "fresh"
        target.mkdir()
        os.chdir(target)
        self.run_cli("init")
        config = target / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace('prefix = "TASK"', 'prefix = "CIRCUIT"')
            .replace(f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "0.0.0"')
        )

        agents_path = target / "AGENTS.md"
        agents_path.write_text(managed_guide("runner").replace("Task: <ID>", "Task: CIRCUIT-N"))
        self.run_cli("init")

        agents = agents_path.read_text()
        assert agents.startswith("<!-- chitty:begin")
        assert agents.endswith("<!-- chitty:end -->\n")
        assert "chitty guide work" in agents
        assert f'chitty_version = "{CHITTY_VERSION}"' in config.read_text()
        assert "Put paths, commands, IDs, and code in backticks" in agents

    def test_init_leaves_unrelated_pyproject_untouched(self):
        target = self.tmp / "python-project"
        target.mkdir()
        pyproject = target / "pyproject.toml"
        original = "[project]\nname = 'other'\n"
        pyproject.write_text(original)
        os.chdir(target)

        self.run_cli("init")

        assert pyproject.read_text() == original
        assert (target / "chitty.toml").exists()

    def test_init_adds_missing_pyproject_settings_from_parsed_config(self):
        (self.root / "chitty.toml").unlink()
        config = self.root / "pyproject.toml"
        config.write_text(
            "[tool.chitty]\nformat = 1\ndefault_context = 'tasks'\nautocommit = false\n"
            "# archive = 'delete'\n\n[tool.chitty.contexts.tasks]\nprefix = 'TASK'\n"
        )

        self.run_cli("init")

        settings = tomllib.loads(config.read_text())["tool"]["chitty"]
        assert settings["project"] == self.root.name
        assert settings["archive"] == "move"
        assert "review" not in settings
        assert "  #" not in config.read_text()

    def test_init_inserts_pyproject_settings_before_later_tables(self):
        (self.root / "chitty.toml").unlink()
        config = self.root / "pyproject.toml"
        config.write_text(
            "[tool.chitty]\nformat = 1\ndefault_context = 'tasks'\nautocommit = false\n"
            "\n[tool.other]\nvalue = true\n\n[tool.chitty.contexts.tasks]\nprefix = 'TASK'\n"
        )

        self.run_cli("init")

        assert tomllib.loads(config.read_text())["tool"]["chitty"]["project"] == self.root.name
        assert (self.root / "chitty/tasks").is_dir()

    def test_init_derives_a_valid_project_name(self):
        target = self.tmp / "My Project._"
        target.mkdir()
        os.chdir(target)

        self.run_cli("init")

        assert tomllib.loads((target / "chitty.toml").read_text())["project"] == "my-project"

    def test_init_rejects_an_empty_derived_project_name(self):
        target = self.tmp / "..."
        target.mkdir()
        os.chdir(target)

        result = self.run_cli("init", exit_code=1)

        assert 'project = "name"' in result.stderr
        assert not (target / "chitty.toml").exists()

    def test_init_escapes_added_project_settings(self):
        config = _add_missing_settings("", {}, False, 'name"with\\escape', workflow="runner")

        assert tomllib.loads(config)["project"] == 'name"with\\escape'

    def test_init_rejects_removed_prefix_option(self):
        result = self.run_cli("init", "--prefix", "HUMAN", exit_code=2)

        assert "No such option '--prefix'" in result.stderr

    def test_init_preserves_custom_context_prefixes(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace('prefix = "TASK"', 'prefix = "CIRCUIT"')
            .replace(f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "0.0.0"')
        )

        self.run_cli("init")

        assert 'prefix = "CIRCUIT"' in config.read_text()
        assert self.json("add", "Default", "-d", "x")["id"] == "CIRCUIT-1"
        assert self.json("add", "Human", "-c", "human", "-d", "x")["id"] == "HUMAN-1"


class TestImport(CliTestCase):
    def setUp(self):
        super().setUp()
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.commit()

    def git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=self.root, capture_output=True, text=True, check=True
        )
        return result.stdout

    def commit(self):
        self.git("add", "--all")
        self.git("commit", "--quiet", "--allow-empty", "-m", "setup")

    def test_import_keeps_epic_label_when_parent_missing_from_source(self):
        legacy = self.root / "backlog/tasks"
        legacy.mkdir(parents=True)
        (legacy / "task-7.1.md").write_text(
            "---\nid: TASK-7.1\ntitle: Orphan subtask\nstatus: To Do\n"
            "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
        )

        self.commit()
        self.run_cli("import", "backlog-md")
        assert self.json("show", "TASK-1")["labels"] == ["epic:TASK-7"]

    def test_import_keeps_source_creation_and_records_the_importing_actor(self):
        legacy = self.root / "backlog/tasks"
        legacy.mkdir(parents=True)
        (legacy / "task-1.md").write_text(
            "---\nid: TASK-1\ntitle: Legacy\nstatus: To Do\n"
            "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
        )
        self.commit()

        self.run_cli("import", "backlog-md", "--keep-source")

        assert re.search(
            r"^- 2026-10-20 → todo\n- [0-9-]{10}T[0-9:]{8}Z test-agent: imported task$",
            self.json("show", "1")["history"],
        )

    def test_import_archives_completed_tasks_when_archive_policy_is_move(self):
        legacy = self.root / "backlog/completed"
        legacy.mkdir(parents=True)
        (legacy / "task-1.md").write_text(
            "---\nid: TASK-1\ntitle: Completed\nstatus: Done\n"
            "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
        )
        self.commit()

        self.run_cli("import", "backlog-md", "--keep-source")

        archived = self.root / "chitty/tasks/archive/TASK-1--completed.md"
        assert archived.exists()
        assert "done → archived" in archived.read_text()
        assert list((self.root / "chitty/tasks").glob("*.md")) == []

    def test_import_omits_archived_tasks_when_archive_policy_is_delete(self):
        (self.root / "chitty.toml").write_text(
            (self.root / "chitty.toml")
            .read_text()
            .replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
        )
        legacy = self.root / "backlog/completed"
        legacy.mkdir(parents=True)
        (legacy / "task-1.md").write_text(
            "---\nid: TASK-1\ntitle: Completed\nstatus: Done\n"
            "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
        )
        self.commit()

        self.run_cli("import", "backlog-md", "--keep-source")

        assert list((self.root / "chitty/tasks").glob("*.md")) == []

    def test_import_strips_references_to_deleted_archived_tasks(self):
        (self.root / "chitty.toml").write_text(
            (self.root / "chitty.toml")
            .read_text()
            .replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
        )
        tasks = self.root / "backlog/tasks"
        tasks.mkdir(parents=True)
        (tasks / "task-2.md").write_text(
            "---\nid: TASK-2\ntitle: Dependent\nstatus: To Do\n"
            "created_date: '2026-10-20'\ndependencies:\n  - TASK-1\n---\n\n"
            "## Description\n\nLegacy description.\n"
        )
        completed = self.root / "backlog/completed"
        completed.mkdir()
        (completed / "task-1.md").write_text(
            "---\nid: TASK-1\ntitle: Completed\nstatus: Done\n"
            "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
        )
        self.commit()

        self.run_cli("import", "backlog-md", "--keep-source")

        assert self.json("show", "2")["depends_on"] == []

    def test_import_custom_dependencies_abort_or_are_removed_with_deleted_tasks(self):
        tasks = self.root / "backlog/tasks"
        tasks.mkdir(parents=True)
        source = tasks / "task.md"
        source.write_text(
            "---\nid: TASK-2\ntitle: Dependent\nstatus: To Do\n"
            "created_date: '2026-10-20'\ndependencies: [TASK-missing.1, TASK-999]\n"
            "---\n## Description\nLegacy.\n"
        )
        self.commit()
        with pytest.raises(ValueError) as error:
            self.run_cli("import", "backlog-md")
        assert "reference to unknown ID TASK-missing.1" in str(error.value)
        assert "reference to unknown ID TASK-999" in str(error.value)
        assert source.exists()
        assert list((self.root / "chitty/tasks").glob("*.md")) == []

        source.write_text(source.read_text().replace("TASK-missing.1, TASK-999", "TASK-high.1"))
        completed = self.root / "backlog/completed"
        completed.mkdir()
        (completed / "task.md").write_text(
            "---\nid: TASK-high.1\ntitle: Completed\nstatus: Done\n"
            "created_date: '2026-10-20'\n---\n## Description\nLegacy.\n"
        )
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
        )
        self.commit()
        self.run_cli("import", "backlog-md", "--keep-source")
        assert self.json("show", "2")["depends_on"] == []

    def test_import_removes_a_marker_delimited_backlog_block_after_init(self):
        legacy = self.root / "backlog/tasks"
        legacy.mkdir(parents=True)
        (legacy / "task-1.md").write_text(
            "---\nid: TASK-1\ntitle: Legacy\nstatus: To Do\ncreated_date: '2026-10-20'\n---\n\n"
            "## Description\n\nLegacy description.\n"
        )
        agents = self.root / "AGENTS.md"
        agents.write_text(
            "# Agents\n\n<!-- BACKLOG.MD GUIDELINES START -->\n<CRITICAL_INSTRUCTION>\n"
            "## Backlog.md Workflow\n\nOld instructions.\n</CRITICAL_INSTRUCTION>\n"
            "<!-- BACKLOG.MD GUIDELINES END -->\n"
        )
        self.run_cli("init")
        self.commit()

        self.run_cli("import", "backlog-md", "--keep-source")

        updated = agents.read_text()
        assert "BACKLOG.MD" not in updated
        assert "Backlog.md Workflow" not in updated
        assert updated.count("## Chitty") == 1

    def write_legacy_task(self) -> Path:
        legacy = self.root / "backlog/tasks"
        legacy.mkdir(parents=True)
        source = legacy / "task-1.md"
        source.write_text(
            "---\nid: TASK-1\ntitle: Legacy\nstatus: To Do\ncreated_date: '2026-10-20'\n---\n\n"
            "## Description\n\nLegacy description.\n"
        )
        return source

    def test_import_refuses_untracked_files(self):
        source = self.write_legacy_task()

        result = self.run_cli("import", "backlog-md", exit_code=1)

        assert "working tree is dirty" in result.stderr
        assert "backlog/" in result.stderr
        assert source.exists()
        assert not (self.root / "chitty").exists()

    def test_import_refuses_modified_files_outside_the_backlog(self):
        source = self.write_legacy_task()
        self.commit()
        (self.root / "chitty.toml").write_text((self.root / "chitty.toml").read_text() + "\n")

        result = self.run_cli("import", "backlog-md", exit_code=1)

        assert "working tree is dirty" in result.stderr
        assert "chitty.toml" in result.stderr
        assert source.exists()
        assert not (self.root / "chitty").exists()

    def test_import_refuses_outside_a_git_repository(self):
        self.write_legacy_task()
        subprocess.run(["rm", "-rf", str(self.root / ".git")], check=True)

        result = self.run_cli("import", "backlog-md", exit_code=1)

        assert "cannot confirm a clean Git working tree" in result.stderr
        assert "not a git repository" in result.stderr
        assert not (self.root / "chitty").exists()

    def test_import_removes_tracked_tasks_but_not_other_files(self):
        source = self.write_legacy_task()
        note = self.root / "backlog/README.md"
        note.write_text("Keep me.\n")
        self.commit()

        self.run_cli("import", "backlog-md")

        assert not source.exists()
        assert note.exists()

    def test_import_removes_config_and_summarizes_declared_statuses(self):
        legacy = self.root / "backlog"
        tasks = legacy / "tasks"
        tasks.mkdir(parents=True)
        (tasks / "task-1.md").write_text(
            "---\nid: TASK-1\ntitle: Legacy\nstatus: Backburner\n"
            "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
        )
        config = legacy / "config.yml"
        config.write_text("statuses:\n  - Backburner\n")
        docs = legacy / "docs"
        docs.mkdir()
        self.commit()

        result = self.run_cli("import", "backlog-md")

        assert "1 tasks: Backburner -> backlog" in result.stdout
        assert "unknown status" not in result.stdout
        assert not config.exists()
        assert docs.exists()
        task = self.json("show", "1")
        assert task["status"] == "backlog"

    def test_import_backlog_md_converts_tasks_and_replaces_agent_block(self):
        legacy = self.root / "backlog/tasks"
        legacy.mkdir(parents=True)
        (legacy / "task-1.md").write_text(
            "---\nid: TASK-1\ntitle: Legacy\nstatus: To Do\ncreated_date: '2026-10-20'\n---\n\n"
            "## Description\n\nLegacy description.\n"
        )
        (self.root / "backlog/docs").mkdir()
        (self.root / "AGENTS.md").write_text("## Backlog.md Workflow\n\nOld instructions.\n")
        self.commit()

        result = self.run_cli("import", "backlog-md", "--keep-source")

        assert "left non-task directory" in result.stdout
        assert self.json("show", "1")["title"] == "Legacy"
        assert "## Chitty" in (self.root / "AGENTS.md").read_text()
        assert (self.root / "backlog").exists()
        refusal = self.run_cli("import", "backlog-md", exit_code=1)
        assert "already contains tasks" in refusal.stderr


class TestInbox(CliTestCase):
    def test_withdraw_and_output(self):
        self.run_cli("init")
        sent = self.run_cli("suggest", self.root.name, "Waiting").stdout.strip()
        ident, path = sent.split("  ")
        assert self.json("inbox")[0]["id"] == ident
        assert ident in self.run_cli("inbox").stdout
        for args in [
            ("title",),
            ("-d", ""),
            ("-d", "-"),
            ("--description-file", "-"),
            ("--create",),
            ("--task", ""),
            ("--observation",),
        ]:
            with patch("chitty.cli._stdin_text", side_effect=AssertionError("read stdin")):
                self.run_cli("suggest", self.root.name, "--withdraw", ident, *args, exit_code=2)
        result = self.run_cli("suggest", self.root.name, "--withdraw", ident)
        assert result.stdout.strip() == f"withdrew {ident} {path}"
        self.run_cli("suggest", self.root.name, "--withdraw", ident, exit_code=1)

    def test_unimportable_suggestions_are_rejected_without_poisoning_pull(self):
        self.run_cli("init")
        invalid = (
            ("\u2028", "description"),
            ("Ends in ---", "description"),
            ("Setext", "text\n---"),
        )
        inbox = Path.home() / ".local/share/chitty/inbox" / self.root.name
        for title, description in invalid:
            with self.subTest(title=title, description=description):
                self.run_cli("suggest", self.root.name, title, "-d", description, exit_code=1)
                assert list(inbox.glob("suggestion-*.md")) == []

        self.run_cli("suggest", self.root.name, "Importable", "-d", "description")
        pulled = self.run_cli("inbox", "--pull")
        assert "pulled TASK-1" in pulled.stdout
        assert list(inbox.glob("suggestion-*.md")) == []

    def test_inbox_lists_and_pulls_suggestions(self):
        self.run_cli("init")
        self.run_cli("suggest", self.root.name, "Waiting", "-d", "Inbox description")

        listed = self.run_cli("inbox")

        assert f"{self.root.name}  {date.today().isoformat()}  Waiting" in listed.stdout
        assert "chitty inbox --pull" in listed.stderr
        assert self.json("inbox")[0]["title"] == "Waiting"
        os.environ["CHITTY_ACTOR"] = "test-agent"
        pulled = self.run_cli("inbox", "--pull")
        assert "actor test-agent" in pulled.stdout
        assert "pulled TASK-1" in pulled.stdout
        empty = self.run_cli("inbox")
        assert empty.stdout == ""
        assert "no suggestions waiting" in empty.stderr

    def test_inbox_pull_with_ids(self):
        self.run_cli("init")
        self.run_cli("suggest", self.root.name, "First")
        self.run_cli("suggest", self.root.name, "Second")
        items = {item["title"]: item["id"] for item in self.json("inbox")}
        result = self.run_cli("inbox", "--pull", "--id", items["First"])
        assert [line for line in result.stdout.splitlines() if line.startswith("pulled ")] == [
            "pulled TASK-1"
        ]
        assert [item["title"] for item in self.json("inbox")] == ["Second"]
        self.run_cli("inbox", "--id", items["Second"], exit_code=2)
        self.run_cli("inbox", "--pull")
        assert self.json("inbox") == []

    def test_inbox_without_a_project_name_is_actionable(self):
        self.run_cli("init")
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace(f'project = "{self.root.name}"\n', ""))

        result = self.run_cli("inbox", exit_code=1)

        assert "this repository has no project name" in result.stderr

    def test_pull_only_explains_the_migration(self):
        self.run_cli("init")
        self.run_cli("suggest", self.root.name, "Waiting", "-d", "Inbox description")

        result = self.run_cli("pull", exit_code=2)

        assert "chitty inbox --pull" in result.stderr
        assert "chitty init" in result.stderr
        assert self.json("inbox")[0]["title"] == "Waiting"


class TestAddShowList(CliTestCase):
    def test_add_and_show(self):
        self.run_cli("add", "Rotate password", "-c", "human", "-d", "Prod DB.")
        result = self.run_cli(
            "add",
            "Add search",
            "-d",
            "Search things.",
            "--ac",
            "Matches title",
            "--ac",
            "Case-insensitive",
            "-l",
            "cli",
            "-p",
            "high",
            "--owner",
            "no",
            "--depends-on",
            "HUMAN-1",
        )
        path = self.root / "chitty/tasks/TASK-1--add-search.md"
        assert result.stdout == f"added TASK-1 {path}\n"
        assert 'owner: "no"\n' in path.read_text()
        shown = self.run_cli("show", "1").stdout
        assert "TASK-1\ntitle: Add search\nstatus: todo\nlabels: cli\n" in shown
        assert "depends_on: HUMAN-1\n" in shown
        assert f"created: {date.today().isoformat()}\n" in shown
        assert "## Acceptance Criteria\n\n1. [ ] Matches title\n2. [ ] Case-insensitive" in shown
        data = self.json("show", "TASK-1")
        assert data["owner"] == "no"
        assert data["acceptance_criteria"][1]["index"] == 2
        assert re.search(
            rf"^- {date.today().isoformat()}T\d{{2}}:\d{{2}}:\d{{2}}Z test-agent → todo$",
            data["history"],
        )
        assert "## History\n\n" in shown
        assert self.run_cli("path", "1").stdout == f"{path}\n"

    def test_add_note_file_reads_backticks_from_stdin(self):
        result = CliRunner().invoke(
            cli,
            ["add", "Piped note", "-d", "x", "--note-file", "-", "--json"],
            input="Keep `chitty list --all` unchanged.\n",
            catch_exceptions=False,
        )
        assert result.exit_code == 0, result.output
        assert (
            json.loads(result.stdout)["notes"].split("\n\n", 1)[1]
            == "Keep `chitty list --all` unchanged."
        )

    def test_add_backlog_uses_a_default_description(self):
        self.run_cli("add", "Explore sync", "-s", "backlog")

        task = self.json("show", "1")
        assert task["status"] == "backlog"
        assert task["description"] == "This ticket needs refining."
        self.run_cli("add", "Needs detail", "-s", "todo", exit_code=2)

    def test_add_errors(self):
        result = self.run_cli("add", "X", "-d", "x", "--depends-on", "HUMAN-4", exit_code=1)
        assert "no task HUMAN-4" in result.stderr
        result = self.run_cli("add", "X", "-d", "x", "-c", "nope", exit_code=1)
        assert "no context 'nope'" in result.stderr
        self.run_cli("add", "X", exit_code=2)

    def test_dynamic_completion_lists_contexts_and_active_ids_first(self):
        self.run_cli("add", "Task", "-d", "x")
        self.run_cli("add", "Human", "-c", "human", "-d", "x")
        self.run_cli("archive", "HUMAN-1")

        assert [item.value for item in _complete_context(None, None, "")] == ["tasks", "human"]
        assert [item.value for item in _complete_task_id(None, None, "")] == ["TASK-1", "HUMAN-1"]

    def test_dynamic_completion_outside_a_repo_is_silent(self):
        previous = os.getcwd()
        os.chdir(self.tmp)
        self.addCleanup(os.chdir, previous)

        assert _complete_context(None, None, "") == []
        assert _complete_task_id(None, None, "") == []

    def test_list_defaults_to_active_tasks_in_all_contexts(self):
        self.run_cli("add", "Backlog", "-s", "backlog")
        self.run_cli("add", "Done", "-d", "x")
        self.run_cli("edit", "2", "-s", "review")
        self.run_cli(
            "edit",
            "2",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.",
            "--override-review-independence",
        )
        self.run_cli("add", "Human todo", "-c", "human", "-d", "x")
        self.run_cli("add", "Human doing", "-c", "human", "-d", "x")
        self.run_cli("edit", "HUMAN-2", "-s", "doing")

        assert [task["id"] for task in self.json("list")] == ["HUMAN-1", "HUMAN-2"]
        assert [task["id"] for task in self.json("list", "-s", "backlog")] == ["TASK-1"]
        assert [task["id"] for task in self.json("list", "-s", "done")] == ["TASK-2"]
        assert [task["id"] for task in self.json("list", "-c", "human", "-c", "tasks")] == [
            "HUMAN-1",
            "HUMAN-2",
        ]

    def test_list_orders_and_displays_priority(self):
        self.run_cli("add", "Unset", "-d", "x")
        self.run_cli("add", "Low", "-d", "x", "-p", "low")
        self.run_cli("add", "High", "-d", "x", "-p", "high")
        self.run_cli("add", "Medium", "-d", "x", "-p", "medium")
        self.run_cli("add", "Doing high", "-d", "x", "-p", "high")
        self.run_cli("edit", "5", "-s", "doing")

        listed = self.run_cli("list")

        assert listed.stdout.splitlines() == [
            "TASK-3  📋 todo   ⏫  High",
            "TASK-4  📋 todo   ➖  Medium",
            "TASK-1  📋 todo       Unset",
            "TASK-2  📋 todo   ⏬  Low",
            "TASK-5  🔨 doing  ⏫  Doing high",
        ]
        tasks = self.json("list")
        assert [task["id"] for task in tasks] == ["TASK-3", "TASK-4", "TASK-1", "TASK-2", "TASK-5"]
        assert [task["priority"] for task in tasks] == ["high", "medium", None, "low", "high"]

    def test_list_puts_bug_tickets_first_within_each_status(self):
        self.run_cli("add", "High", "-d", "x", "-p", "high")
        self.run_cli("add", "Bug low", "-d", "x", "-p", "low", "-l", "bug")
        self.run_cli("add", "Bug unset", "-d", "x", "-l", "bug")
        self.run_cli("add", "Doing high", "-d", "x", "-p", "high")
        self.run_cli("add", "Doing bug", "-d", "x", "-l", "bug")
        self.run_cli("add", "Near miss", "-d", "x", "-p", "high", "-l", "Bug", "-l", "bugs")
        self.run_cli("edit", "4", "-s", "doing")
        self.run_cli("edit", "5", "-s", "doing")
        assert [task["id"] for task in self.json("list")] == [
            "TASK-3",
            "TASK-2",
            "TASK-1",
            "TASK-6",
            "TASK-5",
            "TASK-4",
        ]

    def test_list_shows_every_status_glyph(self):
        self.run_cli("add", "Backlog", "-s", "backlog")
        self.run_cli("add", "Todo", "-d", "x")
        self.run_cli("add", "Doing", "-d", "x", "-s", "doing")
        self.run_cli("add", "Blocked", "-d", "x", "-s", "blocked", "--note", "reason")
        self.run_cli("add", "Review", "-d", "x", "-s", "review")
        self.run_cli(
            "add",
            "Done",
            "-d",
            "x",
            "-s",
            "review",
        )
        self.run_cli(
            "edit",
            "6",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.",
            "--override-review-independence",
        )

        listed = self.run_cli("list", "--all").stdout
        for glyph, status in (
            ("💤", "bklog"),
            ("📋", "todo "),
            ("🔨", "doing"),
            ("⛔", "blckd"),
            ("👀", "revw "),
            ("✅", "done "),
        ):
            assert f"{glyph} {status}" in listed

    def test_list_shortens_titles_to_the_configured_width(self):
        self.run_cli("add", "A title long enough to need cutting", "-d", "x", "-l", "cli")
        self.run_cli("add", "Short", "-d", "x")
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("format = 1", "format = 1\nlist_width = 40"))

        lines = self.run_cli("list").stdout.splitlines()

        assert lines == ["TASK-1  📋 todo   A title long e…  [cli]", "TASK-2  📋 todo   Short"]

    def test_list_width_defaults_to_one_hundred_columns(self):
        title = "word " * 30
        self.run_cli("add", title.strip(), "-d", "x")

        line = self.run_cli("list").stdout.splitlines()[0]

        assert len(line) + 1 == 100  # the status glyph takes two columns
        assert line.endswith("…")

    def test_list_shows_status_glyphs_and_skip_reasons(self):
        self.run_cli("add", "Backlog", "-s", "backlog")
        self.run_cli("add", "Done", "-d", "x")
        self.run_cli("edit", "2", "-s", "review")
        self.run_cli(
            "edit",
            "2",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.",
            "--override-review-independence",
        )
        self.run_cli("add", "Waiting", "-d", "x", "--depends-on", "1")
        self.run_cli("add", "Broken", "-d", "x")
        broken_path = self.root / "chitty/tasks/TASK-4--broken.md"
        broken_path.write_text(
            broken_path.read_text().replace("created:", "depends_on:\n  - TASK-99\ncreated:")
        )
        self.run_cli("add", "Human", "-d", "x", "--owner", "human")
        self.run_cli("add", "Doing", "-d", "x")
        doing_path = self.root / "chitty/tasks/TASK-6--doing.md"
        doing_path.write_text(
            doing_path.read_text().replace("created:", "depends_on:\n  - TASK-1\ncreated:")
        )
        self.run_cli("edit", "6", "-s", "doing")
        self.run_cli("add", "Review", "-d", "x")
        self.run_cli("edit", "7", "-s", "review")
        self.run_cli("add", "Planning", "-d", "x", "-s", "planning", "--depends-on", "1")
        self.run_cli("add", "Cold read", "-d", "x", "-s", "cold-read", "--depends-on", "1")
        self.run_cli("add", "Doing waiting", "-d", "x", "--depends-on", "1")
        self.run_cli("edit", "10", "-s", "doing")
        self.run_cli("add", "Owned doing", "-d", "x", "--owner", "agent", "--depends-on", "1")
        self.run_cli("edit", "11", "-s", "doing")
        self.run_cli("add", "Planning broken", "-d", "x", "-s", "planning")
        broken_planning = self.root / "chitty/tasks/TASK-12--planning-broken.md"
        broken_planning.write_text(
            broken_planning.read_text().replace("created:", "depends_on: [TASK-99]\ncreated:")
        )

        listed = self.run_cli("list", "--all")
        lines = listed.stdout.splitlines()
        assert lines == [
            "TASK-1   💤 bklog      🚧  Backlog",
            "TASK-8   📝 plnng  🔗      Planning",
            "TASK-12  📝 plnng  💔      Planning broken",
            "TASK-9   🔎 cold   🔗      Cold read",
            "TASK-3   📋 todo   🔗      Waiting",
            "TASK-4   📋 todo   💔      Broken",
            "TASK-5   📋 todo   👤      Human",
            "TASK-6   🔨 doing  🔗      Doing",
            "TASK-10  🔨 doing  🔗      Doing waiting",
            "TASK-11  🔨 doing  👤      Owned doing",
            "TASK-7   👀 revw           Review",
            "TASK-2   ✅ done           Done",
        ]
        assert "warning: TASK-4 depends on TASK-99" in listed.stderr
        assert "warning: TASK-12 depends on TASK-99" in listed.stderr
        entries = {entry["id"]: entry for entry in self.json("list", "--all")}
        assert entries["TASK-3"]["skipped"] == "🔗 waits on TASK-1"
        assert entries["TASK-4"]["skipped"].startswith("💔 TASK-4 depends on TASK-99")
        assert entries["TASK-11"]["skipped"] == "👤 agent"
        for task_id in ("TASK-8", "TASK-9", "TASK-10", "TASK-12"):
            assert entries[task_id]["skipped"] is None

    def test_list_marks_nonhuman_owned_work_as_skipped(self):
        self.run_cli("add", "Agent todo", "-d", "x", "--owner", "agent")
        self.run_cli("add", "Agent doing", "-d", "x", "--owner", "agent")
        self.run_cli("edit", "2", "-s", "doing")
        self.run_cli("add", "Agent review", "-d", "x", "-s", "review", "--owner", "agent")
        self.run_cli("add", "Ready", "-d", "x")

        lines = self.run_cli("list").stdout.splitlines()
        assert sum("👤  Agent" in line for line in lines) == 3
        assert "agent" not in self.run_cli("list").stdout
        assert self.run_cli("next").stdout == "work TASK-4\n"

    def test_list_preserves_context_and_numeric_order_for_priority_ties(self):
        for number in range(1, 11):
            self.run_cli("add", f"Task {number}", "-d", "x")
        self.run_cli("add", "Human task", "-c", "human", "-d", "x")

        expected = [*(f"TASK-{number}" for number in range(1, 11)), "HUMAN-1"]
        assert [line.split()[0] for line in self.run_cli("list").stdout.splitlines()] == expected
        assert [task["id"] for task in self.json("list")] == expected

    def test_list(self):
        self.run_cli("add", "Add search to the task list", "-d", "x", "-l", "search", "-l", "cli")
        self.run_cli("add", "Fix login", "-d", "Broken on Safari")
        for n in range(3, 11):
            self.run_cli("add", f"Task {n}", "-d", "x")
        self.run_cli("edit", "1", "-s", "doing")
        self.run_cli("archive", "10")
        lines = self.run_cli("list").stdout.splitlines()
        assert lines[0] == "TASK-2  📋 todo   Fix login"
        assert lines[1] == "TASK-3  📋 todo   Task 3"
        assert len(lines) == 9
        self.run_cli("edit", "2", "-s", "review")
        self.run_cli(
            "edit",
            "2",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.",
            "--override-review-independence",
        )
        assert len(self.json("list", "--all")) == 9
        self.run_cli("list", "--archived", exit_code=2)
        assert [t["id"] for t in self.json("list", "-s", "doing")] == ["TASK-1"]
        assert [t["id"] for t in self.json("list", "--search", "SAFARI", "-s", "done")] == [
            "TASK-2"
        ]
        assert [t["id"] for t in self.json("list", "-l", "cli", "-l", "search")] == ["TASK-1"]
        empty = self.run_cli("list", "-c", "human")
        assert empty.stdout == ""
        assert (
            "no tasks: contexts=human; "
            "statuses=to-plan,planning,cold-read,to-approve,todo,doing,blocked,error,review"
            in empty.stderr
        )
        assert self.json("list", "-c", "human") == []
        help_text = self.run_cli("list", "--help").stdout
        assert "--archived" not in help_text
        assert "Every status (never archived tasks)." in help_text
        assert "cold-read" in help_text

    def test_parent_options_removed_and_show_hides_children(self):
        self.run_cli("add", "Parent", "-d", "x")
        self.run_cli("add", "Child", "-d", "x")
        path = self.root / "chitty/tasks/TASK-2--child.md"
        path.write_text(path.read_text().replace("status: ", "parent: TASK-1\nstatus: ", 1))
        for args in (("add", "Other", "-d", "x"), ("edit", "1"), ("list",)):
            with self.subTest(command=args[0]):
                result = self.run_cli(*args, "--parent", "1", exit_code=2)
                assert "No such option '--parent'" in result.stderr
        assert "children:" not in self.run_cli("show", "1").stdout


class TestBlockedStatus(CliTestCase):
    def test_blocked_requires_note_and_is_listed_by_default(self):
        self.run_cli("add", "Wait", "-d", "x")
        failed = self.run_cli("edit", "1", "-s", "blocked", exit_code=1)
        assert "requires --note" in failed.stderr
        self.run_cli("edit", "1", "-s", "blocked", "--note", "Need a decision.")
        assert self.json("list")[0]["status"] == "blocked"


class TestReviewStatus(CliTestCase):
    def test_review_is_listed_and_required_before_done_by_default(self):
        refused = self.run_cli("add", "Done immediately", "-d", "x", "-s", "done", exit_code=1)
        assert "requires -s review first" in refused.stderr
        self.run_cli("add", "Review me", "-d", "x", "--ac", "Unfinished")
        refused = self.run_cli("edit", "1", "-s", "done", exit_code=1)
        assert "requires -s review first" in refused.stderr
        self.run_cli("edit", "1", "-s", "review")
        assert [task["id"] for task in self.json("list")] == ["TASK-1"]
        assert self.json("list")[0]["status"] == "review"
        assert not self.json("show", "1")["acceptance_criteria"][0]["checked"]
        os.environ["CHITTY_ACTOR"] = "reviewer"
        refused = self.run_cli("edit", "1", "-s", "doing", exit_code=1)
        assert "review → doing requires --note" in refused.stderr
        self.run_cli(
            "edit",
            "1",
            "-s",
            "doing",
            "--note",
            "Review found a problem.\n1: fail - unfinished",
        )
        os.environ["CHITTY_ACTOR"] = "test-agent"
        self.run_cli("edit", "1", "-s", "review")
        os.environ["CHITTY_ACTOR"] = "reviewer"
        self.run_cli(
            "edit",
            "1",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.\n1: pass - complete",
        )
        assert self.json("show", "1")["status"] == "done"

    def fail_review(self, reason, reviewer="reviewer"):
        self.run_cli("edit", "1", "-s", "review")
        os.environ["CHITTY_ACTOR"] = "reviewer"
        os.environ["CHITTY_ACTOR"] = reviewer
        result = self.run_cli("edit", "1", "-s", "doing", "--note", f"{reason}\n1: fail - {reason}")
        os.environ["CHITTY_ACTOR"] = "test-agent"
        return result

    def test_unblocking_escalated_ticket_clears_human_owner(self):
        self.run_cli("add", "Bounce", "-d", "x", "--ac", "Reviewable")
        for reason in ("First.", "Second.", "Third."):
            self.fail_review(reason)
        for status in ("cold-read", "planning", "todo"):
            self.run_cli("edit", "1", "-s", status)
        assert self.json("show", "1")["owner"] is None

        self.run_cli("edit", "1", "-s", "blocked", "--owner", "human", "--note", "Blocked")
        self.run_cli("edit", "1", "-s", "todo", "--owner", "human")
        assert self.json("show", "1")["owner"] == "human"

    def test_third_failed_review_escalates_to_a_human(self):
        self.run_cli("add", "Bounce", "-d", "x", "--ac", "Reviewable")
        self.fail_review("First.")
        self.fail_review("Second.")
        assert self.json("show", "1")["status"] == "doing"
        escalated = self.fail_review("Third.")
        assert "escalated to human review TASK-1" in escalated.stdout
        task = self.json("show", "1")
        assert (task["status"], task["owner"]) == ("blocked", "human")
        notes = task["notes"]
        assert "Third." in notes
        assert "failed review 3 times" in notes
        assert task["history"].endswith("review → blocked")

    def test_third_planning_return_reports_escalation(self):
        self.run_cli("add", "Bounce", "-d", "x")
        self.run_cli("edit", "1", "-s", "doing")
        for _ in range(2):
            self.run_cli("edit", "1", "-s", "to-plan", "--note", "Needs a decision")
            self.run_cli("edit", "1", "-s", "doing")
        result = self.run_cli("edit", "1", "-s", "to-plan", "--note", "Needs a decision")
        assert "escalated to human review TASK-1" in result.stdout
        task = self.json("show", "1")
        assert (task["status"], task["owner"]) == ("blocked", "human")

    def test_escalation_count_restarts_after_a_human_unblocks(self):
        self.run_cli("add", "Bounce", "-d", "x")
        for reason in ("First.", "Second.", "Third."):
            self.fail_review(reason)
        self.run_cli("edit", "1", "-s", "doing", "--note", "Human: try again.")
        self.fail_review("Fourth.", reviewer="another-reviewer")
        assert self.json("show", "1")["status"] == "doing"

    def test_review_verdict_requires_complete_matching_lines(self):
        self.run_cli("add", "Review me", "-d", "x", "--ac", "First", "--ac", "Second")
        self.run_cli("edit", "1", "-s", "review")
        os.environ["CHITTY_ACTOR"] = "reviewer"
        before = self.json("show", "1")
        invalid = (
            "Reviewed: ready.",
            "Reviewed: ready.\n1: maybe - no",
            "Reviewed: ready.\n1: pass - one\n1: pass - duplicate\n2: pass - two",
            "Reviewed: ready.\n1: pass - one\n2: pass - two\n3: pass - extra",
            "Reviewed: ready.\n1: fail - one\n2: pass - two",
        )
        for note in invalid:
            refused = self.run_cli("edit", "1", "-s", "done", "--note", note, exit_code=1)
            assert (
                "review verdict lines" in refused.stderr
                or "every verdict to be pass" in refused.stderr
            )
            assert self.json("show", "1") == before
        self.run_cli(
            "edit",
            "1",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.\n1: pass - one\n2: pass - two",
        )

    def test_review_verdict_allows_a_failed_review_and_requires_a_failure(self):
        self.run_cli("add", "Review me", "-d", "x", "--ac", "First")
        self.run_cli("edit", "1", "-s", "review")
        os.environ["CHITTY_ACTOR"] = "reviewer"
        refused = self.run_cli(
            "edit", "1", "-s", "doing", "--note", "Review\n1: pass - good", exit_code=1
        )
        assert "at least one fail verdict" in refused.stderr
        assert "defect: fail - <reason>" in refused.stderr
        assert self.json("show", "1")["status"] == "review"
        self.run_cli(
            "edit", "1", "-s", "doing", "--note", "Review\n1: pass - good\ndefect: fail - bad"
        )
        assert self.json("show", "1")["status"] == "doing"

    def test_self_review_requires_an_explicit_override_flag(self):
        self.run_cli("add", "Review me", "-d", "x", "--ac", "Reviewable")
        self.run_cli("edit", "1", "-s", "review")

        refused = self.run_cli(
            "edit",
            "1",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.\n1: pass - ready",
            exit_code=1,
        )

        assert "test-agent cannot review this task" in refused.stderr
        self.run_cli(
            "edit",
            "1",
            "-s",
            "done",
            "--note",
            "Reviewed: emergency approval.\n1: pass - ready",
            "--override-review-independence",
        )
        assert "overrode review independence" in self.json("show", "1")["history"]

    def test_show_reports_the_callers_review_work(self):
        self.run_cli("add", "Review me", "-d", "x")
        self.run_cli("edit", "1", "--plan", "Implement it.")

        shown = self.run_cli("show", "1").stdout

        assert "worked on: wrote the plan" in shown

    def test_review_can_be_disabled(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
        )
        self.run_cli("add", "Done directly", "-d", "x")
        self.run_cli("edit", "1", "-s", "done")

    def test_context_review_override_can_disable_the_repository_default(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace('prefix = "HUMAN"', 'prefix = "HUMAN"\nreview = false')
        )

        self.run_cli("add", "Human done directly", "-c", "human", "-d", "x", "-s", "done")
        refused = self.run_cli("add", "Task needs review", "-d", "x", "-s", "done", exit_code=1)

        assert "requires -s review first" in refused.stderr

    def test_context_review_override_can_require_review(self):
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text()
            .replace("autocommit = false", "autocommit = false\nreview = false")
            .replace('prefix = "HUMAN"', 'prefix = "HUMAN"\nreview = true')
        )

        self.run_cli("add", "Task done directly", "-d", "x", "-s", "done")
        refused = self.run_cli(
            "add", "Human needs review", "-c", "human", "-d", "x", "-s", "done", exit_code=1
        )

        assert "requires -s review first" in refused.stderr


class TestEdit(CliTestCase):
    def setUp(self):
        super().setUp()
        self.run_cli("add", "Blocker", "-c", "human", "-d", "x")
        self.run_cli("add", "Task", "-d", "Describe.", "--ac", "One", "--ac", "Two", "-l", "a")
        self.path = self.root / "chitty/tasks/TASK-1--task.md"

    def test_note_requires_exactly_one_text_source(self):
        file = self.root / "note.txt"
        file.write_text("File text", encoding="utf-8")
        before = self.path.read_bytes()
        for args, message in (
            (("1", "Text", "--file", str(file)), "give TEXT or --file, not both"),
            (("1",), "give TEXT or --file"),
        ):
            with self.subTest(args=args):
                result = self.run_cli("note", *args, exit_code=2)
                assert message in result.output
                assert self.path.read_bytes() == before

    def test_planning_claim_refuses_other_actor_writes_until_released(self):
        with patch.dict(os.environ, {"CHITTY_ACTOR": "one"}):
            self.run_cli("edit", "TASK-1", "-s", "planning")
        before = self.path.read_text()
        with patch.dict(os.environ, {"CHITTY_ACTOR": "two"}):
            for args in (
                ("note", "TASK-1", "x"),
                ("edit", "TASK-1", "-s", "done"),
                ("edit", "TASK-1", "-s", "backlog"),
                ("archive", "TASK-1"),
            ):
                result = self.run_cli(*args, exit_code=1)
                assert "being planned by one" in result.output
                assert self.path.read_text() == before
            self.run_cli("edit", "TASK-1", "-s", "to-plan", "--note", "stale")

    def test_description_headings_cannot_create_sections(self):
        before = self.path.read_text()
        result = self.run_cli("edit", "1", "-d", "Text.\n\n## Plan\nInjected.", exit_code=1)
        assert "use ###" in result.stderr
        assert self.path.read_text() == before

        self.run_cli("edit", "1", "-d", "Text.\n\n### Plan\nKept here.")
        assert "### Plan" in self.json("show", "1")["description"]

    def test_replace_in_description_requires_exactly_one_nonempty_match(self):
        before = self.path.read_text()
        self.run_cli("edit", "1", "--replace-in-description", "Describe", "Explain here")
        assert self.json("show", "1")["description"] == "Explain here."
        for old, count in (("absent", "0"), ("e", "2")):
            snapshot = self.path.read_text()
            result = self.run_cli("edit", "1", "--replace-in-description", old, "x", exit_code=1)
            assert count in result.output
            assert self.path.read_text() == snapshot
        snapshot = self.path.read_text()
        self.run_cli("edit", "1", "--replace-in-description", "", "x", exit_code=1)
        assert self.path.read_text() == snapshot
        assert before != self.path.read_text()

    def test_replace_in_description_matches_wrapped(self):
        self.run_cli("edit", "1", "-d", "First alpha\n  beta.")
        self.run_cli("edit", "1", "--replace-in-description", "alpha beta", "replacement")
        assert self.json("show", "1")["description"] == "First replacement."

    def test_replace_in_description_refuses_wrapped_ambiguity(self):
        self.run_cli("edit", "1", "-d", "First alpha\n  beta and alpha\n  beta.")
        snapshot = self.path.read_text()
        result = self.run_cli(
            "edit",
            "1",
            "--replace-in-description",
            "First",
            "Changed",
            "--replace-in-description",
            "alpha beta",
            "replacement",
            exit_code=1,
        )
        assert "found 2" in result.output
        assert self.path.read_text() == snapshot

    def test_replace_in_description_applies_pairs_in_order(self):
        self.run_cli("edit", "1", "-d", "Describe this; retain that.")
        self.run_cli(
            "edit",
            "1",
            "--replace-in-description",
            "Describe",
            "Explain",
            "--replace-in-description",
            "retain",
            "preserve",
        )
        assert self.json("show", "1")["description"] == "Explain this; preserve that."
        history = self.path.read_text().split("## History", 1)[1]
        assert history.count("changed description") == 2

    def test_replace_in_description_checks_each_result_before_writing(self):
        self.run_cli("edit", "1", "-d", "Keep a b.")
        snapshot = self.path.read_text()
        result = self.run_cli(
            "edit",
            "1",
            "--replace-in-description",
            "a",
            "b",
            "--replace-in-description",
            "b",
            "c",
            exit_code=1,
        )
        assert "'b'" in result.output
        assert self.path.read_text() == snapshot

    def test_edit_everything(self):
        result = self.run_cli(
            "edit",
            "1",
            "--title",
            "Renamed",
            "-s",
            "doing",
            "--add-label",
            "b",
            "--rm-label",
            "a",
            "-p",
            "low",
            "--owner",
            "claude",
            "--depends-on",
            "HUMAN-1",
            "-d",
            "New description.",
            "--ac",
            "Three",
            "--check",
            "1",
            "--rm-ac",
            "2",
            "--plan",
            "Do it.",
            "--note",
            "Noted.",
        )
        data = self.json("show", "1")
        assert data["title"] == "Renamed"
        assert data["labels"] == ["b"]
        assert data["priority"] == "low"
        assert data["depends_on"] == ["HUMAN-1"]
        assert [(c["checked"], c["text"]) for c in data["acceptance_criteria"]] == [
            (True, "One"),
            (False, "Three"),
        ]
        assert data["plan"] == "Do it."
        assert re.search(
            r"^### \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ test-agent\n\nNoted\.$", data["notes"]
        )
        timestamp = rf"{date.today().isoformat()}T\d{{2}}:\d{{2}}:\d{{2}}Z"
        assert re.search(
            rf"^- {timestamp} test-agent → todo"
            rf"\n- {timestamp} test-agent: changed title, labels, priority, owner, dependencies, "
            rf"description, acceptance criteria, notes; wrote the plan; ticked acceptance criteria"
            rf"\n- {timestamp} test-agent todo → doing$",
            data["history"],
        )
        assert "actor test-agent" in result.stdout
        self.path = self.root / "chitty/tasks/TASK-1--renamed.md"
        assert self.path.exists()
        self.run_cli(
            "edit", "1", "-p", "", "--owner", "", "--plan", "", "--rm-depends-on", "HUMAN-1"
        )
        text = self.path.read_text()
        frontmatter_and_body, _ = text.split("## History", maxsplit=1)
        for gone in ("priority", "owner", "## Plan", "depends_on"):
            assert gone not in frontmatter_and_body

    def test_edit_appends_repeated_notes_in_order(self):
        self.run_cli("edit", "1", "--note", "First.", "--note", "Second.")
        data = self.json("show", "1")
        heading, body = data["notes"].split("\n\n", 1)
        assert re.search(r"^### \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ test-agent$", heading)
        assert body == "First.\n\nSecond."
        assert f"- {heading[4:]}: changed notes" in data["history"]
        self.run_cli("edit", "1", "--set-notes", "Verbatim")
        assert self.json("show", "1")["notes"] == "Verbatim"

    def test_edit_rm_note_replaces_one_note(self):
        with patch.dict(os.environ, {"CHITTY_ACTOR": "first"}):
            self.run_cli("edit", "1", "--note", "First")
        with patch.dict(os.environ, {"CHITTY_ACTOR": "second"}):
            self.run_cli("edit", "1", "--note", "Second")
        first = self.json("show", "1")["notes"].splitlines()[0][4:]
        with patch.dict(os.environ, {"CHITTY_ACTOR": "third"}):
            self.run_cli("edit", "1", "--rm-note", first, "--note", "new")
        shown = self.run_cli("show", "1").stdout
        assert "### " + first not in shown
        assert "second\n\nSecond" in shown
        assert "third\n\nnew" in shown
        assert "removed note " + first in shown
        self.run_cli("edit", "1", "--rm-note", first, "--set-notes", "x", exit_code=1)
        self.run_cli("edit", "1", "-s", "review")
        before = self.run_cli("show", "1").stdout
        self.run_cli("edit", "1", "--rm-note", first, exit_code=1)
        assert self.run_cli("show", "1").stdout == before

    def test_edit_replaces_notes_and_records_history(self):
        self.run_cli("add", "Notes", "-d", "x", "--note", "First", "--note", "Second")
        self.run_cli("edit", "1", "--set-notes", "Only this")
        shown = self.run_cli("show", "1").stdout
        assert "## Notes\n\nOnly this" in shown
        assert "replaced notes" in shown
        self.run_cli("edit", "1", "--set-notes", "")
        assert "## Notes" not in self.run_cli("show", "1").stdout

    def test_set_notes_rejects_append_and_review_without_writing(self):
        self.run_cli("add", "Notes", "-d", "x", "--note", "First")
        before = self.run_cli("show", "1").stdout
        self.run_cli("edit", "1", "--set-notes", "Replacement", "--note", "Append", exit_code=1)
        assert self.run_cli("show", "1").stdout == before
        self.run_cli("edit", "1", "-s", "review")
        before = self.run_cli("show", "1").stdout
        self.run_cli("edit", "1", "--set-notes", "Replacement", exit_code=1)
        assert self.run_cli("show", "1").stdout == before

    def test_edit_sets_criterion_in_place_and_unticks_it(self):
        self.run_cli("edit", "1", "--ac", "Three")
        self.run_cli("edit", "1", "--check", "2")
        self.run_cli("edit", "1", "--set-ac", "2", "Reworded")

        assert [
            (c["checked"], c["text"]) for c in self.json("show", "1")["acceptance_criteria"]
        ] == [(False, "One"), (False, "Reworded"), (False, "Three")]

    def test_edit_set_criterion_rejects_invalid_and_conflicting_numbers(self):
        original = self.path.read_text()
        result = self.run_cli("edit", "1", "--set-ac", "3", "Nope", exit_code=1)
        assert "--set-ac 3: there are 2 acceptance criteria" in result.stderr
        assert self.path.read_text() == original

        result = self.run_cli("edit", "1", "--set-ac", "2", "Nope", "--rm-ac", "2", exit_code=1)
        assert "criterion 2 is given to both --set-ac and --rm-ac" in result.stderr
        assert self.path.read_text() == original

    def test_edit_set_criterion_is_rejected_in_review(self):
        self.run_cli("edit", "1", "-s", "review")
        original = self.path.read_text()
        result = self.run_cli("edit", "1", "--set-ac", "1", "Nope", exit_code=1)
        assert "--set-ac is not allowed while a task is in review" in result.stderr
        assert self.path.read_text() == original

        result = self.run_cli(
            "edit",
            "1",
            "-s",
            "done",
            "--set-ac",
            "1",
            "Nope",
            "--note",
            "Reviewed: ready.\n1: pass - checked\n2: pass - checked",
            exit_code=1,
        )
        assert "--set-ac is not allowed while a task is in review" in result.stderr
        assert self.path.read_text() == original

    def test_edit_rejects_adding_criterion_in_review(self):
        self.run_cli("edit", "1", "-s", "review")
        original = self.path.read_text()

        result = self.run_cli("edit", "1", "--ac", "Unexpected", exit_code=1)

        assert "--ac is not allowed while a task is in review" in result.stderr
        assert self.path.read_text() == original

    def test_edit_rejects_removing_criterion_in_review(self):
        self.run_cli("edit", "1", "-s", "review")
        original = self.path.read_text()

        result = self.run_cli("edit", "1", "--rm-ac", "1", exit_code=1)

        assert "--rm-ac is not allowed while a task is in review" in result.stderr
        assert self.path.read_text() == original

    def test_edit_rejects_removing_criterion_when_completing_review(self):
        self.run_cli("edit", "1", "-s", "review")
        original = self.path.read_text()
        result = CliRunner().invoke(
            cli,
            [
                "edit",
                "1",
                "-s",
                "done",
                "--rm-ac",
                "1",
                "--note",
                "Reviewed: ready.\n1: pass - checked\n2: pass - checked",
            ],
            env={"CHITTY_ACTOR": "reviewer"},
            catch_exceptions=False,
        )

        assert result.exit_code == 1, result.output
        assert "--rm-ac is not allowed while a task is in review" in result.output
        assert self.path.read_text() == original

    def test_edit_can_add_criterion_when_entering_review(self):
        self.run_cli("edit", "1", "-s", "doing")
        self.run_cli("edit", "1", "-s", "review", "--ac", "New criterion")
        assert len(self.json("show", "1")["acceptance_criteria"]) == 3

    def test_edit_note_file_reads_backticks_from_stdin(self):
        result = CliRunner().invoke(
            cli,
            ["edit", "1", "--note-file", "-"],
            input="Keep `chitty list --all` unchanged.\n",
            catch_exceptions=False,
        )
        assert result.exit_code == 0, result.output
        assert (
            self.json("show", "1")["notes"].split("\n\n", 1)[1]
            == "Keep `chitty list --all` unchanged."
        )

    def test_edit_note_file_follows_inline_notes(self):
        note_file = self.tmp / "note.md"
        note_file.write_text("From a file.")

        self.run_cli("edit", "1", "--note", "Inline.", "--note-file", str(note_file))

        assert self.json("show", "1")["notes"].split("\n\n", 1)[1] == "Inline.\n\nFrom a file."

    def test_note_appends_a_note(self):
        self.run_cli("note", "1", "Started work.")

        assert self.json("show", "1")["notes"].split("\n\n", 1)[1] == "Started work."

    def test_unchanged_edit_does_not_write(self):
        before = self.path.read_text()
        assert self.run_cli("edit", "1", "-s", "todo").stdout == "unchanged TASK-1\n"
        assert self.path.read_text() == before

    def test_files(self):
        plan = self.tmp / "plan.md"
        plan.write_text("Step one.\n\nStep two.\n")
        self.run_cli("edit", "1", "--plan-file", str(plan))
        assert self.json("show", "1")["plan"] == "Step one.\n\nStep two."
        result = CliRunner().invoke(cli, ["edit", "1", "--description-file", "-"], input="Piped.\n")
        assert result.exit_code == 0, result.output
        assert self.json("show", "1")["description"] == "Piped."

    def test_errors(self):
        cases = {
            ("edit", "1"): "nothing to change",
            ("edit", "1", "--check", "3"): "there are 2",
            ("edit", "1", "--rm-label", "zzz"): "no label 'zzz'",
            (
                "edit",
                "1",
                "-p",
                "urgent",
            ): "priority 'urgent' is not configured; choose from high, medium, low",
            ("edit", "1", "-d", ""): "use ###",
            ("edit", "1", "--plan", "x", "--plan-file", "-"): "not both",
            ("edit", "9", "-s", "done"): "no task TASK-9",
            ("edit", "1", "--depends-on", "TASK-9"): "no task TASK-9",
            ("edit", "1", "--plan", "# Heading"): "use ###",
        }
        for args, message in cases.items():
            with self.subTest(args=args):
                result = CliRunner().invoke(cli, list(args), catch_exceptions=False)
                assert result.exit_code != 0
                assert message in result.stderr


class TestCrossBranchWrites(CliTestCase):
    def setUp(self):
        super().setUp()
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("branch", "-M", "main")
        self.commit_seconds = 0
        self.run_cli("add", "Task", "-d", "Describe.")
        self.commit("main task")
        self.path = self.root / "chitty/tasks/TASK-1--task.md"

    def git(self, *args: str, cwd: Path | None = None) -> None:
        subprocess.run(["git", *args], cwd=cwd or self.root, check=True, capture_output=True)

    def commit(self, message: str, cwd: Path | None = None) -> None:
        self.commit_seconds += 1
        environment = {
            **os.environ,
            "GIT_AUTHOR_DATE": f"2026-10-23T00:00:{self.commit_seconds:02}+00:00",
            "GIT_COMMITTER_DATE": f"2026-10-23T00:00:{self.commit_seconds:02}+00:00",
        }
        self.git("add", "--all", cwd=cwd)
        subprocess.run(
            ["git", "commit", "--quiet", "-m", message],
            cwd=cwd or self.root,
            check=True,
            capture_output=True,
            env=environment,
        )

    def claim_on_worker(self, worktree: Path | None = None) -> None:
        root = worktree or self.root
        path = root / "chitty/tasks/TASK-1--task.md"
        path.write_text(path.read_text().replace("status: todo", "status: doing"))
        self.commit("claim task", cwd=worktree)

    def test_refuses_all_single_ticket_writes_from_another_worktree(self):
        worktree = self.tmp / "task-1"
        self.git("worktree", "add", "--quiet", "-b", "task-1", str(worktree))
        self.addCleanup(self.git, "worktree", "remove", "--force", str(worktree))
        self.claim_on_worker(worktree)
        before = self.path.read_text()

        for args in (
            ("edit", "1", "--note", "Blocked."),
            ("note", "1", "Blocked."),
            ("move", "1", "human"),
            ("archive", "1"),
        ):
            with self.subTest(args=args):
                result = self.run_cli(*args, exit_code=1)
                assert "task-1" in result.stderr
                assert str(worktree) in result.stderr
                assert self.path.read_text() == before
                self.git("reset", "--hard", "HEAD")
                self.git("clean", "-fd")

    def test_refuses_a_branch_without_a_worktree(self):
        self.git("checkout", "--quiet", "-b", "task-1")
        self.claim_on_worker()
        self.git("checkout", "--quiet", "main")

        result = self.run_cli("note", "1", "Blocked.", exit_code=1)

        assert "task-1" in result.stderr
        assert "git switch task-1" in result.stderr

    def test_refuses_a_remote_tracking_branch(self):
        remote = self.tmp / "remote.git"
        self.git("init", "--bare", "--quiet", str(remote))
        self.git("remote", "add", "origin", str(remote))
        self.git("checkout", "--quiet", "-b", "task-1")
        self.claim_on_worker()
        self.git("push", "--quiet", "origin", "task-1")
        self.git("checkout", "--quiet", "main")
        self.git("branch", "-D", "task-1")

        result = self.run_cli("note", "1", "Blocked.", exit_code=1)

        assert "origin/task-1" in result.stderr
        assert "git switch --track origin/task-1" in result.stderr

    def test_allows_writes_in_the_branch_with_the_latest_version(self):
        worktree = self.tmp / "task-1"
        self.git("worktree", "add", "--quiet", "-b", "task-1", str(worktree))
        self.addCleanup(self.git, "worktree", "remove", "--force", str(worktree))
        self.claim_on_worker(worktree)
        previous = Path.cwd()
        os.chdir(worktree)
        try:
            self.run_cli("note", "1", "Continued work.")
        finally:
            os.chdir(previous)

    def test_allows_writes_from_a_new_worktree_with_no_commits_of_its_own(self):
        worktree = self.tmp / "task-1"
        self.git("worktree", "add", "--quiet", "-b", "task-1", str(worktree))
        self.addCleanup(self.git, "worktree", "remove", "--force", str(worktree))
        previous = Path.cwd()
        os.chdir(worktree)
        try:
            self.run_cli("edit", "1", "-s", "doing")
        finally:
            os.chdir(previous)

        worktree_task = worktree / "chitty/tasks/TASK-1--task.md"
        assert "status: doing" in worktree_task.read_text()
        assert "status: todo" in self.path.read_text()

    def test_allows_writes_when_an_earlier_sorting_branch_holds_the_same_version(self):
        self.git("branch", "aaa")

        self.run_cli("note", "1", "Still on main.")

        assert "Still on main." in self.path.read_text()


class TestCheck(CliTestCase):
    def test_check(self):
        self.run_cli("add", "One", "-d", "x")
        assert self.run_cli("check").stdout == ""
        path = self.root / "chitty/tasks/TASK-1--one.md"
        path.write_text(path.read_text().replace("status: todo", "status: unknown"))
        result = self.run_cli("check", exit_code=1)
        assert f"{path}: status:" in result.stdout
        assert "1 problem(s)" in result.stderr
        result = self.run_cli("check", "--json", str(path), exit_code=1)
        assert json.loads(result.stdout)[0]["path"] == str(path)
        path.write_text(path.read_text().replace("status: unknown", "status: todo"))
        path.write_text(path.read_text().replace("## History", "## History\n\nnot a history line"))
        result = self.run_cli("check", exit_code=1)
        assert "History' may only contain" in result.stdout

    def test_criteria_warning_does_not_fail_check(self):
        self.run_cli(
            "add",
            "Many",
            "-d",
            "x",
            "--ac",
            "A",
            "--ac",
            "B",
            "--ac",
            "C",
            "--ac",
            "D",
            "--ac",
            "E",
            "--ac",
            "F",
        )
        result = self.run_cli("check")
        assert "warning:" in result.stdout
        assert "chitty/tasks/TASK-1--many.md" in result.stdout

    def test_literal_asterisks_in_supplied_text(self):
        text = "files/*.jpg and `x*y`"
        expected = r"files/\*.jpg and `x*y`"
        self.run_cli("add", "Glob", "-d", text)
        path = next((self.root / "chitty/tasks").glob("TASK-1--*.md"))
        assert expected in path.read_text()
        for count, option in enumerate(("--note", "--ac", "--summary"), start=2):
            self.run_cli("edit", "1", option, text)
            assert path.read_text().count(expected) == count

    def test_warning_does_not_fail_check(self):
        self.run_cli("add", "Glob", "-d", "placeholder")
        path = next((self.root / "chitty/tasks").glob("TASK-1--*.md"))
        path.write_text(path.read_text().replace("placeholder", "static/photos/*.jpg"))

        result = self.run_cli("check")

        assert "warning:" in result.stdout
        warning = json.loads(self.run_cli("check", "--json").stdout)[0]
        assert warning["severity"] == "warning"


class TestMoveArchive(CliTestCase):
    def test_move(self):
        self.run_cli("add", "Needs a person", "-d", "x")
        self.run_cli("add", "Blocked", "-d", "x", "--depends-on", "1")
        result = self.run_cli("move", "1", "human")
        moved = self.root / "chitty/human/HUMAN-1--needs-a-person.md"
        blocked = self.root / "chitty/tasks/TASK-2--blocked.md"
        assert result.stdout == f"moved HUMAN-1 {moved}\nrewrote reference in {blocked}\n"
        assert self.json("show", "TASK-2")["depends_on"] == ["HUMAN-1"]
        assert self.json("show", "HUMAN-1")["moved_from"] == "TASK-1"
        assert "already in context" in self.run_cli("move", "HUMAN-1", "human", exit_code=1).stderr

    def test_delete_mode_removes_dependency_references(self):
        self.run_cli("add", "Done", "-d", "x")
        self.run_cli("add", "Dependent", "-d", "x", "--depends-on", "1")
        dependent_history = self.json("show", "2")["history"]
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
        )
        self.run_cli("edit", "1", "-s", "review")
        self.run_cli(
            "edit",
            "1",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.",
            "--override-review-independence",
        )

        result = self.run_cli("archive", "1")

        assert "deleted TASK-1" in result.stdout
        assert "removed dependency reference" in result.stdout
        dependent = self.json("show", "2")
        assert dependent["depends_on"] == []
        assert dependent["history"] == dependent_history

    def test_delete_mode_appends_no_history_to_the_deleted_task(self):
        self.run_cli("add", "Done", "-d", "x")
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
        )
        self.run_cli("edit", "1", "-s", "review")
        self.run_cli(
            "edit",
            "1",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.",
            "--override-review-independence",
        )
        history = self.json("show", "1")["history"]

        assert self.json("archive", "1")["history"] == history

    def test_archive_all_done_tasks(self):
        self.run_cli("add", "Task done", "-d", "x")
        self.run_cli("add", "Task dropped", "-d", "x")
        dropped = next((self.root / "chitty" / "tasks").glob("TASK-2--*.md"))
        dropped.write_text(dropped.read_text().replace("status: todo\n", "status: dropped\n"))
        original = dropped.read_bytes()
        self.run_cli("add", "Human done", "-c", "human", "-d", "x")
        self.run_cli("edit", "1", "-s", "review")
        self.run_cli(
            "edit",
            "1",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.",
            "--override-review-independence",
        )
        self.run_cli("edit", "HUMAN-1", "-s", "review")
        self.run_cli(
            "edit",
            "HUMAN-1",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.",
            "--override-review-independence",
        )

        result = self.run_cli("archive")

        assert result.stdout.splitlines() == [
            "archived TASK-1 actor test-agent",
            "archived HUMAN-1 actor test-agent",
        ]
        assert [task["id"] for task in self.json("archive")] == []
        assert self.json("show", "1")["archived"]
        assert self.json("show", "HUMAN-1")["archived"]
        assert dropped.read_bytes() == original

    def test_archive_restore(self):
        self.run_cli("add", "One", "-d", "x")
        assert self.json("archive", "1")["archived"]
        assert self.json("show", "1")["archived"]
        assert "(archived)" in self.run_cli("show", "1").stdout
        assert "restore" not in self.run_cli("--help").stdout
        self.run_cli("add", "Two", "-d", "x")
        assert self.json("show", "2")["id"] == "TASK-2"


class TestIgnoredUserContexts(CliTestCase):
    def test_contexts_file_warns_and_cannot_target_another_repo(self):
        path = self.config_home / "chitty" / "contexts.toml"
        path.parent.mkdir(parents=True)
        path.write_text("[contexts.notes]\nrepo = '/tmp/notes'\n")
        result = self.run_cli("add", "Idea", "-d", "x", "-c", "notes", exit_code=1)
        assert "contexts.toml is ignored" in result.stderr
        assert "no context 'notes'" in result.stderr


class TestIdentity(CliTestCase):
    def test_whoami_prefers_session_to_human(self):
        from chitty.actor import actor

        os.environ["CHITTY_ACTOR"] = "human"
        os.environ["PI_SESSION_ID"] = "session-123"
        expected = actor({"PI_SESSION_ID": "session-123"})
        assert self.run_cli("whoami").stdout.strip() == expected

    def test_whoami_and_pi_guide_diagnostic(self):
        os.environ["PI_SESSION_ID"] = "session-123"
        name = self.run_cli("whoami").stdout.strip()
        assert self.json("whoami") == {"actor": name}
        os.environ.pop("PI_SESSION_ID")
        os.environ["PI_CODING_AGENT"] = "true"
        os.environ.pop("CHITTY_ACTOR", None)
        assert "Set `CHITTY_ACTOR` when starting Pi" in self.run_cli("guide").stdout


class TestGuide(CliTestCase):
    def test_prints_the_agent_guide_outside_any_repo(self):
        os.chdir(self.tmp)
        assert self.run_cli("guide").stdout == managed_guide("runner")

    def test_prints_role_guides_without_a_repository(self):
        os.chdir(self.tmp)
        for role in ("work", "review", "plan"):
            with self.subTest(role=role):
                assert self.run_cli("guide", role).stdout == guide(
                    role, directory=Path.cwd(), workflow="runner"
                )
        for role in ("work", "review"):
            with self.subTest(role=role, ticket=True):
                assert self.run_cli(
                    "guide", role, "TASK-42"
                ).stdout == "Work only on Chitty ticket TASK-42.\n\n" + guide(
                    role, directory=Path.cwd(), workflow="runner"
                )

    def test_rejects_unknown_roles_and_ticket_planning(self):
        unknown = self.run_cli("guide", "writer", exit_code=1)
        assert (
            "unknown role 'writer'; choose from work, review, repair, plan, cold-read, setup"
            in unknown.stderr
        )
        plan_ticket = self.run_cli("guide", "plan", "TASK-42", exit_code=1)
        assert "does not take a ticket ID" in plan_ticket.stderr

    def test_role_guides_omit_the_pi_session_diagnostic(self):
        os.environ["PI_CODING_AGENT"] = "true"
        os.environ.pop("CHITTY_ACTOR", None)
        assert "Set `CHITTY_ACTOR` when starting Pi" in self.run_cli("guide").stdout
        for role in ("work", "review", "plan"):
            with self.subTest(role=role):
                assert "set `CHITTY_ACTOR`" not in self.run_cli("guide", role).stdout

    def test_help_points_agents_at_it(self):
        assert "chitty guide" in self.run_cli("--help").stdout
