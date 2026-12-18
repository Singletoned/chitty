import os
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "watch_release.py"

FAKES = {
    "gh": """#!/bin/sh
echo "gh $*" >> "$CALLS"
if [ "$2" = list ]; then echo '[{"databaseId": 7, "url": "https://example.invalid/7"}]'; fi
if [ "$2" = watch ]; then exit "$WATCH_STATUS"; fi
""",
    "uv": """#!/bin/sh
echo "uv $*" >> "$CALLS"
if [ "$2" = list ]; then printf 'chitty v1.2.3\\n- chitty\\n'; fi
""",
    "sump": """#!/bin/sh
echo "sump $*" >> "$CALLS"
""",
}


def run_script(bin_dir: Path, watch_status: int) -> tuple[subprocess.CompletedProcess[str], str]:
    for name, body in FAKES.items():
        path = bin_dir / name
        path.write_text(body)
        path.chmod(0o755)
    calls = bin_dir / "calls"
    calls.touch()
    environment = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "CALLS": str(calls),
        "WATCH_STATUS": str(watch_status),
    }
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), "1.2.3"],
        check=False,
        env=environment,
        capture_output=True,
        text=True,
    )
    return completed, calls.read_text()


def test_success_upgrades_global_chitty(tmp_path: Path) -> None:
    """`scripts/watch_release.py` waits for the release workflow and, on success, installs
    the released version as the global `chitty`.
    """
    completed, calls = run_script(tmp_path, 0)
    assert completed.returncode == 0, completed.stderr
    assert "gh run list --workflow release.yml --branch v1.2.3" in calls
    assert "gh run watch 7 --exit-status" in calls
    assert "uv tool install --refresh-package chitty chitty==1.2.3" in calls
    assert "sump" not in calls


def test_failure_names_the_run_and_exits_non_zero(tmp_path: Path) -> None:
    """A failed release workflow exits non-zero naming the run, and installs nothing."""
    completed, calls = run_script(tmp_path, 1)
    assert completed.returncode != 0
    assert "publish workflow failed for v1.2.3: https://example.invalid/7" in completed.stderr
    assert "sump" not in calls
    assert "uv tool install" not in calls
