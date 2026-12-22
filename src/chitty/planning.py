"""Shared planning-loop operations."""

# pyright: basic
# Existing script functions are moved unchanged; typing can follow their integration.
# ruff: noqa: ANN001, ANN201
import fcntl
import json
import os
import re
import shlex
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from importlib.resources import files
from pathlib import Path

import yaml

from chitty import recall
from chitty.config import git_common_dir
from chitty.errors import ChittyError, NoNextTicket
from chitty.ids import TaskId
from chitty.store import Repo, dependency_reason

DETAIL_FIELDS = {"problem", "solution", "why"}
REQUIRED = {"id", "session", "cwd", "outcome", "changes", "cold_read", "questions"} | DETAIL_FIELDS
OUTCOMES = {"ready", "questions", "drop", "deferred"}
WAITING_LIMIT = 25
# A record waits for the person only while its ticket has one of these statuses.
WAITING_STATUSES = ("planning", "to-approve")
ACTIVE_STATUSES = ("planning", "cold-read")
PLAN_OWNER = "plan-loop"


def plan_commands_error(missing: list[str]) -> str:
    return (
        "Missing plan_commands: " + ", ".join(missing) + "\n"
        "Add a [plan_commands] table to chitty.toml "
        "(or [tool.chitty.plan_commands] in pyproject.toml), for example:\n\n"
        "[plan_commands]\n"
        'start = "claude --session-id {session} -p {prompt}"\n'
        'resume = "claude --resume {session} -p {prompt}"\n'
        'join = "claude --resume {session}"\n'
    )


def validate_record(data) -> None:
    """Reject malformed planning records with an actionable error."""
    if not isinstance(data, dict):
        raise ValueError("record must contain all required fields")  # noqa: TRY004
    legacy = "summary" in data and not (DETAIL_FIELDS & data.keys())
    required = (REQUIRED - DETAIL_FIELDS) | {"summary"} if legacy else REQUIRED
    if required - data.keys():
        raise ValueError("record must contain all required fields")
    if not legacy and "summary" in data:
        raise ValueError("new record must not contain summary")
    for field in required - {"questions"}:
        if not isinstance(data[field], str) or not data[field].strip():
            raise ValueError(f"record {field} must be a non-empty string")
    if data["outcome"] not in OUTCOMES:
        raise ValueError("record outcome must be ready, questions, drop or deferred")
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
    if "feedback" in data and (
        not isinstance(data["feedback"], str) or not data["feedback"].strip()
    ):
        raise ValueError("record feedback must be a non-empty string")
    if "discuss" in data and not isinstance(data["discuss"], bool):
        raise ValueError("record discuss must be a boolean")


def resume_prompt(questions, answers, feedback, record) -> str:
    parts = [f"Question: {q}\nAnswer: {a}" for q, a in zip(questions, answers)]
    if feedback:
        parts.append(f"The person sent this plan back:\n{feedback}")
    if not answers and not feedback:
        parts.append("Only rewrite the record: do not change the ticket or land anything.")
    parts.append(
        "Finish planning, then rewrite the record without `answers`, `feedback` or `summary`, "
        "with `problem`, `solution` and `why` matching the ticket as it is now."
    )
    parts.append(
        f"The record is now at `{record}`: write it there, "
        "not at any path from earlier in this session."
    )
    return "\n\n".join(parts)


def read_record(record, task_id):
    try:
        data = yaml.safe_load(record.read_text())
        validate_record(data)
        return data
    except (OSError, ValueError, yaml.YAMLError) as exc:
        raise ValueError(f"Invalid record for {task_id} at {record}: {exc}") from exc


def check_new_record(data, task_id, session, worktree, record) -> None:
    if "summary" in data:
        raise ValueError(f"Invalid record for {task_id} at {record}: unexpected summary")
    if (data["id"], data["session"], data["cwd"]) != (task_id, session, str(worktree)):
        raise ValueError(f"Invalid record for {task_id} at {record}: id, session or cwd mismatch")
    if "answers" in data:
        raise ValueError(f"Invalid record for {task_id} at {record}: unexpected answers")


