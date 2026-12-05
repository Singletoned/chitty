#!/usr/bin/env python3
"""Plan tickets in separate agent sessions.

Run only one loop at a time: loops share an actor and can race to claim tickets.
"""

import fcntl
import html
import json
import os
import shlex
import subprocess
import sys
import time
import uuid
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

import yaml
from markdown_it import MarkdownIt

AGENT_COMMAND = (
    'claude --model opus --permission-mode bypassPermissions --disallowedTools "Bash(git push *)"'
)
REQUIRED = {"id", "session", "cwd", "outcome", "summary", "changes", "cold_read", "questions"}
OUTCOMES = {"ready", "questions", "drop"}
WAITING_LIMIT = 25
# A record waits for the person only while its ticket has one of these statuses.
WAITING_STATUSES = ("planning", "to-approve")
# CommonMark with raw HTML escaped: records are written by agents.
MARKDOWN = MarkdownIt("commonmark", {"html": False})


def markdown(text):
    """Render an agent's Markdown record text as HTML."""
    return MARKDOWN.render(text)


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


def check_new_record(data, task_id, session, worktree, record):
    if (data["id"], data["session"], data["cwd"]) != (task_id, session, str(worktree)):
        raise ValueError(f"Invalid record for {task_id} at {record}: id, session or cwd mismatch")
    if "answers" in data:
        raise ValueError(f"Invalid record for {task_id} at {record}: unexpected answers")


def check_resumed_record(before, after, record):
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


def restore_cwd(data, create):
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


def resume(task_id):
    if not task_id or Path(task_id).name != task_id or task_id in {".", ".."}:
        raise ValueError(f"Invalid ticket ID: {task_id}")
    env = agent_environment()
    directory = main_checkout(env) / "var" / "plan-loop"
    record = directory / f"{task_id}.yaml"
    with hold_session_lock(directory, task_id) as acquired:
        if not acquired:
            sys.exit(f"The loop is running that session: {directory / (task_id + '.lock')}")
        data = read_record(record, task_id)
        restore_cwd(data, lambda id, branch: create_worktree(id, branch, env))
        return subprocess.run(
            [*agent_command(), "--resume", data["session"]], cwd=data["cwd"], env=env, check=False
        ).returncode


def needs_resume(record):
    return bool(record.get("answers")) and not record.get("discuss")


def waiting_count(records):
    return sum(not needs_resume(record) for record in records)


def choose_ticket(tickets):
    return next((item for item in tickets if not item.get("owner")), None)


def resume_answered(main, agent, env):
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
    return (
        Path(__file__)
        .with_name("plan_loop_prompt.md")
        .read_text()
        .format(id=task_id, session=session, worktree=worktree, record=record, land=land)
    )


def run():
    env = agent_environment()
    chitty = str(Path(sys.executable).parent / "chitty")
    main = main_checkout(env)

    def command(*args, capture=False, cwd=main):
        return subprocess.run(
            args,
            cwd=cwd,
            env=env,
            check=True,
            text=True,
            stdout=subprocess.PIPE if capture else None,
        ).stdout

    agent = agent_command()
    if resume_answered(main, agent, env):
        return 0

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
    directory = main / "var" / "plan-loop"
    waiting = waiting_count(
        read_record(record, record.stem)
        for record in directory.glob("*.yaml")
        if record.stem in waiting_ids
    )
    if waiting >= WAITING_LIMIT:
        print(f"Waiting limit of {WAITING_LIMIT} records reached.")
        return 3

    tickets = json.loads(command(chitty, "list", "-s", "to-plan", "--json", capture=True))
    ticket = choose_ticket(tickets)
    if ticket is None:
        print("No unowned to-plan tickets.")
        return 3
    task_id = ticket["id"]
    on_branch = bool(ticket.get("branch"))
    if not on_branch:
        command(chitty, "edit", task_id, "-s", "planning", "--owner", "plan-loop")
    worktree = Path(
        command(chitty, *worktree_arguments(task_id, on_branch), capture=True).removesuffix("\n")
    )
    if on_branch:
        command(chitty, "edit", task_id, "-s", "planning", "--owner", "plan-loop", cwd=worktree)
    branch = f"plan/loop-{task_id.lower()}"
    status_before = command(
        "git", "-C", str(worktree), "status", "--porcelain", "--ignored", capture=True
    )
    head_before = command("git", "-C", str(worktree), "rev-parse", "HEAD", capture=True).strip()
    session = str(uuid.uuid4())
    record = main / "var" / "plan-loop" / f"{task_id}.yaml"
    record.parent.mkdir(parents=True, exist_ok=True)
    prompt = build_prompt(task_id, session, worktree, record, on_branch)
    prompt += "\n\n" + command(chitty, "guide", "plan", capture=True)
    with hold_session_lock(record.parent, task_id) as acquired:
        if not acquired:
            raise RuntimeError(f"Session is locked: {record.parent / (task_id + '.lock')}")
        started = time.time()
        result = subprocess.run(
            session_arguments(agent, session, task_id, prompt),
            cwd=worktree,
            env=env,
            check=False,
        )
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
            message = failure_message(task_id, result.returncode, clean, worktree, agent, session)
            if clean:
                if on_branch:
                    command(chitty, "edit", task_id, "-s", "to-plan", "--owner", "", cwd=worktree)
                else:
                    command("git", "worktree", "remove", str(worktree))
                    command("git", "branch", "-d", branch)
                    command(chitty, "edit", task_id, "-s", "to-plan", "--owner", "")
            print(message, file=sys.stderr)
            return 1
        data = read_record(record, task_id)
        check_new_record(data, task_id, session, worktree, record)
        for other in record.parent.glob("*.yaml"):
            if other != record and other.stat().st_mtime >= started:
                read_record(other, other.stem)
    return 0


