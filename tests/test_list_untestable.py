from chitty.cli import _columns
from tests.conftest import CliRepo


def test_untestable_owner_shows_owned_marker(cli: CliRepo):
    """An `untestable` owner shows the usual owned marker, not the `untestable` label glyph, in the
    same column as other owners, so lists stay aligned.
    """
    cli.run("add", "-s", "todo", "Untestable ticket", "-d", "description", "--owner", "untestable")
    cli.run("add", "-s", "todo", "Alice ticket", "-d", "description", "--owner", "alice")

    lines = cli.run("list").stdout.splitlines()

    assert "🔒" in lines[0]
    assert "🙋" not in lines[0]
    assert "🔒" in lines[1]
    assert _columns(lines[0][: lines[0].index("Untestable ticket")]) == _columns(
        lines[1][: lines[1].index("Alice ticket")]
    )
