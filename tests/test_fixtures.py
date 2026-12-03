import os
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from tests.conftest import CliRepo
from tests.support import isolated_environ

EXCLUDED = {
    "CHITTY_ROOT",
    "CHITTY_ACTOR",
    "CLAUDE_CODE_SESSION_ID",
    "PI_CODING_AGENT",
    "CHITTY_PI_SESSION_ID",
    "PI_SESSION_ID",
    "CODEX_THREAD_ID",
    "CODEX_SESSION_ID",
    "ANTIGRAVITY_CONVERSATION_ID",
}
OVERRIDES = {
    "HOME",
    "XDG_CONFIG_HOME",
    "XDG_DATA_HOME",
    "GIT_CONFIG_COUNT",
    "GIT_CONFIG_KEY_0",
    "GIT_CONFIG_VALUE_0",
}
KEYS = st.one_of(
    st.sampled_from(sorted(EXCLUDED | OVERRIDES | {"XDG_OTHER", "GIT_CONFIG_KEY_1"})),
    st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ_", min_size=1, max_size=20),
)


@given(environ=st.dictionaries(KEYS, st.text(max_size=30)))
def test_isolated_environ(environ: dict[str, str], tmp_path: Path):
    """`isolated_environ` drops agent and Chitty variables and points home, config, data and git at
    temp paths, so tests never touch the real user setup.
    """
    original = environ.copy()
    result = isolated_environ(environ, tmp_path)
    assert environ == original
    assert not EXCLUDED.intersection(result)
    assert result["HOME"] == str(tmp_path / "home")
    assert result["XDG_CONFIG_HOME"] == str(tmp_path / "config")
    assert result["XDG_DATA_HOME"] == str(tmp_path / "data")
    assert result["GIT_CONFIG_COUNT"] == "1"
    assert result["GIT_CONFIG_KEY_0"] == "init.defaultBranch"
    assert result["GIT_CONFIG_VALUE_0"] == "main"
    assert {k: v for k, v in result.items() if k not in OVERRIDES} == {
        k: v for k, v in environ.items() if k not in EXCLUDED | OVERRIDES
    }


def test_cli_fixture(cli: CliRepo):
    """The `cli` fixture runs in the temp repo with a temp data home, so CLI tests never touch the
    real inbox.
    """
    assert Path.cwd() == cli.root
    assert Path(os.environ["XDG_DATA_HOME"]).is_relative_to(cli.tmp)
    ticket_id = cli.json("add", "Fixture ticket", "-d", "Description.")["id"]
    assert "Fixture ticket" in cli.run("show", ticket_id).output
