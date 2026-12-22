import shutil
from unittest.mock import patch

from hypothesis import given
from hypothesis import strategies as st

from chitty import selection
from chitty.config import load_repo_config
from chitty.model import STATUS_GLYPHS, STATUSES, format_label
from tests.conftest import CliRepo


@given(
    st.lists(
        st.tuples(
            st.sampled_from(STATUSES),
            st.one_of(st.none(), st.sampled_from(["high", "medium", "low"])),
            st.lists(st.sampled_from(["bug", "cli", "epic:example"]), unique=True),
            st.text(alphabet=st.sampled_from(list("abcXYZ  | é漢")), min_size=1, max_size=150).map(
                lambda s: "Title " + s.rstrip()
            ),
        ),
        min_size=1,
        max_size=4,
    )
)
def test_plain_list_keeps_every_ticket_and_field(cli: CliRepo, cases):
    """Piped `chitty list` shows every ticket under its status heading, with priority and labels as
    words and no glyphs, so scripts can parse it.
    """
    shutil.rmtree(cli.root / "chitty", ignore_errors=True)
    for status, priority, labels, title in cases:
        args = [
            "add",
            title,
            "-s",
            "todo" if status in {"done", "dropped"} else status,
            "-d",
            "Description.",
        ]
        if priority:
            args += ["-p", priority]
        for label in labels:
            args += ["-l", label]
        result = cli.run(*args)
        if status in {"done", "dropped"}:
            path = cli.root / result.stdout.split()[2]
            path.write_text(path.read_text().replace("status: todo", f"status: {status}"))
    expected = cli.json("list", "--all")
    with patch("chitty.cli._terminal_columns", return_value=None):
        lines = cli.run("list", "--all").stdout.splitlines()
    glyphs = set(STATUS_GLYPHS.values()) | set(load_repo_config(cli.root).priority_glyphs.values())
    glyphs |= {value for name, value in vars(selection).items() if name.endswith("_GLYPH")}
    glyphs.discard("")
    current = None
    found = []
    for line in lines:
        if line.startswith("## "):
            current = line[3:].split(" (")[0]
            assert line == f"## {current} ({sum(t['status'] == current for t in expected)})"
            for glyph in glyphs:
                assert glyph not in line
            continue
        task = expected[len(found)]
        prefix = f"{task['id']} {task['title']}"
        assert line.startswith(prefix), (line, prefix)
        assert current == task["status"]
        fields = []
        if task["priority"]:
            fields.append(f"priority: {task['priority']}")
        if task["labels"]:
            fields.append(f"labels: {' '.join(sorted(map(format_label, task['labels'])))}")
        suffix = line[len(prefix) :]
        assert suffix == "".join(f" | {field}" for field in fields)
        for glyph in glyphs:
            assert glyph not in suffix
        found.append(task["id"])
    assert found == [task["id"] for task in expected]


def test_plain_list_shows_markers_as_words(cli: CliRepo):
    """Piped `chitty list` writes dependency markers as words such as `blocking` and `waits on`, so
    their meaning survives without emoji.
    """
    cli.run("add", "-s", "todo", "Blocker", "-d", "x")
    cli.run("add", "-s", "todo", "Dependent", "-d", "x", "--depends-on", "TASK-1")
    with patch("chitty.cli._terminal_columns", return_value=None):
        output = cli.run("list").stdout
    assert "TASK-1 Blocker | blocking" in output
    assert "TASK-2 Dependent | waits on TASK-1" in output
