"""Contexts on disk: find, list, read, write, move, archive."""

import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import time
import tomllib
from collections.abc import Generator, Iterable, Mapping, Sequence
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from importlib.resources import files
from pathlib import Path, PurePosixPath
from typing import Any, Literal, cast

import tomlkit
import yaml
from tomlkit.container import OutOfOrderTableProxy
from tomlkit.items import Comment, Table

from chitty import commands, formatter, git, ids, locks, recall
from chitty.actor import actor
from chitty.config import (
    AGENT_COMMANDS_COMMENT,
    BACKLOG_DIR,
    CHITTY_VERSION,
    CONFIG_LAYOUT,
    CONFIG_NAME,
    INITIAL_CONFIG,
    LAST_SHARED_PLANNING_VERSION,
    RUNNER_SETTING_LINES,
    TICKETS_CONFIG,
    RepoConfig,
    check_setup_version,
    config_source,
    find_root,
    load_repo_config,
    read_inbox_owner,
    registered_projects,
    resolve_workflow,
    runner_required_message,
    search_root,
    validate_repo_config,
    version_key,
)
from chitty.errors import ChittyError, ManagedGuideError, NoNextTicket, ProvisionalOffMain
from chitty.ids import TaskId
from chitty.markdown import escape_literal_asterisks
from chitty.model import (
    DESCRIPTION,
    HISTORY,
    HISTORY_ACTION_SEPARATOR,
    HISTORY_LINE_RE,
    PLAN,
    RENUMBERABLE_STATUSES,
    SUMMARY,
    FieldValue,
    Frontmatter,
    LegacyOwnerError,
    LegacyOwnerParentError,
    LegacyParentError,
    Task,
    TaskError,
    _render_field,  # pyright: ignore[reportPrivateUsage]
    _StringLoader,  # pyright: ignore[reportPrivateUsage]
    claim_refusal,
    criterion_checkbox_warnings,
    label_owner,
    new_task,
    parse,
    parse_label,
)
from chitty.model import (
    STATUSES as TASK_STATUSES,
)
from chitty.renumbering import blocking_link, passed_over, plan_renumbering, rewrite_task
from chitty.selection import (
    NEEDS_HUMAN_ORDER,
    STATUSES,
    DependencyFact,
    TicketFacts,
    blocker_marker,
    blocking_ids,
    dependency_marker,
    effective_rank,
    empty_queue_summary,
    held_up,
    needs_human,
    priority_rank,
    ranked,
)
from chitty.selection import eventual_queue as pure_eventual_queue
from chitty.selection import skip_reason as pure_skip_reason
from chitty.shared_state import record_project
from chitty.ticket_source import WORKING_TREE, SourceConflict, ticket_source

READ_COMMANDS = frozenset(
    {"check", "guide", "inbox", "list", "mcp", "next", "path", "pull", "show", "summary", "whoami"}
)


def require_writable(command: str) -> None:
    value = os.environ.get("CHITTY_READ_ONLY")
    if value is None:
        return
    if value != "1":
        raise ChittyError("CHITTY_READ_ONLY must be 1 or unset")
    if command not in READ_COMMANDS:
        raise ChittyError(f"chitty {command} refused: CHITTY_READ_ONLY is set")


ARCHIVE_DIR = "archive"
AGENTS_FILE = "AGENTS.md"
SETUP_FILES = (CONFIG_NAME, "pyproject.toml", AGENTS_FILE, ".gitignore")


def _dirty_setup_files(root: Path) -> list[str]:
    setup = [name for name in SETUP_FILES if git.dirty_paths(root, Path(name))]
    old = sorted(
        str(path)
        for path in git.dirty_paths(root, Path(BACKLOG_DIR))
        if len(path.parts) >= 3 and path.parts[0] == BACKLOG_DIR and path.parts[1] != "tasks"
    )
    return setup + old


CLAUDE_FILE = "CLAUDE.md"
GUIDE_BEGIN = "<!-- chitty:begin - managed by `chitty init`; edits here are replaced -->"
GUIDE_END = "<!-- chitty:end -->"
BACKLOG_DESCRIPTION = "This ticket needs refining."
# Failed reviews (review → doing) before a task is escalated to a human.
REVIEW_FAILURE_LIMIT = 3
PLANNING_RETURN_LIMIT = 3
ROLE_NAMES = ("work", "review", "repair", "plan", "cold-read", "setup", "rebase", "triage")
TICKETS_ROLE_NAMES = frozenset({"plan", "cold-read", "setup"})
# Random IDs have eight digits with no leading zero, which `ID_RE` requires.
# Collisions are vanishingly rare, so many failed draws mean something is wrong.
RANDOM_ID_ATTEMPTS = 100


def branch_change_warning(task_id: TaskId, ref: str, status: str | None) -> str:
    return (
        f"{task_id} also changed on {ref} "
        f"(status there: {status if status is not None else 'deleted'}); "
        "merge or rebase it now and resolve any conflict"
    )


def _ticket_path_id(path: Path) -> TaskId | None:
    parts = path.parts
    if not (len(parts) == 3 or (len(parts) == 4 and parts[2] == ARCHIVE_DIR)):
        return None
    if parts[0] != BACKLOG_DIR or ids.is_hidden_entry(path.name):
        return None
    task_id, _ = ids.parse_filename(path.name)
    return task_id


def has_fix_since(failed_at: int, commits: list[tuple[int, str]]) -> bool:
    return any(when > failed_at and not subject.startswith("chitty: ") for when, subject in commits)


Which = Literal["active", "archived", "all"]

# Appended to "requires --note" errors: a note from an earlier command does not count.
SAME_COMMAND = " in the same `chitty edit` command; an earlier note does not count"
HUMAN_DONE_SUMMARY_STATUSES = frozenset({"backlog", "to-plan", "planning"})


def direct_done_refusal(
    previous_status: str,
    *,
    human: bool,
    owner: str | None,
    has_note: bool,
    has_summary: bool,
    has_criteria: bool,
    has_branch: bool,
    retry_landing: bool = False,
) -> str | None:
    if retry_landing and previous_status == "error" and has_note:
        return None
    if not human:
        if previous_status == "backlog":
            if not has_summary:
                return "moving backlog → done requires --summary in the same command"
            if has_criteria:
                return "acceptance criteria require review before moving backlog → done"
            if has_branch:
                return "the ticket branch requires review and landing before moving backlog → done"
            return None
        return "setting status done requires -s review first"
    if previous_status == "error":
        return (
            None
            if has_note
            else "moving error → done requires --note with the reason" + SAME_COMMAND
        )
    if previous_status in HUMAN_DONE_SUMMARY_STATUSES or (
        owner == "human" and previous_status in {"todo", "doing"}
    ):
        if has_summary:
            return None
        return (
            f"moving {previous_status} → done requires --summary with the reason in the same "
            "`chitty edit` command; an earlier summary does not count"
        )
    return "setting status done requires -s review first"


@dataclass(frozen=True)
class Context:
    name: str
    prefix: str
    directory: Path
    old_prefixes: tuple[str, ...] = ()

    @property
    def prefixes(self) -> tuple[str, ...]:
        return (self.prefix, *self.old_prefixes)

    @property
    def archive_directory(self) -> Path:
        return self.directory / ARCHIVE_DIR


@dataclass(frozen=True)
class SummaryLine:
    id: TaskId
    title: str
    when: datetime
    actor: str
    new: bool


def summary_sections(
    tasks: Sequence["StoredTask"], now: datetime, hours: int
) -> list[tuple[str, list[SummaryLine]]]:
    """Group tasks changed in the `hours` before `now` by their latest status.

    Pure: reads only each task's timed History transitions.
    """
    start = now - timedelta(hours=hours)
    sections: dict[str, list[SummaryLine]] = {}
    for stored in tasks:
        transitions = stored.task.attributed_transitions()
        eligible = [t for t in transitions if start <= t[0] <= now]
        if not eligible:
            continue
        # max/min keep the first of equal keys, so index breaks ties by line order.
        _, (when, actor, _, new) = max(enumerate(eligible), key=lambda pair: (pair[1][0], pair[0]))
        first_when, _, first_old, _ = min(transitions, key=lambda t: t[0])
        created = first_old is None and start <= first_when <= now
        title = stored.task.frontmatter.title
        sections.setdefault(new, []).append(SummaryLine(stored.id, title, when, actor, created))
    rank = {status: index for index, status in enumerate(reversed(TASK_STATUSES))}
    order = sorted(sections, key=lambda status: (rank.get(status, len(rank)), status))
    return [
        (status, sorted(sections[status], key=lambda line: (-line.when.timestamp(), line.id)))
        for status in order
    ]


@dataclass(frozen=True)
class SourceCopy:
    ref: str | None
    path: Path
    task: Task


@dataclass(frozen=True)
class StoredTask:
    id: TaskId
    context: str
    path: Path
    archived: bool
    task: Task
    branch: str | None = None
    conflict: str | None = None

    @property
    def slug(self) -> str:
        return ids.parse_filename(self.path.name)[1]

    def as_dict(self) -> dict[str, Any]:
        return {
            "id": str(self.id),
            "context": self.context,
            "archived": self.archived,
            "path": str(self.path),
            **({"branch": self.branch} if self.branch else {}),
            **({"conflict": self.conflict} if self.conflict is not None else {}),
            **self.task.as_dict(),
        }


@dataclass(frozen=True)
class BranchChange:
    branch: str
    status: str | None


@dataclass(frozen=True)
class Change:
    """The result of a write: its representative task, affected tasks, and paths."""

    task: StoredTask
    paths: tuple[Path, ...]
    tasks: tuple[StoredTask, ...]
    actor: str | None = None
    previous_status: str | None = None
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class ProvisionalRenumbering:
    changes: tuple[Change, ...]
    skipped: tuple[str, ...]
    passed_over: tuple[str, ...]


@dataclass(frozen=True)
class NextAction:
    """The next ticket and whether it needs work or an independent review."""

    mode: Literal["work", "review"]
    id: TaskId

    def as_dict(self) -> dict[str, str]:
        return {"mode": self.mode, "id": str(self.id)}


@dataclass(frozen=True)
class QueuedTicket:
    """An eligible action with its title."""

    action: NextAction
    title: str

    def as_dict(self) -> dict[str, str]:
        return self.action.as_dict() | {"title": self.title}


@dataclass(frozen=True)
class Edit:
    """A set of changes to one task. None and () mean "leave alone"."""

    title: str | None = None
    status: str | None = None
    add_labels: Sequence[str] = ()
    rm_labels: Sequence[str] = ()
    priority: str | None = None  # "" removes
    due: str | None = None  # "" removes
    difficulty: str | None = None  # "" removes
    owner: str | None = None  # "" removes
    depends_on: Sequence[str] = ()
    rm_depends_on: Sequence[str] = ()
    description: str | None = None
    replace_in_description: Sequence[tuple[str, str]] = ()
    add_criteria: Sequence[str] = ()
    replace_criteria: Sequence[str] | None = None
    rm_criteria: Sequence[int] = ()
    set_criteria: Sequence[tuple[int, str]] = ()
    check: Sequence[int] = ()
    uncheck: Sequence[int] = ()
    add_questions: Sequence[str] = ()
    answers: Sequence[tuple[int, str]] = ()
    plan: str | None = None  # "" removes
    note: str | None = None
    notes: Sequence[str] = ()
    rm_notes: Sequence[str] = ()
    set_notes: str | None = None  # "" removes
    summary: str | None = None  # "" removes
    override_review_independence: bool = False
    human: bool = False
    # Internal, not exposed in the CLI or MCP: `chitty run` fails a review
    # before any criterion is reviewed, so there is nothing to give a verdict on.
    skip_verdicts: bool = False
    # Internal, not exposed in the CLI or MCP: reopen a failed landing for retry.
    retry_landing: bool = False
    # Internal runner handoff: synchronize a status in the main checkout after
    # an error repair, even though the repair branch has a newer task revision.
    skip_current_version: bool = False
    # Internal: record a successfully completed cold read.
    cold_read: bool = False
    # Internal: append an explicit History action.
    event: str | None = None

    def is_empty(self) -> bool:
        return not any(
            value is not None and (isinstance(value, str) or bool(value))
            for value in vars(self).values()
        )

    def apply(self, task: Task, when: datetime, actor_name: str) -> Task:
        fm = task.frontmatter
        if self.title is not None:
            task = task.with_field("title", self.title)
        if self.status is not None:
            task = task.with_field("status", self.status)
        if self.add_labels or self.rm_labels:
            labels = _update_list(fm.labels, self.add_labels, self.rm_labels, "label")
            task = task.with_field("labels", labels)
        if self.priority is not None:
            task = task.with_field("priority", self.priority or None)
        if self.due is not None:
            task = task.with_field("due", self.due or None)
        if self.difficulty is not None:
            task = task.with_field("difficulty", self.difficulty or None)
        if self.owner is not None:
            task = task.with_owner(self.owner)
        if self.depends_on or self.rm_depends_on:
            references = _update_list(
                fm.depends_on, self.depends_on, self.rm_depends_on, "dependency"
            )
            task = task.with_field("depends_on", references)
        if self.description is not None:
            task = task.with_section(DESCRIPTION, escape_literal_asterisks(self.description))
        if self.replace_in_description:
            task = task.with_section(
                DESCRIPTION,
                escape_literal_asterisks(
                    replace_pairs(task.section(DESCRIPTION) or "", self.replace_in_description)
                ),
            )
        task = task.with_criteria(
            add=[
                escape_literal_asterisks(text)
                for text in (*self.add_criteria, *(self.replace_criteria or ()))
            ],
            remove=range(1, len(task.criteria) + 1)
            if self.replace_criteria is not None
            else self.rm_criteria,
            set_criteria=[(i, escape_literal_asterisks(text)) for i, text in self.set_criteria],
            check=self.check,
            uncheck=self.uncheck,
        )
        task = task.with_questions(
            add=[escape_literal_asterisks(text) for text in self.add_questions],
            answers=[(i, escape_literal_asterisks(text)) for i, text in self.answers],
        )
        if self.plan is not None:
            task = task.with_section(PLAN, escape_literal_asterisks(self.plan))
        for reference in self.rm_notes:
            task = task.without_note(reference)
        notes = ([self.note] if self.note is not None else []) + list(self.notes)
        task = task.with_stamped_note(
            [escape_literal_asterisks(note) for note in notes], when, actor_name
        )
        if self.set_notes is not None:
            task = task.with_section("Notes", escape_literal_asterisks(self.set_notes))
        if self.summary is not None:
            task = task.with_section(SUMMARY, escape_literal_asterisks(self.summary))
        return task


@dataclass(frozen=True)
class Target:
    """Where `add` writes: this repo, or a user-level context in another repo."""

    repo: "Repo"
    context: Context


