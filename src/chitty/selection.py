"""Pure ticket eligibility and ordering rules for next-ticket selection."""

from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Literal

from chitty.ids import TaskId
from chitty.model import DEFAULT_LIST_STATUSES


@dataclass(frozen=True)
class DependencyFact:
    reference: str
    state: Literal["done", "unfinished", "broken"]
    error: str | None = None
    status: str | None = None


@dataclass(frozen=True)
class TicketFacts:
    id: str
    context: str
    status: str
    priority: str | None
    owner: str | None
    archived: bool
    locked: bool
    dependencies: tuple[DependencyFact, ...] = ()
    labels: tuple[str, ...] = ()
    conflict: str | None = None


STATUSES = ("review", "doing", "todo")
STATUS_RANK = {status: rank for rank, status in enumerate(STATUSES)}
MAX_EMPTY_QUEUE_BLOCKERS = 5
MODE_STATUSES: dict[str, tuple[str, ...]] = {
    "work": ("doing", "todo"),
    "review": ("review",),
    "errors": ("error",),
}


def mode_statuses(modes: tuple[str, ...]) -> set[str] | None:
    """Return allowed statuses, or None when no mode limits the choice."""
    if not modes:
        return None
    return {status for mode in modes for status in MODE_STATUSES[mode]}


def priority_rank(priority: str | None, priorities: Sequence[str]) -> int:
    """Return the configured position, placing unlisted names last."""
    name = "" if priority is None else priority
    return priorities.index(name) if name in priorities else len(priorities)


UNTESTABLE_OWNER = "untestable"
NEEDS_HUMAN_ORDER = (
    "error",
    "blocked",
    "to-approve",
    "to-plan",
    "planning",
    "cold-read",
    "todo",
    "doing",
    "review",
)


def selection_owner(fact: TicketFacts) -> str | None:
    """Return the owner selection uses: an unowned `untestable` label counts as that owner."""
    if fact.owner is None and UNTESTABLE_OWNER in fact.labels:
        return UNTESTABLE_OWNER
    return fact.owner


def needs_human(status: str, context: str, owner: str | None) -> bool:
    """Whether an active ticket waits on the person."""
    return status in {"error", "blocked", "to-approve"} or (
        status in DEFAULT_LIST_STATUSES
        and (context == "human" or owner in {"human", UNTESTABLE_OWNER})
    )


CONFLICT_GLYPH = "🔀"
DEPENDENCY_GLYPH = "🔗"
BLOCKER_GLYPH = "🚧"
BROKEN_DEPENDENCY_GLYPH = "💔"
HUMAN_GLYPH = "👤"
RUNNING_GLYPH = "🏃"
BRANCH_CHANGE_GLYPH = "🌿"


def blocking_ids(facts: Iterable[TicketFacts]) -> set[str]:
    """Return IDs named by active tickets waiting on unfinished dependencies."""
    result: set[str] = set()
    for fact in facts:
        if fact.archived or fact.status == "done":
            continue
        result.update(
            str(TaskId.parse(dependency.reference))
            for dependency in fact.dependencies
            if dependency.state == "unfinished"
        )
    return result


def held_up(facts: Iterable[TicketFacts]) -> dict[str, frozenset[str]]:
    """Find distinct transitive dependents of each given ticket."""
    facts = tuple(facts)
    reverse: dict[str, set[str]] = {fact.id: set() for fact in facts}
    for fact in facts:
        if fact.archived or fact.status == "done":
            continue
        for dependency in fact.dependencies:
            if dependency.state == "unfinished":
                target = str(TaskId.parse(dependency.reference))
                if target in reverse:
                    reverse[target].add(fact.id)
    result: dict[str, frozenset[str]] = {}
    for ticket_id, dependents in reverse.items():
        seen = {ticket_id}
        pending = list(dependents)
        while pending:
            current = pending.pop()
            if current not in seen:
                seen.add(current)
                pending.extend(reverse[current])
        result[ticket_id] = frozenset(seen - {ticket_id})
    return result


def effective_rank(
    fact: TicketFacts,
    held: Mapping[str, frozenset[str]],
    priority_of: Mapping[str, str | None],
    priorities: Sequence[str],
) -> int:
    """Rank a ticket by its own and its dependents' priorities."""
    return min(
        [priority_rank(fact.priority, priorities)]
        + [priority_rank(priority_of[ticket_id], priorities) for ticket_id in held[fact.id]]
    )


