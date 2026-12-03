import json
import os
import re
import tempfile
from pathlib import Path
from unittest.mock import patch

from hypothesis import given, settings
from hypothesis import strategies as st

from chitty import mcp
from chitty.store import Repo
from tests import examples
from tests.conftest import CliRepo
from tests.support import SourceCopy


def test_diverged_text(cli: CliRepo, source: SourceCopy):
    """`show` of a ticket with diverged refs prints the conflict, a hint and each ref's diff, so the
    person can merge them.
    """
    source.setup_diverged()
    output = cli.run("show", "TASK-1").stdout
    for text in (
        "title: original",
        "conflict: ticket `TASK-1` has diverged refs:",
        "merge them into one branch",
        "changes on origin/task-1:",
        "+title: branch",
        "changes on task-1:",
        "+title: local",
    ):
        assert text in output


@settings(max_examples=examples(25), deadline=None)
@given(
    states=st.lists(
        st.sampled_from(["plain", "local", "remote", "diverged"]), min_size=1, max_size=4
    )
)
def test_show_matches_list(cli: CliRepo, states):
    """`show` and `list` agree on which tickets conflict and on the refs involved."""
    original_cwd = Path.cwd()
    with tempfile.TemporaryDirectory() as temp:
        example = SourceCopy(Path(temp))
        os.chdir(example.root)
        try:
            (example.root / "chitty.toml").write_text((cli.root / "chitty.toml").read_text())
            example.init_git()
            for number in range(1, len(states) + 1):
                example.file(number)
            example.commit()
            for number, state in enumerate(states, 1):
                if state == "plain":
                    continue
                branch = f"task-{number}"
                example.git("checkout", "-b", branch)
                example.file(number, "branch")
                example.commit()
                if state in ("remote", "diverged"):
                    example.git(
                        "update-ref",
                        f"refs/remotes/origin/{branch}",
                        example.git("rev-parse", "HEAD"),
                    )
                if state == "diverged":
                    example.git("reset", "--hard", "main")
                    example.file(number, "local")
                    example.commit()
                example.git("checkout", "main")
                if state == "remote":
                    example.git("branch", "-D", branch)
                if state in ("remote", "local"):
                    example.file(number, "main")
                    example.commit()
            for item in cli.json("list"):
                shown = cli.json("show", item["id"])
                assert shown.get("conflict") == item.get("conflict")
                if "conflict" in item:
                    refs = re.findall(r"`([^`]+)`", item["conflict"])[1:]
                    assert [c["ref"] for c in shown["conflict_changes"]] == refs
                else:
                    assert "conflict_changes" not in shown
        finally:
            os.chdir(original_cwd)


def test_no_common_history(cli: CliRepo, source: SourceCopy):
    """Refs with no common history make `show` fail with a clear error."""
    source.setup_orphan()
    source.git("update-ref", "refs/remotes/origin/task-1", source.git("rev-parse", "task-1"))
    source.git("branch", "-D", "task-1")
    source.git("checkout", "-b", "task-1")
    source.file(1, "local")
    source.commit()
    source.git("checkout", "main")
    assert "no common history" in cli.run("show", "TASK-1", exit_code=1).stderr


def test_writes_still_refused(cli: CliRepo, source: SourceCopy):
    """Editing a ticket with diverged refs is refused, so no copy is overwritten."""
    source.setup_diverged()
    assert "has diverged refs" in cli.run("edit", "TASK-1", "--note", "x", exit_code=1).stderr


def test_changed_both_json_and_mcp(cli: CliRepo, source: SourceCopy):
    """JSON `show` and MCP `show` give the same conflict fields, with a diff per ref."""
    source.setup_changed_both()
    source.git("update-ref", "refs/remotes/origin/task-1", source.git("rev-parse", "task-1"))
    source.git("branch", "-D", "task-1")
    data = json.loads(cli.run("show", "TASK-1", "--json").stdout)
    with patch.object(mcp, "_repo", return_value=Repo.open(source.root)):
        other = mcp.show("TASK-1")
    for key in ("conflict", "conflict_hint", "conflict_changes"):
        assert data[key] == other[key]
    assert [c["ref"] for c in data["conflict_changes"]] == ["origin/task-1", "main"]
    assert "+title: branch" in data["conflict_changes"][0]["diff"]
    assert "+title: main" in data["conflict_changes"][1]["diff"]
