from pathlib import Path
from unittest.mock import patch

import pytest
from hypothesis import find, given, settings
from hypothesis import strategies as st

from chitty import store
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.store import Repo, StoredTask
from tests import examples
from tests.conftest import RepoDirs
from tests.ticket_placements import (
    PLACEMENTS,
    Expected,
    checkout,
    edit_uncommitted,
    make_repo,
    place,
)


@st.composite
def generated_cases(draw):
    with_errors = draw(st.booleans())
    numbers = draw(st.lists(st.integers(1, 59), min_size=2, max_size=4, unique=True))
    placements = draw(
        st.lists(
            st.sampled_from("abcdeghkm" if with_errors else "abcdgh"),
            min_size=len(numbers),
            max_size=len(numbers),
        )
    )
    return list(zip(numbers, placements))


def generated_mismatches(parent: Path, case) -> list[str]:
    root = make_repo(parent)
    expected = [(number, place(root, placement, number)) for number, placement in case]
    repo = Repo.open(root)
    mismatches = []
    for number, item in expected:
        errors = item.errors or (("no task",) if item.title is None else ())
        try:
            found = repo.find(TaskId("TASK", number))
        except ChittyError as exc:
            if not errors or any(text not in str(exc) for text in errors):
                mismatches.append(f"{number}: unexpected find error {exc}")
        else:
            if errors or (found.task.frontmatter.title, found.archived) != (
                item.title,
                item.archived,
            ):
                mismatches.append(f"{number}: unexpected find result {found}")
    try:
        listed = repo.tasks(repo.context("tasks"), "all")
    except ChittyError as exc:
        if not any(item.errors for _, item in expected):
            mismatches.append(f"unexpected tasks error {exc}")
    else:
        actual = {(t.id.number, t.task.frontmatter.title, t.archived) for t in listed}
        wanted = {
            (
                n,
                ("main-2" if placement in "km" else "main") if item.errors else item.title,
                item.archived,
            )
            for (n, placement), (_, item) in zip(case, expected, strict=True)
            if item.title is not None or item.errors
        }
        if actual != wanted:
            mismatches.append(f"tasks {actual!r} != {wanted!r}")
    return mismatches


def placement_mismatches(parent: Path) -> list[str]:
    mismatches: list[str] = []
    for placement in PLACEMENTS:
        for edit in (False, True) if placement not in ("f", "i") else (False,):
            root = make_repo(parent)
            expected = place(root, placement, 5)
            if edit:
                edit_uncommitted(root, 5)
            title = "uncommitted" if edit and placement in ("a", "j") else expected.title
            repo = Repo.open(root)
            task_id = TaskId("TASK", 5)
            prefix = f"{placement} edit={edit}"
            for name, action in (
                ("find", lambda repo=repo, task_id=task_id: repo.find(task_id)),
                ("tasks", lambda repo=repo: repo.tasks(repo.context("tasks"), "all")),
            ):
                errors = (
                    expected.errors
                    if expected.errors
                    else ("no task",)
                    if title is None and name == "find"
                    else ()
                )
                try:
                    result = action()
                except ChittyError as exc:
                    if not errors:
                        mismatches.append(f"{prefix}: {name} raised {exc}")
                    for text in errors:
                        if text not in str(exc):
                            mismatches.append(f"{prefix}: {name} error missing {text!r}: {exc}")
                    continue
                if errors and name == "tasks" and placement in ("e", "k", "m"):
                    assert isinstance(result, list)
                    if len(result) != 1 or not all(
                        text in (result[0].conflict or "") for text in errors
                    ):
                        mismatches.append(f"{prefix}: missing conflict {errors!r}")
                elif errors:
                    mismatches.append(f"{prefix}: {name} did not raise ChittyError")
                elif isinstance(result, StoredTask):
                    actual = (result.task.frontmatter.title, result.archived)
                    if actual != (title, expected.archived):
                        mismatches.append(
                            f"{prefix}: find {actual!r} != {(title, expected.archived)!r}"
                        )
                else:
                    actual = [(t.task.frontmatter.title, t.archived) for t in result]
                    wanted = [] if title is None else [(title, expected.archived)]
                    if actual != wanted:
                        mismatches.append(f"{prefix}: tasks {actual!r} != {wanted!r}")
    return mismatches


def own_worktree_mismatches(parent: Path) -> list[str]:
    rows = {
        "b": (Expected("branch"), Expected("uncommitted")),
        "d": (Expected("remote"),),
        "e": (Expected(None, errors=("`origin/task-5`", "`task-5`")),) * 2,
        "g": (Expected("branch", archived=True),),
        "h": (Expected(None),),
        "j": (Expected("main-2"), Expected("main-2")),
        "k": (Expected("branch"), Expected("uncommitted")),
        "l": (Expected("remote"), Expected("remote")),
    }
    mismatches: list[str] = []
    for placement, variants in rows.items():
        for edit, expected in enumerate(variants):
            root = make_repo(parent)
            place(root, placement, 5)
            worktree = checkout(root, 2, 5)
            if edit:
                edit_uncommitted(worktree, 5)
            repo = Repo.open(worktree)
            task_id = TaskId("TASK", 5)
            prefix = f"{placement} edit={bool(edit)}"
            for name, action in (
                ("find", lambda repo=repo, task_id=task_id: repo.find(task_id)),
                ("tasks", lambda repo=repo: repo.tasks(repo.context("tasks"), "all")),
            ):
                errors = expected.errors or (
                    ("no task",) if expected.title is None and name == "find" else ()
                )
                try:
                    result = action()
                except ChittyError as exc:
                    if not errors or any(text not in str(exc) for text in errors):
                        mismatches.append(f"{prefix}: {name} unexpected error: {exc}")
                    continue
                if errors:
                    if name == "tasks" and placement in ("e", "k"):
                        assert isinstance(result, list)
                        if len(result) != 1 or not all(
                            text in (result[0].conflict or "") for text in errors
                        ):
                            mismatches.append(f"{prefix}: missing conflict {errors!r}")
                    else:
                        mismatches.append(f"{prefix}: {name} did not raise {errors!r}")
                    continue
                tasks = [result] if isinstance(result, StoredTask) else result
                actual = [(task.task.frontmatter.title, task.archived) for task in tasks]
                wanted = [] if expected.title is None else [(expected.title, expected.archived)]
                if actual != wanted:
                    mismatches.append(f"{prefix}: {name} {actual!r} != {wanted!r}")
    return mismatches


