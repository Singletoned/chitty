"""Machine-local call log shared by front ends."""

import json
import sys
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from chitty.actor import actor
from chitty.config import chitty_data_path, find_root, load_repo_config
from chitty.errors import ChittyError


def _utc(started: datetime) -> datetime:
    if started.utcoffset() is None:
        raise ValueError("started must be timezone-aware")
    return started.astimezone(UTC)


def calls_path(started: datetime) -> Path:
    utc = _utc(started)
    return chitty_data_path() / "calls" / f"{utc.year:04d}-{utc.month:02d}.jsonl"


def record_call(
    *,
    front_end: Literal["cli", "mcp"],
    command: str | None,
    options: Iterable[str],
    exit_code: int | None,
    error: str | None,
    started: datetime,
    seconds: float,
) -> None:
    try:
        path = calls_path(started)
        try:
            project = load_repo_config(find_root(Path.cwd())).project
        except ChittyError:
            project = None
        try:
            name = actor()
        except ChittyError:
            name = None
        record = {
            "started": _utc(started).isoformat(timespec="microseconds").replace("+00:00", "Z"),
            "seconds": round(seconds, 3),
            "front_end": front_end,
            "command": command,
            "options": sorted(set(options)),
            "exit": exit_code,
            "error": error,
            "project": project,
            "actor": name,
        }
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(record, separators=(",", ":")) + "\n")
    except Exception as exc:  # noqa: BLE001 - logging must not change the exit code
        print(f"warning: cannot write call log: {exc}", file=sys.stderr)
