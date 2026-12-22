import json
import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest import mock

import pytest
from click.testing import CliRunner
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.cli import cli, reads_stdin
from chitty.markdown import escape_literal_asterisks
from tests import examples
from tests.conftest import RepoDirs
from tests.support import CONFIG

TEXT = st.text(alphabet="ab1 \n`'\"$\\*é", min_size=1, max_size=60).filter(
    lambda text: any(c in text for c in "ab") and "```" not in text
)
AC_TEXT = (
    st.text(alphabet="ab1 `'\"$\\*é", min_size=1, max_size=60)
    .filter(lambda text: bool(text.strip()) and "```" not in text)
    .flatmap(lambda text: st.sampled_from([text, text + "\n"]))
)
FIELDS = ("description", "plan", "notes", "summary", "acceptance_criteria")


@dataclass
class TextRepo:
    tmp: Path
    root: Path

    def run_cli(self, *args, input=None) -> Any:
        result = CliRunner().invoke(cli, list(args), input=input, catch_exceptions=False)
        assert result.exit_code == 0, result.output
        return json.loads(result.stdout) if "--json" in args else result.stdout

    def compare_option(self, command, option, text):
        results = []
        for mode in ("inline", "file", "stdin", "bare-stdin"):
            with tempfile.TemporaryDirectory(dir=self.tmp) as directory:
                root = Path(directory)
                (root / "chitty.toml").write_text(CONFIG)
                file = root / "text.txt"
                file.write_text(text, encoding="utf-8")
                with mock.patch("pathlib.Path.cwd", return_value=root):
                    if command == "edit":
                        task_id = self.run_cli("add", "-s", "todo", "T", "-d", "x", "--json")["id"]
                        args = ["edit", task_id]
                    else:
                        args = ["add", "T"]
                        if option != "--description":
                            args += ["-d", "x"]
                    args += [option if mode in ("inline", "bare-stdin") else option + "-file"]
                    args += [text if mode == "inline" else str(file) if mode == "file" else "-"]
                    result = self.run_cli(
                        *args, "--json", input=text if mode in ("stdin", "bare-stdin") else None
                    )
                    task_id = result["id"]
                    shown = self.run_cli("show", task_id, "--json")
                    if option == "--note":
                        shown["notes"] = shown["notes"].split("\n\n", 1)[1]
                    results.append({field: shown[field] for field in FIELDS})
        assert results[0] == results[1]
        assert results[0] == results[2]
        assert results[2] == results[3]


