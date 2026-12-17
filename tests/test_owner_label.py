import json
import re

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from chitty.config import CHITTY_VERSION, LAST_SHARED_PLANNING_VERSION
from chitty.errors import ChittyError
from chitty.model import TaskError, parse
from chitty.store import owner_to_label
from tests import examples
from tests.conftest import CliRepo
from tests.support import SourceCopy, commit_all, init_git, ticket_file


@settings(
    max_examples=examples(50),
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    st.text(min_size=1).filter(
        lambda value: not value.startswith(("#", "@")) and not any(c in value for c in "\r\n\0")
    )
)
def test_owner_round_trip(cli: CliRepo, owner: str):
    path = ticket_file(cli.root, "tasks", "TASK-1")
    cli.run("edit", "TASK-1", "--add-label", "x", "--owner", owner)
    data = cli.json("show", "TASK-1")
    assert data["owner"] == owner
    assert data["labels"] == ["x", f"owner:{owner}"]
    assert "\nowner:" not in path.read_text()
    cli.run("edit", "TASK-1", "--owner", "")
    assert not any(label.startswith("owner:") for label in cli.json("show", "TASK-1")["labels"])


def test_owner_label_refusals(cli: CliRepo):
    path = ticket_file(cli.root, "tasks", "TASK-1", owner="a")
    result = cli.run("edit", "TASK-1", "--add-label", "owner:b", exit_code=1)
    assert "TASK-1" in result.output
    result = cli.run("edit", "TASK-1", "--owner", "bad\rvalue", exit_code=1)
    assert "TASK-1" in result.output
    path.write_text(path.read_text().replace("- owner:a", "- owner:a\n- owner:b"))
    result = cli.run("check", exit_code=1)
    assert "TASK-1" in result.output


@given(
    owner=st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789 -:_", min_size=1).filter(
        lambda value: bool(value.strip())
    ),
    labels=st.lists(
        st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1, max_size=12),
        max_size=4,
        unique=True,
    ),
    layout=st.sampled_from(["absent", "block", "flow"]),
    position=st.integers(min_value=0, max_value=4),
    at_prefix=st.booleans(),
)
def test_owner_to_label_adds_no_blank_lines(
    owner: str, labels: list[str], layout: str, position: int, at_prefix: bool
):
    if layout == "absent":
        labels = []
    elif layout == "block" and not labels:
        labels = ["existing"]
    fields = ["title: example", "status: todo", "created: 2026-01-01"]
    if layout == "block":
        fields.append("labels:\n" + "\n".join(f"  - {json.dumps(label)}" for label in labels))
    elif layout == "flow":
        fields.append(f"labels: {json.dumps(labels)}")
    legacy_owner = f"@{owner}" if at_prefix else owner
    fields.insert(position % (len(fields) + 1), f"owner: {json.dumps(legacy_owner)}")
    text = "---\n" + "\n".join(fields) + "\n---\n\n## Description\n\nFixture.\n"

    migrated = owner_to_label(text)
    frontmatter = migrated.split("---\n", 2)[1]
    assert all(line.strip() for line in frontmatter.splitlines())
    assert not any(line.startswith("owner:") for line in frontmatter.splitlines())
    assert parse(migrated).frontmatter.labels == [*labels, f"owner:{owner}"]


@given(
    owner=st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789 -:_", min_size=1).filter(
        lambda value: bool(value.strip())
    ),
    labels=st.lists(
        st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1, max_size=12),
        max_size=4,
        unique=True,
    ),
    layout=st.sampled_from(["block", "flow"]),
    position=st.integers(min_value=0, max_value=4),
    at_prefix=st.booleans(),
)
def test_owner_to_label_drops_key_with_matching_label(
    owner: str, labels: list[str], layout: str, position: int, at_prefix: bool
):
    labels.insert(position % (len(labels) + 1), f"owner:{owner}")
    label_field = (
        "labels:\n" + "\n".join(f"  - {json.dumps(label)}" for label in labels)
        if layout == "block"
        else f"labels: {json.dumps(labels)}"
    )
    legacy_owner = f"@{owner}" if at_prefix else owner
    text = (
        "---\ntitle: example\nstatus: todo\ncreated: 2026-01-01\n"
        f"owner: {json.dumps(legacy_owner)}\n{label_field}\n---\n\n## Description\n\nFixture.\n"
    )
    migrated = owner_to_label(text)
    assert not any(line.startswith("owner:") for line in migrated.splitlines())
    assert parse(migrated).frontmatter.labels == labels


@pytest.mark.parametrize("owner", ["alice", "@alice"])
def test_owner_to_label_refuses_conflicting_label(owner: str):
    text = (
        "---\ntitle: example\nstatus: todo\ncreated: 2026-01-01\n"
        f'owner: {json.dumps(owner)}\nlabels: ["owner:bob"]\n---\n'
    )
    with pytest.raises(TaskError) as error:
        owner_to_label(text)
    assert "alice" in str(error.value)
    assert "bob" in str(error.value)


