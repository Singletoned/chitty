import subprocess

import pytest

from tests.conftest import RunnerRepo


@pytest.mark.parametrize(
    "case_name", ["edit", "uncommitted", "uncommitted_code", "code", "blocked"]
)
def test_repair_requires_committed_review(runner: RunnerRepo, case_name: str):
    """A review outcome must be committed, whether or not the repair changes code."""
    ticket = runner.json("add", "Broken", "-d", "Description.", "-s", "error")["id"]
    runner.git("branch", ticket.lower())
    script = (
        "from pathlib import Path\n"
        "import subprocess\n"
        f"ticket = next(Path('chitty/tasks').glob('{ticket}--*.md'))\n"
    )
    if case_name == "edit":
        script += f"subprocess.run(['chitty', 'edit', {ticket!r}, '-s', 'review'], check=True)\n"
    elif case_name in {"code", "uncommitted_code", "uncommitted"}:
        if case_name != "uncommitted":
            script += (
                "Path('repair.py').write_text('fixed = True\\n')\n"
                "subprocess.run(['git', 'add', 'repair.py'], check=True)\n"
                "subprocess.run(['git', 'commit', '--quiet', '-m', 'Repair', "
                f"'-m', 'Task: {ticket}'], "
                "check=True)\n"
            )
        if case_name == "code":
            script += (
                f"subprocess.run(['chitty', 'edit', {ticket!r}, '-s', 'review'], check=True)\n"
            )
        else:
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
    if case_name in {"uncommitted", "uncommitted_code"}:
        result = runner.run("run", "--errors")
        task = runner.json("show", ticket)
        assert task["status"] == "blocked", result.stderr
        message = f"repair agent set {ticket} to review without committing it"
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
        if expected == "review":
            assert f"{ticket}: error → review" in result.stdout
