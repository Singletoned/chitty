import json
from datetime import date
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.cli import _format
from chitty.ids import (
    PROVISIONAL_DIGITS,
    PROVISIONAL_LENGTH,
    PROVISIONAL_LETTERS,
    TaskId,
    provisional_suffix,
)
from chitty.model import TaskError, new_task, parse
from chitty.store import StoredTask

PREFIX = st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ", min_size=1)


def base_task():
    return new_task("Property", date(2026, 1, 1), "Description.", [], {})


@given(prefix=PREFIX, seed=st.randoms())
def test_suffix_round_trips(prefix, seed):
    """A drawn provisional suffix has six valid characters, starts with a letter and parses back
    as the same ID, so it can never be mistaken for a sequential number.
    """
    suffix = provisional_suffix(lambda n: seed.randrange(n))
    assert len(suffix) == PROVISIONAL_LENGTH
    assert suffix[0] in PROVISIONAL_LETTERS
    assert set(suffix) <= set(PROVISIONAL_LETTERS + PROVISIONAL_DIGITS)
    assert not set(suffix) & set("AEIOUY")
    assert not set(PROVISIONAL_LETTERS) & set("AEIOUY")
    assert TaskId.parse(f"{prefix}-{suffix}").number == suffix


def test_suffix_uses_boundary_draws():
    """The lowest and highest draws give `BBBBBB` and `Z99999`, so the alphabet has no
    off-by-one at either end.
    """
    assert provisional_suffix(lambda _n: 0) == "BBBBBB"
    assert provisional_suffix(lambda n: n - 1) == "Z99999"


@given(task=st.builds(base_task), provisional=st.booleans())
def test_field_round_trips(task, provisional):
    """The `provisional` flag survives render and parse, clears cleanly, accepts only `True` and
    shows in `chitty show`, so a ticket's provisional state is never lost or faked.
    """
    if provisional:
        task = task.with_field("provisional", True)
    reparsed = parse(task.render())
    assert reparsed.frontmatter.provisional == (True if provisional else None)
    assert reparsed.as_dict()["provisional"] == (True if provisional else None)
    assert reparsed.with_field("provisional", None).frontmatter.provisional is None
    assert "provisional:" not in reparsed.with_field("provisional", None).render()
    for invalid in (False, 1, 1.0, "true"):
        with pytest.raises(TaskError):
            reparsed.with_field("provisional", invalid)  # type: ignore[arg-type]
    shown = _format(
        StoredTask(
            id=TaskId.parse("TASK-1"),
            task=reparsed,
            path=Path("task.md"),
            context="default",
            archived=False,
        ),
        full_history=True,
    )
    assert ("provisional: true" in shown) == provisional


@given(
    text=st.text(alphabet=st.characters().filter(str.isprintable)).filter(
        lambda value: value != "true"
    )
)
def test_only_true_is_accepted(text):
    """Any `provisional` value other than `true` fails with a field-specific error, so a typo
    never silently marks a ticket sequential.
    """
    task = base_task()
    malformed = task.render().replace(
        "created: 2026-01-01\n",
        f"created: 2026-01-01\nprovisional: {json.dumps(text, ensure_ascii=False)}\n",
    )
    with pytest.raises(TaskError) as caught:
        parse(malformed)
    assert "provisional" in str(caught.value)
    assert "unknown frontmatter key" not in str(caught.value)


def test_yaml_boolean_lookalikes_are_rejected(subtests):
    """YAML-style booleans such as `yes` or `True` are rejected for `provisional`, so only the
    one canonical spelling is ever written.
    """
    for text in ("yes", "on", "True", "false", "1"):
        with subtests.test(text=text):
            malformed = (
                base_task()
                .render()
                .replace(
                    "created: 2026-01-01\n",
                    f"created: 2026-01-01\nprovisional: {json.dumps(text)}\n",
                )
            )
            with pytest.raises(TaskError) as caught:
                parse(malformed)
            assert "provisional" in str(caught.value)
            assert "unknown frontmatter key" not in str(caught.value)


def test_true_parses():
    """`provisional: true` parses to `True`, the one value the field accepts."""
    assert (
        parse(base_task().with_field("provisional", True).render()).frontmatter.provisional is True
    )
