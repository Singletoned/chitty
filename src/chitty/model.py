"""Parse, validate and patch a single task file.

Serialisation is a patch over the original text: the file is split into
spans (one per top-level frontmatter key, one per `##` section, one per
acceptance criterion) and only the spans an edit touches are rewritten.
Every edit re-parses its own output, so an edit can never produce a file
that `parse` would reject.
"""

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from itertools import combinations
from typing import Any, Final, Literal, cast

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator

from chitty.errors import ChittyError
from chitty.ids import ID_RE
from chitty.markdown import escape_literal_asterisks

STATUSES = (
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
)
RENUMBERABLE_STATUSES = STATUSES[: STATUSES.index("doing")]

# What `list` shows without a status filter: active statuses except backlog.
DEFAULT_LIST_STATUSES = (
    "to-plan",
    "planning",
    "cold-read",
    "to-approve",
    "todo",
    "doing",
    "blocked",
    "error",
    "review",
)
STATUS_GLYPHS = {
    "backlog": "💤",
    "to-plan": "📥",
    "planning": "📝",
    "cold-read": "🔎",
    "to-approve": "🛂",
    "todo": "📋",
    "doing": "🔨",
    "blocked": "⛔",
    "error": "💥",
    "review": "👀",
    "done": "✅",
    "dropped": "🚫",
}
EPIC_GLYPH = "🧩"
LABEL_GLYPHS = {
    "bug": "🐞",
    "untestable": "🙋",
    "needs-minor": "📣",
    "blocks-release": "🛑",
    "parent": "👑",
    "quick-win": "⚡",
    "guide": "📖",
    "needs-discussion": "💬",
    "question": "❓",
}


def label_glyphs(labels: list[str], *, open_questions: bool) -> list[tuple[str, str]]:
    """Return ordered glyphs and their meanings for a set of labels."""
    result: list[tuple[str, str]] = []
    for label, glyph in LABEL_GLYPHS.items():
        meanings = [f"Label: {label}"] if label in labels else []
        if label == "question" and open_questions:
            meanings.append("Open questions")
        if meanings:
            result.append((glyph, "; ".join(meanings)))
    epics = sorted(label for label in labels if label.startswith("epic:"))
    if epics:
        result.append((EPIC_GLYPH, "Labels: " + ", ".join(epics)))
    return result


def label_text(labels: list[str]) -> str:
    remaining = sorted(
        format_label(label)
        for label in labels
        if label not in LABEL_GLYPHS and not label.startswith(("epic:", "owner:"))
    )
    return " ".join(remaining)


def label_summary(labels: list[str], *, open_questions: bool) -> str:
    """Summarise known labels as glyphs and retain other labels as text."""
    glyphs = "".join(glyph for glyph, _ in label_glyphs(labels, open_questions=open_questions))
    return " ".join(part for part in (glyphs, label_text(labels)) if part)


STATUS_LABELS = {
    "backlog": "bklog",
    "to-plan": "plan",
    "planning": "plnng",
    "cold-read": "cold",
    "to-approve": "apprv",
    "todo": "todo",
    "doing": "doing",
    "blocked": "blckd",
    "error": "error",
    "review": "revw",
    "done": "done",
    "dropped": "drop",
}
PRIORITIES = ("low", "medium", "high")
DIFFICULTIES = ("low", "medium", "high")
FIELD_ORDER = (
    "title",
    "status",
    "labels",
    "priority",
    "difficulty",
    "depends_on",
    "created",
    "due",
    "moved_from",
    "provisional",
)
SectionName = Literal[
    "Description", "Acceptance Criteria", "Questions", "Plan", "Notes", "Summary", "History"
]
DESCRIPTION: Final[SectionName] = "Description"
ACCEPTANCE_CRITERIA: Final[SectionName] = "Acceptance Criteria"
QUESTIONS: Final[SectionName] = "Questions"
PLAN: Final[SectionName] = "Plan"
NOTES: Final[SectionName] = "Notes"
SUMMARY: Final[SectionName] = "Summary"
HISTORY: Final[SectionName] = "History"
# Joins the parts of one edit's History event, e.g. "changed notes; wrote the plan".
HISTORY_ACTION_SEPARATOR = "; "
SECTION_ORDER: tuple[SectionName, ...] = (
    DESCRIPTION,
    ACCEPTANCE_CRITERIA,
    QUESTIONS,
    PLAN,
    NOTES,
    SUMMARY,
    HISTORY,
)

DELIMITER = "---\n"
KEY_LINE_RE = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)[ \t]*:(?:[ \t]|$)")
HEADING_RE = re.compile(r"( {0,3})(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$")
NOTE_REFERENCE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z .+")
SETEXT_UNDERLINE_RE = re.compile(r" {0,3}(?:=+|-+)[ \t]*$")
FENCE_OPEN_RE = re.compile(r" {0,3}(`{3,}|~{3,})")
CRITERION_RE = re.compile(r"- \[([ xX])\](?:[ \t]+(.*?))?[ \t]*$")
LIST_MARKER_RE = re.compile(r"(?:[-*+]|[0-9]+[.)])(?:[ \t]|$)")
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
HISTORY_LINE_RE = re.compile(
    r"- (?:(?P<date>[0-9]{4}-[0-9]{2}-[0-9]{2})|"
    r"(?P<timestamp>[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z) "
    r"(?P<actor>.+?))(?: (?P<old>[a-z][a-z-]*))? → (?P<new>[a-z][a-z-]*)\n?"
)
HISTORY_EVENT_RE = re.compile(
    r"- (?P<timestamp>[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z) "
    r"(?P<actor>.+?): (?P<action>.+)\n?"
)
BRACKET_COLUMN = 3

UNSAFE_SCALAR_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u2028\u2029\ufffe\uffff]")

# Plain scalars that a YAML 1.2 (core schema) or YAML 1.1 reader would type as
# something other than a string. PyYAML's emitter covers most of 1.1 already.
YAML_TYPED_RE = re.compile(
    r"""(?x)
    ~ | null | Null | NULL
    | true | True | TRUE | false | False | FALSE
    | y | Y | n | N | yes | Yes | YES | no | No | NO | on | On | ON | off | Off | OFF
    | [-+]?[0-9][0-9_]*
    | 0o[0-7]+ | 0x[0-9a-fA-F]+ | 0b[01]+
    | [-+]?(?:\.[0-9]+|[0-9][0-9_]*(?:\.[0-9_]*)?)(?:[eE][-+]?[0-9]+)?
    | [-+]?\.(?:inf|Inf|INF) | \.(?:nan|NaN|NAN)
    | [0-9]{4}-[0-9]{1,2}-[0-9]{1,2}.*
    """
)


