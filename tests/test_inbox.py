import json
import os
import re
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

import pytest
from click.testing import CliRunner
from hypothesis import given
from hypothesis import strategies as st

from chitty.cli import cli
from chitty.config import (
    chitty_data_path,
    dismissed_path,
    inbox_path,
    load_repo_config,
    register_project,
    registered_projects,
)
from chitty.errors import ChittyError
from chitty.inbox import dismiss, list_waiting, pull, suggest, suggestion_id
from chitty.shared_state import record_project, send_request
from chitty.store import Repo, _default_project, init_repo
from tests.conftest import RepoDirs


@given(suggestions=st.integers(0, 5), observations=st.integers(0, 5))
def test_forget_refuses_waiting_inbox(repo: RepoDirs, suggestions: int, observations: int):
    if not suggestions and not observations:
        return
    directory = inbox_path("waiting")
    directory.mkdir(parents=True, exist_ok=True)
    for path in directory.iterdir():
        path.unlink()
    record_project("waiting", "WAIT")
    for kind, count in (("suggestion", suggestions), ("observation", observations)):
        for i in range(count):
            (directory / f"{kind}-{i}.md").write_text(f"{kind} {i}")
    data = chitty_data_path()
    roots = [data / "shared" / "projects", directory]
    before = {p: p.read_bytes() for root in roots for p in root.rglob("*") if p.is_file()}
    result = CliRunner().invoke(cli, ["forget", "waiting"])
    assert result.exit_code != 0
    assert str(suggestions + observations) in result.output
    assert before == {p: p.read_bytes() for root in roots for p in root.rglob("*") if p.is_file()}


def test_forget_invalid_and_unknown_leave_registration_alone(repo: RepoDirs):
    directory = register_project("orphan", repo.tmp / "gone")
    record_project("registered", "REG")
    roots = [chitty_data_path() / "shared" / "projects", directory]
    for name in ("../x", "unknown"):
        before = {p: p.read_bytes() for root in roots for p in root.rglob("*") if p.is_file()}
        assert any(p.is_file() for p in roots[0].iterdir())
        result = CliRunner().invoke(cli, ["forget", name])
        assert result.exit_code != 0
        if name == "unknown":
            assert "orphan" in result.output
        assert before == {
            p: p.read_bytes() for root in roots for p in root.rglob("*") if p.is_file()
        }


@pytest.fixture
def dirs(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> RepoDirs:
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    return repo


def test_list_does_not_report_waiting_suggestions(dirs: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    config = dirs.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
        )
    )
    suggest(str(dirs.root), "Waiting", None, False, dirs.root)
    monkeypatch.chdir(dirs.root)
    result = CliRunner().invoke(cli, ["list"])
    assert result.exit_code == 0, result.output
    assert "suggestions waiting" not in result.stdout
    assert "suggestions waiting" not in result.stderr


def test_dismiss_validates_before_creating_files(dirs: RepoDirs):
    repo = Repo(dirs.root, load_repo_config(dirs.root))
    for ids, reason in (([], "reason"), (["a" * 32], "  "), (["a" * 32], "a\nb")):
        with pytest.raises(ChittyError):
            dismiss(repo, ids, reason, observations=False)
    assert not dismissed_path("target").exists()


def test_dismiss_restores_inbox_when_record_fails(dirs: RepoDirs):
    config = dirs.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
        )
    )
    register_project("target", dirs.root)
    repo = Repo(dirs.root, load_repo_config(dirs.root))
    paths = [suggest("target", str(i), None, False, dirs.root) for i in range(2)]
    destination = dismissed_path("target")
    destination.mkdir(parents=True)
    (destination / paths[1].name).mkdir()
    with pytest.raises(OSError):
        dismiss(repo, [suggestion_id(p) for p in paths], "reason", observations=False)
    assert all(p.exists() for p in paths)
    assert not (destination / paths[0].name).exists()
    assert not list(inbox_path("target").glob("*.processing"))


