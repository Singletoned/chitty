import string
import textwrap
from datetime import UTC, date, datetime

import pytest
import yaml
from hypothesis import example, given, settings
from hypothesis import strategies as st

from chitty import model
from chitty.ids import TaskId
from chitty.model import TaskError, new_task, parse, render_scalar
from tests import examples
from tests.ticket_strategies import ticket_texts


@st.composite
def criterion_edit_cases(draw):
    source = draw(
        ticket_texts([TaskId("TASK", 1)]).filter(lambda value: bool(parse(value).criteria))
    )
    task = parse(source)
    index = draw(st.integers(min_value=1, max_value=len(task.criteria)))
    text = draw(
        st.text(alphabet=string.printable[:95], min_size=1).filter(
            lambda value: bool(value.strip())
        )
    )
    return task, index, text


class TestCriteriaEdits:
    @settings(max_examples=examples(100), deadline=None)
    @given(criterion_edit_cases())
    def test_set_and_tick_same_criterion(self, case):
        task, index, text = case
        for checked in (True, False, None):
            result = task.with_criteria(
                [],
                [],
                [(index, text)],
                [index] if checked is True else [],
                [index] if checked is False else [],
            )
            for number, (before, after) in enumerate(
                zip(task.criteria, result.criteria, strict=True), 1
            ):
                assert (after.text, after.checked) == (
                    (text.strip(), before.checked if checked is None else checked)
                    if number == index
                    else (before.text, before.checked)
                )

    @pytest.mark.parametrize("marker", [" ", "x", "X"])
    def test_replacement_preserves_marker(self, marker):
        task = parse(
            doc(f"""\
            ---
            title: Example
            status: todo
            created: 2024-01-01
            ---

            ## Description

            Example

            ## Acceptance Criteria

            - [{marker}] Old
        """)
        )
        result = task.with_criteria([], [], [(1, "New")], [], [])
        assert f"- [{marker}] New\n" in result.render()


class TestCriterionCheckboxWarnings:
    @given(
        st.lists(
            st.one_of(
                st.tuples(
                    st.text(alphabet=" \t", max_size=3),
                    st.sampled_from(["[ ]", "[x]", "[X]"]),
                    st.text(alphabet=string.printable[:95], max_size=20),
                ).map(lambda parts: "".join(parts)),
                st.text(alphabet=string.printable[:95], max_size=20),
            )
        )
    )
    def test_warns_once_per_boxed_text(self, texts):
        warnings = model.criterion_checkbox_warnings(texts)
        assert len(warnings) == sum(
            text.strip().startswith(("[ ]", "[x]", "[X]")) for text in texts
        )
        assert all(warning.startswith("warning: ") and "--check" in warning for warning in warnings)


class ReferenceStringLoader(yaml.SafeLoader):
    pass


ReferenceStringLoader.yaml_implicit_resolvers = {}

SINGLE_LINE = st.text(min_size=1).filter(lambda value: bool(value.strip()) and "\n" not in value)


def doc(text: str) -> str:
    return textwrap.dedent(text).lstrip("\n")


SAMPLE = doc(
    """
    ---
    title: Add search to the task list
    status: todo
    # a comment the tool must keep
    labels: [search, cli, 'owner:ed']
    priority: medium
    depends_on:
      - TASK-7
      - HUMAN-1
    created: 2026-10-23
    ---

    ## Description

    Free markdown.

    ```
    ## not a heading
    ```

    ## Acceptance Criteria

    - [ ] `chitty list --search` matches title and body, and this criterion
          wraps onto a second line
    - [x] Matching is case-insensitive

    - [X] Loose item

    ## Notes

    First note.
    """
)


def test_uses_libyaml_when_available():
    """The ticket loader builds on libyaml when installed, so parsing many tickets stays fast."""
    loader = yaml.CSafeLoader if yaml.__with_libyaml__ else yaml.SafeLoader
    assert issubclass(model._StringLoader, loader)


