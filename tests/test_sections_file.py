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
@given(values=st.lists(line, min_size=1, max_size=3), number=st.integers(min_value=1))
def test_criteria_checkbox_prefix(cli, values, number):
    for marker in ("- ", "* ", "+ ", f"{number}. ", f"{number}) "):
        plain = "## Acceptance Criteria\n" + "".join(f"{marker}{v}\n" for v in values)
        unchecked = "## Acceptance Criteria\n" + "".join(f"{marker}[ ] {v}\n" for v in values)
        assert parse_sections_file(unchecked) == parse_sections_file(plain)
        questions = "## Questions\n" + "".join(f"{marker}{v}\n" for v in values)
        assert parse_sections_file(questions).questions == tuple(values)
        result = invoke(["add", "T", "-d", "description", "--sections-file", "-"], unchecked)
        assert result.exit_code == 0, result.output
        assert "checkbox is kept as text" not in result.output
        for tick in ("x", "X"):
            with pytest.raises(TaskError, match="tick them with --check"):
                parse_sections_file(f"## Acceptance Criteria\n{marker}[{tick}] {values[0]}\n")
    with pytest.raises(TaskError, match="may only contain one-line list items"):
        parse_sections_file("## Acceptance Criteria\n- [ ]\n")


@given(
    section=st.sampled_from(["Acceptance Criteria", "Questions"]),
    leading=st.integers(min_value=0, max_value=4),
    blanks=st.integers(min_value=0, max_value=4),
    items=st.lists(line, max_size=4),
    previous=st.booleans(),
    bad=st.sampled_from(["  continuation", "paragraph", "3.", "- [ ]"]),
    crlf=st.booleans(),
)
def test_list_item_error_names_line(section, leading, blanks, items, previous, bad, crlf):
    if section == "Questions" and bad == "- [ ]":
        bad = "paragraph"
    lines = [""] * leading
    if previous:
        lines += ["## Description", "description", ""]
    lines += [f"## {section}"] + [""] * blanks
    for value in items:
        lines += [f"- {value}", ""]
    lines.append(bad)
    ending = "\r\n" if crlf else "\n"
    with pytest.raises(TaskError) as error:
        parse_sections_file(ending.join(lines) + ending)
    assert str(error.value).startswith(f"line {len(lines)}:")
    assert repr(bad) in str(error.value)


def test_checkbox_prefix_only_applies_to_spaced_criteria():
    parsed = parse_sections_file(
        "## Acceptance Criteria\n- [ ]text\n\n## Questions\n- [ ] question\n- [x] question\n"
    )
    assert parsed.criteria == ("[ ]text",)
    assert parsed.questions == ("[ ] question", "[x] question")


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
    cli.run("add", "-s", "todo", "Existing", "-d", "original")
    path = next((cli.root / "chitty/tasks").glob("*.md"))
    before = path.read_text()
    result = invoke(["edit", "1", "--sections-file", "-", *args], content)
    assert result.exit_code != 0
    assert problem in result.output
    assert path.read_text() == before


@settings(max_examples=examples(5), deadline=None)
@given(
    existing=st.lists(st.tuples(line, st.booleans()), min_size=1, max_size=4),
    new=st.lists(line, min_size=1, max_size=4),
)
def test_sections_criteria_replace_list(cli, existing, new):
    args = ["add", "T", "-d", "original", "--json"]
    for value, _ in existing:
        args.extend(["--ac", value])
    task_id = json.loads(cli.run(*args).output)["id"]
    for index, (_, checked) in enumerate(existing, 1):
        if checked:
            cli.run("edit", task_id, "--check", str(index))
    result = invoke(
        ["edit", task_id, "--sections-file", "-"],
        render_sections_file(SectionsInput(criteria=tuple(new))),
    )
    assert result.exit_code == 0, result.output
    task = cli.json("show", task_id)
    assert task["description"] == "original"
    assert [(c["text"], c["checked"]) for c in task["acceptance_criteria"]] == [
        (value, False) for value in new
    ]


@pytest.mark.parametrize(
    ("args", "option"),
    [
        (["--rm-ac", "1"], "--rm-ac"),
        (["--set-ac", "1", "x"], "--set-ac"),
        (["--set-ac-file", "1", "FILE"], "--set-ac"),
        (["--check", "1"], "--check"),
        (["--uncheck", "1"], "--uncheck"),
        ([], None),
    ],
)
def test_sections_criteria_refusals(cli, args, option):
    cli.run("add", "-s", "todo", "T", "-d", "text", "--ac", "one")
    if option is None:
        cli.run("edit", "1", "-s", "review")
    path = next((cli.root / "chitty/tasks").glob("*.md"))
    before = path.read_text()
    file = cli.tmp / "criterion.txt"
    file.write_text("x")
    args = [str(file) if arg == "FILE" else arg for arg in args]
    result = invoke(["edit", "1", "--sections-file", "-", *args], "## Acceptance Criteria\n- new\n")
    assert result.exit_code != 0
    if option is None:
        assert (
            "## Acceptance Criteria in --sections-file is not allowed while a task is in review"
            in result.output
        )
    else:
        assert "cannot be combined with" in result.output
        assert option in result.output
    assert path.read_text() == before