def test_dismiss_refuses_project_owned_elsewhere(dirs: RepoDirs):
    config = dirs.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
        )
    )
    other = dirs.tmp / "other"
    other.mkdir()
    subprocess.run(["git", "init", "-q", str(other)], check=True)
    register_project("target", other)
    path = suggest("target", "Waiting", None, False, dirs.root)
    with pytest.raises(ChittyError, match="is registered to"):
        dismiss(
            Repo(dirs.root, load_repo_config(dirs.root)),
            [suggestion_id(path)],
            "reason",
            observations=False,
        )
    assert path.exists()


def test_inbox_lists_named_project_and_path_outside_repo(
    dirs: RepoDirs, monkeypatch: pytest.MonkeyPatch
):
    """`chitty inbox <project>` lists a named project's or path's inbox from outside any
    repo and refuses unknown names.
    """
    suggest("external", "Waiting", None, True, dirs.root)
    suggest("external", "Observed", None, False, dirs.root, observation=True)
    config = dirs.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
        )
    )
    suggest(str(dirs.root), "Repository item", None, False, dirs.root)
    runner = CliRunner()
    monkeypatch.chdir(dirs.tmp)
    for args, title in (
        (["external"], "Waiting"),
        (["external", "--json"], "Waiting"),
        (["external", "--observations"], "Observed"),
        ([str(dirs.root)], "Repository item"),
    ):
        result = runner.invoke(cli, ["inbox", *args])
        assert result.exit_code == 0, result.output
        assert title in result.stdout
        assert "--pull" not in result.stderr
    unknown = runner.invoke(cli, ["inbox", "missing"])
    assert unknown.exit_code == 1, unknown.output
    assert "known projects: external, target" in unknown.output


def test_withdraw_paths_and_claim(dirs: RepoDirs):
    """`withdraw` refuses a project registered elsewhere or a suggestion already claimed,
    and leaves registrations alone, so it never removes another repo's suggestion.
    """
    from chitty.inbox import claim, withdraw

    config = dirs.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
        )
    )
    raw = "a" * 32
    with pytest.raises(ChittyError, match="no waiting suggestion"):
        withdraw(str(dirs.root), raw)
    assert not inbox_path("target").exists()
    owner = inbox_path("target") / "repo"
    owner.parent.mkdir(parents=True)
    other = dirs.tmp / "other"
    other.mkdir()
    owner.write_text(str(other))
    with pytest.raises(ChittyError, match="is registered to"):
        withdraw(str(dirs.root), raw)
    owner.write_text(str(dirs.tmp / "deleted"))
    with pytest.raises(ChittyError, match="no waiting suggestion"):
        withdraw(str(dirs.root), raw)
    assert owner.read_text() == str(dirs.tmp / "deleted")
    path = suggest("target", "Claim me", None, False, dirs.root)
    claimed = claim("target")
    with pytest.raises(ChittyError, match="no waiting suggestion"):
        withdraw("target", path.name)
    assert claimed[0][0].exists()


def test_observation_cli(dirs: RepoDirs):
    """`chitty suggest --observation` files a note that `inbox --observations` lists,
    apart from waiting suggestions, and that cannot be pulled as a ticket.
    """
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)
    register_project("target", dirs.root)
    runner = CliRunner()
    with mock.patch.dict(os.environ, {"CHITTY_ROOT": str(dirs.root)}):
        sent = runner.invoke(
            cli,
            ["suggest", "--observation", "target", "Slow setup", "-d", "x", "--task", "TASK-1"],
        )
        listed = runner.invoke(cli, ["inbox", "--observations", "--json"])
        waiting = runner.invoke(cli, ["inbox"])
        invalid = runner.invoke(cli, ["inbox", "--observations", "--pull"])
    assert sent.exit_code == 0, sent.output
    assert listed.exit_code == 0, listed.output
    assert json.loads(listed.stdout)[0]["title"] == "Slow setup"
    assert json.loads(listed.stdout)[0]["task"] == "TASK-1"
    assert "no suggestions waiting" in waiting.stderr
    assert invalid.exit_code == 2


