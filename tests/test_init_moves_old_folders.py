import tempfile
from datetime import date
from pathlib import Path

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty.config import CHITTY_VERSION
from chitty.errors import ChittyError
from chitty.model import new_task, parse
from chitty.store import Repo, init_repo
from tests import examples
from tests.conftest import CliRepo, RepoDirs
from tests.support import git


def ticket(root: Path, folder: str, name: str, status: str, owner: str | None) -> Path:
    path = root / "chitty" / folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        new_task(
            name.split("--")[1].removesuffix(".md"),
            date(2026, 1, 1),
            "Description",
            (),
            {"status": status, "owner": owner},
        ).render()
    )
    return path


def snapshot(root: Path) -> tuple[dict[str, bytes], set[str]]:
    return (
        {
            str(p.relative_to(root)): p.read_bytes()
            for p in root.rglob("*")
            if p.is_file() and not p.is_symlink() and ".git" not in p.relative_to(root).parts
        },
        {
            str(p.relative_to(root))
            for p in root.rglob("*")
            if p.is_dir() and ".git" not in p.relative_to(root).parts
        },
    )


@settings(max_examples=examples(35), deadline=None)
@example(
    cases=[
        ("tasks", "HUMAN", 2, "todo", None, True),
        ("human", "HUMAN", 2, "todo", None, True),
        ("backlog", "HUMAN", 2, "todo", None, True),
    ]
)
@given(
    st.lists(
        st.tuples(
            st.sampled_from(["tasks", "human", "backlog", "other"]),
            st.sampled_from(["TASK", "HUMAN", "OLD"]),
            st.integers(min_value=1, max_value=3),
            st.sampled_from(["todo", "done", "dropped", "doing"]),
            st.sampled_from([None, "alice", "human"]),
            st.booleans(),
        ),
        unique_by=lambda item: (item[0], item[1], item[2], item[5]),
        max_size=10,
    )
)
def test_moves_property(repo: RepoDirs, cases):
    with tempfile.TemporaryDirectory(dir=repo.tmp) as temp:
        root = Path(temp)
        (root / "chitty.toml").write_text((repo.root / "chitty.toml").read_text())
        init_repo(root, False, None, workflow=None)
        config_path = root / "chitty.toml"
        config_path.write_text(
            config_path.read_text().replace(
                'prefix = "TASK"', 'prefix = "TASK"\nold_prefixes = ["OLD"]', 1
            )
        )
        source = {}
        destinations = {}
        for folder, prefix, number, status, owner, archived in cases:
            name = f"{prefix}-{number}--ticket.md"
            path = ticket(root, folder + ("/archive" if archived else ""), name, status, owner)
            dest = root / "chitty" / "tasks" / ("archive" if archived else "") / name
            source[path] = (path.read_text(), folder, status, owner)
            destinations.setdefault(dest, []).append(path)
        before = snapshot(root)
        collisions = [paths for paths in destinations.values() if len(paths) > 1]
        if collisions:
            with pytest.raises(ChittyError) as error:
                init_repo(root, False, None, workflow=None)
            assert any(
                sum(str(path) in str(error.value) for path in paths) >= 2 for paths in collisions
            )
            assert snapshot(root) == before
            return
        written = init_repo(root, False, None, workflow=None)
        for old, (_, folder, _, _) in source.items():
            if folder != "tasks":
                assert old in written
                assert (
                    root
                    / "chitty"
                    / "tasks"
                    / ("archive" if old.parent.name == "archive" else "")
                    / old.name
                    in written
                )
        for dest, paths in destinations.items():
            original, folder, status, owner = source[paths[0]]
            expected = parse(original)
            if (
                folder == "human"
                and dest.parent.name != "archive"
                and status not in ("done", "dropped")
                and owner is None
            ):
                expected = expected.with_owner("human")
            assert dest.read_text() == expected.render()
        assert set((root / "chitty" / "tasks").rglob("*.md")) == set(destinations)
        config = Repo.open(root).config.contexts["tasks"]
        moved_prefixes = {
            parse_id.name.split("-")[0]
            for parse_id, (_, folder, _, _) in source.items()
            if folder != "tasks"
        } - {config.prefix}
        assert set(config.old_prefixes) == moved_prefixes | {"OLD"}
        after = snapshot(root)
        assert init_repo(root, False, None, workflow=None) == []
        assert snapshot(root) == after


def setup_git(cli: CliRepo) -> None:
    root = cli.root
    git(root, "init", "-b", "main")
    git(root, "config", "user.name", "Test")
    git(root, "config", "user.email", "test@example.com")
    config = root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    git(root, "add", "chitty.toml")
    git(root, "commit", "-m", "initial config")
    cli.run("init")


def stale_tickets(cli: CliRepo) -> tuple[Path, Path, Path]:
    root = cli.root
    one = ticket(root, "human", "HUMAN-1--one.md", "todo", None)
    two = ticket(root, "human/archive", "HUMAN-2--two.md", "done", None)
    task = ticket(root, "tasks", "TASK-1--task.md", "todo", None)
    task.write_text(
        task.read_text().replace("status: todo", "status: todo\ndepends_on:\n  - HUMAN-1")
    )
    config = root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            f'chitty_version = "{CHITTY_VERSION}"', 'chitty_version = "0.15.0"'
        )
    )
    git(root, "add", ".")
    git(root, "commit", "-m", "old tickets")
    return one, two, task


