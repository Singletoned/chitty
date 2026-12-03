from datetime import date

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.import_backlog import ConvertedTask, renumber
from chitty.model import new_task, parse


@given(
    st.integers(min_value=1, max_value=10000),
    st.integers(min_value=1, max_value=10000),
    st.sampled_from(["high", "low", "abc"]),
    st.sampled_from([".", "-"]),
)
def test_custom_ids_get_unique_flat_numbers_and_rewrite_references(n, m, word, separator):
    """Custom Backlog.md IDs get fresh numbers above the rest, and references to them
    are rewritten, so no two imported tickets clash and links still resolve.
    """
    custom = f"TASK-{word}{separator}{m}"
    ids = [f"TASK-{n}", f"TASK-{n}.{m}", custom]
    tasks = [
        ConvertedTask(
            id_,
            new_task("Task", date(2026, 1, 1), f"See {custom}. TASK-based", [], {}),
            (),
            (custom,) if id_ != custom else (),
        )
        for id_ in ids
    ]
    result = renumber(tasks, "WORK")
    assert len({item.new_id for item in result}) == 3
    assert result[0].new_id == f"WORK-{n}"
    assert int(result[2].new_id.split("-")[1]) > n
    assert result[2].task.frontmatter.labels == []
    assert result[0].task.frontmatter.depends_on == [result[2].new_id]
    assert f"See {result[2].new_id}. TASK-based" in (result[0].task.section("Description") or "")
    for item in result:
        assert f"Backlog.md ID: {item.old_id}" in (item.task.section("Notes") or "")
        parse(item.task.render())


def test_custom_id_boundaries_and_errors():
    """Renumbering rewrites only whole known IDs, reports unknown dependencies and
    rejects malformed IDs, so a near-match is never rewritten by mistake.
    """

    def item(id_, text="Description", dependencies=()):
        return ConvertedTask(
            id_, new_task("Task", date(2026, 1, 1), text, [], {}), (), dependencies
        )

    result = renumber(
        [
            item("TASK-1", "TASK-1.foo. TASK-high.10.", ("TASK-999", "TASK-unknown.1")),
            item("TASK-1.foo"),
            item("TASK-high.1"),
            item("TASK-high.10"),
        ],
        "WORK",
    )
    assert result[0].task.section("Description") == f"{result[1].new_id}. {result[3].new_id}."
    assert result[0].task.frontmatter.depends_on == []
    assert len(result[0].reports) == 2
    for invalid in ("TASK-", "TASK-a..b", "TASK-a_1"):
        with pytest.raises(ValueError):
            renumber([item(invalid)], "WORK")


def test_subtask_keeps_labels_and_gains_epic():
    """A subtask keeps its labels and gains an `epic:` label for its parent,
    so the hierarchy survives the move to flat IDs.
    """
    child = ConvertedTask(
        "TASK-7.3",
        new_task("Child", date(2026, 1, 1), "Description", [], {"labels": ["existing"]}),
        (),
    )
    result = renumber([child], "WORK")
    assert result[0].task.frontmatter.labels == ["existing", "epic:WORK-7"]


def test_subtasks_become_flat_ids_and_rewrite_known_references():
    """Subtask IDs like `TASK-7.3` become flat IDs, with references and dependencies
    rewritten and unknown IDs reported, so links survive the import.
    """
    parent = ConvertedTask(
        "TASK-7", new_task("Parent", date(2026, 1, 1), "See TASK-7.3.", [], {}), ()
    )
    child = ConvertedTask(
        "TASK-7.3",
        new_task("Child", date(2026, 1, 1), "Depends on TASK-99.", [], {"depends_on": ["TASK-7"]}),
        (),
    )
    result = renumber([parent, child], "WORK")

    assert [task.new_id for task in result] == ["WORK-7", "WORK-8"]
    assert result[1].task.frontmatter.labels == ["epic:WORK-7"]
    assert result[1].task.frontmatter.depends_on == ["WORK-7"]
    assert "WORK-8" in (result[0].task.section("Description") or "")
    assert "Backlog.md ID: TASK-7.3" in (result[1].task.section("Notes") or "")
    assert result[1].reports[-1] == "TASK-7.3: reference to unknown ID TASK-99"
    for task in result:
        parse(task.task.render())
