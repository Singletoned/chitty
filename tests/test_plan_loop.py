from urllib.parse import urlencode

from hypothesis import given
from hypothesis import strategies as st

from scripts.plan_loop import answers_from_form, edit_arguments, markdown, render_page

VALID = {
    "id": "TASK-1",
    "session": "session",
    "cwd": "/tmp/worktree",
    "outcome": "ready",
    "summary": "A summary.",
    "changes": "No changes.",
    "cold_read": "Passed.",
    "questions": [],
}


@given(st.text(min_size=1).filter(lambda s: bool(s.strip())))
def test_page_shows_every_record(text):
    """The review page shows every waiting record's fields, questions and actions, newest ticket
    first, so the person can act on each one.
    """
    records = [
        dict(
            VALID,
            id=f"TASK-{i}",
            outcome=outcome,
            summary=f"summary {i} {text}",
            changes=f"changes {i} {text}",
            cold_read=f"cold read {i} {text}",
            questions=[f"question {i} {text}", f"another question {i} {text}"]
            if outcome == "questions"
            else [],
        )
        for i, outcome in enumerate(("drop", "ready", "questions"), 1)
    ]
    tickets = {
        "TASK-1": {"title": "First", "status": "planning"},
        "TASK-2": {"title": "Second", "status": "to-approve"},
        "TASK-3": {"title": "Third", "status": "to-approve"},
    }
    page = render_page(records, tickets, [])
    assert page.index('id="TASK-3"') < page.index('id="TASK-2"')
    assert page.index('id="TASK-2"') < page.index('id="TASK-1"')
    for record in records:
        task_id = record["id"]
        assert isinstance(task_id, str)
        card = page.split(f'<article id="{task_id}">', 1)[1].split("</article>", 1)[0]
        ticket = tickets[task_id]
        assert f"{task_id}: {ticket['title']}" in card
        assert f"Status: {ticket['status']}" in card
        for label, key in (
            ("Outcome", "outcome"),
            ("Summary", "summary"),
            ("Changes", "changes"),
            ("Cold read", "cold_read"),
        ):
            value = record[key]
            assert isinstance(value, str)
            assert f"<h3>{label}</h3>{markdown(value)}" in card
        for i, question in enumerate(record["questions"], 1):
            assert f'<label>{markdown(question)}<textarea name="answer-{i}"' in card
        assert f"scripts/plan_loop.py resume {task_id}" in card
        assert (">Approve</button>" in card) == (ticket["status"] == "to-approve")
        assert f'action="/tickets/{task_id}/backlog"' in card


def test_page_hides_tickets_not_waiting():
    """The review page shows only records whose tickets are `planning` or `to-approve`, so settled
    tickets drop off it.
    """
    records = [dict(VALID, id=f"TASK-{i}") for i in (1, 2, 3, 4)]
    statuses = ("planning", "to-approve", "backlog", "todo")
    tickets = {
        f"TASK-{i}": {"title": "T", "status": status} for i, status in zip((1, 2, 3, 4), statuses)
    }
    page = render_page(records, tickets, [])
    assert 'id="TASK-1"' in page
    assert 'id="TASK-2"' in page
    assert 'id="TASK-3"' not in page
    assert 'id="TASK-4"' not in page


def test_page_shows_invalid_records():
    """The review page shows an unreadable record as an escaped error with its resume command, so a
    broken record is never hidden.
    """
    page = render_page([], {}, [("HUMAN-9", "record <bad>")])
    card = page.split('<article id="HUMAN-9">', 1)[1].split("</article>", 1)[0]
    assert "record &lt;bad&gt;" in card
    assert "scripts/plan_loop.py resume HUMAN-9" in card


def test_record_text_is_rendered_as_markdown():
    """Record text renders as Markdown with raw HTML escaped, so agent-written text reads well and
    cannot inject scripts.
    """
    question = "1. **Scope.** Keep `depends_on`?\n\n   - **A)** Drop it.\n   - **B)** Keep it."
    record = dict(
        VALID,
        id="TASK-1",
        outcome="questions",
        summary="Uses `chitty show`.\n\nSecond paragraph <script>x</script>.",
        questions=[question],
    )
    page = render_page([record], {"TASK-1": {"title": "T", "status": "planning"}}, [])
    assert "<code>chitty show</code>" in page
    assert "<p>Second paragraph &lt;script&gt;x&lt;/script&gt;.</p>" in page
    assert "<script>" not in page
    assert "<strong>Scope.</strong> Keep <code>depends_on</code>?" in page
    assert "<li><strong>A)</strong> Drop it.</li>" in page


@given(
    summary=st.text(), owner=st.one_of(st.none(), st.sampled_from(["", "untestable"]), st.text())
)
def test_edit_arguments(summary, owner):
    record = {"summary": summary}
    for action, status in (("approve", "todo"), ("drop", "dropped"), ("backlog", "backlog")):
        args = edit_arguments(action, record, owner)
        assert args[:2] == ["-s", status]
        assert "--human" in args
        if action == "approve":
            assert args[args.index("--owner") + 1] == (
                "untestable" if owner == "untestable" else ""
            )
        elif action == "drop":
            assert args[args.index("--summary") + 1] == summary
        else:
            assert args[args.index("--owner") + 1] == ""
            assert args[args.index("--note") + 1].endswith(summary)


@given(
    questions=st.lists(st.text()),
    data=st.data(),
    missing=st.booleans(),
)
def test_answers_from_form(questions, data, missing):
    answer = st.one_of(st.text(), st.sampled_from(["", " ", "\t\n", " answer "]))
    answers = data.draw(st.lists(answer, min_size=len(questions), max_size=len(questions)))
    fields = {f"answer-{i}": answer for i, answer in enumerate(answers, 1)}
    if missing and fields:
        del fields[f"answer-{len(answers)}"]
    expected = answers if answers and not missing and all(a.strip() for a in answers) else None
    assert answers_from_form(urlencode(fields), questions) == expected
