import json
import os
import shlex
import subprocess
import sys

from tests.conftest import RunnerRepo


def prepare(runner: RunnerRepo, command: str | None) -> str:
    config = runner.root / "chitty.toml"
    text = config.read_text()
    text += '\n[agent_commands]\nwriter = "fake-agent"\n'
    if command is not None:
        text += f"\n[join_commands]\nwriter = {json.dumps(command)}\n"
    config.write_text(text)
    runner.git("add", "chitty.toml")
    runner.git("commit", "-m", "configure join")
    task = runner.ticket()
    runner.run("edit", task, "-s", "doing")
    path = next((runner.root / "chitty/tasks").glob(f"{task}--*.md"))
    path.write_text(
        path.read_text().rstrip()
        + "\n- 2026-01-01T00:00:00Z actor: ran work with agent_commands.writer\n"
    )
    runner.git("add", str(path))
    runner.git("commit", "-m", "record work agent")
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


def test_join_refuses_without_work_agent(runner: RunnerRepo):
    task = runner.ticket()
    result = runner.run("join", task, exit_code=1)
    assert "no recorded work agent" in result.stderr


def test_join_refuses_plain_work_agent(runner: RunnerRepo):
    task = runner.ticket()
    path = next((runner.root / "chitty/tasks").glob(f"{task}--*.md"))
    path.write_text(
        path.read_text().rstrip() + "\n- 2026-01-01T00:00:00Z actor: ran work with agent_command\n"
    )
    result = runner.run("join", task, exit_code=1)
    assert "plain agent_command" in result.stderr
