import json
import os
import re
import subprocess
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.model import RENUMBERABLE_STATUSES, STATUSES
from chitty.store import Repo
from tests import examples
from tests.support import CONFIG, RepoTestCase
from tests.test_cli import CliTestCase
from tests.test_source_copy_errors import SourceCopyErrorChecks


def build_provisional_repo(root: Path, provisional: int) -> None:
    (root / "chitty.toml").write_text(CONFIG.replace("autocommit = false", "autocommit = true"))

    def git(*args):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)

    git("init", "-b", "main")
    git("config", "user.name", "Tester")
    git("config", "user.email", "tester@example.com")
    run_cli = CliTestCase().run_cli
    run_cli("add", "Numbered", "-d", "Fixture.")
    git("switch", "-c", "feature")
    for i in range(provisional):
        run_cli("add", f"P{i}", "-d", "Fixture.")
    git("switch", "main")
    git("merge", "feature")


def build_split_repo(
    root: Path, main_count: int, branch_count: int, linked: bool
) -> tuple[set[str], dict[Path, bytes]]:
    build_provisional_repo(root, main_count)
    tasks = root / "chitty/tasks"
    main_provisional = sorted(tasks.glob("TASK-*--p*.md"))
    if linked and main_provisional:
        numbered = next(tasks.glob("TASK-1--*.md"))
        task_id = main_provisional[0].name.split("--")[0]
        numbered.write_text(
            numbered.read_text().replace("status: ", f"depends_on: [{task_id}]\nstatus: ")
        )
        subprocess.run(["git", "add", str(numbered)], cwd=root, check=True)
        subprocess.run(
            ["git", "commit", "-m", "Link fixture"], cwd=root, check=True, capture_output=True
        )
    before = {p: p.read_bytes() for p in (root / "chitty").rglob("*") if p.is_file()}
    subprocess.run(["git", "switch", "-c", "split"], cwd=root, check=True, capture_output=True)
    for i in range(branch_count):
        CliTestCase().run_cli("add", f"Branch {i}", "-d", "Fixture.")
    branch_ids = {p.name.split("--")[0] for p in tasks.glob("TASK-*--branch-*.md")}
    return branch_ids, before