def test_suggest_still_delivers_to_hidden_dead_registration(dirs: RepoDirs):
    """Suggestions still reach an inbox whose repo was deleted, so nothing sent there is
    lost while the registration is hidden from the project list.
    """
    from chitty.config import registered_projects
    from chitty.inbox import resolve_project

    directory = inbox_path("gone")
    directory.mkdir(parents=True)
    (directory / "repo").write_text(str(dirs.tmp / "deleted"))
    assert "gone" not in registered_projects()
    assert resolve_project("gone") == "gone"
    path = suggest("gone", "Title", None, False, dirs.root)
    assert path.parent == directory
    assert path.is_file()


def test_pull_replaces_stale_registration(dirs: RepoDirs):
    """`chitty inbox --pull` re-registers a project whose old repo is gone, with a
    warning, so a moved repo keeps its inbox.
    """
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)
    old = dirs.tmp / "deleted"
    owner = inbox_path("target") / "repo"
    owner.parent.mkdir(parents=True)
    owner.write_text(f"{old}\n")

    with mock.patch.dict(os.environ, {"CHITTY_ROOT": str(dirs.root)}):
        result = CliRunner().invoke(cli, ["inbox", "--pull"])

    assert result.exit_code == 0, result.output
    assert owner.read_text().strip() == str(dirs.root.resolve())
    assert (
        f"warning: project target was registered to {old}, which no longer exists; "
        f"registered {dirs.root.resolve()} instead" in result.stderr
    )


def test_pull_refuses_existing_other_repository(dirs: RepoDirs):
    """`chitty inbox --pull` refuses a project still registered to another live repo,
    so one repo never steals another's suggestions.
    """
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)
    other = dirs.tmp / "other"
    other.mkdir()
    subprocess.run(["git", "init", "-q", str(other)], check=True)
    owner = inbox_path("target") / "repo"
    owner.parent.mkdir(parents=True)
    owner.write_text(f"{other}\n")

    with mock.patch.dict(os.environ, {"CHITTY_ROOT": str(dirs.root)}):
        result = CliRunner().invoke(cli, ["inbox", "--pull"])

    assert result.exit_code != 0
    assert "is registered to" in result.output
    assert owner.read_text().strip() == str(other)


def test_suggestion_is_written_to_this_test_inbox(dirs: RepoDirs):
    """Suggestions in tests go to the fixture's temporary inbox, never the real one."""
    real_inbox = Path.home() / ".local/share/chitty/inbox"
    path = suggest("isolated", "Improve docs", None, True, dirs.root)

    assert path.exists()
    assert not path.is_relative_to(real_inbox)


def test_suggestion_description_escapes_literal_asterisks(dirs: RepoDirs):
    """A literal `*` in a suggestion is escaped outside code and survives the pull,
    so the description renders as written.
    """
    path = suggest("target", "Inbox task", "files/*.jpg and `x*y`", True, dirs.root)
    expected = r"files/\*.jpg and `x*y`"
    assert f"## Description\n\n{expected}\n" in path.read_text()
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)
    store = Repo(dirs.root, load_repo_config(dirs.root))
    assert pull(store, ()).task_ids == ["TASK-1"]
    assert store.find(store.resolve("TASK-1")).task.section("Description") == expected


def test_create_with_path_is_pulled_after_init(dirs: RepoDirs):
    """A suggestion sent to a path before `chitty init` is pulled once the repo is set up."""
    directory = dirs.tmp / "new-project"
    directory.mkdir()
    subprocess.run(["git", "init", "-q", str(directory)], check=True)
    suggest(str(directory), "A suggestion", None, True, dirs.root)
    init_repo(directory, False, None, workflow=None)
    store = Repo(directory, load_repo_config(directory))
    ids = pull(store, ()).task_ids
    assert len(ids) == 1
    assert store.find(store.resolve(ids[0])).task.frontmatter.title == "A suggestion"


