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
    result = hints.run("update", "TASK-1", exit_code=2)
    assert "use `chitty edit`" in result.output


def test_edit_accepts_short_title_option(hints: CliHintsRepo):
    hints.run("edit", "TASK-1", "-t", "Renamed")
    assert "title: Renamed" in hints.run("show", "TASK-1").output


def test_note_accepts_note_file(hints: CliHintsRepo):
    (hints.root / "note.md").write_text("From a file.\n")
    hints.run("note", "TASK-1", "--note-file", "note.md")
    assert "From a file." in hints.run("show", "TASK-1").output


def test_missing_transition_note_says_to_combine(hints: CliHintsRepo):
    hints.run("note", "TASK-1", "An earlier note.")
    result = hints.run("edit", "TASK-1", "-s", "blocked", exit_code=1)
    assert "in the same `chitty edit` command" in result.output


def test_retry_line_mentions_blocking():
    assert "`blocked`" in ERROR_RETRY
