import html
import http.client
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import threading
import tomllib
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest.mock import patch
from urllib.parse import urlencode

import pytest
import yaml
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

from chitty import locks, planning
from chitty import page as page_module
from chitty.config import PlanCommands
from chitty.errors import NO_NEXT_TICKET_EXIT, ChittyError
from chitty.ids import TaskId
from chitty.model import EPIC_GLYPH, LABEL_GLYPHS, STATUS_GLYPHS
from chitty.page import (
    answers_from_form,
    button_reply,
    feedback_from_form,
    markdown,
    page_edit,
    render_page,
    serve_port,
)
from chitty.planning import (
    REQUIRED,
    check_new_record,
    check_resumed_record,
    choose_ticket,
    failure_message,
    needs_resume,
    read_record,
    resume_prompt,
    session_left_nothing,
    validate_record,
    waiting_count,
)
from chitty.selection import BLOCKER_GLYPH

VALID = {
    "id": "TASK-1",
    "session": "session",
    "cwd": "/tmp/worktree",
    "outcome": "ready",
    "problem": "A problem.",
    "solution": "A solution.",
    "why": "A reason.",
    "changes": "No changes.",
    "cold_read": "Passed.",
    "questions": [],
}


@given(
    present=st.sets(st.integers(0, 5)),
    mapped=st.sets(st.integers(0, 5)),
    locks=st.sets(st.integers(0, 5)),
    text=st.text(max_size=30),
    collision=st.booleans(),
)
def test_rename_records(present, mapped, locks, text, collision):
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        mapping = {f"TASK-{i}": f"TASK-{i + 10}" for i in sorted(mapped)}
        for i in present:
            (directory / f"TASK-{i}.yaml").write_text(
                yaml.safe_dump({"id": f"TASK-{i}", "text": text, "nested": [i, None]})
            )
        for i in locks:
            (directory / f"TASK-{i}.lock").write_bytes(b"lock")
        movable = sorted(present & mapped)
        if collision and movable:
            (directory / f"TASK-{movable[-1] + 10}.yaml").write_text("existing: true\n")
        before = {p.name: p.read_bytes() for p in directory.iterdir()}
        if collision and movable:
            with pytest.raises(ChittyError) as exc:
                planning.rename_records(directory, mapping)
            assert f"TASK-{movable[-1]}.yaml" in str(exc.value)
            assert f"TASK-{movable[-1] + 10}.yaml" in str(exc.value)
            assert {p.name: p.read_bytes() for p in directory.iterdir()} == before
        else:
            planning.rename_records(directory, mapping)
            after = {p.name: p.read_bytes() for p in directory.iterdir()}
            assert len(after) == len(before)
            for i in movable:
                old, new = f"TASK-{i}.yaml", f"TASK-{i + 10}.yaml"
                assert old not in after
                assert yaml.safe_load(after.pop(new)) == {
                    "id": f"TASK-{i + 10}",
                    "text": text,
                    "nested": [i, None],
                }
                del before[old]
            assert after == before


def test_rename_records_reads_all_before_writing(tmp_path):
    (tmp_path / "TASK-A.yaml").write_text("id: TASK-A\n")
    (tmp_path / "TASK-B.yaml").write_text("bad: [\n")
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    with pytest.raises(yaml.YAMLError):
        planning.rename_records(tmp_path, {"TASK-A": "TASK-1", "TASK-B": "TASK-2"})
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before


@given(task_id=st.from_regex(r"TASK-[1-9][0-9]{0,8}", fullmatch=True), error=st.text(min_size=1))
def test_button_reply(task_id, error):
    expected = {
        "approve": "Approved: now `todo`",
        "drop": "Dropped",
        "backlog": "Sent to backlog",
        "answers": "Answers sent: the loop resumes it next",
        "discuss": f"Needs conversation: run `chitty join {task_id}`",
    }
    assert len(set(expected.values())) == len(expected)
    for action, text in expected.items():
        assert button_reply(action, task_id, None) == (200, text)
        assert button_reply(action, task_id, error) == (409, error)


@given(
    extra=st.dictionaries(st.text().filter(lambda key: key != "CHITTY_SERVE_PORT"), st.text()),
    value=st.one_of(
        st.none(),
        st.text(),
        st.integers(min_value=0, max_value=65535).map(str),
        st.tuples(st.integers(min_value=0, max_value=65535), st.integers(0, 20)).map(
            lambda pair: "0" * pair[1] + str(pair[0])
        ),
    ),
)
def test_serve_port(extra, value):
    if value is None:
        assert serve_port(extra) == 0
        return
    extra["CHITTY_SERVE_PORT"] = value
    digits = value.lstrip("0")
    valid = (
        bool(value)
        and value.isascii()
        and value.isdigit()
        and (len(digits) < 5 or (len(digits) == 5 and digits <= "65535"))
    )
    if valid:
        assert serve_port(extra) == int(digits or "0")
    else:
        with pytest.raises(ChittyError, match="CHITTY_SERVE_PORT"):
            serve_port(extra)


@given(
    st.integers(min_value=1),
    st.booleans(),
    st.sampled_from(["saved", "different", "missing"]),
)
def test_restore_cwd(number, exists, result):
    with tempfile.TemporaryDirectory() as directory:
        saved = Path(directory) / "plan-loop-task-1"
        other = Path(directory) / "other"
        task_id = f"TASK-{number}"
        calls = []
        if exists:
            saved.mkdir()

        def create(plan_name):
            calls.append(plan_name)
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
        expected = "loop-task-1"
        assert calls == ([] if exists else [expected])


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@example(name="a 'quoted' path")
@example(name='a "quoted" path')
@given(
    name=st.text(alphabet="abc XYZ'\"-", min_size=1, max_size=30).filter(
        lambda name: not name.startswith("plan-loop-")
    )
)
def test_recovery_command_round_trips(tmp_path, name):
    saved = tmp_path / name
    record = {"id": "TASK-1", "cwd": str(saved)}
    command = planning.recovery_command(record)
    assert command is not None
    prune, add = command.split(" && ")
    assert prune == "git worktree prune"
    assert shlex.split(add) == [
        "git",
        "worktree",
        "add",
        "-b",
        "plan/recover-TASK-1",
        str(saved),
        "main",
    ]
    saved.mkdir(exist_ok=True)
    assert planning.recovery_command(record) is None
    saved.rmdir()
    assert (
        planning.recovery_command(dict(record, cwd=str(tmp_path / ("plan-loop-" + name)))) is None
    )


def test_restore_cwd_refuses_task_worktree(tmp_path):
    calls = []
    record = {"id": "TASK-1", "cwd": str(tmp_path / "task-1")}
    with pytest.raises(ValueError, match="is not a plan-loop worktree") as exc:
        planning.restore_cwd(record, calls.append)
    command = "git worktree prune && " + shlex.join(
        ["git", "worktree", "add", "-b", "plan/recover-TASK-1", record["cwd"], "main"]
    )
    assert command == planning.recovery_command(record)
    assert command in str(exc.value)
    assert not calls


def test_resume_propagates_other_restoration_errors(tmp_path, runner):
    record = tmp_path / "TASK-1.yaml"
    record.write_text(
        yaml.safe_dump(dict(VALID, cwd=str(tmp_path / "plan-loop-task-1"), feedback="Revise"))
    )
    with (
        patch.object(planning, "create_worktree", return_value=tmp_path / "wrong"),
        pytest.raises(ValueError, match="expected .* created"),
    ):
        planning.resume_answered(tmp_path, "unused", {}, {"TASK-1"}, runner.root)


def test_prompt_land_step():
    plan = planning.build_prompt("TASK-1", "session", Path("/tmp/plan"), Path("/tmp/record"))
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


@given(st.sets(st.sampled_from(["id", "session", "cwd", "answers", "feedback", "summary"])))
def test_check_resumed_record(wrong):
    record = Path("/records/TASK-1.yaml")
    before = dict(VALID, answers=["answer"])
    after = VALID.copy()
    for key in wrong:
        after[key] = [] if key == "answers" else "changed"
    if wrong:
        with pytest.raises(ValueError) as exc:
            check_resumed_record(before, after, record)
        reason = (
            "answers not removed"
            if "answers" in wrong
            else "feedback not removed"
            if "feedback" in wrong
            else "summary not replaced"
            if "summary" in wrong
            else "id, session or cwd changed"
        )
        assert str(exc.value) == f"Invalid record for TASK-1 at {record}: {reason}"
    else:
        check_resumed_record(before, after, record)


@given(st.text(alphabet="abc '/\"", min_size=1), st.booleans())
def test_failure_message(path, clean):
    worktree = Path("/tmp") / path.lstrip("/")
    agent = ["agent with space", "a'quote"]
    message = failure_message("TASK-1", 7, clean, worktree, [*agent, "--resume", "session"])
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
                "waits": st.one_of(st.none(), st.text()),
            },
        )
    )
)
def test_choose_ticket(tickets):
    eligible = [
        t for t in tickets if not t.get("owner") and not t.get("branch") and not t.get("waits")
    ]
    assert choose_ticket(tickets) == (eligible[0] if eligible else None)


