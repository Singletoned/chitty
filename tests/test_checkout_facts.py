import tempfile
from collections import Counter
from contextlib import ExitStack
from datetime import date
from pathlib import Path
from unittest.mock import patch

from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.store import Edit, Repo
from tests import examples
from tests.conftest import RepoDirs
from tests.support import CONFIG, git, init_git, wrapped_git


@settings(max_examples=examples(20), deadline=None)
@given(
    linked=st.booleans(),
    operations=st.lists(st.sampled_from(["add", "edit", "find", "tasks"]), min_size=1, max_size=8),
)
def test_asks_git_once(repo: RepoDirs, linked: bool, operations: list[str]) -> None:
    with tempfile.TemporaryDirectory(dir=repo.tmp) as directory:
        root = Path(directory) / "main"
        root.mkdir()
        (root / "chitty.toml").write_text(CONFIG.replace("autocommit = false", "autocommit = true"))
        init_git(root)
        if linked:
            checkout = Path(directory) / "linked"
            git(root, "worktree", "add", "-b", "plan/test", str(checkout), "main")
        else:
            checkout = root
        store = Repo.open(checkout)
        context = store.default_context
        with ExitStack() as stack:
            stack.enter_context(patch.dict("os.environ", {"CHITTY_ACTOR": "test"}))
            calls = wrapped_git(stack)
            task = store.add(context, "Initial", "Description", [], {}, date(2026, 1, 1)).task
            for i, operation in enumerate(operations):
                if operation == "add":
                    task = store.add(
                        context, f"Task {i}", "Description", [], {}, date(2026, 1, 1)
                    ).task
                elif operation == "edit":
                    store.edit(task.id, Edit(note=f"Note {i}"))
                elif operation == "find":
                    store.find(task.id)
                else:
                    store.tasks(context, "all")
        counts = Counter(name for name, args, _ in calls if args and args[0] == checkout)
        assert counts["is_repository"] <= 2, counts
        assert counts["is_linked_worktree"] <= 1, counts
        assert counts["main_checkout"] <= 1, counts


def test_main_branch_config_is_reread_after_write(repo: RepoDirs) -> None:
    root = repo.root
    (root / "chitty.toml").write_text(CONFIG)
    init_git(root)
    checkout = repo.tmp / "linked"
    git(root, "worktree", "add", "-b", "plan/test", str(checkout), "main")
    store = Repo.open(checkout)
    assert store._main_branch() == "main"
    (root / "chitty.toml").write_text('main_branch = "other"\n' + CONFIG)
    with patch.dict("os.environ", {"CHITTY_ACTOR": "test"}):
        store.add(store.default_context, "Task", "Description", [], {}, date(2026, 1, 1))
    assert store._main_branch() == "other"
