import re
from collections.abc import Callable, Mapping
from datetime import date
from unittest.mock import patch

import pytest
from hypothesis import assume, example, given, settings
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.ids import TaskId, provisional_suffix
from chitty.model import SECTION_ORDER, Frontmatter, Task, parse
from chitty.renumbering import (
    blocking_link,
    passed_over,
    plan_renumbering,
    replace_ids,
    rewrite_task,
)
from tests import examples as example_count
from tests.ticket_strategies import ticket_texts

PREFIX = st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ", min_size=1, max_size=4)


def provisional_ids(prefix, seed, count):
    values = set()
    while len(values) < count:
        suffix = provisional_suffix(lambda bound: seed.randrange(bound))
        values.add(TaskId(prefix, suffix))
    return sorted(values)


A, B = TaskId("TASK", "ABCDEF"), TaskId("TASK", "BCDEFG")
EXAMPLES = [
    ({A: TaskId("TASK", 1)}, ("key", A, "task-abcdef"), []),
    ({A: TaskId("TASK", 1)}, ("key", A, "TaSk-AbCdEf"), []),
    ({A: TaskId("TASK", 1), B: TaskId("TASK", 2)}, ("key", A, str(A)), [("key", B, str(B))]),
    ({A: TaskId("TASK", 1)}, ("other", "TASK-9"), [("key", A, str(A))]),
    ({A: TaskId("TASK", 1), B: TaskId("TASK", 2)}, None, [("key", A, str(A)), ("key", B, str(B))]),
]


@st.composite
def cases(draw):
    count = draw(st.integers(1, 4))
    keys = set()
    while len(keys) < count:
        keys.add(TaskId("TASK", provisional_suffix(lambda n: draw(st.integers(0, n - 1)))))
    keys = sorted(keys)
    numbers = draw(st.lists(st.integers(1, 10000), min_size=count, max_size=count, unique=True))
    mapping = dict(zip(keys, (TaskId("TASK", n) for n in numbers)))

    def link():
        label = draw(st.sampled_from(("key", "other", None)))
        if label is None:
            return None
        if label == "key":
            key = draw(st.sampled_from(keys))
            spelling = "".join(
                draw(st.sampled_from((c.lower(), c.upper()))) if c.isalpha() else c
                for c in str(key)
            )
            return (label, key, spelling)
        spelling = draw(
            st.one_of(
                st.integers(1, 10000).map(lambda n: f"TASK-{n}"),
                st.just(0).map(
                    lambda _: "TASK-" + provisional_suffix(lambda n: draw(st.integers(0, n - 1)))
                ),
            )
        )
        assume(TaskId.parse(spelling) not in mapping)
        return (label, spelling)

    parent = link()
    deps = []
    for _ in range(draw(st.integers(0, 4))):
        item = link()
        if item is not None:
            assume(item[-1] not in [d[-1] for d in deps])
            deps.append(item)
    return mapping, parent, deps


def check_blocking_link(fn, case):
    mapping, _parent, deps = case
    frontmatter = Frontmatter(
        title="Example",
        status="todo",
        created=date(2025, 1, 1),
        depends_on=[d[-1] for d in deps],
    )
    expected = next(((d[1], "depends_on") for d in deps if d[0] == "key"), None)
    assert fn(frontmatter, mapping) == expected


def mutant_case_sensitive(frontmatter, mapping):
    for field, links in (("depends_on", frontmatter.depends_on),):
        for link in links:
            for key in mapping:
                if link == str(key):
                    return key, field
    return None


def examples(fn):
    for case in EXAMPLES:
        fn = example(case)(fn)
    return fn


@settings(deadline=None)
@examples
@given(cases())
def test_blocking_link(case):
    """A ticket that `depends_on` a provisional ID, in any letter case, blocks its renumbering, so
    a ticket we cannot rewrite never ends up pointing at a stale ID.
    """
    check_blocking_link(blocking_link, case)


def test_mutant_case_sensitive():
    """A case-sensitive `blocking_link` fails the property above, so the property really guards
    case-insensitive matching.
    """

    @settings(deadline=None)
    @examples
    @given(cases())
    def check(case):
        check_blocking_link(mutant_case_sensitive, case)

    with pytest.raises(AssertionError):
        check()


