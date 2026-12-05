"""Shared planning-loop operations."""

# pyright: basic
# Existing script functions are moved unchanged; typing can follow their integration.
# ruff: noqa: ANN001, ANN201
import fcntl
import os
import shlex
import subprocess
import sys
from contextlib import contextmanager
from importlib.resources import files
from pathlib import Path

import yaml

AGENT_COMMAND = (
    'claude --model opus --permission-mode bypassPermissions --disallowedTools "Bash(git push *)"'
)
REQUIRED = {"id", "session", "cwd", "outcome", "summary", "changes", "cold_read", "questions"}
OUTCOMES = {"ready", "questions", "drop"}
WAITING_LIMIT = 25
# A record waits for the person only while its ticket has one of these statuses.
WAITING_STATUSES = ("planning", "to-approve")


def validate_record(data) -> None:
    """Reject malformed planning records with an actionable error."""
    if not isinstance(data, dict) or REQUIRED - data.keys():
        raise ValueError("record must contain all required fields")
    for field in REQUIRED - {"questions"}:
        if not isinstance(data[field], str) or not data[field].strip():
            raise ValueError(f"record {field} must be a non-empty string")
    if data["outcome"] not in OUTCOMES:
        raise ValueError("record outcome must be ready, questions or drop")
    questions = data["questions"]
    if not isinstance(questions, list) or any(
        not isinstance(item, str) or not item.strip() for item in questions
    ):
        raise ValueError("record questions must be a list of non-empty strings")
    if bool(questions) != (data["outcome"] == "questions"):
        raise ValueError("record questions must be non-empty only for questions outcome")
    if "answers" in data:
        answers = data["answers"]
        if (
            not isinstance(answers, list)
            or len(answers) != len(questions)
            or any(not isinstance(answer, str) for answer in answers)
        ):
            raise ValueError("record answers must be a list of strings matching questions")
    if "discuss" in data and not isinstance(data["discuss"], bool):
        raise ValueError("record discuss must be a boolean")


def resume_prompt(questions, answers) -> str:
    pairs = "\n\n".join(f"Question: {q}\nAnswer: {a}" for q, a in zip(questions, answers))
    return f"{pairs}\n\nFinish planning and rewrite the record without `answers`."


def read_record(record, task_id):
    try:
        data = yaml.safe_load(record.read_text())
        validate_record(data)
        return data
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise ValueError(f"Invalid record for {task_id} at {record}: {exc}") from exc


def check_new_record(data, task_id, session, worktree, record) -> None:
    if (data["id"], data["session"], data["cwd"]) != (task_id, session, str(worktree)):
        raise ValueError(f"Invalid record for {task_id} at {record}: id, session or cwd mismatch")
    if "answers" in data:
        raise ValueError(f"Invalid record for {task_id} at {record}: unexpected answers")


def check_resumed_record(before, after, record) -> None:
    task_id = before["id"]
    if "answers" in after:
        raise ValueError(f"Invalid record for {task_id} at {record}: answers not removed")
    if (after["id"], after["session"], after["cwd"]) != (
        task_id,
        before["session"],
        before["cwd"],
    ):
        raise ValueError(f"Invalid record for {task_id} at {record}: id, session or cwd changed")


def worktree_arguments(task_id, on_branch):
    if on_branch:
        return ["worktree", "task", task_id]
    return ["worktree", "plan", f"loop-{task_id.lower()}"]


def restore_cwd(data, create) -> None:
    saved = Path(data["cwd"])
    if saved.is_dir():
        return
    created = create(data["id"], not saved.name.startswith("plan-loop-"))
    if created != saved or not created.is_dir():
        raise ValueError(f"Cannot restore cwd: expected {saved}, created {created}")


def create_worktree(task_id, on_branch, env):
    result = subprocess.run(
        [str(Path(sys.executable).parent / "chitty"), *worktree_arguments(task_id, on_branch)],
        cwd=main_checkout(env),
        env=env,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    )
    return Path(result.stdout.removesuffix("\n"))


def session_left_nothing(record_exists, status_before, status_after, commits):
    return not record_exists and status_before == status_after and commits == ""


def failure_message(task_id, returncode, clean, worktree, agent, session):
    message = f"{task_id}: agent exited with code {returncode}"
    if not clean:
        message += f"; continue: cd {shlex.quote(str(worktree))} && "
        message += shlex.join([*agent, "--resume", session])
    return message


@contextmanager
def hold_session_lock(directory, task_id):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{task_id}.lock"
    with path.open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
        else:
            yield True


def agent_environment():
    env = os.environ.copy()
    bin_dir = str(Path(sys.executable).parent)
    env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")
    env["CHITTY_ACTOR"] = "plan-loop"
    return env


def agent_command():
    return shlex.split(os.environ.get("PLAN_LOOP_AGENT_COMMAND", AGENT_COMMAND))


def needs_resume(record):
    return bool(record.get("answers")) and not record.get("discuss")


def waiting_count(records):
    return sum(not needs_resume(record) for record in records)


def choose_ticket(tickets):
    return next((item for item in tickets if not item.get("owner")), None)


def resume_answered(main, agent, env) -> bool:
    directory = main / "var" / "plan-loop"
    for record in sorted(directory.glob("*.yaml"), key=lambda path: path.stat().st_mtime):
        with hold_session_lock(directory, record.stem) as acquired:
            if not acquired:
                continue
            data = read_record(record, record.stem)
            if not needs_resume(data):
                continue
            task_id = data["id"]
            restore_cwd(data, lambda id, branch: create_worktree(id, branch, env))
            subprocess.run(
                [
                    *agent,
                    "--resume",
                    data["session"],
                    "-p",
                    resume_prompt(data["questions"], data["answers"]),
                ],
                cwd=data["cwd"],
                env=env,
                check=True,
            )
            updated = read_record(record, task_id)
            check_resumed_record(data, updated, record)
            return True
    return False


def main_checkout(env):
    output = subprocess.check_output(["git", "worktree", "list", "--porcelain"], text=True, env=env)
    return Path(output.splitlines()[0].removeprefix("worktree "))


def session_arguments(agent, session, task_id, prompt):
    return [*agent, "--session-id", session, "--name", f"plan {task_id}", "-p", prompt]


def build_prompt(task_id, session, worktree, record, on_branch):
    land = (
        "and do not run `chitty land`: the edits stay on the ticket's branch"
        if on_branch
        else "and land the plan branch with `chitty land`"
    )
    return prompt_template().format(
        id=task_id, session=session, worktree=worktree, record=record, land=land
    )


def prompt_template():
    return files("chitty").joinpath("plan_prompt.md").read_text()
