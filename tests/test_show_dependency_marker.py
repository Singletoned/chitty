from chitty import mcp
from tests.test_cli import CliTestCase


class TestShowDependencyMarker(CliTestCase):
    def setUp(self):
        super().setUp()
        config = self.root / "chitty.toml"
        config.write_text(
            config.read_text().replace("autocommit = false", "autocommit = false\nreview = false")
        )
        self.run_cli("add", "First", "-d", "x", "-s", "todo")
        self.run_cli("add", "Waiting", "-d", "x", "-s", "todo", "--depends-on", "1")

    def test_show_prints_waits_on_line(self):
        assert "dependencies: 🔗 waits on TASK-1" in self.run_cli("show", "2").stdout.splitlines()
        self.run_cli("edit", "1", "-s", "done")
        assert "dependencies:" not in self.run_cli("show", "2").stdout

    def test_show_json_and_mcp_include_dependency_marker(self):
        assert self.json("show", "2")["dependency_marker"] == "🔗 waits on TASK-1"
        assert mcp.show("TASK-2")["dependency_marker"] == "🔗 waits on TASK-1"

    def test_show_json_marker_null_without_dependencies(self):
        assert self.json("show", "1")["dependency_marker"] is None
        assert mcp.show("TASK-1")["dependency_marker"] is None

    def test_marker_is_independent_of_selection_status_and_owner(self):
        self.run_cli("edit", "2", "-s", "doing", "--owner", "someone")
        assert "dependencies: 🔗 waits on TASK-1" in self.run_cli("show", "2").stdout
        self.run_cli("edit", "2", "-s", "done")
        assert self.json("show", "2")["dependency_marker"] is None

    def test_broken_dependency_is_reported(self):
        path = next((self.root / "chitty" / "tasks").glob("TASK-1--*.md"))
        path.unlink()
        marker = self.json("show", "2")["dependency_marker"]
        assert "💔 TASK-2 depends on TASK-1:" in marker
        assert f"dependencies: {marker}" in self.run_cli("show", "2").stdout
        assert mcp.show("TASK-2")["dependency_marker"] == marker