@given(
    st.lists(
        st.fixed_dictionaries(
            {"id": st.text(min_size=1)},
            optional={
                "owner": st.one_of(st.none(), st.text()),
                "branch": st.one_of(st.none(), st.text()),
                "waits": st.one_of(st.none(), st.text()),
            },
        ).filter(lambda ticket: ticket.get("owner") or ticket.get("branch") or ticket.get("waits")),
        unique_by=lambda ticket: ticket["id"],
    )
)
def test_no_ticket_message(tickets):
    entries = [
        f"{ticket['id']} (owner {ticket['owner']})"
        if ticket.get("owner")
        else f"{ticket['id']} (branch {ticket['branch']})"
        if ticket.get("branch")
        else f"{ticket['id']} ({ticket['waits']})"
        for ticket in tickets
    ]
    expected = (
        "No unowned to-plan tickets; skipped: " + ", ".join(entries) + "."
        if entries
        else "No unowned to-plan tickets."
    )
    assert planning.no_ticket_message(tickets) == expected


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
    validate_record(VALID.copy())
    data = VALID.copy()
    if problem == "missing":
        del data[field]
    elif problem == "empty":
        data[field if field not in {"questions", "outcome"} else "changes"] = ""
    elif problem == "outcome":
        data["outcome"] = "unknown"
    elif problem == "questions-empty":
        data["outcome"] = "questions"
    else:
        data["questions"] = ["Why?"]
    with pytest.raises(ValueError):
        validate_record(data)


@pytest.fixture
def legacy_record():
    record = {
        key: value for key, value in VALID.items() if key not in {"problem", "solution", "why"}
    }
    return dict(record, summary="Old summary")


def test_legacy_record_loads(legacy_record):
    validate_record(legacy_record)


def _card_html(page: str, task_id: str) -> str:
    prefix = f'<article id="{task_id}"'
    after_open = page.split(prefix, 1)[1].split(">", 1)[1]
    return after_open.split("</article>", 1)[0]


def test_legacy_record_waits_for_planner_unless_discussed(legacy_record, tmp_path):
    legacy_record["cwd"] = str(tmp_path / "plan-loop-task-1")
    tickets = {"TASK-1": {"title": "T", "status": "planning"}}
    page = render_page(
        [legacy_record], tickets, [], {f"TASK-{i}": (0, 0, False) for i in range(1, 101)}
    )
    card = _card_html(page, "TASK-1")
    assert "Waiting for the planner" in card
    assert "<button" not in card
    assert waiting_count([legacy_record]) == 0

    discussed = dict(legacy_record, discuss=True)
    page = render_page(
        [discussed], tickets, [], {f"TASK-{i}": (0, 0, False) for i in range(1, 101)}
    )
    card = _card_html(page, "TASK-1")
    assert "Waiting for the planner" not in card
    assert "<button" in card
    assert ">Summary</h3>" in card and "<p>Old summary</p>" in card
    assert waiting_count([discussed]) == 1


def test_new_record_cannot_be_legacy(legacy_record):
    with pytest.raises(ValueError, match="unexpected summary"):
        check_new_record(legacy_record, "TASK-1", "session", Path("/tmp/worktree"), Path("/record"))


@pytest.mark.parametrize("field", ["problem", "solution", "why"])
def test_partial_new_record_with_summary_is_invalid(legacy_record, field):
    with pytest.raises(ValueError):
        validate_record(dict(legacy_record, **{field: "text"}))


def test_new_record_with_summary_is_invalid():
    with pytest.raises(ValueError):
        validate_record(dict(VALID, summary="Old summary"))


def test_blank_legacy_summary_is_invalid(legacy_record):
    with pytest.raises(ValueError):
        validate_record(dict(legacy_record, summary=" "))


def test_optional_field_types():
    """`validate_record` rejects a non-boolean `discuss` and non-string answers."""
    for extra in ({"discuss": 1}, {"answers": [None]}, {"feedback": " \n"}, {"feedback": 1}):
        data = dict(VALID, outcome="questions", questions=["q"], **extra)
        with pytest.raises(ValueError):
            validate_record(data)


@given(st.lists(st.tuples(st.text(), st.text()), min_size=1, max_size=10))
def test_prompt_order(pairs):
    """The resume prompt lists each question with its answer, in order, so the agent pairs them
    correctly.
    """
    questions, answers = zip(*pairs)
    text = resume_prompt(questions, answers, None, Path("/plan/TASK-1.yaml"))
    position = 0
    for question, answer in pairs:
        fragment = f"Question: {question}\nAnswer: {answer}"
        position = text.index(fragment, position) + len(fragment)


@given(
    st.fixed_dictionaries(
        {},
        optional={
            "answers": st.lists(st.text()),
            "feedback": st.text(min_size=1),
            "summary": st.text(min_size=1),
            "discuss": st.booleans(),
        },
    )
)
@example({"summary": "Old summary"})
def test_needs_resume(record):
    assert needs_resume(record) == bool(
        (record.get("answers") or record.get("feedback") or "summary" in record)
        and not record.get("discuss")
    )


@given(st.lists(st.tuples(st.text(), st.text())), st.one_of(st.none(), st.text(min_size=1)))
def test_resume_prompt_feedback(pairs, feedback):
    text = resume_prompt(
        [q for q, _ in pairs], [a for _, a in pairs], feedback, Path("/plan/TASK-1.yaml")
    )
    for question, answer in pairs:
        assert f"Question: {question}\nAnswer: {answer}" in text
    if feedback:
        assert f"The person sent this plan back:\n{feedback}" in text
    only_rewrite = "Only rewrite the record: do not change the ticket or land anything."
    assert (only_rewrite in text) == (not pairs and not feedback)
    assert (
        "Finish planning, then rewrite the record without `answers`, `feedback` or `summary`, "
        "with `problem`, `solution` and `why` matching the ticket as it is now."
    ) in text


def test_resume_prompt_names_record_path():
    """A resumed session may remember an old record path; the prompt must name the current one."""
    record = Path("/repo/.git/chitty/plan/TASK-1.yaml")
    assert f"`{record}`" in resume_prompt([], [], None, record)


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(feedback=st.text())
def test_feedback_form_and_waiting_card(tmp_path, feedback):
    assert feedback_from_form(urlencode({"feedback": feedback})) == (feedback.strip() or None)
    assert feedback_from_form("") is None
    ticket = {"TASK-1": {"title": "T", "status": "to-approve"}}
    record = dict(VALID, feedback="revise", cwd=str(tmp_path / "plan-loop-task-1"))
    page = render_page([record], ticket, [], {f"TASK-{i}": (0, 0, False) for i in range(1, 101)})
    card = _card_html(page, "TASK-1")
    assert "Waiting for the planner" in card and "<button" not in card
    page = render_page(
        [dict(record, discuss=True)],
        ticket,
        [],
        {f"TASK-{i}": (0, 0, False) for i in range(1, 101)},
    )
    card = _card_html(page, "TASK-1")
    assert "Waiting for the planner" not in card and ">Send back</button>" in card


def test_stranded_record_shows_recovery(tmp_path):
    record = dict(VALID, feedback="revise", cwd=str(tmp_path / "task-1"))
    tickets = {"TASK-1": {"title": "T", "status": "to-approve"}}
    card = _card_html(render_page([record], tickets, [], {"TASK-1": (0, 0, False)}), "TASK-1")
    command = "git worktree prune && " + shlex.join(
        ["git", "worktree", "add", "-b", "plan/recover-TASK-1", record["cwd"], "main"]
    )
    assert html.escape(command, quote=True) in card
    assert f'data-copy="{html.escape(command, quote=True)}"' in card
    assert "Waiting for the planner" not in card


