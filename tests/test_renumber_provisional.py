import json
import os
import re
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

import pytest
from click.testing import CliRunner, Result
from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty.cli import cli as command
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.model import RENUMBERABLE_STATUSES, STATUSES
from chitty.store import Repo
from tests import examples
from tests.conftest import CliRepo, RepoDirs
from tests.support import CONFIG, commit_all, git, init_git


def run_cli(*args: str, exit_code: int = 0) -> Result:
    """Run the CLI in the current directory and environment, checking its exit code."""
    result = CliRunner().invoke(command, list(args), catch_exceptions=False)
    assert result.exit_code == exit_code, result.output
    return result


def build_provisional_repo(root: Path, provisional: int) -> None:
    (root / "chitty.toml").write_text(CONFIG.replace("autocommit = false", "autocommit = true"))

    def git(*args):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)

    git("init", "-b", "main")
    git("config", "user.name", "Tester")
    git("config", "user.email", "tester@example.com")
    run_cli("add", "-s", "todo", "Numbered", "-d", "Fixture.")
    git("switch", "-c", "feature")
    for i in range(provisional):
        run_cli("add", "-s", "todo", f"P{i}", "-d", "Fixture.")
    git("switch", "main")
    git("merge", "feature")


def build_split_repo(
    root: Path, main_count: int, branch_count: int, linked: bool
) -> tuple[set[str], dict[Path, bytes]]:
    build_provisional_repo(root, main_count)
    tasks = root / "chitty/tasks"
    main_provisional = sorted(tasks.glob("TASK-*--p*.md"))
    if linked and main_provisional:
        numbered = next(tasks.glob("TASK-1--*.md"))
        task_id = main_provisional[0].name.split("--")[0]
        numbered.write_text(
            numbered.read_text().replace("status: ", f"depends_on: [{task_id}]\nstatus: ")
        )
        subprocess.run(["git", "add", str(numbered)], cwd=root, check=True)
        subprocess.run(
            ["git", "commit", "-m", "Link fixture"], cwd=root, check=True, capture_output=True
        )
    before = {p: p.read_bytes() for p in (root / "chitty").rglob("*") if p.is_file()}
    subprocess.run(["git", "switch", "-c", "split"], cwd=root, check=True, capture_output=True)
    for i in range(branch_count):
        run_cli("add", "-s", "todo", f"Branch {i}", "-d", "Fixture.")
    branch_ids = {p.name.split("--")[0] for p in tasks.glob("TASK-*--branch-*.md")}
    return branch_ids, before


