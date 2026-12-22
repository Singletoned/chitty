"""Per-ticket locks shared by runs and planning sessions.

A lock is an exclusive `flock` on `<git common dir>/chitty/run/<ID>.lock`, so
every worktree of a clone sees the same locks and nothing is committed. The
kernel releases a `flock` when all holders of its descriptor exit. Agents
inherit the ticket lock so they remain protected if the runner is killed.
Locks are machine-local: Chitty runs on one machine today.
"""

import fcntl
import json
import os
import subprocess
import threading
from collections.abc import Generator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

from chitty.config import git_common_dir
from chitty.errors import ChittyError

LOCK_SUFFIX = ".lock"
LANDING_LOCK = "landing.lock"
TRIAGE_LOCK = "triage.lock"
MAIN_CHECKOUT_LOCK = "main-checkout.lock"
WORKTREE_LOCK = "worktree.lock"

# Scoped to the runner's ticket; other commands do not inherit this descriptor.
agent_lock_descriptor: ContextVar[int | None] = ContextVar("agent_lock_descriptor", default=None)


class TicketLocked(ChittyError):
    """Another process holds this ticket's run lock."""


def _directory(root: Path) -> Path | None:
    common = git_common_dir(root)
    return None if common is None else common / "chitty" / "run"


@contextmanager
def run_lock(
    root: Path,
    task_id: str,
    *,
    actor: str,
    mode: Literal["work", "review", "errors", "plan"],
) -> Generator[None]:
    """Hold `task_id`'s run lock for the block, or raise `TicketLocked`."""
    directory = _directory(root)
    if directory is None:
        raise ChittyError(f"{root} is not in a Git repository")
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{task_id}{LOCK_SUFFIX}"
    # Descriptors are non-inheritable except when explicitly passed to the agent.
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            content = path.read_text().strip() or "unknown"
            try:
                parsed: object = json.loads(content)
                record = cast(dict[str, Any], parsed) if isinstance(parsed, dict) else None
                process = record.get("pid", content) if record is not None else content
            except json.JSONDecodeError:
                process = content
            raise TicketLocked(f"{task_id} is being run by process {process}") from None
        record = {
            "pid": os.getpid(),
            "actor": actor,
            "mode": mode,
            "started": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        }
        os.ftruncate(descriptor, 0)
        os.write(descriptor, (json.dumps(record) + "\n").encode())
        token = agent_lock_descriptor.set(descriptor)
        try:
            yield
        finally:
            agent_lock_descriptor.reset(token)
            fcntl.flock(descriptor, fcntl.LOCK_UN)
    finally:
        os.close(descriptor)


# Lock files this process holds through `main_checkout_lock`, with how many
# entries are open. `flock` belongs to an open file description, so a second
# `os.open` and `flock` in the same process would wait on itself forever; a
# nested entry (a store write inside a landing, or one write inside another)
# reuses the held lock instead.
_HELD_MAIN_CHECKOUT_LOCKS: dict[Path, int] = {}
_MAIN_CHECKOUT_LOCK_GUARD = threading.RLock()


@contextmanager
def main_checkout_lock(root: Path) -> Generator[None]:
    """Serialize brief writes to a repository's primary checkout.

    Re-entrant within one process: only the outermost entry takes and releases
    the `flock`.
    """
    directory = _directory(root)
    if directory is None:
        yield
        return
    path = (directory / MAIN_CHECKOUT_LOCK).resolve()
    # RLock permits same-thread nesting while making the held-path map and
    # critical section exclusive between threads in this process.
    with _MAIN_CHECKOUT_LOCK_GUARD:
        if path in _HELD_MAIN_CHECKOUT_LOCKS:
            _HELD_MAIN_CHECKOUT_LOCKS[path] += 1
            try:
                yield
            finally:
                _HELD_MAIN_CHECKOUT_LOCKS[path] -= 1
            return
        directory.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            _HELD_MAIN_CHECKOUT_LOCKS[path] = 1
            try:
                yield
            finally:
                del _HELD_MAIN_CHECKOUT_LOCKS[path]
        finally:
            os.close(descriptor)


