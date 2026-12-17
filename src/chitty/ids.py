"""Task IDs, filenames and slugs."""

import re
from collections.abc import Callable, Collection, Iterable
from dataclasses import dataclass
from functools import total_ordering

from chitty.errors import ChittyError

SLUG_MAX_LENGTH = 60
PROVISIONAL_LETTERS = "BCDFGHJKMNPQRSTVWXZ"
PROVISIONAL_DIGITS = "23456789"
PROVISIONAL_LENGTH = 6

ID_RE = re.compile(
    r"(?P<prefix>[A-Z]+)-(?P<suffix>[1-9][0-9]*|(?=[0-9A-Z]*[A-Z])[0-9A-Z]+)",
    re.IGNORECASE,
)
PREFIX_RE = re.compile(r"[A-Z]+")
SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
NUMBER_RE = re.compile(r"[1-9][0-9]*")
FILENAME_SEPARATOR = "--"
SUFFIX = ".md"


class IdError(ChittyError):
    pass


@total_ordering
@dataclass(frozen=True)
class TaskId:
    prefix: str
    number: int | str

    def __str__(self) -> str:
        return f"{self.prefix}-{self.number}"

    def __lt__(self, other: "TaskId") -> bool:
        # Numeric IDs sort first; suffix IDs follow in lexical suffix order.
        return (self.prefix, *self._number_key()) < (other.prefix, *other._number_key())

    def _number_key(self) -> tuple[int, int | str]:
        if isinstance(self.number, int):
            return (0, self.number)
        return (1, self.number)

    @classmethod
    def parse(cls, text: str) -> "TaskId":
        match = ID_RE.fullmatch(text)
        if match is None:
            raise IdError(
                f"invalid task ID {text!r}: expected PREFIX-N or PREFIX-SUFFIX, e.g. TASK-13"
            )
        suffix = match["suffix"].upper()
        number: int | str = int(suffix) if suffix.isdigit() else suffix
        return cls(match["prefix"].upper(), number)


def ticket_branch_id(prefixes: Collection[str], branch: str) -> TaskId | None:
    if not ID_RE.fullmatch(branch):
        return None
    task_id = TaskId.parse(branch)
    if task_id.prefix in prefixes and branch == str(task_id).lower():
        return task_id
    return None


def provisional_suffix(draw: Callable[[int], int]) -> str:
    """Draw a six-character suffix containing a letter, without retrying."""
    alphabet = PROVISIONAL_LETTERS + PROVISIONAL_DIGITS
    return PROVISIONAL_LETTERS[draw(len(PROVISIONAL_LETTERS))] + "".join(
        alphabet[draw(len(alphabet))] for _ in range(PROVISIONAL_LENGTH - 1)
    )


def ticket_references(
    text: str, prefixes: Collection[str], *, foreign: Collection[str]
) -> list[TaskId]:
    """Find valid, case-sensitive ticket references in text, in appearance order."""
    allowed = set(prefixes)
    foreign_pattern = (
        re.compile(
            r"(?<![A-Za-z0-9._-])(?:" + "|".join(map(re.escape, foreign)) + r") `?\Z", re.IGNORECASE
        )
        if foreign
        else None
    )
    found: list[TaskId] = []
    seen: set[TaskId] = set()
    for match in re.finditer(r"(?<![A-Za-z0-9-])([A-Za-z]+)-([A-Za-z0-9]+)", text):
        if match[1] not in allowed or (
            foreign_pattern is not None and foreign_pattern.search(text[: match.start()])
        ):
            continue
        try:
            task_id = TaskId.parse(match[0])
        except IdError:
            continue
        if task_id not in seen:
            seen.add(task_id)
            found.append(task_id)
    return found


def resolve(text: str, default_prefix: str) -> TaskId:
    """Parse a user-supplied reference: `TASK-13`, or bare `13` for the default prefix."""
    if NUMBER_RE.fullmatch(text):
        return TaskId(default_prefix, int(text))
    return TaskId.parse(text)


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug[:SLUG_MAX_LENGTH].rstrip("-")


def filename(task_id: TaskId, slug: str) -> str:
    if not slug:
        return f"{task_id}{SUFFIX}"
    return f"{task_id}{FILENAME_SEPARATOR}{slug}{SUFFIX}"


def is_hidden_entry(name: str) -> bool:
    return name.startswith(".")


def parse_filename(name: str) -> tuple[TaskId, str]:
    """Split `TASK-13--add-search.md` into its ID and slug."""
    if not name.endswith(SUFFIX):
        raise IdError(f"task filename {name!r} must end with {SUFFIX}")
    stem = name.removesuffix(SUFFIX)
    id_text, _, slug = stem.partition(FILENAME_SEPARATOR)
    task_id = TaskId.parse(id_text)
    if id_text != str(task_id):
        raise IdError(f"task filename {name!r} must use an upper-case task ID")
    if FILENAME_SEPARATOR in stem and not SLUG_RE.fullmatch(slug):
        raise IdError(
            f"task filename {name!r} has an invalid slug {slug!r}: "
            "expected lowercase letters, digits and single hyphens"
        )
    return task_id, slug


def next_number(existing: Iterable[int]) -> int:
    return max(existing, default=0) + 1
