"""Machine-local suggestion inboxes."""

from __future__ import annotations

import math
import os
import re
import shlex
import tempfile
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, cast
from uuid import uuid4

import yaml

from chitty import git, ids, shared_state
from chitty.check import code_span_problems, markdown_error
from chitty.config import (
    check_project_owner,
    config_source,
    dismissed_path,
    inbox_path,
    load_repo_config,
    read_inbox_owner,
    register_project,
    registered_projects,
)
from chitty.errors import ChittyError
from chitty.markdown import escape_literal_asterisks
from chitty.model import new_task, render_scalar
from chitty.store import (
    BACKLOG_DESCRIPTION,
    Change,
    Edit,
    Repo,
    _default_project,  # pyright: ignore[reportPrivateUsage]
    require_writable,
)

STOP_WORDS = frozenset(
    [
        "the",
        "and",
        "for",
        "with",
        "from",
        "into",
        "that",
        "this",
        "not",
        "are",
        "was",
        "when",
        "its",
        "but",
        "all",
        "any",
        "each",
        "can",
        "does",
        "should",
        "add",
        "make",
        "use",
    ]
)
MAX_SIMILAR = 3


def significant_words(text: str) -> frozenset[str]:
    return frozenset(
        word
        for word in re.findall(r"[^\W_]+", text.lower())
        if len(word) >= 3 and word not in STOP_WORDS
    )


def similar_tickets(text: str, candidates: Sequence[tuple[str, str]]) -> list[str]:
    query = significant_words(text)
    documents = [(ident, significant_words(candidate)) for ident, candidate in candidates]
    weights = {
        word: math.log(1 + len(documents) / count)
        for word in query
        if (count := sum(word in words for _, words in documents))
    }
    scored = [
        (ident, sum(weights[word] for word in sorted(query & words))) for ident, words in documents
    ]
    return [ident for ident, score in sorted(scored, key=lambda item: -item[1]) if score > 0][
        :MAX_SIMILAR
    ]


def similar_for_repo(repo: Repo, text: str, exclude: Sequence[str]) -> list[dict[str, str]]:
    tasks = [task for task in repo.all_tasks() if str(task.id) not in exclude]
    candidates = [
        (str(task.id), f"{task.task.frontmatter.title}\n{task.task.section('Description') or ''}")
        for task in tasks
    ]
    by_id = {str(task.id): task for task in tasks}
    return [
        {
            "id": ident,
            "status": by_id[ident].task.frontmatter.status,
            "title": by_id[ident].task.frontmatter.title,
        }
        for ident in similar_tickets(text, candidates)
    ]


def near_miss_projects(name: str, registrations: dict[str, bool]) -> list[str]:
    """Find names containing the query as a consecutive run of name parts."""
    query = re.split(r"[-_]", name.casefold())
    matches: list[str] = []
    for candidate, live in registrations.items():
        parts = re.split(r"[-_]", candidate.casefold())
        if (
            live
            and candidate != name
            and any(parts[i : i + len(query)] == query for i in range(len(parts)))
        ):
            matches.append(candidate)
    return sorted(matches)


def _has_owner(project: str) -> bool:
    owner = inbox_path(project) / "repo"
    value = read_inbox_owner(owner) if owner.is_file() else ""
    return bool(value) and Path(value).is_dir()


def _near_misses(project: str) -> list[str]:
    return near_miss_projects(project, {name: _has_owner(name) for name in registered_projects()})


def suggestion_warning(project: str, path: Path, observation: bool) -> str:
    if observation or _is_project_path(project) or _has_owner(project):
        return ""
    matches = _near_misses(project)
    if not matches:
        return ""
    return (
        f"warning: did you mean {', '.join(matches)}? "
        f"Withdraw with: chitty suggest {shlex.quote(project)} --withdraw {suggestion_id(path)}"
    )