def check_resumed_record(before, after, record) -> None:
    task_id = before["id"]
    if "answers" in after:
        raise ValueError(f"Invalid record for {task_id} at {record}: answers not removed")
    if "feedback" in after:
        raise ValueError(f"Invalid record for {task_id} at {record}: feedback not removed")
    if "summary" in after:
        raise ValueError(f"Invalid record for {task_id} at {record}: summary not replaced")
    if (after["id"], after["session"], after["cwd"]) != (
        task_id,
        before["session"],
        before["cwd"],
    ):
        raise ValueError(f"Invalid record for {task_id} at {record}: id, session or cwd changed")


def check_deferred_ticket(record, status, owner, reason) -> None:
    if status != "to-plan":
        raise ValueError(f"Invalid deferred record {record}: ticket must be to-plan")
    if owner is not None:
        raise ValueError(f"Invalid deferred record {record}: ticket must have no owner")
    if not reason:
        raise ValueError(
            f"Invalid deferred record {record}: ticket must have an unfinished or broken dependency"
        )


def finish_deferred(data, record, main) -> None:
    if data["outcome"] == "deferred":
        repo = Repo.open(main)
        stored = repo.find(TaskId.parse(data["id"]))
        fm = stored.task.frontmatter
        check_deferred_ticket(record, fm.status, fm.owner, dependency_reason(repo, stored))
        record.unlink()


class UnrestorableWorktree(ValueError):
    """A missing saved worktree is not a plan-loop worktree."""


def recovery_command(record: dict[str, str]) -> str | None:
    """Return a manual recovery command when the saved worktree cannot be restored."""
    saved = Path(record["cwd"])
    if saved.is_dir() or saved.name.startswith("plan-loop-"):
        return None
    return "git worktree prune && " + shlex.join(
        ["git", "worktree", "add", "-b", f"plan/recover-{record['id']}", str(saved), "main"]
    )


def restore_cwd(data, create) -> None:
    """Recreate a session's missing worktree at its saved path.

    Agents such as Claude find a session by the folder it ran in, and a ticket
    renumbered after planning keeps a worktree named after its old ID, so the
    plan worktree's name comes from the saved path, not the current ID.
    """
    saved = Path(data["cwd"])
    if saved.is_dir():
        return
    command = recovery_command(data)
    if command:
        raise UnrestorableWorktree(
            f"Cannot restore cwd: {saved} is not a plan-loop worktree. Recover it with:\n{command}"
        )
    created = create(saved.name.removeprefix("plan-"))
    if created != saved or not created.is_dir():
        raise ValueError(f"Cannot restore cwd: expected {saved}, created {created}")


def create_worktree(plan_name, env):
    result = subprocess.run(
        [str(Path(sys.executable).parent / "chitty"), "worktree", "plan", plan_name],
        cwd=main_checkout(env),
        env=env,
        check=True,
        text=True,
        stdout=subprocess.PIPE,
    )
    return Path(result.stdout.removesuffix("\n"))


def session_left_nothing(record_exists, status_before, status_after, commits):
    return not record_exists and status_before == status_after and commits == ""


def failure_message(task_id, returncode, clean, worktree, resume_command):
    message = f"{task_id}: agent exited with code {returncode}"
    if not clean:
        message += f"; continue: cd {shlex.quote(str(worktree))} && "
        message += shlex.join(resume_command)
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
    env["CHITTY_ACTOR"] = PLAN_OWNER
    return env


def plan_directory(root: Path) -> Path:
    common = git_common_dir(root)
    if common is None:
        raise ChittyError(f"Not a Git repository: {root}")
    return common / "chitty" / "plan"


def check_record_targets(directory: Path, mapping: dict[str, str]) -> None:
    for old, new in mapping.items():
        source = directory / f"{old}.yaml"
        target = directory / f"{new}.yaml"
        if source.exists() and target.exists():
            raise ChittyError(f"Cannot rename planning record {source}: {target} already exists")


def rename_records(directory: Path, mapping: dict[str, str]) -> None:
    check_record_targets(directory, mapping)
    records = [
        (source, directory / f"{new}.yaml", new, yaml.safe_load(source.read_text()))
        for old, new in mapping.items()
        if (source := directory / f"{old}.yaml").exists()
    ]
    for source, target, new, record in records:
        record["id"] = new
        target.write_text(yaml.safe_dump(record, allow_unicode=True, sort_keys=False))
        source.unlink()


