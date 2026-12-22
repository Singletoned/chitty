"""stdio MCP server. Tools mirror the CLI one-to-one (same names, same argument
names) and return what the CLI prints with --json. Needs the `mcp` extra."""

import functools
import time
from collections.abc import Callable
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import CallToolResult, InputRequiredResult
from pydantic import Field

from chitty import locks
from chitty.actor import actor
from chitty.call_log import call_project, record_call
from chitty.check import check as check_repo
from chitty.check import check_paths
from chitty.check import fix as fix_repo
from chitty.config import configured_workflow, find_root, search_root
from chitty.errors import ChittyError
from chitty.inbox import dismiss as dismiss_suggestions
from chitty.inbox import list_waiting, suggestion_id, suggestion_warning
from chitty.inbox import pull as pull_suggestions
from chitty.inbox import suggest as send_suggestion
from chitty.inbox import withdraw as withdraw_suggestion
from chitty.model import DEFAULT_LIST_STATUSES, STATUSES, parse_label, parse_owner
from chitty.store import (
    Change,
    Edit,
    Repo,
    dependency_reason,
    list_tasks,
    next_action,
    renumbered_dict,
    repository_guide,
    require_writable,
    resolve_add_target,
    skip_reason,
)

Status = Literal[
    "backlog",
    "to-plan",
    "planning",
    "cold-read",
    "to-approve",
    "todo",
    "doing",
    "blocked",
    "error",
    "review",
    "done",
    "dropped",
]
Priority = str
Difficulty = Literal["low", "medium", "high"]

# Tools declared by `_tool`, registered on each server by `create_server`.
_TOOLS: list[tuple[str, str, Callable[..., Any]]] = []


def _tool[F: Callable[..., Any]](name: str, description: str) -> Callable[[F], F]:
    """Declare a tool whose ChittyErrors reach the client as tool errors."""

    def decorator(func: F) -> F:
        _TOOLS.append((name, description, func))
        return func

    return decorator


def _as_tool(name: str, func: Callable[..., Any]) -> Callable[..., Any]:
    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            require_writable(name)
            return func(*args, **kwargs)
        except ChittyError as error:
            raise ToolError(str(error)) from error

    return wrapper


class LoggedMCPServer(MCPServer[Any]):
    async def call_tool(
        self, name: str, arguments: dict[str, Any], context: Context[Any, Any] | None = None
    ) -> CallToolResult | InputRequiredResult:
        started = datetime.now(UTC)
        project = call_project()
        clock = time.monotonic()
        tools = await self.list_tools()
        tool = next((item for item in tools if item.name == name), None)
        properties: dict[str, Any] = tool.input_schema.get("properties", {}) if tool else {}
        options = arguments.keys() & properties.keys()
        error = None
        try:
            return await super().call_tool(name, arguments, context)
        except Exception as exc:
            original = exc
            while isinstance(original, ToolError) and original.__cause__ is not None:
                original = original.__cause__
            error = type(exc if isinstance(original, ToolError) else original).__name__
            raise
        finally:
            record_call(
                project=project,
                front_end="mcp",
                command=name if tool else None,
                options=options,
                exit_code=None,
                error=error,
                started=started,
                seconds=time.monotonic() - clock,
            )


def create_server(start_dir: Path) -> MCPServer:
    """Build the server; its instructions and guide follow the repository at `start_dir`."""
    text = repository_guide(start_dir)
    server = LoggedMCPServer(name="chitty", instructions=text)

    @server.resource("chitty://guide", name="guide", mime_type="text/markdown")
    def guide_resource() -> str:
        return text

    tickets = configured_workflow(start_dir) == "tickets"
    for name, description, func in _TOOLS:
        if tickets and name == "next":
            continue
        server.tool(name=name, description=description)(_as_tool(name, func))
    return server


def _repo() -> Repo:
    return Repo.open(find_root(Path.cwd()))


def _change_result(change: Change) -> dict[str, Any]:
    result = change.task.as_dict()
    if change.warnings:
        result["warnings"] = list(change.warnings)
    return result


@_tool("whoami", "Return the stable name Chitty uses for this actor.")
def whoami() -> str:
    return actor()


@_tool("inbox", "List suggestions, pull them, or dismiss selected ids with a reason.")
def inbox(
    pull: bool = False,
    project: str | None = None,
    ids: list[str] | None = None,
    dismiss: str | None = None,
) -> list[dict[str, object]] | list[str] | dict[str, object]:
    if ids is not None and not pull and dismiss is None:
        raise ChittyError("ids requires pull=true or dismiss")
    if dismiss is not None:
        if not ids or pull:
            raise ChittyError("dismiss requires ids and cannot be combined with pull")
        return dismiss_suggestions(_repo(), ids, dismiss, observations=False, project=project)
    if pull:
        result = pull_suggestions(_repo(), ids or (), project=project)
        return {"task_ids": result.task_ids, "skipped": result.skipped}
    return list_waiting(project if project is not None else _repo())


