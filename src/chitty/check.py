"""Cross-file validation: every file parses, IDs are unique, references resolve."""

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Literal

from markdown_it import MarkdownIt

from chitty import git, ids
from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.model import (
    HISTORY,
    HISTORY_ACTION_SEPARATOR,
    HISTORY_EVENT_RE,
    HISTORY_LINE_RE,
    SectionName,
    Task,
    parse,
)
from chitty.store import ARCHIVE_DIR, Context, Repo, scan


def unfinished_landed(
    commits: Sequence[git.TrailerCommit], statuses: Mapping[TaskId, str],
    ticket_directories: Sequence[PurePosixPath],
) -> dict[TaskId, str]:
    result: dict[TaskId, str] = {}
    for commit in commits:
        if commit.subject.startswith("chitty: ") or not git.has_work_beyond_tickets(commit.paths, ticket_directories):
            continue
        for task_id in commit.task_ids:
            if task_id in statuses and statuses[task_id] != "done":
                result.setdefault(task_id, commit.sha)
    return result


@dataclass(frozen=True)
class Problem:
    path: Path
    message: str
    severity: Literal["error", "warning"] = "error"

    def __str__(self) -> str:
        prefix = "warning: " if self.severity == "warning" else ""
        return f"{self.path}: {prefix}{self.message}"


MARKDOWN = MarkdownIt("commonmark")
MARKDOWN_DELIMITERS = MarkdownIt("commonmark").disable("text_join")
MARKDOWN_FIELDS: tuple[SectionName, ...] = ("Description", "Plan", "Notes", "Summary")
DELIMITERS = "*_"
MAX_CRITERIA = 5
MAX_SPEC_WORDS = 500
MAX_TODO_NOTES_WORDS = 200
MAX_COLD_READS = 2


def cold_reads_since_retitle(history: str) -> int:
    """Count cold-read transitions after the most recent title change."""
    count = 0
    for line in history.splitlines():
        if transition := HISTORY_LINE_RE.fullmatch(line):
            count += transition["new"] == "cold-read"
        elif event := HISTORY_EVENT_RE.fullmatch(line):
            for action in event["action"].split(HISTORY_ACTION_SEPARATOR):
                if action.startswith("changed ") and "title" in action.removeprefix("changed ").split(", "):
                    count = 0
    return count


def errors(problems: Sequence[Problem]) -> list[Problem]:
    """Return diagnostics that prevent a command from succeeding."""
    return [problem for problem in problems if problem.severity == "error"]


def _formatter_escapes(character: str, text: str, index: int) -> bool:
    """Whether a literal delimiter needs escaping to remain literal Markdown."""
    before = text[index - 1] if index else ""
    after = text[index + 1] if index + 1 < len(text) else ""
    if before.isspace() and after.isspace():
        return False
    return not (character == "_" and before.isalnum() and after.isalnum())


def _markdown_warnings(path: Path, task: Task) -> list[Problem]:
    """Report Markdown that formatters will rewrite unexpectedly."""
    fields: list[tuple[str, str | None]] = [(name, task.section(name)) for name in MARKDOWN_FIELDS]
    fields += [
        (f"Acceptance Criteria #{index}", criterion.text)
        for index, criterion in enumerate(task.criteria, start=1)
    ]
    warnings: list[Problem] = []
    for field, text in fields:
        if text is None:
            continue
        tokens = MARKDOWN.parse(text)
        if field in MARKDOWN_FIELDS and any(
            token.type == "paragraph_open"
            and token.level == 0
            and token.map is not None
            and any(
                line.startswith((" ", "\t"))
                for line in text.split("\n")[token.map[0] + 1 : token.map[1]]
            )
            for token in tokens
        ):
            warnings.append(
                Problem(
                    path,
                    f"{field} has an indented line inside a paragraph; "
                    "put pasted output in a fenced code block",
                    "warning",
                )
            )
        seen: set[str] = set()
        for token in MARKDOWN_DELIMITERS.parseInline(text):
            for child in token.children or []:
                if child.type != "text":
                    continue
                for index, character in enumerate(child.content):
                    if (
                        character in DELIMITERS
                        and character not in seen
                        and _formatter_escapes(character, child.content, index)
                    ):
                        seen.add(character)
                        warnings.append(
                            Problem(
                                path,
                                f"{field} contains literal {character!r} Markdown delimiter; "
                                "use backticks for code",
                                "warning",
                            )
                        )
    return warnings


