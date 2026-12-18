import importlib.util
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


def test_install_retries_with_fresh_package_metadata(tmp_path: Path, monkeypatch) -> None:
    uv = tmp_path / "uv"
    uv.write_text(
        """#!/bin/sh
 echo "uv $*" >> "$CALLS"
 if [ "$2" = list ]; then
   if [ -f "$READY" ]; then echo 'chitty v1.2.3'; else echo 'chitty v1.2.2'; fi
 elif [ "$2" = install ]; then
   if [ ! -f "$ATTEMPTED" ]; then touch "$ATTEMPTED"; exit 1; fi
   if [ "$3" = --refresh-package ] && [ "$4" = chitty ] && [ "$5" = chitty==1.2.3 ]; then
     touch "$READY"
   fi
 fi
"""
    )
    uv.chmod(0o755)
    calls = tmp_path / "calls"
    monkeypatch.setenv("PATH", f"{tmp_path}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setenv("CALLS", str(calls))
    monkeypatch.setenv("ATTEMPTED", str(tmp_path / "attempted"))
    monkeypatch.setenv("READY", str(tmp_path / "ready"))
    spec = importlib.util.spec_from_file_location("watch_release", SCRIPT)
    assert spec and spec.loader
    watcher = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(watcher)
    monkeypatch.setattr(watcher.time, "sleep", lambda _: None)

    watcher.upgrade("1.2.3")

    assert calls.read_text().splitlines() == [
        "uv tool install --refresh-package chitty chitty==1.2.3",
        "uv tool list",
        "uv tool install --refresh-package chitty chitty==1.2.3",
        "uv tool list",
    ]


def test_failure_names_the_run_and_exits_non_zero(tmp_path: Path) -> None:
    """A failed release workflow exits non-zero naming the run, and installs nothing."""
    completed, calls = run_script(tmp_path, 1)
    assert completed.returncode != 0
    assert "publish workflow failed for v1.2.3: https://example.invalid/7" in completed.stderr
    assert "sump" not in calls
    assert "uv tool install" not in calls
