#!/usr/bin/env python3
"""Plan tickets in separate agent sessions.

Run only one loop at a time: loops share an actor and can race to claim tickets.
"""

import html
import json
import os
import subprocess
import sys
import time
import uuid
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

import yaml
from markdown_it import MarkdownIt

from chitty.planning import (
    WAITING_LIMIT,
    WAITING_STATUSES,
    agent_command,
    agent_environment,
    build_prompt,
    check_new_record,
    choose_ticket,
    create_worktree,
    failure_message,
    hold_session_lock,
    main_checkout,
    read_record,
    restore_cwd,
    resume_answered,
    session_arguments,
    session_left_nothing,
    waiting_count,
    worktree_arguments,
)

# CommonMark with raw HTML escaped: records are written by agents.
MARKDOWN = MarkdownIt("commonmark", {"html": False})


def markdown(text):
    """Render an agent's Markdown record text as HTML."""
    return MARKDOWN.render(text)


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
