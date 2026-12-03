import fcntl
import json
import os
import shlex
import subprocess
import sys
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import pytest
import yaml
from hypothesis import given
from hypothesis import strategies as st

from scripts.plan_loop import (
    REQUIRED,
    WAITING_LIMIT,
    markdown,
    render_page,
    resume_prompt,
    validate_record,
)
from tests.conftest import RepoDirs

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "plan_loop.py"
CHITTY = Path(sys.executable).parent / "chitty"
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

AGENT = """import json, os, pathlib, re, subprocess, sys
args = sys.argv[1:]
prompt = args[args.index("-p") + 1]
ticket = re.search(r"Plan ticket (\\S+)", prompt).group(1)
record = pathlib.Path(re.search(r"record to (\\S+);", prompt).group(1))
log = {"args": args, "cwd": os.getcwd(), "actor": os.environ["CHITTY_ACTOR"]}
with pathlib.Path(os.environ["AGENT_LOG"]).open("a") as f:
    f.write(json.dumps(log) + "\\n")
mode = os.environ.get("FAIL_MODE")
if mode:
    if mode in ("file", "commit"):
        pathlib.Path("work.txt").write_text("work")
    if mode == "commit":
        subprocess.run(["git", "add", "work.txt"], check=True)
        subprocess.run(["git", "commit", "-qm", "work"], check=True)
    if mode == "record": record.write_text("partial record")
    sys.exit(1)
if os.environ.get("RECORD_MODE") == "missing": sys.exit(0)
if os.environ.get("RECORD_MODE") == "invalid": record.write_text("outcome: wrong\\n"); sys.exit(0)
data = {"id": ticket, "session": args[args.index("--session-id") + 1],
        "cwd": os.getcwd(), "outcome": "ready", "summary": "One. Two. Three.",
        "changes": "No changes.", "cold_read": "Passed.", "questions": []}
record.write_text(json.dumps(data))
if os.environ.get("RECORD_MODE") == "split-invalid":
    split = dict(data, id="HUMAN-9", outcome="ready", questions=["Later?"])
    record.with_name("HUMAN-9.yaml").write_text(json.dumps(split))
"""

RESUMING_AGENT = r"""import json, os, pathlib, sys
args = sys.argv[1:]
if "--resume" not in args:
    exec(pathlib.Path(os.environ["NEW_AGENT"]).read_text())
    sys.exit()
log = {"args": args, "cwd": os.getcwd(), "actor": os.environ["CHITTY_ACTOR"]}
with pathlib.Path(os.environ["AGENT_LOG"]).open("a") as f:
    f.write(json.dumps(log) + "\n")
record = pathlib.Path(os.environ["RESUME_RECORD"])
if os.environ.get("KEEP_ANSWERS") != "yes":
    data = json.loads(record.read_text())
    del data["answers"]
    data.update(outcome="ready", questions=[])
    record.write_text(json.dumps(data))
"""


@dataclass
class PlanLoop:
    tmp: Path
    root: Path
    agent: Path
    monkeypatch: pytest.MonkeyPatch
    cleanups: list[Callable[[], object]] = field(default_factory=list)

    def setenv(self, name: str, value: str) -> None:
        self.monkeypatch.setenv(name, value)

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, text=True, capture_output=True
        ).stdout

    def chitty(self, *args):
        return subprocess.run(
            [str(CHITTY), *args], cwd=self.root, check=True, text=True, capture_output=True
        ).stdout

    def run_loop(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "run", *args],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
        )

    def add_ticket(self, title):
        self.chitty("add", title, "-d", "Description", "-s", "to-plan")