@pytest.fixture
def outside(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> Path:
    old = repo.root / "chitty/tasks/TASK-AAAAAA--alpha.md"
    old.parent.mkdir(parents=True)
    old.write_text(
        "---\ntitle: Alpha\nstatus: todo\ncreated: 2026-01-01\n"
        "provisional: true\n---\n\n## Description\n\nFixture.\n"
    )
    monkeypatch.setenv("CHITTY_ACTOR", "tester")
    return old


def test_without_autocommit(repo: RepoDirs, outside: Path):
    """Without autocommit, renumbering provisional tickets works on plain files with no Git
    repository.
    """
    changes = Repo.open(repo.root).renumber_provisional().changes
    assert [str(change.task.id) for change in changes] == ["TASK-1"]
    assert (outside.parent / "TASK-1--alpha.md").is_file()
    assert not outside.exists()
    assert not (repo.root / ".git").exists()


def test_autocommit_requires_git_without_changes(repo: RepoDirs, outside: Path):
    """With autocommit on but no Git repository, renumbering fails before writing anything, so no
    half-done rename is left.
    """
    root = repo.root
    config = root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    with pytest.raises(ChittyError) as caught:
        Repo.open(root).renumber_provisional()
    assert "requires" in str(caught.value)
    assert "to be in a Git work tree" in str(caught.value)
    assert before == {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    assert not (root / ".git").exists()


def prepare_fixture(root: Path) -> None:
    init_git(root)

    def put(name, title, extra="", body="Fixture."):
        path = root / "chitty" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"---\ntitle: {title}\nstatus: todo\ncreated: 2026-01-01\n"
            f"{extra}---\n\n## Description\n\n{body}\n"
        )

    put("tasks/archive/TASK-AAAAAA--alpha.md", "Alpha", "provisional: true\n")
    put("tasks/TASK-BAAAAA--beta.md", "Beta", "provisional: true\ndepends_on: [TASK-AAAAAA]\n")
    put(
        "tasks/TASK-3--after-task-aaaaaa.md",
        "After TASK-AAAAAA",
        "depends_on: [TASK-BAAAAA]\n",
        "TASK-AAAAAA TASK-BAAAAA TASK-4\n\n## History\n\n"
        "- 2026-01-01T00:00:00Z tester: TASK-AAAAAA",
    )
    put("human/HUMAN-1--old-name.md", "Human one")
    commit_all(root)


def test_prepare(repo: RepoDirs):
    """Planning a renumber maps provisional IDs to the next free numbers and rewrites links,
    mentions, names and history in memory only, leaving files untouched until it commits.
    """
    root = repo.root
    prepare_fixture(root)
    before = {p: p.read_bytes() for p in (root / "chitty").rglob("*") if p.is_file()}
    store = Repo.open(root)
    mapping, writable, _, _ = store._plan_provisional_renumbering(None)
    assert {str(k): str(v) for k, v in mapping.items()} == {
        "TASK-AAAAAA": "TASK-5",
        "TASK-BAAAAA": "TASK-6",
    }
    with mock.patch.dict(os.environ, {"CHITTY_ACTOR": "tester"}):
        result = store._prepare_renumbering(mapping, writable)
    assert len(result) == 3
    entries = {str(old.id): (old, task, path) for old, task, path in result}
    assert set(entries) == {"TASK-AAAAAA", "TASK-BAAAAA", "TASK-3"}
    for old_id, expected in [
        ("TASK-AAAAAA", "tasks/archive/TASK-5--alpha.md"),
        ("TASK-BAAAAA", "tasks/TASK-6--beta.md"),
        ("TASK-3", "tasks/TASK-3--after-task-5.md"),
    ]:
        old, task, path = entries[old_id]
        assert path == root / "chitty" / expected
        if old_id != "TASK-3":
            assert task.frontmatter.provisional is None
            assert task.frontmatter.moved_from == old_id
            history = task.section("History") or ""
            assert history.rstrip().splitlines()[-1].endswith(f"renumbered from {old_id}")
    assert entries["TASK-BAAAAA"][1].frontmatter.depends_on == ["TASK-5"]
    old, task, _ = entries["TASK-3"]
    assert task.frontmatter.depends_on == ["TASK-6"]
    assert "TASK-5 TASK-6 TASK-4" in (task.section("Description") or "")
    assert task.section("History") == old.task.section("History")
    assert before == {p: p.read_bytes() for p in (root / "chitty").rglob("*") if p.is_file()}


def test_failed_commit_restores_transaction(repo: RepoDirs):
    """When the autocommit fails, renumbering restores files, index and `HEAD`, so a rejected commit
    leaves no partial rename.
    """
    root = repo.root
    prepare_fixture(root)
    config = root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    commit_all(root)
    hook = root / ".git/hooks/pre-commit"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)

    def snapshot():
        files = {p: p.read_bytes() for p in (root / "chitty").rglob("*") if p.is_file()}
        return (
            files,
            git(root, "rev-parse", "HEAD"),
            git(root, "ls-files", "-s"),
            git(root, "status", "--porcelain"),
        )

    before = snapshot()
    with (
        mock.patch.dict(os.environ, {"CHITTY_ACTOR": "tester"}),
        pytest.raises(ChittyError, match="autocommit failed"),
    ):
        Repo.open(root).renumber_provisional()
    assert snapshot() == before


