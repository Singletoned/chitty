"""Cross-file validation: every file parses, IDs are unique, references resolve."""

import os
from collections import Counter, defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath
from typing import Literal, cast

from markdown_it import MarkdownIt

from chitty import git, ids
from chitty.config import CHITTY_VERSION, ignored_context_keys, read_repo_settings
from chitty.errors import ChittyError, ManagedGuideError
from chitty.ids import TaskId
from chitty.model import (
    HISTORY,
    HISTORY_ACTION_SEPARATOR,
    HISTORY_EVENT_RE,
    SECTION_ORDER,
    LegacyOwnerError,
    SectionName,
    Task,
    parse,
)
from chitty.shared_state import project_prefixes, record_project
from chitty.store import (
    ARCHIVE_DIR,
    Context,
    Repo,
    _managed_agents,  # pyright: ignore[reportPrivateUsage]
    managed_block,
    owner_to_label,
    scan,
)


def unfinished_landed(
    commits: Sequence[git.TrailerCommit],
    statuses: Mapping[TaskId, str],
    ticket_directories: Sequence[PurePosixPath],
) -> dict[TaskId, str]:
    result: dict[TaskId, str] = {}
    for commit in commits:
        if commit.subject.startswith("chitty: ") or not git.has_work_beyond_tickets(
            commit.paths, ticket_directories
        ):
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
MAX_TICKET_BYTES = 20_000
MAX_TODO_NOTES_WORDS = 200
MAX_COLD_READS = 2


def cold_reads_since_retitle(history: str) -> int:
    """Count cold-read events after the most recent title change."""
    count = 0
    for line in history.splitlines():
        if event := HISTORY_EVENT_RE.fullmatch(line):
            for action in event["action"].split(HISTORY_ACTION_SEPARATOR):
                if action == "cold read":
                    count += 1
                if action.startswith("changed ") and "title" in action.removeprefix(
                    "changed "
                ).split(", "):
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


def code_span_problems(text: str) -> list[str]:
    """Find unpaired backticks and code spans starting inside words."""
    problems: list[str] = []
    for token in MARKDOWN_DELIMITERS.parse(text):
        if token.type != "inline":
            continue
        assert token.map is not None
        line = token.map[0] + 1
        previous = None
        for child in token.children or []:
            if child.type == "text" and "`" in child.content:
                problems.append(f"unpaired backtick on line {line}")
            if (
                child.type == "code_inline"
                and previous is not None
                and previous.type == "text"
                and previous.content
                and previous.content[-1].isalnum()
            ):
                problems.append(f"code span starts inside a word on line {line}")
            previous = child
    return problems


def markdown_error(field: str, problems: list[str]) -> str:
    return f"{field} has broken backticks: {'; '.join(problems)}; check the pairs"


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
        if problems := code_span_problems(text):
            warnings.append(
                Problem(
                    path,
                    markdown_error(field, problems),
                    "error",
                )
            )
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
    for context in repo.contexts():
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
                    original = path.read_text()
                    migrated_owner = False
                    try:
                        task = parse(original)
                    # Legacy migration code: remove once all repositories have been converted.
                    except LegacyOwnerError:
                        task = parse(owner_to_label(original))
                        migrated_owner = True
                    task_id, _slug = ids.parse_filename(path.name)
                except ChittyError:
                    continue
                source = repo.source_of(task_id)
                if source is not None and not (wanted and repo.planning_branch() is not None):
                    _, copies = repo._source_files(task_id)  # pyright: ignore[reportPrivateUsage]
                    same_copy = copies == [(path.relative_to(repo.root), original)]
                    if not (migrated_owner and same_copy):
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
                    if canonical != task.frontmatter.depends_on:
                        task = task.with_field("depends_on", canonical)
                        fixed.append(Problem(path, "rewrote depends_on IDs as upper-case"))
                    if task.render() != original:
                        path.write_text(task.render())
                        if migrated_owner:
                            fixed.append(Problem(path, "migrated legacy owner to label"))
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
        for context in repo.contexts()
        for directory in (context.directory, context.archive_directory)
    ]
    main = repo.main_branch()
    landed = unfinished_landed(git.trailer_commits(repo.root, main), statuses, directories)
    return [
        Problem(
            by_id[task_id][0],
            f"commit {sha[:10]} on {main} has work for {task_id}, which is {statuses[task_id]}",
            "warning",
        )
        for task_id, sha in landed.items()
    ]


