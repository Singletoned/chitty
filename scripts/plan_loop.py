#!/usr/bin/env python3
"""Plan one ticket in a separate agent session."""

import json
import os
import shlex
import subprocess
import sys
import uuid
from pathlib import Path

import yaml

AGENT_COMMAND = (
    'claude --model opus --permission-mode bypassPermissions --disallowedTools "Bash(git push *)"'
)
REQUIRED = {"id", "session", "cwd", "outcome", "summary", "changes", "cold_read", "questions"}
OUTCOMES = {"ready", "questions", "drop"}


def validate_record(data):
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


def resume_prompt(questions, answers):
    pairs = "\n\n".join(f"Question: {q}\nAnswer: {a}" for q, a in zip(questions, answers))
    return f"{pairs}\n\nFinish planning and rewrite the record without `answers`."


def read_record(record, task_id):
    try:
        data = yaml.safe_load(record.read_text())
        validate_record(data)
        return data
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise ValueError(f"Invalid record for {task_id} at {record}: {exc}") from exc


def resume_answered(main, agent, env):
    directory = main / "var" / "plan-loop"
    for record in sorted(directory.glob("*.yaml"), key=lambda path: path.stat().st_mtime):
        data = read_record(record, record.stem)
        if not data.get("answers") or data.get("discuss"):
            continue
        task_id = data["id"]
        if not Path(data["cwd"]).is_dir():
            raise ValueError(f"Missing cwd for {task_id} at {record}: {data['cwd']}")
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
        if "answers" in updated:
            raise ValueError(f"Invalid record for {task_id} at {record}: answers not removed")
        if (updated["id"], updated["session"], updated["cwd"]) != (
            task_id,
            data["session"],
            data["cwd"],
        ):
            raise ValueError(
                f"Invalid record for {task_id} at {record}: id, session or cwd changed"
            )
        return True
    return False


def run():
    env = os.environ.copy()
    bin_dir = str(Path(sys.executable).parent)
    env["PATH"] = bin_dir + os.pathsep + env.get("PATH", "")
    env["CHITTY_ACTOR"] = "plan-loop"
    chitty = str(Path(bin_dir) / "chitty")
    output = subprocess.check_output(["git", "worktree", "list", "--porcelain"], text=True, env=env)
    main = Path(output.splitlines()[0].removeprefix("worktree "))

    def command(*args, capture=False):
        return subprocess.run(
            args, cwd=main, env=env, check=True, text=True, capture_output=capture
        ).stdout

    agent = shlex.split(os.environ.get("PLAN_LOOP_AGENT_COMMAND", AGENT_COMMAND))
    if resume_answered(main, agent, env):
        return 0

    tickets = json.loads(command(chitty, "list", "-s", "to-plan", "--json", capture=True))
    ticket = next((item for item in tickets if not item.get("owner")), None)
    if ticket is None:
        print("No unowned to-plan tickets.")
        return 3
    task_id = ticket["id"]
    command(chitty, "edit", task_id, "-s", "planning", "--owner", "plan-loop")
    worktree = main / ".worktrees" / f"plan-loop-{task_id.lower()}"
    command("git", "worktree", "add", "-b", f"plan/loop-{task_id.lower()}", str(worktree), "main")
    session = str(uuid.uuid4())
    record = main / "var" / "plan-loop" / f"{task_id}.yaml"
    record.parent.mkdir(parents=True, exist_ok=True)
    prompt = (
        Path(__file__)
        .with_name("plan_loop_prompt.md")
        .read_text()
        .format(id=task_id, session=session, worktree=worktree, record=record)
    )
    prompt += "\n\n" + command(chitty, "guide", "plan", capture=True)
    subprocess.run(
        [*agent, "--session-id", session, "--name", f"plan {task_id}", "-p", prompt],
        cwd=worktree,
        env=env,
        check=True,
    )
    data = read_record(record, task_id)
    if (data["id"], data["session"], data["cwd"]) != (task_id, session, str(worktree)):
        raise ValueError(f"Invalid record for {task_id} at {record}: id, session or cwd mismatch")
    if "answers" in data:
        raise ValueError(f"Invalid record for {task_id} at {record}: unexpected answers")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] != ["run"]:
        sys.exit("Usage: plan_loop.py run")
    sys.exit(run())
