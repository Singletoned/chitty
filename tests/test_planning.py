import shlex
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from unittest.mock import patch

import pytest
import yaml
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
            patch.object(planning, "main_checkout", return_value=root),
            patch.object(planning.Repo, "open", return_value=repo),
            patch.object(
                planning.subprocess, "run", return_value=SimpleNamespace(returncode=0)
            ) as run,
        ):
            assert planning.join_session(cast(planning.Repo, repo), "TASK-1") == 0
        assert run.call_args.args[0] == [*words, "--session=" + session, session]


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
    with hold_session_lock(directory, "TASK-1"):
        result = cli.run("join", "TASK-1", exit_code=1)
        assert "running that session" in result.stderr
    result = cli.run("join", "missing", exit_code=1)
    assert str(directory / "missing.yaml") in result.stderr
    result = cli.run("join", "../bad", exit_code=1)
    assert "../bad.yaml" in result.stderr


def test_run_plan_mode_refusals(cli):
    cli.run("run", "--mode", "plan", exit_code=1)
    for options in (("--mode", "work"), ("--owner", "x"), ("--errors",), ("--ticket", "TASK-1")):
        cli.run("run", "--mode", "plan", *options, exit_code=2)
    cli.run("next", "--mode", "plan", exit_code=2)


def test_run_plan_needs_plan_commands(cli):
    result = cli.run("run", "--mode", "plan", exit_code=1)
    assert "plan_commands" in result.stderr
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


def test_run_plan_starts_and_resumes(runner):
    script = runner.tmp / "agent.py"
    script.write_text("""import pathlib, re, sys, yaml
mode, session, prompt = sys.argv[1:]
if mode == "start":
    task, cwd = re.search(r"Plan ticket (\\S+) in (.*), session ", prompt).groups()
    path = pathlib.Path(re.search(r"record to (.*); put split-off", prompt).group(1))
    record = dict(id=task, session=session, cwd=cwd, outcome="questions", summary="Summary",
                  changes="Changes", cold_read="Passed", questions=["Why?"])
else:
    path = next((pathlib.Path.cwd().parent.parent / ".git" / "chitty" / "plan").glob("*.yaml"))
    record = yaml.safe_load(path.read_text())
    assert "Answer: because" in prompt
    del record["answers"]
path.write_text(yaml.safe_dump(record))
""")
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text()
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
    assert "answers" not in yaml.safe_load(record.read_text())
    runner.run("run", "--mode", "plan", exit_code=3)


def test_session_lock(tmp_path):
    with hold_session_lock(tmp_path, "TASK-42") as acquired:
        assert acquired is True
        with hold_session_lock(tmp_path, "TASK-42") as second:
            assert second is False
    with hold_session_lock(tmp_path, "TASK-42") as acquired:
        assert acquired is True
