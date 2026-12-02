import pytest

from chitty.check import check, fix
from chitty.config import CHITTY_VERSION
from chitty.errors import ChittyError
from chitty.store import Repo
from tests.test_store import StoreTestCase


class TestCheck(StoreTestCase):
    def problems(self, contexts=None, paths=()):
        contexts = self.repo.contexts() if contexts is None else contexts
        return [str(p) for p in check(self.repo, contexts, list(paths))]

    def test_fix_reports_unresolved_problems_without_writing(self):
        stored = self.add("Broken")
        stored.path.write_text("nope\n")

        fixed, problems = fix(self.repo, self.repo.contexts(), [])

        assert fixed == []
        assert len(problems) == 1
        assert stored.path.read_text() == "nope\n"

    def test_clean_repo(self):
        self.add("One")
        assert self.problems() == []

    def test_reports_every_problem(self):
        good = self.add("Good")
        blocker = self.add("Blocker", context=self.human)
        self.add("Blocked")
        broken = self.add("Broken")
        broken.path.write_text("nope\n")
        duplicate = self.tasks.directory / "TASK-1--again.md"
        duplicate.write_text(good.path.read_text())
        blocker.path.unlink()
        (self.tasks.directory / "stray.txt").write_text("")
        problems = "\n".join(self.problems())
        assert f"{broken.path}: file must start" in problems
        assert f"{duplicate}: TASK-1 is used by more than one file" in problems
        assert f"{good.path}: TASK-1 is used by more than one file" in problems
        assert f"{duplicate}: filename slug is stale; expected TASK-1--good.md" in problems
        assert "stray.txt: task filename" in problems
        assert len(self.problems()) == 5

    def test_reports_duplicate_note_references_without_repairing(self):
        stored = self.add("Duplicate notes")
        reference = "2026-11-01T14:32:05Z peach-fox"
        notes = (
            f"### {reference}\n\nFirst.\n\n### {reference}\n\nSecond.\n\n"
            f"### {reference}\n\nThird.\n"
        )
        original = stored.path.read_text().replace(
            "## History\n", f"## Notes\n\n{notes}\n## History\n"
        )
        stored.path.write_text(original)

        problems = check(self.repo, self.repo.contexts(), [])

        assert len(problems) == 1
        assert problems[0].severity == "error"
        assert reference in problems[0].message
        fixed, remaining = fix(self.repo, self.repo.contexts(), [])
        assert fixed == []
        assert remaining == problems
        assert stored.path.read_text() == original

    def test_fix_refuses_stale_setup_before_repairing(self):
        stored = self.add("Correct title")
        stale_path = stored.path.with_name("TASK-1--stale.md")
        stored.path.rename(stale_path)
        config = self.root / "chitty.toml"
        config.write_text(config.read_text().replace(CHITTY_VERSION, "0.0.0"))
        stale_repo = Repo.open(self.root)

        with pytest.raises(ChittyError, match="run `chitty init`"):
            fix(stale_repo, stale_repo.contexts(), [])

        assert stale_path.exists()

    def test_reports_and_repairs_stale_filename_slug(self):
        stored = self.add("Correct title")
        stale_path = stored.path.with_name("TASK-1--stale.md")
        stored.path.rename(stale_path)
        expected_path = stale_path.with_name("TASK-1--correct-title.md")

        assert self.problems() == [
            f"{stale_path}: filename slug is stale; expected {expected_path.name}"
        ]

        fixed, problems = fix(self.repo, self.repo.contexts(), [])

        assert problems == []
        assert [problem.message for problem in fixed] == [f"renamed to {expected_path.name}"]
        assert expected_path.exists()

    def test_warns_for_indented_line_inside_notes_paragraph(self):
        stored = self.add("Indented notes")
        text = stored.path.read_text()
        notes = "Pasted output:\n  Using cached ad detection: true\n"
        stored.path.write_text(text.replace("## History\n", f"## Notes\n\n{notes}\n## History\n"))

        problems = check(self.repo, self.repo.contexts(), [])

        assert [problem.severity for problem in problems] == ["warning"]
        assert [problem.message for problem in problems] == [
            (
                "Notes has an indented line inside a paragraph; "
                "put pasted output in a fenced code block"
            )
        ]

    def test_does_not_warn_for_indented_lines_in_other_markdown_constructs(self):
        cases = {
            "fenced": "```\noutput\n  indented output\n```",
            "indented": "    output\n    indented output",
            "list": "1. output\n   indented output",
        }
        for name, notes in cases.items():
            with self.subTest(name=name):
                stored = self.add(f"{name} notes")
                text = stored.path.read_text()
                stored.path.write_text(
                    text.replace("## History\n", f"## Notes\n\n{notes}\n\n## History\n")
                )

                assert self.problems() == []

    def test_warns_only_for_literal_delimiters_formatters_escape(self):
        stored = self.add("Literal delimiters")
        stored.path.write_text(
            stored.path.read_text().replace(
                "Describe.",
                "static/photos/*.jpg and snake_case and a * b",
            )
        )

        problems = check(self.repo, self.repo.contexts(), [])

        assert [problem.severity for problem in problems] == ["warning"]
        assert [problem.message for problem in problems] == [
            "Description contains literal '*' Markdown delimiter; use backticks for code"
        ]

    def test_escaped_and_unescaped_delimiters(self):
        cases = [
            (r"static/photos/\*.jpg", []),
            (r"static/photos/\_x\_.jpg", []),
            ("static/photos/*.jpg", ["*"]),
            (r"a\* and files/*.jpg", ["*"]),
            ("snake_case *a and b_c", ["*"]),
        ]
        stored = self.add("Delimiter cases")
        original = stored.path.read_text()
        for description, expected in cases:
            with self.subTest(description=description):
                stored.path.write_text(original.replace("Describe.", description))
                problems = check(self.repo, self.repo.contexts(), [])
                assert [problem.message for problem in problems] == [
                    f"Description contains literal '{delimiter}' Markdown delimiter; "
                    "use backticks for code"
                    for delimiter in expected
                ]

    def test_does_not_warn_for_markdown_constructs(self):
        stored = self.add("Markdown constructs")
        stored.path.write_text(
            stored.path.read_text().replace(
                "Describe.", "*emphasis*, [a link](https://example.com), and `static/photos/*.jpg`"
            )
        )

        assert self.problems() == []

    def test_fix_leaves_markdown_warnings(self):
        stored = self.add("Warning")
        original = stored.path.read_text().replace("Describe.", "static/photos/*.jpg")
        stored.path.write_text(original)

        fixed, problems = fix(self.repo, self.repo.contexts(), [])

        assert fixed == []
        assert [problem.severity for problem in problems] == ["warning"]
        assert stored.path.read_text() == original

    def test_fix_canonicalizes_dependency_ids(self):
        blocker = self.add("Blocker")
        dependent = self.add("Dependent")
        dependent.path.write_text(
            dependent.path.read_text().replace("status", "depends_on: [task-1]\nstatus")
        )

        assert "must be upper-case" in "\n".join(self.problems())
        history_before_fix = self.repo.find(dependent.id).task.section("History")
        fixed, problems = fix(self.repo, self.repo.contexts(), [])

        assert problems == []
        assert [problem.message for problem in fixed] == ["rewrote depends_on IDs as upper-case"]
        assert "depends_on:\n  - TASK-1" in dependent.path.read_text()
        assert self.repo.find(dependent.id).task.section("History") == history_before_fix
        assert blocker.id.number == 1

    def test_self_dependency(self):
        stored = self.add("One")
        stored.path.write_text(
            stored.path.read_text().replace("status", "depends_on: [TASK-1]\nstatus")
        )
        assert self.problems() == [f"{stored.path}: depends_on lists the task itself"]

    def test_reports_each_dependency_cycle_once(self):
        first = self.add("First")
        second = self.add("Second")
        third = self.add("Third")
        for stored, dependency in ((first, second.id), (second, third.id), (third, first.id)):
            stored.path.write_text(
                stored.path.read_text().replace("status", f"depends_on: [{dependency}]\nstatus")
            )

        problems = self.problems()

        assert len(problems) == 3
        for stored in (first, second, third):
            assert f"{stored.path}: depends_on cycle: TASK-1, TASK-2, TASK-3" in problems

    def test_scoped_to_context_and_paths(self):
        bad_task = self.add("Bad")
        bad_human = self.add("Bad", context=self.human)
        for stored in (bad_task, bad_human):
            stored.path.write_text("nope\n")
        assert len(self.problems(contexts=[self.human])) == 1
        assert len(self.problems(paths=[bad_task.path])) == 1
        outside = self.root / "README.md"
        outside.write_text("")
        assert self.problems(paths=[outside]) == [
            f"{outside}: not a task file in any chitty context"
        ]
