import subprocess

import pytest

from tests.conftest import RunnerRepo


@pytest.mark.parametrize("case_name", ["edit", "uncommitted", "code", "blocked"])
def test_repair_requires_committed_work_outside_ticket_directories(
    runner: RunnerRepo, case_name: str
):
    """A repair agent's ticket reaches review only with committed work outside ticket files;
    otherwise it is blocked with a note naming the worktree and commit, so empty repairs never
    get reviewed.
    """
    ticket = runner.json("add", "Broken", "-d", "Description.", "-s", "error")["id"]
    runner.git("branch", ticket.lower())
    script = (
        "from pathlib import Path\n"
        "import subprocess\n"
        f"ticket = next(Path('chitty/tasks').glob('{ticket}--*.md'))\n"
    )
    if case_name == "edit":
        script += f"subprocess.run(['chitty', 'edit', {ticket!r}, '-s', 'review'], check=True)\n"
    elif case_name == "code":
        script += (
            "Path('repair.py').write_text('fixed = True\\n')\n"
            "subprocess.run(['git', 'add', 'repair.py'], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'Repair', "
            f"'-m', 'Task: {ticket}'], "
            "check=True)\n"
            f"subprocess.run(['chitty', 'edit', {ticket!r}, '-s', 'review'], check=True)\n"
        )
    elif case_name == "uncommitted":
        script += (
            "ticket.write_text(ticket.read_text().replace('status: error', 'status: review'))\n"
        )
    else:
        script += (
            "ticket.write_text(ticket.read_text().replace("
            "'status: error', 'status: blocked'))\n"
            "subprocess.run(['git', 'add', str(ticket)], check=True)\n"
            "subprocess.run(['git', 'commit', '--quiet', '-m', 'blocked'], check=True)\n"
        )
    fake = runner.bindir / "fake-agent"
    fake.write_text(f"#!{__import__('sys').executable}\n" + script)
    fake.chmod(fake.stat().st_mode | __import__("stat").S_IXUSR)
    if case_name in {"uncommitted", "edit"}:
        result = runner.run("run", "--errors")
        task = runner.json("show", ticket)
        assert task["status"] == "blocked", result.stderr
        message = (
            f"repair agent left {ticket} in invalid status error; expected review or blocked"
            if case_name == "uncommitted"
            else f"repair agent returned {ticket} to review with no change beyond its ticket files"
        )
        note = task["notes"].rsplit("\n### ", 1)[-1]
        assert message in note
        worktree = runner.root / ".worktrees" / ticket.lower()
        assert str(worktree) in note
        head = subprocess.check_output(
            ["git", "rev-parse", "HEAD^"], cwd=worktree, text=True
        ).strip()
        assert head in note
        assert "chitty/run/" in note
    else:
        result = runner.run("run", "--errors")
        expected = "blocked" if case_name == "blocked" else "review"
        assert runner.json("show", ticket)["status"] == expected, result.stderr