@given(
    prefix=PREFIX,
    used_numbers=st.sets(st.integers(1, 100), min_size=2).filter(
        lambda values: max(values) - min(values) + 1 > len(values)
    ),
    seed=st.randoms(),
)
def test_plan_allocates_sorted_ids_after_highest_used(prefix, used_numbers, seed):
    """Provisional IDs get consecutive numbers after the highest used one, in sorted order, so
    renumbering is deterministic and never reuses a number.
    """
    ids = provisional_ids(prefix, seed, 1 + seed.randrange(5))
    mapping = plan_renumbering({prefix: used_numbers}, ids, avoid={})
    start = max(used_numbers) + 1
    assert mapping == {task_id: TaskId(prefix, start + index) for index, task_id in enumerate(ids)}
    assert len(mapping) == len(ids)
    assert all(new_id.number not in used_numbers for new_id in mapping.values())


@settings(max_examples=example_count(100))
@given(
    used_numbers=st.sets(st.integers(1, 100), max_size=20),
    avoid_numbers=st.sets(st.one_of(st.integers(1, 110), st.just(9999)), max_size=30),
    seed=st.randoms(),
)
def test_plan_skips_mentions_without_raising_start(used_numbers, avoid_numbers, seed):
    """Numbers already mentioned in ticket text are skipped but do not move the start, so old
    mentions stay unambiguous without leaving large gaps.
    """
    ids = provisional_ids("TASK", seed, 1 + seed.randrange(5))
    mapping = plan_renumbering({"TASK": used_numbers}, ids, avoid={"TASK": avoid_numbers})
    values = [mapping[task_id].number for task_id in ids]
    assert all(isinstance(n, int) for n in values)
    numbers = [n for n in values if isinstance(n, int)]
    start = max(used_numbers, default=0) + 1
    assert numbers == sorted(set(numbers))
    assert all(n >= start for n in numbers)
    assert set(numbers).isdisjoint(used_numbers | avoid_numbers)
    assert set(range(start, max(numbers) + 1)) <= set(numbers) | avoid_numbers


@given(
    used=st.dictionaries(st.sampled_from(["A", "B", "C"]), st.sets(st.integers(1, 20))),
    avoid=st.dictionaries(st.sampled_from(["A", "B", "C"]), st.sets(st.integers(1, 25))),
    seed=st.randoms(),
)
def test_passed_over_partitions_allocation_range(used, avoid, seed):
    """The skipped numbers plus the allocated ones fill the range exactly, so the passed-over
    report names every gap renumbering left.
    """
    provisional = [
        task_id
        for prefix in ("A", "B", "C")
        for task_id in provisional_ids(prefix, seed, seed.randrange(4))
    ]
    mapping = plan_renumbering(used, provisional, avoid=avoid)
    skipped = passed_over(used, avoid, mapping)
    assert set(skipped) == {task_id.prefix for task_id in mapping.values()}
    for prefix, numbers in skipped.items():
        allocated = {
            task_id.number
            for task_id in mapping.values()
            if task_id.prefix == prefix and isinstance(task_id.number, int)
        }
        expected = set(range(max(used.get(prefix, set()), default=0) + 1, max(allocated) + 1))
        assert set(numbers) | allocated == expected
        assert set(numbers).isdisjoint(allocated)
        assert numbers == sorted(set(numbers))


def test_distant_mention_does_not_raise_start():
    """A mention of `TASK-9999` does not push new numbers up to 10000, so one stray reference
    cannot inflate every later ID.
    """
    task_id = TaskId("TASK", "ABCDEF")
    mapping = plan_renumbering({"TASK": {1}}, [task_id], avoid={"TASK": {9999}})
    assert mapping[task_id] == TaskId("TASK", 2)