def suggest(
    project: str,
    title: str,
    description: str | None,
    create: bool,
    cwd: Path,
    task: str | None = None,
    *,
    observation: bool = False,
) -> Path:
    """Atomically write a suggestion to a registered project's inbox."""
    if "\n" in title or "\r" in title:
        raise ChittyError("suggestion title must be one line")
    # Avoid ambiguous delimiter-like titles in the human-readable suggestion file.
    if title.endswith("---"):
        raise ChittyError("suggestion title cannot end in '---'")
    title_only = not (description or "").strip()
    normalized = (title if title_only else description or "").strip()
    normalized = escape_literal_asterisks(
        "\n".join(line.rstrip() for line in normalized.split("\n"))
    )
    if problems := code_span_problems(normalized):
        if title_only:
            raise ChittyError(
                f"title cannot be stored as a description: {'; '.join(problems)}; "
                "provide a description"
            )
        raise ChittyError(markdown_error("Description", problems))
    # Validate against the same model pull uses before persisting an unimportable suggestion.
    try:
        candidate = new_task(title, date.today(), normalized, (), {})
        if candidate.section("Description") != normalized:
            raise ChittyError("suggestion Description does not round-trip through task storage")
    except ChittyError as error:
        if title_only:
            raise ChittyError(
                "title cannot be stored as a description; provide a description"
            ) from error
        raise
    if candidate.frontmatter.title != title:
        raise ChittyError("suggestion title does not round-trip through task storage")
    if _is_project_path(project):
        target = Path(project).expanduser()
        if not target.is_dir():
            raise ChittyError(f"{target} is not a directory")
        if config_source(target) is None:
            if not create:
                raise ChittyError(f"no Chitty configuration in {target}; use --create")
            project = _default_project(target.resolve().name)
        else:
            config = load_repo_config(target)
            if not config.project:
                raise ChittyError(f"{target} has no project name")
            project = config.project
        register_project(project, target)
    elif not inbox_path(project).is_dir():
        if not create:
            known = ", ".join(registered_projects()) or "none"
            matches = _near_misses(project)
            hint = f" did you mean {', '.join(matches)}?" if matches else ""
            raise ChittyError(
                f"unknown project {project!r};{hint} known projects: {known}; use --create"
            )
        register_project(project, None)
    directory = inbox_path(project)
    origin = _origin(cwd)
    frontmatter: dict[str, str] = {
        "title": title,
        "created": date.today().isoformat(),
        "origin": origin,
    }
    if task:
        frontmatter["task"] = task
    text = "---\n" + "".join(
        f"{key}: {render_scalar(value)}\n" for key, value in frontmatter.items()
    )
    text += "---\n\n"
    text += f"## Description\n\n{normalized}\n"
    fd, temporary = tempfile.mkstemp(prefix=".suggest-", dir=directory, text=True)
    with os.fdopen(fd, "w") as output:
        output.write(text)
    kind = "observation" if observation else "suggestion"
    path = directory / f"{kind}-{uuid4().hex}.md"
    Path(temporary).replace(path)
    return path


def suggestion_id(path: Path) -> str:
    return path.stem.removeprefix("suggestion-")


def parse_suggestion_id(value: str, kind: str) -> str:
    parsed = value.removeprefix(f"{kind}-").removesuffix(".md")
    if not re.fullmatch(r"[0-9a-f]{32}", parsed):
        raise ChittyError(f"invalid {kind} ID {value!r}")
    return parsed


def resolve_project(project: str) -> str:
    """Resolve a registered name or repository path without registering it."""
    if _is_project_path(project):
        target = Path(project).expanduser()
        config = load_repo_config(target)
        if not config.project:
            raise ChittyError(f"{target} has no project name")
        project = config.project
        check_project_owner(project, target)
    elif not inbox_path(project).is_dir():
        recorded = {slug for slugs in shared_state.project_prefixes().values() for slug in slugs}
        if project not in recorded:
            known = ", ".join(registered_projects()) or "none"
            raise ChittyError(f"unknown project {project!r}; known projects: {known}")
    return project


def withdraw(project: str, raw_id: str) -> Path:
    project = resolve_project(project)
    parsed = parse_suggestion_id(raw_id, "suggestion")
    path = inbox_path(project) / f"suggestion-{parsed}.md"
    try:
        path.unlink()
    except FileNotFoundError as error:
        raise ChittyError(f"no waiting suggestion {parsed!r} in project {project!r}") from error
    return path


def _is_project_path(project: str) -> bool:
    return "/" in project or project == "." or project.startswith(("~", "."))


def _project(repo: Repo) -> str:
    """Return the registered name required for inbox operations."""
    if not repo.config.project:
        raise ChittyError("this repository has no project name")
    return repo.config.project