@pytest.mark.parametrize(
    "action,status", [("approve", "todo"), ("drop", "dropped"), ("backlog", "backlog")]
)
def test_page_ticket_actions(runner, action, status):
    runner.run("add", "Plan this", "-s", "to-approve", "-d", "Plan it")
    directory = runner.root / ".git" / "chitty" / "plan"
    directory.mkdir(parents=True)
    record = directory / "TASK-1.yaml"
    record.write_text(yaml.safe_dump(VALID))
    server = subprocess.Popen(
        [sys.executable, "-c", "from chitty.page import serve; serve()"],
        cwd=runner.root,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert server.stdout is not None
        port = int(server.stdout.readline().strip().rsplit(":", 1)[1].rstrip("/"))
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        connection.request("GET", "/")
        response = connection.getresponse()
        assert response.status == 200
        assert "Plan this" in response.read().decode()
        connection.request("POST", f"/tickets/TASK-1/{action}")
        response = connection.getresponse()
        assert response.status == 200, response.read().decode()
        response.read()
        assert not record.exists()
        assert runner.json("show", "TASK-1")["status"] == status
        connection.close()
    finally:
        server.terminate()
        server.wait(timeout=5)
        if server.stdout is not None:
            server.stdout.close()


def test_feedback_post(runner):
    directory = runner.root / ".git" / "chitty" / "plan"
    directory.mkdir(parents=True)
    record = directory / "TASK-1.yaml"
    record.write_text(yaml.safe_dump(dict(VALID, discuss=True)))
    server = subprocess.Popen(
        [sys.executable, "-c", "from chitty.page import serve; serve()"],
        cwd=runner.root,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert server.stdout is not None
        url = server.stdout.readline().strip()
        port = int(url.rsplit(":", 1)[1].rstrip("/"))
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
        for body, status in (("feedback=++", 400), ("feedback=+revise+", 200)):
            connection.request("POST", "/tickets/TASK-1/feedback", body)
            response = connection.getresponse()
            assert response.status == status
            response.read()
        saved = yaml.safe_load(record.read_text())
        assert saved["feedback"] == "revise"
        assert "discuss" not in saved
        connection.close()
    finally:
        server.terminate()
        server.wait(timeout=5)
        if server.stdout is not None:
            server.stdout.close()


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


@given(
    st.text(alphabet="abc '\"{}", max_size=30),
    st.text(alphabet="xyz '\"{}", max_size=30),
    st.text(alphabet="abc '\"", max_size=30),
)
def test_plan_session_command(session, prompt, extra):
    prompt += " '{session}' \"{prompt}\""
    for verb in ("start", "resume"):
        template = shlex.join(["agent", verb, "--session={session}", "{prompt}", extra])
        assert planning.plan_command(template, session, prompt) == [
            "agent",
            verb,
            "--session=" + session,
            prompt,
            extra,
        ]


@given(
    st.lists(st.text(alphabet="abc xyz'\"", max_size=20), max_size=8),
    st.text(alphabet="abc xyz'\"{}", min_size=1, max_size=30).filter(str.strip),
)
def test_join_command(words, session):
    template = shlex.join([*words, "--session={session}", "{session}"])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        directory = root / "plan"
        directory.mkdir()
        (directory / "TASK-1.yaml").write_text(
            yaml.safe_dump(dict(VALID, session=session, cwd=tmp))
        )
        repo = SimpleNamespace(
            root=root, config=SimpleNamespace(plan_commands=SimpleNamespace(join=template))
        )
        with (
            patch.object(planning, "plan_directory", return_value=directory),
            patch.object(locks, "_directory", return_value=root / "locks"),
            patch.object(planning, "main_checkout", return_value=root),
            patch.object(planning.Repo, "open", return_value=repo),
            patch.object(
                planning.subprocess, "run", return_value=SimpleNamespace(returncode=0)
            ) as run,
        ):
            assert planning.join_session(cast(planning.Repo, repo), "TASK-1") == 0
        assert run.call_args.args[0] == [*words, "--session=" + session, session]


@given(st.lists(st.sampled_from(["start", "resume", "join"]), min_size=1, unique=True))
def test_plan_commands_error(missing):
    message = planning.plan_commands_error(missing)
    before, example = message.split("\n[plan_commands]\n", 1)
    assert "chitty.toml" in before
    assert f"Missing plan_commands: {', '.join(missing)}" in before
    match = re.search(r"Missing plan_commands: ([^\n]+)", before)
    assert match is not None
    assert match.group(1).split(", ") == missing
    commands = PlanCommands.model_validate(
        tomllib.loads("[plan_commands]\n" + example)["plan_commands"]
    )
    assert commands.start and commands.resume and commands.join


def test_join_session_needs_join_command(runner):
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text()
        + '\n[plan_commands]\nstart = "true {session} {prompt}"\n'
        + 'resume = "true {session} {prompt}"\n'
    )
    directory = runner.root / ".git" / "chitty" / "plan"
    directory.mkdir(parents=True)
    (directory / "TASK-1.yaml").write_text(yaml.safe_dump(dict(VALID, cwd=str(runner.root))))
    result = runner.run("join", "TASK-1", exit_code=1)
    assert "plan_commands: join" in result.stderr
    assert "[plan_commands]" in result.stderr
    assert "chitty.toml" in result.stderr


def test_join_session_cli(runner):
    cli = runner
    config = cli.root / "chitty.toml"
    cli.run("join", "TASK-1", exit_code=1)
    config.write_text(
        config.read_text()
        + f'\n[plan_commands]\njoin = "{sys.executable} '
        + "-c 'import sys; sys.exit(7)' {session}\"\n"
    )
    directory = cli.root / ".git" / "chitty" / "plan"
    directory.mkdir(parents=True)
    record = directory / "TASK-1.yaml"
    record.write_text(yaml.safe_dump(dict(VALID, cwd=str(cli.root))))
    cli.run("join", "TASK-1", exit_code=7)
    with locks.run_lock(cli.root, "TASK-1", actor="plan-loop", mode="plan"):
        result = cli.run("join", "TASK-1", exit_code=1)
        assert "being run by process" in result.stderr
    result = cli.run("join", "missing", exit_code=1)
    assert str(directory / "missing.yaml") in result.stderr
    result = cli.run("join", "../bad", exit_code=1)
    assert "../bad.yaml" in result.stderr


def test_joined_session_locks_ticket(runner):
    runner.ticket()
    script = runner.tmp / "join-agent.py"
    script.write_text(f"""import json, subprocess, sys
chitty = {str(Path(sys.executable).parent / "chitty")!r}
show = subprocess.run([chitty, "show", "TASK-1", "--json"],
                      capture_output=True, text=True, check=True)
assert json.loads(show.stdout)["running"]["mode"] == "plan"
run = subprocess.run([chitty, "run", "--ticket", "TASK-1"], capture_output=True, text=True)
assert run.returncode == 1 and "being run by process" in run.stderr, run.stderr
""")
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text() + f'\n[plan_commands]\njoin = "{sys.executable} {script} {{session}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure join")
    directory = runner.root / ".git/chitty/plan"
    directory.mkdir(parents=True)
    (directory / "TASK-1.yaml").write_text(yaml.safe_dump(dict(VALID, cwd=str(runner.root))))
    runner.run("join", "TASK-1")
    assert runner.json("show", "TASK-1")["running"] is None


def test_run_lock_stops_join(runner):
    config = runner.root / "chitty.toml"
    config.write_text(config.read_text() + '\n[plan_commands]\njoin = "true {session}"\n')
    directory = runner.root / ".git/chitty/plan"
    directory.mkdir(parents=True)
    (directory / "TASK-1.yaml").write_text(yaml.safe_dump(dict(VALID, cwd=str(runner.root))))
    with locks.run_lock(runner.root, "TASK-1", actor="worker", mode="work"):
        result = runner.run("join", "TASK-1", exit_code=1)
    assert f"being run by process {os.getpid()}" in result.stderr


@pytest.mark.parametrize("case", ["new", "answered", "interrupted"])
def test_run_lock_stops_planning(runner, case):
    config = runner.root / "chitty.toml"
    marker = runner.tmp / "agent-ran"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "touch {marker} {{session}} {{prompt}}"\n'
        + f'resume = "touch {marker} {{session}} {{prompt}}"\n'
    )
    runner.run("add", "Plan", "-s", "to-plan" if case == "new" else "planning", "-d", "x")
    directory = runner.root / ".git/chitty/plan"
    directory.mkdir(parents=True, exist_ok=True)
    if case == "answered":
        (directory / "TASK-1.yaml").write_text(
            yaml.safe_dump(dict(VALID, cwd=str(runner.root), feedback="Revise"))
        )
    elif case == "interrupted":
        (directory / "TASK-1.session").write_text(
            yaml.safe_dump({"session": "session", "cwd": str(runner.root)})
        )
    with locks.run_lock(runner.root, "TASK-1", actor="worker", mode="work"):
        runner.run("run", "--mode", "plan", exit_code=3)
    assert not marker.exists()


def test_run_plan_mode_refusals(cli):
    cli.run("run", "--mode", "plan", exit_code=1)
    for options in (
        ("--owner", "x"),
        ("--errors",),
        ("--ticket", "TASK-1"),
        ("--agent", "x"),
        ("--", "extra"),
    ):
        for modes in ((), ("--mode", "work")):
            cli.run("run", "--mode", "plan", *modes, *options, exit_code=2)
    cli.run("next", "--mode", "plan", exit_code=2)


def configure_all_modes(runner):
    script = runner.tmp / "plan-agent.py"
    script.write_text("""import pathlib, re, sys, yaml
session, prompt = sys.argv[1:]
task, cwd = re.search(r"Plan ticket (\\S+) in (.*), session ", prompt).groups()
path = pathlib.Path(re.search(r"record to (.*); put split-off", prompt).group(1))
path.write_text(yaml.safe_dump(dict(id=task, session=session, cwd=cwd, outcome="questions",
    problem="Problem", solution="Solution", why="Why", changes="Changes",
    cold_read="Passed", questions=["Why?"])))
""")
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")


def test_run_all_modes_plans_when_queue_empty(runner):
    configure_all_modes(runner)
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    modes = ("--mode", "review", "--mode", "work", "--mode", "plan")
    runner.run("run", *modes)
    assert (runner.root / ".git/chitty/plan/TASK-1.yaml").exists()
    runner.run("run", *modes, exit_code=3)


