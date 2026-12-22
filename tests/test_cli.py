import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
from datetime import UTC, date, datetime
from functools import partial
from pathlib import Path
from unittest.mock import patch

import click
import pytest
from click.testing import CliRunner
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

from chitty.cli import _complete_task_id
from chitty.cli import cli as command
from chitty.config import CHITTY_VERSION
from chitty.markdown import escape_literal_asterisks
from chitty.store import _add_missing_settings, guide, managed_guide
from tests import examples
from tests.conftest import CliRepo
from tests.support import CrossBranch, ticket_file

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
  `--owner human` task and depend on it. Leave `human` tasks in `todo` for people;
  never pick them up or block them.
- Found unrelated work on a ticket's branch? Use plain `chitty add`, which files
  it as `BACKLOG` for the planning session. A person planning should do this from
  the main checkout to get normal numbers. Use `--owner human` if a person must act.
  Suggest work for another project without touching its checkout using
  `chitty suggest PROJECT "title" -d "why"`. Don't do it in this session.
"""


@pytest.mark.parametrize(
    "args", [["list"], ["suggest", "example", "A title"], ["--help"], ["--version"]]
)
def test_removed_current_directory(tmp_path: Path, args: list[str]):
    directory = tmp_path / "removed"
    directory.mkdir()
    executable = Path(sys.executable).parent / "chitty"
    result = subprocess.run(
        [
            "sh",
            "-c",
            'cd "$1" && rmdir "$1" && shift && exec "$@"',
            "sh",
            str(directory),
            str(executable),
            *args,
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr == (
        "Error: the current directory no longer exists; "
        "change to another directory and run the command again\n"
    )


def test_main_removed_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys):
    from chitty.cli import main

    directory = tmp_path / "removed"
    directory.mkdir()
    monkeypatch.chdir(directory)
    directory.rmdir()
    try:
        with pytest.raises(SystemExit, match="1"):
            main()
    finally:
        monkeypatch.chdir(tmp_path)
    assert capsys.readouterr().err == (
        "Error: the current directory no longer exists; "
        "change to another directory and run the command again\n"
    )


def test_warns_for_missing_older_and_newer_setup_versions(cli: CliRepo, subtests: pytest.Subtests):
    """A missing, older, newer or unreadable `chitty_version` warns with the right fix, so users
    know whether to re-run `chitty init` or upgrade.
    """
    config = cli.root / "chitty.toml"
    original = config.read_text()
    # Derive "newer" from the running version: a fixed one goes stale on release.
    newer = f"{int(CHITTY_VERSION.split('.')[0]) + 1}.0.0"
    cases = (
        (None, f"an unknown version; this is {CHITTY_VERSION}. Run `chitty init`"),
        ("0.1.9", f"chitty 0.1.9; this is {CHITTY_VERSION}. Run `chitty init`"),
        (newer, f"chitty {newer}; upgrade chitty from {CHITTY_VERSION}"),
        ("1.0rc1", "recorded version '1.0rc1' cannot be read; run `chitty init`"),
    )
    line = f'chitty_version = "{CHITTY_VERSION}"\n'
    for recorded, warning in cases:
        with subtests.test(recorded=recorded):
            replacement = "" if recorded is None else f'chitty_version = "{recorded}"\n'
            config.write_text(original.replace(line, replacement))
            result = cli.run("list")
            assert warning in result.stderr
    config.write_text(original)
    assert "warning:" not in cli.run("list").stderr


@given(
    st.lists(st.integers(min_value=0), min_size=1).map(tuple),
    st.lists(st.integers(min_value=0), min_size=1).map(tuple),
)
def test_setup_version_warning_names_both_versions(recorded, current):
    from chitty.config import setup_version_warning

    old = ".".join(map(str, recorded))
    new = ".".join(map(str, current))
    message = setup_version_warning(old, new)
    if recorded == current:
        assert message is None
    else:
        assert message is not None
        assert old in message and new in message
        if recorded < current:
            assert "chitty init" in message
        else:
            assert "upgrade chitty" in message and "chitty init" not in message
    missing = setup_version_warning(None, new)
    assert missing is not None and "chitty init" in missing and new in missing


def test_warns_for_agent_command_without_prompt(cli: CliRepo):
    """`init` warns about an `agent_command` without `{prompt}` until it is fixed, so outdated
    commands get noticed.
    """
    result = cli.run("init")
    assert "warning: agent_command has no {prompt}" in result.stderr
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            'agent_command = "pi -p {prompt}"',
        )
    )
    result = cli.run("init")
    assert "has no {prompt}" not in result.stderr


def test_init_without_autocommit_does_not_commit(cli: CliRepo):
    """Without autocommit, `init` writes files but makes no commit, leaving the user to
    review them.
    """
    import subprocess

    subprocess.run(["git", "init"], cwd=cli.root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=cli.root, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=cli.root, check=True)
    subprocess.run(
        ["git", "commit", "--allow-empty", "-m", "base"],
        cwd=cli.root,
        check=True,
        capture_output=True,
    )
    before = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=cli.root, check=True, capture_output=True, text=True
    ).stdout.strip()
    result = cli.run("init")
    assert result.exit_code == 0, result.output
    after = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=cli.root, check=True, capture_output=True, text=True
    ).stdout.strip()
    status = subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=cli.root,
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    assert after == before
    assert status != ""


def test_stale_setup_allows_reads_but_blocks_writes_without_autocommit(cli: CliRepo):
    """A stale setup still allows reads but refuses writes until `chitty init` runs, so old rules
    never write tickets.
    """
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "0.0.0"'
        )
    )

    cli.run("list")
    result = cli.run("add", "-s", "todo", "Blocked", "-d", "x", exit_code=1)

    assert "run `chitty init`" in result.stderr


def test_newer_unknown_config_key_keeps_json_reads_valid(cli: CliRepo):
    """A newer config's unknown key warns on stderr only, so `--json` output stays parseable."""
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            f'chitty_version = "{CHITTY_VERSION}"',
            'chitty_version = "99.0.0"\nnew_setting = "supported later"',
        )
    )

    result = cli.run("list", "--json")

    assert json.loads(result.stdout) == []
    assert "new_setting" in result.stderr


def test_init_refuses_newer_config_without_changing_it(cli: CliRepo):
    """`init` refuses a config from a newer Chitty and leaves it alone, so an old install never
    downgrades it.
    """
    config = cli.root / "chitty.toml"
    original = config.read_text().replace(
        f'chitty_version = "{CHITTY_VERSION}"',
        'chitty_version = "99.0.0"\nnew_setting = "supported later"',
    )
    config.write_text(original)

    result = cli.run("init", exit_code=1)

    assert "needs Chitty 99.0.0 or later" in result.stderr
    assert config.read_text() == original


def test_newer_setup_blocks_writes(cli: CliRepo):
    """Writes are refused under a newer setup, so an old Chitty can't write tickets the newer rules
    would reject.
    """
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "99.0.0"'
        )
    )

    result = cli.run("add", "-s", "todo", "Blocked", "-d", "x", exit_code=1)

    assert "needs Chitty 99.0.0 or later" in result.stderr


def test_init_writes_main_branch_for_new_non_main_repository(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
):
    """A new repository on a branch other than `main` records it as `main_branch`, so landing
    targets the right branch.
    """
    target = cli.tmp / "fresh"
    target.mkdir()
    subprocess.run(["git", "init", "-b", "master"], cwd=target, check=True, capture_output=True)
    monkeypatch.chdir(target)
    cli.run("init")
    config = (target / "chitty.toml").read_text()
    assert 'main_branch = "master"' in config
    assert config.count("main_branch") == 1


def test_init_does_not_add_main_branch_to_existing_config(cli: CliRepo):
    """Re-running `init` never adds `main_branch` to an existing config, so whatever branch it runs
    on can't change the setting.
    """
    config = cli.root / "chitty.toml"
    with patch("chitty.store.git.current_branch", return_value="master"):
        cli.run("init")
    assert "main_branch" not in config.read_text()


def test_init_does_not_write_main_branch_on_main_or_detached_head(
    cli: CliRepo, subtests: pytest.Subtests, monkeypatch: pytest.MonkeyPatch
):
    """On main or detached with only a local main, the default needs no setting."""
    for name in ("main", "detached"):
        with subtests.test(name=name):
            target = cli.tmp / name
            target.mkdir()
            subprocess.run(
                ["git", "init", "-b", "main"], cwd=target, check=True, capture_output=True
            )
            subprocess.run(
                [
                    "git",
                    "-c",
                    "user.name=Test",
                    "-c",
                    "user.email=test@example.com",
                    "commit",
                    "--allow-empty",
                    "-m",
                    "base",
                ],
                cwd=target,
                check=True,
                capture_output=True,
            )
            if name == "detached":
                subprocess.run(
                    ["git", "checkout", "--detach"], cwd=target, check=True, capture_output=True
                )
            monkeypatch.chdir(target)
            cli.run("init")
            assert "main_branch" not in (target / "chitty.toml").read_text()


def test_init_does_not_write_main_branch_outside_git(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """`init` outside Git omits `main_branch`, since there is no branch to record."""
    target = cli.tmp / "outside-git"
    target.mkdir()
    monkeypatch.chdir(target)

    cli.run("init")

    assert "main_branch" not in (target / "chitty.toml").read_text()


def test_init(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """`init` writes a commented config, the tasks directory and a marked guide in `AGENTS.md`, and
    re-running it is idempotent.
    """
    target = cli.tmp / "fresh"
    target.mkdir()
    (target / "AGENTS.md").write_text("# Agents\n\nBe nice.\n")
    monkeypatch.chdir(target)
    first = cli.run("init", "--workflow", "runner")
    assert "project fresh registered on this machine; chitty forget fresh" in first.output
    config = (target / "chitty.toml").read_text()
    assert 'prefix = "TASK"' in config
    assert '# autoformat = "taidy format" # run on every written task file' in config
    assert (
        '# Runner settings need workflow = "runner"; re-run chitty init after changing it.'
        in config
    )
    assert '# setup = "make install" # project install command; needed for the runner' in config
    assert '# check = "make check" # project check command; needed for the runner' in config
    assert (
        '# agent_command = "pi -p {prompt}"'
        " # start one agent session (e.g. claude -p {prompt});"
        " can come from ~/.config/chitty/config.toml"
    ) in config
    assert "[agent_commands]\n# named alternatives chosen with chitty run --agent <name>" in config
    assert (
        '# "move" keeps completed task files in the archive; "delete" removes them\n'
        'archive = "move"'
    ) in config
    assert f'chitty_version = "{CHITTY_VERSION}"' in config
    assert "main_branch" not in config
    assert "review = true" in config
    assert (target / "chitty" / "tasks").is_dir()
    agents = (target / "AGENTS.md").read_text()
    assert agents.startswith(
        "# Agents\n\nBe nice.\n\n<!-- chitty:begin - managed by `chitty init`; "
        "edits here are replaced -->\n\n## Chitty\n"
    )
    assert "chitty guide work" in agents
    assert "chitty guide review" in agents
    assert "chitty guide plan" in agents
    assert "Run `chitty --help` for the command reference." in agents
    result = cli.run("init")
    assert result.stdout.endswith("already up to date\n")
    (target / "chitty.toml").unlink()
    cli.run("init", "--workflow", "runner")
    refreshed_agents = (target / "AGENTS.md").read_text()
    assert refreshed_agents == agents
    assert cli.json("add", "-s", "todo", "First", "-d", "x")["id"] == "TASK-1"


def test_init_marks_and_migrates_the_managed_guide(cli: CliRepo):
    """`init` wraps its guide in markers and migrates an unmarked legacy guide, keeping the user's
    text after it.
    """
    agents = cli.root / "AGENTS.md"
    cli.run("init")
    marked = agents.read_text()
    assert "<!-- chitty:begin - managed by `chitty init`; edits here are replaced -->\n\n" in marked
    assert "\n\n<!-- chitty:end -->\n" in marked
    assert "chitty:begin" not in managed_guide("runner")

    agents.write_text("# Before\n\n" + LEGACY_MANAGED_GUIDE + "\n## After\n\nKeep this.\n")
    result = cli.run("init")
    migrated = agents.read_text()
    assert "migrated Chitty guide markers" in result.stderr
    assert "\n<!-- chitty:end -->\n\n## After\n" in migrated
    assert "Keep this.\n" in migrated


def test_init_replaces_only_a_marked_guide(cli: CliRepo):
    """`init` replaces only the text between its markers, and the result survives prettier, so user
    text and formatters are safe.
    """
    agents = cli.root / "AGENTS.md"
    cli.run("init")
    original = agents.read_text()
    agents.write_text("Before\n\n" + original + "\nAfter\n\nUnheaded text\n")
    marked_guide = "A backslash: \\ path\n\n" + managed_guide("runner").rstrip("\n")
    with patch("chitty.store.managed_guide", return_value=marked_guide):
        cli.run("init")
        updated = agents.read_text()
        assert updated.startswith("Before\n\n")
        assert updated.endswith("After\n\nUnheaded text\n")
        assert updated.count("chitty:begin") == 1
        assert updated.count("chitty:end") == 1
        assert "A backslash: \\ path" in updated
        assert cli.run("init").stdout.endswith("already up to date\n")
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


def test_init_rejects_damaged_guide_markers(cli: CliRepo):
    """`init` refuses unpaired or repeated guide markers without writing, so it never deletes user
    text by guessing.
    """
    agents = cli.root / "AGENTS.md"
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
        result = cli.run("init", exit_code=1)
        assert "AGENTS.md" in result.stderr
        assert agents.read_text() == content


def test_stale_writes_warn_and_skip_damaged_guide_upgrade(cli: CliRepo):
    """With damaged guide markers a write skips the setup upgrade with a warning but still succeeds,
    so a bad `AGENTS.md` doesn't block work.
    """
    agents = cli.root / "AGENTS.md"
    agents.write_text("<!-- chitty:end -->\n")
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "0.0.0"')
        .replace("autocommit = false", "autocommit = true")
    )
    git_output(cli, "init", "--quiet")
    git_output(cli, "config", "user.email", "test@example.com")
    git_output(cli, "config", "user.name", "Test")
    result = cli.run("add", "-s", "todo", "Allowed", "-d", "x")
    assert "skipping repository setup upgrade" in result.stderr
    assert "Allowed" in (cli.root / "chitty" / "tasks" / "TASK-1--allowed.md").read_text()
    assert 'chitty_version = "0.0.0"' in config.read_text()


def test_init_adds_missing_runner_settings(cli: CliRepo):
    """`init` adds missing runner settings as comments only, so it never turns on behaviour the user
    didn't choose.
    """
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace('check = "true"\n', "")
        .replace('agent_command = "pi --chitty-{mode} {id}"\n', "")
    )

    cli.run("init")
    settings = tomllib.loads(config.read_text())
    assert not settings.get("contexts")
    assert '# setup = "make install"' in config.read_text()
    assert '# check = "make check"' in config.read_text()
    assert '# agent_command = "pi -p {prompt}"' in config.read_text()
    assert settings.get("setup") is None
    assert settings.get("agent_command") is None
    assert cli.run("init").stdout.endswith("already up to date\n")