class Repo:
    def __init__(self, root: Path, config: RepoConfig) -> None:
        self.root = root
        self.config = config
        self._discovered_contexts: list[Context] | None = None
        self._ticket_ids: set[TaskId] | None = None
        self._ticket_ref_files: dict[str, list[tuple[Path, str]]] | None = None
        self._working_index: dict[TaskId, list[Path]] | None = None
        self._ref_index: dict[str, dict[TaskId, list[tuple[Path, str]]]] = {}
        self._source_refs: dict[TaskId, str] = {}
        self._task_locations: dict[tuple[str, bool], list[StoredTask]] = {}
        self._current_branch_cached = False
        self._current_branch_value: str | None = None
        self._repository_value: bool | None = None
        self._linked_worktree_value: bool | None = None
        self._main_checkout_value: Path | None = None
        self._main_tip_cached = False
        self._main_tip_value: str | None = None
        self._branch_tips_value: dict[str, str] | None = None
        self._merged_branch_tips_value: set[str] | None = None
        self._main_branch_value: str | None = None
        self._branch_changes_index: (
            dict[TaskId, list[tuple[str, list[tuple[Path, str]]]]] | None
        ) = None

    @classmethod
    def open(cls, root: Path) -> "Repo":
        return cls(root, load_repo_config(root))

    def selection_facts(self) -> list[TicketFacts]:
        """Build dependency and priority facts for all active tickets."""
        return [
            _selection_facts(self, stored, locked=False, dependencies=True)
            for context in self.discovered_contexts()
            for stored in self.tasks(context, "active")
        ]

    def review_tickets(self) -> list[dict[str, Any]]:
        """Return human-owned review tickets and their branch diffs, oldest first."""
        eligible = {
            fact.id
            for fact in self.selection_facts()
            if fact.status == "review" and fact.owner == "human"
        }
        tickets: list[dict[str, Any]] = []
        for context in self.discovered_contexts():
            for stored in self.tasks(context, "active"):
                if str(stored.id) not in eligible:
                    continue
                branch = str(stored.id).lower()
                diff = None
                if f"refs/heads/{branch}" in git.branch_tips(self.root):
                    diff = subprocess.run(
                        ["git", "diff", "--no-color", "--no-ext-diff", f"main...{branch}"],
                        cwd=self.root,
                        capture_output=True,
                        text=True,
                        check=True,
                    ).stdout
                tickets.append(
                    {
                        **stored.as_dict(),
                        "diff": diff,
                        "review_branch": branch,
                        "review_notes": stored.task.section("Notes") or "",
                    }
                )
        return sorted(tickets, key=lambda ticket: (str(ticket["created"]), ticket["id"]))

    def review_page_edit(self, task_id: TaskId, action: str, feedback: str | None) -> Change:
        fact = next((f for f in self.selection_facts() if f.id == str(task_id)), None)
        if fact is None or fact.status != "review" or fact.owner != "human":
            raise ChittyError(f"{task_id}: not a human-owned review ticket")
        if action == "approve":
            edit = Edit(
                status="done",
                owner="",
                note="Reviewed: approved by the person on the review page.",
                human=True,
                skip_verdicts=True,
            )
        elif action == "changes" and feedback and feedback.strip():
            edit = Edit(
                status="doing",
                owner=label_owner(fact.labels, "doing", self.config.label_owners) or "",
                note=f"Review failed (person): {feedback.strip()}",
                human=True,
                skip_verdicts=True,
            )
        else:
            raise ChittyError("Feedback is required")
        return self.for_human_edit(task_id).edit(task_id, edit)

    # -- contexts --------------------------------------------------------

    def contexts(self) -> list[Context]:
        return [self.context(name) for name in self.config.contexts]

    def context(self, name: str) -> Context:
        config = self.config.contexts.get(name)
        if config is None:
            known = ", ".join(self.config.contexts)
            raise ChittyError(f"no context {name!r} in {self.root} (known: {known})")
        return Context(
            name, config.prefix, self.root / BACKLOG_DIR / name, tuple(config.old_prefixes)
        )

    @property
    def default_context(self) -> Context:
        return self.context(self.config.default_context)

    def context_of(self, task_id: TaskId) -> Context:
        """Resolve a context from the first selected path, without parsing the ticket.

        Use the same discovery and selection as `source_copy`, but do not reject
        duplicate copies. Fall back to a configured prefix match if the path
        gives no context, even for an absent ticket. Discovery and selection
        errors propagate; no matching context raises `<id>: no context`.
        """
        _, copies = self._source_files(task_id)
        if copies:
            name = copies[0][0].parts[1]
            for context in self.discovered_contexts():
                if context.name == name:
                    return context
        for context in self.contexts():
            if task_id.prefix in context.prefixes:
                return context
        raise ChittyError(f"{task_id}: no context in {self.root} has prefix {task_id.prefix!r}")

    def discovered_contexts(self) -> list[Context]:
        """Configured contexts plus on-disk directories containing ticket files."""
        if self._discovered_contexts is not None:
            return list(self._discovered_contexts)
        root = self.root / BACKLOG_DIR
        contexts = {context.name: context for context in self.contexts()}
        if root.is_dir():
            for directory in sorted(path for path in root.iterdir() if path.is_dir()):
                contexts.setdefault(directory.name, Context(directory.name, "", directory))
        names: set[str] = set()
        files_by_ref = self._ref_files()
        main_ref = f"refs/heads/{self._main_branch()}" if files_by_ref else ""
        for ref, ref_files in files_by_ref.items():
            for path, _ in ref_files:
                parts = path.parts
                if not (len(parts) == 3 or (len(parts) == 4 and parts[2] == ARCHIVE_DIR)):
                    continue
                if parts[0] != BACKLOG_DIR:
                    continue
                if ref != main_ref:
                    try:
                        task_id, _ = ids.parse_filename(path.name)
                    except ids.IdError:
                        continue
                    if str(task_id).lower() != ref.rsplit("/", 1)[-1]:
                        continue
                names.add(parts[1])
        for name in sorted(names):
            contexts.setdefault(name, Context(name, "", root / name))
        self._discovered_contexts = list(contexts.values())
        return list(self._discovered_contexts)

    def resolve(self, text: str) -> TaskId:
        """`TASK-13`, or bare `13` for the default context."""
        return ids.resolve(text, self.default_context.prefix)

    # -- reading ---------------------------------------------------------

    def tasks(self, context: Context, which: Which) -> list[StoredTask]:
        found: list[StoredTask] = []
        if which in ("active", "all"):
            found += self._tasks_in_location(context, False)
        if which in ("archived", "all"):
            found += self._tasks_in_location(context, True)
        return sorted(found, key=lambda t: t.id)

    def _tasks_in_location(self, context: Context, archived: bool) -> list[StoredTask]:
        """List authoritative tickets in one active or archive directory."""
        key = (context.name, archived)
        cached = self._task_locations.get(key)
        if cached is not None:
            return list(cached)
        directory = (context.archive_directory if archived else context.directory).relative_to(
            self.root
        )
        result: list[StoredTask] = []
        for task_id in self.ticket_ids():
            conflict = None
            try:
                ref, copies = self._source_files(task_id)
            except SourceConflict as error:
                ref, copies = self._conflict_fallback(task_id, error)
                conflict = error.summary
            if not any(path.parent == directory for path, _ in copies):
                continue
            source = self._parse_source_copy(task_id, ref, copies)
            if source is not None:
                result.append(
                    StoredTask(
                        task_id,
                        context.name,
                        self.root / source.path,
                        archived,
                        source.task,
                        source.ref,
                        conflict,
                    )
                )
        self._task_locations[key] = result
        return list(result)

    def _conflict_fallback(
        self, task_id: TaskId, error: SourceConflict
    ) -> tuple[str, list[tuple[Path, str]]]:
        ref = f"refs/heads/{self._main_branch()}"
        copies = self._ref_ticket_files(ref, task_id)
        if not copies:
            ref = WORKING_TREE
            copies = self._working_ticket_files(task_id)
        if not copies:
            raise error
        return ref, copies

    def _current_branch(self) -> str | None:
        if not self._current_branch_cached:
            self._current_branch_value = (
                git.checked_out_branch(self.root) if self._is_repository() else None
            )
            self._current_branch_cached = True
        return self._current_branch_value

    def _is_repository(self) -> bool:
        if self._repository_value is None:
            self._repository_value = git.is_repository(self.root)
        return self._repository_value

    def _is_linked_worktree(self) -> bool:
        if self._linked_worktree_value is None:
            self._linked_worktree_value = git.is_linked_worktree(self.root)
        return self._linked_worktree_value

    def _main_checkout(self) -> Path:
        if self._main_checkout_value is None:
            self._main_checkout_value = git.main_checkout(self.root)
        return self._main_checkout_value

    def _main_tip(self) -> str | None:
        if not self._main_tip_cached:
            self._main_tip_value = git.ref_commit(self.root, f"refs/heads/{self._main_branch()}")
            self._main_tip_cached = True
        return self._main_tip_value

    def _branch_tips(self) -> dict[str, str]:
        if self._branch_tips_value is None:
            self._branch_tips_value = git.branch_tips(self.root)
        return self._branch_tips_value

    def _main_branch(self) -> str:
        if self._main_branch_value is None:
            main = self._main_checkout() if self._is_linked_worktree() else self.root
            target = git.local_target(main) if self._is_repository() else None
            if target is not None:
                if git.ref_commit(main, f"refs/heads/{target}") is None:
                    raise ChittyError(
                        f"target branch {target} is missing; run `chitty target --clear`"
                    )
                self._main_branch_value = target
            elif main != self.root and config_source(main) is not None:
                self._main_branch_value = load_repo_config(main).main_branch
            else:
                self._main_branch_value = self.config.main_branch
        return self._main_branch_value

    def main_branch(self) -> str:
        """Return the effective working base branch."""
        return self._main_branch()

    def set_target(self, branch: str | None) -> bool:
        """Switch the main checkout and record its working base; return whether created."""
        main = self._main_checkout()
        if self.root != main:
            raise ChittyError("run `chitty target` in the main checkout")
        if commands.run_git(main, "status", "--porcelain", "--untracked-files=no"):
            raise ChittyError("the main checkout has uncommitted tracked changes")
        configured = self.config.main_branch
        if branch is not None:
            result = subprocess.run(
                ["git", "check-ref-format", "--branch", branch],
                cwd=main,
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode or result.stdout.rstrip("\n") != branch:
                raise ChittyError(f"invalid branch name: {branch}")
        destination = branch if branch is not None else configured
        created = branch is not None and git.ref_commit(main, f"refs/heads/{branch}") is None
        if created:
            commands.run_git(main, "branch", "--", destination, configured)
        commands.run_git(main, "switch", "--", destination)
        if branch is None:
            if git.local_target(main) is not None:
                commands.run_git(main, "config", "--local", "--unset-all", "chitty.target")
        else:
            commands.run_git(main, "config", "--local", "--replace-all", "chitty.target", branch)
        self._invalidate()
        return created

    def _invalidate(self) -> None:
        self._discovered_contexts = None
        self._ticket_ids = None
        self._ticket_ref_files = None
        self._working_index = None
        self._ref_index.clear()
        self._source_refs.clear()
        self._task_locations.clear()
        self._current_branch_cached = False
        self._current_branch_value = None
        self._main_tip_cached = False
        self._main_tip_value = None
        self._branch_tips_value = None
        self._merged_branch_tips_value = None
        self._main_branch_value = None
        self._branch_changes_index = None

    def branch_changes(self, task_id: TaskId) -> list[BranchChange]:
        """Return unmerged branch copies that differ from committed main."""
        if not self._is_repository() or self._current_branch() != self._main_branch():
            return []
        main_tip = self._main_tip()
        if main_tip is None:
            return []
        if self._branch_changes_index is None:
            self._build_branch_changes_index(main_tip)
        assert self._branch_changes_index is not None
        main = self._ref_ticket_files(f"refs/heads/{self._main_branch()}", task_id)
        main_content = main[0][1] if main else None
        changes: list[BranchChange] = []
        for ref, copies in self._branch_changes_index.get(task_id, []):
            content = copies[0][1] if copies else None
            if content == main_content:
                continue
            try:
                status = parse(content).frontmatter.status if content is not None else None
            except TaskError:
                status = "unreadable"
            branch = ref.removeprefix("refs/heads/").removeprefix("refs/remotes/")
            changes.append(BranchChange(branch, status))
        return sorted(changes, key=lambda change: change.branch)

    def _build_branch_changes_index(self, main_tip: str) -> None:
        if self._merged_branch_tips_value is None:
            self._merged_branch_tips_value = git.merged_branch_tips(self.root, main_tip)
        candidates: list[tuple[str, str, TaskId, list[Path]]] = []
        for ref, tip in self._branch_tips().items():
            if ref == f"refs/heads/{self._main_branch()}" or tip in self._merged_branch_tips_value:
                continue
            paths_by_id: dict[TaskId, list[Path]] = {}
            for path in git.branch_changed_ticket_paths(self.root, main_tip, tip):
                try:
                    task_id = _ticket_path_id(path)
                except ids.IdError:
                    continue
                if task_id is not None:
                    paths_by_id.setdefault(task_id, []).append(path)
            candidates.extend((ref, tip, task_id, paths) for task_id, paths in paths_by_id.items())
        objects = [(f"{tip}:{path}", path) for _, tip, _, paths in candidates for path in paths]
        blobs = git.read_blobs(self.root, objects)
        index: dict[TaskId, list[tuple[str, list[tuple[Path, str]]]]] = {}
        for ref, tip, task_id, paths in candidates:
            copies = [
                (path, blobs[(f"{tip}:{path}", path)][1])
                for path in paths
                if (f"{tip}:{path}", path) in blobs
            ]
            index.setdefault(task_id, []).append((ref, copies[:1]))
        self._branch_changes_index = index

    def source_of(self, task_id: TaskId) -> str | None:
        """Return the short ref selected for a ticket, or None for the working tree."""
        if task_id not in self._source_refs:
            if not self._is_repository():
                self._source_refs[task_id] = WORKING_TREE
            else:
                self.ticket_ids()
                self._source_refs[task_id] = self._choose_source(task_id)
        ref = self._source_refs[task_id]
        return ref.removeprefix("refs/heads/").removeprefix("refs/remotes/") if ref else None

    def source_copy(self, task_id: TaskId) -> SourceCopy | None:
        """Parse the unique file at the selected source, or return `None` if absent.

        Use the working tree outside Git and `_choose_source` otherwise.
        Discovery can fail on an invalid entry even for another ticket, with
        `<path>: <error>` locally or `<main>:<path>: <error>` on the main ref.
        Selection errors propagate. Multiple matches raise `<id> is used by
        more than one file`; parse failures use `<path>: <error>` for the working
        tree or `<ref>:<path>: <error>` for a ref (using its short name).
        """
        ref, copies = self._source_files(task_id)
        return self._parse_source_copy(task_id, ref, copies)

    def _source_files(self, task_id: TaskId) -> tuple[str, list[tuple[Path, str]]]:
        """The ticket's source ref and its files there, unparsed."""
        if task_id not in self._source_refs:
            if not self._is_repository():
                self._source_refs[task_id] = WORKING_TREE
            else:
                self.ticket_ids()
                self._source_refs[task_id] = self._choose_source(task_id)
        ref = self._source_refs[task_id]
        copies = (
            self._working_ticket_files(task_id)
            if ref == WORKING_TREE
            else self._ref_ticket_files(ref, task_id)
        )
        return ref, copies

    def _working_ticket_files(self, task_id: TaskId) -> list[tuple[Path, str]]:
        paths = self._working_ticket_index().get(task_id, [])
        return [(path.relative_to(self.root), path.read_text()) for path in paths]

    def _working_ticket_index(self) -> dict[TaskId, list[Path]]:
        """Every working-tree ticket path by id, from one walk of `chitty/`.

        Paths keep the walk order: context directories by name, each active
        then archive, and by name within a directory. An invalid entry anywhere
        raises `_files`'s error, whichever ticket is later asked for.
        """
        if self._working_index is None:
            index: dict[TaskId, list[Path]] = {}
            root = self.root / BACKLOG_DIR
            if root.is_dir():
                for directory in sorted(path for path in root.iterdir() if path.is_dir()):
                    context = Context(directory.name, "", directory)
                    for archived in (False, True):
                        for path in self._files(context, archived):
                            index.setdefault(ids.parse_filename(path.name)[0], []).append(path)
            self._working_index = index
        return self._working_index

    def _parse_source_copy(
        self, task_id: TaskId, ref: str, copies: list[tuple[Path, str]]
    ) -> SourceCopy | None:
        if len(copies) > 1:
            paths_text = ", ".join(str(self.root / path) for path, _ in copies)
            raise ChittyError(f"{task_id} is used by more than one file: {paths_text}")
        if not copies:
            return None
        path, content = copies[0]
        short = ref.removeprefix("refs/heads/").removeprefix("refs/remotes/") if ref else None
        try:
            try:
                task = parse(content)
            # Legacy migration code: remove once all repositories have been converted.
            except (LegacyParentError, LegacyOwnerParentError):
                task = parse(parent_to_label(content))
            except LegacyOwnerError:
                task = parse(owner_to_label(content))
        except TaskError as error:
            location = f"{short}:{path}" if short is not None else str(self.root / path)
            raise ChittyError(f"{location}: {error}") from None
        return SourceCopy(short, path, task)

    def _ref_ticket_files(self, ref: str, task_id: TaskId) -> list[tuple[Path, str]]:
        return list(self._ref_ticket_index(ref).get(task_id, []))

    def _ref_ticket_index(self, ref: str) -> dict[TaskId, list[tuple[Path, str]]]:
        """`ref`'s ticket files (from `_ref_files`) by id; unparseable names are skipped."""
        if ref not in self._ref_index:
            index: dict[TaskId, list[tuple[Path, str]]] = {}
            for path, content in self._ref_files().get(ref, []):
                try:
                    found = _ticket_path_id(path)
                except ids.IdError:
                    continue
                if found is not None:
                    index.setdefault(found, []).append((path, content))
            self._ref_index[ref] = index
        return self._ref_index[ref]

    def _choose_source(self, task_id: TaskId) -> str:
        """Return a full Git ref or `WORKING_TREE` as chosen by `ticket_source`.

        Candidates are configured main, the ticket branch, and its remote-tracking
        refs. Selection does not parse ticket bodies or guarantee a file exists.
        Policy failures report a missing tip (`configured main branch`),
        divergence (`ticket <id> has diverged refs`), or conflicting changes
        (`ticket <id> changed on both`), with the ID quoted in backticks.
        Git and configuration errors propagate.
        """
        main = self._main_branch()
        main_ref = f"refs/heads/{main}"
        main_tip = self._main_tip()
        tips = self._branch_tips()
        ticket_tips = {
            ref: tip for ref, tip in tips.items() if ref in self._ref_files() and ref != main_ref
        }
        local = {
            ref.removeprefix("refs/heads/"): tip
            for ref, tip in ticket_tips.items()
            if ref.startswith("refs/heads/")
        }
        remote = {
            ref.removeprefix("refs/remotes/"): tip
            for ref, tip in ticket_tips.items()
            if ref.startswith("refs/remotes/")
        }

        def full_ref(name: str) -> str:
            if name == main or name == str(task_id).lower():
                return f"refs/heads/{name}"
            return f"refs/remotes/{name}"

        def changed_on_both(name: str) -> bool:
            if main_tip is None:
                return False
            ref = full_ref(name)
            paths = sorted(
                {
                    path
                    for source in (main_ref, ref)
                    for path, _ in self._ref_ticket_files(source, task_id)
                }
            )
            return (
                git.paths_differ(self.root, main_tip, tips[ref], paths)
                and git.changed_since_split_point(self.root, tips[ref], main_tip, paths)
                and git.changed_since_split_point(self.root, main_tip, tips[ref], paths)
            )

        def contains(a: str | None, b: str) -> bool:
            if a is None:
                return False
            if a == b:
                return True
            if a == main_tip:
                if self._merged_branch_tips_value is None:
                    self._merged_branch_tips_value = git.merged_branch_tips(self.root, a)
                return b in self._merged_branch_tips_value
            return git.is_ancestor(self.root, b, a)

        provisional = isinstance(task_id.number, str) and bool(
            self._working_ticket_files(task_id) or self._ref_ticket_files(main_ref, task_id)
        )
        source = ticket_source(
            task_id,
            provisional,
            self._current_branch(),
            main,
            main_tip,
            local,
            remote,
            contains,
            changed_on_both,
            planning=self.planning_branch() is not None
            and bool(self._working_ticket_files(task_id)),
        )
        return full_ref(source) if source != WORKING_TREE else WORKING_TREE

    def ticket_ids(self) -> set[TaskId]:
        if self._ticket_ids is None:
            self._ticket_ids = self._collect_ticket_ids()
        return set(self._ticket_ids)

    def exists(self, task_id: TaskId) -> bool:
        return task_id in self.ticket_ids()

    def _collect_ticket_ids(self) -> set[TaskId]:
        result = set(self._working_ticket_index())
        files_by_ref = self._ref_files()
        if not files_by_ref:
            return result
        main = self._main_branch()
        main_ref = f"refs/heads/{main}"
        for ref, ref_files in files_by_ref.items():
            own_id = None if ref == main_ref else TaskId.parse(ref.rsplit("/", 1)[-1].upper())
            for path, _content in ref_files:
                try:
                    task_id = _ticket_path_id(path)
                except ids.IdError as error:
                    if own_id is None:
                        raise ChittyError(f"{main}:{path}: {error}") from None
                    continue
                if task_id is not None and (own_id is None or task_id == own_id):
                    result.add(task_id)
        return result

    def _ref_files(self) -> dict[str, list[tuple[Path, str]]]:
        if self._ticket_ref_files is not None:
            return self._ticket_ref_files
        if not self._is_repository():
            self._ticket_ref_files = {}
            return self._ticket_ref_files
        main_ref = f"refs/heads/{self._main_branch()}"
        refs: dict[str, str] = {}
        main_tip = self._main_tip()
        if main_tip is not None:
            refs[main_ref] = main_tip
        prefixes = {prefix for context in self.contexts() for prefix in context.prefixes}
        for ref, tip in self._branch_tips().items():
            if ref.startswith("refs/heads/"):
                name = ref.removeprefix("refs/heads/")
            elif ref.startswith("refs/remotes/"):
                name = ref.removeprefix("refs/remotes/").partition("/")[2]
            else:
                continue
            try:
                task_id = TaskId.parse(name.upper())
            except ids.IdError:
                continue
            if name == str(task_id).lower() and task_id.prefix in prefixes and ref != main_ref:
                refs[ref] = tip

        selected: dict[str, list[tuple[Path, str]]] = {}
        for ref, tip in refs.items():
            entries = git.tree_entries(self.root, tip, (Path(BACKLOG_DIR),))
            if ref != main_ref:
                own_id = TaskId.parse(ref.rsplit("/", 1)[-1].upper())
                matching: list[tuple[Path, str]] = []
                for path, object_id in entries:
                    try:
                        if _ticket_path_id(path) == own_id:
                            matching.append((path, object_id))
                    except ids.IdError:
                        continue
                entries = matching
            selected[ref] = entries
        objects = [
            (object_id, path) for entries in selected.values() for path, object_id in entries
        ]
        contents = git.read_blobs(self.root, objects)
        self._ticket_ref_files = {}
        for ref, entries in selected.items():
            files: list[tuple[Path, str]] = []
            for path, object_id in entries:
                result = contents.get((object_id, path))
                if result is None:
                    raise ChittyError(f"selected Git blob is missing: {path}")
                files.append((path, result[1]))
            self._ticket_ref_files[ref] = files
        return self._ticket_ref_files

    def all_tasks(self) -> list[StoredTask]:
        """List active and archived tickets in discovered contexts, or `[]` if none.

        `_tasks_in_location` supplies the cached or parsed working-tree and
        history results; its listing errors propagate.
        """
        return [t for context in self.discovered_contexts() for t in self.tasks(context, "all")]

    def lookup(self, task_id: TaskId) -> StoredTask | None:
        """Wrap the parsed `source_copy` as a stored task, or return `None` if absent.

        `source_copy` handles source selection and parsing; its errors propagate.
        """
        return self._stored_task(task_id, self.source_copy(task_id))

    def _working_task(self, task_id: TaskId) -> StoredTask | None:
        copy = self._parse_source_copy(task_id, WORKING_TREE, self._working_ticket_files(task_id))
        return self._stored_task(task_id, copy)

    def _stored_task(self, task_id: TaskId, copy: SourceCopy | None) -> StoredTask | None:
        if copy is None:
            return None
        return StoredTask(
            task_id,
            copy.path.parts[1],
            self.root / copy.path,
            copy.path.parts[2] == ARCHIVE_DIR,
            copy.task,
            copy.ref,
        )

    def referenced_tasks(
        self, stored: StoredTask
    ) -> list[tuple[TaskId, StoredTask | ChittyError | None]]:
        prefixes = [prefix for context in self.contexts() for prefix in context.prefixes]
        text = "\n".join(
            [
                stored.task.section(DESCRIPTION) or "",
                *(criterion.text for criterion in stored.task.criteria),
            ]
        )
        references: list[tuple[TaskId, StoredTask | ChittyError | None]] = []
        foreign = set(registered_projects()) - {self.config.project}
        for task_id in ids.ticket_references(text, prefixes, foreign=foreign):
            if task_id != stored.id:
                try:
                    result = self.lookup(task_id)
                except ChittyError as error:
                    references.append((task_id, error))
                else:
                    references.append((task_id, result))
        return references

    def _missing_task_error(self, task_id: TaskId, message: str) -> ChittyError:
        matches = sorted(
            str(task.id)
            for task in self.all_tasks()
            if task.task.frontmatter.moved_from == str(task_id)
        )
        if matches:
            return ChittyError(f"{message}: it is now {', '.join(matches)}")
        return ChittyError(message)

    def find(self, task_id: TaskId) -> StoredTask:
        """Return the parsed ticket from `lookup`, or raise if absent.

        On a miss, use `context_of` to report `no task <id> in <directory>`.
        Errors from either helper propagate, including a missing context.
        """
        task = self.lookup(task_id)
        if task is None:
            context = self.context_of(task_id)
            raise self._missing_task_error(task_id, f"no task {task_id} in {context.directory}")
        return task

    def for_human_edit(self, task_id: TaskId) -> "Repo":
        """Select the worktree containing the latest task version, if any."""
        branch = self.find(task_id).branch
        if branch is None or branch == self._current_branch():
            return self
        worktree = git.worktree_for_branch(self.root, branch)
        return Repo.open(worktree) if worktree is not None else self

    def check_dependencies(self, references: Sequence[str]) -> None:
        for reference in references:
            task_id = TaskId.parse(reference)
            if task_id.prefix == "REQ":
                request_dependency_status(str(task_id))
                continue
            if not self.exists(task_id):
                raise ChittyError(f"no task {task_id} in {self.context_of(task_id).directory}")

    # -- writing ---------------------------------------------------------
    #
    # Each public write commits its own paths when autocommit is on.

    def prepare_write(self) -> None:
        """Enforce the repository setup policy before any mutation."""
        self._prepare_write()

    def _prepare_write(self) -> None:
        self._check_setup_version()
        if self.config.autocommit:
            if shutil.which("git") is None:
                raise ChittyError(
                    "autocommit requires Git, but `git` was not found on PATH; "
                    "install Git or set `autocommit = false`"
                )
            if not self._is_repository():
                raise ChittyError(
                    f"autocommit requires {self.root} to be in a Git work tree; "
                    "run `git init` or set `autocommit = false`"
                )
        recorded = self.config.chitty_version
        if recorded == CHITTY_VERSION:
            return
        # Setup belongs on main: a ticket branch's own code may be older than
        # the upgraded setup and could not read it. It picks the setup up when
        # rebased onto main.
        if self._is_linked_worktree():
            return
        if not self.config.autocommit:
            raise ChittyError("repository setup is stale; run `chitty init` before writing")
        try:
            with locks.main_checkout_lock(self.root):
                dirty = _dirty_setup_files(self.root)
                if dirty:
                    print(
                        "warning: repository setup files have uncommitted changes: "
                        + ", ".join(dirty)
                        + "; skipping repository setup upgrade until they are committed or stashed",
                        file=sys.stderr,
                    )
                    return
                init_repo(self.root, False, "chitty: upgrade repository setup", workflow=None)
        except ManagedGuideError as error:
            print(
                f"warning: {error}; skipping repository setup upgrade until the marker lines "
                "are repaired",
                file=sys.stderr,
            )
            return
        self.config = load_repo_config(self.root)

    def refresh_setup(self) -> None:
        """Refresh setup before running Pi, without changing ticket branches."""
        # `run` may be invoked from a ticket worktree; setup belongs on main.
        if self._is_linked_worktree():
            return
        self._check_setup_version()
        with locks.main_checkout_lock(self.root):
            dirty = _dirty_setup_files(self.root)
            if dirty:
                raise ChittyError(
                    "repository setup files have uncommitted changes; commit or stash these first: "
                    + ", ".join(dirty)
                )
            paths = init_repo(
                self.root,
                False,
                "chitty: upgrade repository setup" if self._is_repository() else None,
                workflow=None,
            )
            for path in paths:
                print(path, file=sys.stderr)
        self.config = load_repo_config(self.root)

    def _check_setup_version(self) -> None:
        check_setup_version(self.config)

    @contextmanager
    def write_lock(self) -> Generator[None, None, None]:
        """Serialize writes within each checkout without locking other worktrees."""
        if not self._is_repository():
            lock = nullcontext()
        elif self._is_linked_worktree():
            lock = locks.worktree_write_lock(self.root)
        else:
            lock = locks.main_checkout_lock(self.root)
        with lock:
            yield

    @contextmanager
    def _all_or_nothing(self) -> Generator[None, None, None]:
        with self.write_lock():
            before = _task_file_bytes(self.discovered_contexts())
            index = _git_index_path(self.root) if self._is_repository() else None
            index_before = index.read_bytes() if index and index.exists() else None
            try:
                yield
            except BaseException:
                _restore_task_files(self.discovered_contexts(), before)
                if index is not None:
                    if index_before is None:
                        index.unlink(missing_ok=True)
                    else:
                        index.write_bytes(index_before)
                self._invalidate()
                raise

    def add(
        self,
        context: Context,
        title: str,
        description: str | None,
        criteria: Sequence[str],
        fields: Mapping[str, FieldValue],
        today: date,
        notes: Sequence[str] = (),
    ) -> Change:
        """Create a task. References in depends_on may be shorthand."""
        branch = self._current_branch() if shutil.which("git") is not None else None
        prefixes = {prefix for ctx in self.contexts() for prefix in ctx.prefixes}
        branch_id = ids.ticket_branch_id(prefixes, branch) if branch is not None else None
        fields = dict(fields)
        depends_on = fields.get("depends_on")
        if branch_id is not None:
            resolved = self._references(depends_on) if isinstance(depends_on, list) else []
            if str(branch_id) not in resolved:
                raise ChittyError(
                    "cannot add a ticket on a ticket branch; send it with chitty suggest <project> "
                    "or file it from a worktree made by chitty worktree plan <name>; "
                    f"a follow-up is allowed with --depends-on {branch_id}"
                )
        if fields.get("status") == "dropped":
            raise ChittyError(
                "create the ticket, then drop it with chitty edit -s dropped --summary"
            )
        self._prepare_write()
        priority = fields.get("priority")
        if isinstance(priority, str):
            self._validate_priority(priority)
        depends_on = fields.get("depends_on")
        if isinstance(depends_on, list):
            fields["depends_on"] = list(dict.fromkeys(self._references(depends_on)))
            self.check_dependencies(fields["depends_on"])
        status = fields.get("status") or ("to-plan" if self.config.workflow == "runner" else "todo")
        fields["status"] = status
        if status == "done" and self.config.review:
            raise ChittyError("setting status done requires -s review first")
        if description is None:
            if status != "backlog":
                raise ChittyError("description is required unless status is backlog")
            description = BACKLOG_DESCRIPTION
        task = new_task(title, today, description, criteria, fields)
        actor_name = actor()
        now = datetime.now(UTC)
        task = task.with_section(HISTORY, "").with_history(
            now, actor_name, None, task.frontmatter.status
        )
        task = task.with_stamped_note(
            [escape_literal_asterisks(note) for note in notes], now, actor_name
        )
        task_id, provisional = self.new_id(context)
        task = task.with_field("provisional", True if provisional else None)
        path = context.directory / ids.filename(task_id, ids.slugify(title))
        with self._all_or_nothing():
            self._write(path, task.render())
            stored = StoredTask(task_id, context.name, path, False, task)
            return self._commit(
                Change(
                    stored,
                    (path,),
                    (stored,),
                    warnings=tuple(criterion_checkbox_warnings(criteria)),
                ),
                "add",
            )

    def planning_branch(self) -> str | None:
        if shutil.which("git") is None:
            return None  # Preserve the usual command-specific Git prerequisite errors.
        branch = self._current_branch()
        if branch is None or branch == self._main_branch():
            return None
        try:
            task_id = TaskId.parse(branch)
        except ids.IdError:
            return branch
        return None if branch == str(task_id).lower() else branch

    def own_ticket_branch(self, task_id: TaskId) -> str | None:
        if shutil.which("git") is None:
            return None  # Preserve the usual command-specific Git prerequisite errors.
        branch = self._current_branch()
        return branch if branch == str(task_id).lower() else None

    def find_for_show(self, task_id: TaskId) -> StoredTask:
        if (self.planning_branch() or self.own_ticket_branch(task_id)) and (
            draft := self._working_task(task_id)
        ) is not None:
            return draft
        try:
            return self.find(task_id)
        except SourceConflict as error:
            ref, copies = self._conflict_fallback(task_id, error)
            stored = self._stored_task(task_id, self._parse_source_copy(task_id, ref, copies))
            if stored is None:
                raise
            return replace(stored, conflict=error.summary)

    def find_for_path(self, task_id: TaskId) -> StoredTask:
        try:
            stored = self.find_for_show(task_id)
            if stored.conflict:
                self.find(task_id)
            return stored
        except SourceConflict as error:
            lines = [str(error)]
            files_by_ref = self._ref_files()
            for ref in error.refs:
                full_ref = next(
                    name
                    for name in (f"refs/heads/{ref}", f"refs/remotes/{ref}")
                    if name in files_by_ref
                )
                copies = self._ref_ticket_files(full_ref, task_id)
                lines.extend(f"{ref}:{path}" for path, _ in copies)
                if not copies:
                    lines.append(f"{ref}: no copy")
            raise ChittyError("\n".join(lines)) from error

    def source_conflict(
        self, task_id: TaskId
    ) -> tuple[SourceConflict, list[tuple[str, str]]] | None:
        try:
            self.find(task_id)
        except SourceConflict as error:
            base = subprocess.run(
                ["git", "merge-base", "--octopus", *error.refs],
                cwd=self.root,
                capture_output=True,
                text=True,
                check=False,
            )
            if base.returncode == 1:
                raise ChittyError(f"{error}; no common history") from error
            base.check_returncode()
            changes: list[tuple[str, str]] = []
            _, copies = self._conflict_fallback(task_id, error)
            context = copies[0][0].parts[1]
            for ref in error.refs:
                paths: list[str] = []
                for path in git.paths_between(self.root, base.stdout.strip(), ref):
                    parts = path.parts
                    if not (len(parts) == 3 or (len(parts) == 4 and parts[2] == ARCHIVE_DIR)):
                        continue
                    if parts[:2] != (BACKLOG_DIR, context):
                        continue
                    try:
                        changed_id, _ = ids.parse_filename(path.name)
                    except ids.IdError:
                        continue
                    if changed_id == task_id:
                        paths.append(f":(literal){path}")
                diff = ""
                if paths:
                    diff = subprocess.run(
                        [
                            "git",
                            "diff",
                            "--no-color",
                            "--no-ext-diff",
                            base.stdout.strip(),
                            ref,
                            "--",
                            *paths,
                        ],
                        cwd=self.root,
                        capture_output=True,
                        text=True,
                        check=True,
                    ).stdout
                changes.append((ref, diff))
            return error, changes
        return None

    def _planning_conflict_warnings(self, task_id: TaskId, branch: str) -> list[str]:
        tips = git.branch_tips(self.root)
        local_ref = f"refs/heads/{branch}"
        current = tips.get(local_ref)
        if current is None:
            raise ChittyError(f"planning branch {branch} has no committed tip")
        warnings: list[str] = []
        for ref, tip in sorted(tips.items()):
            remote_branch = ref.removeprefix("refs/remotes/").partition("/")[2]
            if ref == local_ref or (ref.startswith("refs/remotes/") and remote_branch == branch):
                continue
            base = git.common_ancestor(self.root, current, tip)
            if base is None or base == tip:
                continue
            changed: list[Path] = []
            for path in git.changed_paths(self.root, base, tip):
                parts = path.parts
                if not parts or parts[0] != BACKLOG_DIR:
                    continue
                if not (len(parts) == 3 or (len(parts) == 4 and parts[2] == ARCHIVE_DIR)):
                    continue
                try:
                    changed_id, _ = ids.parse_filename(path.name)
                except ids.IdError:
                    continue
                if changed_id == task_id:
                    changed.append(Path(path))
            if changed:
                copies = [
                    (path, content)
                    for path in changed
                    if (content := git.file_at(self.root, ref, path)) is not None
                ]
                source = self._parse_source_copy(task_id, ref, copies[:1])
                status = source.task.frontmatter.status if source else None
                warnings.append(branch_change_warning(task_id, ref, status))
        return warnings

    def _branch_task(self, task_id: TaskId, branch: str) -> tuple[StoredTask, list[str]]:
        draft = self._working_task(task_id)
        if draft is None:
            raise self._missing_task_error(
                task_id, f"no local draft for {task_id} in {self.root / BACKLOG_DIR}"
            )
        return draft, self._planning_conflict_warnings(task_id, branch)

    def run_warning(self, task_id: TaskId) -> str | None:
        if self.config.autocommit and shutil.which("git") is None:
            self._prepare_write()
        holder = locks.holder(self.root, str(task_id))
        if holder is None or holder["you"]:
            return None
        branch = str(task_id).lower()
        worktree = git.worktree_for_branch(self.root, branch)
        location = f" (worktree {worktree})" if worktree else ""
        actor = holder.get("actor") or f"pid {holder.get('pid', 'unknown')}"
        return (
            f"warning: {task_id} has runner {holder.get('mode', 'unknown')} "
            f"by {actor} on branch {branch}{location}"
        )

    def recall(self, task_id: TaskId, reason: str) -> bool:
        """Recall immediately or publish a request for the holder to apply."""
        if self._current_branch() != self._main_branch() or self.root != self._main_checkout():
            raise ChittyError("--recall must be run in the main checkout")
        if not reason.strip():
            raise ChittyError("--recall requires exactly one non-empty note")
        self._prepare_write()
        stored = self._working_task(task_id)
        if stored is None:
            raise ChittyError(f"{task_id} has no copy on main")
        if mark := recall.read_mark(self.root, str(task_id)):
            raise ChittyError(f"{task_id} already has a pending recall:\n{mark}")
        status = stored.task.frontmatter.status
        if status == "done":
            raise ChittyError(
                f"{task_id} has landed; revert its commit or add a ticket that replaces it"
            )
        if status == "dropped":
            raise ChittyError(f"cannot recall dropped ticket {task_id}")
        now = datetime.now(UTC)
        name = actor()
        # Validate the reason using the same rules as an ordinary note.
        stored.task.with_stamped_note([escape_literal_asterisks(reason)], now, name)
        common = recall.mark_path(self.root, str(task_id)).parent.parent
        held = locks.is_locked(self.root, str(task_id)) or locks.file_is_locked(
            common / "plan" / f"{task_id}.lock"
        )
        if held or self.source_of(task_id) not in (None, self._main_branch()):
            recall.write_mark(self.root, str(task_id), reason, name, now)
            return False
        task = Edit(status="planning", owner=name, notes=(reason,)).apply(stored.task, now, name)
        task = task.with_history(now, name, status, "planning")
        with self._all_or_nothing():
            change = self._save(stored, task)
            self._commit(replace(change, actor=name, previous_status=status), "edit")
        return True

    def edit_current(self, task_id: TaskId, edit: Edit) -> Change:
        if branch := self.planning_branch() or self.own_ticket_branch(task_id):
            return self.edit_planning(task_id, edit, branch)
        return self.edit(task_id, edit)

    def edit_planning(self, task_id: TaskId, edit: Edit, branch: str) -> Change:
        draft, warnings = self._branch_task(task_id, branch)
        self._prepare_write()
        if edit.is_empty():
            raise ChittyError("nothing to change")
        return self._edit_stored(draft, edit, tuple(warnings))

    def edit(self, task_id: TaskId, edit: Edit) -> Change:
        """Apply an edit. References in depends_on may be shorthand."""
        if branch := self.own_ticket_branch(task_id):
            return self.edit_planning(task_id, edit, branch)
        self._prepare_write()
        if edit.is_empty():
            raise ChittyError("nothing to change")
        holder = locks.holder(self.root, str(task_id))
        if self._current_branch() == self._main_branch():
            if holder and not holder["you"]:
                raise ChittyError(f"{task_id} is held by a run; use --recall to take it back")
            if self._is_repository():
                common = recall.mark_path(self.root, str(task_id)).parent.parent
                if actor() != "plan-loop" and locks.file_is_locked(
                    common / "plan" / f"{task_id}.lock"
                ):
                    raise ChittyError(
                        f"{task_id} is held by a planning session; use --recall to take it back"
                    )
        return self._edit_stored(self.find(task_id), edit)

    def record_cold_read(self, task_id: TaskId) -> Change:
        return self.edit_current(task_id, Edit(cold_read=True))

    def _validate_priority(self, priority: str) -> None:
        if not priority or priority not in self.config.priority_names:
            names = ", ".join(name for name in self.config.priority_names if name)
            raise ChittyError(f"priority {priority!r} is not configured; choose from {names}")

    def _edit_stored(
        self, stored: StoredTask, edit: Edit, warnings: tuple[str, ...] = ()
    ) -> Change:
        edit = replace(
            edit,
            add_labels=tuple(dict.fromkeys(map(parse_label, edit.add_labels))),
            rm_labels=tuple(dict.fromkeys(map(parse_label, edit.rm_labels))),
        )
        warnings += tuple(
            criterion_checkbox_warnings(
                [
                    *edit.add_criteria,
                    *(edit.replace_criteria or ()),
                    *(text for _, text in edit.set_criteria),
                ]
            )
        )
        if edit.priority:
            self._validate_priority(edit.priority)
        task_id = stored.id
        if edit.status in {"review", "done", "to-approve", "todo"} and (
            mark := recall.read_mark(self.root, str(task_id))
        ):
            raise ChittyError(
                f"{task_id} was recalled:\n{mark}\nYour work is kept; commit and stop."
            )
        releasing = edit.status == "to-plan" and any(
            note and note.strip() for note in (edit.note, *edit.notes)
        )
        edit_actor = "human" if edit.human else actor()
        if refusal := claim_refusal(str(task_id), stored.task, edit_actor, releasing):
            raise ChittyError(refusal)
        previous_status = stored.task.frontmatter.status
        if (
            edit.status == "done"
            and edit.status != previous_status
            and self.config.review
            and previous_status != "review"
        ):
            refusal = direct_done_refusal(
                previous_status,
                human=edit.human,
                owner=stored.task.frontmatter.owner,
                has_note=any(note and note.strip() for note in (edit.note, *edit.notes)),
                has_summary=bool(edit.summary and edit.summary.strip()),
                has_criteria=bool(
                    stored.task.criteria or edit.add_criteria or edit.replace_criteria
                ),
                has_branch=(
                    not edit.human
                    and previous_status == "backlog"
                    and git.has_branch_ref(self.root, str(task_id).lower())
                ),
                retry_landing=edit.retry_landing,
            )
            if refusal is not None:
                raise ChittyError(refusal)

        def require_clean() -> None:
            if uncommitted := git.uncommitted_paths(self.root):
                listed = ", ".join(f"`{path}`" for path in uncommitted)
                raise ChittyError(
                    f"cannot move {task_id} to {edit.status}; the worktree has "
                    f"uncommitted changes: {listed}. Commit or resolve them "
                    "before changing status"
                )

        leaving_doing = (
            previous_status == "doing"
            and edit.status is not None
            and edit.status not in ("doing", "review", "blocked")
            and not edit.skip_current_version
            and self._current_branch() == str(task_id).lower()
        )
        if leaving_doing:
            require_clean()
        entering_review = edit.status == "review" and previous_status != "review"
        if (
            entering_review
            and previous_status == "doing"
            and self._current_branch() == str(task_id).lower()
        ):
            transitions = [t for t in stored.task.timed_transitions() if t[2] == "doing"]
            if transitions and transitions[-1][1] == "review":
                failed_at = transitions[-1][0]
                result = subprocess.run(
                    ["git", "log", "--format=%at %s", f"{self._main_branch()}..HEAD"],
                    cwd=self.root,
                    check=True,
                    capture_output=True,
                    text=True,
                )
                commits = [
                    (int(timestamp), subject)
                    for timestamp, _, subject in (
                        line.partition(" ") for line in result.stdout.splitlines()
                    )
                ]
                if not has_fix_since(int(failed_at.timestamp()), commits):
                    timestamp = failed_at.strftime("%Y-%m-%dT%H:%M:%SZ")
                    raise ChittyError(
                        f"cannot move {task_id} to review: no commit since the failed review "
                        f"at {timestamp}; commit the fix first"
                    )
        passing_review = previous_status == "review" and edit.status == "done"
        if (
            (entering_review or passing_review)
            and (self.root / ".git").exists()
            and not edit.skip_current_version
        ):
            failed_check = False
            try:
                self._require_current_version(stored)

                require_clean()
                skip_check = (
                    entering_review
                    and self.config.check
                    and self.config.workflow == "runner"
                    and git.is_ancestor(self.root, "HEAD", self._main_branch())
                )
                if skip_check:
                    print(
                        f"skipped check: HEAD is already on {self._main_branch()}", file=sys.stderr
                    )
                if entering_review and self.config.check and not skip_check:
                    if format_command := self.config.format_command:
                        try:
                            status = commands.run_logged(
                                "format", format_command, self.root, self.config.command_timeout
                            )
                        except commands.CommandTimedOut as error:
                            raise ChittyError(
                                f"cannot move {task_id} to review; format command "
                                f"{format_command}: {error}"
                            ) from error
                        except FileNotFoundError as error:
                            raise ChittyError(
                                f"cannot move {task_id} to review; format command not found: "
                                f"{format_command}"
                            ) from error
                        if status:
                            raise ChittyError(
                                f"cannot move {task_id} to review; format command {format_command} "
                                f"failed with status {status}; output in `.chitty/check.log`"
                            )
                        commands.run_git(self.root, "add", "-u")
                        if commands.run_git(self.root, "diff", "--cached", "--name-only"):
                            commands.run_git(
                                self.root, "commit", "-m", f"Format with `{format_command}`"
                            )
                            stored = self.find(task_id)
                    command = self.config.check
                    print(
                        f"running check {command} before review (output in .chitty/check.log)",
                        file=sys.stderr,
                    )
                    start = time.monotonic()
                    try:
                        status = commands.run_logged(
                            "check", command, self.root, self.config.command_timeout
                        )
                    except commands.CommandTimedOut as error:
                        raise ChittyError(f"cannot move {task_id} to review; {error}") from error
                    except FileNotFoundError as error:
                        raise ChittyError(
                            f"cannot move {task_id} to review; check command not found: {command}"
                        ) from error
                    print(f"check finished in {int(time.monotonic() - start)}s", file=sys.stderr)
                    if status:
                        failed_check = True
                        raise ChittyError(
                            f"cannot move {task_id} to review; check failed with status {status}; "
                            "output in `.chitty/check.log`"
                        )
                    if uncommitted := git.uncommitted_paths(self.root):
                        listed = ", ".join(f"`{path}`" for path in uncommitted)
                        message = (
                            f"cannot move {task_id} to review; the check command changed files: "
                            f"{listed}. They are probably unformatted or generated on main; "
                            "fix them there."
                        )
                        if not self.config.format_command:
                            message += (
                                " If a formatter changed them, set `format_command` in the main "
                                "checkout's Chitty configuration; Chitty then formats and commits "
                                "before the check."
                            )
                        raise ChittyError(message)
                    self._require_current_version(stored)
            except ChittyError as error:
                message = str(error)
                if not message.endswith("."):
                    message += "."
                message += " Nothing from this edit was saved."
                if failed_check and self.config.setup:
                    message += (
                        f" If this worktree was never set up, run `{self.config.setup}` first."
                    )
                raise ChittyError(message) from error
        if edit.replace_in_description:
            if edit.description is not None:
                raise ChittyError("--replace-in-description cannot be combined with --description")
            if any(not old for old, _ in edit.replace_in_description):
                raise ChittyError("--replace-in-description OLD cannot be empty")
            replace_pairs(stored.task.section(DESCRIPTION) or "", edit.replace_in_description)
        if edit.status is not None and edit.status != previous_status and edit.owner is None:
            labels = _update_list(
                stored.task.frontmatter.labels, edit.add_labels, edit.rm_labels, "label"
            )
            owner = label_owner(labels, edit.status, self.config.label_owners)
            if owner is not None:
                edit = replace(edit, owner=owner)
        edit = check_edit(stored.task, edit, edit_actor, str(task_id))
        edit = replace(
            edit,
            depends_on=self._references(edit.depends_on),
            rm_depends_on=self._references(edit.rm_depends_on),
        )
        now = datetime.now(UTC)
        try:
            task = edit.apply(stored.task, now, edit_actor)
        except TaskError as error:
            if "owner" in str(error):
                raise TaskError(f"{task_id}: {error}") from error
            raise
        if task.frontmatter.status == "dropped":
            if previous_status == "done":
                raise ChittyError(f"{task_id} is done; it cannot be dropped")
            if not (task.section(SUMMARY) or "").strip():
                raise ChittyError(f"dropping {task_id} needs a --summary saying why")
        # Explicit events and cold reads are recorded even without other changes.
        action = (
            _history_action(edit)
            if edit.cold_read or edit.event or task.render() != stored.task.render()
            else None
        )
        actor_name = None
        if edit.status is not None and edit.status != stored.task.frontmatter.status or action:
            actor_name = edit_actor
            if action:
                task = task.with_history_event(now, actor_name, action)
            if edit.status is not None and edit.status != stored.task.frontmatter.status:
                task = task.with_history(now, actor_name, previous_status, edit.status)
        with self._all_or_nothing():
            change = replace(
                self._save(stored, task, allow_stale=edit.skip_current_version),
                actor=actor_name,
                previous_status=previous_status,
                warnings=warnings,
            )
            return self._commit(change, "edit")

    def _save(self, stored: StoredTask, task: Task, *, allow_stale: bool = False) -> Change:
        """Write an edited task; touches nothing if the content is unchanged."""
        # Guard every shared-store write so CLI and MCP cannot fork a task differently.
        if not allow_stale:
            self._require_current_version(stored)
        if task.frontmatter.depends_on != stored.task.frontmatter.depends_on:
            self.check_dependencies(task.frontmatter.depends_on)
        path = stored.path
        working = self._working_ticket_files(stored.id) if allow_stale else []
        original = self.root / working[0][0] if working else path
        if original != path:
            git.move(self.root, original, path)
            self._invalidate()
        if task.frontmatter.title != stored.task.frontmatter.title:
            target = path.with_name(ids.filename(stored.id, ids.slugify(task.frontmatter.title)))
            if target != path:
                if target.exists():
                    raise ChittyError(f"cannot rename {path} to {target}: destination exists")
                git.move(self.root, path, target)
                self._invalidate()
                path = target
        updated = StoredTask(stored.id, stored.context, path, stored.archived, task)
        if task.render() == stored.task.render() and original == path:
            return Change(updated, (), ())
        self._write(path, task.render())
        paths = (original, path) if original != path else (path,)
        return Change(updated, paths, (updated,))

    def new_id(self, context: Context) -> tuple[TaskId, bool]:
        """Choose an ID appropriate to the context and current Git checkout."""
        if self._is_repository():
            main_branch = self._main_branch()
            if self._current_branch() != main_branch:
                if not git.has_branch_ref(self.root, main_branch):
                    raise ChittyError(
                        f"main branch {main_branch!r} has no ref; "
                        "configure main_branch in chitty.toml"
                    )
                used = {
                    task_id.number
                    for task_id in self.ticket_ids()
                    if task_id.prefix == context.prefix and isinstance(task_id.number, str)
                }
                for _ in range(RANDOM_ID_ATTEMPTS):
                    task_id = TaskId(context.prefix, ids.provisional_suffix(_provisional_draw))
                    if task_id.number not in used:
                        return task_id, True
                raise ChittyError(
                    f"no unused provisional ID in context {context.name} "
                    f"after {RANDOM_ID_ATTEMPTS} attempts"
                )
        return TaskId(context.prefix, self.next_number(context)), False

    def _prepare_renumbering(
        self, mapping: dict[TaskId, TaskId], writable: tuple[StoredTask, ...]
    ) -> list[tuple[StoredTask, Task, Path]]:
        result: list[tuple[StoredTask, Task, Path]] = []
        for stored in writable:
            final = rewrite_task(stored.task, mapping)
            if stored.id in mapping:
                final = final.with_field("provisional", None).with_field(
                    "moved_from", str(stored.id)
                )
                final = final.with_history_event(
                    datetime.now(UTC), actor(), f"renumbered from {stored.id}"
                )
            final_id = mapping.get(stored.id, stored.id)
            path = stored.path
            if final_id != stored.id or final.frontmatter.title != stored.task.frontmatter.title:
                path = path.with_name(ids.filename(final_id, ids.slugify(final.frontmatter.title)))
            if final.render() != stored.task.render() or path != stored.path:
                result.append((stored, final, path))
        return result

    def _plan_provisional_renumbering(
        self, candidates: tuple[TaskId, ...] | None
    ) -> tuple[dict[TaskId, TaskId], tuple[StoredTask, ...], tuple[str, ...], tuple[str, ...]]:
        """Select writable disk tickets and allocate fresh sequential IDs without writing."""
        self._require_renumber_main()
        main_ref = None
        if self._is_repository():
            branch = git.current_branch(self.root)
            main = self._main_branch()
            if branch != main:
                main_ref = f"refs/heads/{main}"
        disk_paths: list[Path] = []
        disk_entries: list[tuple[Context, Path, bool]] = []
        writable: list[StoredTask] = []
        selected: list[TaskId] = []
        for context in self.discovered_contexts():
            for archived in (False, True):
                for path in self._files(context, archived):
                    disk_paths.append(path)
                    disk_entries.append((context, path, archived))
                    if context.name not in self.config.contexts:
                        continue
                    task_id, _ = ids.parse_filename(path.name)
                    if self.source_of(task_id) is not None:
                        continue
                    stored = self._load(context, path, archived)
                    writable.append(stored)
                    if candidates is None:
                        if (
                            stored.task.frontmatter.provisional
                            and stored.task.frontmatter.status in RENUMBERABLE_STATUSES
                            and (main_ref is None or not self._ref_ticket_files(main_ref, task_id))
                        ):
                            selected.append(task_id)
                    elif task_id in candidates:
                        status = stored.task.frontmatter.status
                        if status not in RENUMBERABLE_STATUSES:
                            raise ChittyError(
                                f"cannot renumber {task_id}: status {status}; "
                                "only tickets before `doing` are renumbered"
                            )
                        selected.append(task_id)
        if not selected:
            return {}, (), (), ()

        seen: dict[TaskId, Path] = {}
        candidate_ids = set(selected)
        for path in disk_paths:
            task_id, _ = ids.parse_filename(path.name)
            if task_id in candidate_ids:
                if task_id in seen:
                    raise ChittyError(
                        f"{task_id} is used by more than one file: {seen[task_id]}, {path}"
                    )
                seen[task_id] = path

        used = {context.prefix: self._used_numbers(context) for context in self.contexts()}
        self._reserve_numbers(used, self.ticket_ids())
        avoid: dict[str, set[int]] = {prefix: set() for prefix in used}
        mentions: dict[TaskId, set[TaskId]] = {}
        for path in disk_paths:
            owner, _ = ids.parse_filename(path.name)
            references = ids.ticket_references(path.read_text(), used.keys(), foreign=())
            self._reserve_numbers(avoid, references)
            for reference in references:
                if isinstance(reference.number, int):
                    mentions.setdefault(reference, set()).add(owner)
        mapping = plan_renumbering(used, selected, avoid=avoid)
        links = self._untouched_disk_links(disk_entries, {item.path for item in writable}, mapping)
        links.extend(self._ref_links(mapping))
        if links and candidates is not None:
            raise ChittyError(f"cannot renumber {links[0][1]}")
        blocked: dict[TaskId, str] = {}
        for old, message in links:
            blocked.setdefault(old, message)
        skipped = tuple(blocked[old] for old in sorted(blocked))
        if blocked:
            mapping = plan_renumbering(
                used, [old for old in selected if old not in blocked], avoid=avoid
            )
        messages = tuple(
            f"{prefix}-{number}: mentioned in "
            + ", ".join(
                sorted(
                    {str(mapping.get(owner, owner)) for owner in mentions[TaskId(prefix, number)]}
                )
            )
            for prefix, numbers in sorted(passed_over(used, avoid, mapping).items())
            for number in numbers
        )
        return mapping, tuple(writable), skipped, messages

    @staticmethod
    def _blocking_links(
        stored: StoredTask, mapping: dict[TaskId, TaskId]
    ) -> list[tuple[TaskId, str]]:
        remaining = dict(mapping)
        result: list[tuple[TaskId, str]] = []
        while (link := blocking_link(stored.task.frontmatter, remaining)) is not None:
            old, field = link
            result.append((old, f"{old}: {stored.id} links to it in {field}"))
            del remaining[old]
        return result

    def _untouched_disk_links(
        self,
        entries: list[tuple[Context, Path, bool]],
        writable: set[Path],
        mapping: dict[TaskId, TaskId],
    ) -> list[tuple[TaskId, str]]:
        result: list[tuple[TaskId, str]] = []
        for context, path, archived in entries:
            if path not in writable:
                result.extend(self._blocking_links(self._load(context, path, archived), mapping))
        return result

    def _ref_links(self, mapping: dict[TaskId, TaskId]) -> list[tuple[TaskId, str]]:
        result: list[tuple[TaskId, str]] = []
        for task_id in sorted(self.ticket_ids()):
            if self.source_of(task_id) is None:
                continue
            stored = self.lookup(task_id)
            if stored is not None:
                result.extend(self._blocking_links(stored, mapping))
        return result

    @staticmethod
    def _reserve_numbers(used: dict[str, set[int]], references: Iterable[TaskId]) -> None:
        for task_id in references:
            if task_id.prefix in used and isinstance(task_id.number, int):
                used[task_id.prefix].add(task_id.number)

    def _used_numbers(self, context: Context) -> set[int]:
        numbers = {
            number
            for archived in (False, True)
            for p in self._files(context, archived)
            if (task_id := ids.parse_filename(p.name)[0]).prefix == context.prefix
            if isinstance(number := task_id.number, int)
        }
        if self.config.archive == "delete":
            numbers.update(self._deleted_numbers(context))
        return numbers

    def next_number(self, context: Context) -> int:
        used = self._used_numbers(context)
        if self._is_repository() and self._current_branch() != self._main_branch():
            raise ChittyError("sequential ticket numbers can only be allocated on main")
        return ids.next_number(used)

    def archive_current(self, task_id: TaskId) -> Change:
        branch = self.planning_branch() or self.own_ticket_branch(task_id)
        if branch is None:
            return self.archive(task_id)
        if self.config.archive == "delete":
            raise ChittyError('archiving on a branch needs archive = "move"')
        stored, warnings = self._branch_task(task_id, branch)
        self._prepare_write()
        with self._all_or_nothing():
            change = replace(self._set_archived(stored, True), warnings=tuple(warnings))
            return self._commit(change, "archive")

    def archive(self, task_id: TaskId) -> Change:
        self._prepare_write()
        with self._all_or_nothing():
            change = self._archive(task_id)
            return self._commit(change, "delete" if self.config.archive == "delete" else "archive")

    def _require_renumber_main(self) -> None:
        if self._is_repository():
            branch = git.current_branch(self.root)
            main = self._main_branch()
            if branch != main and not git.is_ancestor(self.root, main, "HEAD"):
                raise ProvisionalOffMain(
                    f"rebase onto {main} first; current branch is {branch or 'detached HEAD'}"
                )

    def renumber_all(self) -> tuple[ProvisionalRenumbering, tuple[tuple[str, StoredTask], ...]]:
        self._require_renumber_main()
        changes: list[Change] = []
        references: dict[tuple[str, Path], StoredTask] = {}
        for context in self.discovered_contexts():
            groups: dict[TaskId, list[StoredTask]] = {}
            for archived in (False, True):
                for path in self._files(context, archived):
                    stored = self._load(context, path, archived)
                    groups.setdefault(stored.id, []).append(stored)
            for task_id, group in groups.items():
                if len(group) < 2:
                    continue

                def key(stored: StoredTask) -> tuple[str, Path]:
                    history = stored.task.section(HISTORY) or ""
                    dates = [
                        (match.group("timestamp") or match.group("date") + "T00:00:00Z")
                        for line in history.splitlines()
                        if (match := HISTORY_LINE_RE.fullmatch(line))
                    ]
                    return min(dates, default="9999"), stored.path

                for stored in sorted(group, key=key)[1:]:
                    change, found, _ = self.renumber(stored.path)
                    changes.append(change)
                    for reference in found:
                        references[(str(task_id), reference.path)] = reference
        provisional = self.renumber_provisional()
        changes.extend(provisional.changes)
        return (
            ProvisionalRenumbering(tuple(changes), provisional.skipped, provisional.passed_over),
            tuple((old, task) for (old, _), task in references.items()),
        )

    def renumber_provisional(self) -> ProvisionalRenumbering:
        return self._renumber_candidates(None)

    def _renumber_candidates(self, candidates: tuple[TaskId, ...] | None) -> ProvisionalRenumbering:
        mapping, writable, skipped, messages = self._plan_provisional_renumbering(candidates)
        if not mapping:
            return ProvisionalRenumbering((), skipped, messages)
        self._prepare_write()
        prepared = self._prepare_renumbering(mapping, writable)
        with self._all_or_nothing():
            for _, task, path in prepared:
                self._write(path, task.render())
            for old, _, path in prepared:
                if old.path != path:
                    old.path.unlink()
            self._invalidate()
            final = tuple(
                StoredTask(mapping.get(old.id, old.id), old.context, path, old.archived, task)
                for old, task, path in prepared
            )
            changes = tuple(
                Change(task, (old.path, path) if old.path != path else (path,), (task,))
                for (old, _, path), task in zip(prepared, final, strict=True)
                if old.id in mapping
            )
            paths = tuple(
                p
                for old, _, path in prepared
                for p in ((old.path, path) if old.path != path else (path,))
            )
            verb = "renumber" if candidates is not None else "renumber provisional tickets"
            self._commit(Change(changes[0].task, paths, final), verb)
            return ProvisionalRenumbering(changes, skipped, messages)

    def archive_done(self) -> tuple[Change, ...]:
        """Archive every non-archived done task in one finalization."""
        self._prepare_write()
        with self._all_or_nothing():
            tasks = [
                task
                for context in self.discovered_contexts()
                for task in self.tasks(context, "active")
            ]
            for task in tasks:
                if task.conflict is not None:
                    raise SourceConflict(
                        task.conflict, f"resolve it before archiving (see `chitty show {task.id}`)"
                    )
            changes = tuple(
                self._archive(task.id) for task in tasks if task.task.frontmatter.status == "done"
            )
            if changes:
                paths = tuple(path for change in changes for path in change.paths)
                verb = "delete" if self.config.archive == "delete" else "archive"
                tasks = _unique_tasks(tuple(task for change in changes for task in change.tasks))
                self._commit(Change(changes[-1].task, paths, tasks), f"{verb} done tasks")
            return changes

    def _archive(self, task_id: TaskId) -> Change:
        if self.config.archive == "move":
            stored = self.find(task_id)
            self._require_current_version(stored)
            return self._set_archived(stored, True)
        return self._delete_done(task_id)

    def _deleted_numbers(self, context: Context) -> list[int]:
        numbers: list[int] = []
        directory = Path(BACKLOG_DIR) / context.name
        for path in git.deleted_paths(self.root):
            try:
                task_id, _ = ids.parse_filename(path.name)
            except ids.IdError:
                continue
            if (
                task_id.prefix == context.prefix
                and directory in path.parents
                and isinstance(task_id.number, int)
            ):
                numbers.append(task_id.number)
        return numbers

    def _delete_done(self, task_id: TaskId) -> Change:
        stored = self.find(task_id)
        self._require_current_version(stored)
        self._refuse_archiving_dropped(stored)
        if stored.task.frontmatter.status != "done":
            raise ChittyError(f"{task_id} is not done and cannot be deleted")
        paths: list[Path] = []
        changes: list[Change] = []
        for other in self.all_tasks():
            if other.id == task_id:
                continue
            task = other.task
            if str(task_id) in task.frontmatter.depends_on:
                references = [item for item in task.frontmatter.depends_on if item != str(task_id)]
                task = task.with_field("depends_on", references)
            change = self._save(other, task)
            paths += change.paths
            changes.append(change)
        stored.path.unlink()
        tasks = _unique_tasks((stored, *(task for change in changes for task in change.tasks)))
        return Change(stored, (*paths, stored.path), tasks)

    def restore(self, task_id: TaskId) -> Change:
        self._prepare_write()
        with self._all_or_nothing():
            stored = self.find(task_id)
            self._require_current_version(stored)
            return self._commit(self._set_archived(stored, False), "restore")

    def renumber_target(self, text: str) -> Path:
        """Resolve an ID to its one local file, or leave a path unchanged."""
        if "/" in text:
            return Path(text)
        try:
            task_id = self.resolve(text)
        except ids.IdError:
            return Path(text)
        matches = [
            path
            for context in self.contexts()
            if task_id.prefix in context.prefixes
            for archived in (False, True)
            for path in self._files(context, archived)
            if ids.parse_filename(path.name)[0] == task_id
        ]
        if not matches:
            raise ChittyError(f"no task {task_id}")
        if len(matches) > 1:
            paths = ", ".join(str(path) for path in matches)
            raise ChittyError(f"{task_id} is used by more than one file: {paths}; pass one path")
        return matches[0]

    def renumber(self, path: Path) -> tuple[Change, tuple[StoredTask, ...], tuple[str, ...]]:
        """Renumber a file, rewriting references unless its ID is shared.

        Scan finds files sharing an ID, which lookup collapses. References to a
        shared ID are ambiguous, so tickets naming it are returned for review.
        """
        context, archived, found = self._locate_task_file(path.resolve())
        directory = context.archive_directory if archived else context.directory
        stored = self._load(context, found, archived)
        task_id = stored.id
        others = [
            other
            for other_archived in (False, True)
            for other in self._files(context, other_archived)
            if other != found and ids.parse_filename(other.name)[0] == task_id
        ]
        if not others:
            result = self._renumber_candidates((task_id,))
            if not result.changes:
                raise ChittyError(f"cannot renumber {task_id}: ticket is not writable")
            return result.changes[0], (), result.passed_over
        # Refuse before preparing the write, so a refused renumber changes nothing.
        self._prepare_write()
        new_id, provisional = self.new_id(context)
        task = stored.task.with_field("provisional", True if provisional else None)
        with self._all_or_nothing():
            renumbered = self._relocate(stored, new_id, context, directory, task)
            change = self._commit(
                Change(renumbered, (stored.path, renumbered.path), (renumbered,)), "renumber"
            )
            old = str(task_id)
            references = tuple(
                other
                for other in self.all_tasks()
                if other.id != new_id and old in other.task.frontmatter.depends_on
            )
            return change, references, ()

    def _locate_task_file(self, path: Path) -> tuple[Context, bool, Path]:
        """The context, archive flag and scanned path of a task file, without collapsing IDs."""
        for context in self.discovered_contexts():
            for archived in (False, True):
                for candidate, problem in scan(context, archived, allow_any_prefix=True):
                    if candidate.resolve() != path:
                        continue
                    if problem:
                        raise ChittyError(f"{path}: {problem}")
                    return context, archived, candidate
        raise ChittyError(f"{path} is not a task file in a context of this repository")

    def _relocate(
        self, stored: StoredTask, new_id: TaskId, context: Context, directory: Path, task: Task
    ) -> StoredTask:
        """Write a task under a new ID, recording its old one, and remove the old file."""
        new_path = directory / ids.filename(new_id, stored.slug)
        task = task.with_field("moved_from", str(stored.id))
        self._write(new_path, task.render())
        stored.path.unlink()
        self._invalidate()
        return StoredTask(new_id, context.name, new_path, stored.archived, task)

    # -- helpers ---------------------------------------------------------

    def finalize(self, change: Change, verb: str) -> Change:
        """Run fix, formatting and at most one autocommit for batched writes."""
        self._prepare_write()
        return self._commit(change, verb)

    def _commit(self, change: Change, verb: str) -> Change:
        if not change.paths:
            return change
        existing = [path for path in change.paths if path.exists()]
        status = change.task.task.frontmatter.status
        checked_move = (
            change.previous_status is not None
            and change.previous_status != status
            and status in {"cold-read", "to-approve", "todo"}
        )
        if self.config.autoformat or self.config.autocommit or checked_move:
            # check imports store for scan and domain types, so this intentional
            # local import keeps the dependency one-directional at module load.
            from chitty.check import check, errors, fix

            directories = tuple(
                context.directory.resolve() for context in self.discovered_contexts()
            )
            task_paths = [
                path
                for path in existing
                if any(path.resolve().is_relative_to(directory) for directory in directories)
            ]
            # The task file is temporarily dirty until its autocommit below;
            # validate content here, but leave worktree cleanliness and the Git history
            # scan to `chitty check`.
            if task_paths:
                if self.config.autoformat or self.config.autocommit:
                    _, problems = fix(
                        self, self.discovered_contexts(), task_paths, include_worktree_state=False
                    )
                else:
                    problems = check(
                        self, self.discovered_contexts(), task_paths, include_worktree_state=False
                    )
                if blocking := errors(problems):
                    details = "\n".join(str(problem) for problem in blocking)
                    raise ChittyError(
                        f"cannot finalize task write with unresolved problems:\n{details}"
                    )
                if checked_move:
                    change = replace(
                        change,
                        warnings=change.warnings
                        + tuple(
                            str(problem) for problem in problems if problem.severity != "error"
                        ),
                    )
        if self.config.autoformat:
            formatter.run(self.root, self.config.autoformat, existing)
        if self.config.autocommit:
            title = change.task.task.frontmatter.title
            message = f"chitty: {verb} {change.task.id} {title}"
            trailers = "\n".join(f"Task: {task.id}" for task in change.tasks)
            git.commit(self.root, change.paths, f"{message}\n\n{trailers}")
            if self._current_branch() == self._main_branch():
                from chitty.request_tracking import record_changed_tickets

                record_changed_tickets(
                    self.root, (PurePosixPath(path.relative_to(self.root)) for path in change.paths)
                )
        self._invalidate()
        return change

    def _references(self, references: Sequence[str]) -> list[str]:
        return [
            str(TaskId.parse(reference))
            if reference.upper().startswith("REQ-")
            else str(self.resolve(reference))
            for reference in dict.fromkeys(references)
        ]

    @staticmethod
    def _refuse_archiving_dropped(stored: StoredTask) -> None:
        if stored.task.frontmatter.status == "dropped":
            raise ChittyError(
                f"{stored.id} is dropped; dropped tickets are kept visible and cannot be archived"
            )

    def _set_archived(self, stored: StoredTask, archived: bool) -> Change:
        task_id = stored.id
        if refusal := claim_refusal(str(task_id), stored.task, actor(), False):
            raise ChittyError(refusal)
        if archived:
            self._refuse_archiving_dropped(stored)
        if stored.archived == archived:
            state = "archived" if archived else "not archived"
            raise ChittyError(f"{task_id} is already {state}")
        context = self.context_of(task_id)
        directory = context.archive_directory if archived else context.directory
        new_path = directory / stored.path.name
        directory.mkdir(parents=True, exist_ok=True)
        state = "archived" if archived else stored.task.frontmatter.status
        previous = stored.task.frontmatter.status if archived else "archived"
        actor_name = actor()
        task = stored.task.with_history(datetime.now(UTC), actor_name, previous, state)
        stored.path.rename(new_path)
        self._invalidate()
        self._write(new_path, task.render())
        moved = StoredTask(stored.id, stored.context, new_path, archived, task)
        return Change(moved, (stored.path, new_path), (moved,), actor_name)

    def _require_current_version(self, stored: StoredTask) -> None:
        branch = stored.branch
        if branch is None or branch == self._current_branch():
            return
        own = str(stored.id).lower()
        if self._current_branch() == own and branch == self._main_branch():
            main_ref = f"refs/heads/{branch}"
            own_ref = f"refs/heads/{own}"
            paths = sorted(
                {
                    path
                    for ref in (main_ref, own_ref)
                    for path, _ in self._ref_ticket_files(ref, stored.id)
                }
            )
            if not git.changed_since_split(self.root, main_ref, own_ref, paths):
                return
        worktree = git.worktree_for_branch(self.root, branch)
        if worktree is not None:
            instruction = f"run Chitty in worktree {worktree}"
        elif git.has_local_branch(self.root, branch):
            instruction = f"run `git switch {branch}` first"
        else:
            instruction = f"run `git switch --track {branch}` first"
        raise ChittyError(
            f"{stored.id}'s latest committed version is on branch {branch}; {instruction}"
        )

    def _files(self, context: Context, archived: bool) -> list[Path]:
        files: list[Path] = []
        for path, problem in scan(context, archived, allow_any_prefix=True):
            if problem:
                raise ChittyError(f"{path}: {problem}")
            files.append(path)
        return files

    def _load(self, context: Context, path: Path, archived: bool) -> StoredTask:
        task_id, _ = ids.parse_filename(path.name)
        try:
            task = parse(path.read_text())
        except TaskError as error:
            raise ChittyError(f"{path}: {error}") from None
        return StoredTask(task_id, context.name, path, archived, task)

    def _write(self, path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        self._invalidate()


VERDICT_LINE_RE = re.compile(r"^(\d+): (pass|fail) - (\S.*)$")
VERDICT_NEAR_MISS_RE = re.compile(r"^\s*([-*] )?\d+\b")
DEFECT_LINE_RE = re.compile(r"^defect: fail - (\S.*)$")
UNBLOCK_CLEAR_OWNER_STATUSES = frozenset(
    {"backlog", "to-plan", "planning", "cold-read", "to-approve", "todo", "doing", "review"}
)


def check_edit(task: Task, edit: Edit, reviewer: str, task_id: str = "the task") -> Edit:
    """Validate an edit that depends only on the current task and its actor."""
    previous_status = task.frontmatter.status
    if edit.set_notes is not None and (edit.note is not None or edit.notes):
        raise ChittyError("--set-notes cannot be combined with --note or --note-file")
    if edit.set_notes is not None and edit.rm_notes:
        raise ChittyError("--set-notes cannot be combined with --rm-note")
    if previous_status == "review" and edit.set_notes is not None:
        raise ChittyError("--set-notes is not allowed while a task is in review")
    if previous_status == "review" and edit.rm_notes:
        raise ChittyError("--rm-note is not allowed while a task is in review")
    if edit.replace_criteria is not None:
        if previous_status == "review":
            raise ChittyError(
                "## Acceptance Criteria in --sections-file is not allowed while a task is in review"
            )
        for criteria, option in (
            (edit.rm_criteria, "--rm-ac"),
            (edit.set_criteria, "--set-ac"),
            (edit.check, "--check"),
            (edit.uncheck, "--uncheck"),
        ):
            if criteria:
                raise ChittyError(
                    f"## Acceptance Criteria in --sections-file cannot be combined with {option}"
                )
    if previous_status == "review":
        for criteria, option in (
            (edit.add_criteria, "--ac"),
            (edit.rm_criteria, "--rm-ac"),
            (edit.set_criteria, "--set-ac"),
        ):
            if criteria:
                raise ChittyError(f"{option} is not allowed while a task is in review")
    if edit.status == "blocked" and not (edit.note or edit.notes):
        raise ChittyError("setting status blocked requires --note with the reason" + SAME_COMMAND)
    if previous_status in {"doing", "review"} and edit.status == "planning":
        raise ChittyError(f"return {task_id} to `to-plan`; `planning` means a planner has taken it")
    if (
        previous_status in {"cold-read", "to-approve", "todo"}
        and edit.status == "planning"
        and reviewer != "human"
    ):
        for when, planner, _, status in reversed(task.attributed_transitions()):
            if status == "planning":
                if planner != reviewer:
                    timestamp = when.strftime("%Y-%m-%dT%H:%M:%SZ")
                    raise ChittyError(
                        f"{task_id} was claimed for planning by {planner} at {timestamp}; "
                        f"to re-plan, run chitty edit {task_id} -s to-plan --note <reason>, "
                        "then claim it"
                    )
                break
    returning_to_planning = previous_status in {"doing", "review"} and edit.status == "to-plan"
    if returning_to_planning and not any(
        note and note.strip() for note in (edit.note, *edit.notes)
    ):
        raise ChittyError(
            f"moving {previous_status} → to-plan requires --note with the reason" + SAME_COMMAND
        )
    is_review_transition = previous_status == "review" and edit.status in {
        "doing",
        "done",
        "to-plan",
    }
    if edit.status == "doing" and is_review_transition and not (edit.note or edit.notes):
        raise ChittyError("moving review → doing requires --note with the reason" + SAME_COMMAND)
    if (
        edit.status == "done"
        and previous_status == "review"
        and not any(note.startswith("Reviewed:") for note in (edit.note, *edit.notes) if note)
    ):
        raise ChittyError("moving review → done requires --note starting 'Reviewed:'")
    withdrawal = (
        is_review_transition and edit.status == "doing" and task.review_submitter() == reviewer
    )
    if is_review_transition and not withdrawal and not edit.skip_verdicts:
        _validate_review_verdict(task, edit)
    if edit.override_review_independence and not is_review_transition:
        raise ChittyError("--override-review-independence only applies to review transitions")
    if is_review_transition and not withdrawal:
        work = task.review_work(reviewer)
        if work and not edit.override_review_independence:
            raise ChittyError(
                f"{reviewer} cannot review this task: {', '.join(dict.fromkeys(work))}; "
                "a subagent counts as its parent session, so treat this review as a self-check "
                "and leave the ticket in review for a different session"
            )
    if (
        previous_status == "blocked"
        and task.frontmatter.owner == "human"
        and edit.owner is None
        and edit.status in UNBLOCK_CLEAR_OWNER_STATUSES
    ):
        return replace(edit, owner="")
    if edit.status == "review" and previous_status != "review" and edit.owner is None:
        return replace(edit, owner="")
    if edit.status == "doing" and previous_status in {"review", "done"}:
        return _escalate_repeated_failure(task, edit)
    if returning_to_planning:
        returns = _count_since_block(
            task,
            {
                ("doing", "planning"),
                ("review", "planning"),
                ("doing", "to-plan"),
                ("review", "to-plan"),
            },
        )
        if returns >= PLANNING_RETURN_LIMIT:
            reason = (
                f"Escalated to human review: returned to planning {returns} times. "
                "A human should decide how to proceed, then unblock it."
            )
            return _escalate(edit, reason, f"Returned to planning {returns} times")
        return replace(edit, owner="")
    return edit


def _validate_review_verdict(task: Task, edit: Edit) -> None:
    """Require one pass/fail verdict line for every acceptance criterion."""
    criterion_count = len(task.criteria)
    if not criterion_count:
        return

    lines = [line for note in (edit.note, *edit.notes) if note for line in note.splitlines()]
    verdicts = [
        (int(match.group(1)), match.group(2))
        for line in lines
        if (match := VERDICT_LINE_RE.fullmatch(line))
    ]
    numbers = [number for number, _ in verdicts]
    expected = set(range(1, criterion_count + 1))
    counts = {number: numbers.count(number) for number in set(numbers)}
    missing = sorted(expected - set(numbers))
    duplicated = sorted(number for number, count in counts.items() if count > 1)
    out_of_range = sorted(number for number in set(numbers) if number not in expected)
    problems: list[str] = []
    if missing:
        problems.append(f"missing {', '.join(map(str, missing))}")
    if duplicated:
        problems.append(f"duplicated {', '.join(map(str, duplicated))}")
    if out_of_range:
        problems.append(f"out-of-range {', '.join(map(str, out_of_range))}")
    if problems:
        near_misses = [
            line
            for line in lines
            if VERDICT_NEAR_MISS_RE.match(line) and not VERDICT_LINE_RE.fullmatch(line)
        ]
        message = (
            "Review verdicts: "
            + "; ".join(problems)
            + f". Write one line per criterion, numbered 1 to {criterion_count}, "
            "for example: 1: pass - <evidence>"
        )
        if near_misses:
            message += ". Lines not recognised as verdicts: " + ", ".join(map(repr, near_misses))
        raise ChittyError(message)

    has_failure = any(verdict == "fail" for _, verdict in verdicts) or any(
        DEFECT_LINE_RE.fullmatch(line) for line in lines
    )
    if edit.status == "done" and has_failure:
        raise ChittyError("moving review → done requires every verdict to be pass")
    if edit.status in {"doing", "to-plan"} and not has_failure:
        raise ChittyError(
            f"moving review → {edit.status} requires at least one fail verdict "
            "or defect: fail - <reason>"
        )


def _escalate_repeated_failure(task: Task, edit: Edit) -> Edit:
    """Turn the limit-th failed review since the last block into a block for a human."""
    failures = _count_since_block(task, {("review", "doing"), ("done", "doing")})
    if failures < REVIEW_FAILURE_LIMIT:
        return edit
    reason = (
        f"Escalated to human review: failed review {failures} times. "
        "A human should decide how to proceed, then unblock it."
    )
    return _escalate(edit, reason, f"Failed review {failures} times")


def _count_since_block(task: Task, transitions: set[tuple[str, str]]) -> int:
    count = 1
    for old, new in reversed(task.transitions()):
        if new == "blocked":
            break
        count += (old, new) in transitions
    return count


def _escalate(edit: Edit, reason: str, summary: str) -> Edit:
    first_line = next(
        (
            line.strip()
            for note in (edit.note, *edit.notes)
            if note
            for line in note.splitlines()
            if line.strip()
        ),
        "",
    )
    if first_line:
        summary += f": {first_line}"
    return replace(
        edit,
        status="blocked",
        owner="human",
        notes=(*edit.notes, reason),
        summary=edit.summary or summary,
    )


def renumbered_dict(change: Change, references: Sequence[StoredTask]) -> dict[str, Any]:
    """The JSON both front ends return for `renumber`."""
    return {
        "task": change.task.as_dict(),
        "references": [{"id": str(task.id), "path": str(task.path)} for task in references],
    }


def _unique_tasks(tasks: Sequence[StoredTask]) -> tuple[StoredTask, ...]:
    """Keep one trailer per task ID, in the order the tasks were written."""
    result: list[StoredTask] = []
    seen: set[str] = set()
    for task in tasks:
        if str(task.id) not in seen:
            seen.add(str(task.id))
            result.append(task)
    return tuple(result)


def resolve_add_target(local: Repo | None) -> Target:
    """Resolve the default add target within the current repository."""
    if local is None:
        raise ChittyError("no chitty.toml here or in any parent (run `chitty init`)")
    return Target(local, local.default_context)


def managed_guide(workflow: str) -> str:
    """Return the general guide for a workflow: tickets-only, or the runner too."""
    tickets = files("chitty").joinpath("guide.md").read_text()
    if workflow == "tickets":
        return tickets
    if workflow == "runner":
        return f"{tickets}\n{files('chitty').joinpath('guide-runner.md').read_text()}"
    raise ChittyError(f"unknown workflow {workflow!r}; choose from tickets, runner")


def repository_guide(start_dir: Path) -> str:
    """Return the general guide for the repository found from `start_dir`."""
    root = search_root(start_dir)
    # Outside any repository there is no workflow setting, so keep the full guide.
    workflow = "runner" if root is None else load_repo_config(root).workflow
    return managed_guide(workflow)


def branch_worktree(repo: Repo, branch: str) -> Path | None:
    """Return the worktree for a local branch, if it is checked out."""
    return git.worktree_for_branch(repo.root, branch)


def cold_read_checkout(repo: Repo, task_id: TaskId) -> Path:
    status = None
    if repo.exists(task_id):
        status = repo.find_for_show(task_id).task.frontmatter.status
        if status == "cold-read":
            return repo.root
    worktrees = [
        path
        for change in repo.branch_changes(task_id)
        if change.status == "cold-read"
        if (path := git.worktree_for_branch(repo.root, change.branch)) is not None
    ]
    if len(worktrees) == 1:
        return worktrees[0]
    if worktrees:
        raise ChittyError(
            f"{task_id} is cold-read in multiple worktrees: " + ", ".join(map(str, worktrees))
        )
    if status is None:
        raise ChittyError(
            f"{task_id} has no copy in this checkout and is not cold-read in any worktree; "
            f"to cold-read it, run chitty cold-read {task_id} in a checkout where it is planning"
        )
    raise ChittyError(
        f"{task_id} is {status} in this checkout, not cold-read; "
        f"to cold-read it, run chitty cold-read {task_id} in a checkout where it is planning"
    )


def guide(role: str, ticket_id: str | None = None, *, directory: Path, workflow: str) -> str:
    """Return prefix-independent role-specific agent guidance."""
    if role not in ROLE_NAMES:
        raise ChittyError(f"unknown role {role!r}; choose from {', '.join(ROLE_NAMES)}")
    if workflow not in {"tickets", "runner"}:
        raise ChittyError(f"unknown workflow {workflow!r}; choose from tickets, runner")
    if workflow == "tickets" and role not in TICKETS_ROLE_NAMES:
        raise ChittyError(runner_required_message(f"guide {role}"))
    if ticket_id is not None and role in {"plan", "setup"}:
        raise ChittyError(f"the {role} role does not take a ticket ID")

    checkout_info = ""
    if role == "cold-read" and ticket_id is not None:
        repo = Repo.open(find_root(directory))
        checkout = cold_read_checkout(repo, repo.resolve(ticket_id))
        executable = Path(sys.executable).parent / "chitty"
        if not executable.is_file():
            raise ChittyError(f"runner chitty executable not found: {executable}")
        checkout_info = f"Work in `{checkout}` and run Chitty there as `{executable}`.\n\n"

    roles = files("chitty").joinpath("roles")
    text = roles.joinpath(f"{role}.md").read_text()
    signals = roles.joinpath("property-signals.md").read_text().rstrip()
    text = text.replace("<!-- property-signals -->", signals)
    if (
        ticket_id is not None
        and role in {"work", "repair"}
        and git.is_repository(directory)
        and git.rebase_in_progress(directory)
    ):
        rebase = roles.joinpath("rebase.md").read_text().rstrip()
        return f"Work only on Chitty ticket {ticket_id}.\n\n{rebase}\n\n{text}"
    return (
        f"Work only on Chitty ticket {ticket_id}.\n\n{checkout_info}{text}"
        if ticket_id is not None
        else text
    )


def _default_project(directory_name: str) -> str:
    project = re.sub(r"[^a-z0-9]+", "-", directory_name.lower()).strip("-")
    if not project:
        raise ChittyError(
            'cannot derive a project name; choose a valid directory name or set project = "name" '
            "in configuration before running init"
        )
    return project


def _chitty_section(text: str, pyproject: bool) -> tuple[int, int]:
    start = 0
    if pyproject:
        header = re.search(r"(?m)^\[tool\.chitty\][ \t]*(?:#[^\r\n]*)?\r?$", text)
        if header is None:
            raise ChittyError("init needs a [tool.chitty] table header")
        start = header.end()
    following = re.search(r"(?m)^\[", text[start:])
    return start, start + following.start() if following else len(text)


def set_workflow(text: str, workflow: str, pyproject: bool) -> str:
    start, end = _chitty_section(text, pyproject)
    section = text[start:end]
    line = f'workflow = "{workflow}"'
    existing = re.search(r"(?m)^[ \t]*workflow[ \t]*=[^\r\n]*", section)
    if existing:
        return (
            text[:start]
            + section[: existing.start()]
            + line
            + section[existing.end() :]
            + text[end:]
        )
    version = re.search(r"(?m)^[ \t]*chitty_version[ \t]*=", section)
    if version is None:
        raise ChittyError("cannot add workflow: Chitty section has no chitty_version line")
    line_end = text.find("\n", start + version.start(), end)
    if line_end < 0:
        return text[:end] + "\n" + line + "\n" + text[end:]
    newline = "\r\n" if line_end and text[line_end - 1] == "\r" else "\n"
    return text[: line_end + 1] + line + newline + text[line_end + 1 :]


def add_runner_workflow(text: str, recorded_version: str | None, pyproject: bool) -> str:
    start, end = _chitty_section(text, pyproject)
    section = text[start:end]
    if re.search(r"(?m)^[ \t]*workflow[ \t]*=", section):
        return text
    if resolve_workflow(None, recorded_version) != "runner":
        return text
    version = re.search(r"(?m)^[ \t]*chitty_version[ \t]*=", section)
    if version is None:
        raise ChittyError("cannot add workflow: Chitty section has no chitty_version line")
    line_end = text.find("\n", start + version.start())
    if line_end < 0 or line_end >= end:
        return text + '\nworkflow = "runner"\n'
    insertion = line_end + 1
    return text[:insertion] + 'workflow = "runner"\n' + text[insertion:]


def _add_missing_settings(
    text: str, settings: Mapping[str, object], pyproject: bool, project: str, *, workflow: str
) -> str:
    start, position = _chitty_section(text, pyproject)
    section = text[start:position]
    additions = [
        value
        for key, value in (
            ("project", f"project = {json.dumps(project)}"),
            ("chitty_version", f'chitty_version = "{CHITTY_VERSION}"'),
            ("archive", 'archive = "move"'),
            ("review", "# review = true"),
            *((key, RUNNER_SETTING_LINES[key]) for key in RUNNER_SETTING_LINES),
        )
        if (workflow == "runner" or key in {"project", "chitty_version", "archive"})
        and key not in settings
        and not (key == "review" and re.search(r"(?m)^[ \t]*#?[ \t]*review[ \t]*=", section))
        and not (key in {"setup", "check", "agent_command"} and f"{key} =" in text)
        and not (key in {"work_model", "review_model", "rebase_model"} and f"{key} =" in section)
    ]
    if not additions:
        return text
    separator = "\n" if position and text[position - 1] != "\n" else ""
    return text[:position] + separator + "\n".join(additions) + "\n\n" + text[position:]


def _add_missing_agent_commands_table(
    text: str, settings: Mapping[str, object], pyproject: bool
) -> str:
    if "agent_commands" in settings:
        return text
    prefix = "tool.chitty." if pyproject else ""
    return text.rstrip() + f"\n\n[{prefix}agent_commands]\n{AGENT_COMMANDS_COMMENT}\n"


def _provisional_draw(n: int) -> int:
    return secrets.randbelow(n)


def standard_layout(text: str, pyproject: bool) -> str:
    """Order top-level settings without changing entries or surrounding tables."""
    if pyproject:
        start, _ = _chitty_section(text, True)
        if text[start : start + 1] == "\n":
            start += 1
    else:
        start = 0
    lines = text[start:].splitlines(keepends=True)
    newline = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
    section: list[str] = []
    end = start
    for line in lines:
        if line.startswith("["):
            try:
                tomllib.loads("".join(section))
            except tomllib.TOMLDecodeError:
                pass
            else:
                break
        section.append(line)
        end += len(line)

    order = {
        key: (group, index)
        for group, keys in enumerate(CONFIG_LAYOUT)
        for index, key in enumerate(keys)
    }
    blocks: list[tuple[str | None, bool, str]] = []
    pending: list[str] = []
    i = 0
    while i < len(section):
        line = section[i]
        i += 1
        if not line.strip():
            continue
        comment = re.match(r"^[ \t]*#[ \t]*([A-Za-z0-9_-]+)[ \t]*=", line)
        if comment and comment.group(1) in order:
            blocks.append((comment.group(1), True, "".join(pending) + line))
            pending = []
        elif line.lstrip().startswith("#"):
            pending.append(line)
        else:
            entry = line
            while True:
                try:
                    tomllib.loads(entry)
                    break
                except tomllib.TOMLDecodeError:
                    entry += section[i]
                    i += 1
            match = re.match(r"^[ \t]*([A-Za-z0-9_-]+)[ \t]*=", line)
            key = match.group(1) if match and match.group(1) in order else None
            blocks.append((key, False, "".join(pending) + entry))
            pending = []
    blocks.sort(
        key=lambda block: (
            (*order[block[0]], not block[1]) if block[0] else (len(CONFIG_LAYOUT), 0, False)
        )
    )
    groups: list[str] = []
    previous = -1
    for key, _, block in blocks:
        group = order[key][0] if key else len(CONFIG_LAYOUT)
        if group != previous:
            groups.append("")
            previous = group
        groups[-1] += block.rstrip("\r\n") + newline
    result = newline.join(groups)
    if pending and end < len(text):
        result = result.rstrip("\r\n") + newline * 2 + "".join(pending)
    elif result and end < len(text):
        result = result.rstrip("\r\n") + newline * 2
    else:
        result += "".join(pending)
        if result:
            result = result.rstrip("\r\n") + newline
    return text[:start] + result + text[end:]


def upgrade_config(
    text: str, pyproject: bool, project: str, config: RepoConfig, *, workflow: str
) -> str:
    """Apply the existing configuration upgrades without touching the repository."""
    data = tomllib.loads(text)
    settings = data["tool"]["chitty"] if pyproject else data
    if "prefix" not in settings:
        context = config.contexts[config.default_context]
        _, position = _chitty_section(text, pyproject)
        separator = "\n" if position and text[position - 1] != "\n" else ""
        additions = f"prefix = {json.dumps(context.prefix)}\n"
        if context.old_prefixes:
            additions += f"old_prefixes = {json.dumps(context.old_prefixes)}\n"
        text = text[:position] + separator + additions + text[position:]
    updated = _add_missing_settings(text, settings, pyproject, project, workflow=workflow)
    recorded_version = settings.get("chitty_version")
    if recorded_version != CHITTY_VERSION:
        updated = add_runner_workflow(
            updated, recorded_version if isinstance(recorded_version, str) else None, pyproject
        )
    if workflow == "runner":
        updated = _add_missing_agent_commands_table(updated, settings, pyproject)
    start, end = _chitty_section(updated, pyproject)
    section = re.sub(
        r"""(?m)^([ \t]*chitty_version[ \t]*=[ \t]*)["'][^"']*["'](?=[ \t]*(?:#.*)?$)""",
        rf'\g<1>"{CHITTY_VERSION}"',
        updated[start:end],
    )
    cleaned = _remove_context_settings(updated[:start] + section + updated[end:], pyproject)
    return standard_layout(cleaned, pyproject)


def _remove_context_settings(text: str, pyproject: bool) -> str:
    from chitty.config import ignored_context_keys

    document = tomlkit.parse(text)
    target = document["tool"]["chitty"] if pyproject else document

    comments: list[str] = []
    trailing_comments = []
    ignored = ignored_context_keys(target.unwrap())
    if "contexts" in target:
        contexts = target["contexts"]
        if isinstance(target, Table):
            body = target.value.body
        elif isinstance(target, OutOfOrderTableProxy):
            # The proxy combines separate tables; insert comments in the original one.
            body = next(
                table.value.body
                for table in target._tables  # pyright: ignore[reportPrivateUsage]
                if "contexts" in table
            )
        else:
            body = target.body
        context_index = next(i for i, (key, _) in enumerate(body) if key and key.key == "contexts")
        names = list(contexts)
        for name in names:
            if isinstance(contexts, OutOfOrderTableProxy):
                # Deleting an out-of-order table changes its proxy's indices.
                contexts = cast(
                    Any,
                    contexts._container.item("contexts"),  # pyright: ignore[reportPrivateUsage]
                )
            table = contexts[name]
            keys = ignored.get(name, [])
            if isinstance(table, Table):
                if table.trivia.comment:
                    comments.append(table.trivia.comment)
                entries = table.value.body
                # TOML parsers attach comments before the next header to this table.
                trailing_start = len(entries)
                if name == names[-1]:
                    while trailing_start and entries[trailing_start - 1][0] is None:
                        trailing_start -= 1
                    trailing_comments = entries[trailing_start:]
                for key, item in entries[:trailing_start]:
                    if key is None and isinstance(item, Comment):
                        comments.append(item.as_string().strip())
                    elif key is not None and item.trivia.comment:
                        comments.append(item.trivia.comment)
            for key in keys:
                del table[key]
            if not table:
                del contexts[name]
        if not contexts:
            del target["contexts"]
        else:
            context_index += 1
        if trailing_comments:
            body[context_index:context_index] = trailing_comments
    text = tomlkit.dumps(document)
    if comments:
        text = "\n".join(comments) + "\n" + text
    return text


def _set_autocommit(text: str, pyproject: bool) -> str:
    """Enable autocommit without changing unrelated TOML tables."""
    pattern = r"(?m)^(autocommit\s*=\s*)false(?=\s*(?:#.*)?$)"
    if not pyproject:
        return re.sub(pattern, r"\g<1>true", text)
    start, end = _chitty_section(text, True)
    section = text[start:end]
    return text[:start] + re.sub(pattern, r"\g<1>true", section) + text[end:]


def _add_worktrees_to_gitignore(path: Path) -> bool:
    """Add the default agent worktree directory to Git's ignored paths."""
    text = path.read_text() if path.exists() else ""
    if ".worktrees/" in text.splitlines():
        return False
    path.write_text(
        f"{text if not text or text.endswith(chr(10)) else text + chr(10)}.worktrees/\n"
    )
    return True


def _git_index_path(root: Path) -> Path:
    result = subprocess.run(
        ["git", "rev-parse", "--git-path", "index"],
        check=True,
        cwd=root,
        capture_output=True,
        text=True,
    )
    path = Path(result.stdout.strip())
    return (root / path).resolve() if not path.is_absolute() else path


def _task_file_bytes(contexts: Sequence[Context]) -> dict[Path, bytes]:
    return {
        path: path.read_bytes()
        for context in contexts
        for directory in (context.directory, context.archive_directory)
        if directory.exists()
        for path in directory.rglob("*.md")
        if path.is_file()
    }


def _restore_task_files(contexts: Sequence[Context], before: Mapping[Path, bytes]) -> None:
    current = _task_file_bytes(contexts)
    for path in current.keys() - before.keys():
        path.unlink()
    for path, content in before.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_bytes() != content:
            path.write_bytes(content)


FileState = tuple[str, bytes | Path, int] | None


def _file_state(path: Path) -> FileState:
    if path.is_symlink():
        return "symlink", path.readlink(), 0
    if path.exists():
        return "file", path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
    return None


def _restore_file(path: Path, state: FileState) -> None:
    if path.exists() or path.is_symlink():
        path.unlink()
    if state is None:
        return
    kind, content, mode = state
    if kind == "symlink":
        assert isinstance(content, Path)
        path.symlink_to(content)
    else:
        assert isinstance(content, bytes)
        path.write_bytes(content)
        path.chmod(mode)


def managed_block(existing: str) -> str | None:
    """Return the managed guide block, including its delimiters."""
    lines = existing.splitlines(keepends=True)
    offsets: list[tuple[int, int, str]] = []
    offset = 0
    for line in lines:
        offsets.append((offset, offset + len(line), line.rstrip("\n")))
        offset += len(line)
    markers = [
        (index, start, end, value)
        for index, (start, end, value) in enumerate(offsets)
        if value in (GUIDE_BEGIN, GUIDE_END)
    ]
    if markers:
        begins = [item for item in markers if item[3] == GUIDE_BEGIN]
        ends = [item for item in markers if item[3] == GUIDE_END]
        if len(begins) != 1 or len(ends) != 1 or begins[0][0] >= ends[0][0]:
            raise ManagedGuideError("invalid Chitty guide markers")
        return existing[begins[0][1] : ends[0][2]]

    match = re.search(r"(?ms)^## Chitty\n.*?(?=^## |\Z)", existing)
    return match.group() if match else None


def _managed_agents(existing: str, agents: Path, workflow: str) -> str:
    """Return `AGENTS.md` with the exact managed guide block installed."""
    rendered = f"{GUIDE_BEGIN}\n\n{managed_guide(workflow).rstrip('\n')}\n\n{GUIDE_END}\n"
    try:
        block = managed_block(existing)
    except ManagedGuideError:
        raise ManagedGuideError(
            f"{agents} has invalid Chitty guide markers; remove the marker lines so the "
            "next `chitty init` can migrate the block"
        ) from None
    if block is not None:
        start = existing.index(block)
        if block.startswith(GUIDE_BEGIN):
            return existing[:start] + rendered + existing[start + len(block) :]
        # The legacy match includes the separator before a following heading.
        suffix = existing[start + len(block) :]
        separator = "\n" if suffix.startswith("## ") else ""
        print(f"migrated Chitty guide markers in {agents}", file=sys.stderr)
        return existing[:start] + rendered + separator + suffix
    return (existing.rstrip("\n") + "\n\n" if existing.strip() else "") + rendered


# Legacy migration code: remove once all repositories have been converted.
def owner_to_label(text: str) -> str:
    """Move a legacy owner into a label."""
    lines = text.splitlines(keepends=True)
    close = lines.index("---\n", 1)
    data: dict[str, Any] = yaml.load("".join(lines[1:close]), Loader=_StringLoader)
    if "owner" not in data:
        return text
    owner = data.pop("owner")
    data.pop("parent", None)
    if owner is not None and not isinstance(owner, str):
        raise ChittyError("legacy owner must be a string")
    if owner and owner.startswith("@"):
        owner = owner[1:]
        if not owner:
            raise ChittyError("legacy owner cannot be a bare @")
    labels = data.setdefault("labels", [])
    Frontmatter.model_validate(data)
    add_owner = bool(owner)
    if owner:
        for label in labels:
            if label.startswith("owner:"):
                existing_owner = label.removeprefix("owner:")
                if existing_owner != owner:
                    raise TaskError(
                        f"legacy owner {owner!r} conflicts with owner label {existing_owner!r}"
                    )
                add_owner = False
        if add_owner:
            labels.append(f"owner:{owner}")
    Frontmatter.model_validate(data)
    frontmatter = "".join(lines[1:close])
    node: yaml.Node = yaml.compose(frontmatter, Loader=_StringLoader)  # pyright: ignore[reportUnknownMemberType,reportUnknownVariableType]
    assert isinstance(node, yaml.MappingNode)
    nodes = {key.value: (key, value) for key, value in node.value}
    owner_key, owner_value = nodes["owner"]
    start, end = owner_key.start_mark.index, owner_value.end_mark.index
    line_start = frontmatter.rfind("\n", 0, start) + 1
    line_end = frontmatter.find("\n", end)
    if line_end >= 0 and not (frontmatter[line_start:start] + frontmatter[end:line_end]).strip():
        start, end = line_start, line_end + 1
    changes = [(start, end, "")]
    if add_owner:
        rendered = _render_field("labels", [f"owner:{owner}"])[1].strip()[2:]
        if "labels" not in nodes:
            changes.append(
                (
                    owner_key.start_mark.index,
                    owner_key.start_mark.index,
                    f"labels:\n  - {rendered}\n",
                )
            )
        else:
            _, labels_node = nodes["labels"]
            assert isinstance(labels_node, yaml.SequenceNode)
            if labels_node.flow_style:
                if labels_node.value:
                    position = labels_node.value[-1].end_mark.index
                    changes.append((position, position, f", {rendered}"))
                else:
                    position = labels_node.end_mark.index - 1
                    changes.append((position, position, rendered))
            else:
                last = labels_node.value[-1]
                line_start = frontmatter.rfind("\n", 0, last.start_mark.index) + 1
                prefix = frontmatter[line_start : last.start_mark.index]
                position = frontmatter.find("\n", last.end_mark.index)
                position = len(frontmatter) if position < 0 else position + 1
                changes.append((position, position, f"{prefix}{rendered}\n"))
    for start, end, replacement in sorted(changes, reverse=True):
        frontmatter = frontmatter[:start] + replacement + frontmatter[end:]
    return f"---\n{frontmatter}---\n{''.join(lines[close + 1 :])}"


# Legacy migration code: remove once all repositories have been converted.
def parent_to_label(text: str) -> str:
    """Move a legacy parent into an epic label without parsing the legacy field."""
    lines = text.splitlines(keepends=True)
    close = lines.index("---\n", 1)
    frontmatter = "".join(lines[1:close])
    body = "".join(lines[close + 1 :])
    data: dict[str, Any] = yaml.load(frontmatter, Loader=_StringLoader)
    if "parent" not in data:
        return text
    if "owner" in data:
        try:
            parse(text)
        except LegacyOwnerParentError:
            return parent_to_label(owner_to_label(text))
    parent = data.pop("parent")
    labels = data.setdefault("labels", [])
    label = f"epic:{parent}"
    if label not in labels:
        labels.append(label)
    validated = Frontmatter.model_validate(data)
    rendered = validated.model_dump(exclude_unset=True)
    fields = "".join(
        line
        for key, value in rendered.items()
        if value is not None
        for line in _render_field(key, value)
    )
    return f"---\n{fields}---\n{body}"


def init_removed_context_keys(directory: Path) -> list[str]:
    from chitty.config import config_source, ignored_context_keys, read_repo_settings

    if config_source(directory) is None:
        return []
    _, settings = read_repo_settings(directory)
    assert isinstance(settings, dict)
    values = cast(dict[str, object], settings)
    values["prefix"] = ""
    return [
        f"contexts.{name}.{key}"
        for name, keys in ignored_context_keys(values).items()
        for key in keys
    ]


@dataclass(frozen=True)
class ProjectIdentity:
    project: str
    title: str
    prefix: str
    old_prefixes: list[str]


def _identity_config(text: str, pyproject: bool, identity: ProjectIdentity) -> str:
    document = tomlkit.parse(text)
    settings = document["tool"]["chitty"] if pyproject else document
    settings["project"] = identity.project
    settings["title"] = identity.title
    settings["prefix"] = identity.prefix
    settings["old_prefixes"] = identity.old_prefixes
    return standard_layout(tomlkit.dumps(document), pyproject)


def init_from_cli(
    directory: Path,
    enable_autocommit: bool,
    *,
    workflow: str | None,
    no_push_tickets: bool,
    identity: ProjectIdentity | None = None,
) -> list[Path]:
    """Initialize explicitly, respecting an existing autocommit setting."""
    source = config_source(directory)
    if no_push_tickets and source is not None and source.name == "pyproject.toml":
        raise ChittyError(f"{source}: push_tickets = false requires moving settings to chitty.toml")
    if enable_autocommit:
        return init_repo(
            directory,
            True,
            "chitty: initialize and enable autocommit",
            workflow=workflow,
            no_push_tickets=no_push_tickets,
            identity=identity,
        )
    if git.is_linked_worktree(directory):
        return init_repo(
            directory,
            False,
            None,
            workflow=workflow,
            no_push_tickets=no_push_tickets,
            identity=identity,
        )
    if config_source(directory) is None or not load_repo_config(directory).autocommit:
        return init_repo(
            directory,
            False,
            None,
            workflow=workflow,
            no_push_tickets=no_push_tickets,
            identity=identity,
        )
    with locks.main_checkout_lock(directory):
        dirty = _dirty_setup_files(directory)
        if dirty:
            raise ChittyError(
                "repository setup files have uncommitted changes; commit or stash these first: "
                + ", ".join(dirty)
            )
        return init_repo(
            directory,
            False,
            "chitty: upgrade repository setup",
            workflow=workflow,
            no_push_tickets=no_push_tickets,
            identity=identity,
        )


def init_branch_advice(directory: Path) -> str | None:
    """Describe a mismatch with the primary checkout after explicit init."""
    if not git.is_repository(directory) or git.local_target(directory) is not None:
        return None
    branch = git.current_branch(git.main_checkout(directory))
    config = load_repo_config(directory)
    if branch is None or branch == config.main_branch:
        return None
    source = config_source(directory)
    return (
        f"main checkout is on {branch}; main_branch is {config.main_branch}. "
        f"edit main_branch in {source} if it is wrong."
    )


def default_branch_choice(
    origin_head: str | None,
    current: str | None,
    local_branches: set[str],
    origin_branches: set[str],
) -> str | None:
    """Choose the integration branch from locally available Git facts."""
    if origin_head is not None and origin_head in origin_branches:
        return origin_head
    if current in ("main", "master"):
        return current
    for branch in ("main", "master"):
        if branch in local_branches or branch in origin_branches:
            return branch
    return current


def _legacy_ticket_moves(directory: Path) -> list[tuple[Path, Path]]:
    """Plan all moves before changing anything, rejecting destination collisions."""
    backlog = directory / BACKLOG_DIR
    if not backlog.is_dir():
        return []
    destinations: dict[Path, Path] = {}
    moves: list[tuple[Path, Path]] = []
    for folder in sorted(backlog.iterdir()):
        if not folder.is_dir() or folder.name == "tasks":
            continue
        for archived in (False, True):
            source_dir = folder / ARCHIVE_DIR if archived else folder
            if not source_dir.is_dir():
                continue
            target_dir = backlog / "tasks" / ARCHIVE_DIR if archived else backlog / "tasks"
            for source in sorted(source_dir.iterdir()):
                if not source.is_file() or ids.is_hidden_entry(source.name):
                    continue
                try:
                    ids.parse_filename(source.name)
                except ids.IdError:
                    continue
                target = target_dir / source.name
                other = destinations.get(target)
                if other is None and (target.exists() or target.is_symlink()):
                    other = target
                if other is not None:
                    raise ChittyError(f"cannot move {source}: destination collision with {other}")
                destinations[target] = source
                moves.append((source, target))
    return moves


def _add_moved_prefixes(text: str, pyproject: bool, prefixes: set[str]) -> str:
    document = tomlkit.parse(text)
    settings = cast(Any, document["tool"]["chitty"] if pyproject else document)
    current = str(settings["prefix"])
    old = cast(list[str], settings.get("old_prefixes", []))
    added = sorted(prefixes - {current} - set(old))
    if not added:
        return text
    settings["old_prefixes"] = [*old, *added]
    return standard_layout(tomlkit.dumps(document), pyproject)


def _move_legacy_tickets(
    moves: list[tuple[Path, Path]],
    originals: dict[Path, FileState],
    created_directories: set[Path],
) -> list[Path]:
    written: list[Path] = []
    for old, new in moves:
        originals.setdefault(old, _file_state(old))
        originals.setdefault(new, _file_state(new))
        parent = new.parent
        missing: list[Path] = []
        while not parent.exists():
            missing.append(parent)
            parent = parent.parent
        created_directories.update(missing)
        new.parent.mkdir(parents=True, exist_ok=True)
        if old.parent.name == "human":
            task = parse(old.read_text())
            if (
                task.frontmatter.status not in ("done", "dropped")
                and task.frontmatter.owner is None
            ):
                old.write_text(task.with_owner("human").render())
        old.rename(new)
        written.extend((old, new))
    return written


def _remove_empty_legacy_directories(directory: Path, removed: set[Path]) -> None:
    backlog = directory / BACKLOG_DIR
    if not backlog.is_dir():
        return
    for folder in sorted(backlog.iterdir()):
        if not folder.is_dir() or folder.name == "tasks":
            continue
        archive = folder / ARCHIVE_DIR
        if archive.is_dir() and not any(archive.iterdir()):
            archive.rmdir()
            removed.add(archive)
        if not any(folder.iterdir()):
            folder.rmdir()
            removed.add(folder)


def init_repo(
    directory: Path,
    enable_autocommit: bool,
    commit_message: str | None,
    *,
    workflow: str | None,
    no_push_tickets: bool = False,
    identity: ProjectIdentity | None = None,
) -> list[Path]:
    """Create or non-destructively upgrade the repository's Chitty setup."""
    main = git.main_checkout(directory) if git.is_linked_worktree(directory) else directory
    if main != directory and config_source(main) is not None:
        raise ChittyError(
            f"`chitty init` cannot run in linked worktree {directory}; "
            f"run it from the main checkout {main}"
        )
    if enable_autocommit:
        git.require_clean(directory)
    claude = directory / CLAUDE_FILE
    if claude.exists() and not claude.is_symlink():
        raise ChittyError(f"{claude} exists and must be replaced with a symlink to {AGENTS_FILE}")
    from chitty.config import inbox_path, load_repo_config, register_project

    config_path = directory / CONFIG_NAME
    pyproject_path = directory / "pyproject.toml"
    agents = directory / AGENTS_FILE
    gitignore = directory / ".gitignore"
    existing_agents = agents.read_text() if agents.exists() else ""
    has_pyproject_config = False
    if not config_path.exists() and pyproject_path.exists():
        pyproject_data = tomllib.loads(pyproject_path.read_text())
        tool = pyproject_data.get("tool")
        has_pyproject_config = isinstance(tool, Mapping) and "chitty" in tool
    # The block must match the workflow the config will have, so load it before
    # rendering. Damaged markers still raise here, before any file is written.
    if workflow is not None:
        selected_workflow = workflow
    elif config_path.exists() or has_pyproject_config:
        selected_workflow = load_repo_config(directory).workflow
    else:
        selected_workflow = resolve_workflow(None, CHITTY_VERSION)
    updated_agents = _managed_agents(existing_agents, agents, selected_workflow)
    moves = _legacy_ticket_moves(directory)
    originals = {
        path: _file_state(path) for path in (config_path, pyproject_path, agents, claude, gitignore)
    }
    created_directories: set[Path] = set()
    removed_directories: set[Path] = set()
    try:
        written: list[Path] = []
        if not config_path.exists() and not has_pyproject_config:
            project = _default_project(directory.name)
            template = TICKETS_CONFIG if selected_workflow == "tickets" else INITIAL_CONFIG
            text = template.format(project=json.dumps(project), version=CHITTY_VERSION)
            if selected_workflow == "runner" and workflow is not None:
                text = set_workflow(text, workflow, False)
            branch = None
            if git.is_repository(main):
                origin_head, origin_branches = git.origin_branch_facts(main)
                branch = default_branch_choice(
                    origin_head,
                    git.current_branch(main),
                    set(git.local_branches(main)),
                    origin_branches,
                )
            if branch is not None and branch != "main":
                project_line = f"project = {json.dumps(project)}\n"
                text = text.replace(
                    project_line,
                    f"{project_line}main_branch = {json.dumps(branch)}\n",
                    1,
                )
            if enable_autocommit:
                text = _set_autocommit(text, False)
            if no_push_tickets:
                document = tomlkit.parse(text)
                document["push_tickets"] = False
                text = standard_layout(tomlkit.dumps(document), False)
            if identity is not None:
                text = _identity_config(text, False, identity)
            config = validate_repo_config(text, config_path)
            config_path.write_text(text)
            written.append(config_path)
        else:
            config = load_repo_config(directory)
            check_setup_version(config)
            source = config_path if config_path.exists() else pyproject_path
            text = source.read_text()
            data = tomllib.loads(text)
            settings = data if source == config_path else data["tool"]["chitty"]
            updated = upgrade_config(
                set_workflow(text, workflow, source == pyproject_path)
                if workflow is not None
                else text,
                source == pyproject_path,
                _default_project(directory.name),
                config,
                workflow=selected_workflow,
            )
            repo = Repo(directory, config)
            for context in repo.discovered_contexts():
                for archived in (False, True):
                    for path, problem in scan(context, archived, allow_any_prefix=True):
                        if problem:
                            raise ChittyError(f"{path}: {problem}")
                        original = path.read_text()
                        # Legacy migration code: remove once all repositories have been converted.
                        migrated = parent_to_label(original)
                        if migrated != original:
                            originals.setdefault(path, _file_state(path))
                            path.write_text(migrated)
                            written.append(path)
            recorded_version = settings.get("chitty_version")
            if recorded_version != CHITTY_VERSION and (
                recorded_version is None
                or version_key(recorded_version) <= version_key(LAST_SHARED_PLANNING_VERSION)
            ):
                repo = Repo(directory, config)
                for context in repo.discovered_contexts():
                    for path, problem in scan(context, False, allow_any_prefix=True):
                        if problem:
                            raise ChittyError(f"{path}: {problem}")
                        task = parse(path.read_text())
                        if task.frontmatter.status == "planning":
                            originals.setdefault(path, _file_state(path))
                            task = task.with_field("status", "to-plan").with_owner(None)
                            task = task.with_history(
                                datetime.now(UTC), "chitty", "planning", "to-plan"
                            )
                            path.write_text(task.render())
                            if path not in written:
                                written.append(path)
            if enable_autocommit:
                updated = _set_autocommit(updated, source == pyproject_path)
            if no_push_tickets and tomllib.loads(updated).get("push_tickets") is not False:
                document = tomlkit.parse(updated)
                document["push_tickets"] = False
                updated = standard_layout(tomlkit.dumps(document), False)
            if identity is not None:
                updated = _identity_config(updated, source == pyproject_path, identity)
            if updated != text:
                tomllib.loads(updated)
                source.write_text(updated)
                written.append(source)
                config = load_repo_config(directory)
        if moves:
            source = config_path if config_path.exists() else pyproject_path
            text = source.read_text()
            prefixes = {ids.parse_filename(old.name)[0].prefix for old, _ in moves}
            updated = _add_moved_prefixes(text, source == pyproject_path, prefixes)
            if updated != text:
                source.write_text(updated)
                if source not in written:
                    written.append(source)
                config = load_repo_config(directory)
            written.extend(_move_legacy_tickets(moves, originals, created_directories))
        for name in config.contexts:
            path = directory / BACKLOG_DIR / name
            if not path.exists():
                missing: list[Path] = []
                parent = path
                while not parent.exists():
                    missing.append(parent)
                    parent = parent.parent
                created_directories.update(missing)
                path.mkdir(parents=True)
                written.append(path)
        if config.project:
            inbox = inbox_path(config.project)
            owner = inbox / "repo"
            changed = not owner.exists() or read_inbox_owner(owner) != str(directory.resolve())
            register_project(config.project, directory)
            if changed:
                written.append(inbox)
        if _add_worktrees_to_gitignore(gitignore):
            written.append(gitignore)
        if updated_agents != existing_agents:
            agents.write_text(updated_agents)
            written.append(agents)
        if claude.is_symlink() and claude.readlink() != Path(AGENTS_FILE):
            claude.unlink()
        if not claude.exists():
            claude.symlink_to(AGENTS_FILE)
            written.append(claude)
        committed = [
            path for path in written if path.is_relative_to(directory) and not path.is_dir()
        ]
        if commit_message is not None and committed:
            git.commit(directory, committed, commit_message)
        _remove_empty_legacy_directories(directory, removed_directories)
        if (
            config.project
            and not git.is_linked_worktree(directory)
            and os.environ.get("CHITTY_READ_ONLY") != "1"
        ):
            record_project(config.project, config.contexts[config.default_context].prefix)
        return written
    except BaseException:
        for path in sorted(removed_directories, key=lambda item: len(item.parts)):
            path.mkdir(exist_ok=True)
        for path, state in originals.items():
            _restore_file(path, state)
        for path in sorted(created_directories, key=lambda item: len(item.parts), reverse=True):
            if path.is_dir() and not any(path.iterdir()):
                path.rmdir()
        raise


def ordered(
    tasks: Sequence[StoredTask], statuses: Sequence[str], *, priorities: Sequence[str]
) -> list[StoredTask]:
    """Order tasks by status, bug label, and priority, preserving source order for ties."""
    status_order = {status: index for index, status in enumerate(statuses)}
    return sorted(
        tasks,
        key=lambda stored: (
            status_order[stored.task.frontmatter.status],
            "bug" not in stored.task.frontmatter.labels,
            priority_rank(stored.task.frontmatter.priority, priorities),
        ),
    )


def human_tasks(tasks: Sequence[StoredTask], priorities: Sequence[str]) -> list[StoredTask]:
    """Select and order tickets waiting on a person."""
    return ordered(
        [
            task
            for task in tasks
            if needs_human(task.task.frontmatter.status, task.task.frontmatter.owner)
        ],
        NEEDS_HUMAN_ORDER,
        priorities=priorities,
    )


def list_tasks(
    tasks: Sequence[StoredTask],
    statuses: Sequence[str],
    labels: Sequence[str],
    owner: str | None,
    search: str | None,
    due_before: date | None,
    priorities: Sequence[str],
) -> list[StoredTask]:
    """Filter list candidates, applying the shared human-owner selection."""
    human = owner == "human"
    selected = [
        task
        for task in tasks
        if matches(
            task,
            NEEDS_HUMAN_ORDER if human else statuses,
            labels,
            None if human else owner,
            search,
            due_before,
        )
    ]
    return human_tasks(selected, priorities) if human else selected


def epic_groups(
    tasks: Sequence[StoredTask], active: dict[str, StoredTask]
) -> list[tuple[str | None, StoredTask | None, list[StoredTask]]]:
    """Group listed tasks under the heads named by their first epic label."""

    def epic(task: StoredTask) -> str | None:
        return next(
            (label[5:] for label in task.task.frontmatter.labels if label.startswith("epic:")), None
        )

    values = [epic(task) for task in tasks]
    heads = {value for value in values if value is not None and value in active}
    groups: dict[str, tuple[str | None, StoredTask | None, list[StoredTask]]] = {}
    ungrouped: list[StoredTask] = []
    for task, value in zip(tasks, values, strict=True):
        key = str(task.id) if str(task.id) in heads else value
        if key is None:
            ungrouped.append(task)
            continue
        if key not in groups:
            groups[key] = (key, active.get(key), [])
        if str(task.id) not in heads:
            groups[key][2].append(task)
        elif value is not None and value not in groups:
            groups[value] = (value, active.get(value), [])
    result = list(groups.values())
    if ungrouped:
        result.append((None, None, ungrouped))
    return result


def request_dependency_status(reference: str) -> str:
    """Resolve request state exclusively from the machine-local shared record."""
    from chitty.shared_state import request_status

    ticket = request_status(reference)["ticket"]
    return ticket["status"] if ticket is not None else "waiting"


def _selection_facts(
    repo: Repo, stored: StoredTask, *, locked: bool, dependencies: bool
) -> TicketFacts:
    fm = stored.task.frontmatter
    dependency_facts: list[DependencyFact] = []
    if dependencies and not stored.archived:
        for reference in fm.depends_on:
            dependency_id = TaskId.parse(reference)
            try:
                if dependency_id.prefix == "REQ":
                    status = request_dependency_status(str(dependency_id))
                    complete = status == "done"
                else:
                    dependency = repo.find(dependency_id)
                    complete = _dependency_is_done(repo, dependency_id, dependency)
                    status = dependency.task.frontmatter.status
            except ChittyError as error:
                dependency_facts.append(DependencyFact(reference, "broken", str(error)))
                break
            dependency_facts.append(
                DependencyFact(
                    reference,
                    "done" if complete else "unfinished",
                    status=None if complete else status,
                )
            )
    return TicketFacts(
        str(stored.id),
        stored.context,
        fm.status,
        fm.priority,
        fm.owner,
        stored.archived,
        locked,
        tuple(dependency_facts),
        tuple(fm.labels),
        stored.conflict,
    )


def blocking_ids_for(repo: Repo) -> set[str]:
    """Find active tickets named by a waiting dependent in any context."""
    facts = (
        _selection_facts(repo, stored, locked=False, dependencies=True)
        for context in repo.discovered_contexts()
        for stored in repo.tasks(context, "active")
    )
    return blocking_ids(facts)


def blocker_rows(repo: Repo, selected: Sequence[StoredTask]) -> list[tuple[StoredTask, list[str]]]:
    """Return selected chain ends and their dependents, ordered by impact."""
    facts = repo.selection_facts()
    by_id = {fact.id: fact for fact in facts}
    blocking = blocking_ids(facts)
    held = held_up(facts)
    priority_of = {fact.id: fact.priority for fact in facts}
    rows = [
        (stored, sorted(held[str(stored.id)], key=TaskId.parse))
        for stored in selected
        if blocker_marker(by_id[str(stored.id)], blocking)
    ]
    return sorted(
        rows,
        key=lambda row: (
            effective_rank(by_id[str(row[0].id)], held, priority_of, repo.config.priority_names),
            -len(row[1]),
            row[0].id,
        ),
    )


def dependency_reason(repo: Repo, stored: StoredTask) -> str | None:
    """Describe unfinished or broken dependencies independently of selection."""
    return dependency_marker(_selection_facts(repo, stored, locked=False, dependencies=True))


def list_marker(repo: Repo, stored: StoredTask) -> str | None:
    """Return the skip or dependency marker for a listed ticket."""
    if mark := recall.read_mark(repo.root, str(stored.id)):
        return f"↩ recalled by {mark.splitlines()[0].split(maxsplit=2)[-1]}"
    reason = skip_reason(repo, stored)
    if reason is not None:
        return reason
    fact = _selection_facts(
        repo, stored, locked=locks.is_locked(repo.root, str(stored.id)), dependencies=True
    )
    return dependency_marker(fact)


def blocker_reason(repo: Repo, stored: StoredTask, blocking: set[str]) -> str | None:
    """Return the blocker marker independently of selection reasons."""
    fact = _selection_facts(repo, stored, locked=False, dependencies=True)
    return blocker_marker(fact, blocking)


def skip_reason(repo: Repo, stored: StoredTask) -> str | None:
    """Return the reason `next` would skip a ticket, or None when selectable."""
    return _skip_reason(repo, stored, include_owner=True)


def _skip_reason(
    repo: Repo, stored: StoredTask, *, include_owner: bool, owner: str | None = None
) -> str | None:
    is_locked = locks.is_locked(repo.root, str(stored.id))
    fm = stored.task.frontmatter
    may_read_dependencies = (
        fm.status in {"review", "doing", "todo"}
        and not stored.archived
        and not is_locked
        and fm.owner != "human"
        and (
            (include_owner and (fm.owner is None or fm.owner in repo.config.agent_commands))
            or (not include_owner and owner is not None and fm.owner == owner)
        )
    )
    fact = _selection_facts(repo, stored, locked=is_locked, dependencies=may_read_dependencies)
    return pure_skip_reason(
        fact, include_owner=include_owner, agent_owners=frozenset(repo.config.agent_commands)
    )


def _ticket_action(
    repo: Repo,
    stored: StoredTask,
    *,
    refuse: bool,
    owner: str | None = None,
) -> NextAction | None:
    """Validate a ticket for running, or return None when selecting the next ticket."""
    frontmatter = stored.task.frontmatter
    status_order = {"review": 0, "doing": 1, "todo": 2, "error": 3}
    if stored.archived:
        if refuse:
            raise ChittyError(f"cannot run archived ticket {stored.id}")
        return None
    if frontmatter.status not in status_order:
        if refuse:
            raise ChittyError(f"cannot run {stored.id}: status is {frontmatter.status}")
        return None
    if refuse and frontmatter.status == "error":
        raise ChittyError(f"cannot run {stored.id}: use `chitty run --errors` to repair it")
    if frontmatter.owner == "human":
        if refuse:
            raise ChittyError(f"cannot run {stored.id}: owner is human")
        return None
    if not refuse:
        if _skip_reason(repo, stored, include_owner=owner is None, owner=owner) is not None:
            return None
        if owner is not None and frontmatter.owner != owner:
            return None
    else:
        dependencies: list[tuple[TaskId, StoredTask | None]] = []
        unfinished_request = False
        for reference in frontmatter.depends_on:
            dependency_id = TaskId.parse(reference)
            if dependency_id.prefix == "REQ":
                try:
                    unfinished_request |= request_dependency_status(str(dependency_id)) != "done"
                except ChittyError as error:
                    raise ChittyError(f"{stored.id} depends on {reference}: {error}") from None
                continue
            try:
                dependency = repo.find(dependency_id)
            except ChittyError as error:
                main_branch = repo._main_branch()  # pyright: ignore[reportPrivateUsage]
                if f"refs/heads/{main_branch}" not in repo._ref_files() or (  # pyright: ignore[reportPrivateUsage]
                    "used by more than one file" not in str(error)
                ):
                    raise ChittyError(f"{stored.id} depends on {reference}: {error}") from None
                dependency = None
            dependencies.append((dependency_id, dependency))
        if unfinished_request or any(
            not _dependency_is_done(repo, dependency_id, dependency)
            for dependency_id, dependency in dependencies
        ):
            raise ChittyError(f"cannot run {stored.id}: it has unfinished dependencies")
    action_mode: Literal["work", "review"] = "review" if frontmatter.status == "review" else "work"
    return NextAction(action_mode, stored.id)


def _dependency_is_done(repo: Repo, dependency_id: TaskId, dependency: StoredTask | None) -> bool:
    """Whether a dependency is complete on the ref used to create worktrees."""
    main_branch = repo._main_branch()  # pyright: ignore[reportPrivateUsage]
    main_ref = f"refs/heads/{main_branch}"
    if main_ref not in repo._ref_files():  # pyright: ignore[reportPrivateUsage]
        assert dependency is not None
        return dependency.archived or dependency.task.frontmatter.status == "done"

    matches: list[tuple[bool, Path, Task]] = []
    for path, content in repo._ref_ticket_files(main_ref, dependency_id):  # pyright: ignore[reportPrivateUsage]
        try:
            task = parse(content)
        except TaskError as error:
            raise ChittyError(f"refs/heads/{main_branch}:{path}: {error}") from None
        matches.append((path.parent.name == ARCHIVE_DIR, path, task))
    if not matches:
        return False
    if len(matches) > 1:
        paths = ", ".join(str(path) for _, path, _ in matches)
        raise ChittyError(f"{dependency_id} is used by more than one file: {paths}")
    archived, _, task = matches[0]
    return archived or task.frontmatter.status == "done"


def ticket_action(repo: Repo, task_id: TaskId) -> NextAction:
    """Return the work or review action for an explicitly chosen ticket."""
    try:
        stored = repo.find(task_id)
    except ChittyError:
        raise ChittyError(f"cannot run {task_id}: unknown ticket") from None
    action = _ticket_action(repo, stored, refuse=True)
    assert action is not None
    return action


def next_action(
    repo: Repo,
    *,
    modes: tuple[Literal["work", "review", "errors"], ...] = (),
    owner: str | None = None,
    labels: Sequence[str] = (),
) -> NextAction:
    """Select the next ticket to review or work across every context."""
    return next_queue(repo, modes=modes, owner=owner, count=1, labels=labels)[0].action


def _queue_inputs(
    repo: Repo,
) -> tuple[tuple[TicketFacts, ...], dict[str, StoredTask], tuple[str, ...], frozenset[str]]:
    """Build the shared repository snapshot and plain-run selection settings."""
    locked = locks.locked_ids(repo.root)
    facts: list[TicketFacts] = []
    stored_by_id: dict[str, StoredTask] = {}
    for stored in repo.all_tasks():
        if stored.archived or stored.context not in repo.config.contexts:
            continue
        is_locked = str(stored.id) in locked
        fact = _selection_facts(repo, stored, locked=is_locked, dependencies=True)
        facts.append(fact)
        stored_by_id[str(stored.id)] = stored
    configured_order = STATUSES if repo.config.job_order is None else tuple(repo.config.job_order)
    order = tuple(status for status in configured_order if status != "error")
    return tuple(facts), stored_by_id, order, frozenset(repo.config.agent_commands)


def eventual_queue(repo: Repo) -> list[StoredTask]:
    """Return tickets a plain loop can eventually run, assuming success."""
    facts, stored_by_id, order, agent_owners = _queue_inputs(repo)
    selected = pure_eventual_queue(
        facts,
        order=order,
        priorities=repo.config.priority_names,
        agent_owners=agent_owners,
    )
    return [stored_by_id[fact.id] for fact in selected]


def next_queue(
    repo: Repo,
    *,
    modes: tuple[Literal["work", "review", "errors"], ...],
    owner: str | None,
    count: int,
    labels: Sequence[str] = (),
) -> list[QueuedTicket]:
    """Return up to count currently eligible tickets in runner order."""
    if owner == "":
        raise ChittyError("--owner must name an agent, not human or empty")
    if owner == "human":
        candidates = [
            task for context in repo.discovered_contexts() for task in repo.tasks(context, "active")
        ]
        tasks = human_tasks(candidates, repo.config.priority_names)
        statuses: set[str] = {"todo", "doing"} if "work" in modes else set()
        if "review" in modes:
            statuses.add("review")
        labels = tuple(dict.fromkeys(map(parse_label, labels)))
        tasks = [task for task in tasks if not modes or task.task.frontmatter.status in statuses]
        excluded = sum(not set(labels) <= set(task.task.frontmatter.labels) for task in tasks)
        tasks = [task for task in tasks if set(labels) <= set(task.task.frontmatter.labels)]
        if not tasks:
            message = (
                "no next ticket" if not modes else f"no next ticket for --mode {' or '.join(modes)}"
            )
            if labels:
                message += f"\n{excluded} eligible tickets excluded by labels"
            raise NoNextTicket(message)
        return [
            QueuedTicket(
                NextAction(
                    "review" if task.task.frontmatter.status == "review" else "work", task.id
                ),
                task.task.frontmatter.title,
            )
            for task in tasks[:count]
        ]
    facts, stored_by_id, order, agent_owners = _queue_inputs(repo)
    if "errors" in modes:
        order = ("error",)
    selected = ranked(
        tuple(facts),
        modes=modes,
        owner=owner,
        order=order,
        priorities=repo.config.priority_names,
        agent_owners=agent_owners,
        held=held_up(facts),
        priority_of={fact.id: fact.priority for fact in facts},
    )
    labels = tuple(dict.fromkeys(map(parse_label, labels)))
    excluded = sum(not set(labels) <= set(fact.labels) for fact in selected)
    selected = [fact for fact in selected if set(labels) <= set(fact.labels)]
    if not selected:
        message = (
            "no error ticket"
            if modes == ("errors",)
            else "no next ticket"
            if not modes
            else f"no next ticket for --mode {' or '.join(modes)}"
        )
        summary = empty_queue_summary(
            facts,
            modes=modes,
            owner=owner,
            order=order,
            agent_owners=agent_owners,
        )
        if labels:
            summary = "\n".join(
                filter(None, (summary, f"{excluded} eligible tickets excluded by labels"))
            )
        raise NoNextTicket(f"{message}\n{summary}" if summary else message)
    result: list[QueuedTicket] = []
    for fact in selected[:count]:
        stored = stored_by_id[fact.id]
        mode = "review" if stored.task.frontmatter.status == "review" else "work"
        result.append(QueuedTicket(NextAction(mode, stored.id), stored.task.frontmatter.title))
    return result


def matches(
    stored: StoredTask,
    statuses: Sequence[str],
    labels: Sequence[str],
    owner: str | None,
    search: str | None,
    due_before: date | None,
) -> bool:
    """Filter for `list`: any of the statuses, all of the labels."""
    fm = stored.task.frontmatter
    if statuses and fm.status not in statuses:
        return False
    if not set(labels) <= set(fm.labels):
        return False
    if owner is not None and fm.owner != owner:
        return False
    if due_before is not None and (fm.due is None or fm.due >= due_before):
        return False
    if search is None:
        return True
    data = stored.task.as_dict()
    criteria = [c["text"] for c in data["acceptance_criteria"]]
    texts = [fm.title, data["description"], data["plan"], data["notes"], *criteria]
    return any(search.casefold() in text.casefold() for text in texts if text)


def scan(
    context: Context, archived: bool, *, allow_any_prefix: bool = False
) -> list[tuple[Path, str | None]]:
    """Every entry in a context directory, with the reason it is invalid (if it is)."""
    directory = context.archive_directory if archived else context.directory
    if not directory.is_dir():
        return []
    entries: list[tuple[Path, str | None]] = []
    for path in sorted(directory.iterdir()):
        if ids.is_hidden_entry(path.name):
            continue
        if path.is_dir():
            if not archived and path.name == ARCHIVE_DIR:
                continue
            entries.append((path, "unexpected directory in a chitty context"))
            continue
        try:
            task_id, _ = ids.parse_filename(path.name)
        except ids.IdError as error:
            entries.append((path, str(error)))
            continue
        if not allow_any_prefix and task_id.prefix != context.prefix:
            message = f"prefix {task_id.prefix!r} does not belong in context {context.name!r}"
            entries.append((path, f"{message} (prefix {context.prefix!r})"))
            continue
        entries.append((path, None))
    return entries


def replace_pairs(text: str, pairs: Sequence[tuple[str, str]]) -> str:
    """Apply replacements in order, requiring each OLD exactly once as we go."""
    for old, new in pairs:
        count = text.count(old)
        if count == 1:
            text = text.replace(old, new)
            continue
        if count == 0 and old == old.strip() and any(c.isspace() for c in old):
            pattern = r"\s+".join(re.escape(part) for part in re.split(r"\s+", old))
            matches = list(re.finditer(pattern, text))
            count = len(matches)
            if count == 1:
                match = matches[0]
                text = text[: match.start()] + new + text[match.end() :]
                continue
        raise ChittyError(
            f"--replace-in-description OLD must occur exactly once; found {count} of {old!r}"
        )
    return text


def _history_action(edit: Edit) -> str | None:
    """Describe an edit's deliberate non-status changes as one History event."""
    actions: list[str] = []
    changes: list[str] = []
    if edit.title is not None:
        changes.append("title")
    if edit.add_labels or edit.rm_labels:
        changes.append("labels")
    if edit.priority is not None:
        changes.append("priority")
    if edit.due is not None:
        changes.append("due")
    if edit.difficulty is not None:
        changes.append("difficulty")
    if edit.owner is not None:
        changes.append("owner")
    if edit.depends_on or edit.rm_depends_on:
        changes.append("dependencies")
    if edit.description is not None or edit.replace_in_description:
        changes.append("description")
    if (
        edit.add_criteria
        or edit.replace_criteria is not None
        or edit.rm_criteria
        or edit.set_criteria
        or edit.uncheck
    ):
        changes.append("acceptance criteria")
    if edit.add_questions or edit.answers:
        changes.append("questions")
    for reference in edit.rm_notes:
        actions.append(f"removed note {reference}")
    if edit.set_notes is not None:
        actions.append("replaced notes")
    elif edit.note is not None or edit.notes:
        changes.append("notes")
    if edit.summary is not None:
        changes.append("summary")
    if changes:
        actions.append(f"changed {', '.join(changes)}")
    if edit.plan is not None:
        actions.append("wrote the plan")
    if edit.check:
        actions.append("ticked acceptance criteria")
    if edit.override_review_independence:
        actions.append("overrode review independence")
    if edit.cold_read:
        actions.append("cold read")
    if edit.event:
        actions.append(edit.event)
    return HISTORY_ACTION_SEPARATOR.join(actions) or None


def _update_list(
    current: list[str], add: Sequence[str], remove: Sequence[str], noun: str
) -> list[str]:
    missing = [item for item in remove if item not in current]
    if missing:
        raise ChittyError(f"no {noun} {missing[0]!r} to remove")
    kept = [item for item in current if item not in remove]
    return kept + [item for item in dict.fromkeys(add) if item not in kept]