def test_run_all_modes_works_before_planning(runner):
    configure_all_modes(runner)
    runner.write_fake(
        "subprocess.run(['chitty', 'edit', sys.argv[2], '-s', 'blocked', "
        "'--note', 'Stopped'], check=True)"
    )
    runner.run("add", "Work this", "-s", "todo", "-d", "Work it")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    runner.run("run", "--mode", "review", "--mode", "work", "--mode", "plan")
    assert runner.invocations_seen()[0][1] == "TASK-1"
    assert not list((runner.root / ".git/chitty/plan").glob("*.yaml"))
    invocations = runner.invocations_seen()
    runner.run("add", "More work", "-s", "todo", "-d", "Work it")
    runner.run("run", "--mode", "review", "--mode", "plan")
    assert runner.invocations_seen() == invocations
    assert (runner.root / ".git/chitty/plan/TASK-2.yaml").exists()


def test_run_plan_reports_skipped_owned_tickets(runner):
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + '\n[plan_commands]\nstart = "true {session} {prompt}"\n'
        + 'resume = "true {session} {prompt}"\n'
    )
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    runner.run("edit", "TASK-1", "--owner", "human")
    result = runner.run("run", "--mode", "plan", exit_code=NO_NEXT_TICKET_EXIT)
    assert "TASK-1 (owner human)" in result.stderr


def test_run_plan_skips_ticket_with_unfinished_dependencies(runner):
    configure_all_modes(runner)
    runner.run("add", "Dependency", "-s", "todo", "-d", "Work it")
    runner.run("add", "Dependent", "-s", "to-plan", "-d", "Plan it", "--depends-on", "TASK-1")
    result = runner.run("run", "--mode", "plan", exit_code=3)
    assert "TASK-2" in result.stderr and "waits on TASK-1" in result.stderr
    assert not list((runner.root / ".git/chitty/plan").glob("*.yaml"))
    dependency = next((runner.root / "chitty/tasks").glob("TASK-1--*.md"))
    dependency.write_text(dependency.read_text().replace("status: todo", "status: done"))
    runner.git("add", str(dependency))
    runner.git("commit", "-m", "finish dependency")
    runner.run("run", "--mode", "plan")
    assert (runner.root / ".git/chitty/plan/TASK-2.yaml").exists()


@pytest.mark.parametrize("modes", [("--mode", "plan"), ("--mode", "work", "--mode", "plan")])
def test_run_plan_needs_cold_read_command(runner, modes):
    marker = runner.tmp / "marker"
    script = runner.tmp / "marker.py"
    script.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    result = runner.run("run", *modes, exit_code=1)
    assert 'cold_read_command = "pi -p {prompt}"' in result.stderr
    assert "chitty.toml" in result.stderr
    assert not marker.exists()
    assert runner.json("show", "TASK-1")["status"] == "to-plan"


def test_run_work_with_plan_fallback_needs_no_cold_read_command(runner):
    runner.write_fake(
        "subprocess.run(['chitty', 'edit', sys.argv[2], '-s', 'blocked', "
        "'--note', 'Stopped'], check=True)"
    )
    runner.run("add", "Work this", "-s", "todo", "-d", "Work it")
    runner.run("run", "--mode", "work", "--mode", "plan")
    assert runner.invocations_seen()[0][1] == "TASK-1"


def test_run_plan_needs_plan_commands(cli):
    result = cli.run("run", "--mode", "plan", exit_code=1)
    assert "plan_commands" in result.stderr
    assert "[plan_commands]" in result.stderr
    assert "chitty.toml" in result.stderr
    marker = cli.root / "marker"
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text()
        + f'\n[plan_commands]\nresume = "touch {marker} {{session}} {{prompt}}"\n'
        + 'join = "touch {session}"\n'
    )
    result = cli.run("run", "--mode", "plan", exit_code=1)
    assert "start" in result.stderr
    assert not marker.exists()


@given(
    st.lists(
        st.tuples(
            st.sampled_from(["planning", "cold-read", "todo", "other"]),
            st.one_of(st.none(), st.sampled_from(["plan-loop", "other"])),
        ),
        max_size=20,
    ),
    st.sets(st.integers(0, 19)),
    st.sets(st.integers(0, 19)),
)
def test_interrupted_ids(items, recorded, saved):
    tickets = [
        {"id": f"TASK-{i}", "status": status, "owner": owner}
        for i, (status, owner) in enumerate(items)
    ]
    records = {f"TASK-{i}" for i in recorded}
    sessions = {f"TASK-{i}" for i in saved}
    expected = [
        t["id"]
        for t in tickets
        if t["status"] in ("planning", "cold-read")
        and t["id"] in sessions
        and t["id"] not in records
    ]
    assert planning.interrupted_ids(tickets, records, sessions) == expected


@given(
    status=st.sampled_from(["to-plan", "planning", "todo", "done"]),
    owner=st.one_of(st.none(), st.text()),
    reason=st.sampled_from([None, "waits on TASK-2", "missing TASK-2"]),
)
def test_check_deferred_ticket(status, owner, reason):
    record = Path("records/TASK-1.yaml")
    if status == "to-plan" and owner is None and reason is not None:
        planning.check_deferred_ticket(record, status, owner, reason)
    else:
        with pytest.raises(ValueError, match="records/TASK-1.yaml"):
            planning.check_deferred_ticket(record, status, owner, reason)


def deferred_setup(runner, path, wrong):
    runner.run("add", "Dependent", "-s", "to-plan" if path == "start" else "planning", "-d", "Plan")
    runner.run("add", "Dependency", "-s", "todo", "-d", "Work")
    directory = runner.root / ".git/chitty/plan"
    directory.mkdir(parents=True, exist_ok=True)
    record = directory / "TASK-1.yaml"
    if path == "answered":
        record.write_text(
            yaml.safe_dump(
                dict(
                    VALID,
                    cwd=str(runner.root),
                    outcome="questions",
                    questions=["Why?"],
                    answers=["Because"],
                )
            )
        )
    elif path == "interrupted":
        record.with_suffix(".session").write_text(
            yaml.safe_dump({"session": "session", "cwd": str(runner.root)})
        )
    script = runner.tmp / "defer.py"
    calls = runner.tmp / "calls"
    script.write_text(f"""import os, pathlib, re, subprocess, sys, yaml
mode, session, prompt = sys.argv[1:]
root = pathlib.Path({str(runner.root)!r})
record = pathlib.Path({str(record)!r})
calls = pathlib.Path({str(calls)!r})
with calls.open("a") as out: out.write(mode + "\\n")
if calls.read_text().count("\\n") > 1:
    record.write_text(yaml.safe_dump(dict(id="TASK-1", session=session, cwd=os.getcwd(),
        outcome="ready", problem="P", solution="S", why="W", changes="C",
        cold_read="Passed", questions=[])))
    sys.exit(0)
task = next((root / "chitty/tasks").glob("TASK-1--*.md"))
_, front, body = task.read_text().split("---", 2)
fm = yaml.safe_load(front)
fm["status"] = "planning" if {wrong!r} == "status" else "to-plan"
fm["depends_on"] = ["TASK-2"]
fm["labels"] = ["owner:person"] if {wrong!r} == "owner" else []
task.write_text("---\\n" + yaml.safe_dump(fm, sort_keys=False) + "---" + body)
if {wrong!r} == "dependency":
    dep = next((root / "chitty/tasks").glob("TASK-2--*.md"))
    dep.write_text(dep.read_text().replace("status: todo", "status: done"))
subprocess.run(["git", "add", "chitty/tasks"], cwd=root, check=True)
subprocess.run(["git", "commit", "-m", "land plan"], cwd=root, check=True)
cwd = os.getcwd()
record.write_text(yaml.safe_dump(dict(id="TASK-1", session=session, cwd=cwd,
    outcome="deferred", problem="P", solution="S", why="W", changes="C",
    cold_read="Passed", questions=[])))
if mode == "start":
    subprocess.run(["git", "worktree", "remove", "--force", cwd], cwd=root, check=True)
    subprocess.run(["git", "branch", "-D", "plan/loop-task-1"], cwd=root, check=True)
""")
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} start {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} resume {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    return record, calls


@pytest.mark.parametrize("path", ["start", "answered", "interrupted"])
def test_run_plan_deferred_outcome(runner, path):
    record, calls = deferred_setup(runner, path, None)
    runner.run("run", "--mode", "plan")
    assert not record.exists()
    runner.run("run", "--mode", "plan", exit_code=3)
    assert len(calls.read_text().splitlines()) == 1
    dependency = next((runner.root / "chitty/tasks").glob("TASK-2--*.md"))
    dependency.write_text(dependency.read_text().replace("status: todo", "status: done"))
    runner.git("add", str(dependency))
    runner.git("commit", "-m", "finish dependency")
    runner.run("run", "--mode", "plan")
    assert len(calls.read_text().splitlines()) == 2


@pytest.mark.parametrize("path", ["start", "answered", "interrupted"])
@pytest.mark.parametrize(
    "wrong,problem", [("status", "to-plan"), ("owner", "owner"), ("dependency", "dependency")]
)
def test_run_plan_deferred_outcome_refuses_wrong_ticket(runner, path, wrong, problem):
    record, _ = deferred_setup(runner, path, wrong)
    result = subprocess.run(
        [str(Path(sys.executable).parent / "chitty"), "run", "--mode", "plan"],
        cwd=runner.root,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode != 0
    assert str(record) in result.stderr and problem in result.stderr
    assert record.exists()


def test_page_shows_deferred_record(runner):
    runner.run("add", "Deferred", "-s", "planning", "-d", "Plan")
    directory = runner.root / ".git/chitty/plan"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "TASK-1.yaml").write_text(yaml.safe_dump(dict(VALID, outcome="deferred")))
    server = subprocess.Popen(
        [str(Path(sys.executable).parent / "chitty"), "serve"],
        cwd=runner.root,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert server.stdout is not None
        port = int(server.stdout.readline().strip().rsplit(":", 1)[1].rstrip("/"))
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        connection.request("GET", "/")
        response = connection.getresponse()
        assert response.status == 200
        page = response.read().decode()
        connection.close()
        assert 'title="Outcome: deferred">Deferred</span>' in page
        assert 'data-filter="deferred"' in page
        assert 'Deferred <span class="badge badge-xs badge-soft ml-0.5">1</span>' in page
    finally:
        server.terminate()
        server.wait(timeout=5)
        if server.stdout is not None:
            server.stdout.close()


def test_run_plan_resumes_interrupted_session(runner):
    directory = runner.root / ".git/chitty/plan"
    record = directory / "TASK-1.yaml"
    script = runner.tmp / "interrupted.py"
    script.write_text(f"""import os, pathlib, subprocess, sys, yaml
mode, session, prompt = sys.argv[1:]
record = pathlib.Path({str(record)!r})
if mode == 'start':
    pathlib.Path('agent-change').write_text('work')
    subprocess.run(['git', 'add', 'agent-change'], check=True)
    subprocess.run(['git', 'commit', '-m', 'agent work'], check=True)
    sys.exit(1)
saved = yaml.safe_load(record.with_suffix('.session').read_text())
assert session == saved['session'] and os.getcwd() == saved['cwd']
assert str(record) in prompt
assert not record.exists()
record.write_text(yaml.safe_dump(dict(id='TASK-1', session=session, cwd=os.getcwd(),
    outcome='ready', problem='P', solution='S', why='W', changes='C',
    cold_read='Passed', questions=[])))
""")
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} start {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} resume {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "TASK-1.session").write_text("stale")
    runner.run("run", "--mode", "plan", exit_code=1)
    saved = yaml.safe_load((directory / "TASK-1.session").read_text())
    assert saved["session"] and Path(saved["cwd"]).is_dir()
    runner.run("run", "--mode", "plan")
    assert yaml.safe_load(record.read_text())["session"] == saved["session"]
    assert not record.with_suffix(".session").exists()
    runner.run("run", "--mode", "plan", exit_code=3)


def test_resume_interrupted_skips_locked_session(runner):
    directory = runner.tmp / "sessions"
    directory.mkdir()
    (directory / "TASK-1.session").write_text("saved")
    tickets = [{"id": "TASK-1", "status": "planning"}]
    with locks.run_lock(runner.root, "TASK-1", actor="plan-loop", mode="plan"):
        assert planning.resume_interrupted(directory, tickets, "unused", {}, runner.root) is None


def test_run_plan_ignores_planning_without_session(runner):
    config = runner.root / "chitty.toml"
    marker = runner.tmp / "agent-ran"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "touch {marker} {{session}} {{prompt}}"\n'
        + f'resume = "touch {marker} {{session}} {{prompt}}"\n'
    )
    runner.run("add", "Plan this", "-s", "planning", "-d", "Plan it", "--owner", "plan-loop")
    result = runner.run("run", "--mode", "plan", exit_code=3)
    assert "TASK-1" not in result.stderr
    assert not marker.exists()