def test_upgrade_moves_and_commits(cli: CliRepo):
    setup_git(cli)
    one, two, _ = stale_tickets(cli)
    cli.run("note", "TASK-1", "x")
    assert not one.exists() and not two.exists()
    assert parse((cli.root / "chitty/tasks" / one.name).read_text()).frontmatter.owner == "human"
    assert (cli.root / "chitty/tasks/archive" / two.name).exists()
    changes = git(cli.root, "show", "--format=", "--name-status", "--no-renames", "HEAD^")
    for name in (
        "chitty/human/" + one.name,
        "chitty/human/archive/" + two.name,
        "chitty/tasks/" + one.name,
        "chitty/tasks/archive/" + two.name,
    ):
        assert name in changes
    cli.run("show", "HUMAN-1")
    cli.run("check")
    assert "no next ticket" in cli.run("next", exit_code=3).output
    assert git(cli.root, "status", "--porcelain") == ""


def test_failed_commit_restores_everything(cli: CliRepo):
    setup_git(cli)
    old, _, _ = stale_tickets(cli)
    old.chmod(0o755)
    git(cli.root, "add", str(old.relative_to(cli.root)))
    git(cli.root, "commit", "-m", "executable old ticket")
    unrelated = cli.root / "unrelated"
    unrelated.write_text("staged")
    git(cli.root, "add", "unrelated")
    hook = cli.root / ".git/hooks/pre-commit"
    hook.write_text(
        "#!/bin/sh\n"
        "if [ ! -e chitty/human/HUMAN-1--one.md ] && "
        "[ ! -e chitty/human/archive/HUMAN-2--two.md ] && "
        "[ -f chitty/tasks/HUMAN-1--one.md ] && "
        "[ -f chitty/tasks/archive/HUMAN-2--two.md ]; then\n"
        "  echo moved > .git/hook-reached\n"
        "fi\n"
        "exit 1\n"
    )
    hook.chmod(0o755)
    before = (
        snapshot(cli.root),
        git(cli.root, "status", "--porcelain"),
        git(cli.root, "rev-parse", "HEAD"),
        git(cli.root, "ls-files", "--stage"),
        git(cli.root, "diff", "--cached", "--binary"),
    )
    with pytest.raises(ChittyError):
        init_repo(cli.root, False, "upgrade", workflow=None)
    assert (cli.root / ".git/hook-reached").exists()
    assert old.stat().st_mode & 0o777 == 0o755
    assert (
        snapshot(cli.root),
        git(cli.root, "status", "--porcelain"),
        git(cli.root, "rev-parse", "HEAD"),
        git(cli.root, "ls-files", "--stage"),
        git(cli.root, "diff", "--cached", "--binary"),
    ) == before


def test_uncommitted_ticket_is_not_moved(cli: CliRepo):
    setup_git(cli)
    one, _, _ = stale_tickets(cli)
    unrelated = ticket(cli.root, "tasks", "TASK-2--unrelated.md", "todo", None)
    git(cli.root, "add", str(unrelated.relative_to(cli.root)))
    git(cli.root, "commit", "-m", "unrelated ticket")
    one.write_text(one.read_text() + "\nUncommitted.\n")
    result = cli.run("init", exit_code=1)
    assert "chitty/human/" in result.output
    with pytest.raises(ChittyError, match="chitty/human/"):
        Repo.open(cli.root).refresh_setup()
    result = cli.run("note", "TASK-2", "x")
    assert "warning:" in result.output and "chitty/human/" in result.output
    assert one.exists() and "Uncommitted." in one.read_text()
    assert not (cli.root / "chitty/tasks" / one.name).exists()


def test_unicode_old_directory_is_committed(cli: CliRepo):
    setup_git(cli)
    stale_tickets(cli)
    old = ticket(cli.root, "húman", "OTHER-3--three.md", "todo", None)
    git(cli.root, "add", ".")
    git(cli.root, "commit", "-m", "additional old ticket")
    cli.run("init")
    assert not old.exists()
    assert (cli.root / "chitty/tasks" / old.name).exists()
    assert git(cli.root, "status", "--porcelain") == ""


def test_untracked_old_file_refuses_autocommit(cli: CliRepo):
    setup_git(cli)
    stale_tickets(cli)
    untracked = ticket(cli.root, "strange name é", "OTHER-4--four.md", "todo", None)
    result = cli.run("init", exit_code=1)
    assert str(untracked.relative_to(cli.root)) in result.output
    assert untracked.exists()


def test_without_autocommit_moves_untracked_without_committing(cli: CliRepo):
    git(cli.root, "init", "-b", "main")
    git(cli.root, "config", "user.name", "Test")
    git(cli.root, "config", "user.email", "test@example.com")
    git(cli.root, "add", "chitty.toml")
    git(cli.root, "commit", "-m", "config")
    old = ticket(cli.root, "human", "HUMAN-1--one.md", "todo", None)
    head = git(cli.root, "rev-parse", "HEAD")
    cli.run("init")
    assert not old.exists()
    assert (cli.root / "chitty/tasks" / old.name).exists()
    assert git(cli.root, "rev-parse", "HEAD") == head
    assert git(cli.root, "status", "--porcelain")


def test_pyproject_prefixes_and_empty_directories(repo: RepoDirs):
    config = repo.root / "chitty.toml"
    config.unlink()
    (repo.root / "pyproject.toml").write_text(
        '[project]\nname = "example"\nversion = "1.0"\n'
        '[tool.chitty]\nformat = 1\nautocommit = false\nprefix = "TASK"\nold_prefixes = ["OLD"]\n'
    )
    ticket(repo.root, "backlog", "HUMAN-1--one.md", "todo", None)
    (repo.root / "chitty/backlog/archive").mkdir()
    init_repo(repo.root, False, None, workflow=None)
    assert not (repo.root / "chitty/backlog").exists()
    assert set(Repo.open(repo.root).default_context.old_prefixes) == {"OLD", "HUMAN"}