def fix(
    repo: Repo,
    contexts: Sequence[Context],
    paths: Sequence[Path],
    *,
    include_worktree_state: bool = True,
) -> tuple[list[Problem], list[Problem]]:
    """Repair safe problems, then return repairs and remaining problems."""
    repo.prepare_write()
    wanted = {path.resolve() for path in paths}
    fixed: list[Problem] = []
    skipped: list[Problem] = []
    counts: dict[TaskId, int] = defaultdict(int)
    for context in repo.discovered_contexts():
        for archived in (False, True):
            for path, problem in scan(context, archived, allow_any_prefix=True):
                if not problem:
                    counts[ids.parse_filename(path.name)[0]] += 1
    for context in contexts:
        for archived in (False, True):
            for path, problem in scan(context, archived, allow_any_prefix=True):
                if problem or (wanted and path.resolve() not in wanted):
                    continue
                try:
                    task = parse(path.read_text())
                    task_id, _slug = ids.parse_filename(path.name)
                except ChittyError:
                    continue
                source = repo.source_of(task_id)
                if source is not None and not (wanted and repo.planning_branch() is not None):
                    skipped.append(Problem(path, f"skipped: read from {source}", "warning"))
                    continue
                if counts[task_id] > 1:
                    skipped.append(
                        Problem(
                            path, f"skipped: {task_id} is used by more than one file", "warning"
                        )
                    )
                    continue
                try:
                    target = path.with_name(
                        ids.filename(task_id, ids.slugify(task.frontmatter.title))
                    )
                    if target != path:
                        if target.exists():
                            raise ChittyError(f"cannot rename to existing task file {target}")
                        git.move(repo.root, path, target)
                        fixed.append(Problem(path, f"renamed to {target.name}"))
                        path = target
                    canonical = [str(TaskId.parse(item)) for item in task.frontmatter.depends_on]
                    parent = task.frontmatter.parent
                    canonical_parent = str(TaskId.parse(parent)) if parent else None
                    had_dependencies = canonical != task.frontmatter.depends_on
                    if not had_dependencies and canonical_parent == parent:
                        continue
                    task = task.with_field("depends_on", canonical)
                    task = task.with_field("parent", canonical_parent)
                    path.write_text(task.render())
                    field = "depends_on IDs" if had_dependencies else "parent ID"
                    fixed.append(Problem(path, f"rewrote {field} as upper-case"))
                except ChittyError:
                    continue
    return fixed, skipped + check(
        repo, contexts, paths, include_worktree_state=include_worktree_state
    )


def _unfinished_landed_warnings(
    repo: Repo, tasks: Mapping[Path, Task], by_id: Mapping[TaskId, list[Path]]
) -> list[Problem]:
    statuses = {
        task_id: tasks[paths[0]].frontmatter.status
        for task_id, paths in by_id.items()
        if len(paths) == 1 and paths[0] in tasks and paths[0].parent.name != ARCHIVE_DIR
    }
    directories = [
        PurePosixPath(directory.relative_to(repo.root).as_posix())
        for context in repo.discovered_contexts()
        for directory in (context.directory, context.archive_directory)
    ]
    main = repo.config.main_branch
    landed = unfinished_landed(git.trailer_commits(repo.root, main), statuses, directories)
    return [
        Problem(by_id[task_id][0], f"commit {sha[:10]} on {main} has work for "
                f"{task_id}, which is {statuses[task_id]}", "warning")
        for task_id, sha in landed.items()
    ]


