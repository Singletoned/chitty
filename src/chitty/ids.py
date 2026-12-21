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
# first letter and pick the best one that is neither taken nor blocked. Letters
# near the front of the first word count most; later words count less.
PREFIX_LENGTHS = (3, 4)
PREFIX_FALLBACK_MAX_LENGTH = 6
PREFIX_SCORE_CONSONANT = 2
PREFIX_SCORE_VOWEL = -2
PREFIX_SCORE_EARLY = 6
PREFIX_SCORE_WORD_START = 2
PREFIX_SCORE_ADJACENT = 3
PREFIX_SCORE_CLUSTER = 3
PREFIX_SCORE_FINAL = 2
PREFIX_SCORE_FOUR_LETTERS = -2
PREFIX_LATER_WORD_DIVISOR = 2
PREFIX_PENALTY_SPLIT_DIGRAPH = 4
PREFIX_PENALTY_SIMILAR = 3
PREFIX_SIMILAR_ALLOWED = 1
PREFIX_SCORE_DISTINCT = 4
PREFIX_VOWELS = frozenset("aeiou")
PREFIX_DIGRAPHS = frozenset({"th", "ch", "sh", "ph", "ck", "ng", "wh"})
# Consonant pairs that read as one sound or a common onset: keeping both scores.
PREFIX_CLUSTERS = PREFIX_DIGRAPHS | frozenset(
    {
        "bl", "br", "cl", "cr", "dr", "fl", "fr", "gl", "gr", "pl", "pr", "sc",
        "sk", "sl", "sm", "sn", "sp", "st", "sw", "tr", "tw", "str",
    }
)  # fmt: skip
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
    word: int
    position: int
    vowel: bool
    final: bool
    distinct: bool


def _words(name: str) -> list[str]:
    """Split a name into lowercase words at punctuation and camelCase."""
    return [w.lower() for w in PREFIX_WORD_RE.findall(name)]


def _distinct_words(words: list[str], group: frozenset[str]) -> set[str]:
    """Words that set this name apart from related names in its group.

    A related name starts with the same word, as `cde-apps` and `cde-apps-tofu`
    do; a word none of them has (`tofu`) is what tells the two projects apart.
    """
    related = [_words(other) for other in group]
    related = [w for w in related if w and w[0] == words[0] and w != words]
    if not related:
        return set()
    return {word for word in words if not any(word in other for other in related)}


def _name_letters(name: str, group: frozenset[str]) -> list[_Letter]:
    words = _words(name)
    distinct: set[str] = _distinct_words(words, group) if words else set()
    letters: list[_Letter] = []
    for word_index, word in enumerate(words):
        for i, char in enumerate(word):
            vowel = char in PREFIX_VOWELS
            final = i == len(word) - 1
            letters.append(_Letter(char, word_index, i, vowel, final, word in distinct))
    return letters


def _letter_score(letter: _Letter) -> float:
    if letter.vowel:
        score = PREFIX_SCORE_VOWEL
    else:
        score = PREFIX_SCORE_CONSONANT + max(0, PREFIX_SCORE_EARLY - letter.position)
    if letter.position == 0:
        score += PREFIX_SCORE_WORD_START
    if letter.final:
        score += PREFIX_SCORE_FINAL
    if letter.distinct:
        return score / PREFIX_LATER_WORD_DIVISOR + PREFIX_SCORE_DISTINCT
    return score / PREFIX_LATER_WORD_DIVISOR**letter.word


def _candidate_score(letters: list[_Letter], picks: tuple[int, ...]) -> float:
    chosen = set(picks)
    score = sum(_letter_score(letters[i]) for i in picks)
    for a, b in pairwise(picks):
        if b == a + 1 and letters[a].word == letters[b].word:
            pair = letters[a].char + letters[b].char
            score += PREFIX_SCORE_ADJACENT + (
                PREFIX_SCORE_CLUSTER if pair in PREFIX_CLUSTERS else 0
            )
    for i in range(len(letters) - 1):
        pair = letters[i].char + letters[i + 1].char
        if pair in PREFIX_DIGRAPHS and (i in chosen) != (i + 1 in chosen):
            score -= PREFIX_PENALTY_SPLIT_DIGRAPH
    if len(picks) == 4:
        score += PREFIX_SCORE_FOUR_LETTERS
    return score


def _similarity(text: str, taken: frozenset[str]) -> int:
    """Count letters after the first that sit where a taken prefix has them, past one.

    Prefixes in a group should be told apart at a glance, not only be distinct,
    so a near copy of a taken prefix loses points. Only prefixes with the same
    first letter are compared: a different first letter already reads as distinct.
    """
    shared = max(
        (
            sum(a == b for a, b in zip(text[1:], other[1:]))
            for other in taken
            if other[0] == text[0]
        ),
        default=0,
    )
    return max(0, shared - PREFIX_SIMILAR_ALLOWED)


def _best_prefix(
    letters: list[_Letter], length: int, taken: frozenset[str]
) -> tuple[float, str] | None:
    best: dict[str, float] = {}
    for rest in combinations(range(1, len(letters)), length - 1):
        picks = (0, *rest)
        text = "".join(letters[i].char for i in picks).upper()
        if text in taken or text in PREFIX_BLOCKLIST:
            continue
        score = _candidate_score(letters, picks) - PREFIX_PENALTY_SIMILAR * _similarity(text, taken)
        best[text] = max(best.get(text, float("-inf")), score)
    if not best:
        return None
    # Highest score wins; ties go to the alphabetically first so output is stable.
    text = min(best, key=lambda text: (-best[text], text))
    return best[text], text


def suggest_prefix(name: str, taken: frozenset[str], group: frozenset[str]) -> str:
    """Suggest a short ticket prefix for a project name.

    `taken` holds the prefixes already used in the project's group, and `group`
    the names of the group's other projects; prefixes in one group must differ.
    """
    letters = _name_letters(name, group)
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