class TestRenumberOutsideGit(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.old = self.root / "chitty/tasks/TASK-AAAAAA--alpha.md"
        self.old.parent.mkdir(parents=True)
        self.old.write_text(
            "---\ntitle: Alpha\nstatus: todo\ncreated: 2026-01-01\n"
            "provisional: true\n---\n\n## Description\n\nFixture.\n"
        )
        patcher = mock.patch.dict(os.environ, {"CHITTY_ACTOR": "tester"})
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_without_autocommit(self):
        changes = Repo.open(self.root).renumber_provisional().changes
        assert [str(change.task.id) for change in changes] == ["TASK-1"]
        assert (self.old.parent / "TASK-1--alpha.md").is_file()
        assert not self.old.exists()
        assert not (self.root / ".git").exists()

    def test_autocommit_requires_git_without_changes(self):
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        before = {
            p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()
        }
        with pytest.raises(ChittyError) as caught:
            Repo.open(self.root).renumber_provisional()
        assert "requires" in str(caught.value)
        assert "to be in a Git work tree" in str(caught.value)
        assert before == {
            p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()
        }
        assert not (self.root / ".git").exists()


class TestPrepareRenumbering(RepoTestCase):
    git = SourceCopyErrorChecks.git
    init_git = SourceCopyErrorChecks.init_git
    commit = SourceCopyErrorChecks.commit

    def fixture(self):
        self.init_git()

        def put(name, title, extra="", body="Fixture."):
            path = self.root / "chitty" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                f"---\ntitle: {title}\nstatus: todo\ncreated: 2026-01-01\n"
                f"{extra}---\n\n## Description\n\n{body}\n"
            )

        put("tasks/archive/TASK-AAAAAA--alpha.md", "Alpha", "provisional: true\n")
        put("tasks/TASK-BAAAAA--beta.md", "Beta", "provisional: true\ndepends_on: [TASK-AAAAAA]\n")
        put(
            "tasks/TASK-3--after-task-aaaaaa.md",
            "After TASK-AAAAAA",
            "depends_on: [TASK-BAAAAA]\n",
            "TASK-AAAAAA TASK-BAAAAA TASK-4\n\n## History\n\n"
            "- 2026-01-01T00:00:00Z tester: TASK-AAAAAA",
        )
        put("human/HUMAN-1--old-name.md", "Human one")
        self.commit()

    def test_prepare(self):
        self.fixture()
        before = {p: p.read_bytes() for p in (self.root / "chitty").rglob("*") if p.is_file()}
        repo = Repo.open(self.root)
        mapping, writable, _, _ = repo._plan_provisional_renumbering(None)
        assert {str(k): str(v) for k, v in mapping.items()} == {
            "TASK-AAAAAA": "TASK-5",
            "TASK-BAAAAA": "TASK-6",
        }
        with mock.patch.dict(os.environ, {"CHITTY_ACTOR": "tester"}):
            result = repo._prepare_renumbering(mapping, writable)
        assert len(result) == 3
        entries = {str(old.id): (old, task, path) for old, task, path in result}
        assert set(entries) == {"TASK-AAAAAA", "TASK-BAAAAA", "TASK-3"}
        for old_id, expected in [
            ("TASK-AAAAAA", "tasks/archive/TASK-5--alpha.md"),
            ("TASK-BAAAAA", "tasks/TASK-6--beta.md"),
            ("TASK-3", "tasks/TASK-3--after-task-5.md"),
        ]:
            old, task, path = entries[old_id]
            assert path == self.root / "chitty" / expected
            if old_id != "TASK-3":
                assert task.frontmatter.provisional is None
                assert task.frontmatter.moved_from == old_id
                history = task.section("History") or ""
                assert history.rstrip().splitlines()[-1].endswith(f"renumbered from {old_id}")
        assert entries["TASK-BAAAAA"][1].frontmatter.depends_on == ["TASK-5"]
        old, task, _ = entries["TASK-3"]
        assert task.frontmatter.depends_on == ["TASK-6"]
        assert "TASK-5 TASK-6 TASK-4" in (task.section("Description") or "")
        assert task.section("History") == old.task.section("History")
        assert before == {
            p: p.read_bytes() for p in (self.root / "chitty").rglob("*") if p.is_file()
        }

    def test_failed_commit_restores_transaction(self):
        self.fixture()
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        self.commit()
        hook = self.root / ".git/hooks/pre-commit"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)

        def snapshot():
            files = {p: p.read_bytes() for p in (self.root / "chitty").rglob("*") if p.is_file()}
            return (
                files,
                self.git("rev-parse", "HEAD"),
                self.git("ls-files", "-s"),
                self.git("status", "--porcelain"),
            )

        before = snapshot()
        with (
            mock.patch.dict(os.environ, {"CHITTY_ACTOR": "tester"}),
            pytest.raises(ChittyError, match="autocommit failed"),
        ):
            Repo.open(self.root).renumber_provisional()
        assert snapshot() == before

    def test_transaction(self):
        self.fixture()
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        self.commit()
        repo = Repo.open(self.root)
        human = self.root / "chitty/human/HUMAN-1--old-name.md"
        human_before = human.read_bytes()
        mapping, writable, _, _ = repo._plan_provisional_renumbering(None)
        with (
            mock.patch.dict(os.environ, {"CHITTY_ACTOR": "tester"}),
            mock.patch("chitty.store.datetime") as clock,
        ):
            clock.now.return_value = datetime(2026, 1, 1, tzinfo=UTC)
            prepared = repo._prepare_renumbering(mapping, writable)
            count = int(self.git("rev-list", "--count", "HEAD"))
            changes = repo.renumber_provisional().changes
        assert {str(c.task.id) for c in changes} == {"TASK-5", "TASK-6"}
        assert int(self.git("rev-list", "--count", "HEAD")) == count + 1
        message = self.git("show", "-s", "--format=%B", "HEAD")
        for task_id in ("TASK-3", "TASK-5", "TASK-6"):
            assert f"Task: {task_id}" in message
        names = self.git("show", "--name-status", "--format=", "--no-renames", "HEAD")
        for old, task, path in prepared:
            assert not old.path.exists()
            assert path.read_text() == task.render()
            assert f"D\t{old.path.relative_to(self.root)}" in names
            assert f"A\t{path.relative_to(self.root)}" in names
        assert human.read_bytes() == human_before
        head = self.git("rev-parse", "HEAD")
        before = {p: p.read_bytes() for p in (self.root / "chitty").rglob("*") if p.is_file()}
        assert repo.renumber_provisional().changes == ()
        assert self.git("rev-parse", "HEAD") == head
        assert before == {p: p.read_bytes() for p in before}


