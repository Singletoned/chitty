"""Tool output must survive the supported formatters.

These tests need the pinned formatters (`make install`). They fail, never
skip, when one is missing.
"""

import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import mdformat
from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty.model import QUESTIONS, Task, new_task, parse, parse_label
from tests import examples

PRETTIER = Path(__file__).resolve().parent.parent / "node_modules" / ".bin" / "prettier"
LONG = "a criterion long enough that prettier with proseWrap always has to wrap it " * 2

VALUE = (
    st.sampled_from([": ", "#", '"', "'", "- "])
    .flatmap(
        lambda prefix: st.text(alphabet="abc :#'\"-\\", max_size=12).map(
            lambda suffix: prefix + suffix + "x"
        )
    )
    .filter(lambda value: not value.startswith("##"))
)
# Labels cannot start with "-" or hold whitespace, so they get YAML-awkward text without either.
LABEL_VALUE = (
    st.sampled_from([":", "#", '"', "'"])
    .flatmap(
        lambda prefix: st.text(alphabet="abc:#'\"-\\", max_size=12).map(
            lambda suffix: prefix + suffix + "x"
        )
    )
    .filter(lambda value: not value.startswith(("##", "#-")))
)

FORMATTERS = {
    "prettier": [str(PRETTIER), "--no-config", "--write"],
    "prettier-wrap": [str(PRETTIER), "--no-config", "--prose-wrap", "always", "--write"],
    "mdformat": [sys.executable, "-m", "mdformat", "--number"],
}


def run_formatter(name: str, text: str) -> str:
    if name.startswith("prettier") and not PRETTIER.exists():
        raise AssertionError(f"{PRETTIER} is missing: run `make install`")
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "TASK-1--x.md"
        path.write_text(text)
        # Run inside the temp directory so no ignore file (such as a `.gitignore`
        # matching `tmp/`) makes prettier skip the file and exit 0.
        subprocess.run(
            [*FORMATTERS[name], str(path)], cwd=directory, check=True, capture_output=True
        )
        return path.read_text()


def sample() -> Task:
    task = new_task(
        title="Add search to the task list",
        created=date(2026, 10, 23),
        description="Free markdown with `code` and a [link](https://example.com).",
        criteria=["Short one", LONG.strip(), "Matching is case-insensitive"],
        fields={
            "labels": ["search", "cli"],
            "priority": "medium",
            "owner": "ed",
            "depends_on": ["TASK-7", "HUMAN-1"],
            "due": date(2026, 11, 30),
            "moved_from": "HUMAN-3",
            "provisional": True,
        },
    )
    task = task.with_criteria(add=(), remove=(), set_criteria=(), check=[3], uncheck=())
    task = task.with_section("Plan", "- First\n- Second")
    task = task.with_section(
        QUESTIONS,
        "- [x] Which database?\n\n  Postgres, because we already run it.\n\n"
        "- [ ] Who owns the migration?",
    )
    return task.with_note("A note.").with_note("Another note.")


def test_tool_output_is_unchanged(subtests):
    """Prettier and mdformat leave rendered tickets unchanged, so formatting a repo never creates
    ticket diffs.
    """
    text = sample().render()
    for name in ("prettier", "mdformat"):
        with subtests.test(formatter=name):
            assert run_formatter(name, text) == text


@settings(max_examples=examples(5000))
@given(LABEL_VALUE)
def test_formatter_values_are_valid_labels(value):
    parse_label(value)


@example(value="a: \"both' quotes", label_value="a:\"both'quotes", label="#tag", owner="- dash")
@given(
    value=VALUE,
    label_value=LABEL_VALUE,
    label=st.sampled_from(["a:b", "#tag", "x-dash", '"quoted"', "it's:quoted"]),
    owner=st.sampled_from(["a: b", "tag", "- dash", '"quoted"', "it's: quoted"]),
)
def test_mdformat_leaves_generated_tickets_unchanged(value, label_value, label, owner):
    task = new_task(
        title=value,
        created=date(2026, 10, 23),
        description="Description.",
        criteria=["First criterion", "Second criterion", "Third criterion"],
        fields={"labels": [label, label_value], "owner": owner},
    )
    rendered = task.render()
    assert mdformat.text(rendered, options={"number": True}, extensions={"frontmatter"}) == rendered
    assert parse(rendered).frontmatter.title == value
    assert parse(rendered).frontmatter.labels == list(
        dict.fromkeys([label.removeprefix("#"), label_value.removeprefix("#"), f"owner:{owner}"])
    )
    assert parse(rendered).frontmatter.owner == owner


def test_wrapped_criterion_is_one_criterion():
    """A criterion wrapped by Prettier still parses as one criterion, so wrapping never changes a
    ticket's meaning.
    """
    task = sample()
    wrapped = run_formatter("prettier-wrap", task.render())
    assert wrapped != task.render()
    reparsed = parse(wrapped)
    assert reparsed.as_dict() == task.as_dict()


def test_ticking_a_wrapped_criterion_keeps_the_wrapping():
    """Ticking a wrapped criterion keeps the wrapping, so edits do not fight the formatter."""
    wrapped = run_formatter("prettier-wrap", sample().render())
    ticked = parse(wrapped).with_criteria(add=(), remove=(), set_criteria=(), check=[2], uncheck=())
    assert ticked.render() == wrapped.replace("- [ ] a criterion", "- [x] a criterion")
    assert run_formatter("prettier-wrap", ticked.render()) == ticked.render()


def test_awkward_scalars_keep_their_meaning(subtests):
    """YAML-like titles and labels survive every formatter with their meaning, so quoting is always
    safe.
    """
    task = sample()
    for value in ("no", "2026-10-23", "1e3", '"quoted" title', "#tag", "a: b"):
        edited = task.with_field("title", value).with_field(
            "labels", [value.removeprefix("#"), "x"]
        )
        for name in FORMATTERS:
            with subtests.test(value=value, formatter=name):
                reparsed = parse(run_formatter(name, edited.render()))
                assert reparsed.as_dict() == edited.as_dict()