def blocker_marker(fact: TicketFacts, blocking: set[str]) -> str | None:
    """Mark active chain endpoints that have waiting dependents."""
    if fact.archived or fact.status == "done":
        return None
    if any(dependency.state in {"unfinished", "broken"} for dependency in fact.dependencies):
        return None
    return BLOCKER_GLYPH if str(TaskId.parse(fact.id)) in blocking else None


def _id_key(value: str) -> TaskId:
    return TaskId.parse(value)


def skip_reason(
    fact: TicketFacts, *, include_owner: bool = True, untestable_agent: bool = False
) -> str | None:
    """Explain why an active ticket cannot be selected, if applicable."""
    if fact.conflict is not None:
        return f"{CONFLICT_GLYPH} {fact.conflict}"
    if fact.archived or fact.status not in STATUS_RANK:
        return None
    if fact.locked:
        return f"{RUNNING_GLYPH} running"
    if fact.context == "human" or fact.owner == "human":
        return f"{HUMAN_GLYPH} human"
    if (
        include_owner
        and (owner := selection_owner(fact)) is not None
        and not (
            untestable_agent and owner == UNTESTABLE_OWNER and fact.status in {"todo", "doing"}
        )
    ):
        return f"{HUMAN_GLYPH} {owner}"
    if fact.status != "todo":
        return None
    return dependency_marker(fact)


def dependency_marker(fact: TicketFacts) -> str | None:
    """Describe unfinished dependencies, independently of selection status."""
    if fact.archived or fact.status == "done":
        return None
    unfinished: list[str] = []
    for dependency in fact.dependencies:
        if dependency.state == "broken":
            return (
                f"{BROKEN_DEPENDENCY_GLYPH} {fact.id} depends on "
                f"{dependency.reference}: {dependency.error}"
            )
        if dependency.state == "unfinished":
            suffix = " (dropped)" if dependency.status == "dropped" else ""
            unfinished.append(f"{dependency.reference}{suffix}")
    if unfinished:
        return f"{DEPENDENCY_GLYPH} waits on {', '.join(unfinished)}"
    return None


def empty_queue_summary(
    facts: Iterable[TicketFacts],
    *,
    modes: tuple[str, ...] = (),
    owner: str | None = None,
    order: tuple[str, ...] = STATUSES,
    untestable_agent: bool = False,
) -> str | None:
    """Summarise skipped in-scope tickets and their dependency chain ends."""
    facts = tuple(facts)
    by_id = {TaskId.parse(fact.id): fact for fact in facts}
    statuses = mode_statuses(modes)
    counts: Counter[str] = Counter()
    blockers: Counter[TaskId] = Counter()
    blocker_status: dict[TaskId, str | None] = {}
    for fact in facts:
        if not fact.archived and fact.status == "to-approve":
            counts["to approve"] += 1
            continue
        if fact.archived or fact.status not in order:
            continue
        if statuses is not None and fact.status not in statuses:
            continue
        reason = None
        if fact.conflict is not None:
            reason = "conflict"
        elif fact.status in STATUS_RANK and fact.locked:
            reason = "running"
        elif fact.status in STATUS_RANK and (fact.context == "human" or fact.owner == "human"):
            reason = "human"
        elif (
            fact.status in STATUS_RANK
            and owner is None
            and selection_owner(fact) == UNTESTABLE_OWNER
            and not (untestable_agent and fact.status in {"todo", "doing"})
        ):
            reason = "untestable"
        elif (
            fact.status in STATUS_RANK
            and owner is None
            and selection_owner(fact) is not None
            and not (
                untestable_agent
                and selection_owner(fact) == UNTESTABLE_OWNER
                and fact.status in {"todo", "doing"}
            )
        ):
            reason = "owned"
        elif owner is not None and selection_owner(fact) != owner:
            reason = f"not owned by {owner}"
        elif fact.status == "todo":
            if any(d.state == "broken" for d in fact.dependencies):
                reason = "broken dependency"
            elif any(d.state == "unfinished" for d in fact.dependencies):
                reason = "waiting"
                per_ticket: set[TaskId] = set()
                pending = [
                    (d, frozenset({TaskId.parse(fact.id)}))
                    for d in fact.dependencies
                    if d.state == "unfinished"
                ]
                while pending:
                    dependency, path = pending.pop()
                    task_id = TaskId.parse(dependency.reference)
                    target = by_id.get(task_id)
                    unfinished = (
                        [d for d in target.dependencies if d.state == "unfinished"]
                        if target is not None
                        else []
                    )
                    if task_id in path or not unfinished:
                        per_ticket.add(task_id)
                        blocker_status[task_id] = target.status if target else dependency.status
                    else:
                        pending.extend((d, path | {task_id}) for d in unfinished)
                blockers.update(per_ticket)
        if reason:
            counts[reason] += 1
    lines: list[str] = []
    if counts["waiting"]:
        ranked = sorted(blockers, key=lambda task_id: (-blockers[task_id], task_id))
        details: list[str] = []
        for task_id in ranked[:MAX_EMPTY_QUEUE_BLOCKERS]:
            status = blocker_status[task_id]
            details.append(
                f"{task_id}{f' ({status})' if status is not None else ''} "
                f"blocks {blockers[task_id]}"
            )
        extra = len(ranked) - MAX_EMPTY_QUEUE_BLOCKERS
        text = ", ".join(details)
        if extra > 0:
            text += f", and {extra} more"
        lines.append(f"{counts['waiting']} waiting: {text}")
    labels = (
        "to approve",
        "running",
        "human",
        "untestable",
        "owned" if owner is None else f"not owned by {owner}",
        "broken dependency",
        "conflict",
    )
    other = [f"{counts[label]} {label}" for label in labels if counts[label]]
    if other:
        lines.append(", ".join(other))
    return "\n".join(lines) or None


