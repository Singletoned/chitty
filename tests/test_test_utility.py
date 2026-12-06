import importlib.util
import math
import subprocess
import sys
from fractions import Fraction
from html.parser import HTMLParser
from pathlib import Path

from coverage import CoverageData
from hypothesis import given
from hypothesis import strategies as st


def load_script(name):
    path = Path(__file__).parents[1] / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"utility_test_{name}", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


sys.path.insert(0, str(Path(__file__).parents[1] / "scripts"))
timings = load_script("test_timings")
utility = load_script("test_utility")

TEST_IDS = ["suite.test_a", "suite.test_b", "other.test_c"]
result_strategy = st.builds(
    timings.Result,
    seconds=st.just(0.0),
    outcome=st.sampled_from(["passed", "failed", "skipped"]),
)
run_strategy = st.builds(
    timings.Run,
    time=st.just("20261201T000000Z"),
    tier=st.sampled_from(["check", "test", "thorough"]),
    commit=st.sampled_from(["a", "b"]),
    results=st.dictionaries(st.sampled_from(TEST_IDS), result_strategy),
    tree=st.sampled_from([None, "a", "b", "c"]),
)


@given(st.lists(run_strategy, max_size=20), st.lists(run_strategy, max_size=10), st.data())
def test_caught_failures_properties(runs, extra, data):
    expected = {}
    for tree in {run.tree for run in runs} - {None}:
        tree_runs = [run for run in runs if run.tree == tree]
        caught = []
        for test in TEST_IDS:
            outcomes = [run.results[test].outcome for run in tree_runs if test in run.results]
            if "failed" in outcomes and "passed" not in outcomes:
                caught.append(test)
        for test in caught:
            expected[test] = expected.get(test, Fraction()) + Fraction(1, len(caught))
    actual = utility.caught_failures(runs)
    assert actual == expected
    assert all(isinstance(value, Fraction) for value in actual.values())
    no_tree = [timings.Run(r.time, r.tier, r.commit, r.results, None) for r in extra]
    assert utility.caught_failures(runs + no_tree) == actual
    shuffled = data.draw(st.permutations(runs)) if runs else []
    assert utility.caught_failures(shuffled) == actual


@given(
    st.dictionaries(
        st.tuples(st.sampled_from(["a.py", "b.py"]), st.integers(1, 5)),
        st.sets(st.sampled_from(["", *TEST_IDS])),
    )
)
def test_unique_lines_properties(contexts_by_line):
    expected = {
        test: sum(contexts - {""} == {test} for contexts in contexts_by_line.values())
        for test in TEST_IDS
    }
    assert utility.unique_lines(contexts_by_line) == {
        test: count for test, count in expected.items() if count
    }


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_svg = False
        self.in_title = False
        self.in_cell = False
        self.titles = []
        self.rows = []
        self.row: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "svg":
            self.in_svg = True
        if tag == "title" and self.in_svg:
            self.in_title = True
            self.titles.append("")
        if tag == "tr":
            self.row = []
        if tag == "td":
            self.in_cell = True
            self.row.append("")

    def handle_endtag(self, tag):
        if tag == "svg":
            self.in_svg = False
        if tag == "title":
            self.in_title = False
        if tag == "td":
            self.in_cell = False
        if tag == "tr" and self.row:
            self.rows.append(self.row)

    def handle_data(self, data):
        if self.in_title:
            self.titles[-1] += data
        if self.in_cell:
            self.row[-1] += data


def parse_page(page):
    parser = PageParser()
    parser.feed(page)
    return parser


@given(
    st.lists(
        st.tuples(
            st.text(
                alphabet=st.characters(blacklist_categories=("Cc", "Cs", "Zl", "Zp")), min_size=1
            ),
            st.floats(min_value=0, max_value=10000, allow_nan=False, allow_infinity=False),
            st.integers(0, 100),
            st.integers(0, 100),
        ),
        unique_by=lambda item: item[0],
        max_size=20,
    )
)
def test_render_properties(values):
    points = [
        utility.Point(test, median, Fraction(caught), unique)
        for test, median, caught, unique in values
    ]
    page = parse_page(utility.render(points))
    assert sorted(title.splitlines()[0] for title in page.titles) == sorted(
        [point.test for point in points] * 2
    )
    assert [row[0] for row in page.rows] == [
        p.test for p in sorted(points, key=lambda p: (-p.median, p.test))
    ]


def test_plot_axis_matches_point_positions():
    class AxisParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.circles = []
            self.labels = []
            self.in_text = False

        def handle_starttag(self, tag, attrs):
            if tag == "circle":
                cx = dict(attrs)["cx"]
                assert cx is not None
                self.circles.append(float(cx))
            if tag == "text":
                self.in_text = True

        def handle_endtag(self, tag):
            if tag == "text":
                self.in_text = False

        def handle_data(self, data):
            if self.in_text:
                self.labels.append(data)

    for median in (0.002, 0.1):
        parser = AxisParser()
        parser.feed(
            utility.plot([utility.Point("test", median, Fraction(), 0)], "unique", "Unique")
        )
        right = float(parser.labels[1].removesuffix(" s"))
        expected = (
            50
            + math.log10(median / utility.MIN_SECONDS)
            / math.log10(right / utility.MIN_SECONDS)
            * 700
        )
        assert abs(parser.circles[0] - expected) < 0.01


def test_writes_page(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    reports = tmp_path / ".git/chitty/test-runs"
    reports.mkdir(parents=True)
    for index in range(2):
        (reports / f"20261201T00000{index}Z-check-a-b.xml").write_text(
            '<testsuite><testcase classname="suite" name="test_a" time="1"/>'
            '<testcase classname="suite" name="test_b" time="2"/></testsuite>'
        )
    coverage_path = tmp_path / ".coverage"
    data = CoverageData(basename=str(coverage_path))
    for index, test in enumerate(["suite.test_a", "suite.test_b"]):
        data.set_context(test)
        data.add_lines({str(tmp_path / "source.py"): {index + 1}})
    data.write()
    script = Path(__file__).parents[1] / "scripts/test_utility.py"

    def run():
        return subprocess.run(
            [sys.executable, str(script)], cwd=tmp_path, text=True, capture_output=True, check=False
        )

    result = run()
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "tmp/test-utility.html"
    page = parse_page((tmp_path / result.stdout.strip()).read_text())
    assert sorted(t.splitlines()[0] for t in page.titles) == sorted(
        ["suite.test_a", "suite.test_b"] * 2
    )
    coverage_path.unlink()
    for empty in (False, True):
        if empty:
            data = CoverageData(basename=str(coverage_path))
            data.add_lines({str(tmp_path / "source.py"): {1}})
            data.write()
        result = run()
        assert result.returncode != 0
        assert str(coverage_path) in result.stderr