def _has_project_checkout(project: str) -> bool:
    owner = inbox_path(project) / "repo"
    if not owner.is_file():
        return False
    root = read_inbox_owner(owner)
    if not root or not Path(root).is_dir() or config_source(Path(root)) is None:
        return False
    return load_repo_config(Path(root)).project == project


def insist(repo: Repo, project: str, title: str, description: str | None) -> str:
    sender = _project(repo)
    if description is None:
        raise ChittyError("description is required unless status is backlog")
    new_task(title, date.today(), description, (), {})
    projects = {slug for slugs in shared_state.project_prefixes().values() for slug in slugs}
    is_path = _is_project_path(project)
    if is_path:
        project = resolve_project(project)
    if project == sender:
        branch = git.current_branch(repo.root)
        prefixes = set(repo.ticket_folder.prefixes)
        if branch is None or not ids.ticket_branch_id(prefixes, branch):
            raise ChittyError("cannot send a request to the current project; use chitty add")
    if (
        project != sender
        and not is_path
        and project not in projects
        and not _has_project_checkout(project)
    ):
        if inbox_path(project).is_dir():
            raise ChittyError(f"project {project!r} cannot receive requests; use chitty suggest")
        projects.update(name for name in registered_projects() if _has_project_checkout(name))
        raise ChittyError(
            f"unknown project {project!r}; known projects: {', '.join(sorted(projects)) or 'none'}"
        )
    return shared_state.send_request(project, sender, title, description)


@dataclass
class PullResult:
    task_ids: list[str]
    skipped: dict[str, str]


def _adoption_project(project: str, ids: Sequence[str]) -> str:
    if _is_project_path(project):
        raise ChittyError("adoption requires a registered project name, not a path")
    owner = inbox_path(project) / "repo"
    if not owner.is_file():
        raise ChittyError(f"unknown project {project!r}")
    root = read_inbox_owner(owner)
    if root:
        raise ChittyError(f"project {project!r} is registered to {root}")
    if any(ident.startswith("REQ-") for ident in ids):
        raise ChittyError("requests cannot be adopted from a project inbox")
    return project


def _remove_empty_adopted(project: str) -> None:
    directory = inbox_path(project)
    if set(directory.iterdir()) == {directory / "repo"}:
        (directory / "repo").unlink()
        directory.rmdir()


