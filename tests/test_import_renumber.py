import unittest
from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from chitty.import_backlog import ConvertedTask, renumber
from chitty.model import new_task, parse


class TestRenumber(unittest.TestCase):
    @given(
        st.integers(min_value=1, max_value=10000),
        st.integers(min_value=1, max_value=10000),
        st.sampled_from(["high", "low", "abc"]),
        st.sampled_from([".", "-"]),
    )
    def test_custom_ids_get_unique_flat_numbers_and_rewrite_references(self, n, m, word, separator):
        custom = f"TASK-{word}{separator}{m}"
        ids = [f"TASK-{n}", f"TASK-{n}.{m}", custom]
        tasks = [
            ConvertedTask(
                id_,
                new_task("Task", date(2026, 1, 1), f"See {custom}. TASK-based", [], {}),
                (),
                (custom,) if id_ != custom else (),
            )
            for id_ in ids
        ]
        result = renumber(tasks, "WORK")
        self.assertEqual(len({item.new_id for item in result}), 3)
        self.assertEqual(result[0].new_id, f"WORK-{n}")
        self.assertGreater(int(result[2].new_id.split("-")[1]), n)
        self.assertEqual(result[2].task.frontmatter.labels, [])
        self.assertEqual(result[0].task.frontmatter.depends_on, [result[2].new_id])
        self.assertIn(
            f"See {result[2].new_id}. TASK-based", result[0].task.section("Description") or ""
        )
        for item in result:
            self.assertIn(f"Backlog.md ID: {item.old_id}", item.task.section("Notes") or "")
            parse(item.task.render())

    def test_custom_id_boundaries_and_errors(self):
        def item(id_, text="Description", dependencies=()):
            return ConvertedTask(
                id_, new_task("Task", date(2026, 1, 1), text, [], {}), (), dependencies
            )

        result = renumber(
            [
                item("TASK-1", "TASK-1.foo. TASK-high.10.", ("TASK-999", "TASK-unknown.1")),
                item("TASK-1.foo"),
                item("TASK-high.1"),
                item("TASK-high.10"),
            ],
            "WORK",
        )
        self.assertEqual(
            result[0].task.section("Description"), f"{result[1].new_id}. {result[3].new_id}."
        )
        self.assertEqual(result[0].task.frontmatter.depends_on, [])
        self.assertEqual(len(result[0].reports), 2)
        for invalid in ("TASK-", "TASK-a..b", "TASK-a_1"):
            with self.assertRaises(ValueError):
                renumber([item(invalid)], "WORK")

    def test_subtask_keeps_labels_and_gains_epic(self):
        child = ConvertedTask(
            "TASK-7.3",
            new_task("Child", date(2026, 1, 1), "Description", [], {"labels": ["existing"]}),
            (),
        )
        result = renumber([child], "WORK")
        self.assertEqual(result[0].task.frontmatter.labels, ["existing", "epic:WORK-7"])

    def test_subtasks_become_flat_ids_and_rewrite_known_references(self):
        parent = ConvertedTask(
            "TASK-7", new_task("Parent", date(2026, 1, 1), "See TASK-7.3.", [], {}), ()
        )
        child = ConvertedTask(
            "TASK-7.3",
            new_task(
                "Child", date(2026, 1, 1), "Depends on TASK-99.", [], {"depends_on": ["TASK-7"]}
            ),
            (),
        )
        result = renumber([parent, child], "WORK")

        self.assertEqual([task.new_id for task in result], ["WORK-7", "WORK-8"])
        self.assertEqual(result[1].task.frontmatter.labels, ["epic:WORK-7"])
        self.assertEqual(result[1].task.frontmatter.depends_on, ["WORK-7"])
        self.assertIn("WORK-8", result[0].task.section("Description") or "")
        self.assertIn("Backlog.md ID: TASK-7.3", result[1].task.section("Notes") or "")
        self.assertEqual(result[1].reports[-1], "TASK-7.3: reference to unknown ID TASK-99")
        for task in result:
            parse(task.task.render())