@given(seed=st.randoms())
def test_mixed_prefix_shuffled_ids_allocate_independently(seed):
    """Each prefix allocates from its own highest number whatever the input order, so contexts
    never share or steal each other's numbers.
    """
    prefixes = ["A", "BC", "XYZ"]
    ids_by_prefix = {
        prefix: provisional_ids(prefix, seed, 1 + seed.randrange(4)) for prefix in prefixes
    }
    provisional = [task_id for ids in ids_by_prefix.values() for task_id in ids]
    seed.shuffle(provisional)
    used = {"A": {1, 5}, "BC": {2, 8, 11}, "UNUSED": {4}}

    mapping = plan_renumbering(used, provisional, avoid={})

    expected = {}
    for prefix, ids in ids_by_prefix.items():
        number = max(used.get(prefix, set()), default=0) + 1
        expected.update(
            (task_id, TaskId(prefix, number + index)) for index, task_id in enumerate(sorted(ids))
        )
    assert mapping == expected
    assert len(mapping) == len(provisional)
    assert all(new_id.number not in used.get(new_id.prefix, set()) for new_id in mapping.values())


@given(prefix=PREFIX, seed=st.randoms())
def test_missing_prefix_starts_at_one(prefix, seed):
    """A prefix with no used numbers starts at 1, so a new context begins at `PREFIX-1`."""
    ids = provisional_ids(prefix, seed, 1 + seed.randrange(4))
    assert list(plan_renumbering({}, ids, avoid={}).values()) == [
        TaskId(prefix, number) for number in range(1, len(ids) + 1)
    ]


@given(prefix=PREFIX, seed=st.randoms())
@settings(deadline=None)
def test_duplicate_ids_are_errors(prefix, seed):
    """The same provisional ID twice is refused with the ID named, so a clash is fixed rather
    than mapped to two numbers.
    """
    task_id = provisional_ids(prefix, seed, 1)[0]
    with pytest.raises(ChittyError, match=str(task_id)):
        plan_renumbering({}, [task_id, task_id], avoid={})


@given(
    seed=st.randoms(),
    filler=st.text(alphabet=" .,/()[]_\n", min_size=1, max_size=40),
)
def test_replace_mentions_only_at_specified_boundaries(seed, filler):
    """IDs are rewritten only as whole, correctly cased words, including in code, links and
    filenames, so renumbering never corrupts lookalike text, and a second pass changes nothing.
    """
    prefixes = ["TASK", "NOTE", "BUG"]
    olds = [provisional_ids(prefix, seed, 1)[0] for prefix in prefixes]
    mapping = {old: TaskId(old.prefix, 123 + index) for index, old in enumerate(olds)}
    old = olds[0]
    new = mapping[old]
    old_text = str(old)
    # Build the oracle from explicitly selected occurrences, independent of regex.
    pieces = [
        (old_text, str(new)),
        (f"`{old_text}`", f"`{new}`"),
        (f"({old_text})", f"({new})"),
        (f"[{old_text}]", f"[{new}]"),
        (f'"{old_text}"', f'"{new}"'),
        (f"/{old_text}/", f"/{new}/"),
        (f"_{old_text}_", f"_{new}_"),
        (f"{old_text}--slug.md", f"{new}--slug.md"),
        (f"{old_text}-foo", f"{new}-foo"),
        (f"X{old_text}", f"X{old_text}"),
        (f"-{old_text}", f"-{old_text}"),
        (f"{old_text}Y", f"{old_text}Y"),
        (old_text.lower(), old_text.lower()),
        (
            f"{old.prefix}-{str(old).split('-', 1)[1].lower()}",
            f"{old.prefix}-{str(old).split('-', 1)[1].lower()}",
        ),
    ]
    for other in olds[1:]:
        other_text = str(other)
        other_new = str(mapping[other])
        pieces.append((other_text, other_new))
        pieces.append((f"`{other_text}`", f"`{other_new}`"))
    text = filler.join(source for source, _ in pieces)
    expected = filler.join(result for _, result in pieces)
    rewritten = replace_ids(text, mapping)
    assert rewritten == expected
    assert replace_ids(rewritten, mapping) == rewritten


@given(text=st.text(alphabet=" .,/()[]_\n", max_size=100))
def test_text_without_id_is_unchanged(text):
    """Text with no provisional ID passes through untouched, so renumbering never rewrites
    unrelated tickets.
    """
    assert replace_ids(text, {TaskId("TASK", "K7Q2MX"): TaskId("TASK", 1)}) == text


Rewrite = Callable[[Task, Mapping[TaskId, TaskId]], Task]
IDS = [TaskId("TASK", 1), TaskId("TASK", 2)]


