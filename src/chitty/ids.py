"""Task IDs, filenames and slugs."""

import re
from collections.abc import Callable, Collection, Iterable
from dataclasses import dataclass
from functools import total_ordering
from itertools import combinations, pairwise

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


# Prefix suggestion: score every subsequence of a project name that keeps its
# first letter and pick the best one that is neither taken nor blocked.
PREFIX_LENGTHS = (3, 4)
PREFIX_FALLBACK_MAX_LENGTH = 6
PREFERRED_PREFIX_LENGTH = 4
PREFIX_SCORE_CONSONANT = 2
PREFIX_SCORE_WORD_START = 3
PREFIX_SCORE_ONSET = 1
PREFIX_SCORE_FINAL_CLUSTER = 2
PREFIX_FINAL_CLUSTER_MAX = 2
PREFIX_SCORE_PREFERRED_LENGTH = 1
PREFIX_PENALTY_SPLIT_DIGRAPH = 3
PREFIX_PENALTY_DOUBLE_LETTER = 2
PREFIX_VOWELS = frozenset("aeiou")
PREFIX_CONSONANTS = "bcdfghjklmnpqrstvwxyz"
PREFIX_DIGRAPHS = frozenset({"th", "ch", "sh", "ph", "ck", "ng"})
PREFIX_BLOCKLIST = frozenset(
    {
        "ANAL", "ANUS", "ARSE", "COCK", "CRAP", "CUM", "CUNT", "DICK", "FAG",
        "FUCK", "KKK", "NAZI", "PISS", "PORN", "POO", "RAPE", "SEX", "SHIT",
        "SLUT", "TIT", "TITS", "TWAT", "WANK",
    }
)  # fmt: skip
PREFIX_WORD_RE = re.compile(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])")


@dataclass(frozen=True)
class _Letter:
    char: str
    score: int
    digraph_with_next: bool


def _name_letters(name: str) -> list[_Letter]:
    """Score each letter of the name's words; camelCase and punctuation split words."""
    letters: list[_Letter] = []
    for word in (w.lower() for w in PREFIX_WORD_RE.findall(name)):
        final_start = max(len(word.rstrip(PREFIX_CONSONANTS)), len(word) - PREFIX_FINAL_CLUSTER_MAX)
        for i, char in enumerate(word):
            vowel = char in PREFIX_VOWELS or (char == "y" and i > 0)
            score = 0 if vowel else PREFIX_SCORE_CONSONANT
            if i == 0:
                score += PREFIX_SCORE_WORD_START
            elif not vowel and i + 1 < len(word) and word[i + 1] in PREFIX_VOWELS:
                score += PREFIX_SCORE_ONSET
            if i >= final_start and not vowel:
                score += PREFIX_SCORE_FINAL_CLUSTER
            digraph = word[i : i + 2] in PREFIX_DIGRAPHS
            letters.append(_Letter(char, score, digraph))
    return letters


def _candidate_score(letters: list[_Letter], picks: tuple[int, ...]) -> int:
    chosen = set(picks)
    score = sum(letters[i].score for i in picks)
    for i, letter in enumerate(letters[:-1]):
        if letter.digraph_with_next and (i in chosen) != (i + 1 in chosen):
            score -= PREFIX_PENALTY_SPLIT_DIGRAPH
    for a, b in pairwise(picks):
        if letters[a].char == letters[b].char:
            score -= PREFIX_PENALTY_DOUBLE_LETTER
    if len(picks) == PREFERRED_PREFIX_LENGTH:
        score += PREFIX_SCORE_PREFERRED_LENGTH
    return score


def _best_prefix(
    letters: list[_Letter], length: int, taken: frozenset[str]
) -> tuple[int, str] | None:
    best: dict[str, int] = {}
    for rest in combinations(range(1, len(letters)), length - 1):
        picks = (0, *rest)
        text = "".join(letters[i].char for i in picks).upper()
        if text in taken or text in PREFIX_BLOCKLIST:
            continue
        best[text] = max(best.get(text, -(10**9)), _candidate_score(letters, picks))
    if not best:
        return None
    # Highest score wins; ties go to the alphabetically first so output is stable.
    text = min(best, key=lambda text: (-best[text], text))
    return best[text], text


def suggest_prefix(name: str, taken: frozenset[str]) -> str:
    """Suggest a short ticket prefix for a project name, avoiding taken ones."""
    letters = _name_letters(name)
    if not letters:
        raise IdError(f"cannot suggest a prefix for {name!r}: it has no letters")
    lengths = [n for n in PREFIX_LENGTHS if n <= len(letters)] or [len(letters)]
    scored = [best for n in lengths if (best := _best_prefix(letters, n, taken)) is not None]
    if scored:
        return min(scored, key=lambda best: (-best[0], best[1]))[1]
    longest = min(PREFIX_FALLBACK_MAX_LENGTH, len(letters))
    for length in range(max(lengths) + 1, longest + 1):
        if (best := _best_prefix(letters, length, taken)) is not None:
            return best[1]
    raise IdError(
        f"cannot suggest a prefix for {name!r}: every candidate is taken or blocked;"
        " choose one by hand"
    )
