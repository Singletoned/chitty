import os
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from hypothesis import given
from hypothesis import strategies as st

from tests.conftest import CliRepo, make_repo
from tests.support import AGENT_NAMES, isolated_environ, path_without_executables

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
    "PATH",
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
    result = isolated_environ(environ, tmp_path, tmp_path / "shadows")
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


@given(
    entries=st.lists(
        st.one_of(
            st.none(),
            st.just("missing"),
            st.tuples(
                st.sets(st.sampled_from(["pi", "claude", "codex", "tool", "other"])),
                st.sampled_from([0o755, 0o000, 0o111, 0o444, "parent"]),
            ),
        ),
        min_size=1,
        max_size=8,
    )
)
def test_path_without_executables(entries):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        paths = []
        names = set()
        restricted = []
        try:
            for index, entry in enumerate(entries):
                if entry is None:
                    paths.append("")
                elif entry == "missing":
                    paths.append(str(root / f"missing-{index}"))
                else:
                    filenames, mode = entry
                    directory = root / str(index)
                    directory.mkdir()
                    parent = directory
                    if mode == "parent":
                        directory = parent / "bin"
                        directory.mkdir()
                    for name in filenames:
                        (directory / name).touch(mode=0o755)
                        names.add(name)
                    if mode == "parent":
                        restricted.append(parent)
                        parent.chmod(0o000)
                    else:
                        restricted.append(directory)
                        directory.chmod(mode)
                    paths.append(str(directory))
            original = os.pathsep.join(paths)
            filtered = path_without_executables(original, AGENT_NAMES, root / "shadows")
            for name in names | set(AGENT_NAMES):
                before = shutil.which(name, path=original)
                after = shutil.which(name, path=filtered)
                if name in AGENT_NAMES:
                    assert after is None
                else:
                    if before:
                        try:
                            os.listdir(Path(before).parent)
                        except PermissionError:
                            continue
                    assert (Path(after).resolve() if after else None) == (
                        Path(before).resolve() if before else None
                    )
        finally:
            for directory in restricted:
                directory.chmod(0o755)


def test_dropped_path_does_not_search_current_directory(tmp_path, monkeypatch):
    directory = tmp_path / "unlistable"
    directory.mkdir()
    agent = tmp_path / "pi"
    agent.write_text("#!/bin/sh\nexit 0\n")
    agent.chmod(0o755)
    real_listdir = os.listdir

    def listdir(path):
        if path == str(directory):
            raise PermissionError(path)
        return real_listdir(path)

    monkeypatch.setattr(os, "listdir", listdir)
    filtered = path_without_executables(str(directory), AGENT_NAMES, tmp_path / "shadows")
    with pytest.raises(FileNotFoundError):
        subprocess.run(["pi"], cwd=tmp_path, env={"PATH": filtered}, check=True)


def test_repo_fixture_hides_host_agents(tmp_path, monkeypatch):
    directory = tmp_path / "bin"
    directory.mkdir()
    for name in ("pi", "tool"):
        (directory / name).touch(mode=0o755)
    monkeypatch.setenv("PATH", str(directory))
    make_repo(tmp_path, monkeypatch)
    assert shutil.which("pi") is None
    tool = shutil.which("tool")
    assert tool is not None
    assert Path(tool).resolve() == directory / "tool"


def test_cli_fixture(cli: CliRepo):
    """The `cli` fixture runs in the temp repo with a temp data home, so CLI tests never touch the
    real inbox.
    """
    assert Path.cwd() == cli.root
    assert Path(os.environ["XDG_DATA_HOME"]).is_relative_to(cli.tmp)
    ticket_id = cli.json("add", "-s", "todo", "Fixture ticket", "-d", "Description.")["id"]
    assert "Fixture ticket" in cli.run("show", ticket_id).output