class TaskError(ChittyError):
    """A task file, or an edit to one, is invalid."""


# Legacy migration code: remove once all repositories have been converted.
class LegacyParentError(TaskError):
    """The only frontmatter error is a valid legacy parent ID."""


# Legacy migration code: remove once all repositories have been converted.
class LegacyOwnerError(TaskError):
    """The only frontmatter error is a legacy owner key."""


# Legacy migration code: remove once all repositories have been converted.
class LegacyOwnerParentError(TaskError):
    """Both legacy keys are the only frontmatter errors."""


def _note_reference(line: str) -> str | None:
    heading = HEADING_RE.fullmatch(line)
    if heading and heading[2] == "###" and heading[3] and NOTE_REFERENCE_RE.fullmatch(heading[3]):
        return heading[3]
    return None


def section_name(text: str) -> SectionName:
    """Validate an exact section name from external text."""
    for name in SECTION_ORDER:
        if name == text:
            return name
    raise TaskError(f"unknown section: {text}")


_BaseStringLoader = cast(
    type[yaml.SafeLoader], yaml.CSafeLoader if yaml.__with_libyaml__ else yaml.SafeLoader
)


class _StringLoader(_BaseStringLoader):
    """Resolves every plain scalar as a string: `no` is "no", not False."""


_StringLoader.yaml_implicit_resolvers = {}


def _check_single_line(value: str) -> str:
    if not value.strip():
        raise ValueError("must not be empty")
    if "\n" in value:
        raise ValueError("must be a single line")
    return value


def _expand_short_form(text: str) -> str:
    if text.startswith(("+", "#", "@")):
        name = text[1:]
        if not name or name.startswith(("+", "#", "@")):
            raise TaskError(f"invalid label {text!r}")
        return f"owner:{name}" if text[0] == "@" else name
    return text


def parse_label(text: str) -> str:
    """Convert a label short form to its stored representation."""
    stored = _expand_short_form(text)
    # Owner names may hold inner spaces (`owner:Ed Singleton`); keywords may not.
    # A leading `-` or space is an unsplit shell variable, never a real label.
    if stored.startswith("owner:"):
        owner = stored[6:]
        if owner.startswith("-") or owner[:1].isspace():
            raise TaskError(f"invalid label {text!r}: owner name starts with '-' or whitespace")
    elif stored.startswith("-") or any(char.isspace() for char in stored):
        raise TaskError(f"invalid label {text!r}: labels cannot start with '-' or hold whitespace")
    return stored


def parse_owner(text: str) -> str:
    """Convert an optional owner short form to its stored name."""
    if text.startswith("@"):
        return _expand_short_form(text)[6:]
    return text


def format_label(label: str) -> str:
    """Format a stored label in its input short form."""
    if label.startswith("owner:"):
        return "@" + label[6:]
    return label if ":" in label else "+" + label


def label_owner(
    labels: Sequence[str], status: str, label_owners: Mapping[str, Mapping[str, str]]
) -> str | None:
    step = "work" if status in ("todo", "doing") else "review" if status == "review" else None
    if step is None:
        return None
    selected: tuple[str, str] | None = None
    for label in labels:
        owner = label_owners.get(label, {}).get(step)
        if owner is None:
            continue
        if selected is not None and selected[1] != owner:
            raise ChittyError(f"conflicting label owners for {selected[0]!r} and {label!r}")
        selected = (label, owner)
    return selected[1] if selected else None


def _check_id(value: str) -> str:
    if not ID_RE.fullmatch(value):
        raise ValueError(f"{value!r} is not a task ID (PREFIX-N, e.g. TASK-13)")
    return value


