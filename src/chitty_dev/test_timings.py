#!/usr/bin/env python3
"""Summarise saved JUnit reports from the current repository's Git common dir."""

import collections
import math
import pathlib
import re
import statistics
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from dataclasses import dataclass

SLOWEST_TESTS = 20
RECENT_RUNS = 10
REPORT_NAME = re.compile(r"(\d{8}T\d{6}Z)-([a-z]+)-([0-9a-f]+)(?:-([0-9a-f]+))?\.xml")


@dataclass(frozen=True)
class Result:
    seconds: float
    outcome: str


@dataclass(frozen=True)
class Run:
    time: str
    tier: str
    commit: str
    results: dict[str, Result]
    tree: str | None


@dataclass(frozen=True)
class SlowTest:
    test: str
    median: float
    recent_median: float | None


@dataclass(frozen=True)
class Summary:
    slowest: dict[str, list[SlowTest]]
    pass_and_fail: list[tuple[str, str]]


def read_run(path: pathlib.Path) -> Run:
    match = REPORT_NAME.fullmatch(path.name)
    if match is None:
        raise ValueError(f"{path}: invalid report filename")
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as error:
        raise ValueError(f"{path}: invalid XML: {error}") from error
    results: dict[str, Result] = {}
    for case in root.iter("testcase"):
        test = f"{case.get('classname')}.{case.get('name')}"
        if test in results:
            raise ValueError(f"{path}: duplicate test ID {test}")
        try:
            seconds = float(case.get("time", ""))
        except ValueError as error:
            raise ValueError(f"{path}: invalid time for {test}") from error
        if not math.isfinite(seconds) or seconds < 0:
            raise ValueError(f"{path}: invalid time for {test}")
        outcome = (
            "failed"
            if case.find("failure") is not None or case.find("error") is not None
            else "skipped"
            if case.find("skipped") is not None
            else "passed"
        )
        results[test] = Result(seconds, outcome)
    time, tier, commit, tree = match.groups()
    return Run(time, tier, commit, results, tree)


def read_runs(paths: Iterable[pathlib.Path]) -> tuple[list[Run], list[str]]:
    runs: list[Run] = []
    errors: list[str] = []
    for path in paths:
        try:
            runs.append(read_run(path))
        except ValueError as error:
            errors.append(str(error))
    return runs, errors


def summarise(runs: list[Run]) -> Summary:
    tiers: dict[str, list[Run]] = collections.defaultdict(list)
    outcomes: dict[tuple[str, str], set[str]] = collections.defaultdict(set)
    for run in runs:
        tiers[run.tier].append(run)
        for test, result in run.results.items():
            outcomes[test, run.commit].add(result.outcome)
    slowest: dict[str, list[SlowTest]] = {}
    for tier, tier_runs in sorted(tiers.items()):
        # Identical timestamp/commit reports need a stable tie-break at the cutoff.
        ordered = sorted(
            tier_runs,
            key=lambda run: (
                run.time,
                run.commit,
                tuple(sorted((test, r.seconds, r.outcome) for test, r in run.results.items())),
            ),
            reverse=True,
        )
        all_times: dict[str, list[float]] = collections.defaultdict(list)
        recent_times: dict[str, list[float]] = collections.defaultdict(list)
        for index, run in enumerate(ordered):
            for test, result in run.results.items():
                if result.outcome != "skipped":
                    all_times[test].append(result.seconds)
                    if index < RECENT_RUNS:
                        recent_times[test].append(result.seconds)
        tests = [
            SlowTest(
                test,
                statistics.median(times),
                statistics.median(recent_times[test]) if recent_times[test] else None,
            )
            for test, times in all_times.items()
        ]
        slowest[tier] = sorted(tests, key=lambda item: (-item.median, item.test))[:SLOWEST_TESTS]
    pairs = sorted(pair for pair, values in outcomes.items() if {"passed", "failed"} <= values)
    return Summary(slowest, pairs)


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
    summary = summarise(runs)
    for tier, tests in summary.slowest.items():
        print(f"{tier}:")
        for test in tests:
            recent = f"{test.recent_median:.3f}s" if test.recent_median is not None else "none"
            print(f"  {test.test}: median {test.median:.3f}s, recent median {recent}")
    print(
        "Reports name HEAD even with uncommitted changes; a pass-and-fail pair may reflect "
        "code changed before commit rather than a flaky test."
    )
    print("Pass and fail:")
    for test, commit in summary.pass_and_fail:
        print(f"  {test} {commit}")


if __name__ == "__main__":
    main()