@settings(max_examples=examples(100), deadline=None)
@given(
    SINGLE_LINE,
    SINGLE_LINE.filter(
        lambda value: not value.startswith(("#", "@")) and not any(c in value for c in "\r\n\0")
    ),
    st.lists(
        SINGLE_LINE.filter(
            lambda value: (
                not value.startswith(("owner:", "#", "@", "-"))
                and not any(c.isspace() for c in value)
            )
        ),
        max_size=5,
        unique=True,
    ),
)
# Labels cannot hold whitespace, so odd whitespace rides in the owner name.
@example("a\x7f", "a\x85\u2028\u2029", ["a\ufffe", "a\uffff"])
@example('"\r', '"\x0b\x85', ['"\x7f'])
def test_rendered_frontmatter_matches_safe_loader(title, owner, labels):
    """Rendered frontmatter reads back unchanged, and Chitty's loader agrees with a plain-string
    YAML loader, so odd characters survive a round trip.
    """
    task = new_task(title, date(2026, 1, 1), "Description", [], {"owner": owner, "labels": labels})
    rendered = task.render()
    parsed = parse(rendered).frontmatter
    assert (parsed.title, parsed.owner, parsed.labels) == (
        title,
        owner,
        [*labels, f"owner:{owner}"],
    )
    frontmatter = rendered.split("---\n", 2)[1]
    assert yaml.load(frontmatter, Loader=model._StringLoader) == yaml.load(
        frontmatter, Loader=ReferenceStringLoader
    )


def test_parses_sample():
    """A full ticket parses into its fields, criteria and sections and renders back byte for byte,
    so reading a ticket never rewrites it.
    """
    task = parse(SAMPLE)
    fm = task.frontmatter
    assert fm.title == "Add search to the task list"
    assert fm.labels == ["search", "cli", "owner:ed"]
    assert fm.owner == "ed"
    assert fm.depends_on == ["TASK-7", "HUMAN-1"]
    assert fm.created == date(2026, 10, 23)
    assert [c.checked for c in task.criteria] == [False, True, True]
    assert (
        task.criteria[0].text
        == "`chitty list --search` matches title and body, and this criterion "
        "wraps onto a second line"
    )
    assert "## not a heading" in (task.section("Description") or "")
    assert task.section("Notes") == "First note."
    assert task.section("Plan") is None
    assert task.section("History") is None
    assert task.render() == SAMPLE


@given(
    st.text(alphabet=" \t", max_size=8),
    st.tuples(
        st.sampled_from("abcdefghijklmnopqrstuvwxyz"),
        st.text(alphabet="abcdefghijklmnopqrstuvwxyz 0123456789", max_size=40),
    ).map(lambda parts: "".join(parts).rstrip()),
)
@example(" ", "text")
def test_criterion_continuation_indentation(indentation, text):
    """A wrapped criterion line must be indented to continue the criterion, and is an error
    otherwise, so criteria never swallow other text.
    """
    document = SAMPLE.replace("      wraps onto a second line", f"{indentation}{text}")
    if indentation:
        task = model.parse(document)
        assert (
            task.criteria[0].text
            == "`chitty list --search` matches title and body, and this criterion " + text
        )
    else:
        with pytest.raises(TaskError):
            model.parse(document)


@given(
    st.text(alphabet="abcdefghijklmnopqrstuvwxyz 0123456789", min_size=1).filter(
        lambda text: bool(text.strip()) and text == text.strip()
    ),
    st.integers(min_value=0, max_value=5),
)
def test_description_with_no_leading_blank(paragraph, empty_lines):
    """A Description parses to the same text with or without blank lines after its heading, so hand-
    written tickets read as meant.
    """
    frontmatter = SAMPLE.split("## Description", 1)[0]
    for padding in {0, empty_lines}:
        text = f"{frontmatter}## Description\n{'\n' * padding}{paragraph}\n"
        assert model.parse(text).section("Description") == paragraph


def test_history_validates_first_unpadded_entry():
    """History dates are checked even when the list starts right under the heading, so a bad first
    date is not missed.
    """
    history = "\n## History\n- 2026-02-28 todo → doing\n- 2026-03-01 doing → review\n"
    model.parse(SAMPLE + history)
    with pytest.raises(TaskError, match="history date"):
        model.parse(SAMPLE + history.replace("2026-02-28", "2026-02-30"))


def test_scalars_are_strings():
    """YAML words such as `no` and `on` stay strings, so an owner called `no` is not read as false
    and `on` is not a status.
    """
    task = parse(SAMPLE.replace("owner:ed", "owner:no"))
    assert task.frontmatter.owner == "no"
    with pytest.raises(TaskError, match="status"):
        parse(SAMPLE.replace("status: todo", "status: on"))


