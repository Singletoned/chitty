"""Local planning page."""

import html
import json
import os
import subprocess
import sys
from collections.abc import Mapping
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote, urlsplit

import yaml
from markdown_it import MarkdownIt

from chitty.errors import ChittyError
from chitty.planning import (
    WAITING_STATUSES,
    main_checkout,  # pyright: ignore[reportUnknownVariableType]
    needs_resume,  # pyright: ignore[reportUnknownVariableType]
    plan_directory,  # pyright: ignore[reportUnknownVariableType]
    read_record,  # pyright: ignore[reportUnknownVariableType]
)

# CommonMark with raw HTML escaped: records are written by agents.
MARKDOWN = MarkdownIt("commonmark", {"html": False})


def markdown(text: str) -> str:
    """Render an agent's Markdown record text as HTML."""
    return MARKDOWN.render(text)


def render_page(records: list[Any], tickets: dict[str, Any], invalid: list[tuple[str, str]]) -> str:
    """Render waiting records, and (ID, error) pairs for records that failed to load."""
    escape = html.escape
    cards = [
        f'<article id="{escape(task_id, quote=True)}"><h2>{escape(task_id)}: invalid record</h2>'
        f"<p>{escape(error)}</p>"
        f"<p>Resume: <code>chitty join {escape(task_id)}</code></p></article>"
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
        details = (
            [("Summary", "summary")]
            if "summary" in record
            else [("Problem", "problem"), ("Solution", "solution"), ("Why", "why")]
        )
        fields = "".join(
            f"<h3>{label}</h3>{markdown(record[key])}"
            for label, key in [
                ("Outcome", "outcome"),
                *details,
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
        actions = (
            "<p>Waiting for the planner</p>"
            if needs_resume(record)
            else (
                f'{answers}{approve}<form method="post" action="{path}/feedback">'
                '<label>Feedback<textarea name="feedback" required></textarea></label>'
                "<button>Send back</button></form>"
                f'<form method="post" action="{path}/backlog">'
                "<button>Back to backlog</button></form>"
                f'<form method="post" action="{path}/drop">'
                "<button>Drop</button></form>"
                f'<form method="post" action="{path}/discuss">'
                "<button>Needs conversation</button></form>"
            )
        )
        cards.append(
            f'<article id="{escape(task_id, quote=True)}"><h2>{escape(task_id)}: '
            f"{escape(ticket['title'])}</h2><p>Status: {escape(ticket['status'])}</p>{fields}"
            f"<p>Resume: <code>chitty join {escape(task_id)}</code></p>{actions}"
            '<p class="reply" role="status"></p></article>'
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
        "</head><body><h1>Planning</h1>"
        + "".join(cards)
        + """
        <script>
        document.querySelectorAll('article form').forEach(form => {
          form.addEventListener('submit', async event => {
            event.preventDefault();
            const card = form.closest('article');
            const buttons = card.querySelectorAll('button');
            const reply = card.querySelector('.reply');
            const body = new URLSearchParams(new FormData(form));
            buttons.forEach(button => { button.disabled = true; });
            reply.textContent = form.querySelector('button').textContent + '…';
            try {
              const response = await fetch(form.action, {method: 'POST', body});
              reply.textContent = (await response.text()).replace(/\\s+/g, ' ').trim();
              if (!response.ok) buttons.forEach(button => { button.disabled = false; });
            } catch (error) {
              reply.textContent = String(error);
              buttons.forEach(button => { button.disabled = false; });
            }
          });
        });
        </script></body></html>"""
    )


def button_reply(action: str, task_id: str, error: str | None) -> tuple[int, str]:
    if error is not None:
        return 409, error
    return 200, {
        "approve": "Approved: now `todo`",
        "drop": "Dropped",
        "backlog": "Sent to backlog",
        "answers": "Answers sent: the loop resumes it next",
        "feedback": "Feedback sent: the loop resumes it next",
        "discuss": f"Needs conversation: run `chitty join {task_id}`",
    }[action]


def edit_arguments(action: str, record: dict[str, Any], owner: str | None) -> list[str]:
    if action == "approve":
        return ["-s", "todo", "--owner", "untestable" if owner == "untestable" else "", "--human"]
    if action not in {"drop", "backlog"}:
        raise ValueError(f"Unknown edit action: {action}")
    summary = (
        record["summary"]
        if "summary" in record
        else "\n\n".join(record[key] for key in ("problem", "solution", "why"))
    )
    if action == "drop":
        return ["-s", "dropped", "--summary", summary, "--human"]
    return [
        "-s",
        "backlog",
        "--owner",
        "",
        "--note",
        "Sent back to backlog from planning. Planner's summary:\n\n" + summary,
        "--human",
    ]


def answers_from_form(body: str, questions: list[str]) -> list[str] | None:
    fields = parse_qs(body, keep_blank_values=True)
    answers = [fields.get(f"answer-{i}", [""])[0] for i in range(1, len(questions) + 1)]
    return answers if answers and all(answer.strip() for answer in answers) else None


def feedback_from_form(body: str) -> str | None:
    feedback = parse_qs(body, keep_blank_values=True).get("feedback", [""])[0].strip()
    return feedback or None


def serve_port(environ: Mapping[str, str]) -> int:
    value = environ.get("CHITTY_SERVE_PORT")
    if value is None:
        return 0
    digits = value.lstrip("0")
    if not value or not value.isascii() or not value.isdigit() or len(digits) > 5:
        raise ChittyError("CHITTY_SERVE_PORT must be ASCII digits from 0 to 65535")
    port = int(digits or "0")
    if port > 65535:
        raise ChittyError("CHITTY_SERVE_PORT must be ASCII digits from 0 to 65535")
    return port


def serve() -> None:
    env = os.environ.copy()
    port = serve_port(env)
    main = main_checkout(env)
    directory = plan_directory(main)
    chitty = str(Path(sys.executable).parent / "chitty")

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status: int, body: str, content_type: str = "text/plain") -> None:
            self.send_response(status)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode())

        def chitty_command(self, *args: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [chitty, *args], cwd=main, env=env, text=True, capture_output=True, check=False
            )

        def do_GET(self) -> None:
            if self.path != "/":
                self.reply(404, "Not found")
                return
            records: list[Any] = []
            invalid: list[tuple[str, str]] = []
            for path in sorted(directory.glob("*.yaml")):
                try:
                    records.append(read_record(path, path.stem))
                except ValueError as exc:
                    invalid.append((path.stem, str(exc)))
            # One list call: a show per record took about a second each.
            status_options = [option for status in WAITING_STATUSES for option in ("-s", status)]
            result = self.chitty_command("list", *status_options, "--json")
            if result.returncode:
                self.reply(409, result.stderr or result.stdout)
                return
            tickets = {ticket["id"]: ticket for ticket in json.loads(result.stdout)}
            self.reply(200, render_page(records, tickets, invalid), "text/html")

        def do_POST(self) -> None:
            parts = urlsplit(self.path).path.split("/")
            if (
                len(parts) != 4
                or parts[1] != "tickets"
                or parts[3] not in {"approve", "drop", "backlog", "answers", "feedback", "discuss"}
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
                    self.reply(*button_reply(action, task_id, result.stderr or result.stdout))
                    return
                shown = json.loads(result.stdout)
                if shown["status"] != "to-approve":
                    self.reply(*button_reply(action, task_id, "Ticket is not to-approve"))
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
                elif action == "feedback":
                    length = int(self.headers.get("Content-Length", "0"))
                    feedback = feedback_from_form(self.rfile.read(length).decode())
                    if feedback is None:
                        self.reply(400, "Feedback is required")
                        return
                    record["feedback"] = feedback
                    record.pop("discuss", None)
                else:
                    record["discuss"] = True
                path.write_text(yaml.safe_dump(record, allow_unicode=True, sort_keys=False))
                result = None
            if result is not None:
                if result.returncode:
                    self.reply(*button_reply(action, task_id, result.stderr or result.stdout))
                    return
                path.unlink()
            self.reply(*button_reply(action, task_id, None))

    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()