def render_page(records, tickets, invalid):
    """Render waiting records, and (ID, error) pairs for records that failed to load."""
    escape = html.escape
    cards = [
        f'<article id="{escape(task_id, quote=True)}"><h2>{escape(task_id)}: invalid record</h2>'
        f"<p>{escape(error)}</p>"
        f"<p>Resume: <code>scripts/plan_loop.py resume {escape(task_id)}</code></p></article>"
        for task_id, error in invalid
    ]
    waiting = [
        r for r in records if r["id"] in tickets and tickets[r["id"]]["status"] in WAITING_STATUSES
    ]
    for record in sorted(
        waiting, key=lambda r: (["questions", "ready", "drop"].index(r["outcome"]), r["id"])
    ):
        task_id = record["id"]
        ticket = tickets[task_id]
        path = "/tickets/" + quote(task_id, safe="")
        fields = "".join(
            f"<h3>{label}</h3>{markdown(record[key])}"
            for label, key in [
                ("Outcome", "outcome"),
                ("Summary", "summary"),
                ("Changes", "changes"),
                ("Cold read", "cold_read"),
            ]
        )
        questions = "".join(
            f'<label>{markdown(question)}<textarea name="answer-{i}" required></textarea></label>'
            for i, question in enumerate(record["questions"], 1)
        )
        answers = (
            (
                f'<form method="post" action="{path}/answers">{questions}'
                "<button>Send answers</button></form>"
            )
            if questions
            else ""
        )
        approve = (
            f'<form method="post" action="{path}/approve"><button>Approve</button></form>'
            if ticket["status"] == "to-approve"
            else ""
        )
        cards.append(
            f'<article id="{escape(task_id, quote=True)}"><h2>{escape(task_id)}: '
            f"{escape(ticket['title'])}</h2><p>Status: {escape(ticket['status'])}</p>{fields}"
            f"<p>Resume: <code>scripts/plan_loop.py resume {escape(task_id)}</code></p>"
            f'{answers}{approve}<form method="post" action="{path}/backlog">'
            "<button>Back to backlog</button></form>"
            f'<form method="post" action="{path}/drop">'
            "<button>Drop</button></form>"
            f'<form method="post" action="{path}/discuss">'
            "<button>Needs conversation</button></form></article>"
        )
    return (
        '<!doctype html><html><head><meta name="viewport" '
        'content="width=device-width, initial-scale=1">'
        "<title>Planning</title><style>"
        "body{font:1rem sans-serif;max-width:60rem;margin:auto;padding:1rem}"
        "article{border:1px solid #999;padding:1rem;margin:1rem 0;overflow-wrap:anywhere}"
        "h3{font-size:1rem;margin:1rem 0 .25rem}label{display:block;margin-top:1rem}"
        "code{background:#eee;padding:0 .2em}"
        "textarea{display:block;width:100%;box-sizing:border-box}form{margin:.5rem 0}</style>"
        "</head><body><h1>Planning</h1>" + "".join(cards) + "</body></html>"
    )


