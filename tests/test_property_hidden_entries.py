import os
import string
import subprocess
import tempfile
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from tests import examples
from tests.conftest import CliRepo
from tests.support import ticket_file


def git_refuses(name: str) -> bool:
    """Whether `git add` refuses a path component named `name`.

    Git's `core.protectNTFS` and `core.protectHFS` treat `.GIT`, `.Git` and
    `.git.` as `.git`, so `git add` fails with `invalid path`.
    """
    return name.rstrip(".").lower() == ".git"


# Names a hidden-entry strategy can draw, some of which git refuses.
GIT_NAME_CASES = [".GIT", ".Git", ".git.", ".gIt..", ".gitx", ".git~1", ".github"]


def test_git_refuses_matches_git(cli: CliRepo, subtests: pytest.Subtests):
    """The `git_refuses` helper agrees with real git about which names it refuses, so the
    hidden-entry strategy draws only names git can add.
    """
    for name in GIT_NAME_CASES:
        with subtests.test(name=name), tempfile.TemporaryDirectory() as temp:
            subprocess.run(["git", "init", "-q", temp], check=True)
            (Path(temp) / name).mkdir()
            (Path(temp) / name / "file").write_text("x")
            added = subprocess.run(
                ["git", "add", f"{name}/file"], check=False, cwd=temp, capture_output=True
            )
            assert (added.returncode != 0) == git_refuses(name)


def test_non_hidden_file_remains_an_error(cli: CliRepo):
    """A non-Markdown file in a ticket directory is still an error in `list` and `check`, so only
    hidden entries are ignored.
    """
    cli.run("add", "-s", "todo", "One", "-d", "x")
    (cli.root / "chitty/tasks/notes.txt").write_text("x")
    assert "must end with .md" in cli.run("list", exit_code=1).output
    assert "must end with .md" in cli.run("check", exit_code=1).output


@settings(max_examples=examples(25), deadline=None)
@given(
    entries=st.lists(
        st.tuples(
            st.one_of(
                st.sampled_from([".gitkeep", ".DS_Store"]),
                st.text(
                    alphabet=string.ascii_letters + string.digits + "-_.",
                    min_size=1,
                    max_size=200,
                )
                .map(lambda x: "." + x)
                .filter(lambda x: x != ".." and not git_refuses(x)),
            ),
            st.sampled_from(["tasks", "human", "tasks/archive", "human/archive"]),
            st.booleans(),
            st.booleans(),
        ),
        min_size=1,
        max_size=4,
        unique_by=lambda entry: (entry[0], entry[1]),
    ),
    contexts=st.lists(st.sampled_from(["tasks", "human"]), min_size=1, max_size=3),
    archive=st.booleans(),
)
def test_hidden_entries(cli: CliRepo, entries, contexts, archive):
    """Hidden files and directories such as `.gitkeep` in ticket directories, committed or not,
    change no command's output or numbering.
    """
    with tempfile.TemporaryDirectory() as temp:
        old = Path.cwd()
        os.chdir(temp)
        try:
            Path("chitty.toml").write_text((cli.root / "chitty.toml").read_text())
            subprocess.run(["git", "init", "-q"], check=True)
            subprocess.run(["git", "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "config", "user.name", "Test"], check=True)
            counts = {"tasks": 0, "human": 0}
            tickets = []
            for context in contexts:
                counts[context] += 1
                ticket = f"{'TASK' if context == 'tasks' else 'HUMAN'}-{counts[context]}"
                ticket_file(Path.cwd(), context, ticket, "x", title="One")
                tickets.append(ticket)
                if context == "human" and archive:
                    cli.run("archive", ticket)
            subprocess.run(["git", "add", "."], check=True)
            subprocess.run(["git", "commit", "-qm", "initial"], check=True)
            before = cli.run("list", "--all", "--json").stdout
            shows = {ticket: cli.run("show", ticket).stdout for ticket in tickets}
            for name, location, directory, committed in entries:
                path = Path("chitty") / location / name
                path.parent.mkdir(parents=True, exist_ok=True)
                if directory:
                    path.mkdir()
                    (path / "file").write_text("x")
                else:
                    path.touch()
                if committed:
                    subprocess.run(["git", "add", "-f", str(path)], check=True)
                    subprocess.run(["git", "commit", "-qm", "hidden"], check=True)
            assert cli.run("list", "--all", "--json").stdout == before
            for ticket, show in shows.items():
                assert cli.run("show", ticket).stdout == show
            cli.run("check")
            result = cli.run("add", "-s", "todo", "Two", "-d", "x")
            assert f"TASK-{counts['tasks'] + 1}" in result.stdout
        finally:
            os.chdir(old)
