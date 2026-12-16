"""Calculate test usefulness from report outcomes and coverage contexts."""

import html
import math
import pathlib
import statistics
import subprocess
import sys
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import Protocol

from coverage import CoverageData

from chitty_dev.test_timings import read_runs

MIN_SECONDS = 0.001


@dataclass(frozen=True)
class Point:
    test: str
    median: float
    caught: Fraction
    unique: int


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


def plot(points: list[Point], score: str, label: str) -> str:
    width, height, margin = 800, 320, 50
    max_x = max((math.log10(max(p.median, MIN_SECONDS)) for p in points), default=-3)
    min_x = math.log10(MIN_SECONDS)
    x_range = max(max_x - min_x, 1)
    max_y = max((float(getattr(p, score)) for p in points), default=0) or 1
    circles: list[str] = []
    for p in points:
        x = margin + (math.log10(max(p.median, MIN_SECONDS)) - min_x) / x_range * (
            width - 2 * margin
        )
        y = height - margin - float(getattr(p, score)) / max_y * (height - 2 * margin)
        title = html.escape(
            f"{p.test}\nMedian: {p.median} s\nCaught: {p.caught}\nUnique lines: {p.unique}"
        )
        circles.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4"><title>{title}</title></circle>')
    return (
        f'<h2>{html.escape(label)}</h2><svg viewBox="0 0 {width} {height}" '
        f'role="img" aria-label="{html.escape(label)} versus median seconds (log scale)">'
        f'<path d="M {margin} {margin} V {height - margin} H {width - margin}" '
        'fill="none" stroke="black"/>'
        + "".join(circles)
        + f'<text x="{margin}" y="{height - 15}">{MIN_SECONDS:g} s</text>'
        + f'<text x="{width - margin}" y="{height - 15}" text-anchor="end">'
        + f"{10 ** (min_x + x_range):.15g} s</text>"
        + f'<text x="{margin}" y="{margin - 10}">{max_y:.3g}</text></svg>'
    )


def render(points: list[Point]) -> str:
    rows: list[str] = []
    for p in sorted(points, key=lambda p: (-p.median, p.test)):
        cells = (p.test, str(p.median), str(p.caught), str(p.unique))
        rows.append("<tr>" + "".join(f"<td>{html.escape(cell)}</td>" for cell in cells) + "</tr>")
    return (
        '<!doctype html><html><head><meta charset="utf-8"><title>Test utility</title>'
        "<style>body{font-family:sans-serif}svg{width:100%;max-width:800px}"
        "circle{fill:steelblue}td,th{text-align:left;padding:.25em}</style></head><body>"
        "<h1>Test utility</h1><p>Median seconds (log scale) versus each score.</p>"
        + plot(points, "caught", "Caught failures")
        + plot(points, "unique", "Unique lines")
        + "<table><thead><tr><th>Test</th><th>Median seconds</th>"
        "<th>Caught failures</th><th>Unique lines</th></tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table></body></html>"
    )


def main() -> None:
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    directory = pathlib.Path(common) / "chitty" / "test-runs"
    if not directory.is_dir():
        raise FileNotFoundError(f"test reports directory does not exist: {directory}")
    runs, errors = read_runs(sorted(directory.glob("*.xml")))
    for error in errors:
        print(error, file=sys.stderr)
    coverage_path = pathlib.Path(".coverage").resolve()
    if not coverage_path.is_file():
        raise FileNotFoundError(f"coverage data does not exist: {coverage_path}")
    data = CoverageData(basename=str(coverage_path))
    data.read()
    if not (data.measured_contexts() - {""}):
        raise ValueError(f"coverage data has no non-empty context: {coverage_path}")
    contexts = {
        (filename, line): set(names)
        for filename in data.measured_files()
        for line, names in data.contexts_by_lineno(filename).items()
    }
    caught = caught_failures(runs)
    unique = unique_lines(contexts)
    times: dict[str, list[float]] = defaultdict(list)
    for run in runs:
        if run.tier == "check":
            for test, result in run.results.items():
                if result.outcome != "skipped":
                    times[test].append(result.seconds)
    points = [
        Point(test, statistics.median(values), caught.get(test, Fraction()), unique.get(test, 0))
        for test, values in times.items()
    ]
    output = pathlib.Path("tmp/test-utility.html")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render(points), encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
