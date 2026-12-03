import pytest

from chitty.ids import IdError, TaskId, filename, next_number, parse_filename, resolve, slugify


def test_parse_and_str():
    """`TaskId` parses `TASK-13` and prints it back unchanged."""
    task_id = TaskId.parse("TASK-13")
    assert task_id == TaskId("TASK", 13)
    assert str(task_id) == "TASK-13"


def test_rejects_padding_zero_but_canonicalizes_case(subtests: pytest.Subtests):
    """IDs are case-insensitive but reject zero padding and missing parts, so each
    ticket has exactly one spelling.
    """
    assert TaskId.parse("task-1") == TaskId("TASK", 1)
    assert TaskId.parse("Human-2") == TaskId("HUMAN", 2)
    for text in ("TASK-013", "TASK-0", "TASK1", "TASK-", "-1"):
        with subtests.test(text=text), pytest.raises(IdError):
            TaskId.parse(text)


def test_resolve_shorthand():
    """A bare number resolves with the default prefix and a full ID keeps its own,
    so `chitty show 13` works while padded numbers still fail.
    """
    assert resolve("13", "TASK") == TaskId("TASK", 13)
    assert resolve("HUMAN-2", "TASK") == TaskId("HUMAN", 2)
    with pytest.raises(IdError):
        resolve("013", "TASK")


def test_slugify():
    """Slugs keep only lowercase ASCII words joined by single hyphens, so filenames are
    safe on every platform.
    """
    assert slugify("Add search to the task list") == "add-search-to-the-task-list"
    assert slugify("  Fix -- login!! ") == "fix-login"
    assert slugify("日本語") == ""


def test_slug_is_truncated_without_trailing_hyphen():
    """A long slug is cut to the length limit without a dangling hyphen."""
    slug = slugify("a" * 59 + " bcd")
    assert slug == "a" * 59


def test_filename_round_trip():
    """`filename` and `parse_filename` invert each other, with and without a slug."""
    task_id = TaskId("TASK", 13)
    assert filename(task_id, "add-search") == "TASK-13--add-search.md"
    assert filename(task_id, "") == "TASK-13.md"
    assert parse_filename("TASK-13--add-search.md") == (task_id, "add-search")
    assert parse_filename("TASK-13.md") == (task_id, "")


def test_parse_filename_rejects_bad_names(subtests: pytest.Subtests):
    """`parse_filename` rejects malformed names, so stray files are never read as tickets."""
    for name in ("TASK-13--add--search.md", "TASK-13--.md", "TASK-13-add.md", "TASK-13.txt"):
        with subtests.test(name=name), pytest.raises(IdError):
            parse_filename(name)


def test_parses_suffix_and_preserves_numeric_type():
    """IDs may end in an alphanumeric suffix, upper-cased, while all-digit suffixes stay
    numbers, so imported Backlog.md IDs still sort numerically.
    """
    assert str(TaskId.parse("backlog-k3f9x2ab")) == "BACKLOG-K3F9X2AB"
    assert TaskId.parse("BACKLOG-0A") == TaskId("BACKLOG", "0A")
    assert TaskId.parse("BACKLOG-48213907") == TaskId("BACKLOG", 48213907)


def test_rejects_padded_numeric_id_with_updated_error():
    """The error for a padded ID names both accepted forms, so the user sees how to fix it."""
    with pytest.raises(IdError, match="expected PREFIX-N or PREFIX-SUFFIX"):
        TaskId.parse("BACKLOG-013")


def test_sorts_numeric_before_alphanumeric():
    """Numeric IDs sort before alphanumeric ones, so listings keep a stable order."""
    values = [TaskId.parse(value) for value in ("BACKLOG-K3F9X2AB", "BACKLOG-12", "BACKLOG-0A")]
    assert [str(value) for value in sorted(values)] == [
        "BACKLOG-12",
        "BACKLOG-0A",
        "BACKLOG-K3F9X2AB",
    ]


def test_alphanumeric_filename_round_trip():
    """`parse_filename` reads a file named with an alphanumeric ID."""
    task_id = TaskId.parse("BACKLOG-K3F9X2AB")
    assert parse_filename("BACKLOG-K3F9X2AB--x.md") == (task_id, "x")


def test_next_number():
    """`next_number` returns one past the highest number used, or 1 when none are."""
    assert next_number([]) == 1
    assert next_number([3, 1, 7]) == 8
