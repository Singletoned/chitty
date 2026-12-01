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
        self.assertLess(page.index('id="TASK-3"'), page.index('id="TASK-2"'))
        self.assertLess(page.index('id="TASK-2"'), page.index('id="TASK-1"'))
        for record in records:
            task_id = record["id"]
            assert isinstance(task_id, str)
            card = page.split(f'<article id="{task_id}">', 1)[1].split("</article>", 1)[0]
            ticket = tickets[task_id]
            self.assertIn(f"{task_id}: {ticket['title']}", card)
            self.assertIn(f"Status: {ticket['status']}", card)
            for label, key in (
                ("Outcome", "outcome"),
                ("Summary", "summary"),
                ("Changes", "changes"),
                ("Cold read", "cold_read"),
            ):
                value = record[key]
                assert isinstance(value, str)
                self.assertIn(f"<h3>{label}</h3>{markdown(value)}", card)
            for i, question in enumerate(record["questions"], 1):
                self.assertIn(f'<label>{markdown(question)}<textarea name="answer-{i}"', card)
            self.assertIn(f"scripts/plan_loop.py resume {task_id}", card)
            self.assertEqual(">Approve</button>" in card, ticket["status"] == "to-approve")
            self.assertIn(f'action="/tickets/{task_id}/backlog"', card)

    def test_page_hides_tickets_not_waiting(self):
        records = [dict(VALID, id=f"TASK-{i}") for i in (1, 2, 3, 4)]
        statuses = ("planning", "to-approve", "backlog", "todo")
        tickets = {
            f"TASK-{i}": {"title": "T", "status": status}
            for i, status in zip((1, 2, 3, 4), statuses)
        }
        page = render_page(records, tickets, [])
        self.assertIn('id="TASK-1"', page)
        self.assertIn('id="TASK-2"', page)
        self.assertNotIn('id="TASK-3"', page)
        self.assertNotIn('id="TASK-4"', page)

    def test_page_shows_invalid_records(self):
        page = render_page([], {}, [("HUMAN-9", "record <bad>")])
        card = page.split('<article id="HUMAN-9">', 1)[1].split("</article>", 1)[0]
        self.assertIn("record &lt;bad&gt;", card)
        self.assertIn("scripts/plan_loop.py resume HUMAN-9", card)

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
        self.assertIn("<code>chitty show</code>", page)
        self.assertIn("<p>Second paragraph &lt;script&gt;x&lt;/script&gt;.</p>", page)
        self.assertNotIn("<script>", page)
        self.assertIn("<strong>Scope.</strong> Keep <code>depends_on</code>?", page)
        self.assertIn("<li><strong>A)</strong> Drop it.</li>", page)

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
        self.assertEqual(self.post(url, drop, "approve"), 409)
        self.assertEqual(self.chitty("show", drop, "--json"), before)
        self.assertEqual(second.read_text(), record_before)
        self.assertEqual(self.post(url, approve, "approve"), 200)
        self.assertFalse(first.exists())
        ticket = json.loads(self.chitty("show", approve, "--json"))
        self.assertEqual((ticket["status"], ticket["owner"]), ("todo", None))
        self.assertEqual(self.post(url, drop, "drop"), 200)
        self.assertFalse(second.exists())
        ticket = json.loads(self.chitty("show", drop, "--json"))
        self.assertEqual((ticket["status"], ticket["summary"]), ("dropped", "Drop summary"))

    def test_back_to_backlog(self):
        self.add_ticket("Later")
        ticket = json.loads(self.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
        self.chitty("edit", ticket, "-s", "planning", "--owner", "plan-loop")
        record = self.record(ticket, summary="Planner summary")
        url = self.start_server()
        self.assertEqual(self.post(url, ticket, "backlog"), 200)
        self.assertFalse(record.exists())
        shown = json.loads(self.chitty("show", ticket, "--json"))
        self.assertEqual((shown["status"], shown["owner"]), ("backlog", None))
        self.assertIn("Planner summary", self.chitty("show", ticket))

    def test_answer_and_discuss(self):
        self.add_ticket("Questions")
        ticket = json.loads(self.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
        path = self.record(ticket, outcome="questions", questions=["One?", "Two?"])
        before = self.chitty("show", ticket, "--json")
        url = self.start_server()
        record_before = path.read_text()
        self.assertEqual(self.post(url, ticket, "answers", {"answer-1": "a"}), 400)
        self.assertEqual(path.read_text(), record_before)
        self.assertEqual(self.post(url, ticket, "answers", {"answer-1": "a", "answer-2": " "}), 400)
        self.assertEqual(path.read_text(), record_before)
        self.assertEqual(self.post(url, ticket, "answers", {"answer-1": "a", "answer-2": "b"}), 200)
        self.assertEqual(yaml.safe_load(path.read_text())["answers"], ["a", "b"])
        self.assertEqual(self.post(url, ticket, "discuss"), 200)
        self.assertTrue(yaml.safe_load(path.read_text())["discuss"])
        self.assertEqual(self.chitty("show", ticket, "--json"), before)


class TestPlanLoopRun(PlanLoopCase):
    def test_failed_session_releases_clean_claim(self):
        self.add_ticket("Clean failure")
        self.add_ticket("Another ticket")
        ticket = json.loads(self.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
        os.environ["FAIL_MODE"] = "clean"
        result = self.run_loop("--loop")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len((self.tmp / "agent.json").read_text().splitlines()), 1)
        self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
        self.assertIn(ticket, result.stderr)
        self.assertIn("1", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        data = json.loads(self.chitty("show", ticket, "--json"))
        self.assertEqual((data["status"], data["owner"]), ("to-plan", None))
        self.assertFalse((self.root / ".worktrees" / f"plan-loop-{ticket.lower()}").exists())
        self.assertNotIn(f"plan/loop-{ticket.lower()}", self.git("branch", "--list"))

    def test_failed_session_with_work_keeps_claim(self):
        for mode in ("file", "commit", "record"):
            with self.subTest(mode=mode):
                self.add_ticket(mode)
                ticket = json.loads(self.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
                os.environ["FAIL_MODE"] = mode
                result = self.run_loop()
                self.assertEqual(result.returncode, 1)
                data = json.loads(self.chitty("show", ticket, "--json"))
                self.assertEqual((data["status"], data["owner"]), ("planning", "plan-loop"))
                worktree = self.root / ".worktrees" / f"plan-loop-{ticket.lower()}"
                self.assertTrue(worktree.is_dir())
                self.assertIn(f"plan/loop-{ticket.lower()}", self.git("branch", "--list"))
                log = json.loads((self.tmp / "agent.json").read_text().splitlines()[-1])
                session = log["args"][log["args"].index("--session-id") + 1]
                expected = f"cd {shlex.quote(str(worktree))} && " + shlex.join(
                    [sys.executable, str(self.agent), "--resume", session]
                )
                self.assertIn(expected, result.stderr)
                self.assertEqual(len(result.stderr.splitlines()), 1, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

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
        self.assertEqual(result.returncode, 0, result.stderr)
        claimed = tickets[-1]["id"]
        self.assertEqual(json.loads(self.chitty("show", claimed, "--json"))["status"], "planning")
        self.add_ticket("Unclaimed")
        (self.tmp / "agent.json").unlink()
        result = self.run_loop()
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn(str(WAITING_LIMIT), result.stdout)
        self.assertFalse((self.tmp / "agent.json").exists())
        self.assertEqual(len(json.loads(self.chitty("list", "-s", "to-plan", "--json"))), 1)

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
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("answers", json.loads(answered.read_text()))
        self.assertEqual(len(json.loads(self.chitty("list", "-s", "to-plan", "--json"))), 1)

    def test_loop_repeats_until_non_zero(self):
        self.add_ticket("First")
        self.add_ticket("Second")
        result = self.run_loop("--loop")
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertIn("No unowned to-plan tickets", result.stdout)
        self.assertEqual(len((self.tmp / "agent.json").read_text().splitlines()), 2)
        self.add_ticket("Missing")
        self.add_ticket("Unclaimed")
        os.environ["RECORD_MODE"] = "missing"
        result = self.run_loop("--loop")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len((self.tmp / "agent.json").read_text().splitlines()), 3)
        self.assertEqual(len(json.loads(self.chitty("list", "-s", "to-plan", "--json"))), 1)

    def test_claims_ticket_and_starts_session(self):
        self.add_ticket("First")
        self.add_ticket("Second")
        tickets = json.loads(self.chitty("list", "-s", "to-plan", "--json"))
        ticket = tickets[0]["id"]
        result = self.run_loop()
        self.assertEqual(result.returncode, 0, result.stderr)
        logs = (self.tmp / "agent.json").read_text().splitlines()
        self.assertEqual(len(logs), 1)
        log = json.loads(logs[0])
        worktree = self.root / ".worktrees" / f"plan-loop-{ticket.lower()}"
        self.assertEqual(log["cwd"], str(worktree))
        self.assertEqual(log["actor"], "plan-loop")
        args = log["args"]
        uuid.UUID(args[args.index("--session-id") + 1])
        self.assertEqual(args[args.index("--name") + 1], f"plan {ticket}")
        self.assertIn(str(self.root / "var" / "plan-loop" / f"{ticket}.yaml"), args[-1])
        self.assertEqual(
            subprocess.check_output(
                ["git", "branch", "--show-current"], cwd=worktree, text=True
            ).strip(),
            f"plan/loop-{ticket.lower()}",
        )
        planning = json.loads(self.chitty("list", "-s", "planning", "--json"))
        self.assertEqual([(t["id"], t["owner"]) for t in planning], [(ticket, "plan-loop")])
        self.assertEqual(len(json.loads(self.chitty("list", "-s", "to-plan", "--json"))), 1)
        self.chitty("edit", tickets[1]["id"], "--owner", "someone")
        (self.tmp / "agent.json").unlink()
        self.assertEqual(self.run_loop().returncode, 3)
        self.assertFalse((self.tmp / "agent.json").exists())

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
        with self.assertRaises(ValueError):
            validate_record(data)

    def test_agent_missing_or_invalid_record(self):
        for mode in ("missing", "invalid"):
            with self.subTest(mode=mode):
                self.add_ticket(mode)
                ticket = json.loads(self.chitty("list", "-s", "to-plan", "--json"))[0]["id"]
                os.environ["RECORD_MODE"] = mode
                result = self.run_loop()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(ticket, result.stderr)
                self.assertIn(
                    str(self.root / "var" / "plan-loop" / f"{ticket}.yaml"), result.stderr
                )
                planning = json.loads(self.chitty("list", "-s", "planning", "--json"))
                self.assertIn((ticket, "plan-loop"), [(t["id"], t["owner"]) for t in planning])

    def test_agent_invalid_split_off_record(self):
        self.add_ticket("Split")
        os.environ["RECORD_MODE"] = "split-invalid"
        result = self.run_loop()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(str(self.root / "var" / "plan-loop" / "HUMAN-9.yaml"), result.stderr)
        self.assertIn("questions outcome", result.stderr)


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
        self.assertEqual(result.returncode, 0, result.stderr)
        logs = (self.tmp / "agent.json").read_text().splitlines()
        self.assertEqual(len(logs), 1)
        log = json.loads(logs[0])
        self.assertEqual(log["cwd"], str(self.root))
        self.assertEqual(log["actor"], "plan-loop")
        self.assertEqual(log["args"][:2], ["--resume", "session"])
        self.assertEqual(len(json.loads(self.chitty("list", "-s", "to-plan", "--json"))), 1)

    def test_oldest_answered_and_missing_cwd(self):
        record = self.answered()
        older = record.with_name("TASK-older.yaml")
        data = json.loads(record.read_text())
        data.update(id="TASK-older", cwd=str(self.root / "missing"))
        older.write_text(json.dumps(data))
        os.utime(older, (1, 1))
        result = self.run_loop()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(str(older), result.stderr)
        self.assertIn("missing", result.stderr)
        self.assertFalse((self.tmp / "agent.json").exists())

    def test_optional_field_types(self):
        for extra in ({"discuss": 1}, {"answers": [None]}):
            data = dict(VALID, outcome="questions", questions=["q"], **extra)
            with self.assertRaises(ValueError):
                validate_record(data)

    def test_resumed_session_must_rewrite_record(self):
        record = self.answered()
        os.environ["KEEP_ANSWERS"] = "yes"
        try:
            result = self.run_loop()
        finally:
            del os.environ["KEEP_ANSWERS"]
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("TASK-42", result.stderr)
        self.assertIn(str(record), result.stderr)

    def test_discuss_is_never_resumed(self):
        self.answered(discuss=True)
        self.add_ticket("Unclaimed")
        result = self.run_loop()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(json.loads(self.chitty("list", "-s", "planning", "--json"))), 1)
        log = json.loads((self.tmp / "agent.json").read_text())
        self.assertIn("--session-id", log["args"])
        self.assertNotIn("--resume", log["args"])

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
        with self.assertRaises(ValueError):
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
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn(str(self.root / "var/plan-loop/TASK-42.yaml"), missing.stderr)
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
        self.assertEqual(result.returncode, 7, result.stderr)
        args, cwd, actor, path, stdin = json.loads(result.stdout)
        self.assertEqual(stdin, "terminal input")
        self.assertEqual(args, ["--resume", "session"])
        self.assertEqual(cwd, str(self.root))
        self.assertEqual(actor, "plan-loop")
        self.assertEqual(path.split(os.pathsep)[0], str(Path(sys.executable).parent))

    def test_run_skips_locked_answered_record(self):
        record = self.record()
        data = json.loads(record.read_text())
        data.update(outcome="questions", questions=["Why?"], answers=["Because"])
        record.write_text(json.dumps(data))
        with record.with_suffix(".lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = self.run_loop()
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertFalse((self.tmp / "agent.json").exists())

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
        self.assertTrue(started.exists(), "agent did not start")
        result = self.resume()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("loop is running", result.stderr)
        self.assertIn(str(record.with_suffix(".lock")), result.stderr)
        release.touch()
        stdout, stderr = process.communicate(timeout=10)
        self.assertEqual(process.returncode, 0, stdout + stderr)
        self.assertEqual(self.resume().returncode, 0)
