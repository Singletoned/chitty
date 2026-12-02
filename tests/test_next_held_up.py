from tests.test_cli import CliTestCase


class TestNextHeldUp(CliTestCase):
    def test_low_blocker_of_high_ticket_comes_first(self):
        self.json("add", "Low", "-d", "Description.", "--priority", "low")
        self.json("add", "Medium", "-d", "Description.", "--priority", "medium")
        self.json(
            "add",
            "High",
            "-d",
            "Description.",
            "-s",
            "planning",
            "--priority",
            "high",
            "--depends-on",
            "TASK-1",
        )
        result = self.run_cli("next")
        self.assertEqual(result.stdout, "work TASK-1\n")
        self.json("edit", "TASK-3", "--rm-depends-on", "TASK-1")
        result = self.run_cli("next")
        self.assertEqual(result.stdout, "work TASK-2\n")