def edit_arguments(action, record, owner):
    if action == "approve":
        return ["-s", "todo", "--owner", "untestable" if owner == "untestable" else "", "--human"]
    if action == "drop":
        return ["-s", "dropped", "--summary", record["summary"], "--human"]
    if action == "backlog":
        return [
            "-s",
            "backlog",
            "--owner",
            "",
            "--note",
            "Sent back to backlog from planning. Planner's summary:\n\n" + record["summary"],
            "--human",
        ]
    raise ValueError(f"Unknown edit action: {action}")


def answers_from_form(body, questions):
    fields = parse_qs(body, keep_blank_values=True)
    answers = [fields.get(f"answer-{i}", [""])[0] for i in range(1, len(questions) + 1)]
    return answers if answers and all(answer.strip() for answer in answers) else None


def serve():
    env = os.environ.copy()
    main = main_checkout(env)
    directory = main / "var" / "plan-loop"
    chitty = str(Path(sys.executable).parent / "chitty")

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, body):
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode())

        def chitty_command(self, *args):
            return subprocess.run(
                [chitty, *args], cwd=main, env=env, text=True, capture_output=True, check=False
            )

        def do_GET(self):
            if self.path != "/":
                self.reply(404, "Not found")
                return
            records, invalid = [], []
            for path in sorted(directory.glob("*.yaml")):
                try:
                    records.append(read_record(path, path.stem))
                except ValueError as exc:
                    invalid.append((path.stem, str(exc)))
            # One list call: a show per record took about a second each.
            status_options = [option for status in WAITING_STATUSES for option in ("-s", status)]
            result = self.chitty_command("list", *status_options, "--json")
            if result.returncode:
                self.reply(409, html.escape(result.stderr or result.stdout))
                return
            tickets = {ticket["id"]: ticket for ticket in json.loads(result.stdout)}
            self.reply(200, render_page(records, tickets, invalid))

        def do_POST(self):
            parts = urlsplit(self.path).path.split("/")
            if (
                len(parts) != 4
                or parts[1] != "tickets"
                or parts[3] not in {"approve", "drop", "backlog", "answers", "discuss"}
            ):
                self.reply(404, "Not found")
                return
            task_id, action = parts[2:]
            if (
                not task_id
                or Path(task_id).name != task_id
                or not (directory / f"{task_id}.yaml").is_file()
            ):
                self.reply(404, "Not found")
                return
            path = directory / f"{task_id}.yaml"
            record = read_record(path, task_id)
            if action == "approve":
                result = self.chitty_command("show", task_id, "--json")
                if result.returncode:
                    self.reply(409, html.escape(result.stderr or result.stdout))
                    return
                shown = json.loads(result.stdout)
                if shown["status"] != "to-approve":
                    self.reply(409, "Ticket is not to-approve")
                    return
                result = self.chitty_command(
                    "edit", task_id, *edit_arguments(action, record, shown["owner"])
                )
            elif action in {"drop", "backlog"}:
                result = self.chitty_command("edit", task_id, *edit_arguments(action, record, None))
            else:
                if action == "answers":
                    length = int(self.headers.get("Content-Length", "0"))
                    answers = answers_from_form(
                        self.rfile.read(length).decode(), record["questions"]
                    )
                    if answers is None:
                        self.reply(400, "Every question needs an answer")
                        return
                    record["answers"] = answers
                else:
                    record["discuss"] = True
                path.write_text(yaml.safe_dump(record, allow_unicode=True, sort_keys=False))
                result = None
            if result is not None:
                if result.returncode:
                    self.reply(409, html.escape(result.stderr or result.stdout))
                    return
                path.unlink()
            self.send_response(303)
            self.send_header("Location", "/#" + quote(task_id, safe=""))
            self.end_headers()

    port = int(os.environ.get("PLAN_LOOP_PORT", "0"))
    with HTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    if sys.argv[1:] in (["run"], ["run", "--loop"]):
        while True:
            result = run()
            if result or sys.argv[1:] == ["run"]:
                sys.exit(result)
    if len(sys.argv) == 3 and sys.argv[1] == "resume":
        sys.exit(resume(sys.argv[2]))
    if sys.argv[1:] == ["serve"]:
        serve()
    else:
        sys.exit("Usage: plan_loop.py run [--loop]|serve|resume ID")
