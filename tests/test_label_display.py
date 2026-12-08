from datetime import date
from pathlib import Path
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

from chitty import model
from chitty.cli import _format
from chitty.ids import TaskId
from chitty.store import StoredTask
from tests.conftest import CliRepo


@st.composite
def stored_labels(draw):
    text = st.text(
        alphabet=st.characters(blacklist_characters="\n", blacklist_categories=("Cs",)), min_size=1
    )
    label = text.filter(lambda value: value.strip() and not value.startswith(("#", "@", "owner:")))
    labels = draw(st.lists(label, unique=True, max_size=8))
    owner = text.filter(
        lambda value: (
            value.strip()
            and not value.startswith(("#", "@"))
            and not any(c in value for c in "\r\n\0")
        )
    )
    if draw(st.booleans()):
        labels.append("owner:" + draw(owner))
    return labels


@given(stored_labels())
def test_format_label_round_trip(labels):
    task = model.new_task("Example", date(2026, 1, 1), "Description", [], {"labels": labels})
    for label in task.frontmatter.labels:
        assert model.parse_label(model.format_label(label)) == label
    stored = StoredTask(TaskId("TASK", 1), "tasks", Path("task.md"), False, task)
    output = _format(stored, full_history=False)
    if labels:
        assert "labels: " + " ".join(sorted(map(model.format_label, labels))) + "\n" in output
    else:
        assert "\nlabels:" not in output


def test_label_display(cli: CliRepo):
    labels = ("x", "a:b", "epic:y", "guide", "owner:human")
    cli.run(
        "add", "Example", "-d", "Description", *(arg for label in labels for arg in ("-l", label))
    )
    expected = "labels: #guide #x @human a:b epic:y"
    assert expected in cli.run("show", "TASK-1").output
    with patch("chitty.cli._terminal_columns", return_value=None):
        assert expected in cli.run("list").output
    with patch("chitty.cli._terminal_columns", return_value=120):
        output = cli.run("list").output
    assert "📖" in output
    assert "#x a:b" in output
    assert "[" not in output
    assert "@human" not in output
