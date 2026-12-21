"""Draft and publish a pull request for the recorded target branch."""

import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from chitty import commands, git, ids
from chitty.config import load_repo_config
from chitty.errors import ChittyError
from chitty.model import SUMMARY, parse
from chitty.mr_copy import stripped_copy
from chitty.store import _ticket_path_id  # pyright: ignore[reportPrivateUsage]


@dataclass(frozen=True)
class Ticket:
    id: str
    status: str
    title: str
    summary: str | None


def select_tickets(target: dict[str, Ticket], main: dict[str, Ticket]) -> list[Ticket]:
    return [
        ticket
        for key, ticket in target.items()
        if ticket.status == "done" and (key not in main or main[key].status != "done")
    ]


def draft(branch: str, tickets: list[Ticket]) -> tuple[str, str]:
    title = tickets[0].title if len(tickets) == 1 else branch
    entries: list[str] = []
    for ticket in sorted(tickets, key=lambda item: item.id):
        entry = f"## {ticket.id}: {ticket.title}"
        if ticket.summary:
            entry += f"\n\n{ticket.summary}"
        entries.append(entry)
    return title, "\n\n".join(entries)


def github_repository(url: str) -> str:
    if "://" in url:
        parsed = urlsplit(url)
        host, path = parsed.hostname, parsed.path.lstrip("/")
    else:
        match = re.fullmatch(r"(?:[^@/]+@)?([^:/]+):(.+)", url)
        if not match:
            raise ChittyError(f"unsupported remote URL: {url}")
        host, path = match.groups()
    if host != "github.com":
        raise ChittyError(f"unsupported remote host: {host}")
    path = path.removesuffix(".git").strip("/")
    if len(path.split("/")) != 2 or any(not part for part in path.split("/")):
        raise ChittyError(f"invalid GitHub repository URL: {url}")
    return f"github.com/{path}"


def tickets_at(root: Path, branch: str) -> dict[str, Ticket]:
    ref = f"refs/heads/{branch}"
    if git.ref_commit(root, ref) is None:
        raise ChittyError(f"branch {branch!r} is missing")
    entries = git.tree_entries(root, ref, (Path("chitty"),))
    contents = git.read_blobs(root, [(oid, path) for path, oid in entries])
    tickets: dict[str, Ticket] = {}
    for path, oid in entries:
        try:
            task_id = _ticket_path_id(path)
        except ids.IdError:
            continue
        if task_id is None:
            continue
        task = parse(contents[(oid, path)][1])
        key = str(task_id)
        if key in tickets:
            raise ChittyError(f"duplicate ticket {key} on {branch}")
        tickets[key] = Ticket(
            key, task.frontmatter.status, task.frontmatter.title, task.section(SUMMARY)
        )
    return tickets


def gh(root: Path, *args: str) -> str:
    result = subprocess.run(["gh", *args], cwd=root, capture_output=True, text=True, check=False)
    if result.returncode:
        raise ChittyError(result.stderr.strip() or "gh failed")
    return result.stdout.strip()


def publish(root: Path, main: str) -> str:
    target = git.local_target(root)
    if not target:
        raise ChittyError("no target recorded; run `chitty target BRANCH`")
    selected = select_tickets(tickets_at(root, target), tickets_at(root, main))
    if not selected:
        raise ChittyError("no completed tickets qualify for a merge request")
    result = subprocess.run(
        ["git", "config", "--get", f"branch.{target}.remote"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode not in (0, 1):
        raise ChittyError(result.stderr.strip())
    remote = result.stdout.strip() if result.returncode == 0 else "origin"
    url = commands.run_git(root, "config", "--get", f"remote.{remote}.url").strip()
    repo = github_repository(url)
    title, body = draft(target, selected)
    source = f"refs/heads/{target}"
    if not load_repo_config(root).push_tickets:
        try:
            commands.run_git(root, "fetch", remote, f"refs/heads/{main}")
        except ChittyError as error:
            raise ChittyError(f"failed to fetch remote main_branch {main!r}: {error}") from error
        base = commands.run_git(root, "rev-parse", "FETCH_HEAD").strip()
        tip = commands.run_git(root, "rev-parse", source).strip()
        source = stripped_copy(root, tip, base)
    commands.run_git(root, "push", remote, f"{source}:refs/heads/{target}")
    pulls = json.loads(
        gh(
            root,
            "pr",
            "list",
            "--repo",
            repo,
            "--head",
            target,
            "--base",
            main,
            "--state",
            "open",
            "--json",
            "number,url",
        )
    )
    if len(pulls) > 1:
        raise ChittyError("multiple open pull requests match the target and base")
    if pulls:
        gh(
            root,
            "pr",
            "edit",
            str(pulls[0]["number"]),
            "--repo",
            repo,
            "--title",
            title,
            "--body",
            body,
        )
        return str(pulls[0]["url"])
    return gh(
        root,
        "pr",
        "create",
        "--repo",
        repo,
        "--head",
        target,
        "--base",
        main,
        "--title",
        title,
        "--body",
        body,
    )