def plan_command(template, session, prompt):
    values = {"{session}": session, "{prompt}": prompt}
    return [
        re.sub(r"\{(?:session|prompt)\}", lambda match: values[match.group()], word)
        for word in shlex.split(template)
    ]


def join_session(repo: Repo, task_id: str) -> int:
    from chitty.run import create_worktree as create_repo_worktree

    directory = plan_directory(repo.root)
    record = directory / f"{task_id}.yaml"
    if not task_id or Path(task_id).name != task_id or task_id in {".", ".."}:
        raise ChittyError(f"Invalid record path: {record}")
    if not record.exists():
        from chitty.model import last_agent

        try:
            task = repo.find(repo.resolve(task_id)).task
        except (ChittyError, ValueError) as error:
            raise ChittyError(f"No planning record at {record}: {error}") from error
        setting = last_agent(task, "work")
        if setting is None:
            raise ChittyError(f"{task_id} has no recorded work agent")
        if not setting.startswith("agent_commands."):
            raise ChittyError(
                f"{task_id} work used plain agent_command; no join command is available"
            )
        agent = setting.removeprefix("agent_commands.")
        command = repo.config.join_commands.get(agent)
        if command is None:
            raise ChittyError(f"Missing join_commands.{agent}")
        worktree = create_repo_worktree(repo, "task", task_id, None)
        return subprocess.run(shlex.split(command), cwd=worktree, check=False).returncode
    commands = repo.config.plan_commands
    if commands is None or commands.join is None:
        raise ChittyError(plan_commands_error(["join"]))
    env = agent_environment()
    with hold_session_lock(directory, task_id) as acquired:
        if not acquired:
            raise ChittyError(
                f"The loop is running that session: {directory / (task_id + '.lock')}"
            )
        try:
            data = read_record(record, task_id)
            main = Repo.open(main_checkout(env))
            restore_cwd(
                data,
                lambda plan_name: create_repo_worktree(main, "plan", plan_name, None),
            )
        except ValueError as error:
            raise ChittyError(str(error)) from error
        return subprocess.run(
            plan_command(commands.join, data["session"], ""), cwd=data["cwd"], env=env, check=False
        ).returncode


def needs_resume(record):
    return bool(
        record.get("answers") or record.get("feedback") or "summary" in record
    ) and not record.get("discuss")


def waiting_count(records):
    return sum(not needs_resume(record) for record in records)


def choose_ticket(tickets):
    return next(
        (
            item
            for item in tickets
            if not item.get("owner") and not item.get("branch") and not item.get("waits")
        ),
        None,
    )


def interrupted_ids(tickets, record_ids, session_ids):
    return [
        ticket["id"]
        for ticket in tickets
        if ticket["status"] in ACTIVE_STATUSES
        and ticket["id"] in session_ids
        and ticket["id"] not in record_ids
    ]


class RecallPending(Exception):
    """Unwind the planning session lock before applying a recall."""


def check_agent_recall(main, task_id) -> None:
    if recall.read_mark(main, task_id) is not None:
        raise RecallPending(task_id)


def resume_interrupted(directory, tickets, template, env, main) -> str | None:
    """Finish one session that stopped before writing its record; return its ticket."""
    record_ids = {path.stem for path in directory.glob("*.yaml")}
    session_ids = {path.stem for path in directory.glob("*.session")}
    for task_id in interrupted_ids(tickets, record_ids, session_ids):
        with hold_session_lock(directory, task_id) as acquired:
            if not acquired:
                continue
            record = directory / f"{task_id}.yaml"
            if record.exists():
                continue
            session_file = directory / f"{task_id}.session"
            if not session_file.exists():
                continue
            data = yaml.safe_load(session_file.read_text())
            restore_cwd(data, lambda plan_name: create_worktree(plan_name, env))
            prompt = (
                "The session stopped before writing its record. Finish planning and write "
                f"the record at `{record}`."
            )
            result = subprocess.run(
                plan_command(template, data["session"], prompt),
                cwd=data["cwd"],
                env=env,
                stdin=subprocess.DEVNULL,
                check=False,
            )
            check_agent_recall(main, task_id)
            result.check_returncode()
            finished = read_record(record, task_id)
            check_new_record(finished, task_id, data["session"], Path(data["cwd"]), record)
            session_file.unlink()
            finish_deferred(finished, record, main)
            return task_id
    return None