@pytest.fixture
def loop(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    plan_loop = PlanLoop(repo.tmp, repo.root, repo.tmp / "fake agent.py", monkeypatch)
    plan_loop.setenv("CHITTY_ACTOR", "test-agent")
    config = repo.root / "chitty.toml"
    config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
    plan_loop.git("init", "-q")
    plan_loop.git("config", "user.email", "test@example.com")
    plan_loop.git("config", "user.name", "Test")
    plan_loop.git("add", "chitty.toml")
    plan_loop.git("commit", "-qm", "setup")
    plan_loop.agent.write_text(AGENT)
    plan_loop.setenv("PLAN_LOOP_AGENT_COMMAND", f'{sys.executable} "{plan_loop.agent}"')
    plan_loop.setenv("AGENT_LOG", str(repo.tmp / "agent.json"))
    yield plan_loop
    for cleanup in reversed(plan_loop.cleanups):
        cleanup()


@pytest.fixture
def resumable(loop: PlanLoop) -> PlanLoop:
    """Make the fake agent handle `--resume`, starting new sessions as before."""
    new_agent = loop.tmp / "new.py"
    new_agent.write_text(loop.agent.read_text())
    loop.setenv("NEW_AGENT", str(new_agent))
    loop.agent.write_text(RESUMING_AGENT)
    return loop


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


def start_server(loop):
    env = os.environ.copy()
    env.pop("PLAN_LOOP_PORT", None)
    process = subprocess.Popen(
        [sys.executable, str(SCRIPT), "serve"],
        cwd=loop.root,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    loop.cleanups.append(process.wait)
    loop.cleanups.append(process.terminate)
    assert process.stdout is not None
    return process.stdout.readline().strip()


def write_record(loop, ticket, **kwargs):
    path = loop.root / "var" / "plan-loop" / f"{ticket}.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(dict(VALID, id=ticket, **kwargs)))
    return path


def post(url, ticket, action, fields=None):
    request = Request(
        f"{url}tickets/{ticket}/{action}", data=urlencode(fields or {}).encode(), method="POST"
    )
    try:
        with urlopen(request) as response:
            return response.status
    except HTTPError as exc:
        return exc.code


def test_approve_and_drop(loop):
    """Approving sends a `to-approve` ticket to unowned `todo` and dropping keeps the summary, each
    deleting the record; approving a `planning` ticket is refused with no change.
    """
    loop.add_ticket("Approve")
    loop.add_ticket("Drop")
    ids = [t["id"] for t in json.loads(loop.chitty("list", "-s", "to-plan", "--json"))]
    approve, drop = ids
    loop.chitty("edit", approve, "-s", "planning", "--owner", "plan-loop")
    loop.chitty("edit", approve, "-s", "to-approve", "--human")
    loop.chitty("edit", drop, "-s", "planning", "--owner", "plan-loop")
    first = write_record(loop, approve)
    second = write_record(loop, drop, summary="Drop summary")
    url = start_server(loop)
    before = loop.chitty("show", drop, "--json")
    record_before = second.read_text()
    assert post(url, drop, "approve") == 409
    assert loop.chitty("show", drop, "--json") == before
    assert second.read_text() == record_before
    assert post(url, approve, "approve") == 200
    assert not first.exists()
    ticket = json.loads(loop.chitty("show", approve, "--json"))
    assert (ticket["status"], ticket["owner"]) == ("todo", None)
    assert post(url, drop, "drop") == 200
    assert not second.exists()
    ticket = json.loads(loop.chitty("show", drop, "--json"))
    assert (ticket["status"], ticket["summary"]) == ("dropped", "Drop summary")


def test_approve_keeps_untestable_owner(loop):
    """Approving keeps an `untestable` owner, so the ticket still goes to a person rather than an
    agent.
    """
    loop.add_ticket("Wording")
    ticket = json.loads(loop.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
    loop.chitty("edit", ticket, "-s", "planning", "--owner", "plan-loop")
    loop.chitty("edit", ticket, "-s", "to-approve", "--owner", "untestable", "--human")
    write_record(loop, ticket)
    url = start_server(loop)
    assert post(url, ticket, "approve") == 200
    shown = json.loads(loop.chitty("show", ticket, "--json"))
    assert (shown["status"], shown["owner"]) == ("todo", "untestable")


def test_back_to_backlog(loop):
    """Sending a planned ticket back to `backlog` clears its owner and record but keeps the
    planner's summary on the ticket.
    """
    loop.add_ticket("Later")
    ticket = json.loads(loop.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
    loop.chitty("edit", ticket, "-s", "planning", "--owner", "plan-loop")
    record = write_record(loop, ticket, summary="Planner summary")
    url = start_server(loop)
    assert post(url, ticket, "backlog") == 200
    assert not record.exists()
    shown = json.loads(loop.chitty("show", ticket, "--json"))
    assert (shown["status"], shown["owner"]) == ("backlog", None)
    assert "Planner summary" in loop.chitty("show", ticket)


def test_answer_and_discuss(loop):
    """Answers are saved only when every question has one, and discuss marks the record; neither
    touches the ticket.
    """
    loop.add_ticket("Questions")
    ticket = json.loads(loop.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
    path = write_record(loop, ticket, outcome="questions", questions=["One?", "Two?"])
    before = loop.chitty("show", ticket, "--json")
    url = start_server(loop)
    record_before = path.read_text()
    assert post(url, ticket, "answers", {"answer-1": "a"}) == 400
    assert path.read_text() == record_before
    assert post(url, ticket, "answers", {"answer-1": "a", "answer-2": " "}) == 400
    assert path.read_text() == record_before
    assert post(url, ticket, "answers", {"answer-1": "a", "answer-2": "b"}) == 200
    assert yaml.safe_load(path.read_text())["answers"] == ["a", "b"]
    assert post(url, ticket, "discuss") == 200
    assert yaml.safe_load(path.read_text())["discuss"]
    assert loop.chitty("show", ticket, "--json") == before


def test_failed_session_releases_clean_claim(loop):
    """A failed session that left no work puts the ticket back in `to-plan`, removes its worktree
    and branch, and reports one plain line.
    """
    loop.add_ticket("Clean failure")
    loop.add_ticket("Another ticket")
    ticket = json.loads(loop.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
    loop.setenv("FAIL_MODE", "clean")
    result = loop.run_loop("--loop")
    assert result.returncode == 1
    assert len((loop.tmp / "agent.json").read_text().splitlines()) == 1
    assert len(result.stderr.splitlines()) == 1, result.stderr
    assert ticket in result.stderr
    assert "1" in result.stderr
    assert "Traceback" not in result.stderr
    data = json.loads(loop.chitty("show", ticket, "--json"))
    assert (data["status"], data["owner"]) == ("to-plan", None)
    assert not (loop.root / ".worktrees" / f"plan-loop-{ticket.lower()}").exists()
    assert f"plan/loop-{ticket.lower()}" not in loop.git("branch", "--list")


def test_failed_session_with_work_keeps_claim(loop, subtests):
    """A failed session that left files, commits or a record keeps its claim and worktree and prints
    the resume command, so no work is lost.
    """
    for mode in ("file", "commit", "record"):
        with subtests.test(mode=mode):
            loop.add_ticket(mode)
            ticket = json.loads(loop.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
            loop.setenv("FAIL_MODE", mode)
            result = loop.run_loop()
            assert result.returncode == 1
            data = json.loads(loop.chitty("show", ticket, "--json"))
            assert (data["status"], data["owner"]) == ("planning", "plan-loop")
            worktree = loop.root / ".worktrees" / f"plan-loop-{ticket.lower()}"
            assert worktree.is_dir()
            assert f"plan/loop-{ticket.lower()}" in loop.git("branch", "--list")
            log = json.loads((loop.tmp / "agent.json").read_text().splitlines()[-1])
            session = log["args"][log["args"].index("--session-id") + 1]
            expected = f"cd {shlex.quote(str(worktree))} && " + shlex.join(
                [sys.executable, str(loop.agent), "--resume", session]
            )
            assert expected in result.stderr
            assert len(result.stderr.splitlines()) == 1, result.stderr
            assert "Traceback" not in result.stderr


def test_waiting_limit(loop):
    """The loop stops claiming tickets at `WAITING_LIMIT` records waiting for the person, but still
    resumes answered sessions, so the queue stays bounded.
    """
    for i in range(WAITING_LIMIT + 1):
        loop.add_ticket(f"Ticket {i}")
    tickets = json.loads(loop.chitty("list", "-s", "to-plan", "--json"))
    directory = loop.root / "var" / "plan-loop"
    directory.mkdir(parents=True)
    for i, ticket in enumerate(tickets[:-1]):
        task_id = ticket["id"]
        loop.chitty("edit", task_id, "-s", "planning", "--owner", "plan-loop")
        if i % 2:
            loop.chitty("edit", task_id, "-s", "to-approve", "--human")
        data = dict(VALID, id=task_id, cwd=str(loop.root))
        if i == 2:
            data.update(outcome="questions", questions=["Why?"], answers=["Yes"], discuss=True)
        (directory / f"{task_id}.yaml").write_text(json.dumps(data))
    stale = tickets[0]["id"]
    loop.chitty("edit", stale, "-s", "dropped", "--summary", "Stale", "--human")
    result = loop.run_loop()
    assert result.returncode == 0, result.stderr
    claimed = tickets[-1]["id"]
    assert json.loads(loop.chitty("show", claimed, "--json"))["status"] == "planning"
    loop.add_ticket("Unclaimed")
    (loop.tmp / "agent.json").unlink()
    result = loop.run_loop()
    assert result.returncode == 3, result.stderr
    assert str(WAITING_LIMIT) in result.stdout
    assert not (loop.tmp / "agent.json").exists()
    assert len(json.loads(loop.chitty("list", "-s", "to-plan", "--json"))) == 1

    loop.add_ticket("Answered")
    new_tickets = json.loads(loop.chitty("list", "-s", "to-plan", "--json"))
    answered_id = next(ticket["id"] for ticket in new_tickets if ticket["title"] == "Answered")
    loop.chitty("edit", answered_id, "-s", "planning", "--owner", "plan-loop")
    answered = directory / f"{answered_id}.yaml"
    data = dict(
        VALID,
        id=answered_id,
        cwd=str(loop.root),
        outcome="questions",
        questions=["Why?"],
        answers=["Because"],
    )
    answered.write_text(json.dumps(data))
    loop.agent.write_text("""import json, os, pathlib
path = pathlib.Path(os.environ['ANSWERED_RECORD'])
data = json.loads(path.read_text())
del data['answers']
data.update(outcome='ready', questions=[])
path.write_text(json.dumps(data))
""")
    loop.setenv("ANSWERED_RECORD", str(answered))
    result = loop.run_loop()
    assert result.returncode == 0, result.stderr
    assert "answers" not in json.loads(answered.read_text())
    assert len(json.loads(loop.chitty("list", "-s", "to-plan", "--json"))) == 1


def test_loop_repeats_until_non_zero(loop):
    """`--loop` plans tickets until none are left or a run fails, so one command drains the queue
    but stops at the first error.
    """
    loop.add_ticket("First")
    loop.add_ticket("Second")
    result = loop.run_loop("--loop")
    assert result.returncode == 3, result.stderr
    assert "No unowned to-plan tickets" in result.stdout
    assert len((loop.tmp / "agent.json").read_text().splitlines()) == 2
    loop.add_ticket("Missing")
    loop.add_ticket("Unclaimed")
    loop.setenv("RECORD_MODE", "missing")
    result = loop.run_loop("--loop")
    assert result.returncode != 0
    assert len((loop.tmp / "agent.json").read_text().splitlines()) == 3
    assert len(json.loads(loop.chitty("list", "-s", "to-plan", "--json"))) == 1


def test_skips_ticket_whose_newest_copy_is_on_another_branch(loop):
    """The loop skips a `to-plan` ticket whose newest copy is on another branch and says so, since
    it cannot be edited from `main`.
    """
    loop.add_ticket("On its branch")
    loop.add_ticket("On main")
    on_branch, on_main = (
        t["id"] for t in json.loads(loop.chitty("list", "-s", "to-plan", "--json"))
    )
    own = on_branch.lower()
    worktree = loop.root / ".worktrees" / own
    loop.git("worktree", "add", "-q", "-b", own, str(worktree))
    subprocess.run(
        [str(CHITTY), "edit", on_branch, "-d", "Newer description"],
        cwd=worktree,
        check=True,
        capture_output=True,
    )
    result = loop.run_loop()
    assert result.returncode == 0, result.stderr
    assert "Traceback" not in result.stderr
    assert f"{on_branch} is on branch {own}" in result.stderr
    planning = json.loads(loop.chitty("list", "-s", "planning", "--json"))
    assert [t["id"] for t in planning] == [on_main]


def test_claims_ticket_and_starts_session(loop):
    """The loop claims one unowned `to-plan` ticket for `plan-loop`, gives it a worktree and branch,
    starts a named session, and leaves owned tickets alone.
    """
    loop.add_ticket("First")
    loop.add_ticket("Second")
    tickets = json.loads(loop.chitty("list", "-s", "to-plan", "--json"))
    ticket = tickets[0]["id"]
    result = loop.run_loop()
    assert result.returncode == 0, result.stderr
    logs = (loop.tmp / "agent.json").read_text().splitlines()
    assert len(logs) == 1
    log = json.loads(logs[0])
    worktree = loop.root / ".worktrees" / f"plan-loop-{ticket.lower()}"
    assert log["cwd"] == str(worktree)
    assert log["actor"] == "plan-loop"
    args = log["args"]
    uuid.UUID(args[args.index("--session-id") + 1])
    assert args[args.index("--name") + 1] == f"plan {ticket}"
    assert str(loop.root / "var" / "plan-loop" / f"{ticket}.yaml") in args[-1]
    assert (
        subprocess.check_output(
            ["git", "branch", "--show-current"], cwd=worktree, text=True
        ).strip()
        == f"plan/loop-{ticket.lower()}"
    )
    planning = json.loads(loop.chitty("list", "-s", "planning", "--json"))
    assert [(t["id"], t["owner"]) for t in planning] == [(ticket, "plan-loop")]
    assert len(json.loads(loop.chitty("list", "-s", "to-plan", "--json"))) == 1
    loop.chitty("edit", tickets[1]["id"], "--owner", "someone")
    (loop.tmp / "agent.json").unlink()
    assert loop.run_loop().returncode == 3
    assert not (loop.tmp / "agent.json").exists()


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


def test_agent_missing_or_invalid_record(loop, subtests):
    """A session that writes no record or an invalid one fails, naming the ticket and record path,
    and keeps the claim for a person to fix.
    """
    for mode in ("missing", "invalid"):
        with subtests.test(mode=mode):
            loop.add_ticket(mode)
            ticket = json.loads(loop.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
            loop.setenv("RECORD_MODE", mode)
            result = loop.run_loop()
            assert result.returncode != 0
            assert ticket in result.stderr
            assert str(loop.root / "var" / "plan-loop" / f"{ticket}.yaml") in result.stderr
            planning = json.loads(loop.chitty("list", "-s", "planning", "--json"))
            assert (ticket, "plan-loop") in [(t["id"], t["owner"]) for t in planning]


def test_agent_invalid_split_off_record(loop):
    """An invalid record written for a split-off ticket fails the run with its path, so bad records
    never wait unseen.
    """
    loop.add_ticket("Split")
    loop.setenv("RECORD_MODE", "split-invalid")
    result = loop.run_loop()
    assert result.returncode != 0
    assert str(loop.root / "var" / "plan-loop" / "HUMAN-9.yaml") in result.stderr
    assert "questions outcome" in result.stderr


def answered(loop, discuss=False):
    record = loop.root / "var" / "plan-loop" / "TASK-42.yaml"
    record.parent.mkdir(parents=True, exist_ok=True)
    data = dict(
        VALID,
        id="TASK-42",
        cwd=str(loop.root),
        outcome="questions",
        questions=["Why?"],
        answers=["Because."],
        discuss=discuss,
    )
    record.write_text(json.dumps(data))
    loop.setenv("RESUME_RECORD", str(record))
    return record


@pytest.mark.usefixtures("resumable")
def test_answered_session_resumes_first(loop):
    """A session whose questions were answered resumes before any new ticket is claimed, so answered
    work finishes first.
    """
    loop.add_ticket("Unclaimed")
    answered(loop)
    result = loop.run_loop()
    assert result.returncode == 0, result.stderr
    logs = (loop.tmp / "agent.json").read_text().splitlines()
    assert len(logs) == 1
    log = json.loads(logs[0])
    assert log["cwd"] == str(loop.root)
    assert log["actor"] == "plan-loop"
    assert log["args"][:2] == ["--resume", "session"]
    assert len(json.loads(loop.chitty("list", "-s", "to-plan", "--json"))) == 1


@pytest.mark.usefixtures("resumable")
def test_oldest_answered_and_missing_cwd(loop):
    """The oldest answered record resumes first, and a missing working directory fails with the
    record path instead of starting a session.
    """
    record = answered(loop)
    older = record.with_name("TASK-older.yaml")
    data = json.loads(record.read_text())
    data.update(id="TASK-older", cwd=str(loop.root / "missing"))
    older.write_text(json.dumps(data))
    os.utime(older, (1, 1))
    result = loop.run_loop()
    assert result.returncode != 0
    assert str(older) in result.stderr
    assert "missing" in result.stderr
    assert not (loop.tmp / "agent.json").exists()


def test_optional_field_types():
    """`validate_record` rejects a non-boolean `discuss` and non-string answers."""
    for extra in ({"discuss": 1}, {"answers": [None]}):
        data = dict(VALID, outcome="questions", questions=["q"], **extra)
        with pytest.raises(ValueError):
            validate_record(data)


@pytest.mark.usefixtures("resumable")
def test_resumed_session_must_rewrite_record(loop):
    """A resumed session that leaves the answers in its record fails, so the same answers are never
    fed in twice.
    """
    record = answered(loop)
    loop.setenv("KEEP_ANSWERS", "yes")
    result = loop.run_loop()
    assert result.returncode != 0
    assert "TASK-42" in result.stderr
    assert str(record) in result.stderr


@pytest.mark.usefixtures("resumable")
def test_discuss_is_never_resumed(loop):
    """A record marked for discussion is never resumed automatically; the loop plans a new ticket
    and leaves it for the person.
    """
    answered(loop, discuss=True)
    loop.add_ticket("Unclaimed")
    result = loop.run_loop()
    assert result.returncode == 0, result.stderr
    assert len(json.loads(loop.chitty("list", "-s", "planning", "--json"))) == 1
    log = json.loads((loop.tmp / "agent.json").read_text())
    assert "--session-id" in log["args"]
    assert "--resume" not in log["args"]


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


def join_record(loop):
    path = loop.root / "var" / "plan-loop" / "TASK-42.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(dict(VALID, id="TASK-42", cwd=str(loop.root))))
    return path


def resume(loop):
    return subprocess.run(
        [sys.executable, str(SCRIPT), "resume", "TASK-42"],
        cwd=loop.root,
        text=True,
        capture_output=True,
        check=False,
    )


def test_resume_runs_session_interactively(loop):
    """`resume <id>` fails on a missing record, and otherwise runs the agent as `plan-loop` in the
    record's directory with the terminal's input and exit code.
    """
    missing = resume(loop)
    assert missing.returncode != 0
    assert str(loop.root / "var/plan-loop/TASK-42.yaml") in missing.stderr
    join_record(loop)
    loop.agent.write_text("""import json, os, sys
print(json.dumps([sys.argv[1:], os.getcwd(), os.environ['CHITTY_ACTOR'],
                  os.environ['PATH'], sys.stdin.read()]))
sys.exit(7)
""")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "resume", "TASK-42"],
        cwd=loop.root,
        input="terminal input",
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 7, result.stderr
    args, cwd, actor, path, stdin = json.loads(result.stdout)
    assert stdin == "terminal input"
    assert args == ["--resume", "session"]
    assert cwd == str(loop.root)
    assert actor == "plan-loop"
    assert path.split(os.pathsep)[0] == str(Path(sys.executable).parent)


def test_run_skips_locked_answered_record(loop):
    """`run` skips an answered record whose session lock is held, so two processes never resume one
    session.
    """
    record = join_record(loop)
    data = json.loads(record.read_text())
    data.update(outcome="questions", questions=["Why?"], answers=["Because"])
    record.write_text(json.dumps(data))
    with record.with_suffix(".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        result = loop.run_loop()
    assert result.returncode == 3, result.stderr
    assert not (loop.tmp / "agent.json").exists()


def test_resume_refuses_running_session(loop):
    """`resume` refuses while the loop holds the session's lock, naming the lock file, and works
    once the loop finishes.
    """
    record = join_record(loop)
    data = json.loads(record.read_text())
    data.update(outcome="questions", questions=["Why?"], answers=["Because"])
    record.write_text(json.dumps(data))
    started = loop.tmp / "started"
    release = loop.tmp / "release"
    loop.setenv("STARTED", str(started))
    loop.setenv("RELEASE", str(release))
    loop.setenv("RECORD", str(record))
    loop.agent.write_text("""import json, os, pathlib, sys, time
if '-p' in sys.argv:
    pathlib.Path(os.environ['STARTED']).touch()
    while not pathlib.Path(os.environ['RELEASE']).exists(): time.sleep(0.01)
    record = pathlib.Path(os.environ['RECORD'])
    data = json.loads(record.read_text())
    del data['answers']
    data.update(outcome='ready', questions=[])
    record.write_text(json.dumps(data))
""")
    process = subprocess.Popen(
        [sys.executable, str(SCRIPT), "run"],
        cwd=loop.root,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    loop.cleanups.append(process.wait)
    loop.cleanups.append(lambda: process.kill() if process.poll() is None else None)

    deadline = time.monotonic() + 10
    while not started.exists() and process.poll() is None and time.monotonic() < deadline:
        time.sleep(0.01)
    assert started.exists(), "agent did not start"
    result = resume(loop)
    assert result.returncode != 0
    assert "loop is running" in result.stderr
    assert str(record.with_suffix(".lock")) in result.stderr
    release.touch()
    stdout, stderr = process.communicate(timeout=10)
    assert process.returncode == 0, stdout + stderr
    assert resume(loop).returncode == 0
