import importlib.util
import statistics
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

SCRIPT = Path(__file__).parents[1] / "scripts" / "test_timings.py"
_spec = importlib.util.spec_from_file_location("test_timings_script", SCRIPT)
assert _spec is not None and _spec.loader is not None
module = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = module
_spec.loader.exec_module(module)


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
            ),
            max_size=25,
        )
    )


class TestSummarise(unittest.TestCase):
    @given(runs_strategy(), st.data())
    def test_summary_properties(self, runs, data):
        summary = module.summarise(runs)
        shuffled = data.draw(st.permutations(runs)) if runs else []
        self.assertEqual(summary, module.summarise(list(shuffled)))
        self.assertEqual(set(summary.slowest), {run.tier for run in runs})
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
        self.assertEqual(summary.pass_and_fail, sorted(expected_pairs))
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
                            (test, result.seconds, result.outcome)
                            for test, result in r.results.items()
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
            expected = sorted(medians, key=lambda test: (-medians[test], test))[
                : module.SLOWEST_TESTS
            ]
            self.assertEqual([item.test for item in slow], expected)
            for item in slow:
                self.assertEqual(item.median, medians[item.test])
                recent = [
                    r.results[item.test].seconds
                    for r in newest
                    if item.test in r.results and r.results[item.test].outcome != "skipped"
                ]
                self.assertEqual(item.recent_median, statistics.median(recent) if recent else None)


class TestScript(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.git("init", "--quiet")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.git("commit", "--quiet", "--allow-empty", "-m", "initial")
        self.commit = self.git("rev-parse", "--short", "HEAD").strip()
        self.reports = self.root / ".git" / "chitty" / "test-runs"
        self.reports.mkdir(parents=True)

    def git(self, *args):
        return subprocess.run(
            ["git", *args], cwd=self.root, check=True, capture_output=True, text=True
        ).stdout

    def run_script(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=self.root,
            capture_output=True,
            text=True,
            check=False,
        )

    def report(self, time, body):
        path = self.reports / f"20261201T0000{time}Z-check-{self.commit}.xml"
        path.write_text(f"<testsuite>{body}</testsuite>")
        return path

    def test_reports_and_bad_filename(self):
        self.report(
            "01",
            '<testcase classname="suite" name="flip" time="1"/>'
            '<testcase classname="suite" name="slow" time="9"/>',
        )
        self.report("02", '<testcase classname="suite" name="flip" time="2"><failure/></testcase>')
        result = self.run_script()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("suite.slow", result.stdout.split("Pass and fail:")[0])
        self.assertIn(f"suite.flip {self.commit}", result.stdout.split("Pass and fail:")[1])
        (self.reports / "notes.xml").write_text("<testsuite/>")
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("notes.xml", result.stderr)

    def test_invalid_reports(self):
        for body in [
            '<testcase classname="a" name="b"/>',
            '<testcase classname="a" name="b" time="-1"/>',
            '<testcase classname="a" name="b" time="nan"/>',
            '<testcase classname="a" name="b" time="inf"/>',
            '<testcase classname="a" name="b" time="1"/>' * 2,
            "<broken>",
        ]:
            with self.subTest(body=body):
                path = self.report("01", body)
                result = self.run_script()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(path.name, result.stderr)
                path.unlink()

    def test_missing_directory(self):
        self.reports.rmdir()
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(str(self.reports), result.stderr)