def test_transaction(repo: RepoDirs):
    """Renumbering writes every rename and rewrite in one commit naming each ticket, leaves
    unrelated tickets alone, and does nothing when run again.
    """
    root = repo.root
    prepare_fixture(root)
    config = root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    commit_all(root)
    store = Repo.open(root)
    human = root / "chitty/human/HUMAN-1--old-name.md"
    human_before = human.read_bytes()
    mapping, writable, _, _ = store._plan_provisional_renumbering(None)
    with (
        mock.patch.dict(os.environ, {"CHITTY_ACTOR": "tester"}),
        mock.patch("chitty.store.datetime") as clock,
    ):
        clock.now.return_value = datetime(2026, 1, 1, tzinfo=UTC)
        prepared = store._prepare_renumbering(mapping, writable)
        count = int(git(root, "rev-list", "--count", "HEAD"))
        changes = store.renumber_provisional().changes
    assert {str(c.task.id) for c in changes} == {"TASK-5", "TASK-6"}
    assert int(git(root, "rev-list", "--count", "HEAD")) == count + 1
    message = git(root, "show", "-s", "--format=%B", "HEAD")
    for task_id in ("TASK-3", "TASK-5", "TASK-6"):
        assert f"Task: {task_id}" in message
    names = git(root, "show", "--name-status", "--format=", "--no-renames", "HEAD")
    for old, task, path in prepared:
        assert not old.path.exists()
        assert path.read_text() == task.render()
        assert f"D\t{old.path.relative_to(root)}" in names
        assert f"A\t{path.relative_to(root)}" in names
    assert human.read_bytes() == human_before
    head = git(root, "rev-parse", "HEAD")
    before = {p: p.read_bytes() for p in (root / "chitty").rglob("*") if p.is_file()}
    assert store.renumber_provisional().changes == ()
    assert git(root, "rev-parse", "HEAD") == head
    assert before == {p: p.read_bytes() for p in before}


def cli_git(cli: CliRepo, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cli.root, check=True, capture_output=True, text=True
    ).stdout


def feature_fixture(cli: CliRepo) -> None:
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    cli_git(cli, "init", "-b", "main")
    cli_git(cli, "config", "user.name", "Tester")
    cli_git(cli, "config", "user.email", "tester@example.com")
    cli_git(cli, "add", ".")
    cli_git(cli, "commit", "-m", "fixture")
    cli_git(cli, "switch", "-c", "feature")
    cli.run("add", "-s", "todo", "One", "-d", "Fixture.")
    cli.run("add", "-s", "todo", "Two", "-d", "Fixture.")
    cli_git(cli, "switch", "main")
    cli_git(cli, "merge", "feature")


def test_reports_passed_over_mention(cli: CliRepo):
    """Renumbering skips a free number already mentioned in a ticket and says why, so old mentions
    never point at a new ticket.
    """
    build_provisional_repo(cli.root, 1)
    numbered = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    numbered.write_text(numbered.read_text().replace("Fixture.", "See TASK-2."))
    cli_git(cli, "add", ".")
    cli_git(cli, "commit", "-m", "Mention next number")
    result = cli.run("renumber")
    assert "TASK-3" in result.stdout
    assert "passed over TASK-2: mentioned in TASK-1" in result.stderr


def test_path_reports_new_owner_without_duplicates(cli: CliRepo):
    """A passed-over number is reported once, naming the mentioning ticket by its new ID."""
    build_provisional_repo(cli.root, 1)
    path = next((cli.root / "chitty/tasks").glob("TASK-*--p*.md"))
    path.write_text(path.read_text().replace("Fixture.", "TASK-2 TASK-2."))
    cli_git(cli, "add", ".")
    cli_git(cli, "commit", "-m", "Mention next number")
    result = cli.run("renumber", str(path))
    assert "passed over TASK-2: mentioned in TASK-3" in result.stderr


@settings(max_examples=examples(15), deadline=None)
@example(statuses=["todo", "done"])
@given(statuses=st.lists(st.sampled_from(STATUSES), min_size=1, max_size=4))
def test_only_unstarted_provisional_tickets_are_renumbered(cli: CliRepo, statuses):
    """Only provisional tickets not yet started are renumbered, since started work already uses the
    ID in branches and commits; others keep it but get links rewritten.
    """
    root = Path(tempfile.mkdtemp(dir=cli.tmp))
    previous = Path.cwd()
    try:
        os.chdir(root)
        assert RENUMBERABLE_STATUSES == STATUSES[:6]
        build_provisional_repo(root, len(statuses))
        paths = sorted((root / "chitty/tasks").glob("TASK-*--p*.md"))
        ids = [path.name.split("--")[0] for path in paths]
        before = {}
        for i, (path, status) in enumerate(zip(paths, statuses, strict=True)):
            text = path.read_text().replace("status: todo", f"status: {status}")
            text = text.replace("Fixture.", f"Fixture. See {ids[(i + 1) % len(ids)]}.")
            path.write_text(text)
            before[path] = text
        subprocess.run(["git", "add", "."], check=True, capture_output=True)
        subprocess.run(["git", "commit", "-m", "Set statuses"], check=True, capture_output=True)
        result = cli.run("renumber")
        mapping = {
            parts[1]: parts[3] for line in result.stdout.splitlines() if (parts := line.split())
        }
        expected = {
            task_id
            for task_id, status in zip(ids, statuses, strict=True)
            if status in RENUMBERABLE_STATUSES
        }
        assert set(mapping) == expected
        assert "not renumbered" not in result.stderr
        for path, status in zip(paths, statuses, strict=True):
            if status not in RENUMBERABLE_STATUSES:
                text = before[path]
                for old, new in mapping.items():
                    text = text.replace(old, new)
                assert path.read_text() == text
                assert "provisional: true" in text
    finally:
        os.chdir(previous)