def pull(repo: Repo, ids: Sequence[str], *, project: str | None = None) -> PullResult:
    """Turn claimed suggestions into backlog tasks in one repository."""
    require_writable("inbox --pull")
    if (
        repo.config.autocommit
        and not git.is_linked_worktree(repo.root)
        and git.current_branch(repo.root) == repo.main_branch()
    ):
        raise ChittyError(
            f"inbox --pull would commit on `{repo.main_branch()}` in the main checkout; "
            "run `chitty worktree plan inbox`, pull there, then `chitty land`"
        )
    if project is not None and project == repo.config.project:
        project = None
    adopting = project is not None
    if project is None:
        project = _project(repo)
        register_project(project, repo.root)
    else:
        project = _adoption_project(project, ids)
    cleanup_completed(project)
    task_ids: list[str] = []
    skipped: dict[str, str] = {}
    changes: list[Change] = []
    created_paths: list[Path] = []
    configured = repo.config
    claimed: list[tuple[Path, dict[str, object]]] = []
    request_claims: list[shared_state.Request] = []
    finalized = False
    with repo.write_lock(), shared_state.request_lock():
        try:
            requests = [] if adopting else shared_state.waiting_requests(project)
            request_ids = [ident for ident in ids if ident.startswith("REQ-")]
            suggestion_ids = [ident for ident in ids if not ident.startswith("REQ-")]
            if ids:
                by_id = {item["id"]: item for item in requests}
                for ident in request_ids:
                    if ident not in by_id:
                        raise ChittyError(f"no waiting request {ident!r} in project {project!r}")
                requests = [by_id[ident] for ident in dict.fromkeys(request_ids)]
            request_claims = shared_state.claim_requests(project, [item["id"] for item in requests])
            claimed = (
                claim_selected(project, suggestion_ids, "suggestion")
                if suggestion_ids
                else ([] if ids else claim(project))
            )
            repo.config = configured.model_copy(update={"autocommit": False})
            request_tickets: list[tuple[str, str]] = []
            for item in request_claims:
                created = repo.add(
                    item["title"],
                    item["description"],
                    [],
                    {"status": "to-plan", "labels": [f"request:{item['id']}"]},
                    date.today(),
                    notes=[f"Requested by {item['sender']} as {item['id']}."],
                )
                created_paths.extend(created.paths)
                changes.append(created)
                task_ids.append(str(created.task.id))
                request_tickets.append((item["id"], str(created.task.id)))
            valid_claims: list[tuple[Path, dict[str, object]]] = []
            for path, item in claimed:
                if problems := code_span_problems(str(item["description"])):
                    skipped[str(item["id"])] = markdown_error("Description", problems)
                    release([path])
                    continue
                valid_claims.append((path, item))
                created = repo.add(
                    str(item["title"]),
                    str(item["description"]) or None,
                    [],
                    {"status": "backlog"},
                    date.today(),
                )
                created_paths.extend(created.paths)
                origin = item.get("origin", "unknown")
                changes.append(
                    repo.edit(created.task.id, Edit(note=f"Suggestion origin: {origin}"))
                )
                task_ids.append(str(created.task.id))
            if changes:
                paths = tuple(path for change in changes for path in change.paths)
                tasks = tuple(task for change in changes for task in change.tasks)
                repo.config = configured
                repo.finalize(Change(changes[-1].task, paths, tasks), "pull")
            finalized = True
            for ident, ticket in request_tickets:
                try:
                    shared_state.mark_request_pulled(ident, ticket)
                except Exception as error:
                    raise ChittyError(
                        f"could not mark request {ident} pulled after "
                        f"creating ticket {ticket}: {error}"
                    ) from error
            for path, _ in valid_claims:
                path.replace(path.with_suffix(".done"))
            cleanup_completed(project)
            if adopting:
                _remove_empty_adopted(project)
            return PullResult(task_ids, skipped)
        except BaseException:
            if not finalized:
                for path in created_paths:
                    path.unlink(missing_ok=True)
                release(path for path, _ in claimed)
                shared_state.release_requests([item["id"] for item in request_claims])
            raise
        finally:
            repo.config = configured


def dismiss(
    repo: Repo, ids: Sequence[str], reason: str, *, observations: bool, project: str | None = None
) -> list[str]:
    """Record and remove selected inbox items without creating tickets."""
    require_writable("inbox --dismiss")
    reason = reason.strip()
    if any(ident.startswith("REQ-") for ident in ids):
        raise ChittyError(
            "requests cannot be dismissed; pull it and drop the ticket with a summary"
        )
    if not ids:
        raise ChittyError("dismiss requires at least one suggestion ID")
    if not reason or "\n" in reason:
        raise ChittyError("dismissal reason must be a non-empty single line")
    if project is not None and project == repo.config.project:
        project = None
    adopting = project is not None
    if project is None:
        project = _project(repo)
        check_project_owner(project, repo.root)
    else:
        project = _adoption_project(project, ids)
    kind = "observation" if observations else "suggestion"
    claimed = claim_selected(project, ids, kind)
    written: list[Path] = []
    try:
        directory = dismissed_path(project)
        directory.mkdir(parents=True, exist_ok=True)
        for path, _ in claimed:
            record = directory / path.with_suffix(".md").name
            text = path.read_text()
            fields = (
                f"reason: {render_scalar(reason)}\n"
                f"dismissed: {render_scalar(date.today().isoformat())}\n"
            )
            opening, closing = text.split("\n---\n", 1)
            with record.open("x") as output:
                written.append(record)
                output.write(f"{opening}\n{fields}---\n{closing}")
    except BaseException:
        for record in written:
            record.unlink(missing_ok=True)
        release(path for path, _ in claimed)
        raise
    for path, _ in claimed:
        path.unlink()
    if adopting:
        _remove_empty_adopted(project)
    return [str(item["id"]) for _, item in claimed]


def cleanup_completed(project: str) -> None:
    """Remove source suggestions after their imported tasks are finalized."""
    for path in inbox_path(project).glob("suggestion-*.done"):
        path.unlink()