@pytest.fixture
def text_repo(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> TextRepo:
    monkeypatch.setenv("CHITTY_ACTOR", "test-agent")
    return TextRepo(repo.tmp, repo.root)


@settings(max_examples=examples(25), deadline=None)
@given(text=TEXT)
def test_note_text_file_and_stdin(text_repo: TextRepo, text):
    """`chitty note` stores the same text whether it comes inline, from a file, from `--file -` or
    bare `-`, so agents can pick whichever input avoids shell quoting.
    """
    notes = []
    for mode in ("inline", "file", "stdin", "bare-stdin"):
        with tempfile.TemporaryDirectory(dir=text_repo.tmp) as directory:
            root = Path(directory)
            (root / "chitty.toml").write_text(CONFIG)
            file = root / "text.txt"
            file.write_text(text, encoding="utf-8")
            with mock.patch("pathlib.Path.cwd", return_value=root):
                task_id = text_repo.run_cli("add", "-s", "todo", "T", "-d", "x", "--json")["id"]
                args = (
                    [text]
                    if mode == "inline"
                    else ["-"]
                    if mode == "bare-stdin"
                    else ["--file", str(file) if mode == "file" else "-"]
                )
                text_repo.run_cli(
                    "note", task_id, *args, input=text if mode in ("stdin", "bare-stdin") else None
                )
                notes.append(
                    text_repo.run_cli("show", task_id, "--json")["notes"].split("\n\n", 1)[1]
                )
    assert notes[0] == notes[1]
    assert notes[0] == notes[2]
    assert notes[0] == notes[3]
    assert notes[0].split() == escape_literal_asterisks(text).split()


def test_suggest_stdin(text_repo: TextRepo):
    """`chitty suggest` stores the same description from `-d` and from stdin, so the inbox
    keeps non-ASCII text intact either way.
    """
    with mock.patch("pathlib.Path.cwd", return_value=text_repo.root):
        text_repo.run_cli("init")
        text_repo.run_cli("suggest", text_repo.root.name, "T", "-d", "a é")
        text_repo.run_cli(
            "suggest", text_repo.root.name, "T", "--description-file", "-", input="a é"
        )
        items = text_repo.run_cli("inbox", "--json")
        assert len(items) == 2
        assert items[0]["description"] == items[1]["description"]


@settings(max_examples=examples(25), deadline=None)
@given(text=TEXT)
def test_suggest_bare_stdin(text_repo: TextRepo, text):
    """`--description -` and `--description-file -` give the same suggestion, so bare `-`
    really reads stdin.
    """
    with tempfile.TemporaryDirectory(dir=text_repo.tmp) as directory:
        root = Path(directory)
        (root / "chitty.toml").write_text(CONFIG)
        with mock.patch("pathlib.Path.cwd", return_value=root):
            text_repo.run_cli("init")
            results = [
                CliRunner().invoke(cli, ["suggest", str(root), "T", option, "-"], input=text)
                for option in ("--description", "--description-file")
            ]
            assert results[0].exit_code == results[1].exit_code
            if results[0].exit_code:
                assert results[0].output == results[1].output
            else:
                items = text_repo.run_cli("inbox", "--json")
                assert items[0]["description"] == items[1]["description"]


def test_bare_stdin_conflicts(text_repo: TextRepo, subtests):
    """Two options reading stdin are refused, naming both file options, so one stream is never
    split silently between fields.
    """
    cases = (
        ("--plan", "-", "--note", "-"),
        ("--plan", "-", "--note-file", "-"),
        ("--note", "-", "--note", "-"),
    )
    for options in cases:
        with subtests.test(options=options):
            with mock.patch("pathlib.Path.cwd", return_value=text_repo.root):
                result = CliRunner().invoke(cli, ["edit", "TASK-1", *options], input="text")
            assert result.exit_code == 2, result.output
            assert "only one file option can read stdin:" in result.output
            assert "--note-file" in result.output
            if options[0] == "--plan":
                assert "--plan-file" in result.output
            else:
                assert result.output.count("--note-file") == 2


def test_bare_stdin_and_file_twin_are_mutually_exclusive(text_repo: TextRepo, subtests):
    """Giving `--description` and `--description-file` together is refused, so it is never
    unclear which text wins.
    """
    with mock.patch("pathlib.Path.cwd", return_value=text_repo.root):
        for command in (("add", "T"), ("edit", "TASK-1"), ("suggest", ".", "T")):
            with subtests.test(command=command):
                result = CliRunner().invoke(
                    cli, [*command, "--description", "-", "--description-file", "-"], input="x"
                )
                assert result.exit_code == 2, result.output
                assert "give --description or --description-file, not both" in result.output


@settings(max_examples=examples(15), deadline=None)
@given(text=st.text(alphabet=st.characters(exclude_categories=("Cs",)), max_size=100))
def test_arbitrary_stdin_matches_file_twin(text_repo: TextRepo, text):
    """Each text option given `-` behaves exactly like its `-file` twin for any text, so the
    short form is a true alias, failures included.
    """
    cases = (
        ("add", "--description"),
        ("add", "--note"),
        ("add", "--ac"),
        ("edit", "--ac"),
        ("edit", "--description"),
        ("edit", "--plan"),
        ("edit", "--note"),
        ("edit", "--set-notes"),
        ("edit", "--summary"),
        ("suggest", "--description"),
    )
    for command, option in cases:
        results = []
        for suffix in ("", "-file"):
            with tempfile.TemporaryDirectory(dir=text_repo.tmp) as directory:
                root = Path(directory)
                (root / "chitty.toml").write_text(CONFIG)
                with mock.patch("pathlib.Path.cwd", return_value=root):
                    if command == "edit":
                        task_id = text_repo.run_cli("add", "-s", "todo", "T", "-d", "x", "--json")[
                            "id"
                        ]
                        args = ["edit", task_id]
                    elif command == "add":
                        args = ["add", "T"]
                        if option != "--description":
                            args += ["-d", "x"]
                    else:
                        text_repo.run_cli("init")
                        args = ["suggest", str(root), "T"]
                    result = CliRunner().invoke(cli, [*args, option + suffix, "-"], input=text)
                    if result.exit_code == 0:
                        if command == "suggest":
                            value = text_repo.run_cli("inbox", "--json")[0]["description"]
                        else:
                            shown = text_repo.run_cli("show", "TASK-1", "--json")
                            value = {field: shown[field] for field in FIELDS}
                            if option == "--note" and value["notes"]:
                                value["notes"] = re.sub(
                                    r"^### \d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ ",
                                    "### TIMESTAMP ",
                                    value["notes"],
                                    count=1,
                                )
                    else:
                        value = result.output
                    results.append((result.exit_code, value))
        assert results[0] == results[1], (command, option, text)


def test_two_stdin_options(text_repo: TextRepo, subtests):
    """`--description-file -` with `--note-file -` is refused, naming both, so stdin is read by
    at most one option.
    """
    with mock.patch("pathlib.Path.cwd", return_value=text_repo.root):
        for args in (("add", "T"), ("edit", "TASK-1")):
            with subtests.test(args=args):
                result = CliRunner().invoke(
                    cli, [*args, "--description-file", "-", "--note-file", "-"], input="a"
                )
                assert result.exit_code == 2, result.output
                assert "--description-file" in result.output
                assert "--note-file" in result.output


@settings(max_examples=examples(100), deadline=None)
@given(
    values=st.lists(
        st.sampled_from([None, "-", "/dev/stdin", "/dev/fd/0", "file"]), min_size=4, max_size=4
    ).filter(lambda v: any(x is not None for x in v))
)
def test_edit_stdin_aliases(text_repo: TextRepo, values):
    """`-`, `/dev/stdin` and `/dev/fd/0` all count as stdin, and more than one is refused before
    the ticket changes, so an alias cannot sneak past the one-stdin rule.
    """
    options = ("--description-file", "--plan-file", "--note-file", "--summary-file")
    with mock.patch("pathlib.Path.cwd", return_value=text_repo.root):
        task_id = (
            text_repo.run_cli("add", "-s", "todo", "T", "-d", "x", "--json")["id"]
            if not list((text_repo.root / "chitty/tasks").glob("*.md"))
            else "TASK-1"
        )
        task = next((text_repo.root / "chitty/tasks").glob("*.md"))
        before = task.read_bytes()
        file = text_repo.root / "text.txt"
        file.write_text("text")
        args = ["edit", task_id]
        for option, value in zip(options, values):
            if value is not None:
                args.extend([option, str(file) if value == "file" else value])
        saved = os.dup(0)
        try:
            with file.open("rb") as stream:
                os.dup2(stream.fileno(), 0)
                result = CliRunner().invoke(cli, args, input="text")
        finally:
            os.dup2(saved, 0)
            os.close(saved)
        stdin_options = [
            o for o, v in zip(options, values) if v in ("-", "/dev/stdin", "/dev/fd/0")
        ]
        assert result.exit_code == (2 if len(stdin_options) > 1 else 0), result.output
        if len(stdin_options) > 1:
            for option in stdin_options:
                assert option in result.output
            assert task.read_bytes() == before


def test_add_stdin_alias(text_repo: TextRepo):
    """`chitty add` refuses `/dev/stdin` plus `-` without creating a ticket, so a refused add
    leaves nothing behind.
    """
    with mock.patch("pathlib.Path.cwd", return_value=text_repo.root):
        tasks = text_repo.root / "chitty/tasks"
        before = set(tasks.glob("*"))
        with tempfile.TemporaryFile() as stream:
            stream.write(b"description")
            stream.seek(0)
            saved = os.dup(0)
            try:
                os.dup2(stream.fileno(), 0)
                result = CliRunner().invoke(
                    cli,
                    ["add", "T", "--description-file", "/dev/stdin", "--note-file", "-"],
                    input="text",
                )
            finally:
                os.dup2(saved, 0)
                os.close(saved)
        assert result.exit_code == 2, result.output
        assert set(tasks.glob("*")) == before


@settings(max_examples=examples(25), deadline=None)
@given(text=AC_TEXT)
def test_add_ac(text_repo: TextRepo, text):
    """`chitty add --ac` stores the same criterion inline, from a file or from stdin, so every
    input form gives the same ticket.
    """
    text_repo.compare_option("add", "--ac", text)


@settings(max_examples=examples(25), deadline=None)
@given(text=AC_TEXT)
def test_edit_ac(text_repo: TextRepo, text):
    """`chitty edit --ac` stores the same criterion inline, from a file or from stdin, so every
    input form gives the same ticket.
    """
    text_repo.compare_option("edit", "--ac", text)


@settings(max_examples=examples(50), deadline=None)
@given(
    kinds=st.lists(st.sampled_from(["inline", "file", "stdin"]), max_size=8).filter(
        lambda kinds: kinds.count("stdin") <= 1
    )
)
def test_ac_and_ac_file_keep_command_line_order(text_repo: TextRepo, kinds):
    """Mixed `--ac` and `--ac-file` criteria keep command-line order on add and edit, so the
    numbering matches what the author wrote.
    """
    with tempfile.TemporaryDirectory(dir=text_repo.tmp) as directory:
        root = Path(directory)
        (root / "chitty.toml").write_text(CONFIG)
        options = []
        expected = []
        for index, kind in enumerate(kinds):
            text = f"criterion {index}"
            expected.append(text)
            if kind == "file":
                path = root / f"criterion-{index}.txt"
                path.write_text(text, encoding="utf-8")
                options.extend(["--ac-file", str(path)])
            else:
                options.extend(["--ac", "-" if kind == "stdin" else text])
        stdin = f"criterion {kinds.index('stdin')}" if "stdin" in kinds else None
        with mock.patch("pathlib.Path.cwd", return_value=root):
            task_id = text_repo.run_cli("add", "-s", "todo", "Existing", "-d", "x", "--json")["id"]
            for args in (("add", "New", "-d", "x"), ("edit", task_id, "--title", "Changed")):
                result = text_repo.run_cli(*args, *options, "--json", input=stdin)
                criteria = text_repo.run_cli("show", result["id"], "--json")["acceptance_criteria"]
                assert [criterion["text"] for criterion in criteria] == expected


def test_ac_file_repeatable_and_stdin_conflicts(text_repo: TextRepo, subtests):
    """`--ac-file` repeats and interleaves with `--ac` in order, and any second stdin reader is
    refused without touching tickets, so criteria input is predictable.
    """
    first = text_repo.root / "first.txt"
    second = text_repo.root / "second.txt"
    first.write_text("file one\n")
    second.write_text("file two\n")
    conflicts = (
        ("--ac-file", "-", "--ac-file", "-"),
        ("--ac-file", "-", "--description-file", "-"),
        ("--ac", "-", "--ac-file", "-"),
        ("--ac", "-", "--ac", "-"),
        ("--ac-file", "/dev/stdin", "--ac-file", "-"),
    )
    with mock.patch("pathlib.Path.cwd", return_value=text_repo.root):
        for command in ("add", "edit"):
            with subtests.test(command=command):
                task_id = text_repo.run_cli("add", "-s", "todo", "T", "-d", "x", "--json")["id"]
                args = ["add", "New", "-d", "x"] if command == "add" else ["edit", task_id]
                result = text_repo.run_cli(
                    *args,
                    "--ac-file",
                    str(first),
                    "--ac",
                    "inline one",
                    "--ac-file",
                    str(second),
                    "--ac",
                    "inline two",
                    "--json",
                )
                criteria = text_repo.run_cli("show", result["id"], "--json")["acceptance_criteria"]
                assert [c["text"] for c in criteria] == [
                    "file one",
                    "inline one",
                    "file two",
                    "inline two",
                ]
                for options in conflicts:
                    with subtests.test(options=options):
                        tasks = text_repo.root / "chitty/tasks"
                        before = {p: p.read_bytes() for p in tasks.glob("*.md")}
                        with tempfile.TemporaryFile() as stream:
                            stream.write(b"text")
                            stream.seek(0)
                            saved = os.dup(0)
                            try:
                                os.dup2(stream.fileno(), 0)
                                result = CliRunner().invoke(cli, [*args, *options], input="text")
                            finally:
                                os.dup2(saved, 0)
                                os.close(saved)
                        assert result.exit_code == 2, result.output
                        assert "only one file option can read stdin:" in result.output
                        assert "--ac-file" in result.output
                        assert {p: p.read_bytes() for p in tasks.glob("*.md")} == before


def test_add_stdin_description_and_required_check(text_repo: TextRepo):
    """A description from stdin satisfies the required-description check, and a note alone does
    not, so stdin input follows the same rules as inline text.
    """
    with mock.patch("pathlib.Path.cwd", return_value=text_repo.root):
        result = CliRunner().invoke(cli, ["add", "T", "--note-file", "-"], input="note")
        assert result.exit_code == 2, result.output
        assert "--description is required unless --status backlog" in result.output
        created = text_repo.run_cli(
            "add", "-s", "todo", "T", "--description-file", "-", "--json", input="description"
        )
        assert text_repo.run_cli("show", created["id"], "--json")["description"] == "description"


@given(
    name=st.text().filter(
        lambda s: s not in {"<stdin>", "/dev/stdin", "/dev/fd/0", "/proc/self/fd/0"}
    )
)
def test_reads_stdin(name):
    """Only exact stdin device names count as stdin, so lookalike paths are read as real files."""
    for value in ("<stdin>", "/dev/stdin", "/dev/fd/0", "/proc/self/fd/0"):
        assert reads_stdin(value)
    for value in (name, "/dev/stdin/", "/dev/fd/00", "/dev/fd/0/", "-", "<stdin>x", ""):
        assert not reads_stdin(value)


def option_test(command, option):
    @settings(max_examples=examples(25), deadline=None)
    @given(text=TEXT)
    def test(text_repo: TextRepo, text):
        """The option stores the same text inline, from its `-file` twin, from a file or from stdin,
        so every input form gives the same ticket.
        """
        text_repo.compare_option(command, option, text)

    return test


for command, option in (
    ("add", "--description"),
    ("add", "--note"),
    ("edit", "--description"),
    ("edit", "--plan"),
    ("edit", "--note"),
    ("edit", "--set-notes"),
    ("edit", "--summary"),
):
    globals()[f"test_{command}_{option[2:].replace('-', '_')}"] = option_test(command, option)
