import os
import tempfile
import textwrap
import unittest
from datetime import date
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from chitty.import_backlog import convert
from chitty.model import TaskError, new_task, parse
from tests.test_cli import CliTestCase
from tests.test_init_workflow import unconfigured_worktree

SAMPLE = (Path(__file__).parent / "fixtures/backlog/task-7.3.md").read_text()


class TestWorktreeImport(CliTestCase):
    def test_import_after_first_time_init(self):
        worktree, git = unconfigured_worktree(self)
        os.chdir(worktree)
        self.run_cli("init")
        git("add", "--all", cwd=worktree)
        git("commit", "-m", "initialize", cwd=worktree)
        legacy = worktree / "backlog/tasks"
        legacy.mkdir(parents=True)
        (legacy / "task-1.md").write_text(
            "---\nid: TASK-1\ntitle: Legacy\nstatus: To Do\n"
            "created_date: '2026-10-20'\n---\n\n## Description\n\nLegacy description.\n"
        )
        git("add", "--all", cwd=worktree)
        git("commit", "-m", "legacy", cwd=worktree)
        self.run_cli("import", "backlog-md")
        self.assertEqual(self.json("show", "TASK-1")["title"], "Legacy")


class TestSanitizeSectionText(unittest.TestCase):
    @given(
        st.lists(st.sampled_from(["text", "", "---", "===", "--"]), max_size=12),
        st.sampled_from(["```", "````", "~~~", "~~~~"]),
    )
    def test_separates_setext_underlines_outside_fences(self, lines, fence):
        from chitty.import_backlog import sanitize_section_text

        block = f"{fence}\ninside\n---\n{fence}"
        text = "\n".join([*lines, "", block, *lines])
        result = sanitize_section_text(text)
        self.assertIn(block, result)
        self.assertEqual(sanitize_section_text(result), result)
        task = new_task("Example", date(2026, 1, 1), "Description", [], {})
        parse(task.with_section("Notes", result).render())


class TestImportBacklog(unittest.TestCase):
    def test_comments_with_separator_and_error_context(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "legacy.md"
            header = (
                "---\nid: TASK-high.1\ntitle: Legacy\nstatus: To Do\n"
                "created_date: '2026-01-01'\n---\n"
            )
            path.write_text(
                header + "## Implementation Notes\ntext\n---\n## Comments\ncomment\n---\n"
            )
            task = convert(path).task
            self.assertIn("text\n\n---", task.section("Notes") or "")
            self.assertIn("comment\n\n---", task.section("Notes") or "")
            parse(task.render())
            path.write_text(header + "## Description\n# Heading\n")
            with self.assertRaises(TaskError) as error:
                convert(path)
            self.assertIn(str(path), str(error.exception))
            self.assertIn("TASK-high.1", str(error.exception))

    def test_maps_legacy_file_to_valid_task_and_reports_loss(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "task-7.3.md"
            path.write_text(textwrap.dedent(SAMPLE))
            converted = convert(path)

        task = converted.task
        self.assertEqual(converted.old_id, "TASK-7.3")
        self.assertEqual(task.frontmatter.status, "backlog")
        self.assertEqual(task.section("History"), "- 2026-10-20 → backlog")
        self.assertEqual(task.frontmatter.owner, "ed")
        self.assertEqual(task.frontmatter.depends_on, ["TASK-1"])
        self.assertEqual(
            task.section("Plan"), "Plan.\n\n### Unexpected heading\n\nPreserved content."
        )
        self.assertEqual(task.section("Summary"), "Finished.")
        self.assertEqual([criterion.checked for criterion in task.criteria], [True])
        self.assertEqual(
            converted.reports,
            (
                "TASK-7.3: unknown status 'Backburner'",
                "TASK-7.3: demoted heading 'Unexpected heading'",
            ),
        )
        parse(task.render())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "declared.md"
            path.write_text(textwrap.dedent(SAMPLE))
            declared = convert(path, declared_statuses=frozenset({"Backburner"}))
            self.assertEqual(declared.reports, ("TASK-7.3: demoted heading 'Unexpected heading'",))
            self.assertIn("Backlog.md status: Backburner", declared.task.render())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "draft.md"
            path.write_text(textwrap.dedent(SAMPLE).replace("status: Backburner", "status: Done"))
            self.assertEqual(convert(path, draft=True).task.frontmatter.status, "backlog")
