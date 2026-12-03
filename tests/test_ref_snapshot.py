import tempfile
from pathlib import Path
from unittest.mock import patch

from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty import git as chitty_git
from chitty.errors import ChittyError
from chitty.store import Repo
from tests import examples
from tests.conftest import RepoDirs
from tests.support import CONFIG, commit_all, git, init_git


def ticket(root: Path, number: int, title: str = "original") -> Path:
    path = root / f"chitty/tasks/TASK-{number}--example.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"---\ntitle: {title}\nstatus: todo\ncreated: 2026-01-01\n---\n"
        "\n## Description\n\nFixture.\n"
    )
    return path


def results(root: Path):
    repo = Repo.open(root)
    ids = repo.ticket_ids()
    results = {}
    for task_id in ids:
        try:
            source = repo.source_of(task_id)
            copy = repo.source_copy(task_id)
            results[str(task_id)] = (
                source,
                None if copy is None else copy.task.frontmatter.title,
            )
        except ChittyError as error:
            results[str(task_id)] = str(error)
    return ids, results


@settings(max_examples=examples(25), deadline=None)
@example([(False, True, False, "delete")])
@example([(True, True, False, "move")])
@example([(True, True, True, "delete")])
@given(
    st.lists(
        st.tuples(
            st.booleans(),
            st.booleans(),
            st.booleans(),
            st.sampled_from(["none", "delete", "move"]),
        ),
        min_size=1,
        max_size=3,
    )
)
def test_ref_snapshot(repo: RepoDirs, cases):
    """Ticket branches deleted or moved after Chitty reads branch tips do not change the sources
    or copies it reports, so one command sees a single consistent snapshot of refs.
    """
    with tempfile.TemporaryDirectory(dir=repo.tmp) as directory:
        root = Path(directory)
        (root / "chitty.toml").write_text(CONFIG)
        init_git(root)
        for number, (on_main, _, _, _) in enumerate(cases, 1):
            if on_main:
                ticket(root, number)
        commit_all(root)
        moves = {}
        for number, (on_main, branch_changes, _, action) in enumerate(cases, 1):
            git(root, "checkout", "-b", f"task-{number}", "main")
            if branch_changes:
                ticket(root, number, "branch")
            else:
                (root / f"other-{number}").write_text("branch")
            commit_all(root)
            original = git(root, "rev-parse", "HEAD")
            if action == "move":
                ticket(root, number, "moved")
                commit_all(root)
                moves[number] = git(root, "rev-parse", "HEAD")
                git(root, "reset", "--hard", original)
            git(root, "checkout", "main")
        for number, (on_main, _, main_changes, _) in enumerate(cases, 1):
            if on_main and main_changes:
                ticket(root, number, "main changed")
        commit_all(root)
        expected = results(root)
        branch_tips = chitty_git.branch_tips
        first = True

        def mutate(root):
            nonlocal first
            tips = branch_tips(root)
            if first:
                first = False
                for number, (_, _, _, action) in enumerate(cases, 1):
                    ref = f"refs/heads/task-{number}"
                    if action == "delete":
                        git(root, "update-ref", "-d", ref)
                    elif action == "move":
                        git(root, "update-ref", ref, moves[number])
            return tips

        with patch.object(chitty_git, "branch_tips", mutate):
            assert results(root) == expected