def test_explicit_done_provisional_is_refused_without_changes(cli: CliRepo):
    """Renumbering a done provisional ticket by path is refused with no file or commit changes."""
    build_provisional_repo(cli.root, 1)
    path = next((cli.root / "chitty/tasks").glob("TASK-*--p*.md"))
    path.write_text(path.read_text().replace("status: todo", "status: done"))
    cli_git(cli, "add", ".")
    cli_git(cli, "commit", "-m", "Finish ticket")
    before = {p: p.read_bytes() for p in (cli.root / "chitty").rglob("*.md")}
    head = cli_git(cli, "rev-parse", "HEAD")
    result = cli.run("renumber", str(path), exit_code=1)
    assert f"cannot renumber {path.name.split('--')[0]}: status done" in result.stderr
    assert before == {p: p.read_bytes() for p in before}
    assert cli_git(cli, "rev-parse", "HEAD") == head
    assert cli_git(cli, "status", "--porcelain") == ""


def test_unconfigured_link_skips_provisional(cli: CliRepo):
    """A provisional ticket linked from a context Chitty does not manage is left alone, since that
    link could not be rewritten.
    """
    cli_git(cli, "init", "-b", "main")
    cli_git(cli, "config", "user.name", "Tester")
    cli_git(cli, "config", "user.email", "tester@example.com")

    def put(location, task_id, provisional=False):
        path = cli.root / "chitty" / location / f"{task_id}--example.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        flag = "provisional: true\n" if provisional else ""
        path.write_text(
            f"---\ntitle: example\nstatus: todo\ncreated: 2026-01-01\n{flag}---\n"
            "\n## Description\n\nFixture.\n"
        )
        return path

    put("tasks", "TASK-AAAAAA", provisional=True)
    blocked = put("tasks", "TASK-BAAAAA", provisional=True)
    other = put("other", "OTHER-1")
    other.write_text(
        other.read_text().replace("status: todo\n", "status: todo\ndepends_on: [TASK-BAAAAA]\n")
    )
    cli_git(cli, "add", ".")
    cli_git(cli, "commit", "-m", "fixture")
    repo = Repo.open(cli.root)
    with pytest.raises(
        ChittyError, match="cannot renumber TASK-BAAAAA: OTHER-1 links to it in depends_on"
    ):
        repo._plan_provisional_renumbering((TaskId.parse("TASK-BAAAAA"),))
    result = cli.run("renumber")
    assert len(result.stdout.splitlines()) == 1
    assert "renumbered TASK-AAAAAA -> TASK-1 " in result.stdout
    assert "not renumbered TASK-BAAAAA: OTHER-1 links to it in depends_on" in result.stderr
    assert "provisional: true" in blocked.read_text()


@settings(max_examples=examples(3), deadline=None)
@given(provisional=st.integers(min_value=1, max_value=3))
def test_old_id_error_names_new_id(cli: CliRepo, provisional):
    root = Path(tempfile.mkdtemp(dir=cli.tmp))
    previous = Path.cwd()
    try:
        os.chdir(root)
        build_provisional_repo(root, provisional)
        items = json.loads(cli.run("renumber", "--json").stdout)
        git(root, "add", "chitty.toml")
        git(root, "commit", "-m", "Track fixture configuration")
        plan = root.parent / f"{root.name}-plan"
        git(root, "worktree", "add", "-b", "plan/test", str(plan), "main")
        for directory in (root, plan):
            os.chdir(directory)
            before = {
                p.relative_to(directory): p.read_bytes()
                for p in directory.rglob("*")
                if p.is_file() and ".git" not in p.relative_to(directory).parts
            }
            for item in items:
                old, new = item["moved_from"], item["id"]
                for args in (
                    ("show", old),
                    ("note", old, "test"),
                    ("edit", old, "--title", "changed"),
                ):
                    result = cli.run(*args, exit_code=1)
                    assert old in result.stderr and new in result.stderr
                    assert before == {
                        p.relative_to(directory): p.read_bytes()
                        for p in directory.rglob("*")
                        if p.is_file() and ".git" not in p.relative_to(directory).parts
                    }
    finally:
        os.chdir(previous)


