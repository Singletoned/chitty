import os
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_linux.sh"


def test_unresponsive_docker_skips_before_build(tmp_path):
    docker = tmp_path / "docker"
    calls = tmp_path / "calls"
    docker.write_text('#!/bin/sh\necho "$1" >> "$CALLS"\nexec sleep 60\n')
    docker.chmod(0o755)
    result = subprocess.run(
        ["sh", str(SCRIPT)],
        env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "CALLS": str(calls)},
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0
    assert "skipping the Linux check" in result.stderr
    assert "service" in result.stderr and "context" in result.stderr
    assert calls.read_text().splitlines() == ["info"]


def test_docker_failure_skips_without_build(tmp_path):
    docker = tmp_path / "docker"
    docker.write_text('#!/bin/sh\necho "$1" >> "$CALLS"\nexit 1\n')
    docker.chmod(0o755)
    calls = tmp_path / "calls"
    result = subprocess.run(
        ["sh", str(SCRIPT)],
        env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "CALLS": str(calls)},
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0
    assert "skipping the Linux check" in result.stderr
    assert "service" in result.stderr and "context" in result.stderr
    assert calls.read_text().splitlines() == ["info"]


def test_ready_docker_build_failure_fails(tmp_path):
    docker = tmp_path / "docker"
    docker.write_text('#!/bin/sh\necho "$1" >> "$CALLS"\n[ "$1" = info ]\n')
    docker.chmod(0o755)
    calls = tmp_path / "calls"
    result = subprocess.run(
        ["sh", str(SCRIPT)],
        env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "CALLS": str(calls)},
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode != 0
    assert calls.read_text().splitlines() == ["info", "build"]