def test_run_plan_starts_and_resumes(runner):
    script = runner.tmp / "agent.py"
    script.write_text("""import pathlib, re, sys, yaml
mode, session, prompt = sys.argv[1:]
if mode == "start":
    task, cwd = re.search(r"Plan ticket (\\S+) in (.*), session ", prompt).groups()
    path = pathlib.Path(re.search(r"record to (.*); put split-off", prompt).group(1))
    record = dict(id=task, session=session, cwd=cwd, outcome="questions",
                  problem="Problem", solution="Solution", why="Why", changes="Changes",
                  cold_read="Passed", questions=["Why?"])
else:
    path = next((pathlib.Path.cwd().parent.parent / ".git" / "chitty" / "plan").glob("*.yaml"))
    record = yaml.safe_load(path.read_text())
    if "answers" in record:
        assert "Answer: because" in prompt
        del record["answers"]
    else:
        assert "The person sent this plan back:\\nrevise it" in prompt
        del record["feedback"]
path.write_text(yaml.safe_dump(record))
""")
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} start {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} resume {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    runner.run("run", "--mode", "plan")
    record = runner.root / ".git" / "chitty" / "plan" / "TASK-1.yaml"
    data = yaml.safe_load(record.read_text())
    data["answers"] = ["because"]
    record.write_text(yaml.safe_dump(data))
    runner.run("run", "--mode", "plan")
    data = yaml.safe_load(record.read_text())
    assert "answers" not in data
    data["feedback"] = "revise it"
    record.write_text(yaml.safe_dump(data))
    runner.run("run", "--mode", "plan")
    assert "feedback" not in yaml.safe_load(record.read_text())
    runner.run("run", "--mode", "plan", exit_code=3)


def test_run_plan_releases_ticket_it_planned(runner):
    """Regression test: a planned ticket must not stay owned by the plan loop."""
    script = runner.tmp / "ready.py"
    script.write_text(f"""import pathlib, re, subprocess, sys, yaml
mode, session, prompt = sys.argv[1:]
task, cwd = re.search(r"Plan ticket (\\S+) in (.*), session ", prompt).groups()
path = pathlib.Path(re.search(r"record to (.*); put split-off", prompt).group(1))
root = pathlib.Path({str(runner.root)!r})
ticket = next((root / 'chitty/tasks').glob(task + '--*.md'))
assert 'owner:plan-loop' not in ticket.read_text()
ticket.write_text(ticket.read_text().replace('status: planning', 'status: to-approve'))
subprocess.run(['git', 'commit', '-qam', 'land plan'], cwd=root, check=True)
path.write_text(yaml.safe_dump(dict(id=task, session=session, cwd=cwd, outcome='ready',
    problem='P', solution='S', why='W', changes='C', cold_read='Passed', questions=[])))
""")
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} start {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} resume {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    runner.run("run", "--mode", "plan")
    ticket = json.loads(runner.run("show", "TASK-1", "--json").stdout)
    assert (ticket["status"], ticket.get("owner")) == ("to-approve", None)
    assert not (runner.root / ".git/chitty/plan/TASK-1.session").exists()


def test_run_plan_clean_failure_removes_session(runner):
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + '\n[plan_commands]\nstart = "false {session} {prompt}"\n'
        + 'resume = "false {session} {prompt}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    runner.run("run", "--mode", "plan", exit_code=1)
    ticket = json.loads(runner.run("show", "TASK-1", "--json").stdout)
    assert (ticket["status"], ticket.get("owner")) == ("to-plan", None)
    assert not (runner.root / ".git/chitty/plan/TASK-1.session").exists()


@pytest.mark.parametrize("status", ["planning", "to-approve"])
def test_run_plan_skips_records_of_tickets_not_waiting(runner, status):
    runner.run("add", "Finished", "-s", "todo", "-d", "Finished")
    ticket = next((runner.root / "chitty/tasks").glob("TASK-1--*.md"))
    ticket.write_text(ticket.read_text().replace("status: todo", "status: done"))
    runner.run("add", "Waiting", "-s", status, "-d", "Waiting")
    directory = runner.root / ".git/chitty/plan"
    directory.mkdir(parents=True, exist_ok=True)
    old, new = directory / "TASK-1.yaml", directory / "TASK-2.yaml"
    for task_id, path in (("TASK-1", old), ("TASK-2", new)):
        path.write_text(
            yaml.safe_dump(
                dict(VALID, id=task_id, session=task_id, cwd=str(runner.root), feedback="Revise")
            )
        )
    os.utime(old, (1, 1))
    original = old.read_bytes()
    calls = runner.tmp / "calls"
    script = runner.tmp / "resume.py"
    script.write_text(
        "import pathlib, sys, yaml\n"
        f"calls = pathlib.Path({str(calls)!r})\n"
        "with calls.open('a') as out: out.write(sys.argv[1] + '\\n')\n"
        f"path = pathlib.Path({str(directory)!r}) / (sys.argv[1] + '.yaml')\n"
        "data = yaml.safe_load(path.read_text())\n"
        "del data['feedback']\n"
        "path.write_text(yaml.safe_dump(data))\n"
    )
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + '\n[plan_commands]\nstart = "unused {session} {prompt}"\n'
        + f'resume = "{sys.executable} {script} {{session}} {{prompt}}"\n'
    )
    runner.run("run", "--mode", "plan")
    assert calls.read_text() == "TASK-2\n"
    assert old.read_bytes() == original
    assert "feedback" not in yaml.safe_load(new.read_text())
    runner.run("run", "--mode", "plan", exit_code=3)
    assert calls.read_text() == "TASK-2\n"
    assert old.read_bytes() == original


