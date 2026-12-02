from chitty.cli import _columns
from tests.test_cli import CliTestCase


class TestListUntestable(CliTestCase):
    def test_untestable_owner_shows_owned_marker(self):
        self.run_cli("add", "Untestable ticket", "-d", "description", "--owner", "untestable")
        self.run_cli("add", "Alice ticket", "-d", "description", "--owner", "alice")

        lines = self.run_cli("list").stdout.splitlines()

        assert "👤" in lines[0]
        assert "🙋" not in lines[0]
        assert "👤" in lines[1]
        assert _columns(lines[0][: lines[0].index("Untestable ticket")]) == _columns(
            lines[1][: lines[1].index("Alice ticket")]
        )
