"""Write CHANGELOG.md from the user-facing tickets each release landed.

Each landed commit carries a `Task: <ID>` trailer. A release's entries are the
done tickets named by trailers between the previous tag and its own whose
commits changed the shipped package (`src/chitty/` or `pyproject.toml`), with
titles read from the ticket files at that tag. Tickets labelled `bug` are
listed under Fixed, the rest under Changed; `parent` and `internal` tickets are
left out.

    python -m chitty_dev.release_notes changelog [--next VERSION]
        Rewrite CHANGELOG.md from every v* tag; --next adds HEAD as VERSION.
    python -m chitty_dev.release_notes notes TAG
        Print TAG's section of CHANGELOG.md (the GitHub Release body).
"""

import argparse
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

import yaml

from chitty_dev.release_version import TAG_RE

CHANGELOG = Path("CHANGELOG.md")
HEADER = (
    "# Changelog\n\n"
    "Written by `make release` from the tickets each release landed\n"
    "(`src/chitty_dev/release_notes.py`). Do not edit by hand.\n"
)
TICKET_PATH_RE = re.compile(r"^chitty/.*/([A-Z]+-[0-9A-Z]+)--[^/]*\.md$")
SECTION_RE = re.compile(r"^## (v\S+)", re.MULTILINE)
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
SHIPPED_PREFIXES = ("src/chitty/",)
SHIPPED_FILES = frozenset({"pyproject.toml"})
EXCLUDED_LABELS = frozenset({"parent", "internal"})


@dataclass(frozen=True)
class Entry:
    ticket: str
    title: str
    fixed: bool


@dataclass(frozen=True)
class Release:
    tag: str
    date: str
    entries: tuple[Entry, ...]


TICKET_ID_RE = re.compile(r"^([A-Z]+)-(\d+)$")


def is_shipped_path(path: str) -> bool:
    return path in SHIPPED_FILES or path.startswith(SHIPPED_PREFIXES)


def ticket_sort_key(ticket: str) -> tuple[str, int, str]:
    match = TICKET_ID_RE.match(ticket)
    if match is None:
        return (ticket, 0, ticket)
    return (match.group(1), int(match.group(2)), ticket)


def render_release(release: Release) -> str:
    lines = [f"## {release.tag} ({release.date})", ""]
    groups = [
        ("Fixed", [entry for entry in release.entries if entry.fixed]),
        ("Changed", [entry for entry in release.entries if not entry.fixed]),
    ]
    if not release.entries:
        lines += ["No user-facing changes recorded; see the commit log.", ""]
    for heading, entries in groups:
        if not entries:
            continue
        lines += [f"### {heading}", ""]
        for entry in sorted(entries, key=lambda entry: ticket_sort_key(entry.ticket)):
            lines.append(f"- {entry.title} ({entry.ticket})")
        lines.append("")
    return "\n".join(lines)


def render_changelog(releases: list[Release]) -> str:
    return HEADER + "".join("\n" + render_release(release) for release in releases)


def section(changelog: str, tag: str) -> str:
    starts = [match for match in SECTION_RE.finditer(changelog)]
    for index, match in enumerate(starts):
        if match.group(1) == tag:
            end = starts[index + 1].start() if index + 1 < len(starts) else len(changelog)
            return changelog[match.start() : end].strip() + "\n"
    raise ValueError(f"{CHANGELOG} has no section for {tag}")


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], check=True, capture_output=True, text=True)
    return result.stdout


def version_tags() -> list[str]:
    tags = [tag for tag in git("tag", "--list", "v*").splitlines() if TAG_RE.fullmatch(tag)]
    return sorted(tags, key=lambda tag: tuple(int(part) for part in tag[1:].split(".")))


