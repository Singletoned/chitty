from unittest.mock import patch

from chitty.ids import TaskId
from chitty.store import Repo
from tests.conftest import CliRepo
from tests.support import SourceCopy


def test_standalone_does_not_read_history(source: SourceCopy):
    """Without Git, listing reads only the files on disk, so Chitty works in a plain directory."""
    source.file(1)
    repo = Repo.open(source.root)
    tasks = repo.tasks(repo.default_context, "active")
    assert [str(task.id) for task in tasks] == ["TASK-1"]


def test_branch_placement(cli: CliRepo, source: SourceCopy):
    """Each ticket shows its newest copy from any branch, including archive moves, so listing
    reflects work not yet landed.
    """
    source.init_git()
    first = source.file(1)
    source.file(2)
    source.commit()
    source.git("checkout", "-b", "task-1")
    archive = first.parent / "archive"
    archive.mkdir()
    first.rename(archive / first.name)
    (archive / first.name).write_text(
        (archive / first.name).read_text().replace("original", "archived branch")
    )
    source.commit()
    source.git("checkout", "main")
    source.git("checkout", "-b", "task-2")
    source.file(2, "branch two")
    source.commit()
    source.git("checkout", "main")
    source.git("checkout", "-b", "task-3")
    source.file(3, "branch three")
    source.commit()
    source.git("checkout", "main")
    source.file(2).write_text("not frontmatter")
    check_placement(cli, source)


def check_placement(cli: CliRepo, source: SourceCopy):
    repo = Repo.open(source.root)
    for number, title in [(1, "archived branch"), (2, "branch two"), (3, "branch three")]:
        found = repo.lookup(TaskId.parse(f"TASK-{number}"))
        assert found is not None
        assert found.task.frontmatter.title == title
    assert {t.task.frontmatter.title for t in repo.tasks(repo.default_context, "active")} == {
        "branch two",
        "branch three",
    }
    assert [t.task.frontmatter.title for t in repo.tasks(repo.default_context, "archived")] == [
        "archived branch"
    ]

    expected = {"archived branch", "branch two", "branch three"}
    assert len(repo.all_tasks()) == 3
    assert {t.task.frontmatter.title for t in repo.all_tasks()} == expected
    assert {t["title"] for t in cli.json("list")} == {"branch two", "branch three"}


def test_duplicate_across_locations(cli: CliRepo, source: SourceCopy):
    """Two files for one ID fail with both paths named, so the user can see which copy to delete."""
    first = source.file(1)
    archive = first.parent / "archive"
    archive.mkdir()
    other = archive / first.name
    other.write_text(first.read_text())
    result = cli.run("list", "--json", exit_code=1)
    assert "more than one file" in result.output
    assert str(first) in result.output
    assert str(other) in result.output


def test_identical_edits_on_both_branches(cli: CliRepo, source: SourceCopy):
    """The same edit on two branches is not a conflict, so only real divergence gets flagged."""
    source.setup_base()
    source.git("checkout", "-b", "task-1")
    source.file(1, "same edit")
    source.commit()
    source.git("checkout", "main")
    source.file(1, "same edit")
    source.git("add", "--all")
    source.git("commit", "--quiet", "-m", "main edit")
    assert source.git("rev-parse", "main") != source.git("rev-parse", "task-1")

    listed = cli.json("list")
    ticket = next(t for t in listed if t["id"] == "TASK-1")
    assert ticket["title"] == "same edit"
    assert "conflict" not in ticket
    shown = cli.run("show", "TASK-1")
    assert "same edit" in shown.output


def test_conflict_falls_back_to_main(cli: CliRepo, source: SourceCopy):
    """A ticket changed on both `main` and a branch shows `main`'s copy with a conflict note, so
    listing still works.
    """
    source.setup_changed_both()
    base = source.git("rev-parse", "main^")
    source.git("update-ref", "refs/remotes/origin/task-1", source.git("rev-parse", "task-1"))
    source.git("branch", "-D", "task-1")
    source.git("checkout", "-b", "task-2", base)

    ticket = next(t for t in cli.json("list") if t["id"] == "TASK-1")
    assert ticket["title"] == "main"
    assert "changed on both" in ticket["conflict"]


def test_conflict_and_isolated_allocation(cli: CliRepo, source: SourceCopy):
    """A conflicted ticket blocks `archive` without touching files, index or `HEAD`, and `add` still
    allocates an unused provisional ID.
    """
    source.setup_changed_both()
    source.git("update-ref", "refs/remotes/origin/task-1", source.git("rev-parse", "task-1"))
    source.git("branch", "-D", "task-1")
    listed = cli.json("list")
    assert "changed on both" in next(t for t in listed if t["id"] == "TASK-1")["conflict"]
    for args in [("archive",)]:
        before = {p: p.read_bytes() for p in (source.root / "chitty").rglob("*.md")}
        head = source.git("rev-parse", "HEAD")
        index = source.git("ls-files", "--stage")
        result = cli.run(*args, exit_code=1)
        assert "TASK-1" in result.output
        assert "changed on both" in result.output
        assert before == {p: p.read_bytes() for p in (source.root / "chitty").rglob("*.md")}
        assert head == source.git("rev-parse", "HEAD")
        assert index == source.git("ls-files", "--stage")
    occupied = source.file("BBBBBB")
    source.commit()
    original = occupied.read_bytes()
    source.git("checkout", "-b", "feature")
    source.file(4).write_text("not frontmatter")
    with patch("chitty.store._provisional_draw", side_effect=[0] * 6 + [1] + [0] * 5):
        added = cli.json("add", "-s", "todo", "new ticket", "-d", "description")
    assert added["id"] == "TASK-CBBBBB"
    assert occupied.read_bytes() == original
