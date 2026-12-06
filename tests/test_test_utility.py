import importlib.util
import sys
from fractions import Fraction
from pathlib import Path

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