def test_create_with_dot_uses_directory_name(dirs: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    """`chitty suggest . --create` names the project after the current directory."""
    directory = dirs.tmp / "new-project"
    directory.mkdir()
    monkeypatch.chdir(directory)
    path = suggest(".", "Title", None, True, dirs.root)
    assert path.parent == inbox_path(_default_project(directory.name))


def test_path_errors_without_config_or_directory(dirs: RepoDirs, subtests: pytest.Subtests):
    """Suggesting to a path that is missing, a file, or unconfigured without `--create`
    fails and registers nothing, so typos do not create stray inboxes.
    """
    directory = dirs.tmp / "new-project"
    directory.mkdir()
    file = dirs.tmp / "file"
    file.write_text("file")
    with pytest.raises(ChittyError, match="no Chitty configuration in .*; use --create"):
        suggest(str(directory), "Title", None, False, dirs.root)
    for target in (dirs.tmp / "missing", file):
        for create in (False, True):
            with (
                subtests.test(target=target, create=create),
                pytest.raises(ChittyError, match="is not a directory"),
            ):
                suggest(str(target), "Title", None, create, dirs.root)
    assert registered_projects() == []


def test_create_writes_atomic_suggestion_with_origin(dirs: RepoDirs):
    """`--create` writes a suggestion file with its title, origin and description."""
    path = suggest("open-source", "Improve docs", "Explain setup.", True, dirs.root)

    assert path.exists()
    text = path.read_text()
    assert "title: Improve docs" in text
    assert "origin:" in text
    assert "## Description" in text


def test_unknown_project_lists_known_names_and_create(dirs: RepoDirs):
    """Suggesting to an unknown project lists the known ones and suggests `--create`,
    so a misspelt name is easy to fix.
    """
    suggest("known", "One", None, True, dirs.root)

    with pytest.raises(ChittyError, match="known projects: known; use --create"):
        suggest("unknown", "Two", None, False, dirs.root)


def test_pull_keeps_sequential_default_context_with_backlog_configured(dirs: RepoDirs):
    """Pulled suggestions go to the default context with sequential IDs even when a
    random-ID backlog context exists.
    """
    path = suggest("target", "Inbox task", None, True, dirs.root)
    config = (dirs.root / "chitty.toml").read_text().replace(
        'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
    ) + '\n[contexts.backlog]\nprefix = "BACKLOG"\nrandom_ids = true\n'
    (dirs.root / "chitty.toml").write_text(config)

    store = Repo(dirs.root, load_repo_config(dirs.root))
    assert pull(store, ()).task_ids == ["TASK-1"]
    assert not path.exists()
    assert (dirs.root / "chitty/tasks/TASK-1--inbox-task.md").exists()


def test_pull_creates_backlog_task_and_removes_suggestion(dirs: RepoDirs):
    """Pulling turns a suggestion into a `backlog` ticket with history and origin, and
    removes it from the inbox, so it is imported exactly once.
    """
    path = suggest("target", "Inbox task", None, True, dirs.root)
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)

    store = Repo(dirs.root, load_repo_config(dirs.root))
    ids = pull(store, ()).task_ids

    assert ids == ["TASK-1"]
    assert not path.exists()
    task = store.find(store.resolve("TASK-1")).task
    assert task.frontmatter.status == "backlog"
    assert re.search(
        r"^- [0-9-]{10}T[0-9:]{8}Z test-agent → backlog\n", task.section("History") or ""
    )
    assert "Suggestion origin" in task.render()


def test_pull_releases_invalid_suggestion_and_restores_config(dirs: RepoDirs):
    """A suggestion with bad frontmatter fails the pull but stays in the inbox unclaimed,
    so it can be fixed and pulled again.
    """
    path = suggest("target", "Inbox task", None, True, dirs.root)
    path.write_text("invalid suggestion")
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)
    store = Repo(dirs.root, load_repo_config(dirs.root))
    configured = store.config

    with pytest.raises(ChittyError, match="invalid suggestion frontmatter"):
        pull(store, ())

    assert path.exists()
    assert not path.with_suffix(".processing").exists()
    assert store.config is configured


def test_pull_releases_suggestion_when_task_creation_fails(dirs: RepoDirs):
    """If creating the ticket fails, the suggestion goes back to the inbox unclaimed,
    so a failed pull loses nothing.
    """
    path = suggest("target", "Inbox task", None, True, dirs.root)
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)
    store = Repo(dirs.root, load_repo_config(dirs.root))
    configured = store.config

    with (
        mock.patch.object(store, "add", side_effect=ChittyError("write failed")),
        pytest.raises(ChittyError, match="write failed"),
    ):
        pull(store, ())

    assert path.exists()
    assert not path.with_suffix(".processing").exists()
    assert store.config is configured