@_tool(
    "suggest",
    "Send a suggestion to a project's machine-local inbox. "
    "Summarise the need, why, and evidence (error, command, what it blocks); "
    "leave planning, criteria and design to the receiver.",
)
def suggest(
    project: str,
    title: str | None = None,
    description: str | None = None,
    task: str | None = None,
    create: bool = False,
    observation: bool = False,
    withdraw: str | None = None,
) -> str:
    if withdraw is not None:
        if any(value is not None for value in (title, description, task)) or create or observation:
            raise ChittyError("withdraw cannot be combined with suggestion options or title")
        path = withdraw_suggestion(project, withdraw)
        return f"withdrew {suggestion_id(path)} {path}"
    if title is None:
        raise ChittyError("missing title")
    path = send_suggestion(
        project, title, description, create, Path.cwd(), task, observation=observation
    )
    result = f"{suggestion_id(path)}  {path}"
    warning = suggestion_warning(project, path, observation)
    return f"{result}\n{warning}" if warning else result


@_tool("add", "Create a task: defaults to to-plan with runner, todo with tickets.")
def add(
    title: str,
    description: str | None = None,
    status: Status | None = None,
    ac: list[str] | None = None,
    label: list[str] | None = None,
    priority: Priority | None = None,
    due: str | None = None,
    difficulty: Difficulty | None = None,
    owner: str | None = None,
    depends_on: list[str] | None = None,
    note: list[str] | None = None,
) -> dict[str, Any]:
    root = search_root(Path.cwd())
    target = resolve_add_target(Repo.open(root) if root else None)
    fields = {
        "status": status,
        "labels": list(dict.fromkeys(label or [])),
        "priority": priority,
        "due": due,
        "difficulty": difficulty,
        "owner": parse_owner(owner) if owner is not None else None,
        "depends_on": depends_on or [],
    }
    change = target.repo.add(
        target.context, title, description, ac or [], fields, date.today(), note or []
    )
    return _change_result(change)


@_tool(
    "list",
    "List tasks in every context. `status` is repeatable; it defaults to "
    "to-plan, planning, cold-read, to-approve, todo, doing, blocked, error, and review. "
    "`label`: all of; `search`: title and body, including archived tasks. "
    "`all` includes every status; archives require a search.",
)
def list_(
    status: list[Status] | None = None,
    label: list[str] | None = None,
    owner: str | None = None,
    search: str | None = None,
    due_before: str | None = None,
    all: bool = False,
) -> list[dict[str, Any]]:
    owner = parse_owner(owner) if owner is not None else None
    label = list(dict.fromkeys(map(parse_label, label or [])))
    if due_before is not None:
        try:
            parsed_due = date.fromisoformat(due_before)
            if parsed_due.isoformat() != due_before:
                raise ValueError
        except ValueError:
            raise ChittyError(f"invalid due_before {due_before!r}: expected YYYY-MM-DD") from None
    else:
        parsed_due = None
    repo = _repo()
    contexts = repo.discovered_contexts()
    statuses = list(STATUSES) if all else status or DEFAULT_LIST_STATUSES
    scope = "all" if search is not None else "active"
    tasks = [task for selected in contexts for task in repo.tasks(selected, scope)]
    found = list_tasks(
        tasks, statuses, label or [], owner, search, parsed_due, repo.config.priority_names
    )
    return [{**task.as_dict(), "skipped": skip_reason(repo, task)} for task in found]


@_tool("next", "Return the next ticket to work or review.")
def next_(owner: str | None = None, label: list[str] | None = None) -> dict[str, str]:
    return next_action(
        _repo(), owner=parse_owner(owner) if owner is not None else None, labels=label or ()
    ).as_dict()


@_tool("show", "Show a task. Work on one task per session: start here.")
def show(id: str) -> dict[str, Any]:
    repo = _repo()
    stored = repo.find_for_show(repo.resolve(id))
    conflict = repo.source_conflict(stored.id) if stored.conflict else None
    details = (
        {}
        if conflict is None
        else {
            "conflict_hint": conflict[0].hint,
            "conflict_changes": [{"ref": ref, "diff": diff} for ref, diff in conflict[1]],
        }
    )
    return {
        **stored.as_dict(),
        **details,
        "running": locks.holder(repo.root, str(stored.id)),
        "dependency_marker": dependency_reason(repo, stored),
        "changed_on": [
            {"branch": change.branch, "status": change.status}
            for change in repo.branch_changes(stored.id)
            if change.branch != stored.branch
        ],
    }