def choose(
    facts: tuple[TicketFacts, ...],
    *,
    priorities: Sequence[str],
    held: Mapping[str, frozenset[str]],
    priority_of: Mapping[str, str | None],
    modes: tuple[Literal["work", "review", "errors"], ...] = (),
    owner: str | None = None,
    order: tuple[str, ...] = STATUSES,
) -> TicketFacts | None:
    """Return the first eligible ticket, if any."""
    candidates = ranked(
        facts,
        priorities=priorities,
        held=held,
        priority_of=priority_of,
        modes=modes,
        owner=owner,
        order=order,
    )
    return candidates[0] if candidates else None


def eventual_queue(
    facts: tuple[TicketFacts, ...],
    *,
    order: tuple[str, ...],
    priorities: Sequence[str],
    untestable_agent: bool,
) -> list[TicketFacts]:
    """Simulate successful runs until no more tickets can be selected."""
    current = tuple(replace(fact, locked=False) for fact in facts)
    result: list[TicketFacts] = []
    while True:
        candidates = ranked(
            current,
            order=order,
            priorities=priorities,
            untestable_agent=untestable_agent,
            held=held_up(current),
            priority_of={fact.id: fact.priority for fact in current},
        )
        if not candidates:
            return result
        selected = candidates[0]
        result.append(selected)
        selected_id = TaskId.parse(selected.id)
        current = tuple(
            replace(
                fact,
                status="done" if fact.id == selected.id else fact.status,
                dependencies=tuple(
                    replace(dependency, state="done")
                    if TaskId.parse(dependency.reference) == selected_id
                    else dependency
                    for dependency in fact.dependencies
                ),
            )
            for fact in current
        )


def ranked(
    facts: tuple[TicketFacts, ...],
    *,
    priorities: Sequence[str],
    held: Mapping[str, frozenset[str]],
    priority_of: Mapping[str, str | None],
    modes: tuple[Literal["work", "review", "errors"], ...] = (),
    owner: str | None = None,
    order: tuple[str, ...] = STATUSES,
    untestable_agent: bool = False,
) -> list[TicketFacts]:
    """Return eligible tickets by status, bug, priority, dependents, and ID."""
    statuses = mode_statuses(modes)
    candidates: list[TicketFacts] = []
    for fact in facts:
        if fact.archived or fact.status not in order:
            continue
        if statuses is not None and fact.status not in statuses:
            continue
        if (
            skip_reason(fact, include_owner=owner is None, untestable_agent=untestable_agent)
            is not None
        ):
            continue
        if owner is not None and selection_owner(fact) != owner:
            continue
        candidates.append(fact)
    return sorted(
        candidates,
        key=lambda fact: (
            order.index(fact.status),
            "bug" not in fact.labels,
            effective_rank(fact, held, priority_of, priorities),
            -len(held[fact.id]),
            _id_key(fact.id),
        ),
    )
