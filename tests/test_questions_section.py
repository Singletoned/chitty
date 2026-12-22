import json
import string
from pathlib import Path

import pytest
from click.testing import CliRunner
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty import model
from chitty.cli import cli
from chitty.ids import TaskId
from chitty.renumbering import rewrite_task
from tests import examples
from tests.conftest import RepoDirs

BASE = "---\ntitle: Test\nstatus: todo\ncreated: 2026-01-01\n---\n\n## Description\n\nTest.\n\n"


words = st.lists(
    st.text(alphabet=string.ascii_letters, min_size=1, max_size=12), min_size=1, max_size=3
).map(" ".join)
indent = st.sampled_from(("  ", "    ", "\t"))


@st.composite
def question_bodies(draw):
    count = draw(st.integers(min_value=1, max_value=5))
    items = []
    expected = []
    for index in range(1, count + 1):
        tick = draw(st.sampled_from((" ", "x", "X")))
        text = draw(words)
        lines = [f"- [{tick}] {text}\n"]
        if draw(st.booleans()):
            continuation = draw(words)
            lines.append(f"{draw(indent)}{continuation}\n")
            text += " " + continuation
        answer = None
        if draw(st.booleans()):
            lines.append("\n" * draw(st.integers(min_value=1, max_value=2)))
            answer_lines = draw(st.lists(words, min_size=1, max_size=2))
            for line in answer_lines:
                lines.append(f"{draw(indent)}{line}\n")
            answer = " ".join(answer_lines)
        items.append("".join(lines))
        expected.append({"index": index, "checked": tick != " ", "text": text, "answer": answer})
    body = items[0]
    for item in items[1:]:
        body += "\n" * draw(st.integers(min_value=1, max_value=2)) + item
    if draw(st.booleans()):
        body += "\n"
    return body, expected