def no_ticket_message(tickets):
    if not tickets:
        return "No unowned to-plan tickets."
    entries = []
    for ticket in tickets:
        if ticket.get("owner"):
            reason = f"owner {ticket['owner']}"
        elif ticket.get("branch"):
            reason = f"branch {ticket['branch']}"
        else:
            reason = ticket["waits"]
        entries.append(f"{ticket['id']} ({reason})")
    return "No unowned to-plan tickets; skipped: " + ", ".join(entries) + "."


def resume_answered(directory, template, env, waiting_ids, main) -> str | None:
    """Resume one session the person answered; return its ticket."""
    for record in sorted(directory.glob("*.yaml"), key=lambda path: path.stat().st_mtime):
        if record.stem not in waiting_ids:
            continue
        with hold_session_lock(directory, record.stem) as acquired:
            if not acquired:
                continue
            data = read_record(record, record.stem)
            if not needs_resume(data):
                continue
            task_id = data["id"]
            try:
                restore_cwd(data, lambda plan_name: create_worktree(plan_name, env))
            except UnrestorableWorktree:
                print(
                    f"Warning: skipping {task_id}, record {record}: old worktree "
                    f"{data['cwd']} cannot be recreated automatically; recover it manually.",
                    file=sys.stderr,
                )
                continue
            result = subprocess.run(
                plan_command(
                    template,
                    data["session"],
                    resume_prompt(
                        data["questions"], data.get("answers", []), data.get("feedback"), record
                    ),
                ),
                cwd=data["cwd"],
                env=env,
                stdin=subprocess.DEVNULL,
                check=False,
            )
            check_agent_recall(main, task_id)
            result.check_returncode()
            updated = read_record(record, task_id)
            check_resumed_record(data, updated, record)
            finish_deferred(updated, record, main)
            return task_id
    return None


def main_checkout(env):
    output = subprocess.check_output(["git", "worktree", "list", "--porcelain"], text=True, env=env)
    return Path(output.splitlines()[0].removeprefix("worktree "))


def build_prompt(task_id, session, worktree, record):
    return prompt_template().format(
        id=task_id,
        session=session,
        worktree=worktree,
        record=record,
        land="and land the plan branch with `chitty land`",
    )


def prompt_template():
    return files("chitty").joinpath("plan_prompt.md").read_text()


def run_plan(repo: Repo) -> None:
    try:
        _run_plan(repo)
    except RecallPending as pending:
        from chitty.run import apply_recalls

        task_id = TaskId.parse(str(pending.args[0]))
        main = Repo.open(main_checkout(agent_environment()))
        apply_recalls(main, task_id)
        if recall.read_mark(main.root, str(task_id)) is None:
            print(f"{task_id} was recalled.")
        else:
            print(f"{task_id}: recall mark left for the next run's start.")


def validate_plan_config(repo: Repo) -> None:
    commands = repo.config.plan_commands
    missing = [
        name for name in ("start", "resume") if commands is None or getattr(commands, name) is None
    ]
    if missing:
        raise ChittyError(plan_commands_error(missing))
    assert commands is not None and commands.start is not None and commands.resume is not None
    if repo.config.cold_read_command is None:
        raise ChittyError(
            "cold_read_command is not configured. Add to chitty.toml:\n"
            '  cold_read_command = "pi -p {prompt}"'
        )