def test_pull_rolls_back_created_task_when_note_creation_fails(dirs: RepoDirs):
    """If adding the origin note fails, the new ticket is removed and the suggestion
    kept, so a retry does not make a duplicate.
    """
    path = suggest("target", "Inbox task", None, True, dirs.root)
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)
    store = Repo(dirs.root, load_repo_config(dirs.root))

    with (
        mock.patch.object(store, "edit", side_effect=ChittyError("write failed")),
        pytest.raises(ChittyError, match="write failed"),
    ):
        pull(store, ())

    assert path.exists()
    assert list((dirs.root / "chitty" / "tasks").glob("*.md")) == []


def test_pull_keeps_imported_tasks_when_inbox_cleanup_fails(dirs: RepoDirs):
    """Tickets already created survive a failed inbox cleanup, so a cleanup error never
    loses imported work.
    """
    suggest("target", "One", None, True, dirs.root)
    suggest("target", "Two", None, True, dirs.root)
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)
    store = Repo(dirs.root, load_repo_config(dirs.root))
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
        pytest.raises(OSError, match="cleanup failed"),
    ):
        pull(store, ())

    assert len(list((dirs.root / "chitty/tasks").glob("*.md"))) == 2


def test_suggestion_title_with_yaml_punctuation_round_trips(dirs: RepoDirs):
    """Titles with colons and quotes survive the suggestion file's YAML unchanged."""
    title = 'Guide: a title, with: colons and "quotes"'
    suggest("target", title, None, True, dirs.root)
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)

    assert list_waiting(Repo(dirs.root, load_repo_config(dirs.root)))[0]["title"] == title


def test_suggestion_title_with_newline_is_rejected_without_writing(dirs: RepoDirs):
    """A multi-line title is refused before any file is written."""
    with pytest.raises(ChittyError, match="one line"):
        suggest("target", "Two\nlines", None, True, dirs.root)
    assert list(inbox_path("target").glob("suggestion-*.md")) == []


def test_list_waiting_names_file_for_invalid_yaml_or_missing_delimiters(
    dirs: RepoDirs, subtests: pytest.Subtests
):
    """A broken suggestion file fails the listing with its path in the error,
    so it is easy to find and fix.
    """
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)
    store = Repo(dirs.root, load_repo_config(dirs.root))
    directory = inbox_path("target")
    directory.mkdir(parents=True, exist_ok=True)
    for name, content in (
        ("invalid", "---\ntitle: Guide: broken\n---\n"),
        ("missing", "title: broken\n"),
    ):
        path = directory / f"suggestion-{name}.md"
        path.write_text(content)
        with subtests.test(name=name), pytest.raises(ChittyError, match=str(path)):
            list_waiting(store)
        path.unlink()