def test_rejects_setext_headings_outside_fences(subtests):
    """Setext headings outside code fences fail with a line number, so `===` or `---` under text
    cannot create hidden headings.
    """
    for underline in ("===", "---"):
        with (
            subtests.test(underline=underline),
            pytest.raises(TaskError, match=r"line 16: setext headings are not allowed"),
        ):
            parse(SAMPLE.replace("Free markdown.", f"A title\n{underline}"))


def test_allows_thematic_break_after_blank_line():
    """A `---` after a blank line is a thematic break, not a heading, so it is allowed."""
    parse(SAMPLE.replace("Free markdown.", "Free markdown.\n\n---"))


def test_allows_setext_syntax_inside_fences():
    """Setext-like lines inside code fences are allowed, since they are code, not headings."""
    parse(SAMPLE.replace("## not a heading", "A title\n---"))


def test_rejections(subtests):
    """Each malformed ticket shape fails with a message naming the problem, so bad files are fixed
    instead of misread.
    """
    cases = {
        "unknown frontmatter key 'colour'": SAMPLE.replace(
            "status: todo", "status: todo\ncolour: red"
        ),
        "'title' is required": SAMPLE.replace("title: Add search to the task list\n", ""),
        "duplicate frontmatter key": SAMPLE.replace("status: todo", "status: todo\nstatus: done"),
        "not an ISO 8601 date": SAMPLE.replace("2026-10-23", "23/10/2026"),
        "not a task ID": SAMPLE.replace("TASK-7", "task 7"),
        "unknown section 'Design'": SAMPLE.replace("## Notes", "## Design"),
        "'#' headings": SAMPLE.replace("## Notes", "# Notes"),
        "duplicate section": SAMPLE + "\n## Notes\n\nAgain.\n",
        "before the first": SAMPLE.replace("---\n\n## Description", "---\nHello\n## Description"),
        "Description' section is required": SAMPLE.replace("## Description", "## Plan"),
        "must not be empty": SAMPLE.replace("Free markdown.", "").replace(
            "```\n## not a heading\n```", ""
        ),
        "nested lists": SAMPLE.replace("      wraps onto", "  - wraps onto"),
        "may only contain": SAMPLE.replace("- [x] Matching", "Matching"),
        "has no text": SAMPLE.replace("- [x] Matching is case-insensitive", "- [x]"),
        "start with '---'": "title: x\n",
        "not closed": "---\ntitle: x\n",
        "end with a newline": SAMPLE.rstrip("\n"),
        "CR line endings": SAMPLE.replace("\n", "\r\n"),
        "single line": SAMPLE.replace("title: Add search to the task list", 'title: "two\\nlines"'),
        "History' must be the last": SAMPLE.replace(
            "## Notes", "## History\n\n- 2026-10-28 review → doing\n\n## Notes"
        ),
        "History' may only contain": SAMPLE + "\n## History\n\n- wrong\n",
        "history date": SAMPLE + "\n## History\n\n- 2026-02-30 todo → doing\n",
    }
    for reason, text in cases.items():
        with subtests.test(reason=reason), pytest.raises(TaskError, match=reason):
            parse(text)


def test_changing_one_key_leaves_everything_else():
    """Changing one field rewrites only that line, so edits keep comments and layout elsewhere."""
    task = parse(SAMPLE).with_field("status", "doing")
    assert task.render() == SAMPLE.replace("status: todo", "status: doing")


def test_changing_flow_list_rewrites_it_block_style():
    """Changing a flow-style list rewrites it in block style and keeps the comment above it."""
    task = parse(SAMPLE).with_field("labels", ["search"])
    assert "# a comment the tool must keep\nlabels:\n  - search\npriority" in task.render()


def test_new_key_goes_in_table_order():
    """A new frontmatter key goes in the standard field order, so tickets look the same however they
    were edited.
    """
    text = SAMPLE.replace("priority: medium\n", "")
    task = parse(text).with_field("priority", "high")
    assert task.render() == SAMPLE.replace("priority: medium", "priority: high")


def test_removing_a_key():
    """Setting a list field to empty removes the key, so tickets carry no empty fields."""
    task = parse(SAMPLE).with_field("depends_on", [])
    assert "depends_on" not in task.render()
    assert "HUMAN-1" not in task.render()


def test_invalid_value_is_rejected():
    """`with_field` rejects an invalid value, so bad data never reaches the file."""
    with pytest.raises(TaskError, match="status"):
        parse(SAMPLE).with_field("status", "unknown")