def test_old_id_error_names_every_match(cli: CliRepo):
    build_provisional_repo(cli.root, 2)
    items = json.loads(cli.run("renumber", "--json").stdout)
    old = items[0]["moved_from"]
    path = next((cli.root / "chitty/tasks").glob(f"{items[1]['id']}--*.md"))
    path.write_text(path.read_text().replace(items[1]["moved_from"], old))
    result = cli.run("show", old, exit_code=1)
    assert all(item["id"] in result.stderr for item in items)


@settings(max_examples=examples(5), deadline=None)
@given(provisional=st.integers(min_value=0, max_value=3))
def test_renumber_is_idempotent(cli: CliRepo, provisional):
    """A second `renumber` finds nothing to do and makes no commit, so it is safe to run at any
    time.
    """
    root = Path(tempfile.mkdtemp(dir=cli.tmp))
    previous = Path.cwd()
    try:
        os.chdir(root)
        build_provisional_repo(root, provisional)
        first = cli.run("renumber")
        lines = first.stdout.splitlines()
        assert len(lines) == provisional
        assert all(line.startswith("renumbered ") for line in lines)
        head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True)
        before = {p: p.read_bytes() for p in (root / "chitty").rglob("*") if p.is_file()}
        second = cli.run("renumber")
        assert second.stderr.strip() == "nothing to renumber"
        assert subprocess.check_output(["git", "rev-parse", "HEAD"], text=True) == head
        assert before == {p: p.read_bytes() for p in (root / "chitty").rglob("*") if p.is_file()}
    finally:
        os.chdir(previous)


@settings(max_examples=examples(5), deadline=None)
@example(main_count=1, branch_count=1, linked=True)
@given(main_count=st.integers(0, 3), branch_count=st.integers(1, 3), linked=st.booleans())
def test_branch_renumbers_only_added_tickets(cli: CliRepo, main_count, branch_count, linked):
    """On a branch, `renumber` renumbers only tickets the branch added and never edits files from
    `main`, so merges stay clean.
    """
    root = Path(tempfile.mkdtemp(dir=cli.tmp))
    previous = Path.cwd()
    try:
        os.chdir(root)
        branch_ids, before = build_split_repo(root, main_count, branch_count, linked)
        assert len(branch_ids) == branch_count
        result = cli.run("renumber")
        lines = result.stdout.splitlines()
        assert len(lines) == branch_count
        assert {line.split()[1] for line in lines} == branch_ids
        assert before == {p: p.read_bytes() for p in before}
    finally:
        os.chdir(previous)


def test_mentions_are_skipped_but_do_not_raise_start(cli: CliRepo):
    """A mention of a far-off number is skipped but does not make numbering jump past it."""
    build_provisional_repo(cli.root, 1)
    numbered = next((cli.root / "chitty/tasks").glob("TASK-1--*.md"))
    numbered.write_text(numbered.read_text().replace("Fixture.", "TASK-9999 and TASK-2."))
    cli_git(cli, "add", str(numbered))
    cli_git(cli, "commit", "-m", "Mention unused numbers")
    result = cli.run("renumber", "--json")
    assert [item["id"] for item in json.loads(result.stdout)] == ["TASK-3"]


def test_branch_containing_main_renumbers_and_commits(cli: CliRepo):
    """On an up-to-date branch, `renumber` commits there and stays on that branch."""
    feature_fixture(cli)
    cli_git(cli, "switch", "-c", "fresh")
    cli.run("add", "-s", "todo", "Fresh", "-d", "Fixture.")
    before = cli_git(cli, "rev-parse", "HEAD")
    result = cli.run("renumber")
    assert len(result.stdout.splitlines()) == 1
    assert before != cli_git(cli, "rev-parse", "HEAD")
    assert "chitty: renumber" in cli_git(cli, "log", "-1", "--format=%s")
    assert cli_git(cli, "branch", "--show-current").strip() == "fresh"