def test_init_refuses_a_linked_worktree_without_changes(
    cli: CliRepo, request: pytest.FixtureRequest
):
    """`init` in a linked worktree refuses, names the main checkout and changes nothing, so setup
    only changes on `main`.
    """
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    git_output(cli, "init", "--quiet")
    git_output(cli, "config", "user.email", "test@example.com")
    git_output(cli, "config", "user.name", "Test")
    git_output(cli, "add", "chitty.toml")
    git_output(cli, "commit", "--quiet", "-m", "configure")
    cli.run("init")
    git_output(cli, "add", "--all")
    git_output(cli, "commit", "--allow-empty", "--quiet", "-m", "setup")
    worktree = cli.tmp / "worktree"
    git_output(cli, "worktree", "add", "--quiet", "-b", "worker", str(worktree))
    request.addfinalizer(
        partial(
            subprocess.run,
            ["git", "worktree", "remove", "--force", str(worktree)],
            cwd=cli.root,
            check=True,
        )
    )
    config = worktree / "chitty.toml"
    agents = worktree / "AGENTS.md"
    original_config = config.read_bytes()
    original_agents = agents.read_bytes()

    previous = Path.cwd()
    os.chdir(worktree)
    try:
        result = cli.run("init", exit_code=1)
    finally:
        os.chdir(previous)

    assert str(cli.root) in result.stderr
    assert config.read_bytes() == original_config
    assert agents.read_bytes() == original_agents


