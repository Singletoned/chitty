import statistics
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty_dev import test_timings as module


@st.composite
def runs_strategy(draw):
    result = st.builds(
        module.Result,
        seconds=st.integers(min_value=0, max_value=100).map(float),
        outcome=st.sampled_from(["passed", "failed", "skipped"]),
    )
    return draw(
        st.lists(
            st.builds(
                module.Run,
                time=st.integers(0, 15).map(str),
                tier=st.sampled_from(["check", "test"]),
                commit=st.sampled_from(["a", "b", "c"]),
                results=st.dictionaries(st.integers(0, 25).map(str), result, max_size=25),
                tree=st.one_of(st.none(), st.sampled_from(["a", "b"])),
            ),
            max_size=25,
        )
    )


@given(runs_strategy(), st.data())
def test_summary_properties(runs, data):
    """The timing summary matches a reference model for any runs in any order: slowest tests
    by median per tier and tests that both passed and failed on one commit.
    """
    summary = module.summarise(runs)
    shuffled = data.draw(st.permutations(runs)) if runs else []
    assert summary == module.summarise(list(shuffled))
    assert set(summary.slowest) == {run.tier for run in runs}
    expected_pairs = set()
    for run in runs:
        for test in run.results:
            outcomes = {
                r.results[test].outcome
                for r in runs
                if r.commit == run.commit and test in r.results
            }
            if {"passed", "failed"} <= outcomes:
                expected_pairs.add((test, run.commit))
    assert summary.pass_and_fail == sorted(expected_pairs)
    for tier, slow in summary.slowest.items():
        tier_runs = [run for run in runs if run.tier == tier]
        # The same deterministic tie-break applies only when timestamps and commits tie.
        newest = sorted(
            tier_runs,
            key=lambda r: (
                r.time,
                r.commit,
                tuple(
                    sorted(
                        (test, result.seconds, result.outcome) for test, result in r.results.items()
                    )
                ),
            ),
            reverse=True,
        )[: module.RECENT_RUNS]
        times = {
            test: [
                r.results[test].seconds
                for r in tier_runs
                if test in r.results and r.results[test].outcome != "skipped"
            ]
            for r in tier_runs
            for test in r.results
        }
        medians = {test: statistics.median(values) for test, values in times.items() if values}
        expected = sorted(medians, key=lambda test: (-medians[test], test))[: module.SLOWEST_TESTS]
        assert [item.test for item in slow] == expected
        for item in slow:
            assert item.median == medians[item.test]
            recent = [
                r.results[item.test].seconds
                for r in newest
                if item.test in r.results and r.results[item.test].outcome != "skipped"
            ]
            assert item.recent_median == (statistics.median(recent) if recent else None)


@dataclass
class Script:
    root: Path
    commit: str
    reports: Path

    def run(self):
        return subprocess.run(
            [sys.executable, "-m", "chitty_dev.test_timings"],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )

    def report(self, time, body):
        path = self.reports / f"20261201T0000{time}Z-check-{self.commit}.xml"
        path.write_text(f"<testsuite>{body}</testsuite>")
        return path


def git(root, *args):
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout


@pytest.fixture
def script(tmp_path):
    git(tmp_path, "init", "--quiet")
    git(tmp_path, "config", "user.email", "test@example.com")
    git(tmp_path, "config", "user.name", "Test")
    git(tmp_path, "commit", "--quiet", "--allow-empty", "-m", "initial")
    commit = git(tmp_path, "rev-parse", "--short", "HEAD").strip()
    reports = tmp_path / ".git" / "chitty" / "test-runs"
    reports.mkdir(parents=True)
    return Script(tmp_path, commit, reports)


def test_reports_and_bad_filename(script):
    """The timing script reports slow and flaky tests even with a stray file."""
    script.report(
        "01",
        '<testcase classname="suite" name="flip" time="1"/>'
        '<testcase classname="suite" name="slow" time="9"/>',
    )
    script.report("02", '<testcase classname="suite" name="flip" time="2"><failure/></testcase>')
    result = script.run()
    assert result.returncode == 0, result.stderr
    assert "suite.slow" in result.stdout.split("Pass and fail:")[0]
    assert f"suite.flip {script.commit}" in result.stdout.split("Pass and fail:")[1]
    bad = script.reports / "notes.xml"
    bad.write_text("<testsuite/>")
    with pytest.raises(ValueError) as error:
        module.read_run(bad)
    result = script.run()
    assert result.returncode == 0
    assert str(error.value) in result.stderr
    assert "suite.slow" in result.stdout


def test_read_run_tree(script):
    old = script.report("01", "")
    new = old.with_name(f"20261201T000002Z-check-{script.commit}-abc123.xml")
    new.write_text("<testsuite/>")
    assert module.read_run(old).tree is None
    assert module.read_run(new).tree == "abc123"


INVALID_BODIES = [
    '<testcase classname="a" name="b"/>',
    '<testcase classname="a" name="b" time="-1"/>',
    '<testcase classname="a" name="b" time="nan"/>',
    '<testcase classname="a" name="b" time="inf"/>',
    '<testcase classname="a" name="b" time="1"/>' * 2,
    "<broken>",
]


@given(st.lists(st.integers(min_value=0, max_value=len(INVALID_BODIES) + 1), max_size=20))
def test_read_runs_properties(kinds):
    with tempfile.TemporaryDirectory() as directory:
        paths = []
        expected_runs = []
        expected_errors = []
        for index, kind in enumerate(kinds):
            name = f"20261201T{index:06d}Z-check-a.xml" if kind else f"notes{index}.xml"
            path = Path(directory) / name
            body = '<testcase classname="suite" name="valid" time="1"/>'
            if 1 <= kind <= len(INVALID_BODIES):
                body = INVALID_BODIES[kind - 1]
            path.write_text(f"<testsuite>{body}</testsuite>")
            paths.append(path)
            try:
                expected_runs.append(module.read_run(path))
            except ValueError as error:
                expected_errors.append(str(error))
        assert module.read_runs(iter(paths)) == (expected_runs, expected_errors)


def test_invalid_reports(script, subtests):
    """Malformed reports are reported without excluding valid results."""
    script.report("02", '<testcase classname="suite" name="valid" time="1"/>')
    for body in INVALID_BODIES:
        with subtests.test(body=body):
            path = script.report("01", body)
            with pytest.raises(ValueError) as error:
                module.read_run(path)
            result = script.run()
            assert result.returncode == 0
            assert str(error.value) in result.stderr
            assert "suite.valid" in result.stdout
            path.unlink()


def test_missing_directory(script):
    """The timing script fails naming the reports directory when it is missing."""
    script.reports.rmdir()
    result = script.run()
    assert result.returncode != 0
    assert str(script.reports) in result.stderr