def test_quoting(subtests):
    """`render_scalar` quotes values YAML would read as something other than plain text, and leaves
    ordinary text bare.
    """
    for value in (
        "no",
        "yes",
        "on",
        "Y",
        "null",
        "~",
        "12",
        "1e3",
        "0x1F",
        ".inf",
        "2026-10-23",
        "true",
        "- dash",
        "a: b",
        "#tag",
        "",
        " padded",
    ):
        with subtests.test(value=value):
            assert render_scalar(value) != value
    for value in ("ed", "Add search", "claude-code", "v1.2.3", "it's"):
        with subtests.test(value=value):
            assert render_scalar(value) == value
    assert render_scalar('"quoted" title') == "'\"quoted\" title'"
    assert render_scalar(" yes 🎉") == "' yes 🎉'"
    assert render_scalar("a: b") == "'a: b'"
    assert render_scalar("it's: quoted") == '"it\'s: quoted"'
    assert render_scalar("a: \\b") == "'a: \\b'"
    assert render_scalar("a: \t") == '"a: \\t"'


def test_quoted_values_round_trip(subtests):
    """Titles that need quoting read back unchanged, so any title survives an edit."""
    task = parse(SAMPLE)
    for value in ("no", "2026-10-23", "1e3", '"quoted" title', 'it\'s "both"', "a\\b"):
        with subtests.test(value=value):
            assert task.with_field("title", value).frontmatter.title == value


def test_replace_description():
    """Replacing the Description keeps one blank line before the next section."""
    task = parse(SAMPLE).with_section("Description", "New text.\n\nTwo paragraphs.\n")
    assert task.section("Description") == "New text.\n\nTwo paragraphs."
    assert "Two paragraphs.\n\n## Acceptance Criteria\n" in task.render()


def test_plan_is_inserted_in_order():
    """A new Plan section goes in its standard place, between the criteria and the Notes."""
    task = parse(SAMPLE).with_section("Plan", "Do it.")
    assert "Loose item\n\n## Plan\n\nDo it.\n\n## Notes\n" in task.render()


def test_section_appended_at_end():
    """A missing Notes section is added at the end when the first note is written."""
    text = SAMPLE.split("## Notes")[0].rstrip("\n") + "\n"
    task = parse(text).with_note("Hello")
    assert task.render().endswith("Loose item\n\n## Notes\n\nHello\n")


def test_remove_section():
    """Setting a section to empty text removes it and its heading."""
    task = parse(SAMPLE).with_section("Notes", "")
    assert task.render().endswith("- [X] Loose item\n")


def test_heading_in_text_is_rejected():
    """Section text with a `##` heading is refused with a hint to use `###`, so it cannot start a
    new section.
    """
    with pytest.raises(TaskError, match=r"use ###"):
        parse(SAMPLE).with_section("Plan", "## Steps\n\nfoo")


def test_append_note():
    """A new note goes after the existing notes, separated by a blank line."""
    task = parse(SAMPLE).with_note("Second note.")
    assert task.render().endswith("First note.\n\nSecond note.\n")


def test_stamped_note_rejects_reference_headings(subtests):
    """A stamped note refuses lines that look like note stamps, even indented, so a note cannot
    forge another entry.
    """
    task = parse(SAMPLE)
    before = task.render()
    for prefix in ("", "   "):
        with subtests.test(prefix=prefix), pytest.raises(TaskError, match="reference"):
            task.with_stamped_note(
                [prefix + "### 2026-11-01T14:32:05Z fake"],
                datetime(2026, 1, 1, tzinfo=UTC),
                "actor",
            )
        assert task.render() == before


def test_history_is_appended_after_existing_sections():
    """History entries go in a final History section with time and actor, so every transition is
    attributed.
    """
    when = datetime(2026, 10, 28, 14, 3, 5, tzinfo=UTC)
    task = parse(SAMPLE).with_history(when, "test-agent", "todo", "doing")
    expected = "- 2026-10-28T14:03:05Z test-agent todo → doing"
    assert task.render().endswith(f"## History\n\n{expected}\n")
    assert task.as_dict()["history"] == expected


def test_history_accepts_legacy_and_actor_attributed_entries():
    """History accepts old date-only entries and timestamped actor entries, so older tickets still
    parse.
    """
    task = parse(
        SAMPLE
        + "\n## History\n\n"
        + "- 2026-10-23 → todo\n"
        + "- 2026-10-28T14:03:05Z test-agent todo → doing\n"
    )

    assert task.transitions() == [(None, "todo"), ("todo", "doing")]