def test_init_adds_worktrees_to_gitignore(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """`init` adds `.worktrees/` to `.gitignore` once, so ticket worktrees are never committed."""
    target = cli.tmp / "worktrees"
    target.mkdir()
    (target / ".gitignore").write_text(".env\n")
    monkeypatch.chdir(target)

    cli.run("init")

    assert (target / ".gitignore").read_text() == ".env\n.worktrees/\n"
    cli.run("init")
    assert (target / ".gitignore").read_text() == ".env\n.worktrees/\n"


def test_init_autocommit_commits_only_setup_files_and_is_idempotent(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
):
    """`init --autocommit` commits just its setup files, links `CLAUDE.md` to `AGENTS.md`, and makes
    no commit when re-run.
    """
    target = cli.tmp / "autocommit"
    target.mkdir()
    monkeypatch.chdir(target)
    subprocess.run(["git", "init", "--quiet"], cwd=target, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=target, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=target, check=True)
    cli.run("init", "--autocommit")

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
    assert git_status(target) == ""

    commits = subprocess.run(
        ["git", "rev-list", "--count", "HEAD"],
        cwd=target,
        capture_output=True,
        check=True,
        text=True,
    ).stdout
    assert cli.run("init", "--autocommit").stdout.endswith("already up to date\n")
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


def test_init_autocommit_stages_ignored_claude_without_other_ignored_files(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
):
    """`init --autocommit` commits an ignored `CLAUDE.md` but no other ignored file, so the agent
    guide is always shared.
    """
    target = cli.tmp / "ignored-claude"
    target.mkdir()
    monkeypatch.chdir(target)
    subprocess.run(["git", "init", "--quiet"], cwd=target, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=target, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=target, check=True)
    (target / ".gitignore").write_text("CLAUDE.md\nignored.txt\n")
    subprocess.run(["git", "add", ".gitignore"], cwd=target, check=True)
    subprocess.run(
        ["git", "commit", "--quiet", "-m", "ignore generated files"], cwd=target, check=True
    )
    (target / "ignored.txt").write_text("leave untracked and ignored\n")

    cli.run("init", "--autocommit")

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


def test_init_autocommit_refuses_a_dirty_working_tree(cli: CliRepo):
    """`init --autocommit` refuses a dirty tree before writing, so user changes never land in its
    commit.
    """
    git_output(cli, "init", "--quiet")
    git_output(cli, "config", "user.email", "test@example.com")
    git_output(cli, "config", "user.name", "Test")
    git_output(cli, "add", "chitty.toml")
    git_output(cli, "commit", "--quiet", "-m", "initial")
    config = cli.root / "chitty.toml"
    original = config.read_text() + "# user change\n"
    config.write_text(original)

    result = cli.run("init", "--autocommit", exit_code=1)

    assert "working tree is dirty" in result.stderr
    assert config.read_text() == original
    assert not (cli.root / "AGENTS.md").exists()


def test_init_autocommit_enables_a_commented_setting(cli: CliRepo):
    """`init --autocommit` flips `autocommit` in place and keeps its trailing comment."""
    git_output(cli, "init", "--quiet")
    git_output(cli, "config", "user.email", "test@example.com")
    git_output(cli, "config", "user.name", "Test")
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = false # off"))
    git_output(cli, "add", "chitty.toml")
    git_output(cli, "commit", "--quiet", "-m", "initial")

    cli.run("init", "--autocommit")

    assert "autocommit = true # off" in config.read_text()


def test_init_autocommit_failure_is_loud(cli: CliRepo):
    """A failed `init --autocommit` commit reports Git's error and rolls back every
    file it wrote.
    """
    git_output(cli, "init", "--quiet")
    git_output(cli, "config", "user.email", "test@example.com")
    git_output(cli, "config", "user.name", "Test")
    config = cli.root / "chitty.toml"
    original = config.read_text()
    git_output(cli, "add", "chitty.toml")
    git_output(cli, "commit", "--quiet", "-m", "initial")
    hook = cli.root / ".git/hooks/pre-commit"
    hook.write_text("#!/bin/sh\necho nope >&2\nexit 1\n")
    hook.chmod(0o755)

    result = cli.run("init", "--autocommit", exit_code=1)

    assert "autocommit failed" in result.stderr
    assert "nope" in result.stderr
    assert config.read_text() == original
    assert not (cli.root / "AGENTS.md").exists()
    assert not (cli.root / "CLAUDE.md").exists()


def git_output(cli: CliRepo, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cli.root, capture_output=True, check=True, text=True
    ).stdout


def git_status(directory: Path) -> str:
    return subprocess.run(
        ["git", "status", "--porcelain"],
        cwd=directory,
        capture_output=True,
        check=True,
        text=True,
    ).stdout


def test_init_refreshes_guide_after_default_prefix_changes(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
):
    """After the default prefix changes, `init` rewrites the managed guide and version, so agents
    see current instructions.
    """
    target = cli.tmp / "fresh"
    target.mkdir()
    monkeypatch.chdir(target)
    cli.run("init", "--workflow", "runner")
    config = target / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace('prefix = "TASK"', 'prefix = "CIRCUIT"')
        .replace(f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "0.0.0"')
    )

    agents_path = target / "AGENTS.md"
    agents_path.write_text(managed_guide("runner").replace("Task: <ID>", "Task: CIRCUIT-N"))
    cli.run("init")

    agents = agents_path.read_text()
    assert agents.startswith("<!-- chitty:begin")
    assert agents.endswith("<!-- chitty:end -->\n")
    assert "chitty guide work" in agents
    assert f'chitty_version = "{CHITTY_VERSION}"' in config.read_text()
    assert "Put paths, commands, IDs, and code in backticks" in agents


def test_init_leaves_unrelated_pyproject_untouched(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """`init` ignores a `pyproject.toml` without `[tool.chitty]` and writes
    `chitty.toml` instead.
    """
    target = cli.tmp / "python-project"
    target.mkdir()
    pyproject = target / "pyproject.toml"
    original = "[project]\nname = 'other'\n"
    pyproject.write_text(original)
    monkeypatch.chdir(target)

    cli.run("init")

    assert pyproject.read_text() == original
    assert (target / "chitty.toml").exists()


def test_init_adds_missing_pyproject_settings_from_parsed_config(cli: CliRepo):
    """`init` fills in missing `[tool.chitty]` settings based on what is parsed, not on commented-
    out text.
    """
    (cli.root / "chitty.toml").unlink()
    config = cli.root / "pyproject.toml"
    config.write_text(
        "[tool.chitty]\nformat = 1\ndefault_context = 'tasks'\nautocommit = false\n"
        "# archive = 'delete'\n\n[tool.chitty.contexts.tasks]\nprefix = 'TASK'\n"
    )

    cli.run("init")

    settings = tomllib.loads(config.read_text())["tool"]["chitty"]
    assert settings["project"] == cli.root.name
    assert settings["archive"] == "move"
    assert "review" not in settings
    assert "  #" not in config.read_text()


def test_init_inserts_pyproject_settings_before_later_tables(cli: CliRepo):
    """Settings added to `[tool.chitty]` go before later tables, so they don't land in the wrong
    TOML table.
    """
    (cli.root / "chitty.toml").unlink()
    config = cli.root / "pyproject.toml"
    config.write_text(
        "[tool.chitty]\nformat = 1\ndefault_context = 'tasks'\nautocommit = false\n"
        "\n[tool.other]\nvalue = true\n\n[tool.chitty.contexts.tasks]\nprefix = 'TASK'\n"
    )

    cli.run("init")

    assert tomllib.loads(config.read_text())["tool"]["chitty"]["project"] == cli.root.name
    assert (cli.root / "chitty/tasks").is_dir()


def test_init_derives_a_valid_project_name(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """`init` derives a valid project name from an awkward directory name, so `suggest` and `inbox`
    work at once.
    """
    target = cli.tmp / "My Project._"
    target.mkdir()
    monkeypatch.chdir(target)

    cli.run("init")

    assert tomllib.loads((target / "chitty.toml").read_text())["project"] == "my-project"


def test_init_rejects_an_empty_derived_project_name(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """When no project name can be derived, `init` fails and says how to set one rather than writing
    an invalid config.
    """
    target = cli.tmp / "..."
    target.mkdir()
    monkeypatch.chdir(target)

    result = cli.run("init", exit_code=1)

    assert 'project = "name"' in result.stderr
    assert not (target / "chitty.toml").exists()


def test_init_escapes_added_project_settings(cli: CliRepo):
    """An added project name is TOML-escaped, so quotes and backslashes can't break the config."""
    config = _add_missing_settings("", {}, False, 'name"with\\escape', workflow="runner")

    assert tomllib.loads(config)["project"] == 'name"with\\escape'


def test_init_preserves_custom_context_prefixes(cli: CliRepo):
    """Upgrading setup keeps custom context prefixes, so existing IDs keep their prefix."""
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace('prefix = "TASK"', 'prefix = "CIRCUIT"')
        .replace(f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "0.0.0"')
    )

    cli.run("init")

    assert 'prefix = "CIRCUIT"' in config.read_text()
    assert cli.json("add", "-s", "todo", "Default", "-d", "x")["id"] == "CIRCUIT-1"
    assert 'prefix = "HUMAN"' not in config.read_text()


@pytest.fixture
def import_repo(cli: CliRepo) -> None:
    git_output(cli, "init", "--quiet")
    git_output(cli, "config", "user.email", "test@example.com")
    git_output(cli, "config", "user.name", "Test")
    import_commit(cli)


def import_commit(cli: CliRepo):
    git_output(cli, "add", "--all")
    git_output(cli, "commit", "--quiet", "--allow-empty", "-m", "setup")


@pytest.mark.usefixtures("import_repo")
def test_import_keeps_epic_label_when_parent_missing_from_source(cli: CliRepo):
    """A Backlog.md subtask whose parent is missing keeps the link as an `epic:` label, so the
    grouping is not lost.
    """
    legacy = cli.root / "backlog/tasks"
    legacy.mkdir(parents=True)
    (legacy / "task-7.1.md").write_text(
        "---\nid: TASK-7.1\ntitle: Orphan subtask\nstatus: To Do\n"
        "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
    )

    import_commit(
        cli,
    )
    cli.run("import", "backlog-md")
    assert cli.json("show", "TASK-1")["labels"] == ["epic:TASK-7"]


@pytest.mark.usefixtures("import_repo")
def test_import_keeps_source_creation_and_records_the_importing_actor(cli: CliRepo):
    """Imported tickets keep their original creation date and record who imported them."""
    legacy = cli.root / "backlog/tasks"
    legacy.mkdir(parents=True)
    (legacy / "task-1.md").write_text(
        "---\nid: TASK-1\ntitle: Legacy\nstatus: To Do\n"
        "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
    )
    import_commit(
        cli,
    )

    cli.run("import", "backlog-md", "--keep-source")

    assert re.search(
        r"^- 2026-10-20 → todo\n- [0-9-]{10}T[0-9:]{8}Z test-agent: imported task$",
        cli.json("show", "1")["history"],
    )


@pytest.mark.usefixtures("import_repo")
def test_import_archives_completed_tasks_when_archive_policy_is_move(cli: CliRepo):
    """With `archive = "move"`, completed Backlog.md tasks are imported straight into
    the archive.
    """
    legacy = cli.root / "backlog/completed"
    legacy.mkdir(parents=True)
    (legacy / "task-1.md").write_text(
        "---\nid: TASK-1\ntitle: Completed\nstatus: Done\n"
        "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
    )
    import_commit(
        cli,
    )

    cli.run("import", "backlog-md", "--keep-source")

    archived = cli.root / "chitty/tasks/archive/TASK-1--completed.md"
    assert archived.exists()
    assert "done → archived" in archived.read_text()
    assert list((cli.root / "chitty/tasks").glob("*.md")) == []


@pytest.mark.usefixtures("import_repo")
def test_import_omits_archived_tasks_when_archive_policy_is_delete(cli: CliRepo):
    """With `archive = "delete"`, completed Backlog.md tasks are not imported, matching how Chitty
    archives.
    """
    (cli.root / "chitty.toml").write_text(
        (cli.root / "chitty.toml")
        .read_text()
        .replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
    )
    legacy = cli.root / "backlog/completed"
    legacy.mkdir(parents=True)
    (legacy / "task-1.md").write_text(
        "---\nid: TASK-1\ntitle: Completed\nstatus: Done\n"
        "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
    )
    import_commit(
        cli,
    )

    cli.run("import", "backlog-md", "--keep-source")

    assert list((cli.root / "chitty/tasks").glob("*.md")) == []


@pytest.mark.usefixtures("import_repo")
def test_import_strips_references_to_deleted_archived_tasks(cli: CliRepo):
    """Dependencies on completed tasks that delete mode drops are removed, so imported tickets never
    point at missing IDs.
    """
    (cli.root / "chitty.toml").write_text(
        (cli.root / "chitty.toml")
        .read_text()
        .replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
    )
    tasks = cli.root / "backlog/tasks"
    tasks.mkdir(parents=True)
    (tasks / "task-2.md").write_text(
        "---\nid: TASK-2\ntitle: Dependent\nstatus: To Do\n"
        "created_date: '2026-10-20'\ndependencies:\n  - TASK-1\n---\n\n"
        "## Description\n\nLegacy description.\n"
    )
    completed = cli.root / "backlog/completed"
    completed.mkdir()
    (completed / "task-1.md").write_text(
        "---\nid: TASK-1\ntitle: Completed\nstatus: Done\n"
        "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
    )
    import_commit(
        cli,
    )

    cli.run("import", "backlog-md", "--keep-source")

    assert cli.json("show", "2")["depends_on"] == []


@pytest.mark.usefixtures("import_repo")
def test_import_custom_dependencies_abort_or_are_removed_with_deleted_tasks(cli: CliRepo):
    """Unknown dependency IDs abort the import untouched, while ones naming dropped completed tasks
    are removed.
    """
    tasks = cli.root / "backlog/tasks"
    tasks.mkdir(parents=True)
    source = tasks / "task.md"
    source.write_text(
        "---\nid: TASK-2\ntitle: Dependent\nstatus: To Do\n"
        "created_date: '2026-10-20'\ndependencies: [TASK-missing.1, TASK-999]\n"
        "---\n## Description\nLegacy.\n"
    )
    import_commit(
        cli,
    )
    with pytest.raises(ValueError) as error:
        cli.run("import", "backlog-md")
    assert "reference to unknown ID TASK-missing.1" in str(error.value)
    assert "reference to unknown ID TASK-999" in str(error.value)
    assert source.exists()
    assert list((cli.root / "chitty/tasks").glob("*.md")) == []

    source.write_text(source.read_text().replace("TASK-missing.1, TASK-999", "TASK-high.1"))
    completed = cli.root / "backlog/completed"
    completed.mkdir()
    (completed / "task.md").write_text(
        "---\nid: TASK-high.1\ntitle: Completed\nstatus: Done\n"
        "created_date: '2026-10-20'\n---\n## Description\nLegacy.\n"
    )
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
    )
    import_commit(
        cli,
    )
    cli.run("import", "backlog-md", "--keep-source")
    assert cli.json("show", "2")["depends_on"] == []


@pytest.mark.usefixtures("import_repo")
def test_import_removes_a_marker_delimited_backlog_block_after_init(cli: CliRepo):
    """Import removes Backlog.md's marked block from `AGENTS.md` and keeps one Chitty guide, so
    agents get one set of instructions.
    """
    legacy = cli.root / "backlog/tasks"
    legacy.mkdir(parents=True)
    (legacy / "task-1.md").write_text(
        "---\nid: TASK-1\ntitle: Legacy\nstatus: To Do\ncreated_date: '2026-10-20'\n---\n\n"
        "## Description\n\nLegacy description.\n"
    )
    agents = cli.root / "AGENTS.md"
    agents.write_text(
        "# Agents\n\n<!-- BACKLOG.MD GUIDELINES START -->\n<CRITICAL_INSTRUCTION>\n"
        "## Backlog.md Workflow\n\nOld instructions.\n</CRITICAL_INSTRUCTION>\n"
        "<!-- BACKLOG.MD GUIDELINES END -->\n"
    )
    cli.run("init")
    import_commit(
        cli,
    )

    cli.run("import", "backlog-md", "--keep-source")

    updated = agents.read_text()
    assert "BACKLOG.MD" not in updated
    assert "Backlog.md Workflow" not in updated
    assert updated.count("## Chitty") == 1


def write_legacy_task(cli: CliRepo) -> Path:
    legacy = cli.root / "backlog/tasks"
    legacy.mkdir(parents=True)
    source = legacy / "task-1.md"
    source.write_text(
        "---\nid: TASK-1\ntitle: Legacy\nstatus: To Do\ncreated_date: '2026-10-20'\n---\n\n"
        "## Description\n\nLegacy description.\n"
    )
    return source


@pytest.mark.usefixtures("import_repo")
def test_import_refuses_untracked_files(cli: CliRepo):
    """Import refuses untracked files and names them, so the deletion it commits can't lose unsaved
    work.
    """
    source = write_legacy_task(
        cli,
    )

    result = cli.run("import", "backlog-md", exit_code=1)

    assert "working tree is dirty" in result.stderr
    assert "backlog/" in result.stderr
    assert source.exists()
    assert not (cli.root / "chitty").exists()


@pytest.mark.usefixtures("import_repo")
def test_import_refuses_modified_files_outside_the_backlog(cli: CliRepo):
    """Import refuses modified files outside the backlog, so its commit holds only the migration."""
    source = write_legacy_task(
        cli,
    )
    import_commit(
        cli,
    )
    (cli.root / "chitty.toml").write_text((cli.root / "chitty.toml").read_text() + "\n")

    result = cli.run("import", "backlog-md", exit_code=1)

    assert "working tree is dirty" in result.stderr
    assert "chitty.toml" in result.stderr
    assert source.exists()
    assert not (cli.root / "chitty").exists()


@pytest.mark.usefixtures("import_repo")
def test_import_refuses_outside_a_git_repository(cli: CliRepo):
    """Import refuses outside Git, since it cannot prove the deletion is recoverable."""
    write_legacy_task(
        cli,
    )
    subprocess.run(["rm", "-rf", str(cli.root / ".git")], check=True)

    result = cli.run("import", "backlog-md", exit_code=1)

    assert "cannot confirm a clean Git working tree" in result.stderr
    assert "not a git repository" in result.stderr
    assert not (cli.root / "chitty").exists()


@pytest.mark.usefixtures("import_repo")
def test_import_removes_tracked_tasks_but_not_other_files(cli: CliRepo):
    """Import deletes the task files it converted but keeps other backlog files."""
    source = write_legacy_task(
        cli,
    )
    note = cli.root / "backlog/README.md"
    note.write_text("Keep me.\n")
    import_commit(
        cli,
    )

    cli.run("import", "backlog-md")

    assert not source.exists()
    assert note.exists()


@pytest.mark.usefixtures("import_repo")
def test_import_removes_config_and_summarizes_declared_statuses(cli: CliRepo):
    """Statuses declared in Backlog.md config are mapped and summarized, and the config file is
    removed once used.
    """
    legacy = cli.root / "backlog"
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
    import_commit(
        cli,
    )

    result = cli.run("import", "backlog-md")

    assert "1 tasks: Backburner -> backlog" in result.stdout
    assert "unknown status" not in result.stdout
    assert not config.exists()
    assert docs.exists()
    task = cli.json("show", "1")
    assert task["status"] == "backlog"


@pytest.mark.usefixtures("import_repo")
def test_import_backlog_md_converts_tasks_and_replaces_agent_block(cli: CliRepo):
    """Import converts tasks, replaces the old agent guide, reports what it left, and refuses a
    second run.
    """
    legacy = cli.root / "backlog/tasks"
    legacy.mkdir(parents=True)
    (legacy / "task-1.md").write_text(
        "---\nid: TASK-1\ntitle: Legacy\nstatus: To Do\ncreated_date: '2026-10-20'\n---\n\n"
        "## Description\n\nLegacy description.\n"
    )
    (cli.root / "backlog/docs").mkdir()
    (cli.root / "AGENTS.md").write_text("## Backlog.md Workflow\n\nOld instructions.\n")
    import_commit(
        cli,
    )

    result = cli.run("import", "backlog-md", "--keep-source")

    assert "left non-task directory" in result.stdout
    assert cli.json("show", "1")["title"] == "Legacy"
    assert "## Chitty" in (cli.root / "AGENTS.md").read_text()
    assert (cli.root / "backlog").exists()
    refusal = cli.run("import", "backlog-md", exit_code=1)
    assert "already contains tasks" in refusal.stderr


def test_withdraw_and_output(cli: CliRepo):
    """`suggest --withdraw` takes no other content options or stdin, prints what it removed, and
    fails a second time.
    """
    cli.run("init")
    sent = cli.run("suggest", cli.root.name, "Waiting").stdout.strip()
    ident, path = sent.split("  ")
    assert cli.json("inbox")[0]["id"] == ident
    assert ident in cli.run("inbox").stdout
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
            cli.run("suggest", cli.root.name, "--withdraw", ident, *args, exit_code=2)
    result = cli.run("suggest", cli.root.name, "--withdraw", ident)
    assert result.stdout.strip() == f"withdrew {ident} {path}"
    cli.run("suggest", cli.root.name, "--withdraw", ident, exit_code=1)


def test_unimportable_suggestions_are_rejected_without_poisoning_pull(
    cli: CliRepo, subtests: pytest.Subtests
):
    """`suggest` rejects text that could not become a valid ticket, so one bad suggestion can't
    break `inbox --pull`.
    """
    cli.run("init")
    invalid = (
        ("\u2028", "description"),
        ("Ends in ---", "description"),
        ("Setext", "text\n---"),
    )
    inbox = Path.home() / ".local/share/chitty/inbox" / cli.root.name
    for title, description in invalid:
        with subtests.test(title=title, description=description):
            cli.run("suggest", cli.root.name, title, "-d", description, exit_code=1)
            assert list(inbox.glob("suggestion-*.md")) == []

    cli.run("suggest", cli.root.name, "Importable", "-d", "description")
    pulled = cli.run("inbox", "--pull")
    assert "pulled TASK-1" in pulled.stdout
    assert list(inbox.glob("suggestion-*.md")) == []


def test_inbox_lists_and_pulls_suggestions(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """`inbox` lists waiting suggestions and hints at `--pull`, which turns them into tickets and
    empties the inbox.
    """
    cli.run("init")
    cli.run("suggest", cli.root.name, "Waiting", "-d", "Inbox description")

    listed = cli.run("inbox")

    assert f"{cli.root.name}  {date.today().isoformat()}  Waiting" in listed.stdout
    assert "chitty inbox --pull" in listed.stderr
    assert cli.json("inbox")[0]["title"] == "Waiting"
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    pulled = cli.run("inbox", "--pull")
    assert "actor test-agent" in pulled.stdout
    assert "pulled TASK-1" in pulled.stdout
    empty = cli.run("inbox")
    assert empty.stdout == ""
    assert "no suggestions waiting" in empty.stderr


def test_inbox_pull_refuses_main_checkout(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    cli.run("init")
    for args in (
        ("init", "--quiet", "-b", "main"),
        ("config", "user.email", "test@example.com"),
        ("config", "user.name", "Test"),
    ):
        subprocess.run(["git", *args], cwd=cli.root, check=True)
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    subprocess.run(["git", "add", "--all"], cwd=cli.root, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "setup"], cwd=cli.root, check=True)
    cli.run("suggest", cli.root.name, "Waiting")
    before = set((cli.root / "chitty/tasks").glob("*.md"))

    result = cli.run("inbox", "--pull", exit_code=1)
    assert "chitty worktree plan inbox" in result.stderr
    assert set((cli.root / "chitty/tasks").glob("*.md")) == before
    assert [item["title"] for item in cli.json("inbox")] == ["Waiting"]

    cli.run("worktree", "plan", "inbox")
    monkeypatch.chdir(cli.root / ".worktrees/plan-inbox")
    assert "pulled TASK-" in cli.run("inbox", "--pull").stdout
    assert [item["title"] for item in cli.json("list", "--all")] == ["Waiting"]
    assert cli.json("inbox") == []


def test_inbox_accepts_own_project_name(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    cli.run("init")
    for args in (
        ("init", "--quiet", "-b", "main"),
        ("config", "user.email", "test@example.com"),
        ("config", "user.name", "Test"),
    ):
        subprocess.run(["git", *args], cwd=cli.root, check=True)
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    subprocess.run(["git", "add", "--all"], cwd=cli.root, check=True)
    subprocess.run(["git", "commit", "--quiet", "-m", "setup"], cwd=cli.root, check=True)
    cli.run("suggest", cli.root.name, "Waiting")
    cli.run("worktree", "plan", "inbox")
    monkeypatch.chdir(cli.root / ".worktrees/plan-inbox")
    assert "pulled TASK-" in cli.run("inbox", cli.root.name, "--pull").stdout
    assert [item["title"] for item in cli.json("list", "--all")] == ["Waiting"]


def test_inbox_dismiss(cli: CliRepo):
    cli.run("init")
    for title in ("First", "Second", "Third"):
        cli.run("suggest", cli.root.name, title)
    ids = [item["id"] for item in cli.json("inbox")]
    for args in (
        ("--dismiss", "reason"),
        ("--dismiss", "reason", "--pull", "--id", ids[0]),
    ):
        cli.run("inbox", *args, exit_code=2)
    before = set((cli.root / "chitty").rglob("*.md"))
    result = cli.run("inbox", cli.root.name, "--dismiss", "reason", "--id", ids[0])
    assert f"dismissed {ids[0]}" in result.stdout
    result = cli.run("inbox", "--id", ids[1], "--dismiss", "reason")
    assert "actor " in result.stdout
    assert f"dismissed {ids[1]}" in result.stdout
    assert [item["id"] for item in cli.json("inbox")] == ids[2:]
    assert set((cli.root / "chitty").rglob("*.md")) == before


def test_inbox_dismiss_observation(cli: CliRepo):
    cli.run("init")
    for title in ("First", "Second"):
        cli.run("suggest", cli.root.name, title, "--observation")
    ids = [item["id"] for item in cli.json("inbox", "--observations")]
    result = cli.run("inbox", "--observations", "--id", ids[0], "--dismiss", "reason")
    assert f"dismissed {ids[0]}" in result.stdout
    assert [item["id"] for item in cli.json("inbox", "--observations")] == ids[1:]
    result = cli.run("inbox", "--observations", "--pull", exit_code=2)
    assert "--dismiss" in result.stderr


def test_inbox_pull_with_ids(cli: CliRepo):
    """`inbox --pull --id` pulls only the chosen suggestions, and `--id` without `--pull` is
    rejected.
    """
    cli.run("init")
    cli.run("suggest", cli.root.name, "First")
    cli.run("suggest", cli.root.name, "Second")
    items = {item["title"]: item["id"] for item in cli.json("inbox")}
    result = cli.run("inbox", "--pull", "--id", items["First"])
    assert [line for line in result.stdout.splitlines() if line.startswith("pulled ")] == [
        "pulled TASK-1"
    ]
    assert [item["title"] for item in cli.json("inbox")] == ["Second"]
    cli.run("inbox", "--id", items["Second"], exit_code=2)
    cli.run("inbox", "--pull")
    assert cli.json("inbox") == []


def test_inbox_without_a_project_name_is_actionable(cli: CliRepo):
    """`inbox` without a project name fails with a message saying what is missing."""
    cli.run("init")
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace(f'project = "{cli.root.name}"\n', ""))

    result = cli.run("inbox", exit_code=1)

    assert "this repository has no project name" in result.stderr


def test_pull_only_explains_the_migration(cli: CliRepo):
    """The old `pull` command fails and points at `chitty inbox --pull` without
    touching the inbox.
    """
    cli.run("init")
    cli.run("suggest", cli.root.name, "Waiting", "-d", "Inbox description")

    result = cli.run("pull", exit_code=2)

    assert "chitty inbox --pull" in result.stderr
    assert "chitty init" in result.stderr
    assert cli.json("inbox")[0]["title"] == "Waiting"


def test_add_and_show(cli: CliRepo):
    """`add` stores every field it is given and `show` displays them in text and JSON, with history
    and `path`.
    """
    ticket_file(cli.root, "human", "HUMAN-1", "Prod DB.", title="Rotate password")
    result = cli.run(
        "add",
        "-s",
        "todo",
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
    path = cli.root / "chitty/tasks/TASK-1--add-search.md"
    assert result.stdout == f"added TASK-1 {path}\n"
    assert "  - owner:no\n" in path.read_text()
    shown = cli.run("show", "1").stdout
    assert "TASK-1\ntitle: Add search\nstatus: todo\nlabels: +cli @no\n" in shown
    assert "depends_on: HUMAN-1\n" in shown
    assert f"created: {date.today().isoformat()}\n" in shown
    assert "## Acceptance Criteria\n\n1. [ ] Matches title\n2. [ ] Case-insensitive" in shown
    data = cli.json("show", "TASK-1")
    assert data["owner"] == "no"
    assert data["acceptance_criteria"][1]["index"] == 2
    assert re.search(
        rf"^- {date.today().isoformat()}T\d{{2}}:\d{{2}}:\d{{2}}Z test-agent → todo$",
        data["history"],
    )
    assert "## History\n\n" in shown
    assert cli.run("path", "1").stdout == f"{path}\n"


def test_add_note_file_reads_backticks_from_stdin(cli: CliRepo):
    """`add --note-file -` keeps backticks from stdin intact, so code survives shell quoting."""
    result = CliRunner().invoke(
        command,
        ["add", "Piped note", "-d", "x", "--note-file", "-", "--json"],
        input="Keep `chitty list --all` unchanged.\n",
        catch_exceptions=False,
    )
    assert result.exit_code == 0, result.output
    assert (
        json.loads(result.stdout)["notes"].split("\n\n", 1)[1]
        == "Keep `chitty list --all` unchanged."
    )


def test_add_backlog_uses_a_default_description(cli: CliRepo):
    """A `backlog` ticket may skip its description and gets a placeholder; a `todo`
    ticket may not.
    """
    cli.run("add", "Explore sync", "-s", "backlog")

    task = cli.json("show", "1")
    assert task["status"] == "backlog"
    assert task["description"] == "This ticket needs refining."
    cli.run("add", "Needs detail", "-s", "todo", exit_code=2)


def test_add_errors(cli: CliRepo):
    """`add` rejects unknown dependencies and requires a description."""
    result = cli.run("add", "-s", "todo", "X", "-d", "x", "--depends-on", "HUMAN-4", exit_code=1)
    assert "has prefix 'HUMAN'" in result.stderr
    cli.run("add", "-s", "todo", "X", exit_code=2)


def test_dynamic_completion_lists_active_ids_first(cli: CliRepo):
    """Shell completion lists active IDs before archived ones."""
    cli.run("add", "-s", "todo", "Task", "-d", "x")
    ticket_file(cli.root, "human", "HUMAN-1", "x", title="Human")
    cli.run("archive", "HUMAN-1")

    assert [item.value for item in _complete_task_id(None, None, "")] == ["TASK-1", "HUMAN-1"]


def test_dynamic_completion_outside_a_repo_is_silent(
    cli: CliRepo, request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
):
    """Completion outside a repository returns nothing instead of erroring, so the shell stays
    quiet.
    """
    monkeypatch.chdir(cli.tmp)

    assert _complete_task_id(None, None, "") == []


def test_list_queue(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    def add(title: str, *options: str) -> str:
        return cli.json("add", "-s", "todo", title, "-d", "Description.", *options)["id"]

    d = add("D", "-s", "to-plan")
    empty = cli.run("list", "--queue")
    assert empty.stdout == ""
    assert empty.stderr.strip() == "nothing queued"
    assert cli.run("list", "--queue", "--json").stdout == ""

    a = add("A", "-s", "todo")
    b = add("B", "-s", "todo", "--depends-on", a)
    add("C", "-s", "todo", "--depends-on", d)
    add("E", "-s", "todo", "--owner", "human")
    for columns in (None, 100):
        monkeypatch.setattr("chitty.cli._terminal_columns", lambda columns=columns: columns)
        assert cli.run("list", "--queue").stdout.splitlines() == [f"{a} A", f"{b} B"]
    entries = cli.json("list", "--queue")
    assert [entry["id"] for entry in entries] == [a, b]
    normal = {entry["id"]: entry for entry in cli.json("list")}
    assert entries == [normal[a], normal[b]]
    for option in ("--all", "--blockers", "--by-epic", "--status"):
        args = (option, "todo") if option == "--status" else (option,)
        result = cli.run("list", "--queue", *args, exit_code=2)
        assert option in result.stderr


def test_list_defaults_to_active_tasks_in_all_contexts(cli: CliRepo):
    """`list` shows active tickets in every context by default, and `-s` narrows it."""
    cli.run("add", "Backlog", "-s", "backlog")
    cli.run("add", "-s", "todo", "Done", "-d", "x")
    cli.run("edit", "2", "-s", "review")
    cli.run(
        "edit",
        "2",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    ticket_file(cli.root, "human", "HUMAN-1", "x", title="Human todo")
    ticket_file(cli.root, "human", "HUMAN-2", "x", title="Human doing")
    cli.run("edit", "HUMAN-2", "-s", "doing")

    assert [task["id"] for task in cli.json("list")] == ["HUMAN-1", "HUMAN-2"]
    assert [task["id"] for task in cli.json("list", "-s", "backlog")] == ["TASK-1"]
    assert [task["id"] for task in cli.json("list", "-s", "done")] == ["TASK-2"]


def test_list_orders_and_displays_priority(cli: CliRepo):
    """`list` sorts by priority within a status and shows priority glyphs, so urgent work comes
    first.
    """
    cli.run("add", "-s", "todo", "Unset", "-d", "x")
    cli.run("add", "-s", "todo", "Low", "-d", "x", "-p", "low")
    cli.run("add", "-s", "todo", "High", "-d", "x", "-p", "high")
    cli.run("add", "-s", "todo", "Medium", "-d", "x", "-p", "medium")
    cli.run("add", "-s", "todo", "Doing high", "-d", "x", "-p", "high")
    cli.run("edit", "5", "-s", "doing")

    listed = cli.run("list")

    assert listed.stdout.splitlines() == [
        "TASK-3  📋 todo   ⏫  High",
        "TASK-4  📋 todo   ➖  Medium",
        "TASK-1  📋 todo       Unset",
        "TASK-2  📋 todo   ⏬  Low",
        "TASK-5  🔨 doing  ⏫  Doing high",
    ]
    tasks = cli.json("list")
    assert [task["id"] for task in tasks] == ["TASK-3", "TASK-4", "TASK-1", "TASK-2", "TASK-5"]
    assert [task["priority"] for task in tasks] == ["high", "medium", None, "low", "high"]


def test_list_puts_bug_tickets_first_within_each_status(cli: CliRepo):
    """Tickets labelled exactly `bug` sort first within their status, so bugs come
    before features.
    """
    cli.run("add", "-s", "todo", "High", "-d", "x", "-p", "high")
    cli.run("add", "-s", "todo", "Bug low", "-d", "x", "-p", "low", "-l", "bug")
    cli.run("add", "-s", "todo", "Bug unset", "-d", "x", "-l", "bug")
    cli.run("add", "-s", "todo", "Doing high", "-d", "x", "-p", "high")
    cli.run("add", "-s", "todo", "Doing bug", "-d", "x", "-l", "bug")
    cli.run("add", "-s", "todo", "Near miss", "-d", "x", "-p", "high", "-l", "Bug", "-l", "bugs")
    cli.run("edit", "4", "-s", "doing")
    cli.run("edit", "5", "-s", "doing")
    assert [task["id"] for task in cli.json("list")] == [
        "TASK-3",
        "TASK-2",
        "TASK-1",
        "TASK-6",
        "TASK-5",
        "TASK-4",
    ]


def test_list_shows_every_status_glyph(cli: CliRepo):
    """`list --all` shows a glyph and short name for every status."""
    cli.run("add", "Backlog", "-s", "backlog")
    cli.run("add", "-s", "todo", "Todo", "-d", "x")
    cli.run("add", "Doing", "-d", "x", "-s", "doing")
    cli.run("add", "Blocked", "-d", "x", "-s", "blocked", "--note", "reason")
    cli.run("add", "Review", "-d", "x", "-s", "review")
    cli.run(
        "add",
        "Done",
        "-d",
        "x",
        "-s",
        "review",
    )
    cli.run(
        "edit",
        "6",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )

    listed = cli.run("list", "--all").stdout
    for glyph, status in (
        ("💤", "bklog"),
        ("📋", "todo "),
        ("🔨", "doing"),
        ("⛔", "blckd"),
        ("👀", "revw "),
        ("✅", "done "),
    ):
        assert f"{glyph} {status}" in listed


def test_list_shortens_titles_to_the_configured_width(cli: CliRepo):
    """`list_width` truncates titles with an ellipsis but keeps labels visible."""
    cli.run("add", "-s", "todo", "A title long enough to need cutting", "-d", "x", "-l", "cli")
    cli.run("add", "-s", "todo", "Short", "-d", "x")
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("format = 1", "format = 1\nlist_width = 40"))

    lines = cli.run("list").stdout.splitlines()

    assert lines == ["TASK-1  📋 todo   A title long en…  +cli", "TASK-2  📋 todo   Short"]


def test_list_width_defaults_to_one_hundred_columns(cli: CliRepo):
    """Without `list_width`, rows fit 100 columns, counting the wide status glyph."""
    title = "word " * 30
    cli.run("add", "-s", "todo", title.strip(), "-d", "x")

    line = cli.run("list").stdout.splitlines()[0]

    assert len(line) + 1 == 100  # the status glyph takes two columns
    assert line.endswith("…")


def test_list_shows_status_glyphs_and_skip_reasons(cli: CliRepo):
    """`list` marks why `chitty next` would skip a ticket (dependencies, broken references, owner)
    and warns about missing IDs.
    """
    cli.run("add", "Backlog", "-s", "backlog")
    cli.run("add", "-s", "todo", "Done", "-d", "x")
    cli.run("edit", "2", "-s", "review")
    cli.run(
        "edit",
        "2",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    cli.run("add", "-s", "todo", "Waiting", "-d", "x", "--depends-on", "1")
    cli.run("add", "-s", "todo", "Broken", "-d", "x")
    broken_path = cli.root / "chitty/tasks/TASK-4--broken.md"
    broken_path.write_text(
        broken_path.read_text().replace("created:", "depends_on:\n  - TASK-99\ncreated:")
    )
    cli.run("add", "-s", "todo", "Human", "-d", "x", "--owner", "human")
    cli.run("add", "-s", "todo", "Doing", "-d", "x")
    doing_path = cli.root / "chitty/tasks/TASK-6--doing.md"
    doing_path.write_text(
        doing_path.read_text().replace("created:", "depends_on:\n  - TASK-1\ncreated:")
    )
    cli.run("edit", "6", "-s", "doing")
    cli.run("add", "-s", "todo", "Review", "-d", "x")
    cli.run("edit", "7", "-s", "review")
    cli.run("add", "Planning", "-d", "x", "-s", "planning", "--depends-on", "1")
    cli.run("add", "Cold read", "-d", "x", "-s", "cold-read", "--depends-on", "1")
    cli.run("add", "-s", "todo", "Doing waiting", "-d", "x", "--depends-on", "1")
    cli.run("edit", "10", "-s", "doing")
    cli.run("add", "-s", "todo", "Owned doing", "-d", "x", "--owner", "agent", "--depends-on", "1")
    cli.run("edit", "11", "-s", "doing")
    cli.run("add", "Planning broken", "-d", "x", "-s", "planning")
    broken_planning = cli.root / "chitty/tasks/TASK-12--planning-broken.md"
    broken_planning.write_text(
        broken_planning.read_text().replace("created:", "depends_on: [TASK-99]\ncreated:")
    )

    listed = cli.run("list", "--all")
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
        "TASK-11  🔨 doing  🔒      Owned doing",
        "TASK-7   👀 revw           Review",
        "TASK-2   ✅ done           Done",
    ]
    assert "warning: TASK-4 depends on TASK-99" in listed.stderr
    assert "warning: TASK-12 depends on TASK-99" in listed.stderr
    entries = {entry["id"]: entry for entry in cli.json("list", "--all")}
    assert entries["TASK-3"]["skipped"] == "🔗 waits on TASK-1"
    assert entries["TASK-4"]["skipped"].startswith("💔 TASK-4 depends on TASK-99")
    assert entries["TASK-11"]["skipped"] == "🔒 held by agent: not in agent_commands"
    assert entries["TASK-10"]["skipped"] == "🔗 waits on TASK-1"
    for task_id in ("TASK-8", "TASK-9", "TASK-12"):
        assert entries[task_id]["skipped"] is None


def test_list_marks_nonhuman_owned_work_as_skipped(cli: CliRepo):
    """Tickets owned by an agent show as skipped and `next` passes over them, so owned work is left
    alone.
    """
    cli.run("add", "-s", "todo", "Agent todo", "-d", "x", "--owner", "agent")
    cli.run("add", "-s", "todo", "Agent doing", "-d", "x", "--owner", "agent")
    cli.run("edit", "2", "-s", "doing")
    cli.run("add", "Agent review", "-d", "x", "-s", "review", "--owner", "agent")
    cli.run("add", "-s", "todo", "Ready", "-d", "x")

    lines = cli.run("list").stdout.splitlines()
    assert sum("🔒  Agent" in line for line in lines) == 3
    assert "agent" not in cli.run("list").stdout
    assert cli.run("next").stdout == "work TASK-4\n"


def test_review_clears_owner_for_runner(cli: CliRepo):
    cli.run("add", "-s", "todo", "Owned work", "-d", "x", "--owner", "agent-a")
    cli.run("edit", "1", "-s", "doing")
    assert cli.json("show", "1")["owner"] == "agent-a"
    cli.run("edit", "1", "-s", "review")
    assert not cli.json("show", "1").get("owner")
    assert cli.run("next", "--mode", "review").stdout == "review TASK-1\n"


def test_list_preserves_context_and_numeric_order_for_priority_ties(cli: CliRepo):
    """Ties sort by context order then ID number, not as text, so `TASK-10` follows `TASK-9`."""
    for number in range(1, 11):
        cli.run("add", "-s", "todo", f"Task {number}", "-d", "x")
    ticket_file(cli.root, "human", "HUMAN-1", "x", title="Human task")

    expected = [*(f"TASK-{number}" for number in range(1, 11)), "HUMAN-1"]
    assert [line.split()[0] for line in cli.run("list").stdout.splitlines()] == expected
    assert [task["id"] for task in cli.json("list")] == expected


def test_list(cli: CliRepo):
    """`list` filters by status, search, label and context, says why it is empty, and excludes
    archived tickets.
    """
    cli.run(
        "add", "-s", "todo", "Add search to the task list", "-d", "x", "-l", "search", "-l", "cli"
    )
    cli.run("add", "-s", "todo", "Fix login", "-d", "Broken on Safari")
    for n in range(3, 11):
        cli.run("add", "-s", "todo", f"Task {n}", "-d", "x")
    cli.run("edit", "1", "-s", "doing")
    cli.run("archive", "10")
    lines = cli.run("list").stdout.splitlines()
    assert lines[0] == "TASK-2  📋 todo   Fix login"
    assert lines[1] == "TASK-3  📋 todo   Task 3"
    assert len(lines) == 9
    cli.run("edit", "2", "-s", "review")
    cli.run(
        "edit",
        "2",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    assert len(cli.json("list", "--all")) == 9
    cli.run("list", "--archived", exit_code=2)
    assert [t["id"] for t in cli.json("list", "-s", "doing")] == ["TASK-1"]
    assert [t["id"] for t in cli.json("list", "--search", "SAFARI", "-s", "done")] == ["TASK-2"]
    assert [t["id"] for t in cli.json("list", "-l", "cli", "-l", "search")] == ["TASK-1"]
    empty = cli.run("list", "-s", "blocked")
    assert empty.stdout == ""
    assert "no tasks: contexts=tasks; statuses=blocked" in empty.stderr
    assert cli.json("list", "-s", "blocked") == []
    help_text = cli.run("list", "--help").stdout
    assert "--archived" not in help_text
    assert "Every status (archives only with search)." in help_text
    assert "cold-read" in help_text


def test_blocked_requires_note_and_is_listed_by_default(cli: CliRepo):
    """Blocking needs a note and blocked tickets stay in the default list, so blockers
    stay visible.
    """
    cli.run("add", "-s", "todo", "Wait", "-d", "x")
    failed = cli.run("edit", "1", "-s", "blocked", exit_code=1)
    assert "requires --note" in failed.stderr
    cli.run("edit", "1", "-s", "blocked", "--note", "Need a decision.")
    assert cli.json("list")[0]["status"] == "blocked"


def test_review_is_listed_and_required_before_done_by_default(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
):
    """By default `done` requires `review` first, and failing a review needs a reason, so every
    ticket is checked.
    """
    refused = cli.run("add", "Done immediately", "-d", "x", "-s", "done", exit_code=1)
    assert "requires -s review first" in refused.stderr
    cli.run("add", "-s", "todo", "Review me", "-d", "x", "--ac", "Unfinished")
    refused = cli.run("edit", "1", "-s", "done", exit_code=1)
    assert "requires -s review first" in refused.stderr
    cli.run("edit", "1", "-s", "review")
    assert [task["id"] for task in cli.json("list")] == ["TASK-1"]
    assert cli.json("list")[0]["status"] == "review"
    assert not cli.json("show", "1")["acceptance_criteria"][0]["checked"]
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    refused = cli.run("edit", "1", "-s", "doing", exit_code=1)
    assert "review → doing requires --note" in refused.stderr
    cli.run(
        "edit",
        "1",
        "-s",
        "doing",
        "--note",
        "Review found a problem.\n1: fail - unfinished",
    )
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    cli.run("edit", "1", "-s", "review")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    cli.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.\n1: pass - complete",
    )
    assert cli.json("show", "1")["status"] == "done"


def fail_review(cli: CliRepo, monkeypatch: pytest.MonkeyPatch, reason, reviewer="reviewer"):
    cli.run("edit", "1", "-s", "review")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    monkeypatch.setenv("CHITTY_ACTOR", reviewer)
    result = cli.run("edit", "1", "-s", "doing", "--note", f"{reason}\n1: fail - {reason}")
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    return result


def test_unblocking_escalated_ticket_clears_human_owner(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
):
    """Unblocking an escalated ticket clears its `human` owner unless one is set again, so agents
    can pick it up.
    """
    cli.run("add", "-s", "todo", "Bounce", "-d", "x", "--ac", "Reviewable")
    for reason in ("First.", "Second.", "Third."):
        fail_review(cli, monkeypatch, reason)
    for status in ("cold-read", "planning", "todo"):
        cli.run("edit", "1", "-s", status)
    assert cli.json("show", "1")["owner"] is None

    cli.run("edit", "1", "-s", "blocked", "--owner", "human", "--note", "Blocked")
    cli.run("edit", "1", "-s", "todo", "--owner", "human")
    assert cli.json("show", "1")["owner"] == "human"


def test_third_failed_review_escalates_to_a_human(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """The third failed review blocks the ticket for a human with an explanatory note, so it can't
    bounce forever.
    """
    cli.run("add", "-s", "todo", "Bounce", "-d", "x", "--ac", "Reviewable")
    fail_review(cli, monkeypatch, "First.")
    fail_review(cli, monkeypatch, "Second.")
    assert cli.json("show", "1")["status"] == "doing"
    escalated = fail_review(cli, monkeypatch, "Third.")
    assert "escalated to human review TASK-1" in escalated.stdout
    task = cli.json("show", "1")
    assert (task["status"], task["owner"]) == ("blocked", "human")
    notes = task["notes"]
    assert "Third." in notes
    assert "failed review 3 times" in notes
    assert task["history"].endswith("review → blocked")


def test_third_planning_return_reports_escalation(cli: CliRepo):
    """The third return to planning escalates to a human and says so in the output."""
    cli.run("add", "-s", "todo", "Bounce", "-d", "x")
    cli.run("edit", "1", "-s", "doing")
    for _ in range(2):
        cli.run("edit", "1", "-s", "to-plan", "--note", "Needs a decision")
        cli.run("edit", "1", "-s", "doing")
    result = cli.run("edit", "1", "-s", "to-plan", "--note", "Needs a decision")
    assert "escalated to human review TASK-1" in result.stdout
    task = cli.json("show", "1")
    assert (task["status"], task["owner"]) == ("blocked", "human")


def test_escalation_count_restarts_after_a_human_unblocks(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
):
    """Failure counts restart after a human unblocks, so one more failure doesn't escalate again at
    once.
    """
    cli.run("add", "-s", "todo", "Bounce", "-d", "x")
    for reason in ("First.", "Second.", "Third."):
        fail_review(cli, monkeypatch, reason)
    cli.run("edit", "1", "-s", "doing", "--note", "Human: try again.")
    fail_review(cli, monkeypatch, "Fourth.", reviewer="another-reviewer")
    assert cli.json("show", "1")["status"] == "doing"


def test_review_verdict_requires_complete_matching_lines(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
):
    """A passing review needs exactly one pass line per criterion, and a refused verdict changes
    nothing.
    """
    cli.run("add", "-s", "todo", "Review me", "-d", "x", "--ac", "First", "--ac", "Second")
    cli.run("edit", "1", "-s", "review")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    before = cli.json("show", "1")
    invalid = (
        "Reviewed: ready.",
        "Reviewed: ready.\n1: maybe - no",
        "Reviewed: ready.\n1: pass - one\n1: pass - duplicate\n2: pass - two",
        "Reviewed: ready.\n1: pass - one\n2: pass - two\n3: pass - extra",
        "Reviewed: ready.\n1: fail - one\n2: pass - two",
    )
    for note in invalid:
        refused = cli.run("edit", "1", "-s", "done", "--note", note, exit_code=1)
        assert "Review verdicts:" in refused.stderr or "every verdict to be pass" in refused.stderr
        assert cli.json("show", "1") == before
    cli.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.\n1: pass - one\n2: pass - two",
    )


def test_review_verdict_allows_a_failed_review_and_requires_a_failure(
    cli: CliRepo, monkeypatch: pytest.MonkeyPatch
):
    """Failing a review needs at least one fail line, and a `defect: fail` line counts."""
    cli.run("add", "-s", "todo", "Review me", "-d", "x", "--ac", "First")
    cli.run("edit", "1", "-s", "review")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    refused = cli.run("edit", "1", "-s", "doing", "--note", "Review\n1: pass - good", exit_code=1)
    assert "at least one fail verdict" in refused.stderr
    assert "defect: fail - <reason>" in refused.stderr
    assert cli.json("show", "1")["status"] == "review"
    cli.run("edit", "1", "-s", "doing", "--note", "Review\n1: pass - good\ndefect: fail - bad")
    assert cli.json("show", "1")["status"] == "doing"


def test_self_review_requires_an_explicit_override_flag(cli: CliRepo):
    """An actor can't review their own work without `--override-review-independence`, and the
    override is recorded.
    """
    cli.run("add", "-s", "todo", "Review me", "-d", "x", "--ac", "Reviewable")
    cli.run("edit", "1", "-s", "review")

    refused = cli.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.\n1: pass - ready",
        exit_code=1,
    )

    assert "test-agent cannot review this task" in refused.stderr
    cli.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: emergency approval.\n1: pass - ready",
        "--override-review-independence",
    )
    assert "overrode review independence" in cli.json("show", "1")["history"]


def test_show_reports_the_callers_review_work(cli: CliRepo):
    """`show` tells the caller what they did on the ticket, so they know whether they
    may review it.
    """
    cli.run("add", "-s", "todo", "Review me", "-d", "x")
    cli.run("edit", "1", "--plan", "Implement it.")

    shown = cli.run("show", "1").stdout

    assert "worked on: wrote the plan" in shown


def test_review_can_be_disabled(cli: CliRepo):
    """`review = false` allows going straight to `done`."""
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
    )
    cli.run("add", "-s", "todo", "Done directly", "-d", "x")
    cli.run("edit", "1", "-s", "done")


@pytest.fixture
def edit_path(cli: CliRepo) -> Path:
    ticket_file(cli.root, "human", "HUMAN-1", "x", title="Blocker")
    cli.run("add", "-s", "todo", "Task", "-d", "Describe.", "--ac", "One", "--ac", "Two", "-l", "a")
    return cli.root / "chitty/tasks/TASK-1--task.md"


def test_note_requires_exactly_one_text_source(
    cli: CliRepo, edit_path: Path, subtests: pytest.Subtests
):
    """`note` needs exactly one of text or `--file` and writes nothing otherwise."""
    file = cli.root / "note.txt"
    file.write_text("File text", encoding="utf-8")
    before = edit_path.read_bytes()
    for args, message in (
        (("1", "Text", "--file", str(file)), "give TEXT or --file, not both"),
        (("1",), "give TEXT or --file"),
    ):
        with subtests.test(args=args):
            result = cli.run("note", *args, exit_code=2)
            assert message in result.output
            assert edit_path.read_bytes() == before


def test_planning_claim_refuses_other_actor_writes_until_released(cli: CliRepo, edit_path: Path):
    """While one actor plans a ticket, other actors' writes are refused until it goes back to `to-
    plan`.
    """
    with patch.dict(os.environ, {"CHITTY_ACTOR": "one"}):
        cli.run("edit", "TASK-1", "-s", "planning")
    before = edit_path.read_text()
    with patch.dict(os.environ, {"CHITTY_ACTOR": "two"}):
        for args in (
            ("note", "TASK-1", "x"),
            ("edit", "TASK-1", "-s", "done"),
            ("edit", "TASK-1", "-s", "backlog"),
            ("archive", "TASK-1"),
        ):
            result = cli.run(*args, exit_code=1)
            assert "being planned by one" in result.output
            assert edit_path.read_text() == before
        cli.run("edit", "TASK-1", "-s", "to-plan", "--note", "stale")


def test_description_headings_cannot_create_sections(cli: CliRepo, edit_path: Path):
    """`##` headings in a description are refused, so they can't create fake sections; `###` is
    allowed.
    """
    before = edit_path.read_text()
    result = cli.run("edit", "1", "-d", "Text.\n\n## Plan\nInjected.", exit_code=1)
    assert "use ###" in result.stderr
    assert edit_path.read_text() == before

    cli.run("edit", "1", "-d", "Text.\n\n### Plan\nKept here.")
    assert "### Plan" in cli.json("show", "1")["description"]


def test_replace_in_description_requires_exactly_one_nonempty_match(cli: CliRepo, edit_path: Path):
    """`--replace-in-description` changes only one exact, non-empty match, so an edit never hits the
    wrong text.
    """
    before = edit_path.read_text()
    cli.run("edit", "1", "--replace-in-description", "Describe", "Explain here")
    assert cli.json("show", "1")["description"] == "Explain here."
    for old, count in (("absent", "0"), ("e", "2")):
        snapshot = edit_path.read_text()
        result = cli.run("edit", "1", "--replace-in-description", old, "x", exit_code=1)
        assert count in result.output
        assert edit_path.read_text() == snapshot
    snapshot = edit_path.read_text()
    cli.run("edit", "1", "--replace-in-description", "", "x", exit_code=1)
    assert edit_path.read_text() == snapshot
    assert before != edit_path.read_text()


def test_replace_in_description_matches_wrapped(cli: CliRepo, edit_path: Path):
    """`--replace-in-description` matches across line wraps, so formatted text can
    still be edited.
    """
    cli.run("edit", "1", "-d", "First alpha\n  beta.")
    cli.run("edit", "1", "--replace-in-description", "alpha beta", "replacement")
    assert cli.json("show", "1")["description"] == "First replacement."


def test_replace_in_description_refuses_wrapped_ambiguity(cli: CliRepo, edit_path: Path):
    """A wrapped match that occurs twice is refused and nothing is written, even if an earlier pair
    matched.
    """
    cli.run("edit", "1", "-d", "First alpha\n  beta and alpha\n  beta.")
    snapshot = edit_path.read_text()
    result = cli.run(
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
    assert edit_path.read_text() == snapshot


def test_replace_in_description_applies_pairs_in_order(cli: CliRepo, edit_path: Path):
    """Several replacement pairs apply in order, each recorded in history."""
    cli.run("edit", "1", "-d", "Describe this; retain that.")
    cli.run(
        "edit",
        "1",
        "--replace-in-description",
        "Describe",
        "Explain",
        "--replace-in-description",
        "retain",
        "preserve",
    )
    assert cli.json("show", "1")["description"] == "Explain this; preserve that."
    history = edit_path.read_text().split("## History", 1)[1]
    assert history.count("changed description") == 2


def test_replace_in_description_checks_each_result_before_writing(cli: CliRepo, edit_path: Path):
    """Each pair is matched against the result of the ones before, and any failure
    writes nothing.
    """
    cli.run("edit", "1", "-d", "Keep a b.")
    snapshot = edit_path.read_text()
    result = cli.run(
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
    assert edit_path.read_text() == snapshot


_ALLOWED_BULK_OPTIONS = {
    "status",
    "priority",
    "add_label",
    "rm_label",
    "owner",
    "due",
    "difficulty",
    "summary",
    "summary_file",
    "notes",
    "note_file",
}


def _disallowed_edit_options():
    edit_command = command.commands["edit"]
    return [
        p
        for p in edit_command.params
        if isinstance(p, click.Option) and p.name not in _ALLOWED_BULK_OPTIONS
    ]


@pytest.mark.parametrize("option", _disallowed_edit_options(), ids=lambda p: p.opts[-1])
def test_edit_several_ids_refuses_options(cli: CliRepo, option: click.Option):
    cli.run("add", "-s", "todo", "First", "-d", "x")
    cli.run("add", "-s", "todo", "Second", "-d", "x")
    paths = sorted((cli.root / "chitty/tasks").glob("*.md"))
    before = [p.read_bytes() for p in paths]

    def value(kind):
        if isinstance(kind, click.types.File):
            return "-"
        if isinstance(kind, click.Choice):
            return str(kind.choices[0])
        if isinstance(kind, click.types.IntParamType):
            return "1"
        return "text"

    kinds = (
        option.type.types if isinstance(option.type, click.Tuple) else [option.type] * option.nargs
    )
    args = [] if option.is_flag else [value(kind) for kind in kinds]
    result = CliRunner().invoke(command, ["edit", "1", "2", option.opts[-1], *args], input="text")
    assert result.exit_code != 0
    assert option.opts[-1] in result.output
    assert [p.read_bytes() for p in paths] == before


@settings(
    max_examples=examples(25),
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@example(order=["1", "2"], option=("--note", "-"), failure=False, labels=[False] * 3)
@example(order=["1", "1"], option=("--note-file", "-"), failure=False, labels=[True] * 3)
@example(order=["3", "1"], option=("--summary-file", "-"), failure=False, labels=[False] * 3)
@example(order=["1", "2", "3"], option=("--rm-label", "triaged"), failure=True, labels=[True] * 3)
@given(
    order=st.lists(st.sampled_from(["1", "2", "3"]), min_size=2, max_size=5),
    option=st.sampled_from(
        [
            ("--status", "dropped"),
            ("--priority", "low"),
            ("--add-label", "triaged"),
            ("--owner", "someone"),
            ("--due", "2030-01-01"),
            ("--difficulty", "low"),
            ("--summary", "summary"),
            ("--summary-file", "-"),
            ("--note", "-"),
            ("--note-file", "-"),
            ("--rm-label", "triaged"),
        ]
    ),
    failure=st.booleans(),
    labels=st.lists(st.booleans(), min_size=3, max_size=3),
)
def test_edit_several_ids_matches_single_edits(cli: CliRepo, order, option, failure, labels):
    # Reset the fixture for every generated example.
    for path in cli.root.iterdir():
        if path.name != "chitty.toml":
            shutil.rmtree(path) if path.is_dir() else path.unlink()
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    git_output(cli, "init", "--quiet")
    git_output(cli, "config", "user.email", "test@example.com")
    git_output(cli, "config", "user.name", "Test")
    for name, extra_label in zip(("First", "Second", "Third"), labels, strict=True):
        extra = ("-l", "extra") if extra_label else ()
        cli.run("add", "-s", "todo", name, "-d", "x", "-l", "triaged", *extra)
    if failure:
        cli.run("edit", "2", "--rm-label", "triaged")
        order = ["1", "2", "3"]
        option = ("--rm-label", "triaged")
    git_output(cli, "add", "chitty.toml")
    git_output(cli, "commit", "-m", "baseline")
    base = git_output(cli, "rev-parse", "HEAD").strip()
    runner = CliRunner()
    fixed_time = datetime.now(UTC)

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return fixed_time.astimezone(tz)

    def invoke(args):
        with patch("chitty.store.datetime", FixedDateTime):
            return runner.invoke(command, args, input="input text")

    bulk = invoke(["edit", *order, *option])
    files = {p.name: p.read_text() for p in (cli.root / "chitty/tasks").glob("*.md")}
    commits = git_output(cli, "rev-list", "--count", f"{base}..HEAD")
    git_output(cli, "reset", "--hard", base)
    results = []
    for task_id in order:
        result = invoke(["edit", task_id, *option])
        results.append(result)
        if result.exit_code:
            break

    def normalise(text):
        return re.sub(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", "TIMESTAMP", text)

    assert {p.name: normalise(p.read_text()) for p in (cli.root / "chitty/tasks").glob("*.md")} == {
        k: normalise(v) for k, v in files.items()
    }
    assert git_output(cli, "rev-list", "--count", f"{base}..HEAD") == commits
    assert bulk.exit_code == results[-1].exit_code
    assert bulk.stdout == "".join(r.stdout for r in results)
    assert bulk.stderr == "".join(r.stderr for r in results)


def test_edit_several_ids_warns_about_setup_once(cli: CliRepo):
    cli.run("add", "-s", "todo", "First", "-d", "x")
    cli.run("add", "-s", "todo", "Second", "-d", "x")
    with patch("chitty.cli.setup_version_warning", return_value="test warning"):
        result = cli.run("edit", "1", "2", "--summary", "Updated")
    assert result.stderr.count("warning:") == 1


def test_edit_refuses_broken_code_spans(cli: CliRepo, edit_path: Path):
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    git_output(cli, "init", "--quiet")
    git_output(cli, "config", "user.email", "test@example.com")
    git_output(cli, "config", "user.name", "Test")
    before = edit_path.read_bytes()
    result = CliRunner().invoke(
        command,
        ["edit", "1", "--description-file", "-"],
        input="replace `Use `parent` to group flat IDs.` with the new sentence.\n",
    )
    assert result.exit_code != 0
    assert "cannot finalize task write" in result.output
    assert edit_path.read_bytes() == before


def test_edit_everything(cli: CliRepo, edit_path: Path):
    """One `edit` can change every field at once with one history line, and empty values remove
    optional fields.
    """
    result = cli.run(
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
    data = cli.json("show", "1")
    assert data["title"] == "Renamed"
    assert data["labels"] == ["b", "owner:claude"]
    assert data["priority"] == "low"
    assert data["depends_on"] == ["HUMAN-1"]
    assert [(c["checked"], c["text"]) for c in data["acceptance_criteria"]] == [
        (True, "One"),
        (False, "Three"),
    ]
    assert data["plan"] == "Do it."
    assert re.search(r"^### \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ test-agent\n\nNoted\.$", data["notes"])
    timestamp = rf"{date.today().isoformat()}T\d{{2}}:\d{{2}}:\d{{2}}Z"
    assert re.search(
        rf"^- {timestamp} test-agent → todo"
        rf"\n- {timestamp} test-agent: changed title, labels, priority, owner, dependencies, "
        rf"description, acceptance criteria, notes; wrote the plan; ticked acceptance criteria"
        rf"\n- {timestamp} test-agent todo → doing$",
        data["history"],
    )
    assert "actor test-agent" in result.stdout
    edit_path = cli.root / "chitty/tasks/TASK-1--renamed.md"
    assert edit_path.exists()
    cli.run("edit", "1", "-p", "", "--owner", "", "--plan", "", "--rm-depends-on", "HUMAN-1")
    text = edit_path.read_text()
    frontmatter_and_body, _ = text.split("## History", maxsplit=1)
    for gone in ("priority", "owner", "## Plan", "depends_on"):
        assert gone not in frontmatter_and_body


def test_edit_appends_repeated_notes_in_order(cli: CliRepo, edit_path: Path):
    """Repeated `--note` options form one timestamped note in order, and `--set-notes` replaces all
    notes.
    """
    cli.run("edit", "1", "--note", "First.", "--note", "Second.")
    data = cli.json("show", "1")
    heading, body = data["notes"].split("\n\n", 1)
    assert re.search(r"^### \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ test-agent$", heading)
    assert body == "First.\n\nSecond."
    assert f"- {heading[4:]}: changed notes" in data["history"]
    cli.run("edit", "1", "--set-notes", "Verbatim")
    assert cli.json("show", "1")["notes"] == "Verbatim"


def test_edit_rm_note_replaces_one_note(cli: CliRepo, edit_path: Path):
    """`--rm-note` removes one note by its heading and records it, but not alongside `--set-notes`
    or during review.
    """
    with patch.dict(os.environ, {"CHITTY_ACTOR": "first"}):
        cli.run("edit", "1", "--note", "First")
    with patch.dict(os.environ, {"CHITTY_ACTOR": "second"}):
        cli.run("edit", "1", "--note", "Second")
    first = cli.json("show", "1")["notes"].splitlines()[0][4:]
    with patch.dict(os.environ, {"CHITTY_ACTOR": "third"}):
        cli.run("edit", "1", "--rm-note", first, "--note", "new")
    shown = cli.run("show", "1").stdout
    assert "### " + first not in shown
    assert "second\n\nSecond" in shown
    assert "third\n\nnew" in shown
    assert "removed note " + first in shown
    cli.run("edit", "1", "--rm-note", first, "--set-notes", "x", exit_code=1)
    cli.run("edit", "1", "-s", "review")
    before = cli.run("show", "1").stdout
    cli.run("edit", "1", "--rm-note", first, exit_code=1)
    assert cli.run("show", "1").stdout == before


def test_edit_replaces_notes_and_records_history(cli: CliRepo, edit_path: Path):
    """`--set-notes` replaces the notes section and records it, and an empty value removes the
    section.
    """
    cli.run("add", "-s", "todo", "Notes", "-d", "x", "--note", "First", "--note", "Second")
    cli.run("edit", "2", "--set-notes", "Only this")
    shown = cli.run("show", "2").stdout
    assert "## Notes\n\nOnly this" in shown
    assert "replaced notes" in shown
    cli.run("edit", "2", "--set-notes", "")
    assert "## Notes" not in cli.run("show", "2").stdout


def test_set_notes_rejects_append_and_review_without_writing(cli: CliRepo, edit_path: Path):
    """`--set-notes` refuses to combine with `--note` and is refused during review,
    writing nothing.
    """
    cli.run("add", "-s", "todo", "Notes", "-d", "x", "--note", "First")
    before = cli.run("show", "2").stdout
    cli.run("edit", "2", "--set-notes", "Replacement", "--note", "Append", exit_code=1)
    assert cli.run("show", "2").stdout == before
    cli.run("edit", "2", "-s", "review")
    before = cli.run("show", "2").stdout
    cli.run("edit", "2", "--set-notes", "Replacement", exit_code=1)
    assert cli.run("show", "2").stdout == before


def test_edit_sets_criterion_in_place_and_keeps_tick(cli: CliRepo, edit_path: Path):
    """Rewording keeps the tick unless explicitly unchecked."""
    cli.run("edit", "1", "--ac", "Three")
    cli.run("edit", "1", "--check", "2")
    cli.run("edit", "1", "--set-ac", "2", "Reworded")

    assert [(c["checked"], c["text"]) for c in cli.json("show", "1")["acceptance_criteria"]] == [
        (False, "One"),
        (True, "Reworded"),
        (False, "Three"),
    ]
    cli.run("edit", "1", "--set-ac", "2", "Reworded again", "--uncheck", "2")
    assert [(c["checked"], c["text"]) for c in cli.json("show", "1")["acceptance_criteria"]] == [
        (False, "One"),
        (False, "Reworded again"),
        (False, "Three"),
    ]


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@example(text="`code` with 'apostrophes' and \"quotes\"", number=2)
@example(text="日本語 café 🚀", number=1)
@given(
    text=st.text(
        alphabet=st.characters(exclude_categories=("Cs",), exclude_characters="\r\n"),
        min_size=1,
    ).filter(lambda value: bool(value.strip())),
    number=st.integers(min_value=1, max_value=3),
)
def test_edit_set_criterion_file_preserves_positions(cli: CliRepo, edit_path: Path, text, number):
    if len(cli.json("show", "1")["acceptance_criteria"]) == 2:
        cli.run("edit", "1", "--ac", "Three")
    before = cli.json("show", "1")["acceptance_criteria"]
    result = CliRunner().invoke(
        command, ["edit", "1", "--set-ac-file", str(number), "-"], input=text
    )
    assert result.exit_code == 0, result.output
    after = cli.json("show", "1")["acceptance_criteria"]
    assert [c["text"] for c in after] == [
        escape_literal_asterisks(text).strip() if i == number else c["text"]
        for i, c in enumerate(before, 1)
    ]


def test_edit_set_criterion_file_rejects_multiple_stdin(cli: CliRepo, edit_path: Path):
    original = edit_path.read_text()
    result = CliRunner().invoke(
        command, ["edit", "1", "--set-ac-file", "1", "-", "--note-file", "-"], input="text"
    )
    assert result.exit_code != 0
    assert "only one file option can read stdin" in result.stderr
    assert "--set-ac-file" in result.stderr and "--note-file" in result.stderr
    assert edit_path.read_text() == original


def test_edit_set_criterion_file_inherits_set_ac_rules(cli: CliRepo, edit_path: Path):
    replacement = cli.tmp / "criterion.txt"
    replacement.write_text("replacement")
    original = edit_path.read_text()
    cases = [
        (["--set-ac-file", "3", str(replacement)], "--set-ac 3: there are 2 acceptance criteria"),
        (["--set-ac-file", "1", str(replacement), "--rm-ac", "1"], "both --set-ac and --rm-ac"),
        (["--set-ac-file", "1", str(replacement), "--set-ac", "1", "x"], "--set-ac"),
    ]
    for args, error in cases:
        result = cli.run("edit", "1", *args, exit_code=1)
        assert error in result.stderr
        assert edit_path.read_text() == original
    cli.run("edit", "1", "-s", "review")
    original = edit_path.read_text()
    result = cli.run("edit", "1", "--set-ac-file", "1", str(replacement), exit_code=1)
    assert "--set-ac is not allowed while a task is in review" in result.stderr
    assert edit_path.read_text() == original


def test_edit_set_criterion_rejects_invalid_and_conflicting_numbers(cli: CliRepo, edit_path: Path):
    """`--set-ac` rejects out-of-range numbers and conflicts with `--rm-ac` without writing."""
    original = edit_path.read_text()
    result = cli.run("edit", "1", "--set-ac", "3", "Nope", exit_code=1)
    assert "--set-ac 3: there are 2 acceptance criteria" in result.stderr
    assert edit_path.read_text() == original

    result = cli.run("edit", "1", "--set-ac", "2", "Nope", "--rm-ac", "2", exit_code=1)
    assert "criterion 2 is given to both --set-ac and --rm-ac" in result.stderr
    assert edit_path.read_text() == original


def test_edit_set_criterion_is_rejected_in_review(cli: CliRepo, edit_path: Path):
    """`--set-ac` is refused during review, even with `done`, so criteria can't change under a
    reviewer.
    """
    cli.run("edit", "1", "-s", "review")
    original = edit_path.read_text()
    result = cli.run("edit", "1", "--set-ac", "1", "Nope", exit_code=1)
    assert "--set-ac is not allowed while a task is in review" in result.stderr
    assert edit_path.read_text() == original

    result = cli.run(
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
    assert edit_path.read_text() == original


def test_edit_rejects_adding_criterion_in_review(cli: CliRepo, edit_path: Path):
    """`--ac` is refused during review, so criteria can't change under a reviewer."""
    cli.run("edit", "1", "-s", "review")
    original = edit_path.read_text()

    result = cli.run("edit", "1", "--ac", "Unexpected", exit_code=1)

    assert "--ac is not allowed while a task is in review" in result.stderr
    assert edit_path.read_text() == original


def test_edit_rejects_removing_criterion_in_review(cli: CliRepo, edit_path: Path):
    """`--rm-ac` is refused during review, so criteria can't change under a reviewer."""
    cli.run("edit", "1", "-s", "review")
    original = edit_path.read_text()

    result = cli.run("edit", "1", "--rm-ac", "1", exit_code=1)

    assert "--rm-ac is not allowed while a task is in review" in result.stderr
    assert edit_path.read_text() == original


def test_edit_rejects_removing_criterion_when_completing_review(cli: CliRepo, edit_path: Path):
    """`--rm-ac` is refused even with the move to `done`, so a reviewer can't drop a criterion to
    pass.
    """
    cli.run("edit", "1", "-s", "review")
    original = edit_path.read_text()
    result = CliRunner().invoke(
        command,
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
    assert edit_path.read_text() == original


def test_edit_can_add_criterion_when_entering_review(cli: CliRepo, edit_path: Path):
    """A criterion can still be added in the same edit that moves the ticket into review."""
    cli.run("edit", "1", "-s", "doing")
    cli.run("edit", "1", "-s", "review", "--ac", "New criterion")
    assert len(cli.json("show", "1")["acceptance_criteria"]) == 3


def test_edit_note_file_reads_backticks_from_stdin(cli: CliRepo, edit_path: Path):
    """`edit --note-file -` keeps backticks from stdin intact, so code survives shell quoting."""
    result = CliRunner().invoke(
        command,
        ["edit", "1", "--note-file", "-"],
        input="Keep `chitty list --all` unchanged.\n",
        catch_exceptions=False,
    )
    assert result.exit_code == 0, result.output
    assert (
        cli.json("show", "1")["notes"].split("\n\n", 1)[1] == "Keep `chitty list --all` unchanged."
    )


def test_edit_note_file_follows_inline_notes(cli: CliRepo, edit_path: Path):
    """`--note-file` text comes after inline `--note` text in the same note."""
    note_file = cli.tmp / "note.md"
    note_file.write_text("From a file.")

    cli.run("edit", "1", "--note", "Inline.", "--note-file", str(note_file))

    assert cli.json("show", "1")["notes"].split("\n\n", 1)[1] == "Inline.\n\nFrom a file."


def test_note_appends_a_note(cli: CliRepo, edit_path: Path):
    """`note` appends a timestamped note."""
    cli.run("note", "1", "Started work.")

    assert cli.json("show", "1")["notes"].split("\n\n", 1)[1] == "Started work."


def test_unchanged_edit_does_not_write(cli: CliRepo, edit_path: Path):
    """An edit that changes nothing reports `unchanged` and leaves the file alone, so no empty
    history is added.
    """
    before = edit_path.read_text()
    assert cli.run("edit", "1", "-s", "todo").stdout == "unchanged TASK-1\n"
    assert edit_path.read_text() == before


def test_files(cli: CliRepo, edit_path: Path):
    """`--plan-file` and `--description-file -` read text from a file or stdin."""
    plan = cli.tmp / "plan.md"
    plan.write_text("Step one.\n\nStep two.\n")
    cli.run("edit", "1", "--plan-file", str(plan))
    assert cli.json("show", "1")["plan"] == "Step one.\n\nStep two."
    result = CliRunner().invoke(command, ["edit", "1", "--description-file", "-"], input="Piped.\n")
    assert result.exit_code == 0, result.output
    assert cli.json("show", "1")["description"] == "Piped."


def test_errors(cli: CliRepo, edit_path: Path, subtests: pytest.Subtests):
    """Invalid edits fail with a message naming the problem."""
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
        with subtests.test(args=args):
            result = CliRunner().invoke(command, list(args), catch_exceptions=False)
            assert result.exit_code != 0
            assert message in result.stderr


@pytest.fixture
def cross(cli: CliRepo) -> CrossBranch:
    cross = CrossBranch(cli.root, cli.root / "chitty/tasks/TASK-1--task.md")
    cross.git("init", "--quiet")
    cross.git("config", "user.email", "test@example.com")
    cross.git("config", "user.name", "Test")
    cross.git("branch", "-M", "main")
    cli.run("add", "-s", "todo", "Task", "-d", "Describe.")
    cross.commit("main task")
    return cross


def test_refuses_all_single_ticket_writes_from_another_worktree(
    cli: CliRepo, cross: CrossBranch, subtests: pytest.Subtests, request: pytest.FixtureRequest
):
    """Writes to a ticket whose newest copy is on another worktree's branch are refused and name
    that worktree, so edits never fork.
    """
    worktree = cli.tmp / "task-1"
    cross.git("worktree", "add", "--quiet", "-b", "task-1", str(worktree))
    request.addfinalizer(partial(cross.git, "worktree", "remove", "--force", str(worktree)))
    cross.claim_on_worker(worktree)
    before = cross.path.read_text()

    for args in (
        ("edit", "1", "--note", "Blocked."),
        ("note", "1", "Blocked."),
        ("archive", "1"),
    ):
        with subtests.test(args=args):
            result = cli.run(*args, exit_code=1)
            assert "task-1" in result.stderr
            assert str(worktree) in result.stderr
            assert cross.path.read_text() == before
            cross.git("reset", "--hard", "HEAD")
            cross.git("clean", "-fd")


def test_refuses_a_branch_without_a_worktree(cli: CliRepo, cross: CrossBranch):
    """A write is refused when the newest copy is on a branch with no worktree, and says how to
    switch to it.
    """
    cross.git("checkout", "--quiet", "-b", "task-1")
    cross.claim_on_worker()
    cross.git("checkout", "--quiet", "main")

    result = cli.run("note", "1", "Blocked.", exit_code=1)

    assert "task-1" in result.stderr
    assert "git switch task-1" in result.stderr


def test_refuses_a_remote_tracking_branch(cli: CliRepo, cross: CrossBranch):
    """A write is refused when the newest copy is only on a remote branch, and says how
    to track it.
    """
    remote = cli.tmp / "remote.git"
    cross.git("init", "--bare", "--quiet", str(remote))
    cross.git("remote", "add", "origin", str(remote))
    cross.git("checkout", "--quiet", "-b", "task-1")
    cross.claim_on_worker()
    cross.git("push", "--quiet", "origin", "task-1")
    cross.git("checkout", "--quiet", "main")
    cross.git("branch", "-D", "task-1")

    result = cli.run("note", "1", "Blocked.", exit_code=1)

    assert "origin/task-1" in result.stderr
    assert "git switch --track origin/task-1" in result.stderr


def test_allows_writes_in_the_branch_with_the_latest_version(
    cli: CliRepo, cross: CrossBranch, request: pytest.FixtureRequest
):
    """Writes are allowed in the worktree whose branch holds the newest copy."""
    worktree = cli.tmp / "task-1"
    cross.git("worktree", "add", "--quiet", "-b", "task-1", str(worktree))
    request.addfinalizer(partial(cross.git, "worktree", "remove", "--force", str(worktree)))
    cross.claim_on_worker(worktree)
    previous = Path.cwd()
    os.chdir(worktree)
    try:
        cli.run("note", "1", "Continued work.")
    finally:
        os.chdir(previous)


def test_allows_writes_from_a_new_worktree_with_no_commits_of_its_own(
    cli: CliRepo, cross: CrossBranch, request: pytest.FixtureRequest
):
    """A new worktree with no commits of its own can write, so a worker can claim its ticket."""
    worktree = cli.tmp / "task-1"
    cross.git("worktree", "add", "--quiet", "-b", "task-1", str(worktree))
    request.addfinalizer(partial(cross.git, "worktree", "remove", "--force", str(worktree)))
    previous = Path.cwd()
    os.chdir(worktree)
    try:
        cli.run("edit", "1", "-s", "doing")
    finally:
        os.chdir(previous)

    worktree_task = worktree / "chitty/tasks/TASK-1--task.md"
    assert "status: doing" in worktree_task.read_text()
    assert "status: todo" in cross.path.read_text()


def test_allows_writes_when_an_earlier_sorting_branch_holds_the_same_version(
    cli: CliRepo, cross: CrossBranch
):
    """A branch with the same copy as `main` does not block writes on `main`."""
    cross.git("branch", "aaa")

    cli.run("note", "1", "Still on main.")

    assert "Still on main." in cross.path.read_text()


def test_check(cli: CliRepo):
    """`check` reports problems with paths, a count and non-zero exit, supports `--json` and paths,
    and validates history lines.
    """
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace('\n[contexts.human]\nprefix = "HUMAN"\n', "\n"))
    cli.run("add", "-s", "todo", "One", "-d", "x")
    assert cli.run("check").stdout == ""
    path = cli.root / "chitty/tasks/TASK-1--one.md"
    path.write_text(path.read_text().replace("status: todo", "status: unknown"))
    result = cli.run("check", exit_code=1)
    assert f"{path}: status:" in result.stdout
    assert "1 problem(s)" in result.stderr
    result = cli.run("check", "--json", str(path), exit_code=1)
    assert json.loads(result.stdout)[0]["path"] == str(path)
    path.write_text(path.read_text().replace("status: unknown", "status: todo"))
    path.write_text(path.read_text().replace("## History", "## History\n\nnot a history line"))
    result = cli.run("check", exit_code=1)
    assert "History' may only contain" in result.stdout


def test_check_accepts_ids(cli: CliRepo):
    cli.run("add", "-s", "todo", "Broken", "-d", "x")
    cli.run("add", "-s", "todo", "Clean", "-d", "x")
    directory = cli.root / "chitty/tasks"
    broken = directory / "TASK-1--broken.md"
    broken.write_text(broken.read_text().replace("status: todo", "status: unknown"))
    (directory / "stray.txt").write_text("stray")
    assert "status:" in cli.run("check", "task-1", exit_code=1).stdout
    assert cli.run("check", "TASK-2").stdout == ""
    duplicate = directory / "TASK-1--duplicate.md"
    duplicate.write_text(broken.read_text())
    result = cli.run("check", "1", exit_code=1)
    assert str(broken) in result.stdout and str(duplicate) in result.stdout
    assert "no file for TASK-99 in this checkout" in cli.run("check", "99", exit_code=1).output


def test_criteria_warning_does_not_fail_check(cli: CliRepo):
    """A too-many-criteria warning is reported but `check` still passes."""
    cli.run(
        "add",
        "-s",
        "todo",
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
    result = cli.run("check")
    assert "warning:" in result.stdout
    assert "chitty/tasks/TASK-1--many.md" in result.stdout


def test_literal_asterisks_in_supplied_text(cli: CliRepo):
    """Chitty escapes literal `*` in supplied text but not inside code spans, so formatters leave it
    alone.
    """
    text = "files/*.jpg and `x*y`"
    expected = r"files/\*.jpg and `x*y`"
    cli.run("add", "-s", "todo", "Glob", "-d", text)
    path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    assert expected in path.read_text()
    for count, option in enumerate(("--note", "--ac", "--summary"), start=2):
        cli.run("edit", "1", option, text)
        assert path.read_text().count(expected) == count


def test_warning_does_not_fail_check(cli: CliRepo):
    """A Markdown warning is reported, with severity in `--json`, but `check` still passes."""
    cli.run("add", "-s", "todo", "Glob", "-d", "placeholder")
    path = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    path.write_text(path.read_text().replace("placeholder", "static/photos/*.jpg"))

    result = cli.run("check")

    assert "warning:" in result.stdout
    warning = json.loads(cli.run("check", "--json").stdout)[0]
    assert warning["severity"] == "warning"


def test_delete_mode_removes_dependency_references(cli: CliRepo):
    """In delete mode, archiving removes references to the ticket without adding history to them."""
    cli.run("add", "-s", "todo", "Done", "-d", "x")
    cli.run("add", "-s", "todo", "Dependent", "-d", "x", "--depends-on", "1")
    dependent_history = cli.json("show", "2")["history"]
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
    )
    cli.run("edit", "1", "-s", "review")
    cli.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )

    result = cli.run("archive", "1")

    assert "deleted TASK-1" in result.stdout
    assert "removed dependency reference" in result.stdout
    dependent = cli.json("show", "2")
    assert dependent["depends_on"] == []
    assert dependent["history"] == dependent_history


def test_delete_mode_appends_no_history_to_the_deleted_task(cli: CliRepo):
    """In delete mode the deleted ticket gets no extra history, since Git keeps the record."""
    cli.run("add", "-s", "todo", "Done", "-d", "x")
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("[contexts.tasks]", 'archive = "delete"\n\n[contexts.tasks]')
    )
    cli.run("edit", "1", "-s", "review")
    cli.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    history = cli.json("show", "1")["history"]

    assert cli.json("archive", "1")["history"] == history


def test_archive_all_done_tasks(cli: CliRepo):
    """Bare `archive` archives done tickets in every context and leaves `dropped` ones alone."""
    cli.run("add", "-s", "todo", "Task done", "-d", "x")
    cli.run("add", "-s", "todo", "Task dropped", "-d", "x")
    dropped = next((cli.root / "chitty" / "tasks").glob("TASK-2--*.md"))
    dropped.write_text(dropped.read_text().replace("status: todo\n", "status: dropped\n"))
    original = dropped.read_bytes()
    ticket_file(cli.root, "human", "HUMAN-1", "x", title="Human done")
    cli.run("edit", "1", "-s", "review")
    cli.run(
        "edit",
        "1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )
    cli.run("edit", "HUMAN-1", "-s", "review")
    cli.run(
        "edit",
        "HUMAN-1",
        "-s",
        "done",
        "--note",
        "Reviewed: ready.",
        "--override-review-independence",
    )

    result = cli.run("archive")

    assert result.stdout.splitlines() == [
        "archived TASK-1 actor test-agent",
        "archived HUMAN-1 actor test-agent",
    ]
    assert [task["id"] for task in cli.json("archive")] == []
    assert cli.json("show", "1")["archived"]
    assert cli.json("show", "HUMAN-1")["archived"]
    assert dropped.read_bytes() == original


def test_archive_restore(cli: CliRepo):
    """Archived tickets stay visible to `show` and their IDs are not reused."""
    cli.run("add", "-s", "todo", "One", "-d", "x")
    assert cli.json("archive", "1")["archived"]
    assert cli.json("show", "1")["archived"]
    assert "(archived)" in cli.run("show", "1").stdout
    cli.run("add", "-s", "todo", "Two", "-d", "x")
    assert cli.json("show", "2")["id"] == "TASK-2"


def test_contexts_file_warns_and_cannot_target_another_repo(cli: CliRepo):
    """The retired `contexts.toml` is ignored with a warning, so writes can't reach another
    repository.
    """
    path = cli.config_home / "chitty" / "contexts.toml"
    path.parent.mkdir(parents=True)
    path.write_text("[contexts.notes]\nrepo = '/tmp/notes'\n")
    result = cli.run("add", "-s", "todo", "Idea", "-d", "x")
    assert "contexts.toml is ignored" in result.stderr


def test_whoami_prefers_session_to_human(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """`whoami` prefers a harness session to `CHITTY_ACTOR=human`, so agents run by a person still
    get their own name.
    """
    from chitty.actor import actor

    monkeypatch.setenv("CHITTY_ACTOR", "human")
    monkeypatch.setenv("PI_SESSION_ID", "session-123")
    expected = actor({"PI_SESSION_ID": "session-123"})
    assert cli.run("whoami").stdout.strip() == expected


def test_whoami_and_pi_guide_diagnostic(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """`whoami --json` gives the actor, and in Pi without an actor `guide` says to set
    `CHITTY_ACTOR`.
    """
    monkeypatch.setenv("PI_SESSION_ID", "session-123")
    name = cli.run("whoami").stdout.strip()
    assert cli.json("whoami") == {"actor": name}
    monkeypatch.delenv("PI_SESSION_ID")
    monkeypatch.setenv("PI_CODING_AGENT", "true")
    monkeypatch.delenv("CHITTY_ACTOR", raising=False)
    assert "Set `CHITTY_ACTOR` when starting Pi" in cli.run("guide").stdout


def test_prints_the_agent_guide_outside_any_repo(cli: CliRepo, monkeypatch: pytest.MonkeyPatch):
    """`guide` works outside a repository, so agents can read it before setup."""
    monkeypatch.chdir(cli.tmp)
    assert cli.run("guide").stdout == managed_guide("runner")


def test_prints_role_guides_without_a_repository(
    cli: CliRepo, subtests: pytest.Subtests, monkeypatch: pytest.MonkeyPatch
):
    """Role guides print outside a repository, and with a ticket ID they start by naming it."""
    monkeypatch.chdir(cli.tmp)
    for role in ("work", "review", "plan"):
        with subtests.test(role=role):
            assert cli.run("guide", role).stdout == guide(
                role, directory=Path.cwd(), workflow="runner"
            )
    for role in ("work", "review"):
        with subtests.test(role=role, ticket=True):
            assert cli.run(
                "guide", role, "TASK-42"
            ).stdout == "Work only on Chitty ticket TASK-42.\n\n" + guide(
                role, directory=Path.cwd(), workflow="runner"
            )


def test_rejects_unknown_roles_and_ticket_planning(cli: CliRepo):
    """`guide` rejects unknown roles with the valid list, and `plan` takes no ticket ID."""
    unknown = cli.run("guide", "writer", exit_code=1)
    assert (
        "unknown role 'writer'; choose from work, review, repair, plan, cold-read, setup"
        in unknown.stderr
    )
    plan_ticket = cli.run("guide", "plan", "TASK-42", exit_code=1)
    assert "does not take a ticket ID" in plan_ticket.stderr


def test_role_guides_omit_the_pi_session_diagnostic(
    cli: CliRepo, subtests: pytest.Subtests, monkeypatch: pytest.MonkeyPatch
):
    """Only the general guide shows the Pi actor hint, so role guides stay focused."""
    monkeypatch.setenv("PI_CODING_AGENT", "true")
    monkeypatch.delenv("CHITTY_ACTOR", raising=False)
    assert "Set `CHITTY_ACTOR` when starting Pi" in cli.run("guide").stdout
    for role in ("work", "review", "plan"):
        with subtests.test(role=role):
            assert "set `CHITTY_ACTOR`" not in cli.run("guide", role).stdout


def test_inbox_shows_similar_tickets(cli: CliRepo):
    cli.run("init")
    cli.run("add", "-s", "todo", "quartz zephyr", "-d", "x")
    cli.run("add", "-s", "todo", "Old record", "-d", "quartz zephyr")
    cli.run("edit", "2", "-s", "review")
    cli.run(
        "edit", "2", "-s", "done", "--note", "Reviewed: ready.", "--override-review-independence"
    )
    cli.run("archive", "2")
    cli.run("add", "-s", "todo", "Unrelated", "-d", "nothing")
    cli.run("suggest", cli.root.name, "quartz zephyr", "-d", "x")
    output = cli.run("inbox").stdout
    assert "  similar: TASK-1 (todo) quartz zephyr" in output
    assert "  similar: TASK-2 (done) Old record" in output
    assert "similar: TASK-3" not in output
    assert cli.json("inbox")[0]["similar"] == [
        {"id": "TASK-1", "status": "todo", "title": "quartz zephyr"},
        {"id": "TASK-2", "status": "done", "title": "Old record"},
    ]
    assert "similar:" not in cli.run("inbox", cli.root.name).stdout
    assert "similar" not in cli.json("inbox", cli.root.name)[0]


def test_inbox_pull_shows_similar_tickets(cli: CliRepo):
    cli.run("init")
    cli.run("add", "-s", "todo", "quartz zephyr", "-d", "x")
    cli.run("suggest", cli.root.name, "quartz zephyr first", "-d", "x")
    cli.run("suggest", cli.root.name, "quartz zephyr second", "-d", "x")
    output = cli.run("inbox", "--pull").stdout
    for ident in ("TASK-2", "TASK-3"):
        assert f"pulled {ident}\n  similar: TASK-1 (todo) quartz zephyr" in output
    assert "similar: TASK-2" not in output
    assert "similar: TASK-3" not in output
