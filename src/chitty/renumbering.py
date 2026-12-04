"""Pure planning and rewriting for provisional task IDs."""

import re
from collections.abc import Mapping, Sequence

from chitty.errors import ChittyError
from chitty.ids import TaskId
from chitty.model import ACCEPTANCE_CRITERIA, HISTORY, SECTION_ORDER, Frontmatter, Task


def blocking_link(
    frontmatter: Frontmatter, mapping: Mapping[TaskId, TaskId]
) -> tuple[TaskId, str] | None:
    for link in frontmatter.depends_on:
        task_id = TaskId.parse(link)
        if task_id in mapping:
            return task_id, "depends_on"
    return None


def plan_renumbering(
    used: Mapping[str, set[int]], provisional: Sequence[TaskId], *, avoid: Mapping[str, set[int]]
) -> dict[TaskId, TaskId]:
    seen: set[TaskId] = set()
    for task_id in provisional:
        if task_id in seen:
            raise ChittyError(f"duplicate provisional task ID {task_id}")
        seen.add(task_id)

    result: dict[TaskId, TaskId] = {}
    by_prefix: dict[str, list[TaskId]] = {}
    for task_id in provisional:
        by_prefix.setdefault(task_id.prefix, []).append(task_id)
    for prefix, task_ids in by_prefix.items():
        number = max(used.get(prefix, set()), default=0)
        for task_id in sorted(task_ids):
            number += 1
            while number in avoid.get(prefix, set()) or number in used.get(prefix, set()):
                number += 1
            result[task_id] = TaskId(prefix, number)
    return result


def passed_over(
    used: Mapping[str, set[int]], avoid: Mapping[str, set[int]], mapping: Mapping[TaskId, TaskId]
) -> dict[str, list[int]]:
    highest: dict[str, int] = {}
    for new in mapping.values():
        assert isinstance(new.number, int)
        highest[new.prefix] = max(highest.get(new.prefix, 0), new.number)
    return {
        prefix: sorted(
            n for n in avoid.get(prefix, set()) if max(used.get(prefix, set()), default=0) < n < end
        )
        for prefix, end in highest.items()
    }


def rewrite_task(task: Task, mapping: Mapping[TaskId, TaskId]) -> Task:
    result = task
    title = replace_ids(task.frontmatter.title, mapping)
    if title != task.frontmatter.title:
        result = result.with_field("title", title)
    epic_labels = {f"epic:{old}": f"epic:{new}" for old, new in mapping.items()}
    labels = [epic_labels.get(label, label) for label in task.frontmatter.labels]
    if labels != task.frontmatter.labels:
        result = result.with_field("labels", labels)
    dependencies = [replace_ids(value, mapping) for value in task.frontmatter.depends_on]
    if dependencies != task.frontmatter.depends_on:
        result = result.with_field("depends_on", dependencies)
    for name in SECTION_ORDER:
        if name in (HISTORY, ACCEPTANCE_CRITERIA):
            continue
        text = task.section(name)
        if text is not None:
            rewritten = replace_ids(text, mapping)
            if rewritten != text:
                result = result.with_section(name, rewritten)
    for index, criterion in enumerate(task.criteria, 1):
        rewritten = replace_ids(criterion.text, mapping)
        if rewritten != criterion.text:
            result = result.with_criterion_text(index, rewritten)
    return result


def replace_ids(text: str, mapping: Mapping[TaskId, TaskId]) -> str:
    if not mapping:
        return text
    replacements = {str(old): str(new) for old, new in mapping.items()}
    alternatives = "|".join(
        re.escape(task_id) for task_id in sorted(replacements, key=len, reverse=True)
    )
    pattern = re.compile(rf"(?<![A-Za-z0-9-])(?:{alternatives})(?![A-Za-z0-9])")
    return pattern.sub(lambda match: replacements[match.group()], text)