def test_legacy_owner_with_matching_label_fix(cli: CliRepo):
    path = ticket_file(cli.root, "tasks", "TASK-1")
    path.write_text(
        path.read_text().replace(
            "status: todo\n", "status: todo\nowner: human\nlabels: [owner:human]\n"
        )
    )
    cli.run("fix")
    cli.run("check")
    assert cli.json("show", "TASK-1")["labels"] == ["owner:human"]


def test_owner_to_label_refuses_bare_at():
    text = '---\ntitle: example\nstatus: todo\ncreated: 2026-01-01\nowner: "@"\n---\n'
    with pytest.raises(ChittyError):
        owner_to_label(text)


def test_legacy_at_owner_fix(cli: CliRepo):
    path = ticket_file(cli.root, "tasks", "TASK-1")
    path.write_text(path.read_text().replace("status: todo\n", 'status: todo\nowner: "@agent"\n'))
    cli.run("fix")
    assert "\nowner:" not in path.read_text()
    assert "owner:agent" in cli.json("show", "TASK-1")["labels"]


def test_legacy_owner_check_names_fix(cli: CliRepo):
    path = ticket_file(cli.root, "tasks", "TASK-1")
    path.write_text(path.read_text().replace("status: todo\n", "status: todo\nowner: human\n"))
    output = cli.run("check", exit_code=1).output
    assert any("TASK-1" in line and "chitty fix" in line for line in output.splitlines())


def test_legacy_owner_key_migrated(cli: CliRepo):
    path = ticket_file(cli.root, "tasks", "TASK-1")
    path.write_text(path.read_text().replace("status: todo\n", "status: todo\nowner: human\n"))
    assert "TASK-1" in cli.run("check", exit_code=1).output
    cli.run("fix")
    assert "\nowner:" not in path.read_text()
    data = json.loads(cli.run("show", "TASK-1", "--json").stdout)
    assert data["owner"] == "human"
    assert "owner:human" in data["labels"]


def test_legacy_owner_migration_preserves_frontmatter_comments(cli: CliRepo):
    path = ticket_file(cli.root, "tasks", "TASK-1")
    text = path.read_text().replace(
        "status: todo\n",
        "# important\nstatus: todo # status note\n"
        "labels:\n  - existing # label note\n# owner note\nowner: human # inline owner\n",
    )
    path.write_text(text)
    cli.run("fix")
    migrated = path.read_text()
    for comment in (
        "# important",
        "# status note",
        "# label note",
        "# owner note",
        "# inline owner",
    ):
        assert comment in migrated
    assert cli.json("show", "TASK-1")["labels"] == ["existing", "owner:human"]


@pytest.mark.parametrize("labels", ["labels: [existing,]", "labels:\n- existing", "labels: []"])
def test_legacy_owner_migration_label_layouts(cli: CliRepo, labels: str):
    path = ticket_file(cli.root, "tasks", "TASK-1")
    path.write_text(
        path.read_text().replace("status: todo\n", f"status: todo\n{labels}\nowner: human\n")
    )
    cli.run("fix")
    assert cli.json("show", "TASK-1")["owner"] == "human"


def test_legacy_at_owner_on_another_branch(cli: CliRepo, source: SourceCopy):
    source.setup_base()
    source.git("checkout", "-b", "task-1")
    path = source.file(1, "branch")
    path.write_text(path.read_text().replace("status: todo\n", 'status: todo\nowner: "@agent"\n'))
    source.commit()
    source.git("checkout", "main")
    cli.run("list", "--all")
    assert cli.json("show", "TASK-1")["owner"] == "agent"


def test_legacy_owner_on_another_branch(cli: CliRepo, source: SourceCopy):
    source.setup_base()
    source.git("checkout", "-b", "task-1")
    path = source.file(1, "branch")
    path.write_text(path.read_text().replace("status: todo\n", "status: todo\nowner: human\n"))
    source.commit()
    source.git("checkout", "main")
    assert cli.json("show", "TASK-1")["owner"] == "human"


@settings(
    max_examples=examples(30),
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(
    owner=st.text(alphabet="abcdefghijklmnopqrstuvwxyz0123456789", min_size=1, max_size=12),
    parent=st.integers(min_value=1, max_value=9999),
    labels=st.lists(
        st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1, max_size=8),
        unique=True,
        max_size=4,
    ),
    layout=st.sampled_from(["block", "flow"]),
    at_prefix=st.booleans(),
    has_owner=st.booleans(),
    has_epic=st.booleans(),
)
def test_legacy_owner_and_parent_read_together(
    cli: CliRepo,
    owner: str,
    parent: int,
    labels: list[str],
    layout: str,
    at_prefix: bool,
    has_owner: bool,
    has_epic: bool,
):
    owner_label, epic_label = f"owner:{owner}", f"epic:TASK-{parent}"
    existing = list(labels)
    if has_owner:
        existing.insert(0, owner_label)
    if has_epic:
        existing.insert(0, epic_label)
    field = (
        f"labels: {json.dumps(existing)}"
        if layout == "flow" or not existing
        else "labels:\n" + "\n".join(f"  - {json.dumps(label)}" for label in existing)
    )
    path = ticket_file(cli.root, "tasks", "TASK-1")
    legacy_owner = f"@{owner}" if at_prefix else owner
    text = path.read_text().replace(
        "status: todo\n",
        f'status: todo\nowner: "{legacy_owner}"\nparent: TASK-{parent}\n{field}\n',
    )
    path.write_text(text)
    expected = (
        existing + ([owner_label] if not has_owner else []) + ([epic_label] if not has_epic else [])
    )
    assert cli.json("show", "TASK-1")["labels"] == expected
    path.write_text(text.replace("status: todo\n", "status: todo\nunknown: value\n"))
    cli.run("show", "TASK-1", exit_code=1)


