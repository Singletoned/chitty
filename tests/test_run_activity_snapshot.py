import os
import subprocess
from pathlib import Path

from chitty.run import _activity_snapshot


def test_activity_snapshot_never_writes_the_index(tmp_path: Path):
    """Idle polling runs beside the agent, so it must not take the index lock that the agent's own
    `git add` and `git commit` need.
    """
    subprocess.run(["git", "init", "--quiet"], cwd=tmp_path, check=True)
    tracked = tmp_path / "tracked.txt"
    tracked.write_text("same\n")
    subprocess.run(["git", "add", "tracked.txt"], cwd=tmp_path, check=True)
    # Stale stat data with unchanged content: a plain `git status` refreshes and rewrites the index.
    stat = tracked.stat()
    os.utime(tracked, ns=(stat.st_atime_ns, stat.st_mtime_ns - 10**9))
    index = tmp_path / ".git" / "index"
    before = index.read_bytes()
    with (tmp_path / "log").open("wb+") as log:
        _activity_snapshot(tmp_path, log)
    assert index.read_bytes() == before
