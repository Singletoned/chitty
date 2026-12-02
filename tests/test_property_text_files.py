import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any
from unittest import mock

from click.testing import CliRunner
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.cli import cli, reads_stdin
from chitty.markdown import escape_literal_asterisks
from tests import examples
from tests.support import CONFIG, RepoTestCase

TEXT = st.text(alphabet="ab1 \n`'\"$\\*é", min_size=1, max_size=60).filter(
    lambda text: any(c in text for c in "ab") and "```" not in text
)
AC_TEXT = (
    st.text(alphabet="ab1 `'\"$\\*é", min_size=1, max_size=60)
    .filter(lambda text: bool(text.strip()) and "```" not in text)
    .flatmap(lambda text: st.sampled_from([text, text + "\n"]))
)
FIELDS = ("description", "plan", "notes", "summary", "acceptance_criteria")


class TestTextFiles(RepoTestCase):
    def setUp(self):
        super().setUp()
        os.environ["CHITTY_ACTOR"] = "test-agent"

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
                        task_id = self.run_cli("add", "T", "-d", "x", "--json")["id"]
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

    @settings(max_examples=examples(25), deadline=None)
    @given(text=TEXT)
    def test_note_text_file_and_stdin(self, text):
        notes = []
        for mode in ("inline", "file", "stdin"):
            with tempfile.TemporaryDirectory(dir=self.tmp) as directory:
                root = Path(directory)
                (root / "chitty.toml").write_text(CONFIG)
                file = root / "text.txt"
                file.write_text(text, encoding="utf-8")
                with mock.patch("pathlib.Path.cwd", return_value=root):
                    task_id = self.run_cli("add", "T", "-d", "x", "--json")["id"]
                    args = (
                        [text]
                        if mode == "inline"
                        else ["--file", str(file) if mode == "file" else "-"]
                    )
                    self.run_cli("note", task_id, *args, input=text if mode == "stdin" else None)
                    notes.append(
                        self.run_cli("show", task_id, "--json")["notes"].split("\n\n", 1)[1]
                    )
        assert notes[0] == notes[1]
        assert notes[0] == notes[2]
        assert notes[0].split() == escape_literal_asterisks(text).split()

    def test_note_dash_is_literal(self):
        with mock.patch("pathlib.Path.cwd", return_value=self.root):
            task_id = self.run_cli("add", "T", "-d", "x", "--json")["id"]
            self.run_cli("note", task_id, "-")
            assert self.run_cli("show", task_id, "--json")["notes"].split("\n\n", 1)[1] == "-"

    def test_suggest_stdin(self):
        with mock.patch("pathlib.Path.cwd", return_value=self.root):
            self.run_cli("init")
            self.run_cli("suggest", self.root.name, "T", "-d", "a é")
            self.run_cli("suggest", self.root.name, "T", "--description-file", "-", input="a é")
            items = self.run_cli("inbox", "--json")
            assert len(items) == 2
            assert items[0]["description"] == items[1]["description"]

    @settings(max_examples=examples(25), deadline=None)
    @given(text=TEXT)
    def test_suggest_bare_stdin(self, text):
        with tempfile.TemporaryDirectory(dir=self.tmp) as directory:
            root = Path(directory)
            (root / "chitty.toml").write_text(CONFIG)
            with mock.patch("pathlib.Path.cwd", return_value=root):
                self.run_cli("init")
                for option in ("--description", "--description-file"):
                    self.run_cli("suggest", str(root), "T", option, "-", input=text)
                items = self.run_cli("inbox", "--json")
                assert items[0]["description"] == items[1]["description"]

    def test_bare_stdin_conflicts(self):
        cases = (
            ("--plan", "-", "--note", "-"),
            ("--plan", "-", "--note-file", "-"),
            ("--note", "-", "--note", "-"),
        )
        for options in cases:
            with self.subTest(options=options):
                with mock.patch("pathlib.Path.cwd", return_value=self.root):
                    result = CliRunner().invoke(cli, ["edit", "TASK-1", *options], input="text")
                assert result.exit_code == 2, result.output
                assert "only one file option can read stdin:" in result.output
                assert "--note-file" in result.output
                if options[0] == "--plan":
                    assert "--plan-file" in result.output
                else:
                    assert result.output.count("--note-file") == 2

    def test_bare_stdin_and_file_twin_are_mutually_exclusive(self):
        with mock.patch("pathlib.Path.cwd", return_value=self.root):
            for command in (("add", "T"), ("edit", "TASK-1"), ("suggest", ".", "T")):
                with self.subTest(command=command):
                    result = CliRunner().invoke(
                        cli, [*command, "--description", "-", "--description-file", "-"], input="x"
                    )
                    assert result.exit_code == 2, result.output
                    assert "give --description or --description-file, not both" in result.output

    @settings(max_examples=examples(15), deadline=None)
    @given(text=st.text(alphabet=st.characters(exclude_categories=("Cs",)), max_size=100))
    def test_arbitrary_stdin_matches_file_twin(self, text):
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
                with tempfile.TemporaryDirectory(dir=self.tmp) as directory:
                    root = Path(directory)
                    (root / "chitty.toml").write_text(CONFIG)
                    with mock.patch("pathlib.Path.cwd", return_value=root):
                        if command == "edit":
                            task_id = self.run_cli("add", "T", "-d", "x", "--json")["id"]
                            args = ["edit", task_id]
                        elif command == "add":
                            args = ["add", "T"]
                            if option != "--description":
                                args += ["-d", "x"]
                        else:
                            self.run_cli("init")
                            args = ["suggest", str(root), "T"]
                        result = CliRunner().invoke(cli, [*args, option + suffix, "-"], input=text)
                        if result.exit_code == 0:
                            if command == "suggest":
                                value = self.run_cli("inbox", "--json")[0]["description"]
                            else:
                                shown = self.run_cli("show", "TASK-1", "--json")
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

    def test_two_stdin_options(self):
        with mock.patch("pathlib.Path.cwd", return_value=self.root):
            for args in (("add", "T"), ("edit", "TASK-1")):
                with self.subTest(args=args):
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
    def test_edit_stdin_aliases(self, values):
        options = ("--description-file", "--plan-file", "--note-file", "--summary-file")
        with mock.patch("pathlib.Path.cwd", return_value=self.root):
            task_id = (
                self.run_cli("add", "T", "-d", "x", "--json")["id"]
                if not list((self.root / "chitty/tasks").glob("*.md"))
                else "TASK-1"
            )
            task = next((self.root / "chitty/tasks").glob("*.md"))
            before = task.read_bytes()
            file = self.root / "text.txt"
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

    def test_add_stdin_alias(self):
        with mock.patch("pathlib.Path.cwd", return_value=self.root):
            tasks = self.root / "chitty/tasks"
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
    def test_add_ac(self, text):
        self.compare_option("add", "--ac", text)

    @settings(max_examples=examples(25), deadline=None)
    @given(text=AC_TEXT)
    def test_edit_ac(self, text):
        self.compare_option("edit", "--ac", text)

    @settings(max_examples=examples(50), deadline=None)
    @given(
        kinds=st.lists(st.sampled_from(["inline", "file", "stdin"]), max_size=8).filter(
            lambda kinds: kinds.count("stdin") <= 1
        )
    )
    def test_ac_and_ac_file_keep_command_line_order(self, kinds):
        with tempfile.TemporaryDirectory(dir=self.tmp) as directory:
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
                task_id = self.run_cli("add", "Existing", "-d", "x", "--json")["id"]
                for args in (("add", "New", "-d", "x"), ("edit", task_id, "--title", "Changed")):
                    result = self.run_cli(*args, *options, "--json", input=stdin)
                    criteria = self.run_cli("show", result["id"], "--json")["acceptance_criteria"]
                    assert [criterion["text"] for criterion in criteria] == expected

    def test_ac_file_repeatable_and_stdin_conflicts(self):
        first = self.root / "first.txt"
        second = self.root / "second.txt"
        first.write_text("file one\n")
        second.write_text("file two\n")
        conflicts = (
            ("--ac-file", "-", "--ac-file", "-"),
            ("--ac-file", "-", "--description-file", "-"),
            ("--ac", "-", "--ac-file", "-"),
            ("--ac", "-", "--ac", "-"),
            ("--ac-file", "/dev/stdin", "--ac-file", "-"),
        )
        with mock.patch("pathlib.Path.cwd", return_value=self.root):
            for command in ("add", "edit"):
                with self.subTest(command=command):
                    task_id = self.run_cli("add", "T", "-d", "x", "--json")["id"]
                    args = ["add", "New", "-d", "x"] if command == "add" else ["edit", task_id]
                    result = self.run_cli(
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
                    criteria = self.run_cli("show", result["id"], "--json")["acceptance_criteria"]
                    assert [c["text"] for c in criteria] == [
                        "file one",
                        "inline one",
                        "file two",
                        "inline two",
                    ]
                    for options in conflicts:
                        with self.subTest(options=options):
                            tasks = self.root / "chitty/tasks"
                            before = {p: p.read_bytes() for p in tasks.glob("*.md")}
                            with tempfile.TemporaryFile() as stream:
                                stream.write(b"text")
                                stream.seek(0)
                                saved = os.dup(0)
                                try:
                                    os.dup2(stream.fileno(), 0)
                                    result = CliRunner().invoke(
                                        cli, [*args, *options], input="text"
                                    )
                                finally:
                                    os.dup2(saved, 0)
                                    os.close(saved)
                            assert result.exit_code == 2, result.output
                            assert "only one file option can read stdin:" in result.output
                            assert "--ac-file" in result.output
                            assert {p: p.read_bytes() for p in tasks.glob("*.md")} == before

    def test_add_stdin_description_and_required_check(self):
        with mock.patch("pathlib.Path.cwd", return_value=self.root):
            result = CliRunner().invoke(cli, ["add", "T", "--note-file", "-"], input="note")
            assert result.exit_code == 2, result.output
            assert "--description is required unless --status backlog" in result.output
            created = self.run_cli(
                "add", "T", "--description-file", "-", "--json", input="description"
            )
            assert self.run_cli("show", created["id"], "--json")["description"] == "description"


@given(
    name=st.text().filter(
        lambda s: s not in {"<stdin>", "/dev/stdin", "/dev/fd/0", "/proc/self/fd/0"}
    )
)
def test_reads_stdin(name):
    for value in ("<stdin>", "/dev/stdin", "/dev/fd/0", "/proc/self/fd/0"):
        assert reads_stdin(value)
    for value in (name, "/dev/stdin/", "/dev/fd/00", "/dev/fd/0/", "-", "<stdin>x", ""):
        assert not reads_stdin(value)


def option_test(command, option):
    @settings(max_examples=examples(25), deadline=None)
    @given(text=TEXT)
    def test(self, text):
        self.compare_option(command, option, text)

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
    setattr(
        TestTextFiles,
        f"test_{command}_{option[2:].replace('-', '_')}",
        option_test(command, option),
    )
