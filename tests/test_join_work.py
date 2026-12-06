import json
import os
import shlex
import subprocess
import sys

from tests.conftest import RunnerRepo


def prepare(runner: RunnerRepo, command: str | None) -> str:
    config = runner.root / "chitty.toml"
    text = config.read_text().replace(
        "autocommit = true", 'autocommit = true\nuntestable_agent = "writer"'
    )
    text += '\n[agent_commands]\nwriter = "fake-agent"\n'
    if command is not None:
        text += f"\n[join_commands]\nwriter = {json.dumps(command)}\n"
    config.write_text(text)
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure join")
    task = runner.ticket()
    runner.run("edit", task, "--add-label", "untestable")
    runner.run("edit", task, "-s", "doing")
    runner.run("worktree", "task", task)
    worktree = runner.root / ".worktrees" / task.lower()
    (worktree / "work.txt").write_text("work\n")
    subprocess.run(["git", "add", "work.txt"], cwd=worktree, check=True)
    subprocess.run(["git", "commit", "-m", "work"], cwd=worktree, check=True)
    os.chdir(worktree)
    try:
        runner.run("edit", task, "-s", "review")
    finally:
        os.chdir(runner.root)
    return task


def test_join_resumes_untestable_worker(runner: RunnerRepo):
    script = runner.tmp / "agent.py"
    output = runner.tmp / "output.json"
    script.write_text(
        "import json, os, sys\n"
        "from pathlib import Path\n"
        f"Path({str(output)!r}).write_text(json.dumps([os.getcwd(), sys.argv[1:]]))\n"
    )
    command = shlex.join([sys.executable, str(script), "--continue", "two words"])
    task = prepare(runner, command)
    runner.run("join", task)
    cwd, argv = json.loads(output.read_text())
    assert cwd == str(runner.root / ".worktrees" / task.lower())
    assert argv == ["--continue", "two words"]


def test_join_refuses_without_join_command(runner: RunnerRepo):
    task = prepare(runner, None)
    result = runner.run("join", task, exit_code=1)
    assert "join_commands.writer" in result.stderr


def test_join_refuses_without_untestable_agent(runner: RunnerRepo):
    task = runner.ticket()
    runner.run("edit", task, "--add-label", "untestable")
    result = runner.run("join", task, exit_code=1)
    assert "untestable_agent" in result.stderr


def test_join_refuses_other_tickets(runner: RunnerRepo):
    task = runner.ticket()
    result = runner.run("join", task, exit_code=1)
    assert "not untestable" in result.stderr