class TestCliProvisionalRenumbering(CliTestCase):
    def git(self, *args):
        import subprocess

        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout

    def fixture(self):
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace("autocommit = false", "autocommit = true"))
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Tester")
        self.git("config", "user.email", "tester@example.com")
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        self.git("switch", "-c", "feature")
        self.run_cli("add", "One", "-d", "Fixture.")
        self.run_cli("add", "Two", "-d", "Fixture.")
        self.git("switch", "main")
        self.git("merge", "feature")

    def test_reports_passed_over_mention(self):
        build_provisional_repo(self.root, 1)
        numbered = next((self.root / "chitty/tasks").glob("TASK-1--*.md"))
        numbered.write_text(numbered.read_text().replace("Fixture.", "See TASK-2."))
        self.git("add", ".")
        self.git("commit", "-m", "Mention next number")
        result = self.run_cli("renumber")
        assert "TASK-3" in result.stdout
        assert "passed over TASK-2: mentioned in TASK-1" in result.stderr

    def test_path_reports_new_owner_without_duplicates(self):
        build_provisional_repo(self.root, 1)
        path = next((self.root / "chitty/tasks").glob("TASK-*--p*.md"))
        path.write_text(path.read_text().replace("Fixture.", "TASK-2 TASK-2."))
        self.git("add", ".")
        self.git("commit", "-m", "Mention next number")
        result = self.run_cli("renumber", str(path))
        assert "passed over TASK-2: mentioned in TASK-3" in result.stderr

    @settings(max_examples=examples(15), deadline=None)
    @example(statuses=["todo", "done"])
    @given(statuses=st.lists(st.sampled_from(STATUSES), min_size=1, max_size=4))
    def test_only_unstarted_provisional_tickets_are_renumbered(self, statuses):
        root = Path(tempfile.mkdtemp(dir=self.tmp))
        previous = Path.cwd()
        try:
            os.chdir(root)
            assert RENUMBERABLE_STATUSES == STATUSES[:6]
            build_provisional_repo(root, len(statuses))
            paths = sorted((root / "chitty/tasks").glob("TASK-*--p*.md"))
            ids = [path.name.split("--")[0] for path in paths]
            before = {}
            for i, (path, status) in enumerate(zip(paths, statuses, strict=True)):
                text = path.read_text().replace("status: todo", f"status: {status}")
                text = text.replace("Fixture.", f"Fixture. See {ids[(i + 1) % len(ids)]}.")
                path.write_text(text)
                before[path] = text
            subprocess.run(["git", "add", "."], check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "Set statuses"], check=True, capture_output=True)
            result = self.run_cli("renumber")
            mapping = {
                parts[1]: parts[3] for line in result.stdout.splitlines() if (parts := line.split())
            }
            expected = {
                task_id
                for task_id, status in zip(ids, statuses, strict=True)
                if status in RENUMBERABLE_STATUSES
            }
            assert set(mapping) == expected
            assert "not renumbered" not in result.stderr
            for path, status in zip(paths, statuses, strict=True):
                if status not in RENUMBERABLE_STATUSES:
                    text = before[path]
                    for old, new in mapping.items():
                        text = text.replace(old, new)
                    assert path.read_text() == text
                    assert "provisional: true" in text
        finally:
            os.chdir(previous)

    def test_explicit_done_provisional_is_refused_without_changes(self):
        build_provisional_repo(self.root, 1)
        path = next((self.root / "chitty/tasks").glob("TASK-*--p*.md"))
        path.write_text(path.read_text().replace("status: todo", "status: done"))
        self.git("add", ".")
        self.git("commit", "-m", "Finish ticket")
        before = {p: p.read_bytes() for p in (self.root / "chitty").rglob("*.md")}
        head = self.git("rev-parse", "HEAD")
        result = self.run_cli("renumber", str(path), exit_code=1)
        assert f"cannot renumber {path.name.split('--')[0]}: status done" in result.stderr
        assert before == {p: p.read_bytes() for p in before}
        assert self.git("rev-parse", "HEAD") == head
        assert self.git("status", "--porcelain") == ""

    def test_unconfigured_link_skips_provisional(self):
        self.git("init", "-b", "main")
        self.git("config", "user.name", "Tester")
        self.git("config", "user.email", "tester@example.com")

        def put(location, task_id, provisional=False):
            path = self.root / "chitty" / location / f"{task_id}--example.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            flag = "provisional: true\n" if provisional else ""
            path.write_text(
                f"---\ntitle: example\nstatus: todo\ncreated: 2026-01-01\n{flag}---\n"
                "\n## Description\n\nFixture.\n"
            )
            return path

        put("tasks", "TASK-AAAAAA", provisional=True)
        blocked = put("tasks", "TASK-BAAAAA", provisional=True)
        other = put("other", "OTHER-1")
        other.write_text(
            other.read_text().replace("status: todo\n", "status: todo\ndepends_on: [TASK-BAAAAA]\n")
        )
        self.git("add", ".")
        self.git("commit", "-m", "fixture")
        repo = Repo.open(self.root)
        with pytest.raises(
            ChittyError, match="cannot renumber TASK-BAAAAA: OTHER-1 links to it in depends_on"
        ):
            repo._plan_provisional_renumbering((TaskId.parse("TASK-BAAAAA"),))
        result = self.run_cli("renumber")
        assert len(result.stdout.splitlines()) == 1
        assert "renumbered TASK-AAAAAA -> TASK-1 " in result.stdout
        assert "not renumbered TASK-BAAAAA: OTHER-1 links to it in depends_on" in result.stderr
        assert "provisional: true" in blocked.read_text()

    @settings(max_examples=examples(5), deadline=None)
    @given(provisional=st.integers(min_value=0, max_value=3))
    def test_renumber_is_idempotent(self, provisional):
        root = Path(tempfile.mkdtemp(dir=self.tmp))
        previous = Path.cwd()
        try:
            os.chdir(root)
            build_provisional_repo(root, provisional)
            first = self.run_cli("renumber")
            lines = first.stdout.splitlines()
            assert len(lines) == provisional
            assert all(line.startswith("renumbered ") for line in lines)
            head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True)
            before = {p: p.read_bytes() for p in (root / "chitty").rglob("*") if p.is_file()}
            second = self.run_cli("renumber")
            assert second.stderr.strip() == "nothing to renumber"
            assert subprocess.check_output(["git", "rev-parse", "HEAD"], text=True) == head
            assert before == {
                p: p.read_bytes() for p in (root / "chitty").rglob("*") if p.is_file()
            }
        finally:
            os.chdir(previous)

    @settings(max_examples=examples(5), deadline=None)
    @example(main_count=1, branch_count=1, linked=True)
    @given(main_count=st.integers(0, 3), branch_count=st.integers(1, 3), linked=st.booleans())
    def test_branch_renumbers_only_added_tickets(self, main_count, branch_count, linked):
        root = Path(tempfile.mkdtemp(dir=self.tmp))
        previous = Path.cwd()
        try:
            os.chdir(root)
            branch_ids, before = build_split_repo(root, main_count, branch_count, linked)
            assert len(branch_ids) == branch_count
            result = self.run_cli("renumber")
            lines = result.stdout.splitlines()
            assert len(lines) == branch_count
            assert {line.split()[1] for line in lines} == branch_ids
            assert before == {p: p.read_bytes() for p in before}
        finally:
            os.chdir(previous)

    def test_mentions_are_skipped_but_do_not_raise_start(self):
        build_provisional_repo(self.root, 1)
        numbered = next((self.root / "chitty/tasks").glob("TASK-1--*.md"))
        numbered.write_text(numbered.read_text().replace("Fixture.", "TASK-9999 and TASK-2."))
        self.git("add", str(numbered))
        self.git("commit", "-m", "Mention unused numbers")
        result = self.run_cli("renumber", "--json")
        assert [item["id"] for item in json.loads(result.stdout)] == ["TASK-3"]

    def test_branch_containing_main_renumbers_and_commits(self):
        self.fixture()
        self.git("switch", "-c", "fresh")
        self.run_cli("add", "Fresh", "-d", "Fixture.")
        before = self.git("rev-parse", "HEAD")
        result = self.run_cli("renumber")
        assert len(result.stdout.splitlines()) == 1
        assert before != self.git("rev-parse", "HEAD")
        assert "chitty: renumber" in self.git("log", "-1", "--format=%s")
        assert self.git("branch", "--show-current").strip() == "fresh"

    def test_main(self):
        self.fixture()
        old = sorted(p.name.split("--")[0] for p in (self.root / "chitty/tasks").glob("TASK-*.md"))
        result = self.run_cli("renumber")
        lines = result.stdout.splitlines()
        assert len(lines) == 2
        for i, old_id in enumerate(old, 1):
            assert re.search(
                rf"^renumbered {old_id} -> TASK-{i} /.*TASK-{i}--.*\.md$", lines[i - 1]
            )
        assert self.run_cli("renumber").stderr.strip() == "nothing to renumber"

    def test_json(self):
        self.fixture()
        old = sorted(p.name.split("--")[0] for p in (self.root / "chitty/tasks").glob("TASK-*.md"))
        result = self.run_cli("renumber", "--json")
        items = json.loads(result.stdout)
        assert len(items) == 2
        assert [item["id"] for item in items] == ["TASK-1", "TASK-2"]
        assert [item["moved_from"] for item in items] == old
        result = self.run_cli("renumber", "--json")
        assert json.loads(result.stdout) == []
        assert result.stderr.strip() == "nothing to renumber"
        self.git("switch", "feature")
        result = self.run_cli("renumber", "--json")
        assert json.loads(result.stdout) == []
        assert result.stderr.strip() == "rebase onto main first; nothing changed"

    def test_outside_git(self):
        for ident, title in [("AAAAAA", "Alpha"), ("BAAAAA", "Beta")]:
            path = self.root / f"chitty/tasks/TASK-{ident}--{title.lower()}.md"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                f"---\ntitle: {title}\nstatus: todo\ncreated: 2026-01-01\n"
                "provisional: true\n---\n\n## Description\n\nFixture.\n"
            )
        result = self.run_cli("renumber")
        assert len(result.stdout.splitlines()) == 2
        assert all(line.startswith("renumbered ") for line in result.stdout.splitlines())

    def test_outside_git_after_prefix_change(self):
        for _ in range(3):
            self.run_cli("add", "Old", "-d", "Text.")
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace('prefix = "TASK"', 'prefix = "TK"'))
        provisional = self.root / "chitty/tasks/TK-AAAAAA--alpha.md"
        provisional.write_text(
            "---\ntitle: Alpha\nstatus: todo\ncreated: 2026-01-01\n"
            "provisional: true\n---\n\n## Description\n\nFixture.\n"
        )
        result = self.run_cli("renumber")
        assert "TK-AAAAAA -> TK-1 " in result.stdout
        assert (provisional.parent / "TK-1--alpha.md").is_file()
        assert not (self.root / ".git").exists()

    def test_off_main(self):
        self.fixture()
        (self.root / "advance").write_text("advance")
        self.git("add", "advance")
        self.git("commit", "-m", "advance main")
        for args in [("switch", "feature"), ("switch", "--detach")]:
            self.git(*args)
            before = {p: p.read_bytes() for p in (self.root / "chitty").rglob("*.md")}
            status = self.git("status", "--porcelain")
            result = self.run_cli("renumber")
            assert result.stderr.strip() == "rebase onto main first; nothing changed"
            assert before == {p: p.read_bytes() for p in (self.root / "chitty").rglob("*.md")}
            assert status == self.git("status", "--porcelain")

    def test_invalid_config(self):
        self.fixture()
        (self.root / "chitty.toml").write_text("bad = [\n")
        assert "invalid TOML" in self.run_cli("renumber", exit_code=1).stderr