# Each worktree needs its own guard: holding one must not stall another.
_WORKTREE_GUARDS: dict[Path, threading.RLock] = {}
_WORKTREE_GUARDS_LOCK = threading.Lock()
_HELD_WORKTREE_LOCKS: set[Path] = set()


@contextmanager
def worktree_write_lock(root: Path) -> Generator[None]:
    """Serialize writes in one linked worktree, re-entrantly in the same thread."""
    result = subprocess.run(
        ["git", "rev-parse", "--absolute-git-dir"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    path = Path(result.stdout.strip()).resolve() / "chitty-write.lock"
    with _WORKTREE_GUARDS_LOCK:
        guard = _WORKTREE_GUARDS.setdefault(path, threading.RLock())
    with guard:
        if path in _HELD_WORKTREE_LOCKS:
            yield
            return
        descriptor = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            _HELD_WORKTREE_LOCKS.add(path)
            try:
                yield
            finally:
                _HELD_WORKTREE_LOCKS.remove(path)
        finally:
            os.close(descriptor)


@contextmanager
def landing_lock(root: Path) -> Generator[None]:
    """Serialize Git mutations that land different tickets onto the same branch."""
    directory = _directory(root)
    if directory is None:
        raise ChittyError(f"{root} is not in a Git repository")
    directory.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(directory / LANDING_LOCK, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        os.close(descriptor)


@contextmanager
def worktree_lock(root: Path) -> Generator[None]:
    """Serialize Git worktree additions and pruning across the clone."""
    directory = _directory(root)
    if directory is None:
        raise ChittyError(f"{root} is not in a Git repository")
    directory.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(directory / WORKTREE_LOCK, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        yield
    finally:
        os.close(descriptor)


@contextmanager
def triage_lock(root: Path) -> Generator[bool]:
    """Try to serialize error triage across runners without waiting."""
    directory = _directory(root)
    if directory is None:
        raise ChittyError(f"{root} is not in a Git repository")
    directory.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(directory / TRIAGE_LOCK, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
        else:
            yield True
    finally:
        os.close(descriptor)


def locked_ids(root: Path) -> set[str]:
    """IDs whose run lock another descriptor holds, including in this process."""
    directory = _directory(root)
    if directory is None or not directory.is_dir():
        return set()
    return {
        path.name.removesuffix(LOCK_SUFFIX)
        for path in directory.glob(f"*{LOCK_SUFFIX}")
        if _held(path)
    }


def is_locked(root: Path, task_id: str) -> bool:
    return task_id in locked_ids(root)


def holder(root: Path, task_id: str) -> dict[str, Any] | None:
    """Return the held lock record, including for a lock held by this process.

    The record gains `you`: true when its actor is this session's `CHITTY_ACTOR`,
    so a worker does not mistake its own parent's lock for a rival's.
    """
    record = _record(root, task_id)
    if record is None:
        return None
    return {**record, "you": _is_you(record)}


def _is_you(record: dict[str, Any]) -> bool:
    # Read the variable directly: `actor()` raises when no identity is set, and
    # a record without an actor (a bare pid) is never this session's.
    session = os.environ.get("CHITTY_ACTOR")
    return bool(session) and record.get("actor") == session


def _record(root: Path, task_id: str) -> dict[str, Any] | None:
    if not is_locked(root, task_id):
        return None
    directory = _directory(root)
    assert directory is not None
    path = directory / f"{task_id}{LOCK_SUFFIX}"
    try:
        content = path.read_text().strip()
    except FileNotFoundError:
        return None
    if not content:
        return {"pid": "unknown"}
    try:
        parsed: object = json.loads(content)
    except json.JSONDecodeError:
        return {"pid": content}
    if isinstance(parsed, dict):
        return cast(dict[str, Any], parsed)
    return {"pid": content}


def file_is_locked(path: Path) -> bool:
    """Probe whether a lock file is held by another descriptor."""
    return _held(path)


def _held(path: Path) -> bool:
    try:
        descriptor = os.open(path, os.O_RDONLY)
    except FileNotFoundError:
        return False
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return True
    finally:
        # Closing also releases the probe's own lock when it got one.
        os.close(descriptor)
    return False
