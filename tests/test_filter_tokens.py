import click
import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.cli import classify_filter_tokens
from tests.conftest import CliRepo


@given(
    st.lists(st.sampled_from(["+x", "#y", "epic:z", "@human"])),
    st.lists(st.sampled_from(["x", "+y", "epic:z"])),
    st.booleans(),
)
def test_classifier_matches_options(tokens, labels, has_owner):
    owner = "human" if has_owner else None
    actual = classify_filter_tokens(tuple(tokens), owner, tuple(labels))
    expected_labels = (*labels, *(token for token in tokens if not token.startswith("@")))
    expected_owner = "human" if has_owner or "@human" in tokens else None
    expected = classify_filter_tokens((), expected_owner, expected_labels)
    assert actual[0] == expected[0]
    assert set(actual[1]) == set(expected[1])


@given(st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1))
def test_classifier_rejects_bare_token(token):
    with pytest.raises(click.UsageError, match=token):
        classify_filter_tokens((token,), None, ())


def test_list_and_next_filters(cli: CliRepo):
    cli.json("add", "Match", "-d", "Description", "--owner", "human", "-l", "x")
    cli.json("add", "Other", "-d", "Description")
    assert cli.json("list", "@human", "+x") == cli.json("list", "--owner", "human", "-l", "x")
    cli.json("add", "Runnable", "-d", "Description", "-l", "x")
    assert cli.run("next", "+x").stdout == cli.run("next", "-l", "x").stdout


@pytest.mark.parametrize(
    "args, message",
    [
        (("bug",), "bug"),
        (("@a", "@b"), "conflicting owners"),
        (("@a", "--owner", "b"), "conflicting owners"),
    ],
)
def test_invalid_filters(cli: CliRepo, args, message):
    assert message in cli.run("list", *args, exit_code=2).output