def test_run_plan_skips_missing_legacy_worktree(runner):
    runner.run("add", "First", "-s", "planning", "-d", "Plan it")
    runner.run("add", "Second", "-s", "planning", "-d", "Plan it")
    directory = runner.root / ".git" / "chitty" / "plan"
    directory.mkdir(parents=True)
    old = directory / "TASK-1.yaml"
    saved = runner.root / ".worktrees" / "task-331"
    old.write_text(yaml.safe_dump(dict(VALID, cwd=str(saved), feedback="Keep this feedback")))
    original = old.read_bytes()
    new = directory / "TASK-2.yaml"
    new.write_text(
        yaml.safe_dump(dict(VALID, id="TASK-2", cwd=str(runner.root), feedback="Revise"))
    )
    os.utime(old, (1, 1))
    script = runner.tmp / "resume.py"
    script.write_text(
        "import pathlib, sys, yaml\n"
        f"path = pathlib.Path({str(new)!r})\n"
        "assert sys.argv[1] == 'session'\n"
        "data = yaml.safe_load(path.read_text())\n"
        "del data['feedback']\n"
        "path.write_text(yaml.safe_dump(data))\n"
    )
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + '\n[plan_commands]\nstart = "unused {session} {prompt}"\n'
        + f'resume = "{sys.executable} {script} {{session}} {{prompt}}"\n'
    )
    result = runner.run("run", "--mode", "plan")
    assert all(value in result.stderr for value in ("TASK-1", str(old), str(saved)))
    assert "cannot be recreated automatically" in result.stderr
    assert old.read_bytes() == original
    assert "feedback" not in yaml.safe_load(new.read_text())


def test_run_plan_skips_branch_ticket(runner):
    script = runner.tmp / "agent.py"
    script.write_text("""import pathlib, re, sys, yaml
session, prompt = sys.argv[1:]
task, cwd = re.search(r"Plan ticket (\\S+) in (.*), session ", prompt).groups()
path = pathlib.Path(re.search(r"record to (.*); put split-off", prompt).group(1))
path.write_text(yaml.safe_dump(dict(id=task, session=session, cwd=cwd, outcome="ready",
    problem="Problem", solution="Solution", why="Why", changes="Changes",
    cold_read="Passed", questions=[])))
""")
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.git("switch", "-c", "task-1")
    ticket = runner.root / "chitty/tasks/TASK-1--plan-this.md"
    ticket.parent.mkdir(parents=True, exist_ok=True)
    ticket.write_text(
        "---\ntitle: Plan this\nstatus: to-plan\ncreated: 2026-01-01\n---\n"
        "\n## Description\n\nPlan it.\n"
    )
    runner.git("add", str(ticket))
    runner.git("commit", "-m", "branch ticket")
    before = runner.git("rev-parse", "task-1").strip()
    runner.git("switch", "main")
    ticket2 = runner.root / "chitty/tasks/TASK-2--plan-another.md"
    ticket2.parent.mkdir(parents=True, exist_ok=True)
    ticket2.write_text(
        "---\ntitle: Plan another\nstatus: to-plan\ncreated: 2026-01-02\n---\n"
        "\n## Description\n\nPlan it.\n"
    )
    runner.git("add", str(ticket2))
    runner.git("commit", "-m", "main ticket")
    result = runner.run("run", "--mode", "plan")
    assert "skipped TASK-1: has branch task-1" in result.stderr
    assert (runner.root / ".git/chitty/plan/TASK-2.yaml").exists()
    assert runner.git("rev-parse", "task-1").strip() == before


def test_run_plan_blocks_unpreparable_ticket(runner):
    marker = runner.tmp / "agent-ran"
    script = runner.tmp / "agent.py"
    script.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    obstruction = runner.root / ".worktrees/plan-loop-task-1"
    obstruction.parent.mkdir(parents=True, exist_ok=True)
    obstruction.write_text("obstruction")

    runner.run("run", "--mode", "plan")
    assert not marker.exists()
    shown = runner.run("show", "TASK-1").stdout
    assert "status: blocked" in shown
    assert "owner:" not in shown
    notes = shown.split("## Notes\n", 1)[1].split("\n## ", 1)[0]
    last_note = notes.rsplit("\n### ", 1)[1]
    note_body = last_note.split("\n", 1)[1].lstrip()
    assert note_body.startswith("Plan loop could not prepare the worktree:")
    assert "already exists" in note_body


@pytest.mark.parametrize("has_worktree", [True, False])
def test_run_plan_replaces_merged_branch(runner, has_worktree):
    script = runner.tmp / "agent.py"
    script.write_text("""import pathlib, re, subprocess, sys, yaml
session, prompt = sys.argv[1:]
task, cwd = re.search(r"Plan ticket (\\S+) in (.*), session ", prompt).groups()
branch = subprocess.check_output(["git", "branch", "--show-current"], text=True).strip()
assert branch == "plan/loop-task-1"
assert pathlib.Path("later").read_text() == "later"
path = pathlib.Path(re.search(r"record to (.*); put split-off", prompt).group(1))
path.write_text(yaml.safe_dump(dict(id=task, session=session, cwd=cwd, outcome="ready",
    problem="Problem", solution="Solution", why="Why", changes="Changes",
    cold_read="Passed", questions=[])))
""")
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    runner.git("branch", "plan/loop-task-1")
    if has_worktree:
        runner.git(
            "worktree", "add", str(runner.root / ".worktrees/plan-loop-task-1"), "plan/loop-task-1"
        )
    (runner.root / "later").write_text("later")
    runner.git("add", "later")
    runner.git("commit", "-m", "later commit")
    runner.run("run", "--mode", "plan")
    assert (runner.root / ".git/chitty/plan/TASK-1.yaml").exists()
    assert "status: blocked" not in runner.run("show", "TASK-1").stdout


@pytest.mark.parametrize(
    "state, reason",
    [
        ("unmerged", "not merged"),
        ("dirty", "worktree has uncommitted changes"),
        ("locked", "locked"),
    ],
)
def test_run_plan_blocks_unpreparable_new_plan(runner, state, reason):
    marker = runner.tmp / "agent-ran"
    script = runner.tmp / "agent.py"
    script.write_text(f"from pathlib import Path\nPath({str(marker)!r}).touch()\n")
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    runner.git("branch", "plan/loop-task-1")
    worktree = runner.root / ".worktrees/plan-loop-task-1"
    runner.git("worktree", "add", str(worktree), "plan/loop-task-1")
    if state == "unmerged":
        (worktree / "new").write_text("new")
        runner.git("-C", str(worktree), "add", "new")
        runner.git("-C", str(worktree), "commit", "-m", "unmerged")
    elif state == "dirty":
        (worktree / "uncommitted").write_text("keep")
    else:
        runner.git("worktree", "lock", str(worktree))

    runner.run("run", "--mode", "plan")
    assert not marker.exists()
    shown = runner.run("show", "TASK-1").stdout
    assert "status: blocked" in shown
    assert "owner:" not in shown
    assert "Plan loop could not prepare the worktree:" in shown
    assert reason in shown
    assert "plan/loop-task-1" in runner.git("branch", "--list", "plan/loop-task-1")
    if state == "dirty":
        assert (worktree / "uncommitted").read_text() == "keep"
    runner.run("run", "--mode", "plan", exit_code=3)