@st.composite
def rewrite_cases(draw):
    text = draw(ticket_texts(IDS))
    numbers = draw(
        st.lists(st.integers(min_value=100, max_value=100000), min_size=2, max_size=2, unique=True)
    )
    targets = [TaskId("TASK", number) for number in numbers]
    for target in targets:
        assume(str(target) not in text)
    chain = draw(st.booleans())
    mapping = {IDS[0]: targets[0]}
    if chain:
        mapping[targets[0]] = targets[1]
    elif draw(st.booleans()):
        mapping[IDS[1]] = targets[1]
    task = parse(text)
    labels = [f"epic:{IDS[0]}"] + draw(
        st.lists(
            st.sampled_from([f"epic:{IDS[1]}", "epic:OTHER-999", "epic:other", "epic:task-1"]),
            max_size=4,
            unique=True,
        )
    )
    return task.with_field("labels", task.frontmatter.labels + labels), mapping


def section_bytes(task, name):
    match = re.search(rf"(?m)^## {re.escape(name)}\n.*?(?=^## |\Z)", task.render(), re.DOTALL)
    return match.group() if match else None


def criterion_bytes(task, index):
    section = section_bytes(task, "Acceptance Criteria")
    assert section is not None
    item = task.criteria[index]
    return "".join(section.splitlines(keepends=True)[item.start : item.end])


def property_fields(rewrite, task, mapping):
    result = rewrite(task, mapping)
    assert result.frontmatter.title == replace_ids(task.frontmatter.title, mapping)
    assert result.frontmatter.depends_on == [
        replace_ids(d, mapping) for d in task.frontmatter.depends_on
    ]
    replacements = {f"epic:{old}": f"epic:{new}" for old, new in mapping.items()}
    assert result.frontmatter.labels == [
        replacements.get(label, label) for label in task.frontmatter.labels
    ]
    for name in SECTION_ORDER:
        if name in ("History", "Acceptance Criteria"):
            continue
        text = task.section(name)
        expected = replace_ids(text, mapping) if text is not None else None
        if expected is not None and expected != text:
            expected = "\n".join(line.rstrip(" \t") for line in expected.split("\n"))
        assert result.section(name) == expected
    assert len(result.criteria) == len(task.criteria)
    for before, after in zip(task.criteria, result.criteria, strict=True):
        assert after.text == replace_ids(before.text, mapping)
        assert after.checked == before.checked


def property_boundaries(rewrite, task, mapping):
    key = next(iter(mapping))
    new = mapping[key]
    unmapped = TaskId("OTHER", 9999)
    text = f"{key}A X{key} X-{key} {key}-x {unmapped} `{key}` https://a/{key}"
    task = task.with_section("Description", text)
    result = rewrite(task, mapping)
    assert (
        result.section("Description")
        == f"{key}A X{key} X-{key} {new}-x {unmapped} `{new}` https://a/{new}"
    )


def property_preserved(rewrite, task, mapping):
    result = rewrite(task, mapping)
    assert section_bytes(result, "History") == section_bytes(task, "History")
    before = task.render().split("---\n", 2)[1]
    after = result.render().split("---\n", 2)[1]
    mapped_labels = {f"epic:{old}" for old in mapping}
    assert [label for label in task.frontmatter.labels if label not in mapped_labels] == [
        label
        for before_label, label in zip(
            task.frontmatter.labels, result.frontmatter.labels, strict=True
        )
        if before_label not in mapped_labels
    ]
    fields = ["owner", "moved_from", "priority", "status", "created", "provisional"]
    if mapped_labels.isdisjoint(task.frontmatter.labels):
        fields.append("labels")
    for field in fields:
        pattern = rf"(?m)^{field}:[^\n]*(?:\n[ \t]+[^\n]*)*(?:\n|$)"
        assert re.findall(pattern, before) == re.findall(pattern, after)


def property_checks(rewrite, task, mapping):
    result = rewrite(task, mapping)
    assert [c.checked for c in result.criteria] == [c.checked for c in task.criteria]


def property_empty(rewrite, task, mapping):
    assert rewrite(task, {}).render() == task.render()