def test_legacy_owner_and_parent_on_another_branch(cli: CliRepo, source: SourceCopy):
    source.setup_base()
    source.git("checkout", "-b", "task-1")
    path = source.file(1, "branch")
    path.write_text(
        path.read_text().replace("status: todo\n", "status: todo\nowner: human\nparent: TASK-2\n")
    )
    source.commit()
    source.git("checkout", "main")
    cli.run("list", "--all")
    data = cli.json("show", "TASK-1")
    assert data["owner"] == "human"
    assert "epic:TASK-2" in data["labels"]


@pytest.mark.parametrize("version", [CHITTY_VERSION, LAST_SHARED_PLANNING_VERSION])
def test_legacy_owner_and_parent_init(cli: CliRepo, version: str):
    init_git(cli.root)
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            f'chitty_version = "{CHITTY_VERSION}"', f'chitty_version = "{version}"'
        )
    )
    path = ticket_file(cli.root, "tasks", "TASK-1")
    path.write_text(
        path.read_text().replace("status: todo\n", "status: todo\nowner: human\nparent: TASK-2\n")
    )
    commit_all(cli.root)
    cli.run("init")
    text = path.read_text()
    assert "\nowner:" not in text and "\nparent:" not in text
    assert parse(text).frontmatter.labels == ["owner:human", "epic:TASK-2"]
    cli.run("check")


@given(st.text(min_size=1).filter(lambda name: not name.startswith(("+", "#", "@"))))
def test_parse_owner_property(name: str):
    from chitty.model import parse_owner

    assert parse_owner("@" + name) == parse_owner(name) == name


@pytest.mark.parametrize("value", ["@", "@@x", "@#x", "@+x"])
def test_parse_owner_rejects_invalid(value: str):
    from chitty.model import parse_owner

    with pytest.raises(ChittyError, match=re.escape(value)):
        parse_owner(value)


@pytest.mark.parametrize(
    "entry",
    [
        "cli_add",
        "cli_edit",
        "cli_list",
        "cli_next",
        "cli_run",
        "mcp_add",
        "mcp_edit",
        "mcp_list",
        "mcp_next",
    ],
)
def test_owner_entry_points(cli: CliRepo, monkeypatch: pytest.MonkeyPatch, entry: str):
    from types import SimpleNamespace

    from click.testing import CliRunner

    from chitty import mcp
    from chitty.cli import cli as command
    from chitty.store import next_action

    config = cli.root / "chitty.toml"
    config.write_text(config.read_text() + '\n[agent_commands]\ncodex = "fake"\n')
    ticket_file(cli.root, "tasks", "TASK-1", owner="codex")

    def fake_run(repo, ticket, args, *, agent, modes, owner):
        action = next_action(repo, owner=owner)
        return SimpleNamespace(action=action, old_status="todo", new_status="doing")

    monkeypatch.setattr("chitty.cli.run_next", fake_run)

    def call(owner: str):
        if entry == "cli_add":
            result = CliRunner().invoke(
                command, ["add", "New", "-d", "Fixture", "--owner", owner, "--json"]
            )
            assert result.exit_code == 0, result.output
            return json.loads(result.stdout)["owner"]
        if entry == "mcp_add":
            return mcp.add("New", description="Fixture", owner=owner)["owner"]
        if entry == "cli_edit":
            result = CliRunner().invoke(command, ["edit", "TASK-1", "--owner", owner, "--json"])
            assert result.exit_code == 0, result.output
            return json.loads(result.stdout)["owner"]
        if entry == "mcp_edit":
            return mcp.edit("TASK-1", owner=owner)["owner"]
        if entry.startswith("cli_"):
            result = CliRunner().invoke(command, [entry[4:], "--owner", owner])
            return result.exit_code, result.output
        if entry == "mcp_list":
            return [item["id"] for item in mcp.list_(owner=owner)]
        return mcp.next_(owner=owner)

    plain = call("codex")
    assert call("@codex") == plain


def test_owner_edit_unset_and_invalid(cli: CliRepo):
    from chitty import mcp

    ticket_file(cli.root, "tasks", "TASK-1", owner="codex")
    cli.run("edit", "TASK-1", "--owner", "")
    assert cli.json("show", "TASK-1")["owner"] is None
    cli.run("edit", "TASK-1", "--owner", "@codex")
    assert cli.json("show", "TASK-1")["owner"] == "codex"
    mcp.edit("TASK-1", owner="")
    assert cli.json("show", "TASK-1")["owner"] is None
    assert "@" in cli.run("edit", "TASK-1", "--owner", "@", exit_code=1).output
