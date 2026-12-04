"""Pure conversion of one legacy Backlog.md task file."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, cast

import yaml

from chitty import git, ids
from chitty.actor import actor
from chitty.model import (
    DESCRIPTION,
    FENCE_OPEN_RE,
    NOTES,
    PLAN,
    SECTION_ORDER,
    SETEXT_UNDERLINE_RE,
    SUMMARY,
    SectionName,
    Task,
    TaskError,
    new_task,
)
from chitty.store import Change, Context, Repo, StoredTask, managed_guide

STATUS = {"To Do": "todo", "In Progress": "doing", "Done": "done"}
SECTIONS: dict[str, SectionName] = {
    "Description": DESCRIPTION,
    "Implementation Plan": PLAN,
    "Implementation Notes": NOTES,
    "Final Summary": SUMMARY,
    "Comments": NOTES,
}
MARKER = re.compile(r"<!-- (?:SECTION:[A-Z_]+:(?:BEGIN|END)|AC:(?:BEGIN|END)) -->\n?")
HEADING = re.compile(r"^## (.+)$", re.MULTILINE)
CRITERION = re.compile(r"^- \[([ xX])\] (?:#\d+ )?(.*)$", re.MULTILINE)


@dataclass(frozen=True)
class ConvertedTask:
    old_id: str
    task: Task
    reports: tuple[str, ...]
    dependencies: tuple[str, ...] = ()
    declared_status: str | None = None


@dataclass(frozen=True)
class RenumberedTask:
    old_id: str
    new_id: str
    task: Task
    reports: tuple[str, ...]


def convert(
    path: Path, *, draft: bool = False, declared_statuses: frozenset[str] = frozenset()
) -> ConvertedTask:
    """Map one legacy task without allocating an ID or writing a file."""
    text = path.read_text()
    if not text.startswith("---\n"):
        raise ValueError(f"{path}: missing YAML frontmatter")
    _, raw, body = text.split("---\n", 2)
    loaded = yaml.safe_load(raw)
    if not isinstance(loaded, Mapping):
        raise TypeError(f"{path}: frontmatter must be a mapping")
    fields = cast(Mapping[str, Any], loaded)
    old_id = str(fields["id"])
    try:
        return _convert_fields(fields, body, old_id, draft, declared_statuses)
    except TaskError as error:
        raise TaskError(f"{path} ({old_id}): {error}") from error


def _convert_fields(
    fields: Mapping[str, Any],
    body: str,
    old_id: str,
    draft: bool,
    declared_statuses: frozenset[str],
) -> ConvertedTask:
    status = str(fields.get("status", "Draft"))
    reports: list[str] = []
    mapped_status = "backlog" if draft else STATUS.get(status, "backlog")
    notes: list[str] = []
    declared_status = status if mapped_status == "backlog" and status in declared_statuses else None
    if mapped_status == "backlog":
        if declared_status is None:
            reports.append(f"{old_id}: unknown status {status!r}")
        notes.append(f"Backlog.md status: {status}")
    sections = _sections(body, old_id, reports)
    descriptions = sections.pop(DESCRIPTION, "Imported from Backlog.md.")
    for key, heading in (("references", "References"), ("modified_files", "Modified files")):
        values = list(fields.get(key) or [])
        if values:
            descriptions += f"\n\n### {heading}\n\n" + "\n".join(f"- {value}" for value in values)
    criteria = [text for _, text in CRITERION.findall(body)]
    raw_dependencies = cast(list[Any], fields.get("dependencies") or [])
    dependencies = tuple(str(value) for value in raw_dependencies)
    task = new_task(
        str(fields["title"]),
        date.fromisoformat(str(fields["created_date"])[:10]),
        sanitize_section_text(descriptions),
        criteria,
        {
            "status": mapped_status,
            "labels": list(fields.get("labels") or []),
            "priority": fields.get("priority"),
            "owner": (fields.get("assignee") or [None])[0],
            "depends_on": [value for value in dependencies if re.fullmatch(r"TASK-\d+", value)],
        },
    )
    checked = [
        index + 1 for index, (mark, _) in enumerate(CRITERION.findall(body)) if mark.lower() == "x"
    ]
    task = task.with_criteria((), (), (), checked, ())
    for name, content in sections.items():
        task = task.with_section(name, sanitize_section_text(content))
    for note in notes:
        task = task.with_note(note)
    return ConvertedTask(old_id, task, tuple(reports), dependencies, declared_status)


def sanitize_section_text(text: str) -> str:
    """Separate setext underlines outside fenced code blocks."""
    lines: list[str] = []
    fence: str | None = None
    for line in text.splitlines(keepends=True):
        if fence is not None:
            if re.fullmatch(rf" {{0,3}}{fence[0]}{{{len(fence)},}}[ \t]*\n?", line):
                fence = None
        elif opening := FENCE_OPEN_RE.match(line):
            fence = opening[1]
        elif lines and lines[-1].strip() and SETEXT_UNDERLINE_RE.fullmatch(line.rstrip("\n")):
            lines.append("\n")
        lines.append(line)
    return "".join(lines)


def renumber(tasks: list[ConvertedTask], prefix: str) -> list[RenumberedTask]:
    """Give subtasks flat IDs, rewrite known references, and preserve provenance."""
    numbers = {
        int(match.group(1)) for item in tasks if (match := re.fullmatch(r"TASK-(\d+)", item.old_id))
    }
    next_number = max(numbers, default=0) + 1
    mapping: dict[str, str] = {}
    parents: dict[str, str] = {}
    for item in tasks:
        match = re.fullmatch(r"TASK-(\d+)(?:\.(\d+))?", item.old_id)
        if match is None:
            if not re.fullmatch(r"TASK-[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*", item.old_id):
                raise ValueError(f"unsupported Backlog.md ID {item.old_id!r}")
            mapping[item.old_id] = f"{prefix}-{next_number}"
            next_number += 1
            continue
        number, subtask = match.groups()
        if subtask is None:
            mapping[item.old_id] = f"{prefix}-{number}"
        else:
            mapping[item.old_id] = f"{prefix}-{next_number}"
            parents[item.old_id] = f"{prefix}-{number}"
            next_number += 1
    return [_renumber(item, mapping, parents) for item in tasks]


def _renumber(
    item: ConvertedTask, mapping: Mapping[str, str], parents: Mapping[str, str]
) -> RenumberedTask:
    reports = list(item.reports)
    task = item.task
    legacy_dependencies = item.dependencies or tuple(task.frontmatter.depends_on)
    dependencies: list[str] = []
    for value in legacy_dependencies:
        if value in mapping:
            dependencies.append(mapping[value])
        else:
            reports.append(f"{item.old_id}: reference to unknown ID {value}")
    task = task.with_field("depends_on", dependencies)
    if item.old_id in parents:
        label = f"epic:{parents[item.old_id]}"
        if label not in task.frontmatter.labels:
            task = task.with_field("labels", [*task.frontmatter.labels, label])
    for section in SECTION_ORDER:
        if section == "Acceptance Criteria":
            continue
        content = task.section(section)
        if content:
            task = task.with_section(section, _rewrite(content, mapping, reports, item.old_id))
    task = task.with_note(f"Backlog.md ID: {item.old_id}")
    return RenumberedTask(item.old_id, mapping[item.old_id], task, tuple(reports))


def _rewrite(value: str, mapping: Mapping[str, str], reports: list[str], old_id: str) -> str:
    def replace(match: re.Match[str]) -> str:
        reference = match.group()
        if reference not in mapping:
            reports.append(f"{old_id}: reference to unknown ID {reference}")
            return reference
        return mapping[reference]

    custom = sorted(
        (key for key in mapping if not re.fullmatch(r"TASK-\d+(?:\.\d+)?", key)),
        key=len,
        reverse=True,
    )
    alternatives = "|".join([*(re.escape(key) for key in custom), r"TASK-\d+(?:\.\d+)?"])
    return re.sub(
        rf"(?<![A-Za-z0-9_.-])(?:{alternatives})(?![A-Za-z0-9_-]|\.[A-Za-z0-9])", replace, value
    )


def import_directory(
    source: Path,
    repo: Repo,
    destination: Context,
    agents: Path | None = None,
    keep_source: bool = False,
) -> list[str]:
    """Convert a legacy backlog after all source files validate successfully."""
    with repo.write_lock():
        repo.prepare_write()
        git.require_clean(repo.root)
        prefix = destination.prefix
        locations = (
            ("tasks", False, False),
            ("drafts", True, False),
            ("completed", False, True),
            ("archive", False, True),
        )
        config_path = source / "config.yml"
        declared_statuses = _declared_statuses(config_path)
        converted: list[ConvertedTask] = []
        source_paths: list[Path] = [config_path] if config_path.exists() else []
        archived_ids: set[str] = set()
        reports: list[str] = []
        for name, draft, archived in locations:
            directory = source / name
            if not directory.exists():
                continue
            for path in sorted(directory.glob("*.md")):
                item = convert(path, draft=draft, declared_statuses=declared_statuses)
                converted.append(item)
                source_paths.append(path)
                if archived:
                    archived_ids.add(item.old_id)
                reports.extend(item.reports)
            reports.extend(
                f"left non-task file: {path}"
                for path in sorted(directory.iterdir())
                if path.suffix != ".md"
            )
        for status, count in sorted(
            Counter(item.declared_status for item in converted if item.declared_status).items()
        ):
            reports.append(f"{count} tasks: {status} -> backlog")
        numbered = renumber(converted, prefix)
        reports.extend(
            report for item in numbered for report in item.reports if report not in reports
        )
        unresolved = [report for report in reports if "reference to unknown ID" in report]
        if unresolved:
            raise ValueError("cannot import with unresolved references: " + "; ".join(unresolved))
        deleted_ids = {
            item.new_id
            for item in numbered
            if item.old_id in archived_ids and repo.config.archive == "delete"
        }
        retained = [
            item
            for item in numbered
            if not (item.old_id in archived_ids and repo.config.archive == "delete")
        ]
        retained = [_without_deleted_references(item, deleted_ids) for item in retained]
        _validate_relationships(retained)
        sources_to_remove = [] if keep_source else source_paths
        removed_sources: dict[Path, tuple[bytes, str]] = {}
        stored: list[StoredTask] = []
        written_paths: list[Path] = []
        agent_path: Path | None = None
        previous_agents: str | None = None
        try:
            for item in retained:
                archived = item.old_id in archived_ids
                task = item.task.with_history_event(datetime.now(UTC), actor(), "imported task")
                if archived:
                    task = task.with_legacy_history(
                        date.today(), task.frontmatter.status, "archived"
                    )
                task_id = ids.TaskId.parse(item.new_id)
                directory = destination.archive_directory if archived else destination.directory
                path = directory / ids.filename(task_id, ids.slugify(task.frontmatter.title))
                directory.mkdir(parents=True, exist_ok=True)
                written_paths.append(path)
                path.write_text(task.render())
                stored.append(StoredTask(task_id, destination.name, path, archived, task))
            agent_path = agents if stored and agents and agents.exists() else None
            if agent_path:
                previous_agents = agent_path.read_text()
                marker_pattern = (
                    r"(?ms)<!-- BACKLOG\.MD GUIDELINES START -->.*?"
                    r"<!-- BACKLOG\.MD GUIDELINES END -->\n?"
                )
                updated, count = re.subn(marker_pattern, "", previous_agents)
                if not count:
                    pattern = r"(?ms)^## Backlog\.md Workflow\n.*?(?=^## |\Z)"
                    replacement = (
                        ""
                        if "## Chitty" in previous_agents
                        else managed_guide(repo.config.workflow).rstrip() + "\n"
                    )
                    updated, count = re.subn(pattern, replacement, previous_agents)
                if count:
                    agent_path.write_text(updated)
                else:
                    previous_agents = None
            if sources_to_remove:
                removed_sources = git.remove_sources(repo.root, sources_to_remove)
            if stored:
                paths = [*written_paths, *sources_to_remove]
                if agent_path and previous_agents is not None:
                    paths.append(agent_path)
                repo.finalize(Change(stored[-1], tuple(paths), tuple(stored)), "import")
        except BaseException:
            if removed_sources:
                git.restore_sources(repo.root, removed_sources)
            for path in written_paths:
                path.unlink(missing_ok=True)
            if agent_path and previous_agents is not None:
                agent_path.write_text(previous_agents)
            raise
        for path in sources_to_remove:
            parent = path.parent
            while parent != source.parent:
                try:
                    parent.rmdir()
                except OSError:
                    break
                parent = parent.parent
        for name in ("decisions", "docs", "milestones"):
            if (source / name).exists():
                reports.append(f"left non-task directory: {source / name}")
        return reports


def _declared_statuses(path: Path) -> frozenset[str]:
    if not path.exists():
        return frozenset()
    loaded = yaml.safe_load(path.read_text())
    if not isinstance(loaded, Mapping):
        raise TypeError(f"{path}: config must be a mapping")
    config = cast(Mapping[str, object], loaded)
    raw_statuses = config.get("statuses", [])
    if not isinstance(raw_statuses, list):
        raise TypeError(f"{path}: statuses must be a list of strings")
    statuses = cast(list[object], raw_statuses)
    if not all(isinstance(status, str) for status in statuses):
        raise TypeError(f"{path}: statuses must be a list of strings")
    return frozenset(cast(list[str], statuses))


def _without_deleted_references(item: RenumberedTask, deleted_ids: set[str]) -> RenumberedTask:
    """Apply delete-mode relationship semantics to an imported task."""
    task = item.task
    dependencies = [
        reference for reference in task.frontmatter.depends_on if reference not in deleted_ids
    ]
    if dependencies != task.frontmatter.depends_on:
        task = task.with_field("depends_on", dependencies)
    return replace(item, task=task)


def _validate_relationships(tasks: list[RenumberedTask]) -> None:
    """Reject generated dependency relationships before writing files."""
    by_id: dict[ids.TaskId, list[RenumberedTask]] = {}
    for item in tasks:
        by_id.setdefault(ids.TaskId.parse(item.new_id), []).append(item)
    dependencies: dict[ids.TaskId, set[ids.TaskId]] = {task_id: set() for task_id in by_id}
    problems = [
        f"{task_id} is used by more than one imported task"
        for task_id, items in by_id.items()
        if len(items) > 1
    ]
    for task_id, items in by_id.items():
        if len(items) > 1:
            continue
        item = items[0]
        for reference in item.task.frontmatter.depends_on:
            dependency = ids.TaskId.parse(reference)
            if dependency == task_id:
                problems.append(f"{task_id}: depends_on lists the task itself")
            elif dependency not in by_id:
                problems.append(f"{task_id}: depends_on {reference}: no such task")
            else:
                dependencies[task_id].add(dependency)
    for cycle in _cycles(dependencies):
        problems.append(f"depends_on cycle: {', '.join(map(str, cycle))}")
    if problems:
        raise ValueError("cannot import invalid task relationships: " + "; ".join(problems))


def _cycles(graph: dict[ids.TaskId, set[ids.TaskId]]) -> list[tuple[ids.TaskId, ...]]:
    """Return each cyclic strongly connected component in stable order."""
    index = 0
    indices: dict[ids.TaskId, int] = {}
    lowlinks: dict[ids.TaskId, int] = {}
    stack: list[ids.TaskId] = []
    on_stack: set[ids.TaskId] = set()
    cycles: list[tuple[ids.TaskId, ...]] = []

    def visit(task_id: ids.TaskId) -> None:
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
        component: list[ids.TaskId] = []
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


def _sections(body: str, old_id: str, reports: list[str]) -> dict[SectionName, str]:
    cleaned = MARKER.sub("", body).strip()
    matches = list(HEADING.finditer(cleaned))
    result: dict[SectionName, str] = {}
    current: SectionName = DESCRIPTION
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(cleaned)
        content = cleaned[match.end() : end].strip()
        heading = match.group(1)
        if heading == "Acceptance Criteria":
            continue
        target = SECTIONS.get(heading)
        if target is None:
            reports.append(f"{old_id}: demoted heading {heading!r}")
            result[current] = (result.get(current, "") + f"\n\n### {heading}\n\n{content}").strip()
            continue
        current = target
        separator = "\n\n" if result.get(target) else ""
        result[target] = (result.get(target, "") + separator + content).strip()
    return result
