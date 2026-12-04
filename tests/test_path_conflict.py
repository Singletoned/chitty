import os
import re
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from chitty import mcp
from chitty.errors import ChittyError
from chitty.store import Repo
from tests import examples
from tests.conftest import CliRepo
from tests.support import SourceCopy


def change(source: SourceCopy, number: int, title: str, location: str) -> None:
    path = source.file(number, title)
    if location == "rename":
        path.rename(path.with_name(f"TASK-{number}--renamed.md"))
    elif location == "archive":
        target = path.parent / "archive" / path.name
        target.parent.mkdir(exist_ok=True)
        path.rename(target)


@settings(max_examples=examples(25), deadline=None)
@given(
    states=st.lists(
        st.tuples(
            st.sampled_from(["plain", "local", "remote", "diverged"]),
            st.sampled_from(["keep", "rename", "archive"]),
            st.sampled_from(["keep", "rename", "archive"]),
        ),
        min_size=1,
        max_size=4,
    )
)
def test_path_lists_each_side(cli: CliRepo, states):
    original = Path.cwd()
    with tempfile.TemporaryDirectory() as temp:
        source = SourceCopy(Path(temp))
        os.chdir(source.root)
        try:
            (source.root / "chitty.toml").write_text((cli.root / "chitty.toml").read_text())
            source.init_git()
            for number in range(1, len(states) + 1):
                source.file(number)
            source.commit()
            for number, (state, first, second) in enumerate(states, 1):
                if state == "plain":
                    continue
                branch = f"task-{number}"
                source.git("checkout", "-b", branch)
                change(source, number, "branch", first)
                source.commit()
                if state in ("remote", "diverged"):
                    source.git(
                        "update-ref",
                        f"refs/remotes/origin/{branch}",
                        source.git("rev-parse", "HEAD"),
                    )
                if state == "diverged":
                    source.git("reset", "--hard", "main")
                    change(source, number, "local", second)
                    source.commit()
                source.git("checkout", "main")
                if state == "remote":
                    source.git("branch", "-D", branch)
                if state in ("remote", "local"):
                    change(source, number, "main", second)
                    source.commit()
            for number in range(1, len(states) + 1):
                task_id = f"TASK-{number}"
                shown = cli.json("show", task_id)
                if "conflict" not in shown:
                    assert cli.run("path", task_id).stdout.strip() == shown["path"]
                    continue
                refs = re.findall(r"`([^`]+)`", shown["conflict"])[1:]
                lines = []
                for ref in refs:
                    paths = [
                        p
                        for p in source.git("ls-tree", "-r", "--name-only", ref).splitlines()
                        if Path(p).name.startswith(f"{task_id}--")
                    ]
                    lines.extend(f"{ref}:{p}" for p in paths)
                    if not paths:
                        lines.append(f"{ref}: no copy")
                expected = f"{shown['conflict']}; {shown['conflict_hint']}\n" + "\n".join(lines)
                for args in [(), ("--json",)]:
                    assert (
                        cli.run("path", task_id, *args, exit_code=1).stderr.strip()
                        == f"Error: {expected}"
                    )
        finally:
            os.chdir(original)


def test_mcp_path(cli: CliRepo, source: SourceCopy):
    source.setup_diverged()
    with (
        patch.object(mcp, "_repo", return_value=Repo.open(source.root)),
        pytest.raises(ChittyError) as caught,
    ):
        mcp.path("TASK-1")
    error = cli.run("path", "TASK-1", exit_code=1).stderr.strip().removeprefix("Error: ")
    assert str(caught.value) == error


def test_no_copy(cli: CliRepo, source: SourceCopy):
    source.setup_diverged()
    source.git("checkout", "task-1")
    (source.root / "chitty/tasks/TASK-1--example.md").unlink()
    source.commit()
    source.git("checkout", "main")
    error = cli.run("path", "TASK-1", exit_code=1).stderr
    assert "task-1: no copy" in error


def test_no_common_history(cli: CliRepo, source: SourceCopy):
    source.setup_orphan()
    source.git("update-ref", "refs/remotes/origin/task-1", source.git("rev-parse", "task-1"))
    source.git("branch", "-D", "task-1")
    source.git("checkout", "-b", "task-1")
    source.file(1, "local")
    source.commit()
    source.git("checkout", "main")
    error = cli.run("path", "TASK-1", exit_code=1).stderr
    assert "origin/task-1:chitty/tasks/TASK-1--example.md" in error
    assert "task-1:chitty/tasks/TASK-1--example.md" in error
