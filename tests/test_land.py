import os
import re

from hypothesis import given, settings
from hypothesis import strategies as st

from chitty import git, ids
from chitty.errors import ChittyError
from chitty.land import land
from chitty.store import Repo
from tests import examples
from tests.test_landing import LandingTestCase


class TestTaskLand(LandingTestCase):
    def test_land_ticket_branch(self):
        for rename in (False, True):
            with self.subTest(rename=rename):
                case = LandingTestCase()
                case.setUp()
                self.addCleanup(case.tearDown)
                os.chdir(case.worktree)
                args = ["edit", "TASK-1", "-s", "to-plan", "--note", "Needs planning."]
                if rename:
                    args += ["-t", "Renamed landing"]
                case.run_cli(*args)
                before = case.git("rev-parse", "main").strip()
                case.run_cli("land")
                self.assertEqual(case.git("rev-parse", "main^").strip(), before)
                os.chdir(case.root)
                case.run_cli("edit", "TASK-1", "-s", "planning")
                ticket = next((case.root / "chitty/tasks").glob("TASK-1--*.md"))
                self.assertIn("Needs planning.", ticket.read_text())
                if rename:
                    self.assertEqual(ticket.name, "TASK-1--renamed-landing.md")

    def test_task_land_guards(self):
        for reason in ("pass", "other-ticket", "non-ticket", "invalid"):
            with self.subTest(reason=reason):
                case = LandingTestCase()
                case.setUp()
                self.addCleanup(case.tearDown)
                os.chdir(case.worktree)
                case.run_cli("edit", "TASK-1", "-s", "to-plan", "--note", "Needs planning.")
                ticket = next((case.worktree / "chitty/tasks").glob("TASK-1--*.md"))
                expected = ""
                if reason == "other-ticket":
                    path = case.worktree / "chitty/tasks/TASK-2--other.md"
                    path.write_text(ticket.read_text())
                    expected = "TASK-2--other.md"
                elif reason == "non-ticket":
                    (case.worktree / "other.txt").write_text("other")
                    expected = "other.txt"
                elif reason == "invalid":
                    ticket.write_text(ticket.read_text().replace("title: Landing", "title: Wrong"))
                    expected = "filename slug is stale"
                if reason != "pass":
                    case.git("add", "--all", cwd=case.worktree)
                    case.git("commit", "--quiet", "-m", "extra change", cwd=case.worktree)
                before = case.git("rev-parse", "main")
                result = case.run_cli("land", exit_code=0 if reason == "pass" else 1)
                if reason == "pass":
                    self.assertNotEqual(case.git("rev-parse", "main"), before)
                else:
                    self.assertIn(expected, result.output)
                    self.assertEqual(case.git("rev-parse", "main"), before)


class TestLandUnconfiguredDirectory(LandingTestCase):
    def test_land_edit(self):
        path = self.root / "chitty/other/OTHER-1--x.md"
        path.parent.mkdir()
        path.write_text("original\n")
        self.git("add", "chitty/other")
        self.git("commit", "--quiet", "-m", "existing ticket")
        self.git("reset", "--hard", "main", cwd=self.worktree)
        self.git("branch", "-m", "plan/example", cwd=self.worktree)
        (self.worktree / path.relative_to(self.root)).write_text("edited\n")
        self.git("add", "chitty/other", cwd=self.worktree)
        self.git("commit", "--quiet", "-m", "edit ticket", cwd=self.worktree)
        before = self.git("rev-parse", "main").strip()
        os.chdir(self.worktree)
        self.run_cli("land")
        self.assertEqual(self.git("rev-parse", "main^").strip(), before)
        self.assertEqual(path.read_text(), "edited\n")