class Frontmatter(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    title: str
    status: Literal[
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
    labels: list[str] = []
    priority: str | None = None
    difficulty: Literal["low", "medium", "high"] | None = None
    depends_on: list[str] = []
    created: date
    due: date | None = None
    moved_from: str | None = None
    provisional: Literal[True] | None = None

    @field_validator("provisional", mode="before")
    @classmethod
    def _provisional(cls, value: object) -> object:
        return True if value == "true" else value

    @field_validator("priority")
    @classmethod
    def _priority(cls, value: str | None) -> str | None:
        if value == "":
            raise ValueError("priority must not be empty; remove the key instead")
        return value

    @property
    def owner(self) -> str | None:
        return next((label[6:] for label in self.labels if label.startswith("owner:")), None)

    @field_validator("title")
    @classmethod
    def _single_line(cls, value: str | None) -> str | None:
        return None if value is None else _check_single_line(value)

    @field_validator("labels")
    @classmethod
    def _labels(cls, value: list[str]) -> list[str]:
        for label in value:
            _check_single_line(label)
            if label.startswith(("+", "#", "@")):
                raise ValueError(f"invalid stored label {label!r}")
        owners = [label[6:] for label in value if label.startswith("owner:")]
        if len(owners) > 1:
            raise ValueError("multiple owner labels")
        if owners and (not owners[0] or any(c in owners[0] for c in "\r\n\0")):
            raise ValueError("owner must be non-empty and contain no CR, LF or NUL")
        if owners and owners[0].startswith(("+", "#", "@")):
            raise ValueError(f"invalid owner {owners[0]!r}")
        if len(set(value)) != len(value):
            raise ValueError("contains duplicates")
        return value

    @field_validator("depends_on")
    @classmethod
    def _depends_on(cls, value: list[str]) -> list[str]:
        for item in value:
            _check_id(item)
        if len(set(value)) != len(value):
            raise ValueError("contains duplicates")
        return value

    @field_validator("moved_from")
    @classmethod
    def _moved_from(cls, value: str | None) -> str | None:
        return None if value is None else _check_id(value)

    @field_validator("created", "due", mode="before")
    @classmethod
    def _created(cls, value: object) -> object:
        if isinstance(value, str) and not DATE_RE.fullmatch(value):
            raise ValueError(f"{value!r} is not an ISO 8601 date (YYYY-MM-DD)")
        return value


@dataclass(frozen=True)
class Criterion:
    checked: bool
    text: str
    start: int  # line offsets within the section, heading at 0
    end: int


@dataclass(frozen=True)
class Question:
    checked: bool
    text: str
    answer: str | None


@dataclass(frozen=True)
class _FieldSpan:
    key: str | None  # None for anything before the first key
    leading: tuple[str, ...]  # comments and blank lines directly above the key
    lines: tuple[str, ...]


@dataclass(frozen=True)
class _Section:
    name: SectionName
    lines: tuple[str, ...]  # heading first


FieldValue = str | list[str] | date | bool | None


@dataclass(frozen=True)
class Task:
    frontmatter: Frontmatter
    _fields: tuple[_FieldSpan, ...]
    _preamble: tuple[str, ...]
    _sections: tuple[_Section, ...]
    criteria: tuple[Criterion, ...]
    questions: tuple[Question, ...]

    # -- reading ---------------------------------------------------------

    @property
    def open_questions(self) -> tuple[Question, ...]:
        return tuple(q for q in self.questions if not q.checked and q.answer is None)

    def render(self) -> str:
        parts = [DELIMITER]
        parts += [line for span in self._fields for line in (*span.leading, *span.lines)]
        parts.append(DELIMITER)
        parts += self._preamble
        parts += [line for section in self._sections for line in section.lines]
        return "".join(parts)

    def section(self, name: SectionName) -> str | None:
        """Return the section body without its heading, or `None` if absent.

        Strip leading and trailing newline characters only; blank lines that
        contain spaces or tabs are not stripped.
        """
        for section in self._sections:
            if section.name == name:
                return "".join(section.lines[1:]).strip("\n")
        return None

    def as_dict(self) -> dict[str, Any]:
        data = self.frontmatter.model_dump(mode="json")
        data["owner"] = self.frontmatter.owner
        data["description"] = self.section(DESCRIPTION)
        data["acceptance_criteria"] = [
            {"index": index, "checked": c.checked, "text": c.text}
            for index, c in enumerate(self.criteria, start=1)
        ]
        data["questions"] = [
            {"index": index, "checked": q.checked, "text": q.text, "answer": q.answer}
            for index, q in enumerate(self.questions, start=1)
        ]
        data["plan"] = self.section(PLAN)
        data["notes"] = self.section(NOTES)
        data["summary"] = self.section(SUMMARY)
        data["history"] = self.section(HISTORY)
        return data

    # -- editing ---------------------------------------------------------

    def with_owner(self, owner: str | None) -> "Task":
        labels = [label for label in self.frontmatter.labels if not label.startswith("owner:")]
        if owner:
            labels.append(f"owner:{owner}")
        return self.with_field("labels", labels)

    def with_field(self, key: str, value: FieldValue) -> "Task":
        """Set a key from `FIELD_ORDER` and revalidate the frontmatter.

        `None` or `[]` removes the key, except that `provisional` accepts only
        `True` or `None`. Removing a required key or giving `labels` or
        `depends_on` a list with duplicates raises `TaskError`.
        """
        if key not in FIELD_ORDER:
            raise TaskError(f"unknown frontmatter key {key!r}")
        if key == "provisional" and value is not True and value is not None:
            raise TaskError("provisional must be True or None")
        fields = list(self._fields)
        index = next((i for i, s in enumerate(fields) if s.key == key), None)
        if value is None or value == []:
            if index is not None:
                del fields[index]
        else:
            lines = tuple(_render_field(key, value))
            if index is not None:
                fields[index] = replace(fields[index], lines=lines)
            else:
                fields.insert(_insert_position(fields, key), _FieldSpan(key, (), lines))
        result = self._rebuild(fields=fields)
        if key == "due" and isinstance(value, str):
            return result.with_field(key, result.frontmatter.due)
        return result

    def with_section(self, name: SectionName, text: str) -> "Task":
        """Replace a section body, or remove it if `text` is whitespace-only or empty.

        Strip leading and trailing newlines from the input and trailing
        whitespace from each line. Write a blank line after the heading and
        another before the next section, if there is one.

        Raise `TaskError` for Acceptance Criteria (edit those per item),
        carriage returns, or a result that fails validation or changes section
        boundaries. In particular, Description cannot be removed.
        """
        if name == ACCEPTANCE_CRITERIA:
            raise TaskError("acceptance criteria are edited per item")
        lines = _text_lines(text)
        sections = list(self._sections)
        index = self._section_index(name)
        try:
            if not lines:
                if index is not None:
                    del sections[index]
                    _strip_trailing_blank(sections)
                candidate = self._rebuild(sections=sections)
            elif index is None:
                candidate = self._insert_section(name, lines)
            else:
                is_last = index == len(sections) - 1
                heading = sections[index].lines[0]
                sections[index] = _Section(
                    name, (heading, "\n", *lines, *([] if is_last else ["\n"]))
                )
                candidate = self._rebuild(sections=sections)
        except TaskError as error:
            raise _section_text_error(name) from error
        return _verify_section_edit(self, candidate, name, text)

    def with_note(self, text: str) -> "Task":
        """Append a paragraph to Notes, creating the section if absent."""
        lines = _text_lines(text)
        if not lines:
            raise TaskError("note must not be empty")
        index = self._section_index(NOTES)
        if index is None or self.section(NOTES) == "":
            return self.with_section(NOTES, text)
        sections = list(self._sections)
        old = list(sections[index].lines)
        last = max(i for i, line in enumerate(old) if line.strip())
        sections[index] = _Section(NOTES, (*old[: last + 1], "\n", *lines, *old[last + 1 :]))
        try:
            candidate = self._rebuild(sections=sections)
        except TaskError as error:
            raise _section_text_error(NOTES) from error
        return _verify_section_edit(self, candidate, NOTES, text, append=True)

    def note_references(self) -> list[str]:
        """Return stamped note headings in file order."""
        return [
            ref
            for line in (self.section(NOTES) or "").split("\n")
            if (ref := _note_reference(line)) is not None
        ]

    def without_note(self, reference: str) -> "Task":
        """Remove all entries bearing a reference, preserving other entries."""
        if reference not in self.note_references():
            raise TaskError(f"unknown note reference: {reference}")
        kept: list[str] = []
        removing = False
        for line in (self.section(NOTES) or "").split("\n"):
            ref = _note_reference(line)
            if ref is not None:
                removing = ref == reference
            if not removing:
                kept.append(line)
        text = "\n".join(kept)
        return self.with_section(NOTES, text if text.strip() else "")

    def with_stamped_note(self, texts: Sequence[str], when: datetime, actor: str) -> "Task":
        """Append one attributed entry, joining an immediately repeated reference."""
        if not texts:
            return self
        for text in texts:
            if any(_note_reference(line) is not None for line in text.split("\n")):
                raise TaskError("note text contains a note reference heading")
        timestamp = when.astimezone(UTC).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
        reference = f"{timestamp} {actor}"
        references = self.note_references()
        if reference in references and reference != references[-1]:
            raise TaskError(f"note reference already exists: {reference}")
        task = self
        if not references or reference != references[-1]:
            task = task.with_note(f"### {reference}")
        for text in texts:
            task = task.with_note(text)
        return task

    def timed_transitions(self) -> list[tuple[datetime, str | None, str]]:
        """History transitions with UTC timestamps, in file order; date-only lines are skipped."""
        return [(when, old, new) for when, _, old, new in self.attributed_transitions()]

    def attributed_transitions(self) -> list[tuple[datetime, str, str | None, str]]:
        """Timed History transitions as `(when, actor, old, new)`, in file order."""
        history = self.section(HISTORY) or ""
        matches = (HISTORY_LINE_RE.fullmatch(line) for line in history.splitlines())
        return [
            (
                datetime.strptime(match["timestamp"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC),
                match["actor"],
                match["old"],
                match["new"],
            )
            for match in matches
            if match and match["timestamp"]
        ]

    def transitions(self) -> list[tuple[str | None, str]]:
        """History entries as (old, new) status pairs, oldest first."""
        history = self.section(HISTORY) or ""
        matches = (HISTORY_LINE_RE.fullmatch(line) for line in history.splitlines())
        return [(match["old"], match["new"]) for match in matches if match]

    def only_failed_to_land(self) -> bool:
        """Whether the last status transition was a failed landing."""
        return self.transitions()[-1:] == [("done", "error")]

    def with_history(self, when: datetime, actor: str, old: str | None, new: str) -> "Task":
        """Append an actor-attributed UTC status transition to History."""
        timestamp = when.astimezone(UTC).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
        return self._append_history(f"- {timestamp} {actor}", old, new)

    def with_history_event(self, when: datetime, actor: str, action: str) -> "Task":
        """Append an actor-attributed non-status History event."""
        timestamp = when.astimezone(UTC).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")
        history = self.section(HISTORY)
        entry = f"- {timestamp} {actor}: {action}"
        return self.with_section(HISTORY, f"{history}\n{entry}" if history else entry)

    def review_submitter(self) -> str | None:
        """Return the actor on the latest transition into review, if attributed."""
        for line in reversed((self.section(HISTORY) or "").splitlines()):
            if (transition := HISTORY_LINE_RE.fullmatch(line)) and transition["new"] == "review":
                return transition["actor"]
        return None

    def review_work(self, actor: str) -> list[str]:
        """Return review-relevant work previously recorded for an actor."""
        work: list[str] = []
        status: str | None = None
        for line in (self.section(HISTORY) or "").splitlines():
            if transition := HISTORY_LINE_RE.fullmatch(line):
                status = transition["new"]
                if transition["actor"] == actor and status == "review":
                    work.append("moved the task to review")
            elif (event := HISTORY_EVENT_RE.fullmatch(line)) and event["actor"] == actor:
                # The event precedes its transition, so this is the edit's starting status.
                work += [
                    action
                    for action in event["action"].split(HISTORY_ACTION_SEPARATOR)
                    if action == "wrote the plan"
                    or (action == "ticked acceptance criteria" and status != "review")
                ]
        return work

    def with_legacy_history(self, when: date, old: str | None, new: str) -> "Task":
        """Append a date-only History entry retained for creation and imports."""
        return self._append_history(f"- {when.isoformat()}", old, new)

    def _append_history(self, entry: str, old: str | None, new: str) -> "Task":
        if old:
            entry += f" {old}"
        entry += f" → {new}"
        history = self.section(HISTORY)
        return self.with_section(HISTORY, f"{history}\n{entry}" if history else entry)

    def with_criterion_text(self, index: int, text: str) -> "Task":
        """Replace one criterion's text without changing its marker or surroundings."""
        count = len(self.criteria)
        if not 1 <= index <= count:
            raise TaskError(f"criterion {index}: there are {count} acceptance criteria")
        text = _criterion_text(text)
        section_index = self._section_index(ACCEPTANCE_CRITERIA)
        assert section_index is not None
        sections = list(self._sections)
        lines = list(sections[section_index].lines)
        item = self.criteria[index - 1]
        marker = lines[item.start][BRACKET_COLUMN]
        lines[item.start : item.end] = [f"- [{marker}] {text}\n"]
        sections[section_index] = _Section(ACCEPTANCE_CRITERIA, tuple(lines))
        return self._rebuild(sections=sections)

    def with_criteria(
        self,
        add: Sequence[str],
        remove: Sequence[int],
        set_criteria: Sequence[tuple[int, str]],
        check: Sequence[int],
        uncheck: Sequence[int],
    ) -> "Task":
        """Edit acceptance criteria by 1-based indices into the original list.

        Reject out-of-range indices, conflicting operations on the same item
        (except replacement with check or uncheck), and repeated replacement
        indices. Validate replacement text before validating additions: both are
        trimmed and must be nonempty and contain
        no newline or carriage return after trimming, or `TaskError` is raised.

        Walk the original items in order: skip removals, apply replacements,
        and check or uncheck the flagged items. A replacement preserves the old
        marker and discards continuation lines. Append additions as unchecked
        items after the retained items. Remove the section if all items are
        removed and none are added.
        """
        count = len(self.criteria)
        named = {
            "--set-ac": [index for index, _ in set_criteria],
            "--rm-ac": remove,
            "--check": check,
            "--uncheck": uncheck,
        }
        for flag, indices in named.items():
            for index in indices:
                if not 1 <= index <= count:
                    raise TaskError(f"{flag} {index}: there are {count} acceptance criteria")
        for a, b in combinations(named, 2):
            if a == "--set-ac" and b in ("--check", "--uncheck"):
                continue
            both = sorted(set(named[a]) & set(named[b]))
            if both:
                raise TaskError(f"criterion {both[0]} is given to both {a} and {b}")
        seen_set: set[int] = set()
        for index, text in set_criteria:
            if index in seen_set:
                raise TaskError(f"criterion {index} is given more than once to --set-ac")
            seen_set.add(index)
            _criterion_text(text)
        new_lines = [f"- [ ] {_criterion_text(text)}\n" for text in add]
        if not (remove or set_criteria or check or uncheck or new_lines):
            return self
        index = self._section_index(ACCEPTANCE_CRITERIA)
        if index is None or not self.criteria:
            if not new_lines:
                return self
            return self._insert_section(ACCEPTANCE_CRITERIA, new_lines, replace_existing=True)
        lines = list(self._sections[index].lines)
        items = self.criteria
        kept: list[list[str]] = []
        for number, item in enumerate(items, start=1):
            if number in remove:
                continue
            own = lines[item.start : item.end]
            replacement = next((text for index, text in set_criteria if index == number), None)
            if replacement is not None:
                marker = own[0][BRACKET_COLUMN]
                own = [f"- [{marker}] {_criterion_text(replacement)}\n"]
            if number in check or number in uncheck:
                mark = "x" if number in check else " "
                first = own[0]
                own[0] = first[:BRACKET_COLUMN] + mark + first[BRACKET_COLUMN + 1 :]
            gap_end = items[number].start if number < len(items) else item.end
            kept.append(own + lines[item.end : gap_end])
        sections = list(self._sections)
        if not kept and not new_lines:
            del sections[index]
            _strip_trailing_blank(sections)
            return self._rebuild(sections=sections)
        if kept:
            # The last kept item ends the list, so drop the gap that separated
            # it from a following item that has been removed.
            last = kept[-1]
            while last and not last[-1].strip():
                last.pop()
        body = [line for item in kept for line in item]
        before = lines[: items[0].start]
        after = lines[items[-1].end :]
        sections[index] = _Section(ACCEPTANCE_CRITERIA, (*before, *body, *new_lines, *after))
        return self._rebuild(sections=sections)

    def with_questions(self, add: Sequence[str], answers: Sequence[tuple[int, str]]) -> "Task":
        """Append questions and answer items numbered in the original list."""
        count = len(self.questions)
        for index, _ in answers:
            if not 1 <= index <= count:
                raise TaskError(f"--answer {index}: there are {count} questions")
        seen: set[int] = set()
        for index, _ in answers:
            if index in seen:
                raise TaskError(f"question {index} is given more than once to --answer")
            seen.add(index)
        for index, _ in answers:
            question = self.questions[index - 1]
            if question.checked or question.answer is not None:
                raise TaskError(f"question {index} is already answered")

        def clean(text: str, kind: str) -> str:
            text = text.strip()
            if not text:
                raise TaskError(f"{kind} must not be empty")
            if "\n" in text or "\r" in text:
                raise TaskError(f"{kind} must be a single line")
            return text

        cleaned_answers = {index: clean(text, "answer") for index, text in answers}
        additions = [clean(text, "question") for text in add]
        if not answers and not add:
            return self
        items: list[str] = []
        for index, question in enumerate(self.questions, 1):
            answer = cleaned_answers.get(index, question.answer)
            marker = "x" if question.checked or index in cleaned_answers else " "
            item = f"- [{marker}] {question.text}"
            if answer is not None:
                item += f"\n\n  {answer}"
            items.append(item)
        items.extend(f"- [ ] {text}" for text in additions)
        return self.with_section(QUESTIONS, "\n\n".join(items))

    # -- helpers ---------------------------------------------------------

    def _section_index(self, name: SectionName) -> int | None:
        return next((i for i, s in enumerate(self._sections) if s.name == name), None)

    def _insert_section(
        self, name: SectionName, content: list[str], replace_existing: bool = False
    ) -> "Task":
        sections = list(self._sections)
        preamble = list(self._preamble)
        if replace_existing:
            existing = self._section_index(name)
            if existing is not None:
                del sections[existing]
                _strip_trailing_blank(sections)
        rank = SECTION_ORDER.index(name)
        position = next(
            (i for i, s in enumerate(sections) if SECTION_ORDER.index(s.name) > rank),
            len(sections),
        )
        is_last = position == len(sections)
        if is_last and sections and sections[-1].lines[-1].strip():
            sections[-1] = replace(sections[-1], lines=(*sections[-1].lines, "\n"))
        if position == 0 and not preamble:
            preamble = ["\n"]
        new = _Section(name, (f"## {name}\n", "\n", *content, *([] if is_last else ["\n"])))
        sections.insert(position, new)
        return self._rebuild(preamble=preamble, sections=sections)

    def _rebuild(
        self,
        fields: Sequence[_FieldSpan] | None = None,
        preamble: Sequence[str] | None = None,
        sections: Sequence[_Section] | None = None,
    ) -> "Task":
        draft = replace(
            self,
            _fields=self._fields if fields is None else tuple(fields),
            _preamble=self._preamble if preamble is None else tuple(preamble),
            _sections=self._sections if sections is None else tuple(sections),
        )
        return parse(draft.render())


# -- parsing --------------------------------------------------------------


def claim_refusal(task_id: str, task: Task, actor: str, releasing: bool) -> str | None:
    """Explain a conflicting planning claim, if this write is not permitted."""
    if task.frontmatter.status != "planning" or actor == "human" or releasing:
        return None
    for when, claimant, _, status in reversed(task.attributed_transitions()):
        if status == "planning":
            if claimant != actor:
                timestamp = when.strftime("%Y-%m-%dT%H:%M:%SZ")
                return (
                    f"{task_id} is being planned by {claimant}, who claimed it at {timestamp}; "
                    f"leave it alone, or take it over with `chitty edit {task_id} -s to-plan "
                    f"--note <reason> && chitty edit {task_id} -s planning`"
                )
            break
    return None


def last_agent(task: Task, mode: str) -> str | None:
    """Return the agent setting from the latest matching attempt event."""
    prefix = f"ran {mode} with "
    for line in reversed((task.section(HISTORY) or "").splitlines()):
        event = HISTORY_EVENT_RE.fullmatch(line)
        if event and event["action"].startswith(prefix):
            agent = event["action"][len(prefix) :]
            if agent == "agent_command" or (
                agent.startswith("agent_commands.") and agent[len("agent_commands.") :].strip()
            ):
                return agent
    return None


def parse(text: str) -> Task:
    """Parse task text, preserving its layout and section order.

    Raise `TaskError` for the following (message prefixes in backticks).
    A valid legacy parent as the only frontmatter error raises `LegacyParentError`.

    - Carriage returns (`CR line endings`) or nonempty text without a final LF
      (`file must end with a newline`).
    - Missing opening or closing `---` delimiters (`file must start with`,
      `frontmatter is not closed`), unsupported key layout (`line N: frontmatter
      keys must be plain`, `frontmatter layout not understood`), duplicate keys
      (`duplicate frontmatter key`), invalid YAML (`frontmatter is not valid YAML`),
      or a YAML value that is not a mapping (`frontmatter must be a YAML mapping`).
      Schema errors start with `unknown frontmatter key`, `frontmatter key`
      for missing keys, or the invalid field's path followed by `:`.
    - Nonblank content before the first section (`content before the first
      '##' section is not allowed`). Outside fenced code blocks, `#` and setext
      headings, indented `##` headings, and unknown or duplicate section names
      raise messages starting with `line N:`, followed by `'#' headings`,
      `setext headings`, `'##' headings`, `unknown section`, or `duplicate section`.
    - Acceptance criteria without text or with nested lists (`acceptance
      criterion N`), or nonblank content other than checkbox items and their
      indented continuations (`'## Acceptance Criteria' may only contain`).
    - Questions without text or with nested lists (`question N`), or content
      other than checkbox items and their immediately indented continuations
      (`'## Questions' may only contain`).
    - History that is not last, is empty, or contains a malformed entry
      (`'## History' must be the last section`, `'## History' must contain`,
      `'## History' may only contain`, respectively). A syntactically valid entry
      with an invalid date or timestamp raises `history date` instead. Other
      sections need not follow `SECTION_ORDER`.
    - A missing or whitespace-only Description (`'## Description' section is
      required`, `'## Description' must not be empty`).
    """
    if "\r" in text:
        raise TaskError("CR line endings are not supported; use LF")
    if text and not text.endswith("\n"):
        raise TaskError("file must end with a newline")
    lines = text.splitlines(keepends=True)
    if not lines or lines[0] != DELIMITER:
        raise TaskError("file must start with '---' frontmatter")
    try:
        close = lines.index(DELIMITER, 1)
    except ValueError:
        raise TaskError("frontmatter is not closed with '---'") from None
    fm_lines = lines[1:close]
    fields = _split_fields(fm_lines)
    frontmatter = _load_frontmatter(fm_lines, fields)
    body = "".join(lines[close + 1 :])
    body_lines = [line + "\n" for line in body.split("\n")[:-1]]
    preamble, sections = _split_sections(body_lines, first_line=close + 2)
    criteria = _parse_criteria(sections)
    questions = _parse_questions(sections)
    _parse_history(sections)
    description = next((s for s in sections if s.name == DESCRIPTION), None)
    if description is None:
        raise TaskError("'## Description' section is required")
    if not "".join(description.lines[1:]).strip():
        raise TaskError("'## Description' must not be empty")
    return Task(frontmatter, tuple(fields), tuple(preamble), tuple(sections), criteria, questions)


def new_task(
    title: str,
    created: date,
    description: str,
    criteria: Sequence[str],
    fields: Mapping[str, FieldValue],
) -> Task:
    """Build a new task. `fields` holds the optional frontmatter keys."""
    text = f"{DELIMITER}title: x\nstatus: todo\ncreated: {created.isoformat()}\n{DELIMITER}"
    text += f"\n## {DESCRIPTION}\n\n.\n"
    task = (
        parse(text)
        .with_field("title", title)
        .with_section(DESCRIPTION, escape_literal_asterisks(description))
    )
    for key, value in fields.items():
        if key == "labels" and isinstance(value, (list, tuple)):
            value = list(dict.fromkeys(parse_label(label) for label in value))
        if key != "owner":
            task = task.with_field(key, value)
    owner = fields.get("owner")
    if owner is not None:
        if not isinstance(owner, str):
            raise TaskError("owner must be a string")
        if task.frontmatter.owner is not None and task.frontmatter.owner != owner:
            raise TaskError("explicit owner conflicts with label owner")
        task = task.with_owner(owner)
    task = task.with_criteria(
        add=[escape_literal_asterisks(c) for c in criteria],
        remove=(),
        set_criteria=(),
        check=(),
        uncheck=(),
    )
    return task.with_legacy_history(created, None, task.frontmatter.status)


def _split_fields(fm_lines: list[str]) -> list[_FieldSpan]:
    spans: list[_FieldSpan] = []
    key: str | None = None
    leading: list[str] = []
    current: list[str] = []
    pending: list[str] = []  # blank/comment lines: they belong to whatever follows
    for number, line in enumerate(fm_lines, start=2):
        match = KEY_LINE_RE.match(line)
        if match:
            spans.append(_FieldSpan(key, tuple(leading), tuple(current)))
            key, leading, current, pending = match[1], pending, [line], []
        elif not line.strip() or line[0] == "#":
            pending.append(line)
        elif line[0] in " \t-":
            current += [*pending, line]
            pending = []
        else:
            raise TaskError(
                f"line {number}: frontmatter keys must be plain 'key: value' at column 0"
            )
    spans.append(_FieldSpan(key, tuple(leading), tuple(current + pending)))
    keys = [s.key for s in spans if s.key is not None]
    duplicates = sorted({k for k in keys if keys.count(k) > 1})
    if duplicates:
        raise TaskError(f"duplicate frontmatter key {duplicates[0]!r}")
    return spans


def _load_frontmatter(fm_lines: list[str], fields: list[_FieldSpan]) -> Frontmatter:
    try:
        data = yaml.load("".join(fm_lines), Loader=_StringLoader)
    except yaml.YAMLError as error:
        raise TaskError(f"frontmatter is not valid YAML: {error}") from None
    if not isinstance(data, dict):
        raise TaskError("frontmatter must be a YAML mapping")
    data_keys: dict[str, Any] = data  # pyright: ignore[reportUnknownVariableType]
    if set(data_keys) != {s.key for s in fields if s.key is not None}:
        raise TaskError("frontmatter layout not understood: use one 'key: value' per line")
    try:
        return Frontmatter.model_validate(data_keys)
    except ValidationError as error:
        details = error.errors()
        parent = data_keys.get("parent")
        # Legacy migration code: remove once all repositories have been converted.
        if (
            len(details) == 2
            and {(d["loc"], d["type"]) for d in details}
            == {(("owner",), "extra_forbidden"), (("parent",), "extra_forbidden")}
            and isinstance(parent, str)
            and ID_RE.fullmatch(parent)
        ):
            raise LegacyOwnerParentError(_describe(error)) from None
        if (
            len(details) == 1
            and details[0]["loc"] == ("owner",)
            and details[0]["type"] == "extra_forbidden"
        ):
            raise LegacyOwnerError("legacy owner key: run `chitty fix`") from None
        if (
            len(details) == 1
            and details[0]["loc"] == ("parent",)
            and details[0]["type"] == "extra_forbidden"
            and isinstance(parent, str)
            and ID_RE.fullmatch(parent)
        ):
            raise LegacyParentError(_describe(error)) from None
        raise TaskError(_describe(error)) from None


def _describe(error: ValidationError) -> str:
    reasons: list[str] = []
    for detail in error.errors():
        where = ".".join(str(part) for part in detail["loc"])
        if detail["type"] == "extra_forbidden":
            if where == "parent":
                reasons.append(
                    "parent was replaced by epic:<ID> labels; "
                    "on the main branch run `chitty init`, "
                    "on another branch rebase onto the main branch"
                )
            else:
                reasons.append(f"unknown frontmatter key {where!r}")
        elif detail["type"] == "missing":
            reasons.append(f"frontmatter key {where!r} is required")
        else:
            message = str(detail["msg"]).removeprefix("Value error, ")
            reasons.append(f"{where}: {message}")
    return "; ".join(reasons)


def _split_sections(body: list[str], first_line: int) -> tuple[list[str], list[_Section]]:
    preamble: list[str] = []
    sections: list[tuple[SectionName, list[str]]] = []
    fence: str | None = None
    previous_line_is_paragraph = False
    for number, line in enumerate(body, start=first_line):
        target = sections[-1][1] if sections else preamble
        if fence is not None:
            if re.fullmatch(rf" {{0,3}}{fence[0]}{{{len(fence)},}}[ \t]*\n?", line):
                fence = None
            target.append(line)
            previous_line_is_paragraph = False
            continue
        opening = FENCE_OPEN_RE.match(line)
        if opening:
            fence = opening[1]
            target.append(line)
            previous_line_is_paragraph = False
            continue
        heading = HEADING_RE.fullmatch(line.rstrip("\n"))
        if heading:
            indent, hashes, name = heading[1], heading[2], heading[3] or ""
            if len(hashes) == 1:
                raise TaskError(f"line {number}: '#' headings are not allowed; use '##' sections")
            if len(hashes) == 2:
                if indent:
                    raise TaskError(f"line {number}: '##' headings must start at column 0")
                if name not in SECTION_ORDER:
                    allowed = ", ".join(SECTION_ORDER)
                    raise TaskError(
                        f"line {number}: unknown section {name!r}; allowed: {allowed} "
                        "(use '###' for structure inside a section)"
                    )
                if any(existing == name for existing, _ in sections):
                    raise TaskError(f"line {number}: duplicate section {name!r}")
                sections.append((section_name(name), [line]))
                previous_line_is_paragraph = False
                continue
            target.append(line)
            previous_line_is_paragraph = False
            continue
        if previous_line_is_paragraph and SETEXT_UNDERLINE_RE.fullmatch(line.rstrip("\n")):
            raise TaskError(f"line {number}: setext headings are not allowed; use '##' sections")
        target.append(line)
        previous_line_is_paragraph = bool(line.strip())
    if any(line.strip() for line in preamble):
        raise TaskError("content before the first '##' section is not allowed")
    return preamble, [_Section(name, tuple(lines)) for name, lines in sections]


@dataclass(frozen=True)
class SectionsInput:
    description: str | None = None
    plan: str | None = None
    note: str | None = None
    summary: str | None = None
    criteria: tuple[str, ...] = ()
    questions: tuple[str, ...] = ()


_SECTION_FIELDS = {
    "Description": "description",
    "Plan": "plan",
    "Notes": "note",
    "Summary": "summary",
    "Acceptance Criteria": "criteria",
    "Questions": "questions",
}


def parse_sections_file(text: str) -> SectionsInput:
    """Parse a file containing independently editable task sections."""
    preamble, sections = _split_sections(text.replace("\r\n", "\n").splitlines(keepends=True), 1)
    values: dict[str, Any] = {}
    next_line = len(preamble) + 1
    for section in sections:
        first_item_line = next_line + 1
        next_line += len(section.lines)
        if section.name == HISTORY:
            raise TaskError("'## History' is not allowed in a sections file")
        lines = list(enumerate(section.lines[1:], start=first_item_line))
        while lines and not lines[0][1].strip():
            lines.pop(0)
        while lines and not lines[-1][1].strip():
            lines.pop()
        if not lines:
            raise TaskError(f"'## {section.name}' must not be empty")
        field = _SECTION_FIELDS[section.name]
        if field in ("criteria", "questions"):
            items: list[str] = []
            for number, line in lines:
                if not line.strip():
                    continue
                line = line.rstrip("\r\n")
                match = re.fullmatch(r"(?:[-*+] |[0-9]+[.)] )(.+)", line)
                item = match[1] if match else ""
                if field == "criteria":
                    if item.startswith(("[x] ", "[X] ")):
                        raise TaskError(
                            "a sections file cannot tick criteria; tick them with --check"
                        )
                    if item == "[ ]" or item.startswith("[ ] "):
                        item = item[4:]
                if not item.strip():
                    raise TaskError(
                        f"line {number}: '## {section.name}' may only contain one-line list items: "
                        f"{line!r}"
                    )
                items.append(item)
            values[field] = tuple(items)
        else:
            values[field] = "".join(line for _, line in lines).rstrip("\r\n")
    return SectionsInput(**values)


def render_sections_file(value: SectionsInput) -> str:
    """Render sections in a canonical order for parsing back."""
    sections: list[str] = []
    for name, field in _SECTION_FIELDS.items():
        content = cast(str | tuple[str, ...] | None, getattr(value, field))
        if content is None or content == ():
            continue
        if isinstance(content, tuple):
            content = "\n".join(f"- {item}" for item in content)
        sections.append(f"## {name}\n\n{content}\n")
    return "\n".join(sections)


def _parse_history(sections: list[_Section]) -> None:
    section = next((s for s in sections if s.name == HISTORY), None)
    if section is None:
        return
    if sections[-1] != section:
        raise TaskError(f"'## {HISTORY}' must be the last section")
    lines = section.lines[1:]
    if lines[:1] == ("\n",):
        lines = lines[1:]
    if not lines:
        raise TaskError(f"'## {HISTORY}' must contain status changes")
    for line in lines:
        match = HISTORY_LINE_RE.fullmatch(line) or HISTORY_EVENT_RE.fullmatch(line)
        if match is None:
            raise TaskError(f"'## {HISTORY}' may only contain timestamped status or event entries")
        try:
            if timestamp := match["timestamp"]:
                datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ")
            else:
                date.fromisoformat(match["date"])
        except ValueError:
            value = match["timestamp"] or match["date"]
            raise TaskError(f"history date {value!r} is not an ISO 8601 date") from None


def _parse_criteria(sections: list[_Section]) -> tuple[Criterion, ...]:
    section = next((s for s in sections if s.name == ACCEPTANCE_CRITERIA), None)
    if section is None:
        return ()
    items: list[tuple[bool, list[str], int, int]] = []
    for offset, line in enumerate(section.lines[1:], start=1):
        stripped = line.strip()
        match = CRITERION_RE.fullmatch(line.rstrip("\n"))
        if not stripped:
            continue
        if match:
            if not match[2]:
                raise TaskError(f"acceptance criterion {len(items) + 1} has no text")
            items.append((match[1] != " ", [match[2]], offset, offset + 1))
        elif line[0] in " \t" and items:
            if LIST_MARKER_RE.match(stripped):
                raise TaskError(f"acceptance criterion {len(items)}: nested lists are not allowed")
            checked, text, start, _ = items[-1]
            items[-1] = (checked, [*text, stripped], start, offset + 1)
        else:
            raise TaskError(
                f"'## {ACCEPTANCE_CRITERIA}' may only contain '- [ ] ...' items; found {stripped!r}"
            )
    return tuple(Criterion(c, " ".join(t), s, e) for c, t, s, e in items)


def _parse_questions(sections: list[_Section]) -> tuple[Question, ...]:
    section = next((s for s in sections if s.name == QUESTIONS), None)
    if section is None:
        return ()
    items: list[tuple[bool, list[str], list[str]]] = []
    continuing = False
    for line in section.lines[1:]:
        stripped = line.strip()
        match = CRITERION_RE.fullmatch(line.rstrip("\n"))
        if not stripped:
            continuing = False
        elif match:
            if not match[2]:
                raise TaskError(f"question {len(items) + 1} has no text")
            items.append((match[1] != " ", [match[2]], []))
            continuing = True
        elif line[0] in " \t" and items:
            _, text, answer = items[-1]
            if not answer and continuing:
                if LIST_MARKER_RE.match(stripped):
                    raise TaskError(f"question {len(items)}: nested lists are not allowed")
                text.append(stripped)
            else:
                if answer and not continuing:
                    raise TaskError(f"question {len(items)}: an answer must be one paragraph")
                answer.append(stripped)
                continuing = True
        else:
            raise TaskError(
                f"'## {QUESTIONS}' may only contain '- [ ] ...' items; found {stripped!r}"
            )
    return tuple(
        Question(checked, " ".join(text), " ".join(answer) if answer else None)
        for checked, text, answer in items
    )


# -- rendering --------------------------------------------------------------


def _render_field(key: str, value: str | list[str] | date | bool) -> list[str]:
    if key == "provisional":
        return [f"{key}: true\n"]
    if isinstance(value, bool):
        raise TaskError(f"{key} does not accept boolean values")
    if isinstance(value, date):
        return [f"{key}: {value.isoformat()}\n"]
    if isinstance(value, list):
        return [f"{key}:\n", *(f"  - {render_scalar(item)}\n" for item in value)]
    return [f"{key}: {render_scalar(value)}\n"]


def render_scalar(value: str) -> str:
    """Quote a string if any YAML reader would take it for something else."""
    if "\n" in value:
        raise TaskError(f"value {value!r} must be a single line")
    if not UNSAFE_SCALAR_RE.search(value):
        dumped = yaml.safe_dump(value, allow_unicode=True, width=float("inf"))
        plain = dumped.split("\n", 1)[0] == value
        if plain and not YAML_TYPED_RE.fullmatch(value):
            return value
        if "'" not in value:
            return f"'{value}'"
    return UNSAFE_SCALAR_RE.sub(
        lambda match: f"\\u{ord(match[0]):04x}", json.dumps(value, ensure_ascii=False)
    )


def _insert_position(fields: list[_FieldSpan], key: str) -> int:
    rank = FIELD_ORDER.index(key)
    for index, span in enumerate(fields):
        if span.key is not None and FIELD_ORDER.index(span.key) > rank:
            return index
    return len(fields)


def _text_lines(text: str) -> list[str]:
    if "\r" in text:
        raise TaskError("CR line endings are not supported; use LF")
    text = text.strip("\n")
    if not text.strip():
        return []
    return [line.rstrip() + "\n" for line in text.split("\n")]


def _section_text_error(name: str) -> TaskError:
    return TaskError(
        f"{name} text changed section boundaries; use ### for headings and close code fences"
    )


def _verify_section_edit(
    original: Task, candidate: Task, name: SectionName, text: str, append: bool = False
) -> Task:
    expected = "".join(_text_lines(text)).strip("\n")
    actual = candidate.section(name) or ""
    matches = actual.endswith(expected) if append else actual == expected
    if not matches:
        raise _section_text_error(name)
    for other in SECTION_ORDER:
        if other == name:
            continue
        if candidate.section(other) != original.section(other):
            raise _section_text_error(name)
    if name != ACCEPTANCE_CRITERIA and [
        (item.checked, item.text) for item in candidate.criteria
    ] != [(item.checked, item.text) for item in original.criteria]:
        raise _section_text_error(name)
    return candidate


def criterion_checkbox_warnings(texts: Sequence[str]) -> list[str]:
    """Warn when a checkbox prefix will be stored as criterion text."""
    return [
        "warning: checkbox is kept as text; tick a criterion with --check"
        for text in texts
        if text.strip().startswith(("[ ]", "[x]", "[X]"))
    ]


def _criterion_text(text: str) -> str:
    text = text.strip()
    if "\n" in text or "\r" in text:
        raise TaskError("acceptance criterion must be a single line")
    if not text:
        raise TaskError("acceptance criterion must not be empty")
    return text


def _strip_trailing_blank(sections: list[_Section]) -> None:
    if not sections:
        return
    lines = list(sections[-1].lines)
    while len(lines) > 1 and not lines[-1].strip():
        lines.pop()
    sections[-1] = replace(sections[-1], lines=tuple(lines))
