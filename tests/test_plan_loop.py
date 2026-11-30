import json
import os
import subprocess
import sys
import uuid
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from scripts.plan_loop import REQUIRED, validate_record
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


class TestPlanLoopRun(RepoTestCase):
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
        self.agent.write_text("""import json, os, pathlib, re, sys
args = sys.argv[1:]
prompt = args[args.index("-p") + 1]
ticket = re.search(r"Plan ticket (\\S+)", prompt).group(1)
record = pathlib.Path(re.search(r"record to (\\S+);", prompt).group(1))
log = {"args": args, "cwd": os.getcwd(), "actor": os.environ["CHITTY_ACTOR"]}
with pathlib.Path(os.environ["AGENT_LOG"]).open("a") as f:
    f.write(json.dumps(log) + "\\n")
if os.environ.get("RECORD_MODE") == "missing": sys.exit(0)
if os.environ.get("RECORD_MODE") == "invalid": record.write_text("outcome: wrong\\n"); sys.exit(0)
data = {"id": ticket, "session": args[args.index("--session-id") + 1],
        "cwd": os.getcwd(), "outcome": "ready", "summary": "One. Two. Three.",
        "changes": "No changes.", "cold_read": "Passed.", "questions": []}
record.write_text(json.dumps(data))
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

    def run_loop(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "run"],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
        )

    def add_ticket(self, title):
        self.chitty("add", title, "-d", "Description", "-s", "to-plan")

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