@pytest.fixture
def ticket(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.chdir(repo.root)
    path = repo.root / "chitty/tasks/TASK-1--test.md"
    path.parent.mkdir(parents=True)
    return path


def show(*args):
    result = CliRunner().invoke(cli, ["show", "TASK-1", *args], catch_exceptions=False)
    assert result.exit_code == 0, result.output
    return result.output


def test_show_questions(ticket: Path):
    """`chitty show` numbers questions with their answers between Acceptance Criteria and Plan, and
    `--json` gives the same items, so people and agents see open questions in one place.
    """
    ticket.write_text(
        BASE + "## Acceptance Criteria\n\n- [ ] Done\n\n"
        "## Questions\n\n- [x] Which database?\n\n"
        "  Postgres, because we already run it.\n\n- [ ] Who owns the migration?\n\n"
        "## Plan\n\nNext.\n"
    )
    lines = show().splitlines()
    start = lines.index("## Questions")
    assert lines[start : start + 5] == [
        "## Questions",
        "",
        "1. [x] Which database?",
        "   Postgres, because we already run it.",
        "2. [ ] Who owns the migration?",
    ]
    assert not lines[start + 5].startswith(" ")
    assert lines.index("## Acceptance Criteria") < start
    assert start < lines.index("## Plan")
    assert json.loads(show("--json"))["questions"] == [
        {
            "index": 1,
            "checked": True,
            "text": "Which database?",
            "answer": "Postgres, because we already run it.",
        },
        {"index": 2, "checked": False, "text": "Who owns the migration?", "answer": None},
    ]


def test_show_without_questions(ticket: Path):
    """`chitty show` omits `## Questions` when a ticket has none, so output stays short, while
    `--json` keeps an empty `questions` list so JSON consumers can rely on the key.
    """
    ticket.write_text(BASE)
    assert "## Questions" not in show().splitlines()
    assert json.loads(show("--json"))["questions"] == []


@settings(max_examples=examples(50))
@given(question_bodies())
def test_generated_questions(generated):
    """Any well-formed questions section, with ticks, continuations and answers, parses to the
    expected items and renders back byte for byte, so editing a ticket never rewrites it.
    """
    body, expected = generated
    text = BASE + "## Questions\n\n" + body
    task = model.parse(text)
    assert task.render() == text
    assert task.as_dict()["questions"] == expected


def test_uppercase_checked():
    """`[X]` counts as answered like `[x]`, so either Markdown spelling works."""
    assert model.parse(BASE + "## Questions\n- [X] Q\n").questions == (
        model.Question(True, "Q", None),
    )


def test_continuation():
    """An indented line straight after a question joins its text, so long questions can wrap."""
    assert model.parse(BASE + "## Questions\n- [ ] Q\n  more\n").questions == (
        model.Question(False, "Q more", None),
    )


def test_empty_item():
    """A question with no text is refused with its number, so blank items never reach agents."""
    with pytest.raises(model.TaskError) as error:
        model.parse(BASE + "## Questions\n- [ ]\n")
    assert str(error.value) == "question 1 has no text"


def test_nested_list():
    """A nested list under a question is refused, so each question stays one plain item."""
    with pytest.raises(model.TaskError) as error:
        model.parse(BASE + "## Questions\n- [ ] Q\n  - nested\n")
    assert str(error.value) == "question 1: nested lists are not allowed"


def test_answer_and_round_trip():
    """An indented paragraph after a blank line is the question's answer, and the section renders
    back unchanged, so answers live next to their question.
    """
    text = (
        BASE + "## Questions\n\n- [x] Which database?\n\n"
        "  Postgres, because we already run it.\n\n- [ ] Who owns the migration?\n"
    )
    task = model.parse(text)
    assert task.questions == (
        model.Question(True, "Which database?", "Postgres, because we already run it."),
        model.Question(False, "Who owns the migration?", None),
    )
    assert task.render() == text


def test_answer_lines(subtests):
    """A multi-line answer, after an empty or whitespace-only line, joins into one string, so
    wrapped answers read as one.
    """
    for blank in ("", "   "):
        with subtests.test(blank=blank):
            text = BASE + f"## Questions\n- [ ] Q\n{blank}\n  Part one\n\tpart two\n"
            assert model.parse(text).questions == (model.Question(False, "Q", "Part one part two"),)


def test_second_answer_paragraph_is_rejected():
    """A second answer paragraph is refused, so each answer stays one paragraph that tools can
    show inline.
    """
    with pytest.raises(model.TaskError) as error:
        model.parse(BASE + "## Questions\n- [ ] Q\n\n  First\n\n  Second\n")
    assert str(error.value) == "question 1: an answer must be one paragraph"


def test_renumber_question_and_answer():
    """Renumbering rewrites IDs in question text and answers but not lookalikes such as
    `TASK-70`, so questions keep pointing at the right tickets.
    """
    text = (
        "---\ntitle: T\nstatus: todo\ncreated: 2026-11-23\n---\n\n"
        "## Description\n\nD.\n\n## Acceptance Criteria\n\n- [ ] A\n\n"
        "## Questions\n\n- [ ] Does TASK-7 block TASK-70?\n\n  Yes, see TASK-7.\n"
    )
    task = rewrite_task(model.parse(text), {TaskId("TASK", 7): TaskId("TASK", 12)})
    assert task.questions == (
        model.Question(False, "Does TASK-12 block TASK-70?", "Yes, see TASK-12."),
    )


def test_unindented_line_after_blank_is_rejected():
    """Unindented text after a blank line is refused, so stray prose never hides inside the
    questions section.
    """
    with pytest.raises(model.TaskError) as error:
        model.parse(BASE + "## Questions\n- [ ] Q\n\nanswer\n")
    assert str(error.value) == "'## Questions' may only contain '- [ ] ...' items; found 'answer'"


def test_unknown_section():
    """A misspelt section heading is refused and the error lists `Questions`, so typos are caught
    with a hint at the right name.
    """
    with pytest.raises(model.TaskError) as error:
        model.parse(BASE + "## Questionz\n")
    assert "unknown section 'Questionz'" in str(error.value)
    assert "Questions" in str(error.value)


@settings(max_examples=examples(50))
@given(question_bodies(), st.data())
def test_with_questions_property(generated, data):
    body, _ = generated
    task = model.parse(BASE + "## Questions\n\n" + body)
    additions = data.draw(st.lists(words, max_size=3))
    available = [i for i, q in enumerate(task.questions, 1) if not q.checked and q.answer is None]
    selected = data.draw(st.lists(st.sampled_from(available), unique=True)) if available else []
    answers = [(i, data.draw(words)) for i in selected]
    by_index = dict(answers)
    expected = tuple(
        model.Question(True, q.text, by_index[i]) if i in by_index else q
        for i, q in enumerate(task.questions, 1)
    ) + tuple(model.Question(False, text, None) for text in additions)
    updated = task.with_questions(additions, answers)
    assert updated.questions == expected
    assert updated.section(model.DESCRIPTION) == task.section(model.DESCRIPTION)
    if not additions and not answers:
        assert updated is task


def test_with_questions_creates_section():
    task = model.parse(BASE + "## Acceptance Criteria\n\n- [ ] A\n\n## Plan\n\nP.\n")
    assert (
        "## Acceptance Criteria\n\n- [ ] A\n\n## Questions\n\n- [ ] Who?\n\n## Plan\n"
        in task.with_questions(["Who?"], []).render()
    )


def test_with_questions_refusals():
    task = model.parse(
        BASE + "## Questions\n\n- [ ] Open\n\n- [x] Ticked\n\n- [ ] Answered\n\n  Yes\n"
    )
    cases = [
        ([], [(4, "a")], "--answer 4: there are 3 questions"),
        ([], [(1, "a"), (1, "b")], "question 1 is given more than once to --answer"),
        ([], [(2, "a")], "question 2 is already answered"),
        ([], [(3, "a")], "question 3 is already answered"),
        (["  "], [], "question must not be empty"),
        (["a\nb"], [], "question must be a single line"),
        ([], [(1, "  ")], "answer must not be empty"),
        ([], [(1, "a\rb")], "answer must be a single line"),
        ([""], [(1, ""), (4, "")], "--answer 4: there are 3 questions"),
        ([], [(2, ""), (2, "")], "question 2 is given more than once to --answer"),
    ]
    for add, answers, message in cases:
        with pytest.raises(model.TaskError) as error:
            task.with_questions(add, answers)
        assert str(error.value) == message


def test_edit_question_and_answer_files(cli):
    cli.run("add", "-s", "todo", "T", "-d", "x")
    question = cli.tmp / "question.txt"
    answer = cli.tmp / "answer.txt"
    question.write_text("Is `make check` enough?")
    answer.write_text("It's enough.")
    cli.run("edit", "TASK-1", "--question-file", str(question))
    cli.run("edit", "TASK-1", "--answer-file", "1", str(answer))
    assert cli.json("show", "TASK-1")["questions"] == [
        {"index": 1, "checked": True, "text": "Is `make check` enough?", "answer": "It's enough."}
    ]
    result = cli.run("edit", "TASK-1", "--question-file", "-", "--note-file", "-", exit_code=2)
    assert "only one file option can read stdin" in result.output
    result = cli.run("edit", "TASK-1", "--answer-file", "1", "-", "--note-file", "-", exit_code=2)
    assert "only one file option can read stdin" in result.output


def test_question_file_options_follow_text_options(cli):
    cli.run("add", "-s", "todo", "T", "-d", "x")
    question = cli.tmp / "question.txt"
    answer = cli.tmp / "answer.txt"
    question.write_text("File question?")
    answer.write_text("File answer.")
    cli.run("edit", "TASK-1", "--question-file", str(question), "--question", "Text question?")
    assert [q["text"] for q in cli.json("show", "TASK-1")["questions"]] == [
        "Text question?",
        "File question?",
    ]
    cli.run("edit", "TASK-1", "--answer-file", "2", str(answer), "--answer", "1", "Text answer.")
    assert [q["answer"] for q in cli.json("show", "TASK-1")["questions"]] == [
        "Text answer.",
        "File answer.",
    ]


def test_edit_question_and_answer(cli):
    cli.run("add", "-s", "todo", "T", "-d", "x")
    cli.run("edit", "TASK-1", "--question", "Who owns it?")
    cli.run("edit", "TASK-1", "--answer", "1", "The platform team.")
    assert json.loads(cli.run("show", "TASK-1", "--json").output)["questions"] == [
        {"index": 1, "checked": True, "text": "Who owns it?", "answer": "The platform team."}
    ]
    result = cli.run("edit", "TASK-1", "--answer", "1", "Again.", exit_code=1)
    assert "question 1 is already answered" in result.output
