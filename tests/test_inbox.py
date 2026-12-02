import json
import os
import re
import subprocess
from pathlib import Path
from unittest import mock

import pytest
from click.testing import CliRunner

from chitty.cli import cli
from chitty.config import inbox_path, load_repo_config, register_project, registered_projects
from chitty.errors import ChittyError
from chitty.inbox import list_waiting, pull, suggest
from chitty.store import Repo, _default_project, init_repo
from tests.conftest import RepoDirs


@pytest.fixture
def dirs(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> RepoDirs:
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    return repo


def test_inbox_lists_named_project_and_path_outside_repo(
    dirs: RepoDirs, monkeypatch: pytest.MonkeyPatch
):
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
    invalid = runner.invoke(cli, ["inbox", "--pull", "external"])
    assert unknown.exit_code == 1, unknown.output
    assert "known projects: external, target" in unknown.output
    assert invalid.exit_code == 2, invalid.output
    assert "--pull cannot be combined with PROJECT" in invalid.output


def test_withdraw_paths_and_claim(dirs: RepoDirs):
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
    real_inbox = Path.home() / ".local/share/chitty/inbox"
    path = suggest("isolated", "Improve docs", None, True, dirs.root)

    assert path.exists()
    assert not path.is_relative_to(real_inbox)


def test_suggestion_description_escapes_literal_asterisks(dirs: RepoDirs):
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
    assert pull(store, ()) == ["TASK-1"]
    assert store.find(store.resolve("TASK-1")).task.section("Description") == expected


def test_create_with_path_is_pulled_after_init(dirs: RepoDirs):
    directory = dirs.tmp / "new-project"
    directory.mkdir()
    subprocess.run(["git", "init", "-q", str(directory)], check=True)
    suggest(str(directory), "A suggestion", None, True, dirs.root)
    init_repo(directory, False, None)
    store = Repo(directory, load_repo_config(directory))
    ids = pull(store, ())
    assert len(ids) == 1
    assert store.find(store.resolve(ids[0])).task.frontmatter.title == "A suggestion"


def test_create_with_dot_uses_directory_name(dirs: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    directory = dirs.tmp / "new-project"
    directory.mkdir()
    monkeypatch.chdir(directory)
    path = suggest(".", "Title", None, True, dirs.root)
    assert path.parent == inbox_path(_default_project(directory.name))


def test_path_errors_without_config_or_directory(dirs: RepoDirs, subtests: pytest.Subtests):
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
    path = suggest("open-source", "Improve docs", "Explain setup.", True, dirs.root)

    assert path.exists()
    text = path.read_text()
    assert "title: Improve docs" in text
    assert "origin:" in text
    assert "## Description" in text


def test_unknown_project_lists_known_names_and_create(dirs: RepoDirs):
    suggest("known", "One", None, True, dirs.root)

    with pytest.raises(ChittyError, match="known projects: known; use --create"):
        suggest("unknown", "Two", None, False, dirs.root)


def test_pull_keeps_sequential_default_context_with_backlog_configured(dirs: RepoDirs):
    path = suggest("target", "Inbox task", None, True, dirs.root)
    config = (dirs.root / "chitty.toml").read_text().replace(
        'default_context = "tasks"', 'default_context = "tasks"\nproject = "target"'
    ) + '\n[contexts.backlog]\nprefix = "BACKLOG"\nrandom_ids = true\n'
    (dirs.root / "chitty.toml").write_text(config)

    store = Repo(dirs.root, load_repo_config(dirs.root))
    assert pull(store, ()) == ["TASK-1"]
    assert not path.exists()
    assert (dirs.root / "chitty/tasks/TASK-1--inbox-task.md").exists()


def test_pull_creates_backlog_task_and_removes_suggestion(dirs: RepoDirs):
    path = suggest("target", "Inbox task", None, True, dirs.root)
    config = (
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "target"')
    )
    (dirs.root / "chitty.toml").write_text(config)

    store = Repo(dirs.root, load_repo_config(dirs.root))
    ids = pull(store, ())

    assert ids == ["TASK-1"]
    assert not path.exists()
    task = store.find(store.resolve("TASK-1")).task
    assert task.frontmatter.status == "backlog"
    assert re.search(
        r"^- [0-9-]{10}T[0-9:]{8}Z test-agent → backlog\n", task.section("History") or ""
    )
    assert "Suggestion origin" in task.render()


def test_pull_releases_invalid_suggestion_and_restores_config(dirs: RepoDirs):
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
    with pytest.raises(ChittyError, match="one line"):
        suggest("target", "Two\nlines", None, True, dirs.root)
    assert list(inbox_path("target").glob("suggestion-*.md")) == []


def test_list_waiting_names_file_for_invalid_yaml_or_missing_delimiters(
    dirs: RepoDirs, subtests: pytest.Subtests
):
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
    enter_directory_containing_chitty(dirs, monkeypatch)
    register_project("chitty", dirs.root)

    path = suggest("chitty", "Improve docs", None, False, dirs.root)

    assert path.parent == dirs.tmp / "data" / "chitty" / "inbox" / "chitty"


def test_bare_unregistered_local_directory_is_an_unknown_project(
    dirs: RepoDirs, monkeypatch: pytest.MonkeyPatch
):
    enter_directory_containing_chitty(dirs, monkeypatch)
    with pytest.raises(ChittyError, match="unknown project 'chitty'.*use --create"):
        suggest("chitty", "Improve docs", None, False, dirs.root)


def test_path_resolves_project_config(dirs: RepoDirs):
    other = dirs.tmp / "other"
    other.mkdir()
    (other / "chitty.toml").write_text(
        (dirs.root / "chitty.toml")
        .read_text()
        .replace('default_context = "tasks"', 'default_context = "tasks"\nproject = "other"')
    )

    path = suggest(str(other), "By path", None, False, dirs.root)

    assert "other" in str(path)
