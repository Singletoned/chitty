import shlex
import tempfile
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty import planning
from chitty.planning import (
    REQUIRED,
    check_new_record,
    check_resumed_record,
    choose_ticket,
    failure_message,
    hold_session_lock,
    read_record,
    resume_prompt,
    session_arguments,
    session_left_nothing,
    validate_record,
    waiting_count,
    worktree_arguments,
)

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


@given(
    st.integers(min_value=1),
    st.booleans(),
    st.sampled_from(["saved", "different", "missing"]),
    st.booleans(),
)
def test_restore_cwd(number, exists, result, on_branch):
    with tempfile.TemporaryDirectory() as directory:
        saved = Path(directory) / ("task-1" if on_branch else "plan-loop-task-1")
        other = Path(directory) / "other"
        task_id = f"TASK-{number}"
        calls = []
        if exists:
            saved.mkdir()

        def create(id, branch):
            calls.append((id, branch))
            if result == "saved":
                saved.mkdir()
            elif result == "different":
                other.mkdir()
            return other if result == "different" else saved

        data = {"id": task_id, "cwd": str(saved)}
        if not exists and result != "saved":
            with pytest.raises(ValueError) as exc:
                planning.restore_cwd(data, create)
            assert str(saved) in str(exc.value)
            assert str(other if result == "different" else saved) in str(exc.value)
        else:
            planning.restore_cwd(data, create)
        assert calls == ([] if exists else [(task_id, on_branch)])


@given(st.text(), st.booleans())
def test_worktree_arguments(task_id, on_branch):
    expected = (
        ["worktree", "task", task_id]
        if on_branch
        else ["worktree", "plan", "loop-" + task_id.lower()]
    )
    assert worktree_arguments(task_id, on_branch) == expected


def test_prompt_land_step():
    branch = planning.build_prompt(
        "TASK-1", "session", Path("/tmp/task-1"), Path("/tmp/record"), True
    )
    plan = planning.build_prompt("TASK-1", "session", Path("/tmp/plan"), Path("/tmp/record"), False)
    assert "do not run `chitty land`" in branch
    assert "land the plan branch with `chitty land`" in plan


@given(st.booleans(), st.text(), st.text(), st.text())
def test_session_left_nothing(record_exists, status_before, status_after, commits):
    assert session_left_nothing(record_exists, status_before, status_after, commits) == (
        not record_exists and status_before == status_after and commits == ""
    )


@given(st.sets(st.sampled_from(["id", "session", "cwd", "answers"])))
def test_check_new_record(wrong):
    record = Path("/records/TASK-1.yaml")
    data = VALID.copy()
    for key in wrong:
        data[key] = [] if key == "answers" else "changed"
    if wrong:
        with pytest.raises(ValueError) as exc:
            check_new_record(data, "TASK-1", "session", Path("/tmp/worktree"), record)
        reason = "id, session or cwd mismatch" if wrong - {"answers"} else "unexpected answers"
        assert str(exc.value) == f"Invalid record for TASK-1 at {record}: {reason}"
    else:
        check_new_record(data, "TASK-1", "session", Path("/tmp/worktree"), record)


@given(st.sets(st.sampled_from(["id", "session", "cwd", "answers"])))
def test_check_resumed_record(wrong):
    record = Path("/records/TASK-1.yaml")
    before = dict(VALID, answers=["answer"])
    after = VALID.copy()
    for key in wrong:
        after[key] = [] if key == "answers" else "changed"
    if wrong:
        with pytest.raises(ValueError) as exc:
            check_resumed_record(before, after, record)
        reason = "answers not removed" if "answers" in wrong else "id, session or cwd changed"
        assert str(exc.value) == f"Invalid record for TASK-1 at {record}: {reason}"
    else:
        check_resumed_record(before, after, record)