def enter_directory_containing_chitty(dirs: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    """Work from a directory with a `chitty/` folder, as every Chitty repo has."""
    (dirs.root / "chitty").mkdir()
    monkeypatch.chdir(dirs.root)


def test_registered_project_wins_over_same_named_local_directory(
    dirs: RepoDirs, monkeypatch: pytest.MonkeyPatch
):
    """A registered project name beats a local directory of the same name, so
    `chitty suggest chitty` inside a Chitty repo goes to the Chitty project.
    """
    enter_directory_containing_chitty(dirs, monkeypatch)
    register_project("chitty", dirs.root)

    path = suggest("chitty", "Improve docs", None, False, dirs.root)

    assert path.parent == dirs.tmp / "data" / "chitty" / "inbox" / "chitty"


def test_bare_unregistered_local_directory_is_an_unknown_project(
    dirs: RepoDirs, monkeypatch: pytest.MonkeyPatch
):
    """A bare name matching only a local directory is an unknown project, not a path,
    so the `chitty/` folder every repo has is never mistaken for a target.
    """
    enter_directory_containing_chitty(dirs, monkeypatch)
    with pytest.raises(ChittyError, match="unknown project 'chitty'.*use --create"):
        suggest("chitty", "Improve docs", None, False, dirs.root)


def test_path_resolves_project_config(dirs: RepoDirs):
    """A path target uses the `project` name from that repo's `chitty.toml`."""
    other = dirs.tmp / "other"
    other.mkdir()
    (other / "chitty.toml").write_text(
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "other"')
    )

    path = suggest(str(other), "By path", None, False, dirs.root)

    assert "other" in str(path)


@pytest.mark.parametrize("observation", [False, True])
@pytest.mark.parametrize("description", [None, "  "])
@pytest.mark.parametrize(
    "title, problem",
    [
        ("an odd ` here", "unpaired backtick on line 1"),
        ("see foo`bar` here", "code span starts inside a word on line 1"),
    ],
)
def test_suggest_title_only_markdown_errors(dirs, observation, description, title, problem):
    register_project("target", dirs.root)
    before = set(inbox_path("target").iterdir())
    with pytest.raises(ChittyError) as error:
        suggest("target", title, description, False, dirs.root, observation=observation)
    assert (
        str(error.value)
        == f"title cannot be stored as a description: {problem}; provide a description"
    )
    assert set(inbox_path("target").iterdir()) == before


def test_suggest_keeps_other_refusal_messages(dirs):
    register_project("target", dirs.root)
    for title, description, message in [
        ("# x", None, "title cannot be stored as a description; provide a description"),
        (
            "Valid",
            "an odd ` here",
            "Description has broken backticks: unpaired backtick on line 1; check the pairs",
        ),
    ]:
        with pytest.raises(ChittyError) as error:
            suggest("target", title, description, False, dirs.root)
        assert str(error.value) == message


@pytest.mark.parametrize("observation", [False, True])
@pytest.mark.parametrize(
    "description, message",
    [
        ("see foo`bar` here", "code span starts inside a word"),
        ("an odd ` here", "unpaired backtick"),
    ],
)
def test_suggest_refuses_description_markdown_errors(dirs, observation, description, message):
    register_project("target", dirs.root)
    before = set(inbox_path("target").iterdir())
    with pytest.raises(ChittyError, match=message):
        suggest("target", "Bad", description, False, dirs.root, observation=observation)
    assert set(inbox_path("target").iterdir()) == before


def test_cli_pull_reports_skipped_suggestion(dirs, monkeypatch):
    config = dirs.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
        )
    )
    good = suggest("target", "Good", "valid", True, dirs.root)
    bad = suggest("target", "Bad", "valid", False, dirs.root)
    bad.write_text(bad.read_text().replace("valid", "an odd ` here"))
    monkeypatch.chdir(dirs.root)
    result = CliRunner().invoke(cli, ["inbox", "--pull"])
    assert result.exit_code != 0
    assert "pulled TASK-1" in result.stdout
    assert suggestion_id(bad) in result.stderr
    assert "unpaired backtick" in result.stderr
    assert not good.exists() and bad.exists()
    result = CliRunner().invoke(cli, ["inbox", "--pull"])
    assert result.exit_code != 0
    assert "no suggestions waiting" not in result.output
    assert suggestion_id(bad) in result.stderr


@pytest.mark.parametrize("owner", ["ownerless", "own", "other"])
@pytest.mark.parametrize("operation", ["all", "suggestion", "request", "dismiss"])
def test_own_project_name_matches_no_name(dirs: RepoDirs, owner: str, operation: str):
    config = dirs.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
        )
    )
    path = suggest("target", "Waiting", None, True, dirs.root)
    ident = suggestion_id(path)
    request = send_request("target", "sender", "Request", "Description")
    owner_file = inbox_path("target") / "repo"
    if owner != "ownerless":
        other = dirs.tmp / "other"
        other.mkdir()
        owner_file.write_text(str(dirs.root if owner == "own" else other))

    data = chitty_data_path()
    backup = dirs.tmp / "backup"
    shutil.copytree(data, backup / "data")
    shutil.copytree(dirs.root, backup / "root")

    def run(project):
        repo = Repo(dirs.root, load_repo_config(dirs.root))
        try:
            if operation == "dismiss":
                result = dismiss(repo, [ident], "reason", observations=False, project=project)
            else:
                ids = {"all": [], "suggestion": [ident], "request": [request]}[operation]
                result = pull(repo, ids, project=project)
            outcome = ("success", result)
        except ChittyError as error:
            outcome = ("error", str(error))
        tickets = sorted(p.read_text() for p in (dirs.root / "chitty/tasks").glob("*.md"))
        remaining = list_waiting(repo)
        owner_text = owner_file.read_text() if owner_file.exists() else None
        return outcome, tickets, remaining, owner_text

    with mock.patch("chitty.store.datetime") as clock:
        clock.now.return_value = datetime(2026, 1, 1, tzinfo=UTC)
        unnamed = run(None)
        shutil.rmtree(data)
        shutil.rmtree(dirs.root)
        shutil.copytree(backup / "data", data)
        shutil.copytree(backup / "root", dirs.root)
        assert run("target") == unnamed