class TestPlanLand(LandingTestCase):
    @settings(max_examples=examples(4), deadline=None)
    @given(
        count=st.integers(1, 3), autocommit=st.booleans(), moved=st.booleans(), edited=st.booleans()
    )
    def test_land_tickets(self, count, autocommit, moved, edited):
        case = LandingTestCase()
        case.setUp()
        self.addCleanup(case.tearDown)
        case.git("branch", "-m", "plan/example", cwd=case.worktree)
        config = case.worktree / "chitty.toml"
        # Configuration must not change on the branch.
        if not autocommit:
            config.write_text(config.read_text().replace("autocommit = true", "autocommit = false"))
            case.git("add", "chitty.toml", cwd=case.worktree)
            case.git("commit", "--quiet", "-m", "config", cwd=case.worktree)
            case.git("cherry-pick", "plan/example", cwd=case.root)
            case.git("reset", "--hard", "main", cwd=case.worktree)
        existing = next((case.worktree / "chitty/tasks").glob("TASK-1--*.md"))
        for index in range(count):
            if edited and index == count - 1:
                existing.write_text(existing.read_text().replace("Description.", "Edited body."))
                continue
            ticket_id = "TASK-ABCDEF" if index == 0 else f"TASK-{index + 2}"
            path = case.worktree / f"chitty/tasks/{ticket_id}--new-{index}.md"
            provisional = "provisional: true\n" if index == 0 else ""
            path.write_text(
                f"---\ntitle: New {index}\nstatus: todo\ncreated: 2026-01-01\n"
                f"{provisional}---\n\n## Description\n\nBody {index}.\n"
            )
        case.git("add", "chitty/tasks", cwd=case.worktree)
        case.git("commit", "--quiet", "-m", "tickets", cwd=case.worktree)
        if moved:
            path = case.root / "chitty/human/HUMAN-1--unrelated.md"
            path.parent.mkdir(exist_ok=True)
            path.write_text(
                "---\ntitle: Unrelated\nstatus: todo\ncreated: 2026-01-01\n---\n"
                "\n## Description\n\nUnrelated body.\n"
            )
            case.git("add", "chitty/human")
            case.git("commit", "--quiet", "-m", "main change")

        # Snapshot all tracked files, adding the independent main-only ticket when present.
        def snapshot(root):
            files = case.git("ls-files", "-z", cwd=root).split("\0")
            return {name: (root / name).read_bytes() for name in files if name}

        expected = snapshot(case.worktree)
        if moved:
            name = "chitty/human/HUMAN-1--unrelated.md"
            expected[name] = (case.root / name).read_bytes()
        before = case.git("rev-parse", "main").strip()
        land(Repo.open(case.worktree))
        actual = snapshot(case.root)

        # Renumbering changes the provisional filename and front matter, not its body.
        provisional = "chitty/tasks/TASK-ABCDEF--new-0.md"
        final = None
        if provisional in expected:
            final = next(name for name in actual if name.endswith("--new-0.md"))
            expected[final] = expected.pop(provisional)
        self.assertEqual(set(actual), set(expected))
        for name, content in expected.items():
            if name.startswith(("chitty/tasks/", "chitty/human/")):
                task_id, _ = ids.parse_filename(name.rsplit("/", 1)[-1])
                self.assertIsInstance(task_id.number, int)
                self.assertNotIn(b"provisional: true", actual[name])
                body = actual[name].split(b"\n---\n", 1)[1]
                if name == final:
                    body, removed = re.subn(
                        rb"\n## History\n\n- [^\n]+: renumbered from TASK-ABCDEF\n$",
                        b"",
                        body,
                    )
                    self.assertEqual(removed, 1)
                self.assertEqual(body, content.split(b"\n---\n", 1)[1], name)
            else:
                self.assertEqual(actual[name], content, name)
        self.assertEqual(case.git("rev-parse", "main^").strip(), before)
        changed_ids = []
        for index in range(count):
            if edited and index == count - 1:
                changed_ids.append("TASK-1")
            else:
                ticket = next((case.root / "chitty/tasks").glob(f"*--new-{index}.md"))
                changed_ids.append(ticket.name.split("--")[0])
        changed_ids.sort()
        self.assertEqual(
            case.git("log", "-1", "--format=%s").strip(), "chitty: plan " + ", ".join(changed_ids)
        )
        for index in range(count):
            if edited and index == count - 1:
                self.assertIn(
                    "Edited body.", (case.root / existing.relative_to(case.worktree)).read_text()
                )
                continue
            ticket = next((case.root / "chitty/tasks").glob(f"*--new-{index}.md"))
            self.assertIn(f"Body {index}.", ticket.read_text())
            self.assertNotIn("provisional: true", ticket.read_text())

    def test_refusals(self):
        for reason in ("branch", "dirty", "non-ticket", "empty", "conflict"):
            with self.subTest(reason=reason):
                case = LandingTestCase()
                case.setUp()
                self.addCleanup(case.tearDown)
                if reason != "branch":
                    case.git("branch", "-m", "plan/example", cwd=case.worktree)
                ticket = next((case.worktree / "chitty/tasks").glob("TASK-1--*.md"))
                if reason in ("branch", "conflict"):
                    ticket.write_text(ticket.read_text() + "branch change\n")
                    case.git("add", "chitty/tasks", cwd=case.worktree)
                    case.git("commit", "--quiet", "-m", "change", cwd=case.worktree)
                if reason == "dirty":
                    ticket.write_text(ticket.read_text() + "dirty\n")
                if reason == "non-ticket":
                    (case.worktree / "chitty/tasks/notes.txt").write_text("not a ticket")
                    case.git("add", "chitty/tasks", cwd=case.worktree)
                    case.git("commit", "--quiet", "-m", "notes", cwd=case.worktree)
                if reason == "conflict":
                    main_ticket = case.root / ticket.relative_to(case.worktree)
                    main_ticket.write_text(main_ticket.read_text() + "main change\n")
                    case.git("add", "chitty/tasks")
                    case.git("commit", "--quiet", "-m", "main change")
                main_before = case.git("rev-parse", "main")
                branch_before = case.git("rev-parse", "HEAD", cwd=case.worktree)
                with self.assertRaises(ChittyError):
                    land(Repo.open(case.worktree))
                self.assertEqual(case.git("rev-parse", "main"), main_before)
                self.assertEqual(case.git("rev-parse", "HEAD", cwd=case.worktree), branch_before)
                self.assertFalse(git.rebase_in_progress(case.worktree))
