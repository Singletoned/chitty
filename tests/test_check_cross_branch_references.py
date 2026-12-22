import subprocess

import pytest

from tests.conftest import CliRepo


class CrossBranchReferencesRepo(CliRepo):
    def set_up(self) -> None:
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("branch", "-M", "main")
        self.run("add", "-s", "todo", "One", "-d", "Describe.")
        self.commit("initial")
        self.initial_commit = self.git("rev-parse", "HEAD")

    def git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args], cwd=self.root, check=True, capture_output=True, text=True
        )
        return result.stdout.strip()

    def commit(self, message: str) -> None:
        self.git("add", "--all")
        self.git("commit", "--quiet", "--allow-empty", "-m", message)

    def add_second(self) -> None:
        self.run("add", "-s", "todo", "Two", "-d", "Describe.")
        self.commit("second task")

    def check_reference(
        self, subtests: pytest.Subtests, field: str, location: str, missing: bool
    ) -> None:
        with subtests.test(field=field, location=location):
            self.git("checkout", "main")
            subprocess.run(
                ["git", "branch", "-D", "other"],
                cwd=self.root,
                capture_output=True,
                check=False,
            )
            self.git("reset", "--hard", self.initial_commit)
            self.git("clean", "-fd")
            if location == "active":
                self.add_second()
            elif location == "archived":
                self.add_second()
                self.run("archive", "2")
                self.commit("archive second")
            elif location == "other branch":
                self.git("checkout", "-B", "other", "main")
                source = self.root / "chitty/tasks/TASK-1--one.md"
                target = self.root / "chitty/tasks/TASK-2--two.md"
                target.write_text(source.read_text().replace("title: One", "title: Two"))
                self.commit("second task")
                self.git("checkout", "main")
            path = self.root / "chitty/tasks/TASK-1--one.md"
            reference = "depends_on:\n  - TASK-2" if field == "depends_on" else "parent: TASK-2"
            text = path.read_text()
            text = text.replace("status: todo\n", f"status: todo\n{reference}\n")
            path.write_text(text)
            self.commit("add reference")
            show = self.run(
                "show", "2", exit_code=1 if location in {"nowhere", "other branch"} else 0
            )
            check = self.run("check", exit_code=1 if missing else 0)
            assert ("no such task" in check.stdout) == (show.exit_code != 0)
            if missing:
                assert f"{field} TASK-2: no such task" in check.stdout


@pytest.fixture
def branches(cli: CliRepo) -> CrossBranchReferencesRepo:
    case = CrossBranchReferencesRepo(cli.tmp, cli.root, cli.config_home)
    case.set_up()
    return case


def test_reference_existence_matches_show(
    branches: CrossBranchReferencesRepo, subtests: pytest.Subtests
):
    """`check` reports a dependency as missing exactly when `show` cannot find it, so the two
    commands agree on what exists.
    """
    for field in ("depends_on",):
        for location, missing in (
            ("active", False),
            ("archived", False),
            ("other branch", True),
            ("nowhere", True),
        ):
            branches.check_reference(subtests, field, location, missing)


def test_malformed_task_on_another_branch_is_not_read(
    branches: CrossBranchReferencesRepo,
):
    """A malformed ticket on another branch neither resolves a reference nor errors, so one bad
    branch can't break `check`.
    """
    branches.git("checkout", "-b", "broken")
    malformed = branches.root / "chitty/tasks/TASK-3--broken.md"
    malformed.write_text("not task frontmatter\n")
    branches.commit("malformed task")
    branches.git("checkout", "main")
    task = branches.root / "chitty/tasks/TASK-1--one.md"
    task.write_text(
        task.read_text().replace("status: todo\n", "status: todo\ndepends_on:\n  - TASK-3\n")
    )
    branches.commit("reference malformed task")

    result = branches.run("check", exit_code=1)

    assert "depends_on TASK-3: no such task" in result.stdout
    assert "file must start with '---' frontmatter" not in result.stderr


def test_edit_on_another_branch_writes_local_copy(
    branches: CrossBranchReferencesRepo,
):
    """On a branch behind `main`, `edit` can depend on a ticket only `main` has and writes the
    branch's own copy.
    """
    branches.git("checkout", "-B", "b", "main")
    branches.git("checkout", "main")
    branches.add_second()
    branches.git("checkout", "b")

    branches.run("edit", "1", "--depends-on", "2")

    assert "TASK-2" in (branches.root / "chitty/tasks/TASK-1--one.md").read_text()
