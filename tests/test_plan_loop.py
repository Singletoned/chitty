import fcntl
import json
import os
import shlex
import subprocess
import sys
import uuid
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
from tests.support import RepoTestCase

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


class PlanLoopCase(RepoTestCase):
    def setUp(self):
        super().setUp()
        os.environ["CHITTY_ACTOR"] = "test-agent"
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("add", "chitty.toml")
        self.git("commit", "-qm", "setup")
        self.agent = self.tmp / "fake agent.py"
        self.agent.write_text("""import json, os, pathlib, re, subprocess, sys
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
""")
        os.environ["PLAN_LOOP_AGENT_COMMAND"] = f'{sys.executable} "{self.agent}"'
        os.environ["AGENT_LOG"] = str(self.tmp / "agent.json")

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


class TestPlanLoopPage(PlanLoopCase):
    @given(st.text(min_size=1).filter(lambda s: bool(s.strip())))
    def test_page_shows_every_record(self, text):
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

    def test_page_hides_tickets_not_waiting(self):
        records = [dict(VALID, id=f"TASK-{i}") for i in (1, 2, 3, 4)]
        statuses = ("planning", "to-approve", "backlog", "todo")
        tickets = {
            f"TASK-{i}": {"title": "T", "status": status}
            for i, status in zip((1, 2, 3, 4), statuses)
        }
        page = render_page(records, tickets, [])
        assert 'id="TASK-1"' in page
        assert 'id="TASK-2"' in page
        assert 'id="TASK-3"' not in page
        assert 'id="TASK-4"' not in page

    def test_page_shows_invalid_records(self):
        page = render_page([], {}, [("HUMAN-9", "record <bad>")])
        card = page.split('<article id="HUMAN-9">', 1)[1].split("</article>", 1)[0]
        assert "record &lt;bad&gt;" in card
        assert "scripts/plan_loop.py resume HUMAN-9" in card

    def test_record_text_is_rendered_as_markdown(self):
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

    def start_server(self):
        env = os.environ.copy()
        env.pop("PLAN_LOOP_PORT", None)
        process = subprocess.Popen(
            [sys.executable, str(SCRIPT), "serve"],
            cwd=self.root,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        self.addCleanup(process.wait)
        self.addCleanup(process.terminate)
        assert process.stdout is not None
        return process.stdout.readline().strip()

    def record(self, ticket, **kwargs):
        path = self.root / "var" / "plan-loop" / f"{ticket}.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(dict(VALID, id=ticket, **kwargs)))
        return path

    def post(self, url, ticket, action, fields=None):
        request = Request(
            f"{url}tickets/{ticket}/{action}", data=urlencode(fields or {}).encode(), method="POST"
        )
        try:
            with urlopen(request) as response:
                return response.status
        except HTTPError as exc:
            return exc.code

    def test_approve_and_drop(self):
        self.add_ticket("Approve")
        self.add_ticket("Drop")
        ids = [t["id"] for t in json.loads(self.chitty("list", "-s", "to-plan", "--json"))]
        approve, drop = ids
        self.chitty("edit", approve, "-s", "planning", "--owner", "plan-loop")
        self.chitty("edit", approve, "-s", "to-approve", "--human")
        self.chitty("edit", drop, "-s", "planning", "--owner", "plan-loop")
        first = self.record(approve)
        second = self.record(drop, summary="Drop summary")
        url = self.start_server()
        before = self.chitty("show", drop, "--json")
        record_before = second.read_text()
        assert self.post(url, drop, "approve") == 409
        assert self.chitty("show", drop, "--json") == before
        assert second.read_text() == record_before
        assert self.post(url, approve, "approve") == 200
        assert not first.exists()
        ticket = json.loads(self.chitty("show", approve, "--json"))
        assert (ticket["status"], ticket["owner"]) == ("todo", None)
        assert self.post(url, drop, "drop") == 200
        assert not second.exists()
        ticket = json.loads(self.chitty("show", drop, "--json"))
        assert (ticket["status"], ticket["summary"]) == ("dropped", "Drop summary")

    def test_approve_keeps_untestable_owner(self):
        self.add_ticket("Wording")
        ticket = json.loads(self.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
        self.chitty("edit", ticket, "-s", "planning", "--owner", "plan-loop")
        self.chitty("edit", ticket, "-s", "to-approve", "--owner", "untestable", "--human")
        self.record(ticket)
        url = self.start_server()
        assert self.post(url, ticket, "approve") == 200
        shown = json.loads(self.chitty("show", ticket, "--json"))
        assert (shown["status"], shown["owner"]) == ("todo", "untestable")

    def test_back_to_backlog(self):
        self.add_ticket("Later")
        ticket = json.loads(self.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
        self.chitty("edit", ticket, "-s", "planning", "--owner", "plan-loop")
        record = self.record(ticket, summary="Planner summary")
        url = self.start_server()
        assert self.post(url, ticket, "backlog") == 200
        assert not record.exists()
        shown = json.loads(self.chitty("show", ticket, "--json"))
        assert (shown["status"], shown["owner"]) == ("backlog", None)
        assert "Planner summary" in self.chitty("show", ticket)

    def test_answer_and_discuss(self):
        self.add_ticket("Questions")
        ticket = json.loads(self.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
        path = self.record(ticket, outcome="questions", questions=["One?", "Two?"])
        before = self.chitty("show", ticket, "--json")
        url = self.start_server()
        record_before = path.read_text()
        assert self.post(url, ticket, "answers", {"answer-1": "a"}) == 400
        assert path.read_text() == record_before
        assert self.post(url, ticket, "answers", {"answer-1": "a", "answer-2": " "}) == 400
        assert path.read_text() == record_before
        assert self.post(url, ticket, "answers", {"answer-1": "a", "answer-2": "b"}) == 200
        assert yaml.safe_load(path.read_text())["answers"] == ["a", "b"]
        assert self.post(url, ticket, "discuss") == 200
        assert yaml.safe_load(path.read_text())["discuss"]
        assert self.chitty("show", ticket, "--json") == before


class TestPlanLoopRun(PlanLoopCase):
    def test_failed_session_releases_clean_claim(self):
        self.add_ticket("Clean failure")
        self.add_ticket("Another ticket")
        ticket = json.loads(self.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
        os.environ["FAIL_MODE"] = "clean"
        result = self.run_loop("--loop")
        assert result.returncode == 1
        assert len((self.tmp / "agent.json").read_text().splitlines()) == 1
        assert len(result.stderr.splitlines()) == 1, result.stderr
        assert ticket in result.stderr
        assert "1" in result.stderr
        assert "Traceback" not in result.stderr
        data = json.loads(self.chitty("show", ticket, "--json"))
        assert (data["status"], data["owner"]) == ("to-plan", None)
        assert not (self.root / ".worktrees" / f"plan-loop-{ticket.lower()}").exists()
        assert f"plan/loop-{ticket.lower()}" not in self.git("branch", "--list")

    def test_failed_session_with_work_keeps_claim(self):
        for mode in ("file", "commit", "record"):
            with self.subTest(mode=mode):
                self.add_ticket(mode)
                ticket = json.loads(self.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
                os.environ["FAIL_MODE"] = mode
                result = self.run_loop()
                assert result.returncode == 1
                data = json.loads(self.chitty("show", ticket, "--json"))
                assert (data["status"], data["owner"]) == ("planning", "plan-loop")
                worktree = self.root / ".worktrees" / f"plan-loop-{ticket.lower()}"
                assert worktree.is_dir()
                assert f"plan/loop-{ticket.lower()}" in self.git("branch", "--list")
                log = json.loads((self.tmp / "agent.json").read_text().splitlines()[-1])
                session = log["args"][log["args"].index("--session-id") + 1]
                expected = f"cd {shlex.quote(str(worktree))} && " + shlex.join(
                    [sys.executable, str(self.agent), "--resume", session]
                )
                assert expected in result.stderr
                assert len(result.stderr.splitlines()) == 1, result.stderr
                assert "Traceback" not in result.stderr

    def test_waiting_limit(self):
        for i in range(WAITING_LIMIT + 1):
            self.add_ticket(f"Ticket {i}")
        tickets = json.loads(self.chitty("list", "-s", "to-plan", "--json"))
        directory = self.root / "var" / "plan-loop"
        directory.mkdir(parents=True)
        for i, ticket in enumerate(tickets[:-1]):
            task_id = ticket["id"]
            self.chitty("edit", task_id, "-s", "planning", "--owner", "plan-loop")
            if i % 2:
                self.chitty("edit", task_id, "-s", "to-approve", "--human")
            data = dict(VALID, id=task_id, cwd=str(self.root))
            if i == 2:
                data.update(outcome="questions", questions=["Why?"], answers=["Yes"], discuss=True)
            (directory / f"{task_id}.yaml").write_text(json.dumps(data))
        stale = tickets[0]["id"]
        self.chitty("edit", stale, "-s", "dropped", "--summary", "Stale", "--human")
        result = self.run_loop()
        assert result.returncode == 0, result.stderr
        claimed = tickets[-1]["id"]
        assert json.loads(self.chitty("show", claimed, "--json"))["status"] == "planning"
        self.add_ticket("Unclaimed")
        (self.tmp / "agent.json").unlink()
        result = self.run_loop()
        assert result.returncode == 3, result.stderr
        assert str(WAITING_LIMIT) in result.stdout
        assert not (self.tmp / "agent.json").exists()
        assert len(json.loads(self.chitty("list", "-s", "to-plan", "--json"))) == 1

        self.add_ticket("Answered")
        new_tickets = json.loads(self.chitty("list", "-s", "to-plan", "--json"))
        answered_id = next(ticket["id"] for ticket in new_tickets if ticket["title"] == "Answered")
        self.chitty("edit", answered_id, "-s", "planning", "--owner", "plan-loop")
        answered = directory / f"{answered_id}.yaml"
        data = dict(
            VALID,
            id=answered_id,
            cwd=str(self.root),
            outcome="questions",
            questions=["Why?"],
            answers=["Because"],
        )
        answered.write_text(json.dumps(data))
        self.agent.write_text("""import json, os, pathlib
path = pathlib.Path(os.environ['ANSWERED_RECORD'])
data = json.loads(path.read_text())
del data['answers']
data.update(outcome='ready', questions=[])
path.write_text(json.dumps(data))
""")
        os.environ["ANSWERED_RECORD"] = str(answered)
        result = self.run_loop()
        assert result.returncode == 0, result.stderr
        assert "answers" not in json.loads(answered.read_text())
        assert len(json.loads(self.chitty("list", "-s", "to-plan", "--json"))) == 1

    def test_loop_repeats_until_non_zero(self):
        self.add_ticket("First")
        self.add_ticket("Second")
        result = self.run_loop("--loop")
        assert result.returncode == 3, result.stderr
        assert "No unowned to-plan tickets" in result.stdout
        assert len((self.tmp / "agent.json").read_text().splitlines()) == 2
        self.add_ticket("Missing")
        self.add_ticket("Unclaimed")
        os.environ["RECORD_MODE"] = "missing"
        result = self.run_loop("--loop")
        assert result.returncode != 0
        assert len((self.tmp / "agent.json").read_text().splitlines()) == 3
        assert len(json.loads(self.chitty("list", "-s", "to-plan", "--json"))) == 1

    def test_claims_ticket_and_starts_session(self):
        self.add_ticket("First")
        self.add_ticket("Second")
        tickets = json.loads(self.chitty("list", "-s", "to-plan", "--json"))
        ticket = tickets[0]["id"]
        result = self.run_loop()
        assert result.returncode == 0, result.stderr
        logs = (self.tmp / "agent.json").read_text().splitlines()
        assert len(logs) == 1
        log = json.loads(logs[0])
        worktree = self.root / ".worktrees" / f"plan-loop-{ticket.lower()}"
        assert log["cwd"] == str(worktree)
        assert log["actor"] == "plan-loop"
        args = log["args"]
        uuid.UUID(args[args.index("--session-id") + 1])
        assert args[args.index("--name") + 1] == f"plan {ticket}"
        assert str(self.root / "var" / "plan-loop" / f"{ticket}.yaml") in args[-1]
        assert (
            subprocess.check_output(
                ["git", "branch", "--show-current"], cwd=worktree, text=True
            ).strip()
            == f"plan/loop-{ticket.lower()}"
        )
        planning = json.loads(self.chitty("list", "-s", "planning", "--json"))
        assert [(t["id"], t["owner"]) for t in planning] == [(ticket, "plan-loop")]
        assert len(json.loads(self.chitty("list", "-s", "to-plan", "--json"))) == 1
        self.chitty("edit", tickets[1]["id"], "--owner", "someone")
        (self.tmp / "agent.json").unlink()
        assert self.run_loop().returncode == 3
        assert not (self.tmp / "agent.json").exists()

    @given(
        st.sampled_from(sorted(REQUIRED)),
        st.sampled_from(["missing", "empty", "outcome", "questions-empty", "questions-present"]),
    )
    def test_missing_or_invalid_record_fails_loudly(self, field, problem):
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

    def test_agent_missing_or_invalid_record(self):
        for mode in ("missing", "invalid"):
            with self.subTest(mode=mode):
                self.add_ticket(mode)
                ticket = json.loads(self.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
                os.environ["RECORD_MODE"] = mode
                result = self.run_loop()
                assert result.returncode != 0
                assert ticket in result.stderr
                assert str(self.root / "var" / "plan-loop" / f"{ticket}.yaml") in result.stderr
                planning = json.loads(self.chitty("list", "-s", "planning", "--json"))
                assert (ticket, "plan-loop") in [(t["id"], t["owner"]) for t in planning]

    def test_agent_invalid_split_off_record(self):
        self.add_ticket("Split")
        os.environ["RECORD_MODE"] = "split-invalid"
        result = self.run_loop()
        assert result.returncode != 0
        assert str(self.root / "var" / "plan-loop" / "HUMAN-9.yaml") in result.stderr
        assert "questions outcome" in result.stderr


class TestPlanLoopResume(PlanLoopCase):
    def setUp(self):
        super().setUp()
        new_agent = self.tmp / "new.py"
        new_agent.write_text(self.agent.read_text())
        os.environ["NEW_AGENT"] = str(new_agent)
        self.agent.write_text(r"""import json, os, pathlib, sys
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
""")

    def answered(self, discuss=False):
        record = self.root / "var" / "plan-loop" / "TASK-42.yaml"
        record.parent.mkdir(parents=True, exist_ok=True)
        data = dict(
            VALID,
            id="TASK-42",
            cwd=str(self.root),
            outcome="questions",
            questions=["Why?"],
            answers=["Because."],
            discuss=discuss,
        )
        record.write_text(json.dumps(data))
        os.environ["RESUME_RECORD"] = str(record)
        return record

    def test_answered_session_resumes_first(self):
        self.add_ticket("Unclaimed")
        self.answered()
        result = self.run_loop()
        assert result.returncode == 0, result.stderr
        logs = (self.tmp / "agent.json").read_text().splitlines()
        assert len(logs) == 1
        log = json.loads(logs[0])
        assert log["cwd"] == str(self.root)
        assert log["actor"] == "plan-loop"
        assert log["args"][:2] == ["--resume", "session"]
        assert len(json.loads(self.chitty("list", "-s", "to-plan", "--json"))) == 1

    def test_oldest_answered_and_missing_cwd(self):
        record = self.answered()
        older = record.with_name("TASK-older.yaml")
        data = json.loads(record.read_text())
        data.update(id="TASK-older", cwd=str(self.root / "missing"))
        older.write_text(json.dumps(data))
        os.utime(older, (1, 1))
        result = self.run_loop()
        assert result.returncode != 0
        assert str(older) in result.stderr
        assert "missing" in result.stderr
        assert not (self.tmp / "agent.json").exists()

    def test_optional_field_types(self):
        for extra in ({"discuss": 1}, {"answers": [None]}):
            data = dict(VALID, outcome="questions", questions=["q"], **extra)
            with pytest.raises(ValueError):
                validate_record(data)

    def test_resumed_session_must_rewrite_record(self):
        record = self.answered()
        os.environ["KEEP_ANSWERS"] = "yes"
        try:
            result = self.run_loop()
        finally:
            del os.environ["KEEP_ANSWERS"]
        assert result.returncode != 0
        assert "TASK-42" in result.stderr
        assert str(record) in result.stderr

    def test_discuss_is_never_resumed(self):
        self.answered(discuss=True)
        self.add_ticket("Unclaimed")
        result = self.run_loop()
        assert result.returncode == 0, result.stderr
        assert len(json.loads(self.chitty("list", "-s", "planning", "--json"))) == 1
        log = json.loads((self.tmp / "agent.json").read_text())
        assert "--session-id" in log["args"]
        assert "--resume" not in log["args"]

    @given(st.lists(st.tuples(st.text(), st.text()), min_size=1, max_size=10))
    def test_prompt_order(self, pairs):
        questions, answers = zip(*pairs)
        text = resume_prompt(questions, answers)
        position = 0
        for question, answer in pairs:
            fragment = f"Question: {question}\nAnswer: {answer}"
            position = text.index(fragment, position) + len(fragment)

    @given(st.integers(min_value=0, max_value=10), st.integers(min_value=0, max_value=10))
    def test_answer_length_validation(self, questions, answers):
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


class TestPlanLoopJoin(PlanLoopCase):
    def record(self):
        path = self.root / "var" / "plan-loop" / "TASK-42.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(dict(VALID, id="TASK-42", cwd=str(self.root))))
        return path

    def resume(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "resume", "TASK-42"],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
        )

    def test_resume_runs_session_interactively(self):
        missing = self.resume()
        assert missing.returncode != 0
        assert str(self.root / "var/plan-loop/TASK-42.yaml") in missing.stderr
        self.record()
        self.agent.write_text("""import json, os, sys
print(json.dumps([sys.argv[1:], os.getcwd(), os.environ['CHITTY_ACTOR'],
                  os.environ['PATH'], sys.stdin.read()]))
sys.exit(7)
""")
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "resume", "TASK-42"],
            cwd=self.root,
            input="terminal input",
            text=True,
            capture_output=True,
            check=False,
        )
        assert result.returncode == 7, result.stderr
        args, cwd, actor, path, stdin = json.loads(result.stdout)
        assert stdin == "terminal input"
        assert args == ["--resume", "session"]
        assert cwd == str(self.root)
        assert actor == "plan-loop"
        assert path.split(os.pathsep)[0] == str(Path(sys.executable).parent)

    def test_run_skips_locked_answered_record(self):
        record = self.record()
        data = json.loads(record.read_text())
        data.update(outcome="questions", questions=["Why?"], answers=["Because"])
        record.write_text(json.dumps(data))
        with record.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = self.run_loop()
        assert result.returncode == 3, result.stderr
        assert not (self.tmp / "agent.json").exists()

    def test_resume_refuses_running_session(self):
        record = self.record()
        data = json.loads(record.read_text())
        data.update(outcome="questions", questions=["Why?"], answers=["Because"])
        record.write_text(json.dumps(data))
        started = self.tmp / "started"
        release = self.tmp / "release"
        os.environ.update(STARTED=str(started), RELEASE=str(release), RECORD=str(record))
        self.agent.write_text("""import json, os, pathlib, sys, time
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
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self.addCleanup(process.wait)
        self.addCleanup(lambda: process.kill() if process.poll() is None else None)
        import time

        deadline = time.monotonic() + 10
        while not started.exists() and process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.01)
        assert started.exists(), "agent did not start"
        result = self.resume()
        assert result.returncode != 0
        assert "loop is running" in result.stderr
        assert str(record.with_suffix(".lock")) in result.stderr
        release.touch()
        stdout, stderr = process.communicate(timeout=10)
        assert process.returncode == 0, stdout + stderr
        assert self.resume().returncode == 0