@given(
    st.lists(
        st.one_of(
            st.tuples(
                st.one_of(st.none(), st.sampled_from(model.STATUSES)),
                st.sampled_from(model.STATUSES),
            ).map(lambda pair: f"- 2026-10-23 {pair[0] + ' ' if pair[0] else ''}→ {pair[1]}"),
            st.just("- 2026-10-23T14:03:05Z agent: an event"),
        )
    )
)
@example(["- 2026-10-23 done → error", "- 2026-10-23T14:03:05Z agent: an event"])
def test_only_failed_to_land(lines):
    task = parse(SAMPLE).with_section("History", "\n".join(lines))
    assert task.only_failed_to_land() == (task.transitions()[-1:] == [("done", "error")])


def edit(text, add=(), remove=(), set_criteria=(), check=(), uncheck=()):
    return parse(text).with_criteria(
        add=add, remove=remove, set_criteria=set_criteria, check=check, uncheck=uncheck
    )


def test_check_changes_only_the_bracket():
    """Ticking or unticking a criterion changes only its bracket, so the rest of the text is
    untouched.
    """
    task = edit(SAMPLE, check=[1], uncheck=[2])
    expected = SAMPLE.replace("- [ ] `chitty", "- [x] `chitty").replace(
        "- [x] Matching", "- [ ] Matching"
    )
    assert task.render() == expected
    assert len(task.criteria) == 3


def test_remove_wrapped_item():
    """Removing a wrapped criterion removes all of its lines."""
    task = edit(SAMPLE, remove=[1])
    assert "## Acceptance Criteria\n\n- [x] Matching" in task.render()
    assert len(task.criteria) == 2


def test_remove_last_item_drops_gap():
    """Removing the last criterion leaves no stray blank line before the next section."""
    task = edit(SAMPLE, remove=[3])
    assert "- [x] Matching is case-insensitive\n\n## Notes" in task.render()


def test_indices_refer_to_original_list():
    """Criterion numbers in one edit refer to the original list, so combined removes and ticks hit
    the intended items.
    """
    task = edit(SAMPLE, remove=[1], check=[2], uncheck=[3], add=["New"])
    assert [(c.checked, c.text) for c in task.criteria] == [
        (True, "Matching is case-insensitive"),
        (False, "Loose item"),
        (False, "New"),
    ]


def test_add_creates_section():
    """Adding criteria to a ticket without any creates the section in its standard place."""
    text = SAMPLE.replace(SAMPLE[SAMPLE.index("## Acceptance") : SAMPLE.index("## Notes")], "")
    task = edit(text, add=["One", "Two"])
    assert "```\n\n## Acceptance Criteria\n\n- [ ] One\n- [ ] Two\n\n## Notes" in task.render()


def test_removing_all_removes_section():
    """Removing every criterion removes the section heading too."""
    task = edit(SAMPLE, remove=[1, 2, 3])
    assert "Acceptance" not in task.render()
    assert "```\n\n## Notes" in task.render()


def test_new_criterion_rejects_all_line_breaks(subtests):
    """A new criterion with a line feed or carriage return is refused, so one criterion cannot
    become several.
    """
    for separator in "\n\r":
        with (
            subtests.test(separator=repr(separator)),
            pytest.raises(TaskError, match=r"^acceptance criterion must be a single line$"),
        ):
            edit(SAMPLE, add=[f"a{separator}b"])


def test_errors():
    """Criterion edits refuse out-of-range numbers and conflicting actions on one item, saying
    what is wrong.
    """
    with pytest.raises(TaskError, match="there are 3"):
        edit(SAMPLE, check=[4])
    with pytest.raises(TaskError, match="both"):
        edit(SAMPLE, check=[1], remove=[1])


def test_new_task():
    """`new_task` writes fields in standard order, quotes risky titles and starts the History, so
    new tickets are valid and tidy.
    """
    task = new_task(
        title="no",
        created=date(2026, 10, 23),
        description="Describe it.",
        criteria=["First"],
        fields={"labels": ["cli"], "depends_on": ["TASK-1"], "priority": None},
    )
    assert task.render() == doc(
        """
            ---
            title: 'no'
            status: todo
            labels:
              - cli
            depends_on:
              - TASK-1
            created: 2026-10-23
            ---

            ## Description

            Describe it.

            ## Acceptance Criteria

            - [ ] First

            ## History

            - 2026-10-23 → todo
            """
    )
