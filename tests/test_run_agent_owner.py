import os
import stat
import subprocess
import sys

from tests.conftest import CliRepo


def test_run_uses_owner_agent(cli: CliRepo, monkeypatch):
    config = cli.root / "chitty.toml"
    config.write_text(
        config.read_text()
        .replace(
            'agent_command = "pi --chitty-{mode} {id}"',
            'agent_command = "fake-agent default {mode} {id}"\n'
            "\n[agent_commands]\n"
            'writer = "fake-agent writer {mode} {id}"\n'
            'other = "fake-agent other {mode} {id}"',
        )
        .replace("autocommit = false", 'autocommit = true\nsetup = "true"')
    )

    def git(*args):
        subprocess.run(["git", *args], cwd=cli.root, check=True, capture_output=True)

    git("init", "--quiet")
    git("branch", "-M", "main")
    git("config", "user.email", "test@example.com")
    git("config", "user.name", "Test")
    fake = cli.root / "bin" / "fake-agent"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import subprocess, sys\n"
        "from pathlib import Path\n"
        "Path('invocation').write_text(sys.argv[1])\n"
        "id = next(arg for arg in sys.argv if arg.startswith('TASK-'))\n"
        "path = next(Path('chitty/tasks').glob(f'{id}--*.md'))\n"
        "path.write_text(path.read_text().replace('status: doing', 'status: blocked'))\n"
        "subprocess.run(['git', 'add', str(path)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'agent'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setenv("PATH", f"{fake.parent}:{os.environ.get('PATH', '')}")
    git("add", "--all")
    git("commit", "--quiet", "-m", "setup")
    for expected, extra in [("writer", ()), ("other", ("--agent", "other"))]:
        ticket = cli.json("add", "-s", "todo", "Writing", "-d", "Description", "--owner", "writer")[
            "id"
        ]
        cli.run("run", *extra)
        assert (cli.root / ".worktrees" / ticket.lower() / "invocation").read_text() == expected

    result = cli.run("run", "--owner", "alice", exit_code=1)
    assert "agent_commands" in result.stderr
