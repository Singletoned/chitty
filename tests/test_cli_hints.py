import pytest

from chitty.run import ERROR_RETRY
from tests.conftest import CliRepo


class CliHintsRepo(CliRepo):
    def set_up(self) -> None:
        self.run("add", "Ticket", "-d", "Description.")


@pytest.fixture
def hints(cli: CliRepo) -> CliHintsRepo:
    case = CliHintsRepo(cli.tmp, cli.root, cli.config_home)
    case.set_up()
    return case


def test_update_points_to_edit(hints: CliHintsRepo):
    """`chitty update` names `chitty edit`, so a user guessing the wrong command learns the right
    one.
    """
    result = hints.run("update", "TASK-1", exit_code=2)
    assert "use `chitty edit`" in result.output


def test_edit_accepts_short_title_option(hints: CliHintsRepo):
    """`chitty edit -t` sets the title, so the short option works like `--title`."""
    hints.run("edit", "TASK-1", "-t", "Renamed")
    assert "title: Renamed" in hints.run("show", "TASK-1").output


def test_note_accepts_note_file(hints: CliHintsRepo):
    """`chitty note --note-file` reads the note from a file, so notes with quotes or backticks need
    no shell escaping.
    """
    (hints.root / "note.md").write_text("From a file.\n")
    hints.run("note", "TASK-1", "--note-file", "note.md")
    assert "From a file." in hints.run("show", "TASK-1").output


def test_missing_transition_note_says_to_combine(hints: CliHintsRepo):
    """A status change that needs a note says to pass it in the same `chitty edit`, since an earlier
    separate note does not count.
    """
    hints.run("note", "TASK-1", "An earlier note.")
    result = hints.run("edit", "TASK-1", "-s", "blocked", exit_code=1)
    assert "in the same `chitty edit` command" in result.output


def test_retry_line_mentions_blocking():
    """The runner's retry advice mentions `blocked`, so an agent that cannot fix an error knows
    where to put the ticket.
    """
    assert "`blocked`" in ERROR_RETRY
