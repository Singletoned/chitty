"""Calculate test usefulness from report outcomes and coverage contexts."""

from collections import defaultdict
from collections.abc import Iterable, Mapping
from fractions import Fraction
from typing import Protocol


class ResultLike(Protocol):
    @property
    def outcome(self) -> str: ...


class RunLike(Protocol):
    @property
    def tree(self) -> str | None: ...

    @property
    def results(self) -> Mapping[str, ResultLike]: ...


def caught_failures(runs: Iterable[RunLike]) -> dict[str, Fraction]:
    outcomes: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    for run in runs:
        if run.tree is not None:
            for test, result in run.results.items():
                outcomes[run.tree][test].add(result.outcome)

    scores: dict[str, Fraction] = defaultdict(Fraction)
    for tests in outcomes.values():
        catching = [
            test for test, values in tests.items() if "failed" in values and "passed" not in values
        ]
        for test in catching:
            scores[test] += Fraction(1, len(catching))
    return dict(scores)


def unique_lines(contexts_by_line: dict[tuple[str, int], set[str]]) -> dict[str, int]:
    counts: dict[str, int] = defaultdict(int)
    for contexts in contexts_by_line.values():
        tests = contexts - {""}
        if len(tests) == 1:
            counts[next(iter(tests))] += 1
    return dict(counts)
