"""Record request snapshots from committed ticket files."""

import subprocess
from collections.abc import Iterable
from pathlib import Path, PurePosixPath

from chitty import ids
from chitty.model import parse
from chitty.shared_state import record_request_ticket


def record_changed_tickets(root: Path, paths: Iterable[PurePosixPath]) -> None:
    for path in paths:
        if len(path.parts) < 3 or path.parts[0] != "chitty" or path.suffix != ".md":
            continue
        try:
            ident, _ = ids.parse_filename(path.name)
        except ids.IdError:
            continue
        if not (root / path).is_file():
            continue
        result = subprocess.run(
            ["git", "show", f"HEAD:{path}"], cwd=root, capture_output=True, check=True
        )
        text = result.stdout.decode()
        if "request:" not in text:
            continue
        task = parse(text)
        for label in task.frontmatter.labels:
            if label.startswith("request:"):
                record_request_ticket(
                    label.removeprefix("request:"),
                    str(ident),
                    task.frontmatter.status,
                    task.section("Summary"),
                )
