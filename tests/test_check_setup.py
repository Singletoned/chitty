import json
import re
from pathlib import Path

import pytest

from tests.conftest import RunnerRepo


def configure(runner: RunnerRepo, setup: str, check: str, extra: str = "") -> None:
    config = runner.root / "chitty.toml"
    text = re.sub(
        r"^setup = .*$",
        lambda _: f"setup = {json.dumps(setup)}",
        config.read_text(),
        flags=re.MULTILINE,
    )
    text = re.sub(
        r"^check = .*$", lambda _: f"check = {json.dumps(check)}", text, flags=re.MULTILINE
    )
    if extra.startswith("command_timeout"):
        text = extra + "\n" + text
    else:
        text += "\n" + extra + "\n"
    config.write_text(text)
    runner.git("add", "chitty.toml")
    runner.git("commit", "--quiet", "-m", "configure")


@pytest.mark.parametrize("linked", [False, True])
def test_check_setup_passes(
    runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch, linked: bool
) -> None:
    setup = runner.tmp / "setup"
    check = runner.tmp / "check"
    configure(runner, f"sh -c 'pwd > {setup}'", f"sh -c 'pwd > {check}'")
    if linked:
        other = runner.tmp / "other"
        runner.git("worktree", "add", "-b", "other", str(other), "main")
        monkeypatch.chdir(other)
    before = [
        runner.git(*args)
        for args in (
            ("branch", "--list"),
            ("worktree", "list", "--porcelain"),
            ("rev-parse", "main"),
            ("status", "--porcelain"),
        )
    ]
    result = runner.run("run", "--check-setup")
    assert result.stdout == "setup and check passed\n"
    path = Path(setup.read_text().strip())
    assert path == Path(check.read_text().strip())
    assert path.parent == runner.root / ".worktrees"
    assert not path.exists()
    assert not runner.invocations_seen()
    assert before == [
        runner.git(*args)
        for args in (
            ("branch", "--list"),
            ("worktree", "list", "--porcelain"),
            ("rev-parse", "main"),
            ("status", "--porcelain"),
        )
    ]


@pytest.mark.parametrize(
    "setup,check,extra,cause",
    [
        ("sh -c 'echo setup-marker; exit 3'", "true", "", "setup-marker"),
        ("true", "sh -c 'echo check-marker; exit 3'", "", "check-marker"),
        ("true", "sleep 5", "command_timeout = 1", "timed out"),
        ("missing-executable-chitty-test", "true", "", "missing executable"),
    ],
)
def test_check_setup_fails(
    runner: RunnerRepo, setup: str, check: str, extra: str, cause: str
) -> None:
    configure(runner, setup, check, extra)
    before = runner.git("worktree", "list", "--porcelain")
    result = runner.run("run", "--check-setup", exit_code=1)
    assert cause in result.stderr
    assert ("setup" if setup != "true" else "check") in result.stderr
    assert not runner.invocations_seen()
    assert runner.git("worktree", "list", "--porcelain") == before


def test_check_setup_warns_about_uncommitted_files(runner: RunnerRepo) -> None:
    configure(runner, "./local-script", "true")
    (runner.root / "local-script").write_text("#!/bin/sh\nexit 0\n")
    result = runner.run("run", "--check-setup", exit_code=1)
    assert "local-script" in result.stderr and "will not contain" in result.stderr
    configure(runner, "true", "true")
    result = runner.run("run", "--check-setup")
    assert "local-script" in result.stderr and "will not contain" in result.stderr


@pytest.mark.parametrize(
    "options",
    [
        ("--ticket", "1"),
        ("--owner", "x"),
        ("--errors",),
        ("--loop",),
        ("--mode", "work"),
        ("--", "--model", "x"),
    ],
)
def test_check_setup_options(runner: RunnerRepo, options: tuple[str, ...]) -> None:
    marker = runner.tmp / "marker"
    configure(runner, f"touch {marker}", f"touch {marker}")
    result = runner.run("run", "--check-setup", *options, exit_code=2)
    assert "--check-setup" in result.stderr
    assert not marker.exists()
    assert not runner.invocations_seen()


def test_check_setup_interrupt_cleans_worktree(
    runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = runner.git("worktree", "list", "--porcelain")

    def interrupt(phase: str, command: str, worktree: Path, timeout: int) -> int:
        raise KeyboardInterrupt

    monkeypatch.setattr("chitty.run.run_logged", interrupt)
    result = runner.run("run", "--check-setup", exit_code=130)
    assert "interrupted during setup" in result.stderr
    assert runner.git("worktree", "list", "--porcelain") == before


def test_check_setup_named_agent(runner: RunnerRepo) -> None:
    configure(runner, "true", "true", '[agent_commands]\nchosen = "fake-agent {prompt}"')
    config = runner.root / "chitty.toml"
    config.write_text(
        config.read_text().replace('agent_command = "fake-agent {mode} {id} {prompt}"', "")
    )
    runner.git("add", "chitty.toml")
    runner.git("commit", "--quiet", "-m", "remove default agent")
    runner.run("run", "--check-setup", "--agent", "chosen")
    assert "agent_command" in runner.run("run", "--check-setup", exit_code=1).stderr
    assert (
        "unknown agent"
        in runner.run("run", "--check-setup", "--agent", "unknown", exit_code=1).stderr
    )
    assert not runner.invocations_seen()