def check(
    repo: Repo,
    contexts: Sequence[Context],
    paths: Sequence[Path],
    *,
    include_worktree_state: bool = True,
) -> list[Problem]:
    """Problems in the given contexts, or only in the given paths if any are given.

    References are always resolved against the whole repo.
    """
    problems: list[Problem] = []
    by_id: dict[TaskId, list[Path]] = defaultdict(list)
    tasks: dict[Path, Task] = {}
    in_context: dict[Path, Context] = {}
    for context in repo.discovered_contexts():
        for archived in (False, True):
            for path, problem in scan(context, archived, allow_any_prefix=True):
                in_context[path] = context
                if problem:
                    problems.append(Problem(path, problem))
                    continue
                by_id[ids.parse_filename(path.name)[0]].append(path)
                try:
                    task = parse(path.read_text())
                    tasks[path] = task
                    priority = task.frontmatter.priority
                    if priority is not None and priority not in repo.config.priority_names:
                        problems.append(Problem(path, f"priority {priority!r} is not configured"))
                    problems += _markdown_warnings(path, task)
                    if (
                        task.frontmatter.status in {"to-plan", "planning", "cold-read", "todo"}
                        and len(task.criteria) > MAX_CRITERIA
                    ):
                        problems.append(
                            Problem(
                                path,
                                f"{len(task.criteria)} acceptance criteria; "
                                f"split tickets above {MAX_CRITERIA}",
                                "warning",
                            )
                        )
                    status = task.frontmatter.status
                    spec_words = len((task.section("Description") or "").split()) + sum(
                        len(criterion.text.split()) for criterion in task.criteria
                    )
                    if status in {"to-plan", "planning", "cold-read", "todo"} and spec_words > MAX_SPEC_WORDS:
                        problems.append(Problem(
                            path, f"specification has {spec_words} words; simplify or split "
                            f"tickets above {MAX_SPEC_WORDS} words", "warning"
                        ))
                    notes_words = len((task.section("Notes") or "").split())
                    if status == "todo" and notes_words > MAX_TODO_NOTES_WORDS:
                        problems.append(Problem(
                            path, f"notes have {notes_words} words; clear resolved notes with "
                            "--set-notes ''", "warning"
                        ))
                    cold_reads = cold_reads_since_retitle(task.section(HISTORY) or "")
                    if status in {"to-plan", "planning", "cold-read", "todo"} and cold_reads > MAX_COLD_READS:
                        problems.append(Problem(
                            path, f"{cold_reads} cold reads; simplify or split instead of another read",
                            "warning"
                        ))
                    task_id, _slug = ids.parse_filename(path.name)
                    expected_name = ids.filename(task_id, ids.slugify(task.frontmatter.title))
                    if path.name != expected_name:
                        problems.append(
                            Problem(
                                path,
                                f"filename slug is stale; expected {expected_name}",
                            )
                        )
                except ChittyError as error:
                    problems.append(Problem(path, str(error)))
    # A working branch may be dirty during development, but not while its
    # ticket is in review. Do not report other worktrees' changes from main.
    if (
        include_worktree_state
        and (repo.root / ".git").exists()
        and (branch := git.current_branch(repo.root))
    ):
        if branch == repo.config.main_branch:
            problems.extend(_unfinished_landed_warnings(repo, tasks, by_id))
        reviewed = [
            path
            for path, task in tasks.items()
            if task.frontmatter.status == "review"
            and str(ids.parse_filename(path.name)[0]).lower() == branch.lower()
        ]
        if reviewed and (uncommitted := git.uncommitted_paths(repo.root)):
            listed = ", ".join(f"`{path}`" for path in uncommitted)
            problems.extend(
                Problem(path, f"review worktree has uncommitted changes: {listed}")
                for path in reviewed
            )
    for task_id, task_paths in by_id.items():
        if len(task_paths) > 1:
            others = ", ".join(str(p) for p in task_paths)
            problems += [
                Problem(p, f"{task_id} is used by more than one file: {others}") for p in task_paths
            ]
    graph: dict[TaskId, set[TaskId]] = {
        task_id: set()
        for task_id, task_paths in by_id.items()
        if len(task_paths) == 1 and task_paths[0] in tasks
    }
    for path, task in tasks.items():
        own_id = ids.parse_filename(path.name)[0]
        for reference in task.frontmatter.depends_on:
            dependency = TaskId.parse(reference)
            if reference != str(dependency):
                problems.append(Problem(path, f"depends_on {reference!r} must be upper-case"))
            if dependency == own_id:
                problems.append(Problem(path, "depends_on lists the task itself"))
            elif len(by_id.get(dependency, [])) > 1:
                continue  # The duplicate files are already reported above.
            elif not repo.exists(dependency):
                problems.append(Problem(path, f"depends_on {reference}: no such task"))
            elif own_id in graph and dependency in graph:
                graph[own_id].add(dependency)
    parent_graph: dict[TaskId, set[TaskId]] = {task_id: set() for task_id in graph}
    for path, task in tasks.items():
        own_id = ids.parse_filename(path.name)[0]
        reference = task.frontmatter.parent
        if reference is None:
            continue
        parent = TaskId.parse(reference)
        if reference != str(parent):
            problems.append(Problem(path, f"parent {reference!r} must be upper-case"))
        if parent == own_id:
            problems.append(Problem(path, "parent lists the task itself"))
        elif len(by_id.get(parent, [])) > 1:
            continue  # The duplicate files are already reported above.
        elif not repo.exists(parent):
            problems.append(Problem(path, f"parent {reference}: no such task"))
        elif own_id in parent_graph and parent in parent_graph:
            parent_graph[own_id].add(parent)
    for cycle in _cycles(graph):
        names = ", ".join(str(task_id) for task_id in cycle)
        for task_id in cycle:
            problems.append(Problem(by_id[task_id][0], f"depends_on cycle: {names}"))
    for cycle in _cycles(parent_graph):
        names = ", ".join(str(task_id) for task_id in cycle)
        for task_id in cycle:
            problems.append(Problem(by_id[task_id][0], f"parent cycle: {names}"))

    if paths:
        wanted = {p.resolve() for p in paths}
        problems += [
            Problem(p, "not a task file in any chitty context")
            for p in sorted(wanted - set(in_context))
        ]
        return [p for p in problems if p.path in wanted]
    names = {c.name for c in contexts}
    if not names:
        names = {context.name for context in repo.discovered_contexts()}
    return [p for p in problems if p.path not in in_context or in_context[p.path].name in names]


