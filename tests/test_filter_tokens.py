import click
import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.cli import classify_filter_tokens
from tests.conftest import CliRepo


@st.composite
def filter_inputs(draw):
    # Labels cannot start with "-" or hold whitespace; owner names cannot start with either.
    text = st.text(st.characters(exclude_categories=("Zs", "Zl", "Zp", "Cc")))
    name = text.filter(lambda value: value and not value.startswith(("+", "#", "@", "-")))
    owner = draw(name)
    names = draw(st.lists(name, min_size=1, max_size=5))
    positional_labels = [draw(st.sampled_from(("+", "#"))) + value for value in names]
    positional_labels.append(draw(name) + ":" + draw(text))
    # Draw from a shared pool so aliases and repeats occur on both sides.
    pool = positional_labels + names
    labels = draw(st.lists(st.sampled_from(pool), max_size=8))
    tokens = draw(st.lists(st.sampled_from(positional_labels + ["@" + owner]), max_size=8))
    if draw(st.booleans()):
        tokens.extend([positional_labels[0], positional_labels[0], "@" + owner, "@" + owner])
        labels.extend([names[0], names[0]])
    option_owner = draw(st.sampled_from((None, owner, "@" + owner)))
    return tokens, option_owner, labels


@given(filter_inputs())
def test_classifier_matches_options(inputs):
    tokens, owner, labels = inputs
    actual = classify_filter_tokens(tuple(tokens), owner, tuple(labels))
    expected_labels = (*labels, *(token for token in tokens if not token.startswith("@")))
    token_owners = [token[1:] for token in tokens if token.startswith("@")]
    expected_owner = owner if owner is not None else (token_owners[0] if token_owners else None)
    expected = classify_filter_tokens((), expected_owner, expected_labels)
    assert actual[0] == expected[0]
    assert set(actual[1]) == set(expected[1])


@given(st.text().filter(lambda value: not value.startswith(("@", "+", "#")) and ":" not in value))
def test_classifier_rejects_bare_token(token):
    with pytest.raises(click.UsageError) as error:
        classify_filter_tokens((token,), None, ())
    assert repr(token) in str(error.value)


def test_list_and_next_filters(cli: CliRepo):
    cli.json("add", "-s", "todo", "Match", "-d", "Description", "--owner", "human", "-l", "x")
    cli.json("add", "-s", "todo", "Other", "-d", "Description")
    assert cli.json("list", "@human", "+x") == cli.json("list", "--owner", "human", "-l", "x")
    cli.json("add", "-s", "todo", "Runnable", "-d", "Description", "-l", "x")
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
