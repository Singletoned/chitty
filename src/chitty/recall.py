"""Pending recall marks shared by all worktrees in a clone."""

import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from chitty.config import git_common_dir
from chitty.errors import ChittyError
from chitty.markdown import escape_literal_asterisks


def mark_path(root: Path, task_id: str) -> Path:
    common = git_common_dir(root)
    if common is None:
        raise ChittyError(f"Not a Git repository: {root}")
    return common / "chitty" / "recalls" / task_id


def read_mark(root: Path, task_id: str) -> str | None:
    if git_common_dir(root) is None:
        return None
    try:
        return mark_path(root, task_id).read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def write_mark(root: Path, task_id: str, text: str, actor: str, when: datetime) -> None:
    path = mark_path(root, task_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    timestamp = when.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    content = f"### {timestamp} {actor}\n\n{escape_literal_asterisks(text)}\n"
    descriptor, name = tempfile.mkstemp(dir=path.parent, prefix=".recall-")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(content)
        try:
            os.link(name, path)
        except FileExistsError as error:
            raise ChittyError(
                f"{task_id} already has a pending recall:\n{path.read_text()}"
            ) from error
    finally:
        os.unlink(name)