def test_main(cli: CliRepo):
    """On `main`, `renumber` gives provisional tickets the next numbers in order and reports each
    old and new ID.
    """
    feature_fixture(cli)
    old = sorted(p.name.split("--")[0] for p in (cli.root / "chitty/tasks").glob("TASK-*.md"))
    result = cli.run("renumber")
    lines = result.stdout.splitlines()
    assert len(lines) == 2
    for i, old_id in enumerate(old, 1):
        assert re.search(rf"^renumbered {old_id} -> TASK-{i} /.*TASK-{i}--.*\.md$", lines[i - 1])
    assert cli.run("renumber").stderr.strip() == "nothing to renumber"


def test_json(cli: CliRepo):
    """`renumber --json` lists the renumbered tickets with `moved_from`, and an empty list when
    there is nothing to do or the branch is stale.
    """
    feature_fixture(cli)
    old = sorted(p.name.split("--")[0] for p in (cli.root / "chitty/tasks").glob("TASK-*.md"))
    result = cli.run("renumber", "--json")
    items = json.loads(result.stdout)
    assert len(items) == 2
    assert [item["id"] for item in items] == ["TASK-1", "TASK-2"]
    assert [item["moved_from"] for item in items] == old
    result = cli.run("renumber", "--json")
    assert json.loads(result.stdout) == []
    assert result.stderr.strip() == "nothing to renumber"
    cli_git(cli, "switch", "feature")
    result = cli.run("renumber", "--json")
    assert json.loads(result.stdout) == []
    assert result.stderr.strip() == "rebase onto main first; nothing changed"


def test_outside_git(cli: CliRepo):
    """Outside Git, `renumber` still renumbers every provisional ticket."""
    for ident, title in [("AAAAAA", "Alpha"), ("BAAAAA", "Beta")]:
        path = cli.root / f"chitty/tasks/TASK-{ident}--{title.lower()}.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"---\ntitle: {title}\nstatus: todo\ncreated: 2026-01-01\n"
            "provisional: true\n---\n\n## Description\n\nFixture.\n"
        )
    result = cli.run("renumber")
    assert len(result.stdout.splitlines()) == 2
    assert all(line.startswith("renumbered ") for line in result.stdout.splitlines())


def test_outside_git_after_prefix_change(cli: CliRepo):
    """After an ID prefix change, provisional tickets are numbered under the new prefix from 1,
    ignoring old-prefix numbers.
    """
    for _ in range(3):
        cli.run("add", "-s", "todo", "Old", "-d", "Text.")
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text().replace('prefix = "TASK"', 'prefix = "TK"'))
    provisional = cli.root / "chitty/tasks/TK-AAAAAA--alpha.md"
    provisional.write_text(
        "---\ntitle: Alpha\nstatus: todo\ncreated: 2026-01-01\n"
        "provisional: true\n---\n\n## Description\n\nFixture.\n"
    )
    result = cli.run("renumber")
    assert "TK-AAAAAA -> TK-1 " in result.stdout
    assert (provisional.parent / "TK-1--alpha.md").is_file()
    assert not (cli.root / ".git").exists()


def test_off_main(cli: CliRepo):
    """On a branch behind `main` or a detached `HEAD`, `renumber` refuses and changes no files or
    Git state.
    """
    feature_fixture(cli)
    (cli.root / "advance").write_text("advance")
    cli_git(cli, "add", "advance")
    cli_git(cli, "commit", "-m", "advance main")
    for args in [("switch", "feature"), ("switch", "--detach")]:
        cli_git(cli, *args)
        before = {p: p.read_bytes() for p in (cli.root / "chitty").rglob("*.md")}
        status = cli_git(cli, "status", "--porcelain")
        result = cli.run("renumber")
        assert result.stderr.strip() == "rebase onto main first; nothing changed"
        assert before == {p: p.read_bytes() for p in (cli.root / "chitty").rglob("*.md")}
        assert status == cli_git(cli, "status", "--porcelain")


def test_invalid_config(cli: CliRepo):
    """`renumber` fails loudly on an invalid `chitty.toml` rather than guessing settings."""
    feature_fixture(cli)
    (cli.root / "chitty.toml").write_text("bad = [\n")
    assert "invalid TOML" in cli.run("renumber", exit_code=1).stderr
