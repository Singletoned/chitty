import pytest
from click.testing import CliRunner
from hypothesis import given
from hypothesis import strategies as st

from chitty.actor import pi_session_environment_missing
from chitty.cli import cli
from tests.conftest import RepoDirs

_NONEMPTY = st.text(min_size=1).filter(lambda value: bool(value.strip()))
_WHITESPACE = st.text(alphabet=st.sampled_from((" ", "\t", "\n", "\r", "\v", "\f")), min_size=1)
_IDENTITY_VARIABLES = st.sampled_from(("PI_SESSION_ID", "CHITTY_PI_SESSION_ID", "CHITTY_ACTOR"))


def guide(env: dict[str, str | None]) -> str:
    result = CliRunner().invoke(cli, ["guide"], env=env, catch_exceptions=False)
    assert result.exit_code == 0, result.output
    return result.stdout


def test_pi_without_identity_is_warned(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch):
    """`chitty guide` in Pi without a session identity warns and points to `CHITTY_ACTOR`, so
    tickets do not end up with the wrong actor.
    """
    monkeypatch.chdir(repo.root)
    output = guide({"PI_CODING_AGENT": "true"})
    assert "no session identity" in output
    assert "CHITTY_ACTOR" in output
    assert "extension" not in output.lower()


@given(_NONEMPTY)
def test_native_pi_identity_is_not_missing(identity: str):
    """A non-blank `PI_SESSION_ID` counts as a Pi identity, so native sessions get no warning."""
    assert not pi_session_environment_missing(
        {"PI_CODING_AGENT": "true", "PI_SESSION_ID": identity}
    )


@given(_IDENTITY_VARIABLES, _NONEMPTY)
def test_nonempty_identities_are_not_missing_in_pi(variable: str, identity: str):
    """Any non-blank identity variable satisfies Pi, so `chitty run`'s `CHITTY_ACTOR` also works."""
    assert not pi_session_environment_missing({"PI_CODING_AGENT": "true", variable: identity})


@given(_IDENTITY_VARIABLES, _WHITESPACE)
def test_whitespace_identities_are_missing_in_pi(variable: str, identity: str):
    """A blank identity variable does not count in Pi, so whitespace cannot pass as one."""
    assert pi_session_environment_missing({"PI_CODING_AGENT": "true", variable: identity})


@given(_IDENTITY_VARIABLES, _NONEMPTY)
def test_non_pi_identities_never_warn(variable: str, identity: str):
    """Outside Pi a set identity never warns."""
    assert not pi_session_environment_missing({variable: identity})


@given(_IDENTITY_VARIABLES, _WHITESPACE)
def test_non_pi_whitespace_identities_never_warn(variable: str, identity: str):
    """Outside Pi even blank identities never warn, since only Pi needs one."""
    assert not pi_session_environment_missing({variable: identity})


def test_non_pi_without_identity_never_warns():
    """Outside Pi a missing identity never warns."""
    assert not pi_session_environment_missing({})