def trailer_ticket_paths(rev_range: str) -> dict[str, set[str]]:
    output = git("log", "--format=COMMIT %(trailers:key=Task,valueonly)", "--name-only", rev_range)
    paths: dict[str, set[str]] = {}
    current: list[str] = []
    for line in output.splitlines():
        if line.startswith("COMMIT "):
            current = [item.strip() for item in line[7:].split() if item.strip()]
        elif line.strip() and current:
            path = line.strip()
            for ticket in current:
                paths.setdefault(ticket, set()).add(path)
    return paths


def ticket_files(ref: str) -> dict[str, str]:
    files: dict[str, str] = {}
    for name in git("ls-tree", "-r", "--name-only", ref, "chitty/").splitlines():
        match = TICKET_PATH_RE.match(name)
        if match:
            files[match.group(1)] = name
    return files


def read_blobs(ref: str, paths: list[str]) -> dict[str, str]:
    """Read many files at REF with one `git cat-file --batch` process."""
    request = "".join(f"{ref}:{path}\n" for path in paths).encode()
    output = subprocess.run(
        ["git", "cat-file", "--batch"], input=request, check=True, capture_output=True
    ).stdout
    blobs: dict[str, str] = {}
    position = 0
    for path in paths:
        header_end = output.index(b"\n", position)
        header = output[position:header_end].decode()
        if header.endswith(" missing"):
            raise ValueError(f"git cat-file: {ref}:{path} is missing")
        size = int(header.rsplit(" ", 1)[1])
        blobs[path] = output[header_end + 1 : header_end + 1 + size].decode()
        position = header_end + 1 + size + 1
    return blobs


def entry(ticket: str, text: str) -> Entry | None:
    match = FRONTMATTER_RE.match(text)
    if match is None:
        raise ValueError(f"{ticket} has no frontmatter")
    frontmatter: dict[str, object] = yaml.safe_load(match.group(1))
    raw_labels = frontmatter.get("labels", [])
    if raw_labels is None:
        raw_labels = []
    if not isinstance(raw_labels, list):
        raise TypeError(f"{ticket}: labels must be a list")
    labels = [str(label) for label in cast("list[object]", raw_labels)]
    if (
        frontmatter.get("status") != "done"
        or any(label in EXCLUDED_LABELS for label in labels)
        or str(frontmatter["title"]).endswith("(parent)")
    ):
        return None
    return Entry(ticket=ticket, title=str(frontmatter["title"]), fixed="bug" in labels)


def release(tag: str, ref: str, previous: str | None, date: str) -> Release:
    rev_range = f"{previous}..{ref}" if previous else ref
    files = ticket_files(ref)
    paths_by_ticket = trailer_ticket_paths(rev_range)
    found = sorted(
        ticket
        for ticket, changed in paths_by_ticket.items()
        if ticket in files and any(is_shipped_path(path) for path in changed)
    )
    blobs = read_blobs(ref, [files[ticket] for ticket in found])
    entries = [entry(ticket, blobs[files[ticket]]) for ticket in found]
    return Release(tag, date, tuple(item for item in entries if item is not None))


def releases(next_version: str | None) -> list[Release]:
    tags = version_tags()
    points = [(tag, tag, git("log", "-1", "--format=%cs", tag).strip()) for tag in tags]
    if next_version:
        today = datetime.now(UTC).date().isoformat()
        points.append((f"v{next_version}", "HEAD", today))
    result: list[Release] = []
    previous: str | None = None
    for tag, ref, date in points:
        result.append(release(tag, ref, previous, date))
        previous = ref
    return list(reversed(result))


def main(argv: list[str]) -> None:
    parser = argparse.ArgumentParser(prog="python -m chitty_dev.release_notes")
    commands = parser.add_subparsers(dest="command", required=True)
    changelog = commands.add_parser("changelog")
    changelog.add_argument("--next")
    notes = commands.add_parser("notes")
    notes.add_argument("tag")
    args = parser.parse_args(argv)
    if args.command == "changelog":
        CHANGELOG.write_text(render_changelog(releases(args.next)))
    else:
        sys.stdout.write(section(CHANGELOG.read_text(), args.tag))


if __name__ == "__main__":
    main(sys.argv[1:])
