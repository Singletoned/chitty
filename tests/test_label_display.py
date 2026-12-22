from datetime import date
from pathlib import Path
from unittest.mock import patch

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from chitty import model
from chitty.cli import _format
from chitty.ids import TaskId
from chitty.store import StoredTask
from tests.conftest import CliRepo
from tests.support import ticket_file


@st.composite
def stored_labels(draw):
    text = st.text(
        alphabet=st.characters(blacklist_characters="\n", blacklist_categories=("Cs",)), min_size=1
    )
    label = text.filter(
        lambda value: (
            not value.startswith(("+", "#", "@", "owner:", "-"))
            and not any(c.isspace() for c in value)
        )
    )
    labels = draw(st.lists(label, unique=True, max_size=8))
    owner = text.filter(
        lambda value: (
            not value.startswith(("+", "#", "@", "-"))
            and not value[:1].isspace()
            and not any(c in value for c in "\r\n\0")
        )
    )
    if draw(st.booleans()):
        labels.append("owner:" + draw(owner))
    return labels


@given(stored_labels())
@example(["owner:a "])
def test_format_label_round_trip(labels):
    task = model.new_task("Example", date(2026, 1, 1), "Description", [], {"labels": labels})
    for label in task.frontmatter.labels:
        assert model.parse_label(model.format_label(label)) == label
        if ":" not in label:
            assert model.format_label(label) == "+" + label
    stored = StoredTask(TaskId("TASK", 1), "tasks", Path("task.md"), False, task)
    output = _format(stored, full_history=False)
    if labels:
        assert "labels: " + " ".join(sorted(map(model.format_label, labels))) + "\n" in output
    else:
        assert "\nlabels:" not in output


@pytest.mark.parametrize("label", ["+x", "owner:+x"])
def test_check_rejects_stored_prefix(cli: CliRepo, label):
    cli.run("add", "-s", "todo", "Example", "-d", "Description")
    path = ticket_file(cli.root, "tasks", "TASK-1")
    path.write_text(
        path.read_text().replace("status: todo\n", f"status: todo\nlabels: ['{label}']\n")
    )
    assert "TASK-1" in cli.run("check", exit_code=1).output


def test_label_display(cli: CliRepo):
    labels = ("x", "a:b", "epic:y", "guide", "owner:human")
    cli.run(
        "add",
        "-s",
        "todo",
        "Example",
        "-d",
        "Description",
        *(arg for label in labels for arg in ("-l", label)),
    )
    expected = "labels: +guide +x @human a:b epic:y"
    assert expected in cli.run("show", "TASK-1").output
    with patch("chitty.cli._terminal_columns", return_value=None):
        assert expected in cli.run("list").output
    with patch("chitty.cli._terminal_columns", return_value=120):
        output = cli.run("list").output
    assert "📖" in output
    assert "+x a:b" in output
    assert "[" not in output
    assert "@human" not in output
