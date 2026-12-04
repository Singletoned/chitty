import json
import os
import sys
from pathlib import Path

import pytest

import chitty
from tests.conftest import RunnerRepo


def test_error_ticket_gets_repair_mode(runner: RunnerRepo):
    """An `error` ticket starts the agent in `repair` mode, so it gets the repair guide."""
    runner.set_agent_command("fake-agent {mode} {id}")
    ticket = runner.json("add", "Repair ticket", "-d", "Description.", "-s", "todo")["id"]
    runner.run("edit", ticket, "-s", "error")
    runner.write_fake("text = text.replace('status: error', 'status: review')")
    runner.run("run", "--errors")
    assert runner.invocations_seen()[0] == ["repair", ticket]


def test_errors_lands_failed_landing_without_agent(runner: RunnerRepo, monkeypatch):
    runner.write_fake("text = text.replace('status: error', 'status: review')")
    ticket = runner.json("add", "Landing", "-d", "Description.", "-s", "todo")["id"]
    worktree = runner.tmp / "branch"
    runner.git("worktree", "add", "-b", ticket.lower(), str(worktree))
    monkeypatch.chdir(worktree)
    runner.run("edit", ticket, "-s", "error")
    runner.run("edit", ticket, "-s", "done", "--human", "--note", "Reviewed.")
    runner.run("edit", ticket, "-s", "error")
    (worktree / "feature.txt").write_text("feature\n")
    runner.git("-C", str(worktree), "add", "feature.txt")
    runner.git("-C", str(worktree), "commit", "-m", "feature")
    monkeypatch.chdir(runner.root)
    runner.run("run", "--errors")
    assert runner.invocations_seen() == []
    assert runner.git("show", "main:feature.txt") == "feature"
    assert "feature" in runner.git("log", "--format=%s", "main")
    assert runner.json("show", ticket)["status"] == "done"


def test_todo_ticket_gets_work_mode(runner: RunnerRepo):
    """A `todo` ticket starts the agent in `work` mode."""
    runner.set_agent_command("fake-agent {mode} {id}")
    ticket = runner.json("add", "Work ticket", "-d", "Description.", "-s", "todo")["id"]
    runner.write_fake("text = text.replace('status: todo', 'status: review')")
    runner.run("run", "--ticket", ticket)
    assert runner.invocations_seen()[0] == ["work", ticket]


def test_review_ticket_gets_review_mode(runner: RunnerRepo):
    """A `review` ticket starts the agent in `review` mode."""
    runner.set_agent_command("fake-agent {mode} {id}")
    ticket = runner.json("add", "Review ticket", "-d", "Description.", "-s", "review")["id"]
    runner.git("branch", ticket.lower())
    runner.write_fake("text = text.replace('status: review', 'status: doing')")
    runner.run("run", "--ticket", ticket)
    assert runner.invocations_seen()[0] == ["review", ticket]


def test_agent_path_isolates_runner_executable(runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch):
    """The agent gets the runner's own `chitty` through a temporary link but the project's own
    `python` and `pytest`, so it never runs tools from Chitty's install.
    """
    original_path = os.environ["PATH"]
    runner_bin = Path(sys.executable).parent
    monkeypatch.setenv(
        "PATH",
        os.pathsep.join(
            part for part in original_path.split(os.pathsep) if Path(part) != runner_bin
        ),
    )
    for name in ("pytest", "python"):
        executable = runner.bindir / name
        executable.write_text("#!/bin/sh\nexit 0\n")
        executable.chmod(0o755)
    for mode in ("work", "review"):
        status = "todo" if mode == "work" else "review"
        ticket = runner.json("add", mode, "-d", "Description.", "-s", status)["id"]
        if mode == "review":
            runner.git("branch", ticket.lower())
        output = runner.tmp / f"{mode}.json"
        runner.write_fake(
            "import json, os, shutil\n"
            "names = ('chitty', 'pytest', 'python')\n"
            "paths = {name: shutil.which(name) for name in names}\n"
            "paths['islink'] = os.path.islink(paths['chitty'])\n"
            "paths['realpath'] = os.path.realpath(paths['chitty'])\n"
            f"Path({str(output)!r}).write_text(json.dumps(paths))\n"
            f"text = text.replace('status: {status}', 'status: blocked')"
        )
        runner.run("run", "--ticket", ticket)
        paths = json.loads(output.read_text())
        assert paths["islink"]
        assert paths["realpath"] == str((runner_bin / "chitty").resolve())
        for name in ("pytest", "python"):
            assert Path(paths[name]).parent == runner.bindir
        assert not Path(paths["chitty"]).exists()


def test_prompt_command_uses_repair_guide(runner: RunnerRepo):
    """An agent command using `{prompt}` gets the repair guide for an `error` ticket, so prompt-
    driven agents are told to repair.
    """
    ticket = runner.json("add", "Repair prompt", "-d", "Description.", "-s", "todo")["id"]
    runner.run("edit", ticket, "-s", "error")
    runner.set_agent_command("fake-agent {prompt}")
    from chitty.store import guide

    prompt = (
        f"chitty-session: role=repair ticket={ticket} project=repo version={chitty.__version__}\n\n"
        + guide("repair", ticket, directory=Path.cwd(), workflow="runner")
    )
    fake = runner.bindir / "fake-agent"
    fake.write_text(
        f"#!{__import__('sys').executable}\n"
        "import subprocess, sys\n"
        "from pathlib import Path\n"
        f"Path({str(runner.invocations)!r}).open('a').write(repr(sys.argv[1:]) + '\\n')\n"
        "assert sys.argv[1] == " + repr(prompt) + "\n"
        f"path = next(Path('chitty/tasks').glob('{ticket}--*.md'))\n"
        "path.write_text(path.read_text().replace('status: error', 'status: review'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'repair'], check=True)\n"
        "Path('repair.py').write_text('fixed = True\\n')\n"
        "subprocess.run(['git', 'add', 'repair.py'], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'repair work'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | __import__("stat").S_IXUSR)
    runner.run("run", "--errors")
    assert runner.invocations_seen() == [[prompt]]
    assert runner.json("show", ticket)["status"] == "review"