def waiting(project: str) -> list[Path]:
    return sorted(inbox_path(project).glob("suggestion-*.md"))


def list_waiting(target: Repo | str) -> list[dict[str, object]]:
    """Read suggestion metadata without claiming or modifying inbox files."""
    project = resolve_project(target) if isinstance(target, str) else _project(target)
    requests: list[dict[str, object]] = [
        {
            "kind": "request",
            "id": item["id"],
            "from": item["sender"],
            "title": item["title"],
            "description": item["description"],
        }
        for item in shared_state.waiting_requests(project)
    ]
    requests.extend(
        {
            "kind": "claimed",
            "id": item["id"],
            "from": item["sender"],
            "title": item["title"],
            "description": item["description"],
        }
        for item in shared_state.claimed_requests(project)
    )
    items = [_read_suggestion(path) for path in waiting(project)]
    if isinstance(target, Repo):
        for item in items:
            item["similar"] = similar_for_repo(
                target, f"{item['title']}\n{item['description']}", ()
            )
    return requests + items


def list_observations(target: Repo | str) -> list[dict[str, object]]:
    """Read observations without claiming or modifying inbox files."""
    project = resolve_project(target) if isinstance(target, str) else _project(target)
    paths = sorted(inbox_path(project).glob("observation-*.md"))
    observations = [_read_suggestion(path) for path in paths]
    for item in observations:
        if not item["description"]:
            item["description"] = BACKLOG_DESCRIPTION
    return observations


def _read_suggestion(path: Path) -> dict[str, object]:
    try:
        lines = path.read_text().splitlines(keepends=True)
        opening = next(index for index, line in enumerate(lines) if line.rstrip("\r\n") == "---")
        closing = next(
            index
            for index in range(opening + 1, len(lines))
            if lines[index].rstrip("\r\n") == "---"
        )
        frontmatter = "".join(lines[opening + 1 : closing])
        body = "".join(lines[closing + 1 :])
        data = yaml.safe_load(frontmatter)
    except (ValueError, StopIteration, yaml.YAMLError) as error:
        raise ChittyError(f"{path}: invalid suggestion frontmatter") from error
    if not isinstance(data, dict):
        raise ChittyError(f"{path}: invalid suggestion frontmatter")
    suggestion = cast(dict[str, object], cast(dict[str, Any], data))
    suggestion["id"] = suggestion_id(path)
    suggestion["created"] = str(suggestion["created"])
    suggestion["description"] = body.split("## Description\n\n", 1)[-1].strip()
    return suggestion


def claim(project: str) -> list[tuple[Path, dict[str, object]]]:
    """Atomically hide waiting suggestions from other pullers before reading."""
    return _claim_paths(waiting(project))


def claim_selected(
    project: str, ids: Sequence[str], kind: str
) -> list[tuple[Path, dict[str, object]]]:
    """Claim every requested item or release all claims on failure."""
    selected = list(dict.fromkeys(parse_suggestion_id(value, kind) for value in ids))
    paths = [inbox_path(project) / f"{kind}-{ident}.md" for ident in selected]
    claimed = _claim_paths(paths)
    claimed_ids = {path.stem.removeprefix(f"{kind}-") for path, _ in claimed}
    for ident in selected:
        if ident not in claimed_ids:
            release(path for path, _ in claimed)
            raise ChittyError(f"no waiting {kind} {ident!r} in project {project!r}")
    return claimed


def _claim_paths(paths: Iterable[Path]) -> list[tuple[Path, dict[str, object]]]:
    claimed: list[tuple[Path, dict[str, object]]] = []
    processing_paths: list[Path] = []
    try:
        for path in paths:
            processing = path.with_suffix(".processing")
            try:
                path.replace(processing)
            except FileNotFoundError:
                continue
            processing_paths.append(processing)
            claimed.append((processing, _read_suggestion(processing)))
        return claimed
    except BaseException:
        release(processing_paths)
        raise


def release(paths: Iterable[Path]) -> None:
    """Return unprocessed claims to the waiting inbox after a failed pull."""
    for path in paths:
        if path.exists():
            path.replace(path.with_suffix(".md"))


def _origin(cwd: Path) -> str:
    try:
        return str(load_repo_config(cwd).project or cwd)
    except ChittyError:
        return str(cwd)