def _run_plan(repo: Repo) -> None:
    validate_plan_config(repo)
    commands = repo.config.plan_commands
    assert commands is not None and commands.start is not None and commands.resume is not None
    directory = plan_directory(repo.root)
    env = agent_environment()
    chitty = str(Path(sys.executable).parent / "chitty")
    main = main_checkout(env)

    def command(
        *args: str, capture: bool = False, capture_error: bool = False, cwd: Path = main
    ) -> str:
        return subprocess.run(
            args,
            cwd=cwd,
            env=env,
            check=True,
            text=True,
            stdout=subprocess.PIPE if capture else None,
            stderr=subprocess.PIPE if capture_error else None,
        ).stdout

    waiting_tickets = json.loads(
        command(
            chitty,
            "list",
            *(arg for status in WAITING_STATUSES for arg in ("-s", status)),
            "--json",
            capture=True,
        )
    )
    waiting_ids = {ticket["id"] for ticket in waiting_tickets}
    resumed = resume_answered(directory, commands.resume, env, waiting_ids, main)
    if resumed is not None:
        return

    interrupted = json.loads(
        command(chitty, "list", "-s", "planning", "-s", "cold-read", "--json", capture=True)
    )
    resumed = resume_interrupted(directory, interrupted, commands.resume, env, main)
    if resumed is not None:
        return

    waiting = waiting_count(
        read_record(record, record.stem)
        for record in directory.glob("*.yaml")
        if record.stem in waiting_ids
    )
    if waiting >= WAITING_LIMIT:
        raise NoNextTicket(f"Waiting limit of {WAITING_LIMIT} records reached.")

    tickets = json.loads(command(chitty, "list", "-s", "to-plan", "--json", capture=True))
    main_repo = Repo.open(main)
    for item in tickets:
        item["waits"] = dependency_reason(main_repo, main_repo.find(TaskId.parse(item["id"])))
        if item.get("branch"):
            print(f"skipped {item['id']}: has branch {item['branch']}", file=sys.stderr)
    ticket = choose_ticket(tickets)
    if ticket is None:
        raise NoNextTicket(no_ticket_message(tickets))
    task_id = ticket["id"]
    with hold_session_lock(directory, task_id) as acquired:
        if not acquired:
            raise NoNextTicket(f"{task_id} session is locked.")
        (directory / f"{task_id}.session").unlink(missing_ok=True)
        command(chitty, "edit", task_id, "-s", "planning")
        try:
            from chitty import git, locks
            from chitty.run import _remove_merged_branch, worktree_git

            branch = f"plan/loop-{task_id.lower()}"
            with locks.landing_lock(main_repo.root):
                worktree_git(main_repo.root, "prune")
                if branch in git.local_branches(main_repo.root):
                    _remove_merged_branch(main_repo, branch)
            worktree = Path(
                command(
                    chitty,
                    "worktree",
                    "plan",
                    f"loop-{task_id.lower()}",
                    capture=True,
                    capture_error=True,
                ).removesuffix("\n")
            )
        except (subprocess.CalledProcessError, ChittyError) as error:
            reason = (
                error.stderr if isinstance(error, subprocess.CalledProcessError) else str(error)
            )
            note = f"Plan loop could not prepare the worktree:\n{reason}"

            command(chitty, "edit", task_id, "-s", "blocked", "--note", note)
            return
        status_before = command(
            "git", "-C", str(worktree), "status", "--porcelain", "--ignored", capture=True
        )
        head_before = command("git", "-C", str(worktree), "rev-parse", "HEAD", capture=True).strip()
        session = str(uuid.uuid4())
        record = directory / f"{task_id}.yaml"
        record.parent.mkdir(parents=True, exist_ok=True)
        prompt = build_prompt(task_id, session, worktree, record)
        prompt += "\n\n" + command(chitty, "guide", "plan", capture=True)
        (directory / f"{task_id}.session").write_text(
            yaml.safe_dump({"session": session, "cwd": str(worktree)})
        )
        started = time.time()
        result = subprocess.run(
            plan_command(commands.start, session, prompt),
            cwd=worktree,
            env=env,
            stdin=subprocess.DEVNULL,
            check=False,
        )
        check_agent_recall(main, task_id)
        if result.returncode:
            clean = session_left_nothing(
                record.exists(),
                status_before,
                command(
                    "git", "-C", str(worktree), "status", "--porcelain", "--ignored", capture=True
                ),
                command(
                    "git", "-C", str(worktree), "rev-list", f"{head_before}..HEAD", capture=True
                ),
            )
            message = failure_message(
                task_id,
                result.returncode,
                clean,
                worktree,
                plan_command(commands.resume, session, ""),
            )
            if clean:
                command("git", "worktree", "remove", str(worktree))
                command("git", "branch", "-d", branch)
                (directory / f"{task_id}.session").unlink()
            else:
                raise ChittyError(message)
        else:
            data = read_record(record, task_id)
            check_new_record(data, task_id, session, worktree, record)
            (directory / f"{task_id}.session").unlink()
            finish_deferred(data, record, main)
            for other in record.parent.glob("*.yaml"):
                if other != record and other.stat().st_mtime >= started:
                    read_record(other, other.stem)
            return
    command(chitty, "edit", task_id, "-s", "to-plan")
    raise ChittyError(message)
