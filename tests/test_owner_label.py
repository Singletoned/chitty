import json

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from tests import examples
from tests.conftest import CliRepo
from tests.support import SourceCopy, ticket_file


@settings(
    max_examples=examples(50),
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@given(st.text(min_size=1).filter(lambda value: not any(c in value for c in "\r\n\0")))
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


def test_legacy_owner_key_migrated(cli: CliRepo):
    path = ticket_file(cli.root, "tasks", "TASK-1")
    path.write_text(path.read_text().replace("status: todo\n", "status: todo\nowner: human\n"))
    assert "TASK-1" in cli.run("check", exit_code=1).output
    cli.run("fix")
    assert "\nowner:" not in path.read_text()
    data = json.loads(cli.run("show", "TASK-1", "--json").stdout)
    assert data["owner"] == "human"
    assert "owner:human" in data["labels"]


def test_legacy_owner_on_another_branch(cli: CliRepo, source: SourceCopy):
    source.setup_base()
    source.git("checkout", "-b", "task-1")
    path = source.file(1, "branch")
    path.write_text(path.read_text().replace("status: todo\n", "status: todo\nowner: human\n"))
    source.commit()
    source.git("checkout", "main")
    assert cli.json("show", "TASK-1")["owner"] == "human"
