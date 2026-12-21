"""Draft and publish a pull request for the recorded target branch."""

import json
import os
import re
import shlex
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


def check_prompt(title: str, body: str, tickets: list[Ticket]) -> str:
    ids_text = ", ".join(ticket.id for ticket in tickets)
    return (
        "Check the draft description against the selected tickets; you may read them "
        "with chitty show. Fix mistakes and unclear wording, keep one entry per ticket, "
        "and add no facts. Print only the final Markdown description.\n\n"
        f"Selected tickets: {ids_text}\n\nDraft title:\n{title}\n\nDraft description:\n{body}"
    )


def check_description(root: Path, command: str | None, prompt: str) -> str:
    example = 'mr_check_command = "pi -p {prompt}"'
    if not command:
        raise ChittyError(f"mr_check_command is not configured. Add to chitty.toml:\n  {example}")
    try:
        words = shlex.split(command)
    except ValueError as exc:
        raise ChittyError(f"invalid mr_check_command: {exc}. Example: {example}") from exc
    if not any("{prompt}" in word for word in words):
        raise ChittyError(f"mr_check_command must contain {{prompt}}. Example: {example}")
    try:
        result = subprocess.run(
            [word.replace("{prompt}", prompt) for word in words],
            cwd=root,
            env={**os.environ, "CHITTY_READ_ONLY": "1"},
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            text=True,
            check=False,
        )
    except OSError as exc:
        raise ChittyError(f"mr_check_command could not run: {exc}. Example: {example}") from exc
    if result.returncode:
        raise ChittyError(
            f"mr_check_command exited with status {result.returncode}. Example: {example}"
        )
    body = result.stdout.strip()
    if not body:
        raise ChittyError(f"mr_check_command printed an empty description. Example: {example}")
    return body


def repository(url: str) -> tuple[str, str]:
    port = ""
    if "://" in url:
        parsed = urlsplit(url)
        host, path = parsed.hostname, parsed.path.removeprefix("/")
        if parsed.scheme == "https" and parsed.port is not None:
            port = f":{parsed.port}"
    else:
        match = re.fullmatch(r"(?:[^@/]+@)?([^:/]+):(.+)", url)
        if not match:
            raise ChittyError(f"unsupported remote URL: {url}")
        host, path = match.groups()
    if host != "github.com" and (not host or "gitlab" not in host):
        raise ChittyError(f"unsupported remote host: {host}")
    path = path.removesuffix(".git")
    parts = path.split("/")
    if host == "github.com":
        if len(parts) != 2 or any(not part for part in parts):
            raise ChittyError(f"invalid GitHub repository URL: {url}")
        return "gh", f"github.com/{path}"
    if len(parts) < 2 or any(not part for part in parts):
        raise ChittyError(f"invalid GitLab repository URL: {url}")
    return "glab", f"https://{host}{port}/{path}"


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


def tool_call(root: Path, tool: str, *args: str) -> str:
    result = subprocess.run([tool, *args], cwd=root, capture_output=True, text=True, check=False)
    if result.returncode:
        raise ChittyError(result.stderr.strip() or f"{tool} failed")
    return result.stdout.strip()


def gh(root: Path, *args: str) -> str:
    return tool_call(root, "gh", *args)


def publish_gitlab(root: Path, repo: str, target: str, main: str, title: str, body: str) -> str:
    pulls = json.loads(
        tool_call(
            root,
            "glab",
            "mr",
            "list",
            "--repo",
            repo,
            "--source-branch",
            target,
            "--target-branch",
            main,
            "-F",
            "json",
        )
    )
    if len(pulls) > 1:
        raise ChittyError("multiple open merge requests match the target and base")
    if pulls:
        tool_call(
            root,
            "glab",
            "mr",
            "update",
            str(pulls[0]["iid"]),
            "--repo",
            repo,
            "--title",
            title,
            "--description",
            body,
        )
        return str(pulls[0]["web_url"])
    output = tool_call(
        root,
        "glab",
        "mr",
        "create",
        "--repo",
        repo,
        "--source-branch",
        target,
        "--target-branch",
        main,
        "--title",
        title,
        "--description",
        body,
        "--yes",
    )
    return output.splitlines()[-1]


def publish(root: Path, main: str, check_command: str | None) -> str:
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
    tool, repo = repository(url)
    title, body = draft(target, selected)
    body = check_description(root, check_command, check_prompt(title, body, selected))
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
    if tool == "glab":
        return publish_gitlab(root, repo, target, main, title, body)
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
