import pytest

from chitty import mcp
from tests.conftest import CliRepo


@pytest.fixture
def show_dependency_marker_setup(cli: CliRepo):
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
    )
    cli.run("add", "First", "-d", "x", "-s", "todo")
    cli.run("add", "Waiting", "-d", "x", "-s", "todo", "--depends-on", "1")


@pytest.mark.usefixtures("show_dependency_marker_setup")
def test_show_prints_waits_on_line(cli: CliRepo):
    """`show` prints a `waits on` line until the dependency is done."""
    assert "dependencies: 🔗 waits on TASK-1" in cli.run("show", "2").stdout.splitlines()
    cli.run("edit", "1", "-s", "done")
    assert "dependencies:" not in cli.run("show", "2").stdout


@pytest.mark.usefixtures("show_dependency_marker_setup")
def test_show_json_and_mcp_include_dependency_marker(cli: CliRepo):
    """JSON `show` and MCP `show` include the same dependency marker."""
    assert cli.json("show", "2")["dependency_marker"] == "🔗 waits on TASK-1"
    assert mcp.show("TASK-2")["dependency_marker"] == "🔗 waits on TASK-1"


@pytest.mark.usefixtures("show_dependency_marker_setup")
def test_show_json_marker_null_without_dependencies(cli: CliRepo):
    """A ticket with no dependencies has a null marker, so callers need not handle a missing key."""
    assert cli.json("show", "1")["dependency_marker"] is None
    assert mcp.show("TASK-1")["dependency_marker"] is None


@pytest.mark.usefixtures("show_dependency_marker_setup")
def test_marker_is_independent_of_selection_status_and_owner(cli: CliRepo):
    """The marker shows whatever the ticket's status or owner, and goes once the ticket itself is
    done.
    """
    cli.run("edit", "2", "-s", "doing", "--owner", "someone")
    assert "dependencies: 🔗 waits on TASK-1" in cli.run("show", "2").stdout
    cli.run("edit", "2", "-s", "done")
    assert cli.json("show", "2")["dependency_marker"] is None


@pytest.mark.usefixtures("show_dependency_marker_setup")
def test_broken_dependency_is_reported(cli: CliRepo):
    """A dependency on a missing ticket shows as broken in text, JSON and MCP."""
    path = next((cli.root / "chitty" / "tasks").glob("TASK-1--*.md"))
    path.unlink()
    marker = cli.json("show", "2")["dependency_marker"]
    assert "💔 TASK-2 depends on TASK-1:" in marker
    assert f"dependencies: {marker}" in cli.run("show", "2").stdout
    assert mcp.show("TASK-2")["dependency_marker"] == marker
