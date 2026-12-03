"""Workflow setting: how a missing `workflow` resolves, and what it sets."""

import itertools

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from chitty import config as config_module
from chitty.config import CHITTY_VERSION, load_repo_config
from chitty.errors import ChittyError
from chitty.store import Repo
from tests.conftest import RepoDirs
from tests.support import CONFIG

WORKFLOWS = ("tickets", "runner")
SETTINGS_VALUES = (None, True, False)
VERSION_LINE = f'chitty_version = "{CHITTY_VERSION}"\n'
VERSIONS = st.one_of(
    st.none(),
    st.lists(st.integers(min_value=0), min_size=1, max_size=4).map(
        lambda parts: ".".join(str(part) for part in parts)
    ),
    st.text(),
)


def expected_workflow(version: str | None) -> str:
    if version is None:
        return "runner"
    try:
        parts = tuple(int(part) for part in version.split("."))
    except ValueError:
        return "runner"
    while parts and parts[-1] == 0:
        parts = parts[:-1]
    return "runner" if parts <= (0, 5) else "tickets"


@given(VERSIONS)
@example("0.4.9")
@example("0.5")
@example("0.5.0")
@example("0.5.00")
@example("0.5.0.0")
@example("0.5.0.1")
@example("0.5.1")
@example("0.10")
@example("0")
@example("0.0")
@example(None)
def test_missing_workflow_follows_setup_version(version):
    """A missing `workflow` resolves to `runner` for setups from 0.5 or earlier (or unparsable
    versions) and `tickets` after, so old repos keep their behaviour.
    """
    assert config_module.resolve_workflow(None, version) == expected_workflow(version)


@given(st.sampled_from(WORKFLOWS), VERSIONS)
@example("tickets", "0.4.9")
@example("runner", "0.5.0")
def test_explicit_workflow_is_returned_as_is(workflow, version):
    """An explicit `workflow` always wins over the setup version."""
    assert config_module.resolve_workflow(workflow, version) == workflow


def test_runner_workflow_and_review_survive_release_version(repo: RepoDirs):
    """A 0.5.0 config keeps the `runner` workflow and review on, so repos set up at that release are
    not switched off.
    """
    text = CONFIG.replace(VERSION_LINE, 'chitty_version = "0.5.0"\n')
    (repo.root / "chitty.toml").write_text(text)

    config = load_repo_config(repo.root)

    assert config.workflow == "runner"
    assert config.review is True


def config_text(version_line: str = VERSION_LINE, extra: str = "") -> str:
    text = CONFIG.replace('workflow = "runner"\n', "")
    text = text.replace(VERSION_LINE, version_line)
    return text.replace("autocommit = false", f"{extra}autocommit = false")


def test_missing_workflow_resolves_from_setup_version(repo: RepoDirs, subtests):
    """Loading a config without `workflow` picks the workflow and review default from
    `chitty_version`, so upgrades do not change how old repos work.
    """
    cases = (
        ("", "runner", True),
        ('chitty_version = "0.4.2"\n', "runner", True),
        ('chitty_version = "0.5.0"\n', "runner", True),
        ('chitty_version = "0.5.1"\n', "tickets", False),
        ('chitty_version = "1.0rc1"\n', "runner", True),
    )
    for version_line, expected, review in cases:
        with subtests.test(version_line=version_line):
            (repo.root / "chitty.toml").write_text(config_text(version_line))
            config = load_repo_config(repo.root)
            assert config.workflow == expected
            assert config.review is review


def test_explicit_workflow_wins_over_setup_version(repo: RepoDirs, subtests):
    """An explicit `workflow` in the config overrides the default implied by `chitty_version`."""
    cases = (
        ('chitty_version = "0.4.2"\n', 'workflow = "tickets"\n', "tickets"),
        ('chitty_version = "0.5.0"\n', 'workflow = "runner"\n', "runner"),
    )
    for version_line, extra, expected in cases:
        with subtests.test(extra=extra):
            (repo.root / "chitty.toml").write_text(config_text(version_line, extra))
            assert load_repo_config(repo.root).workflow == expected


def test_invalid_workflow_names_the_setting_and_allowed_values(repo: RepoDirs, subtests):
    """A bad `workflow` value fails with a message naming the setting and both allowed values."""
    for value in ('"bogus"', "1", "[]", "{}"):
        with subtests.test(value=value):
            (repo.root / "chitty.toml").write_text(config_text(extra=f"workflow = {value}\n"))
            with pytest.raises(ChittyError) as caught:
                load_repo_config(repo.root)
            message = str(caught.value)
            assert "workflow" in message
            assert "tickets" in message
            assert "runner" in message


def test_non_string_setup_version_gives_only_its_own_error(repo: RepoDirs):
    """A non-string `chitty_version` reports only that error, not a misleading second one about
    `workflow`.
    """
    (repo.root / "chitty.toml").write_text(config_text("chitty_version = 1\n"))
    with pytest.raises(ChittyError) as caught:
        load_repo_config(repo.root)
    message = str(caught.value)
    assert "chitty_version" in message
    assert "workflow" not in message


def test_review_default_and_overrides_under_each_workflow(repo: RepoDirs, subtests):
    """Review defaults on for `runner` and off for `tickets`, and repo then context settings
    override it, so each level can opt in or out.
    """
    for workflow, repo_review, context_review in itertools.product(
        WORKFLOWS, SETTINGS_VALUES, SETTINGS_VALUES
    ):
        with subtests.test(
            workflow=workflow, repo_review=repo_review, context_review=context_review
        ):
            extra = f'workflow = "{workflow}"\n'
            if repo_review is not None:
                extra += f"review = {str(repo_review).lower()}\n"
            text = config_text(extra=extra)
            if context_review is not None:
                text = text.replace(
                    'prefix = "TASK"',
                    f'prefix = "TASK"\nreview = {str(context_review).lower()}',
                )
            (repo.root / "chitty.toml").write_text(text)

            store = Repo.open(repo.root)
            default = workflow == "runner"
            expected_review = default if repo_review is None else repo_review
            expected_required = expected_review if context_review is None else context_review

            assert store.config.review is expected_review
            assert store.review_required(store.default_context) is expected_required