def _cycles(graph: dict[TaskId, set[TaskId]]) -> list[tuple[TaskId, ...]]:
    """Return each cyclic strongly connected component, in stable order."""
    index = 0
    indices: dict[TaskId, int] = {}
    lowlinks: dict[TaskId, int] = {}
    stack: list[TaskId] = []
    on_stack: set[TaskId] = set()
    cycles: list[tuple[TaskId, ...]] = []

    def visit(task_id: TaskId) -> None:
        nonlocal index
        indices[task_id] = index
        lowlinks[task_id] = index
        index += 1
        stack.append(task_id)
        on_stack.add(task_id)
        for dependency in sorted(graph[task_id], key=str):
            if dependency not in indices:
                visit(dependency)
                lowlinks[task_id] = min(lowlinks[task_id], lowlinks[dependency])
            elif dependency in on_stack:
                lowlinks[task_id] = min(lowlinks[task_id], indices[dependency])
        if lowlinks[task_id] != indices[task_id]:
            return
        component: list[TaskId] = []
        while True:
            dependency = stack.pop()
            on_stack.remove(dependency)
            component.append(dependency)
            if dependency == task_id:
                break
        if len(component) > 1:
            cycles.append(tuple(sorted(component, key=str)))

    for task_id in sorted(graph, key=str):
        if task_id not in indices:
            visit(task_id)
    return sorted(cycles, key=lambda cycle: tuple(map(str, cycle)))
