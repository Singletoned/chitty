from datetime import date
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st
from mcp.server.mcpserver.exceptions import ToolError

from chitty import model
from chitty.errors import ChittyError
from tests.conftest import CliRepo
from tests.support import call, ticket_file


@st.composite
def label_inputs(draw):
    names = st.text(alphabet=st.characters(blacklist_categories=("Cc", "Cs")), min_size=1).filter(
        lambda text: text.strip() and not text.startswith(("+", "#", "@"))
    )
    keywords = names.filter(
        lambda text: not text.startswith("owner:") and stored_label_refusal(text) is None
    )
    owner = draw(names.filter(lambda text: stored_label_refusal("owner:" + text) is None))
    keyword_inputs = st.tuples(keywords, st.booleans()).map(
        lambda pair: ("#" if pair[1] else "") + pair[0]
    )
    inputs = draw(
        st.lists(st.one_of(keyword_inputs, st.sampled_from(["@" + owner, "owner:" + owner])))
    )
    if inputs:
        aliases = [
            ("owner:" + value[1:] if value.startswith("@") else "@" + value[6:])
            if value.startswith(("@", "owner:"))
            else (value[1:] if value.startswith("#") else "#" + value)
            for value in inputs
        ]
        inputs += draw(st.lists(st.sampled_from(inputs + aliases)))
        inputs = draw(st.permutations(inputs)).copy()
    return inputs


def stored_label_refusal(stored):
    """Say why the label rules refuse a stored label, or None if they accept it."""
    if stored.startswith("owner:"):
        name = stored[6:]
        return "owner name" if name.startswith("-") or name[:1].isspace() else None
    if stored.startswith("-") or any(char.isspace() for char in stored):
        return "keyword"
    return None


LABEL_TEXT = st.one_of(
    st.text(),
    st.builds(
        lambda prefix, body, suffix: prefix + body + suffix,
        st.sampled_from(["", " ", "-", "--", "\t", "owner:", "owner: ", "owner:-"]),
        st.text(),
        st.sampled_from(["", " ", " -s planning", "\n"]),
    ),
)


@given(LABEL_TEXT, label_inputs())
def test_parse_label(name, inputs):
    for prefix in ("+", "#", "@", ""):
        text = prefix + name
        if prefix and (not name or name.startswith(("+", "#", "@"))):
            with pytest.raises(ChittyError) as error:
                model.parse_label(text)
            assert repr(text) in str(error.value)
            continue
        if prefix == "" and name.startswith(("+", "#", "@")):
            continue
        stored = "owner:" + name if prefix == "@" else name
        if stored_label_refusal(stored):
            with pytest.raises(ChittyError) as error:
                model.parse_label(text)
            assert repr(text) in str(error.value)
        else:
            parsed = model.parse_label(text)
            assert parsed == stored
            assert model.parse_label(parsed) == parsed
    expected = list(dict.fromkeys(model.parse_label(value) for value in inputs))
    task = model.new_task("Example", date(2026, 1, 1), "Description", [], {"labels": inputs})
    assert task.frontmatter.labels == expected


@pytest.mark.parametrize("label", ["+", "++x", "+@x", "#+x", "@+x"])
def test_invalid_prefixes(label):
    with pytest.raises(ChittyError):
        model.parse_label(label)


def test_plus_label_cli(cli: CliRepo):
    cli.run("add", "-s", "todo", "Labelled", "-d", "Description", "-l", "+x")
    cli.run("add", "-s", "todo", "Other", "-d", "Description")
    assert cli.json("show", "TASK-1")["labels"] == ["x"]
    line = next(line for line in cli.run("list").output.splitlines() if "TASK-1" in line)
    assert line.endswith(" +x")
    output = cli.run("list", "-l", "+x").output
    assert "TASK-1" in output
    assert "TASK-2" not in output


def test_label_short_forms(cli: CliRepo):
    cli.run("add", "-s", "todo", "CLI", "-d", "Description", "-l", "#x", "-l", "@human")
    other = call(
        "add", status="todo", title="MCP", description="Description", label=["#x", "@human"]
    )["id"]
    for ident in ("TASK-1", other):
        assert cli.json("show", ident)["labels"] == ["x", "owner:human"]
        for label in ("#x", "@human"):
            assert ident in cli.run("list", "-l", label).output
        assert ident in [item["id"] for item in call("list", label=["#x"])]
    cli.run("edit", "TASK-1", "--add-label", "#z", "--rm-label", "#x")
    assert cli.json("show", "TASK-1")["labels"] == ["owner:human", "z"]
    machine = cli.config_home / "chitty" / "config.toml"
    machine.parent.mkdir(parents=True, exist_ok=True)
    machine.write_text('[agent_commands]\nagy = "fake"\n')
    config = cli.root / "chitty.toml"
    config.write_text(config.read_text() + '\n[label_owners.z]\nwork = "agy"\n')
    cli.run("add", "Backlog", "-d", "Description", "-s", "backlog")
    cli.run("edit", "TASK-3", "-s", "todo", "--add-label", "#z")
    assert cli.json("show", "TASK-3")["owner"] == "agy"


def test_label_short_form_refusals(cli: CliRepo):
    assert "#" in cli.run("list", "-l", "#", exit_code=1).output
    assert "#" in cli.run("list", "--queue", "-l", "#", exit_code=1).output
    with pytest.raises(ToolError, match="#"):
        call("list", label=["#"])
    cli.run(
        "add", "-s", "todo", "Bad", "-d", "Description", "-l", "@a", "--owner", "b", exit_code=1
    )
    path = ticket_file(cli.root, "tasks", "TASK-1")
    assert "#@x" in cli.run("edit", "TASK-1", "--add-label", "#@x", exit_code=1).output
    original = path.read_text()
    for label in ("#x", "@x", "", "owner:#x", "owner:@x"):
        path.write_text(original.replace("status: todo\n", f"status: todo\nlabels: ['{label}']\n"))
        assert "TASK-1" in cli.run("check", exit_code=1).output


def test_refuses_option_like_labels_cli(cli: CliRepo):
    bad = " epic:x -s planning -p medium"
    assert (
        repr(bad)
        in cli.run("add", "-s", "todo", "Bad", "-d", "Description", "-l", bad, exit_code=1).output
    )
    assert not list((cli.root / "chitty").rglob("TASK-*.md"))
    cli.run("add", "-s", "todo", "Good", "-d", "Description")
    path = Path(cli.json("show", "TASK-1")["path"])
    before = path.read_bytes()
    assert "'a b'" in cli.run("edit", "TASK-1", "--add-label", "a b", exit_code=1).output
    assert path.read_bytes() == before


def test_owner_label_with_inner_space_cli(cli: CliRepo):
    cli.run("add", "-s", "todo", "Owned", "-d", "Description", "-l", "@Ed Singleton")
    assert cli.json("show", "TASK-1")["labels"] == ["owner:Ed Singleton"]