@given(st.text(min_size=1).filter(lambda s: bool(s.strip())))
def test_page_shows_every_record(text):
    """The review page shows every waiting record's fields, questions and actions, in ticket ID
    order, so the person can act on each one.
    """
    records = [
        dict(
            VALID,
            id=f"TASK-{i}",
            outcome=outcome,
            problem=f"problem {i} {text}",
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
    page = render_page(records, tickets, [], {f"TASK-{i}": (0, 0, False) for i in range(1, 101)})
    assert "daisyui@" in page
    assert page.index('id="TASK-1"') < page.index('id="TASK-2"')
    assert page.index('id="TASK-2"') < page.index('id="TASK-3"')
    for record in records:
        task_id = record["id"]
        assert isinstance(task_id, str)
        card = _card_html(page, task_id)
        ticket = tickets[task_id]
        assert f"{task_id}:" in card and ticket["title"] in card
        assert f"Status: {ticket['status']}" in card
        assert f"Outcome: {record['outcome']}" in card
        for label, key in (
            ("Problem", "problem"),
            ("Solution", "solution"),
            ("Why", "why"),
            ("Changes", "changes"),
            ("Cold read", "cold_read"),
        ):
            value = record[key]
            assert isinstance(value, str)
            assert f">{label}</h3>" in card and markdown(value) in card
        for i, question in enumerate(record["questions"], 1):
            assert markdown(question) in card
            assert f'<textarea name="answer-{i}"' in card
        assert f"chitty join {task_id}" in card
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
    page = render_page(records, tickets, [], {f"TASK-{i}": (0, 0, False) for i in range(1, 101)})
    assert 'id="TASK-1"' in page
    assert 'id="TASK-2"' in page
    assert 'id="TASK-3"' not in page
    assert 'id="TASK-4"' not in page


def test_page_shows_invalid_records():
    """The review page shows an unreadable record as an escaped error with its resume command, so a
    broken record is never hidden.
    """
    page = render_page(
        [], {}, [("HUMAN-9", "record <bad>")], {f"TASK-{i}": (0, 0, False) for i in range(1, 101)}
    )
    card = _card_html(page, "HUMAN-9")
    assert "record &lt;bad&gt;" in card
    assert "chitty join HUMAN-9" in card


def test_page_empty_state():
    """The review page renders a clear empty state when no tickets are waiting."""
    page = render_page([], {}, [], {f"TASK-{i}": (0, 0, False) for i in range(1, 101)})
    assert 'data-theme="night"' in page
    assert "daisyui@5/themes.css" in page
    assert 'id="theme-toggle"' in page
    assert "Nothing waiting for review" in page
    assert "data-filter=" not in page


def test_page_full_ticket_details_and_drop_confirm():
    """The review page shows a collapsible full-ticket view with description, criteria, labels and
    dependencies (escaped), and guards Drop with a confirmation prompt.
    """
    tickets = {
        "TASK-1": {
            "title": "Add widget",
            "status": "to-approve",
            "description": "Adds `widget` with <script>bad()</script>.",
            "acceptance_criteria": [
                {"index": 1, "checked": False, "text": "Runs `chitty widget`."},
                {"index": 2, "checked": True, "text": "Passes `make check`."},
            ],
            "labels": ["epic:ui", "<tag>"],
            "depends_on": ["TASK-9"],
        },
        "TASK-2": {"title": "Minimal", "status": "planning"},
    }
    records = [VALID, dict(VALID, id="TASK-2")]
    page = render_page(records, tickets, [], {f"TASK-{i}": (0, 0, False) for i in range(1, 101)})
    full = _card_html(page, "TASK-1")
    assert "Full ticket" in full
    assert "2 criteria" in full
    assert "<code>widget</code>" in full
    assert "&lt;script&gt;bad()&lt;/script&gt;" in full
    assert "<script>bad()</script>" not in full
    assert "[ ] 1." in full and "<code>chitty widget</code>" in full
    assert "[x] 2." in full and "<code>make check</code>" in full
    assert "epic:ui" in full and "&lt;tag&gt;" in full
    assert "Depends on:" in full and "TASK-9" in full
    assert 'action="/tickets/TASK-1/drop" data-action="drop" data-confirm="Confirm drop?"' in full
    assert 'data-role="outcome-badge"' in full
    assert 'data-role="status-badge"' in full
    assert 'class="card-header ' in full
    assert 'class="card-details ' in full
    assert 'data-action="approve"' in full

    minimal = _card_html(page, "TASK-2")
    assert "Full ticket" not in minimal


def test_record_text_is_rendered_as_markdown():
    """Record text renders as Markdown with raw HTML escaped, so agent-written text reads well and
    cannot inject scripts.
    """
    question = "1. **Scope.** Keep `depends_on`?\n\n   - **A)** Drop it.\n   - **B)** Keep it."
    record = dict(
        VALID,
        id="TASK-1",
        outcome="questions",
        problem="Uses `chitty show`.\n\nSecond paragraph <script>x</script>.",
        questions=[question],
    )
    page = render_page(
        [record],
        {"TASK-1": {"title": "T", "status": "planning"}},
        [],
        {f"TASK-{i}": (0, 0, False) for i in range(1, 101)},
    )
    assert "<code>chitty show</code>" in page
    assert "<p>Second paragraph &lt;script&gt;x&lt;/script&gt;.</p>" in page
    assert "<script>x</script>" not in page
    assert "<strong>Scope.</strong> Keep <code>depends_on</code>?" in page
    assert "<li><strong>A)</strong> Drop it.</li>" in page


@given(
    problem=st.text(),
    solution=st.text(),
    why=st.text(),
    owner=st.one_of(st.none(), st.sampled_from(["", "untestable"]), st.text()),
)
def test_page_edit(problem, solution, why, owner):
    record = {"problem": problem, "solution": solution, "why": why}
    summary = f"{problem}\n\n{solution}\n\n{why}"
    for action, status in (("approve", "todo"), ("drop", "dropped"), ("backlog", "backlog")):
        edit = page_edit(action, record, owner)
        assert edit.status == status
        assert edit.human is True
        assert edit.owner == ("" if action == "backlog" else None)
        assert edit.summary == (summary if action == "drop" else None)
        assert edit.note == (
            "Sent back to backlog from planning. Planner's summary:\n\n" + summary
            if action == "backlog"
            else None
        )


def test_page_shows_problem_solution_why():
    legacy = {
        key: value for key, value in VALID.items() if key not in {"problem", "solution", "why"}
    }
    legacy.update(id="TASK-2", summary="Old summary")
    tickets = {id: {"title": "T", "status": "planning"} for id in ("TASK-1", "TASK-2")}
    page = render_page(
        [VALID, legacy], tickets, [], {f"TASK-{i}": (0, 0, False) for i in range(1, 101)}
    )
    new = _card_html(page, "TASK-1")
    old = _card_html(page, "TASK-2")
    headings = [f">{label}</h3>" for label in ("Problem", "Solution", "Why")]
    assert all(heading in new for heading in headings)
    assert new.index(headings[0]) < new.index(headings[1]) < new.index(headings[2])
    assert all(markdown(VALID[key]) in new for key in ("problem", "solution", "why"))
    assert ">Summary</h3>" in old and "<p>Old summary</p>" in old
    assert page_edit("drop", legacy, None).summary == "Old summary"
    assert page_edit("backlog", legacy, None).note == (
        "Sent back to backlog from planning. Planner's summary:\n\nOld summary"
    )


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


@given(
    numbers=st.lists(st.integers(1, 100), min_size=1, max_size=12, unique=True),
    data=st.data(),
)
def test_render_page_orders_cards_by_rank(numbers, data):
    ids = [f"TASK-{n}" for n in numbers]
    ids = list(data.draw(st.permutations(ids)))
    ranks = {
        task_id: data.draw(st.tuples(st.integers(0, 3), st.integers(0, 5), st.booleans()))
        for task_id in ids
    }
    tickets = {task_id: {"title": "T", "status": "to-approve"} for task_id in ids}
    records = [dict(VALID, id=task_id) for task_id in ids]
    page = render_page(records, tickets, [("HUMAN-1", "bad")], ranks)
    actual = re.findall(r'<article id="(TASK-[0-9]+)"', page)
    assert actual == sorted(
        ids, key=lambda task_id: (ranks[task_id][0], -ranks[task_id][1], TaskId.parse(task_id))
    )
    assert page.index('<article id="HUMAN-1"') < page.index('<article id="TASK-')


@given(
    status=st.sampled_from(list(STATUS_GLYPHS)),
    labels=st.lists(
        st.one_of(
            st.sampled_from(list(LABEL_GLYPHS)),
            st.sampled_from(["epic:TASK-1", 'epic:A&"B', "other", "owner:someone"]),
        ),
        unique=True,
    ),
    count=st.integers(min_value=0, max_value=100000),
    questions=st.booleans(),
)
def test_card_shows_glyphs(status, labels, count, questions):
    class HeadingParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.heading = False
            self.title = None
            self.glyphs = []

        def handle_starttag(self, tag, attrs):
            if tag == "h2":
                self.heading = True
            if self.heading and tag == "span":
                self.title = dict(attrs).get("title")

        def handle_data(self, data):
            if self.heading and self.title is not None:
                self.glyphs.append((data, self.title))

        def handle_endtag(self, tag):
            if tag == "span":
                self.title = None
            if tag == "h2":
                self.heading = False

    tickets = {"TASK-1": {"title": "T", "status": status, "labels": labels}}
    with patch("chitty.page.WAITING_STATUSES", set(STATUS_GLYPHS)):
        page = render_page([VALID], tickets, [], {"TASK-1": (0, count, questions)})
    parser = HeadingParser()
    parser.feed(_card_html(page, "TASK-1"))
    expected = [(STATUS_GLYPHS[status], f"Status: {status}")]
    for label, glyph in LABEL_GLYPHS.items():
        meanings = [f"Label: {label}"] if label in labels else []
        if label == "question" and questions:
            meanings.append("Open questions")
        if meanings:
            expected.append((glyph, "; ".join(meanings)))
    epics = sorted(label for label in labels if label.startswith("epic:"))
    if epics:
        expected.append((EPIC_GLYPH, "Labels: " + ", ".join(epics)))
    if count:
        expected.append((f"{BLOCKER_GLYPH}{count}", f"Tickets waiting: {count}"))
    assert parser.glyphs == expected


def test_page_requires_waiting_rank():
    with pytest.raises(KeyError):
        render_page([VALID], {"TASK-1": {"title": "T", "status": "planning"}}, [], {})


def test_serve_ranks_using_all_active_tickets(cli):
    from tests.test_list_blockers import seed_blockers

    seed_blockers(
        cli,
        [
            ("Medium", "to-approve", "medium", []),
            ("Low", "to-approve", "low", [1]),
            ("High dependent", "todo", "high", [2]),
            ("Independent", "to-approve", "medium", []),
        ],
    )
    directory = cli.root / ".git" / "chitty" / "plan"
    directory.mkdir(parents=True)
    for number in (1, 2, 4):
        (directory / f"TASK-{number}.yaml").write_text(
            yaml.safe_dump(dict(VALID, id=f"TASK-{number}"))
        )
    server = subprocess.Popen(
        [sys.executable, "-c", "from chitty.page import serve; serve()"],
        cwd=cli.root,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert server.stdout is not None
        port = int(server.stdout.readline().strip().rsplit(":", 1)[1].rstrip("/"))
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        connection.request("GET", "/")
        response = connection.getresponse()
        assert response.status == 200
        page = response.read().decode()
        assert page.index('<article id="TASK-1"') < page.index('<article id="TASK-2"')
        assert page.index('<article id="TASK-2"') < page.index('<article id="TASK-4"')
        assert "🚧2" in _card_html(page, "TASK-1")
        assert "🚧1" in _card_html(page, "TASK-2")
        connection.close()
    finally:
        server.terminate()
        server.wait(timeout=5)
        if server.stdout is not None:
            server.stdout.close()


@given(
    st.lists(
        st.tuples(
            st.sampled_from(["planning", "to-approve", "todo", "cold-read"]),
            st.booleans(),
            st.integers(0, 5),
            st.integers(0, 5),
        ),
        min_size=1,
        max_size=10,
    )
)
def test_page_shows_unrecorded_to_approve(cases):
    tickets = {
        f"TASK-{i}": {
            "title": f"Title {i}",
            "status": status,
            "description": f"Description {i}",
            "acceptance_criteria": [{"text": f"Criterion {i}"}],
        }
        for i, (status, _, _, _) in enumerate(cases, 1)
    }
    records = [
        dict(VALID, id=f"TASK-{i}") for i, (_, recorded, _, _) in enumerate(cases, 1) if recorded
    ]
    ranks = {f"TASK-{i}": (rank, count, False) for i, (_, _, rank, count) in enumerate(cases, 1)}

    class OneRequestServer(page_module.ThreadingHTTPServer):
        def serve_forever(self, poll_interval=0.5):
            self.handle_request()

    tasks = [
        SimpleNamespace(
            id=task_id,
            task=SimpleNamespace(
                frontmatter=SimpleNamespace(status=ticket["status"]), open_questions=[]
            ),
            as_dict=lambda ticket=ticket: ticket,
        )
        for task_id, ticket in tickets.items()
    ]
    facts = [SimpleNamespace(id=task_id, priority=None) for task_id in tickets]
    repo = SimpleNamespace(
        discovered_contexts=lambda: [None],
        tasks=lambda context, state: tasks,
        selection_facts=lambda: facts,
        config=SimpleNamespace(priority_names=[]),
    )
    with tempfile.TemporaryDirectory() as tmp:
        directory = Path(tmp)
        for record in records:
            (directory / f"{record['id']}.yaml").write_text(yaml.safe_dump(record))
        server_ready = threading.Event()
        servers = []

        def server_factory(address, handler):
            server = OneRequestServer(address, handler)
            servers.append(server)
            server_ready.set()
            return server

        with (
            patch.object(page_module, "main_checkout", return_value=directory),
            patch.object(page_module, "plan_directory", return_value=directory),
            patch.object(page_module.Repo, "open", return_value=repo),
            patch.object(
                page_module, "held_up", return_value={id: [None] * ranks[id][1] for id in tickets}
            ),
            patch.object(
                page_module, "effective_rank", side_effect=lambda fact, *_: ranks[fact.id][0]
            ),
            patch.object(page_module, "ThreadingHTTPServer", side_effect=server_factory),
            patch.dict(os.environ, {"CHITTY_SERVE_PORT": "0"}),
        ):
            thread = threading.Thread(target=page_module.serve)
            thread.start()
            assert server_ready.wait(timeout=10)
            connection = http.client.HTTPConnection("127.0.0.1", servers[0].server_port, timeout=10)
            try:
                connection.request("GET", "/")
                response = connection.getresponse()
                assert response.status == 200
                page = response.read().decode()
            finally:
                connection.close()
                thread.join(timeout=10)
                assert not thread.is_alive()
    expected = [
        f"TASK-{i}"
        for i, (status, recorded, _, _) in enumerate(cases, 1)
        if status == "to-approve" or (status == "planning" and recorded)
    ]
    expected.sort(key=lambda id: (ranks[id][0], -ranks[id][1], TaskId.parse(id)))
    assert re.findall(r'<article id="(TASK-[0-9]+)"', page) == expected
    for i, (status, recorded, _, _) in enumerate(cases, 1):
        if status == "to-approve" and not recorded:
            card = _card_html(page, f"TASK-{i}")
            for text in (
                f"Title {i}",
                f"Description {i}",
                f"Criterion {i}",
                ">Approve</button>",
                ">Back to backlog</button>",
                ">Drop</button>",
            ):
                assert text in card
            assert all(f'data-action="{a}"' not in card for a in ("answers", "feedback", "discuss"))


@pytest.mark.parametrize(
    "action,status", [("approve", "todo"), ("backlog", "backlog"), ("drop", "dropped")]
)
def test_unrecorded_ticket_actions(runner, action, status):
    runner.run("add", "Manual", "-s", "to-approve", "-d", "Manual plan", "--owner", "somebody")
    runner.run("add", "Settled", "-s", "todo", "-d", "Already approved", "--owner", "somebody")
    before = runner.json("show", "TASK-2")
    server = subprocess.Popen(
        [sys.executable, "-c", "from chitty.page import serve; serve()"],
        cwd=runner.root,
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert server.stdout is not None
        port = int(server.stdout.readline().strip().rsplit(":", 1)[1].rstrip("/"))
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        connection.request("GET", "/")
        response = connection.getresponse()
        assert response.status == 200
        assert "Manual plan" in _card_html(response.read().decode(), "TASK-1")
        for other in ("approve", "backlog", "drop"):
            connection.request("POST", f"/tickets/TASK-2/{other}")
            response = connection.getresponse()
            assert response.status >= 400
            response.read()
        assert runner.json("show", "TASK-2") == before
        for other in ("answers", "feedback", "discuss"):
            connection.request("POST", f"/tickets/TASK-1/{other}")
            response = connection.getresponse()
            assert response.status == 404
            response.read()
        connection.request("POST", f"/tickets/TASK-1/{action}")
        response = connection.getresponse()
        assert response.status == 200, response.read().decode()
        response.read()
        shown = runner.json("show", "TASK-1")
        assert shown["status"] == status
        if action == "backlog":
            assert not shown.get("owner")
            assert not shown.get("notes")
        if action == "drop":
            assert shown["summary"] == "Dropped from the planning page"
        connection.request("POST", f"/tickets/TASK-1/{action}")
        response = connection.getresponse()
        assert response.status >= 400
        response.read()
        connection.close()
    finally:
        server.terminate()
        server.wait(timeout=5)
        if server.stdout is not None:
            server.stdout.close()


def test_run_plan_leaves_locked_ticket(runner):
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text()
        + '\n[plan_commands]\nstart = "true {session} {prompt}"\n'
        + 'resume = "true {session} {prompt}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    directory = runner.root / ".git/chitty/plan"
    directory.mkdir(parents=True, exist_ok=True)
    session = directory / "TASK-1.session"
    session.write_text("original session")
    with locks.run_lock(runner.root, "TASK-1", actor="plan-loop", mode="plan"):
        result = runner.run("run", "--mode", "plan", exit_code=3)
    assert "session" in result.stderr.lower() and "locked" in result.stderr.lower()
    assert runner.json("show", "TASK-1")["status"] == "to-plan"
    assert session.read_text() == "original session"
    assert "plan/loop-task-1" not in runner.git("branch", "--list")
    assert not (runner.root / ".worktrees/plan-loop-task-1").exists()


def test_run_plan_holds_lock_throughout(runner):
    script = runner.tmp / "check_lock.py"
    lock = runner.root / ".git/chitty/run/TASK-1.lock"
    markers = runner.tmp / "markers"
    script.write_text(f"""import fcntl, pathlib, re, sys, yaml
mode = sys.argv[1]
with open({str(lock)!r}, "a") as stream:
    try:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        pass
    else:
        raise AssertionError("session lock is free during " + mode)
with open({str(markers)!r}, "a") as stream:
    stream.write(mode + "\\n")
if mode == "agent":
    session, prompt = sys.argv[2:]
    task, cwd = re.search(r"Plan ticket (\\S+) in (.*), session ", prompt).groups()
    path = pathlib.Path(re.search(r"record to (.*); put split-off", prompt).group(1))
    path.write_text(yaml.safe_dump(dict(id=task, session=session, cwd=cwd,
        outcome="questions", problem="P", solution="S", why="W", changes="C",
        cold_read="Passed", questions=["Why?"])))
""")
    config = runner.root / "chitty.toml"
    config.write_text(
        'cold_read_command = "true {prompt}"\n'
        + config.read_text().replace('setup = "true"', f'setup = "{sys.executable} {script} setup"')
        + f'\n[plan_commands]\nstart = "{sys.executable} {script} agent {{session}} {{prompt}}"\n'
        + f'resume = "{sys.executable} {script} agent {{session}} {{prompt}}"\n'
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure planning")
    runner.run("add", "Plan this", "-s", "to-plan", "-d", "Plan it")
    runner.run("run", "--mode", "plan")
    assert markers.read_text().splitlines() == ["setup", "agent"]
