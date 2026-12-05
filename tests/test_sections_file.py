import json

import pytest
from click.testing import CliRunner
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty.cli import cli as command
from chitty.model import SectionsInput, TaskError, parse_sections_file, render_sections_file
from tests import examples

line = st.text(alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd")), min_size=1)
text = st.lists(line, min_size=1, max_size=4).map("\n".join) | st.sampled_from(
    ["### Heading\ntext", "before\n```\n## inside\n```\nafter", "a\n\nb"]
)
item = line


@given(
    description=st.one_of(st.none(), text),
    plan=st.one_of(st.none(), text),
    note=st.one_of(st.none(), text),
    summary=st.one_of(st.none(), text),
    criteria=st.lists(item, max_size=4).map(tuple),
    questions=st.lists(item, max_size=4).map(tuple),
)
def test_sections_round_trip(description, plan, note, summary, criteria, questions):
    value = SectionsInput(description, plan, note, summary, criteria, questions)
    assert parse_sections_file(render_sections_file(value)) == value


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("preamble\n## Description\ntext\n", "before"),
        ("## Unknown\ntext\n", "Unknown"),
        ("## Plan\na\n## Plan\nb\n", "duplicate.*Plan"),
        ("## History\nentry\n", "History"),
        ("## Notes\n\n", "Notes"),
        ("## Acceptance Criteria\nnot an item\n", "Acceptance Criteria"),
        ("## Questions\n- \n", "Questions"),
    ],
)
def test_parse_sections_file_refusals(text, problem):
    with pytest.raises(TaskError, match=problem):
        parse_sections_file(text)


def test_parse_crlf_sections():
    text = (
        "## Description\nBefore\n```\n## inside\n```\nAfter\n\n"
        "## Acceptance Criteria\n- first\n2. second\n"
    )
    assert parse_sections_file(text.replace("\n", "\r\n")) == SectionsInput(
        description="Before\n```\n## inside\n```\nAfter",
        criteria=("first", "second"),
    )


def test_list_markers_and_notes():
    parsed = parse_sections_file(
        "## Acceptance Criteria\n- first\n* second\n42. third\n\n"
        "## Questions\n1. why?\n\n## Notes\n### Heading\ncontent\n"
    )
    assert parsed.criteria == ("first", "second", "third")
    assert parsed.questions == ("why?",)
    assert parsed.note == "### Heading\ncontent"


def invoke(args, input_text):
    return CliRunner().invoke(command, args, input=input_text, catch_exceptions=False)


@settings(max_examples=examples(5), deadline=None)
@given(description=line, criteria=st.lists(line, max_size=3), note=line, plan=line, summary=line)
def test_sections_file_matches_separate_options(cli, description, criteria, note, plan, summary):
    sections = SectionsInput(description=description, criteria=tuple(criteria), note=note)
    result = invoke(["add", "T", "--sections-file", "-", "--json"], render_sections_file(sections))
    assert result.exit_code == 0, result.output
    first = json.loads(result.output)["id"]
    files = []
    for index, value in enumerate([description, *criteria, note, plan, summary]):
        path = cli.tmp / str(index)
        path.write_text(value)
        files.append(str(path))
    args = ["add", "T", "--description-file", files[0]]
    for path in files[1 : 1 + len(criteria)]:
        args.extend(["--ac-file", path])
    args.extend(["--note-file", files[1 + len(criteria)], "--json"])
    second = json.loads(cli.run(*args).output)["id"]
    for key in ("description", "acceptance_criteria"):
        assert cli.json("show", first)[key] == cli.json("show", second)[key]
    assert cli.json("show", first)["notes"].split("\n\n", 1)[1] == note
    assert cli.json("show", second)["notes"].split("\n\n", 1)[1] == note
    result = invoke(
        ["edit", first, "--sections-file", "-"],
        render_sections_file(SectionsInput(plan=plan, summary=summary)),
    )
    assert result.exit_code == 0, result.output
    cli.run("edit", second, "--plan-file", files[-2], "--summary-file", files[-1])
    for key in ("plan", "summary"):
        assert cli.json("show", first)[key] == cli.json("show", second)[key]


@pytest.mark.parametrize(
    ("section", "args", "problem"),
    [
        ("Plan", [], "Plan"),
        ("Summary", [], "Summary"),
        ("Questions", [], "Questions"),
        ("Description", ["-d", "other"], "--description"),
        ("Acceptance Criteria", ["--ac", "other"], "--ac"),
        ("Notes", ["--note-file", "-"], "--sections-file"),
    ],
)
def test_sections_file_option_refusals(cli, section, args, problem):
    content = f"## {section}\n- text\n"
    result = invoke(["add", "T", "--sections-file", "-", *args], content)
    assert result.exit_code != 0
    assert problem in result.output
    assert not list((cli.root / "chitty/tasks").glob("*.md"))
    if "--note-file" in args:
        assert result.output.rstrip().endswith(
            "put the other texts in files, or use `--sections-file -`"
        )
    if section in {"Plan", "Summary", "Questions"}:
        return
    cli.run("add", "Existing", "-d", "original")
    path = next((cli.root / "chitty/tasks").glob("*.md"))
    before = path.read_text()
    result = invoke(["edit", "1", "--sections-file", "-", *args], content)
    assert result.exit_code != 0
    assert problem in result.output
    assert path.read_text() == before


def test_sections_criteria_append_after_existing_edits(cli):
    cli.run("add", "T", "-d", "text", "--ac", "one", "--ac", "two")
    result = invoke(
        ["edit", "1", "--set-ac", "1", "changed", "--check", "2", "--sections-file", "-"],
        "## Acceptance Criteria\n- appended\n",
    )
    assert result.exit_code == 0, result.output
    criteria = cli.json("show", "1")["acceptance_criteria"]
    assert [(c["text"], c["checked"]) for c in criteria] == [
        ("changed", False),
        ("two", True),
        ("appended", False),
    ]