def _blocked_warnings(
    tasks: Mapping[Path, Task], by_id: Mapping[TaskId, list[Path]]
) -> list[Problem]:
    finished = {
        task_id
        for task_id, paths in by_id.items()
        if len(paths) == 1
        and paths[0] in tasks
        and (paths[0].parent.name == ARCHIVE_DIR or tasks[paths[0]].frontmatter.status == "done")
    }
    return [
        Problem(
            path,
            "blocked, but every depends_on ticket is done; move it on or drop the dependencies",
            "warning",
        )
        for path, task in tasks.items()
        if task.frontmatter.status == "blocked"
        and task.frontmatter.depends_on
        and all(TaskId.parse(reference) in finished for reference in task.frontmatter.depends_on)
    ]


def _guide_warnings(repo: Repo) -> list[Problem]:
    agents = repo.root / "AGENTS.md"
    if not agents.exists():
        return []
    existing = agents.read_text()
    try:
        block = managed_block(existing)
    except ManagedGuideError:
        # Let the renderer provide the diagnostic with repair advice.
        block = existing
    if block is None:
        return []
    try:
        updated = _managed_agents(existing, agents, repo.config.workflow)
    except ManagedGuideError as error:
        return [Problem(agents, str(error), "warning")]
    if existing != updated:
        return [
            Problem(
                agents,
                f"the Chitty guide block differs from what chitty {CHITTY_VERSION} writes "
                f'for workflow = "{repo.config.workflow}"; '
                "re-run chitty init",
                "warning",
            )
        ]
    return []


def _context_warnings(repo: Repo) -> list[Problem]:
    source, settings = read_repo_settings(repo.root)
    if not isinstance(settings, Mapping):
        return []
    return [
        Problem(
            source,
            f"contexts.{name}: ignored keys {', '.join(repr(key) for key in keys)}; "
            "delete them because contexts were removed",
            "warning",
        )
        for name, keys in ignored_context_keys(cast(Mapping[str, object], settings)).items()
    ]


def _prefix_warnings(repo: Repo) -> list[Problem]:
    prefix = repo.config.contexts[repo.config.default_context].prefix
    others = [name for name in project_prefixes().get(prefix, []) if name != repo.config.project]
    if not others:
        return []
    source, _ = read_repo_settings(repo.root)
    return [
        Problem(
            source,
            f"prefix {prefix} is also used by {', '.join(others)}; "
            "choose a unique prefix (see chitty init)",
            "warning",
        )
    ]


def check_paths(repo: Repo, arguments: Sequence[str]) -> list[Path]:
    """Expand IDs to their checkout files, leaving paths unchanged."""
    result: list[Path] = []
    for argument in arguments:
        if "/" in argument:
            result.append(Path(argument))
            continue
        try:
            task_id = repo.resolve(argument)
        except ids.IdError:
            result.append(Path(argument))
            continue
        matches = [
            path
            for context in repo.contexts()
            for archived in (False, True)
            for path, problem in scan(context, archived, allow_any_prefix=True)
            if problem is None and ids.parse_filename(path.name)[0] == task_id
        ]
        if not matches:
            raise ChittyError(f"no file for {task_id} in this checkout")
        result.extend(matches)
    return result


