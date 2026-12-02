import os
import shutil
from datetime import date

from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty.check import check
from chitty.model import STATUSES
from chitty.store import Edit, Repo
from tests import examples
from tests.support import RepoTestCase

MESSAGE = "blocked, but every depends_on ticket is done; move it on or drop the dependencies"


class TestBlockedDependencies(RepoTestCase):
    @settings(max_examples=examples(50), deadline=None)
    @example("blocked", [("done", False)])
    @given(
        st.sampled_from(STATUSES),
        st.lists(st.tuples(st.sampled_from(STATUSES), st.booleans()), max_size=3),
    )
    def test_warns_only_when_every_dependency_is_done(self, status, dependencies):
        os.environ["CHITTY_ACTOR"] = "test-agent"
        shutil.rmtree(self.root / "chitty", ignore_errors=True)
        repo = Repo.open(self.root)
        context = repo.context("tasks")
        ids = []
        for index, (dep_status, archived) in enumerate(dependencies):
            stored = repo.add(
                context, f"Dependency {index}", "Description.", [], {}, date(2026, 1, 1)
            ).task
            ids.append(str(stored.id))
            path = stored.path
            path.write_text(path.read_text().replace("status: todo", f"status: {dep_status}"))
            if archived:
                context.archive_directory.mkdir(parents=True, exist_ok=True)
                path.rename(context.archive_directory / path.name)
        stored = repo.add(
            context, "Waiting", "Description.", [], {"depends_on": ids}, date(2026, 1, 1)
        ).task
        if status == "blocked":
            repo.edit(stored.id, Edit(status="blocked", note="Waiting for dependencies."))
        else:
            stored.path.write_text(
                stored.path.read_text().replace("status: todo", f"status: {status}")
            )
        warnings = [
            p
            for p in check(repo, repo.contexts(), [])
            if p.path == stored.path and p.severity == "warning" and p.message == MESSAGE
        ]
        assert len(warnings) == int(
            status == "blocked"
            and bool(dependencies)
            and all(s == "done" or archived for s, archived in dependencies)
        )

    def test_unresolved_unparseable_and_duplicate_dependencies_do_not_warn(self):
        os.environ["CHITTY_ACTOR"] = "test-agent"
        repo = Repo.open(self.root)
        context = repo.context("tasks")
        dependency = repo.add(context, "Dependency", "Description.", [], {}, date(2026, 1, 1)).task
        dependency.path.write_text(
            dependency.path.read_text().replace("status: todo", "status: done")
        )
        waiting = repo.add(
            context,
            "Waiting",
            "Description.",
            [],
            {"depends_on": [str(dependency.id)]},
            date(2026, 1, 1),
        ).task
        repo.edit(waiting.id, Edit(status="blocked", note="Waiting."))

        def warns():
            return any(
                p.path == waiting.path and p.message == MESSAGE
                for p in check(repo, repo.contexts(), [])
            )

        assert warns()
        original = dependency.path.read_text()
        dependency.path.write_text("not a ticket")
        assert not warns()
        dependency.path.write_text(original)
        duplicate = dependency.path.with_name(f"{dependency.id}--duplicate.md")
        duplicate.write_text(original)
        assert not warns()
        duplicate.unlink()
        dependency.path.unlink()
        assert not warns()

    def test_dependency_in_another_context_is_resolved_for_path_filter(self):
        os.environ["CHITTY_ACTOR"] = "test-agent"
        repo = Repo.open(self.root)
        other = repo.context("human")
        dependency = repo.add(other, "Other", "Description.", [], {}, date(2026, 1, 1)).task
        other.archive_directory.mkdir(parents=True, exist_ok=True)
        dependency.path.rename(other.archive_directory / dependency.path.name)
        waiting = repo.add(
            repo.context("tasks"),
            "Waiting",
            "Description.",
            [],
            {"depends_on": [str(dependency.id)]},
            date(2026, 1, 1),
        ).task
        repo.edit(waiting.id, Edit(status="blocked", note="Waiting."))
        assert any(
            p.path == waiting.path and p.message == MESSAGE
            for p in check(repo, [repo.context("tasks")], [waiting.path])
        )