def property_formatting(rewrite, task, mapping):
    result = rewrite(task, mapping)
    for name in SECTION_ORDER:
        text = task.section(name)
        if text is not None and replace_ids(text, mapping) == text:
            assert section_bytes(result, name) == section_bytes(task, name)
    for index, item in enumerate(task.criteria):
        if replace_ids(item.text, mapping) == item.text:
            assert criterion_bytes(result, index) == criterion_bytes(task, index)


def sequential_rewrite(task: Task, mapping: Mapping[TaskId, TaskId]) -> Task:
    def sequential(text: str, replacements: Mapping[TaskId, TaskId]) -> str:
        for old, new in replacements.items():
            text = text.replace(str(old), str(new))
        return text

    with patch("chitty.renumbering.replace_ids", sequential):
        return rewrite_task(task, mapping)


def rendered_rewrite(task: Task, mapping: Mapping[TaskId, TaskId]) -> Task:
    return parse(replace_ids(task.render(), mapping))


def test_sequential_mutation_fails_fields():
    """Replacing IDs one at a time fails the fields property on a chained mapping, so the
    property really guards against double renumbering.
    """
    task = parse(
        "---\ntitle: TASK-1\nstatus: todo\ncreated: 2024-01-01\n---\n\n## Description\n\nTASK-1\n"
    )
    mapping = {TaskId("TASK", 1): TaskId("TASK", 100), TaskId("TASK", 100): TaskId("TASK", 101)}
    with pytest.raises(AssertionError):
        property_fields(sequential_rewrite, task, mapping)


def test_rendered_mutation_fails_preserved():
    """Rewriting the whole rendered file fails the preserved property, so the property really
    guards History and frontmatter against renumbering.
    """
    task = parse(
        "---\ntitle: TASK-1\nstatus: todo\ncreated: 2024-01-01\n"
        "labels: [example]\n---\n\n## Description\n\nTASK-1\n\n"
        "## History\n\n- 2024-01-01T00:00:00Z actor: TASK-1\n"
    )
    with pytest.raises(AssertionError):
        property_preserved(rendered_rewrite, task, {TaskId("TASK", 1): TaskId("TASK", 100)})


def test_rendered_mutation_fails_preserved_multiline_labels():
    """Rewriting the whole rendered file fails the preserved property for block-style labels, so
    the property catches changes to multi-line frontmatter too.
    """
    task = parse(
        "---\ntitle: Example\nstatus: todo\ncreated: 2024-01-01\n"
        "labels:\n  - TASK-1\n---\n\n## Description\n\nExample\n"
    )
    with pytest.raises(AssertionError):
        property_preserved(rendered_rewrite, task, {TaskId("TASK", 1): TaskId("TASK", 100)})


@given(rewrite_cases())
@settings(deadline=None)
def test_fields(case):
    """Renumbering rewrites IDs in the title, dependencies, `epic:` labels, sections and criteria
    in one pass, so every reference follows the ticket to its new number.
    """
    property_fields(rewrite_task, *case)


@given(rewrite_cases())
@settings(deadline=None)
def test_boundaries(case):
    """Inside a ticket, IDs are rewritten only at word boundaries, so lookalikes such as
    `XTASK-1` and other prefixes stay as they are.
    """
    property_boundaries(rewrite_task, *case)


@given(rewrite_cases())
@settings(deadline=None)
def test_preserved(case):
    """Renumbering leaves History and unrelated frontmatter byte for byte, so the record of what
    happened is never rewritten.
    """
    property_preserved(rewrite_task, *case)


@given(rewrite_cases())
@settings(deadline=None)
def test_checks(case):
    """Renumbering keeps each criterion's checked state, so progress on a ticket is never lost."""
    property_checks(rewrite_task, *case)


@given(rewrite_cases())
@settings(deadline=None)
def test_empty(case):
    """An empty mapping leaves the ticket byte for byte, so renumbering nothing is a true no-op."""
    property_empty(rewrite_task, *case)


@given(rewrite_cases())
@settings(deadline=None)
def test_formatting(case):
    """Sections and criteria with no mapped ID keep their exact bytes, so renumbering produces
    minimal diffs.
    """
    property_formatting(rewrite_task, *case)