@settings(max_examples=examples(30), deadline=None)
@given(case=generated_cases())
def test_generated_placements(repo: RepoDirs, case):
    """For random mixes of ticket placements, `find` and `tasks` agree with the expected copy
    or error, so tickets interact safely.
    """
    assert generated_mismatches(repo.tmp, case) == []


def test_generated_mutant_swapped_contains(repo: RepoDirs):
    """The generated placements catch a `ticket_source` with ancestry checks reversed,
    so the property test has the power to find that bug.
    """
    real = store.ticket_source

    def mutant(*args, planning):
        args = list(args)
        contains = args[7]
        args[7] = lambda a, b: contains(b, a)
        return real(*args, planning=planning)

    with patch("chitty.store.ticket_source", mutant):
        find(
            generated_cases(),
            lambda case: bool(generated_mismatches(repo.tmp, case)),
            settings=settings(max_examples=100, deadline=None, database=None),
        )


def test_own_worktree_placements(repo: RepoDirs):
    """Inside a ticket's own worktree, reads pick its branch or uncommitted copy and report
    conflicts for each placement.
    """
    assert own_worktree_mismatches(repo.tmp) == []


def test_own_worktree_mutant_main_branch(repo: RepoDirs):
    """The own-worktree check catches a `ticket_source` that treats the current branch
    as `main`.
    """
    real = store.ticket_source

    def mutant(*args, planning):
        args = list(args)
        args[2] = "main"
        return real(*args, planning=planning)

    with patch("chitty.store.ticket_source", mutant):
        assert own_worktree_mismatches(repo.tmp)


def test_main_checkout_placements(repo: RepoDirs):
    """From the main checkout, `find` and `tasks` pick the right copy, or report the right
    error, for every placement.
    """
    assert placement_mismatches(repo.tmp) == []


def test_mutant_swapped_contains(repo: RepoDirs):
    """The placement check catches a `ticket_source` with ancestry checks reversed."""
    real = store.ticket_source

    def mutant(*args, planning):
        args = list(args)
        contains = args[7]
        args[7] = lambda a, b: contains(b, a)
        return real(*args, planning=planning)

    with patch("chitty.store.ticket_source", mutant):
        assert placement_mismatches(repo.tmp)


def test_mutant_no_main_tip(repo: RepoDirs):
    """The placement check catches a `ticket_source` that ignores the main tip."""
    real = store.ticket_source

    def mutant(*args, planning):
        args = list(args)
        args[4] = None
        return real(*args, planning=planning)

    with patch("chitty.store.ticket_source", mutant):
        assert placement_mismatches(repo.tmp)


def test_linked_worktree_placements(repo: RepoDirs, subtests: pytest.Subtests):
    """From each kind of linked worktree, `find` and `tasks` agree on the right copy,
    missing ticket or conflict for every placement.
    """
    for kind in (3, 4, 5):
        for placement in PLACEMENTS:
            for edit in ("none", "linked", "main"):
                if edit == "main" and placement != "a":
                    continue
                with subtests.test(kind=kind, placement=placement, edit=edit):
                    root = make_repo(repo.tmp)
                    expected = place(root, placement, 5)
                    linked = checkout(root, kind, 5)
                    if placement == "i":
                        expected = Expected(None)
                    if edit == "linked":
                        if not (linked / "chitty/tasks/TASK-5--example.md").exists():
                            continue
                        edit_uncommitted(linked, 5)
                    elif edit == "main":
                        edit_uncommitted(root, 5)
                    if kind == 4 and placement not in ("f", "i"):
                        title = (
                            "uncommitted"
                            if edit == "linked"
                            else {
                                "j": "main-2",
                                "k": "main-2",
                                "l": "branch",
                                "m": "main-2",
                            }.get(placement, "main")
                        )
                        expected = Expected(title)
                    linked_repo = Repo.open(linked)
                    task_id = TaskId("TASK", 5)
                    if expected.errors:
                        with pytest.raises(ChittyError) as caught:
                            linked_repo.find(task_id)
                        for text in expected.errors:
                            assert text in str(caught.value)
                        listed = [
                            t
                            for t in linked_repo.tasks(linked_repo.context("tasks"), "all")
                            if t.id == task_id
                        ]
                        assert len(listed) == 1
                        for text in expected.errors:
                            assert text in (listed[0].conflict or "")
                    elif expected.title is None:
                        with pytest.raises(ChittyError, match="no task"):
                            linked_repo.find(task_id)
                        assert [
                            t
                            for t in linked_repo.tasks(linked_repo.context("tasks"), "all")
                            if t.id == task_id
                        ] == []
                    else:
                        found = linked_repo.find(task_id)
                        listed = [
                            t
                            for t in linked_repo.tasks(linked_repo.context("tasks"), "all")
                            if t.id == task_id
                        ]
                        assert (found.task.frontmatter.title, found.archived) == (
                            expected.title,
                            expected.archived,
                        )
                        assert [(t.task.frontmatter.title, t.archived) for t in listed] == [
                            (expected.title, expected.archived)
                        ]