def _has_ticket_files(directory: Path) -> bool:
    if not directory.is_dir():
        return False
    for path in directory.iterdir():
        if not path.is_file() or ids.is_hidden_entry(path.name):
            continue
        try:
            ids.parse_filename(path.name)
        except ids.IdError:
            continue
        return True
    return False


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
    if (
        not paths
        and repo.config.project
        and os.environ.get("CHITTY_READ_ONLY") != "1"
        and not git.is_linked_worktree(repo.root)
    ):
        record_project(
            repo.config.project, repo.config.contexts[repo.config.default_context].prefix
        )
    problems: list[Problem] = (
        _guide_warnings(repo) + _context_warnings(repo) + _prefix_warnings(repo)
        if not paths
        else []
    )
    if not paths:
        root = repo.root / "chitty"
        if root.is_dir():
            for folder in sorted(root.iterdir()):
                if not folder.is_dir() or folder.name == "tasks":
                    continue
                if any(
                    _has_ticket_files(directory) for directory in (folder, folder / ARCHIVE_DIR)
                ):
                    problems.append(Problem(folder, "tickets in old folder; run `chitty init`"))
    wanted = {path.resolve() for path in paths}
    by_id: dict[TaskId, list[Path]] = defaultdict(list)
    tasks: dict[Path, Task] = {}
    in_context: dict[Path, Context] = {}
    for context in repo.contexts():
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
                    if wanted and path.resolve() not in wanted:
                        continue
                    priority = task.frontmatter.priority
                    if priority is not None and priority not in repo.config.priority_names:
                        problems.append(Problem(path, f"priority {priority!r} is not configured"))
                    markdown_problems = _markdown_warnings(path, task)
                    if archived:
                        markdown_problems = [
                            replace(p, severity="warning") for p in markdown_problems
                        ]
                    problems += markdown_problems
                    for reference, count in Counter(task.note_references()).items():
                        if count > 1:
                            problems.append(Problem(path, f"duplicate note reference: {reference}"))
                    if (
                        task.frontmatter.status
                        in {"to-plan", "planning", "cold-read", "to-approve", "todo"}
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
                    if (
                        status in {"to-plan", "planning", "cold-read", "to-approve", "todo"}
                        and spec_words > MAX_SPEC_WORDS
                    ):
                        problems.append(
                            Problem(
                                path,
                                f"specification has {spec_words} words; simplify or split "
                                f"tickets above {MAX_SPEC_WORDS} words",
                                "warning",
                            )
                        )
                    if status in {"to-plan", "planning", "cold-read", "to-approve", "todo"}:
                        size = path.stat().st_size
                        if size > MAX_TICKET_BYTES:
                            section_sizes = {
                                name: len((task.section(name) or "").encode("utf-8"))
                                for name in SECTION_ORDER
                            }
                            largest = max(SECTION_ORDER, key=section_sizes.__getitem__)
                            problems.append(
                                Problem(
                                    path,
                                    f"ticket file is {size} bytes; trim it below "
                                    f"{MAX_TICKET_BYTES} "
                                    f"(largest section: {largest}, {section_sizes[largest]} bytes)",
                                    "warning",
                                )
                            )
                    notes_words = len((task.section("Notes") or "").split())
                    if status in {"to-approve", "todo"} and notes_words > MAX_TODO_NOTES_WORDS:
                        problems.append(
                            Problem(
                                path,
                                f"notes have {notes_words} words; clear resolved notes with "
                                "--set-notes ''",
                                "warning",
                            )
                        )
                    cold_reads = cold_reads_since_retitle(task.section(HISTORY) or "")
                    if (
                        status in {"to-plan", "planning", "cold-read", "to-approve", "todo"}
                        and cold_reads > MAX_COLD_READS
                    ):
                        problems.append(
                            Problem(
                                path,
                                f"{cold_reads} cold reads; if reads keep finding "
                                "blockers, simplify or split the ticket",
                                "warning",
                            )
                        )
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
    problems.extend(_blocked_warnings(tasks, by_id))
    # A working branch may be dirty during development, but not while its
    # ticket is in review. Do not report other worktrees' changes from main.
    if (
        include_worktree_state
        and (repo.root / ".git").exists()
        and (branch := git.current_branch(repo.root))
    ):
        if branch == repo.main_branch():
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
            if dependency.prefix == "REQ":
                from chitty.shared_state import request_status

                try:
                    request_status(str(dependency))
                except ChittyError as error:
                    problems.append(Problem(path, f"depends_on {reference}: {error}"))
                continue
            if dependency == own_id:
                problems.append(Problem(path, "depends_on lists the task itself"))
            elif len(by_id.get(dependency, [])) > 1:
                continue  # The duplicate files are already reported above.
            elif not repo.exists(dependency):
                problems.append(Problem(path, f"depends_on {reference}: no such task"))
            elif own_id in graph and dependency in graph:
                graph[own_id].add(dependency)
    for cycle in _cycles(graph):
        names = ", ".join(str(task_id) for task_id in cycle)
        for task_id in cycle:
            problems.append(Problem(by_id[task_id][0], f"depends_on cycle: {names}"))

    if paths:
        problems += [
            Problem(p, "not a task file in any chitty context")
            for p in sorted(wanted - set(in_context))
        ]
        return [p for p in problems if p.path in wanted]
    names = {c.name for c in contexts}
    if not names:
        names = {context.name for context in repo.contexts()}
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