@given(st.text(alphabet="abc '/\"", min_size=1), st.booleans())
def test_failure_message(path, clean):
    worktree = Path("/tmp") / path.lstrip("/")
    agent = ["agent with space", "a'quote"]
    message = failure_message("TASK-1", 7, clean, worktree, agent, "session")
    assert message.startswith("TASK-1: agent exited with code 7")
    if clean:
        assert message == "TASK-1: agent exited with code 7"
    else:
        assert shlex.split(message.split("continue: ", 1)[1]) == [
            "cd",
            str(worktree),
            "&&",
            *agent,
            "--resume",
            "session",
        ]


def test_read_record_errors(tmp_path):
    record = tmp_path / "record.yaml"
    for content in (None, "broken: [", "outcome: wrong"):
        if content is not None:
            record.write_text(content)
        with pytest.raises(ValueError) as exc:
            read_record(record, "TASK-1")
        assert "TASK-1" in str(exc.value) and str(record) in str(exc.value)


@given(
    st.lists(
        st.fixed_dictionaries(
            {},
            optional={
                "owner": st.one_of(st.none(), st.text()),
                "branch": st.one_of(st.none(), st.text()),
            },
        )
    )
)
def test_choose_ticket(tickets):
    eligible = [t for t in tickets if not t.get("owner")]
    assert choose_ticket(tickets) == (eligible[0] if eligible else None)


@given(
    st.lists(
        st.fixed_dictionaries(
            {}, optional={"answers": st.lists(st.text()), "discuss": st.booleans()}
        )
    )
)
def test_waiting_count(records):
    assert waiting_count(records) == sum(
        1 for record in records if not record.get("answers") or record.get("discuss")
    )


@given(
    st.sampled_from(sorted(REQUIRED)),
    st.sampled_from(["missing", "empty", "outcome", "questions-empty", "questions-present"]),
)
def test_missing_or_invalid_record_fails_loudly(field, problem):
    """`validate_record` rejects a missing or empty field, an unknown outcome, and questions that
    disagree with the outcome.
    """
    data = VALID.copy()
    if problem == "missing":
        del data[field]
    elif problem == "empty":
        data["summary" if field == "summary" else "changes"] = ""
    elif problem == "outcome":
        data["outcome"] = "unknown"
    elif problem == "questions-empty":
        data["outcome"] = "questions"
    else:
        data["questions"] = ["Why?"]
    with pytest.raises(ValueError):
        validate_record(data)


def test_optional_field_types():
    """`validate_record` rejects a non-boolean `discuss` and non-string answers."""
    for extra in ({"discuss": 1}, {"answers": [None]}):
        data = dict(VALID, outcome="questions", questions=["q"], **extra)
        with pytest.raises(ValueError):
            validate_record(data)


@given(st.lists(st.tuples(st.text(), st.text()), min_size=1, max_size=10))
def test_prompt_order(pairs):
    """The resume prompt lists each question with its answer, in order, so the agent pairs them
    correctly.
    """
    questions, answers = zip(*pairs)
    text = resume_prompt(questions, answers)
    position = 0
    for question, answer in pairs:
        fragment = f"Question: {question}\nAnswer: {answer}"
        position = text.index(fragment, position) + len(fragment)


@given(st.integers(min_value=0, max_value=10), st.integers(min_value=0, max_value=10))
def test_answer_length_validation(questions, answers):
    """`validate_record` rejects a record whose answers do not match its questions in number."""
    if questions == answers:
        return
    data = dict(
        VALID,
        outcome="questions" if questions else "ready",
        questions=["q"] * questions,
        answers=["a"] * answers,
    )
    with pytest.raises(ValueError):
        validate_record(data)


def test_session_arguments():
    assert session_arguments(["agent", "--option"], "session", "TASK-42", "prompt") == [
        "agent",
        "--option",
        "--session-id",
        "session",
        "--name",
        "plan TASK-42",
        "-p",
        "prompt",
    ]


def test_session_lock(tmp_path):
    with hold_session_lock(tmp_path, "TASK-42") as acquired:
        assert acquired is True
        with hold_session_lock(tmp_path, "TASK-42") as second:
            assert second is False
    with hold_session_lock(tmp_path, "TASK-42") as acquired:
        assert acquired is True