@_tool(
    "edit",
    "Change a task. Write `plan` and set status doing before coding; tick criteria with "
    "`check` (numbers from show) as you meet them; record surprises with `note`. "
    "Criterion numbers refer to the list before this edit. "
    "'' unsets priority/due/difficulty/owner/plan.",
)
def edit(
    id: str,
    title: str | None = None,
    status: Status | None = None,
    add_label: list[str] | None = None,
    rm_label: list[str] | None = None,
    priority: Priority | None = None,
    due: str | None = None,
    difficulty: Difficulty | Literal[""] | None = None,
    owner: str | None = None,
    depends_on: list[str] | None = None,
    rm_depends_on: list[str] | None = None,
    description: str | None = None,
    replace_in_description: list[tuple[str, str]] | None = None,
    ac: list[str] | None = None,
    rm_ac: list[int] | None = None,
    set_ac: list[tuple[int, str]] | None = None,
    check: list[int] | None = None,
    uncheck: list[int] | None = None,
    question: list[str] | None = None,
    answer: list[tuple[int, str]] | None = None,
    plan: str | None = None,
    note: str | None = None,
    rm_note: list[str] | None = None,
    set_notes: str | None = None,
    summary: str | None = None,
    override_review_independence: bool = False,
) -> dict[str, Any]:
    repo = _repo()
    changes = Edit(
        title=title,
        status=status,
        add_labels=add_label or (),
        rm_labels=rm_label or (),
        priority=priority,
        due=due,
        difficulty=difficulty,
        owner=parse_owner(owner) if owner is not None else None,
        depends_on=depends_on or (),
        rm_depends_on=rm_depends_on or (),
        description=description,
        replace_in_description=tuple(replace_in_description or ()),
        add_criteria=ac or (),
        rm_criteria=rm_ac or (),
        set_criteria=set_ac or (),
        check=check or (),
        uncheck=uncheck or (),
        add_questions=question or (),
        answers=answer or (),
        plan=plan,
        note=note,
        rm_notes=rm_note or (),
        set_notes=set_notes,
        summary=summary,
        override_review_independence=override_review_independence,
    )
    resolved = repo.resolve(id)
    warning = repo.run_warning(resolved)
    result = _change_result(repo.edit_current(resolved, changes))
    if warning:
        result.setdefault("warnings", []).append(warning)
    return result


@_tool("note", "Append text as a paragraph to a task's Notes section.")
def note(id: str, text: str) -> dict[str, Any]:
    repo = _repo()
    resolved = repo.resolve(id)
    warning = repo.run_warning(resolved)
    result = _change_result(repo.edit_current(resolved, Edit(note=text)))
    if warning:
        result.setdefault("warnings", []).append(warning)
    return result


@_tool(
    "renumber",
    "Give one of several task files sharing an ID the next number; lists tickets to check.",
)
def renumber(path: Annotated[str, Field(description="Ticket ID or path")]) -> dict[str, Any]:
    repo = _repo()
    change, references, _ = repo.renumber(repo.renumber_target(path))
    return renumbered_dict(change, references)


@_tool("archive", "Archive one task, or every non-archived done task when `id` is omitted.")
def archive(id: str | None = None) -> dict[str, Any] | list[dict[str, Any]]:
    repo = _repo()
    if id is not None:
        return _change_result(repo.archive_current(repo.resolve(id)))
    return [change.task.as_dict() for change in repo.archive_done()]


@_tool("check", "Validate task files in every context, or only the IDs or paths in `paths`.")
def check(paths: list[str] | None = None) -> list[dict[str, str]]:
    repo = _repo()
    contexts = repo.discovered_contexts()
    problems = check_repo(repo, contexts, check_paths(repo, paths or []))
    return [
        {"path": str(problem.path), "message": problem.message, "severity": problem.severity}
        for problem in problems
    ]


@_tool("fix", "Repair safe task-file problems; reports unresolved problems.")
def fix(paths: list[str] | None = None) -> dict[str, list[dict[str, str]]]:
    repo = _repo()
    contexts = repo.discovered_contexts()
    fixed, problems = fix_repo(repo, contexts, [Path(path) for path in paths or []])
    return {
        "fixed": [{"path": str(problem.path), "message": problem.message} for problem in fixed],
        "problems": [
            {
                "path": str(problem.path),
                "message": problem.message,
                "severity": problem.severity,
            }
            for problem in problems
        ],
    }


@_tool("path", "The task's file path.")
def path(id: str) -> dict[str, Any]:
    repo = _repo()
    stored = repo.find_for_path(repo.resolve(id))
    return {"id": str(stored.id), "path": str(stored.path)}


def run() -> None:
    create_server(Path.cwd()).run("stdio")