def test_project_pull_and_dismiss_refusals(dirs: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    config = dirs.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
        )
    )
    register_project("target", dirs.root)
    other = dirs.tmp / "other"
    other.mkdir()
    register_project("owned", other)
    path = suggest("orphan", "Waiting", None, True, dirs.root)
    ident = suggestion_id(path)
    monkeypatch.chdir(dirs.root)
    runner = CliRunner()
    inboxes = inbox_path("orphan").parent

    def snapshot():
        return {
            p.relative_to(inboxes): p.read_bytes() if p.is_file() else None
            for p in inboxes.rglob("*")
        }

    before = snapshot()
    for project, cause in (
        ("owned", str(other)),
        (str(dirs.root), "path"),
        ("missing", "unknown"),
    ):
        for args in (("--pull",), ("--id", ident, "--dismiss", "reason")):
            result = runner.invoke(cli, ["inbox", project, *args])
            assert result.exit_code != 0 and cause in result.output
            assert snapshot() == before
    for ids in (("REQ-1",), (ident, "REQ-1")):
        for operation in (("--pull",), ("--dismiss", "reason")):
            args = [part for value in ids for part in ("--id", value)]
            result = runner.invoke(cli, ["inbox", "orphan", *operation, *args])
            assert result.exit_code != 0 and "request" in result.output
            assert snapshot() == before
    result = runner.invoke(cli, ["inbox", "orphan", "--id", ident, "--dismiss", "reason"])
    assert result.exit_code == 0, result.output
    result = runner.invoke(cli, ["suggest", "orphan", "Again"])
    assert result.exit_code != 0 and "unknown project" in result.output


def test_suggest_warns_about_near_miss_name(dirs: RepoDirs, tmp_path: Path):
    from chitty import mcp

    register_project("make-mate", dirs.root)
    runner = CliRunner()
    for options in ([], ["--observation"]):
        result = runner.invoke(cli, ["suggest", "mate", "T", *options])
        assert result.exit_code != 0
        assert "did you mean make-mate?" in result.stderr
        assert result.stderr.index("make-mate?") < result.stderr.index("known projects:")
    result = runner.invoke(cli, ["suggest", "mate", "T", "--create"])
    assert result.exit_code == 0, result.output
    ident = result.stdout.split()[0]
    assert "make-mate" in result.stderr
    assert f"chitty suggest mate --withdraw {ident}" in result.stderr
    assert runner.invoke(cli, ["suggest", "mate", "--withdraw", ident]).exit_code == 0
    assert not (inbox_path("mate") / f"suggestion-{ident}.md").exists()
    assert "make-mate" in runner.invoke(cli, ["suggest", "mate", "T"]).stderr
    (inbox_path("mate") / "repo").write_text(str(tmp_path / "missing"))
    assert "make-mate" in runner.invoke(cli, ["suggest", "mate", "T"]).stderr
    assert "make-mate" in mcp.suggest("mate", "T")
    assert "make-mate" not in runner.invoke(cli, ["suggest", "mate", "T", "--observation"]).stderr
    second = tmp_path / "second"
    second.mkdir()
    register_project("mate", second)
    result = runner.invoke(cli, ["suggest", "mate", "T"])
    assert result.exit_code == 0
    assert "make-mate" not in result.stderr
