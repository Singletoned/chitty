import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

from chitty_dev.coverage_floor import baseline, passes


@given(
    st.lists(st.integers(min_value=0, max_value=10)),
    st.dictionaries(
        st.integers(min_value=0, max_value=10), st.floats(allow_nan=False, allow_infinity=False)
    ),
    st.floats(allow_nan=False, allow_infinity=False),
)
def test_baseline_properties(keys, values, current):
    with tempfile.TemporaryDirectory() as directory:
        records = Path(directory)
        for k, value in values.items():
            (records / f"{k}.json").write_text(json.dumps({"percent_covered": value}))
        expected = next(((str(k), values[k]) for k in keys if k in values), None)
        result = baseline((str(k) for k in keys), records)
        assert result == expected
        assert passes(current, result) == (expected is None or current >= expected[1])


def test_floor_ignores_main_commits_the_branch_lacks(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()

    def run(total):
        report.write_text(json.dumps({"totals": {"percent_covered": total}}))
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path(__file__).resolve().parent.parent / "src")
        return subprocess.run(
            [sys.executable, "-m", "chitty_dev.coverage_floor", git("write-tree"), str(report)],
            cwd=tmp_path,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )

    git("init", "-b", "main")
    for directory in ("src", "tests"):
        (tmp_path / directory).mkdir()
        (tmp_path / directory / "file").write_text("initial")
    git("add", ".")
    git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "initial")
    report = tmp_path / "report.json"
    assert run(90.0).returncode == 0
    git("branch", "ticket")
    (tmp_path / "src/file").write_text("main")
    git("add", "src")
    git("-c", "user.name=Test", "-c", "user.email=test@example.com", "commit", "-m", "main")
    assert run(95.0).returncode == 0
    git("checkout", "ticket")
    (tmp_path / "src/file").write_text("ticket")
    git("add", "src")
    result = run(91.0)
    assert result.returncode == 0, result.stderr
    assert "baseline: 90.00%" in result.stdout
    assert run(89.0).returncode != 0


def test_floor(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()

    git("init", "-b", "initial")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.com")
    (tmp_path / "old").write_text("before source and tests")
    git("add", "old")
    git("commit", "-m", "old tree")
    for directory in ("src", "tests"):
        (tmp_path / directory).mkdir()
        (tmp_path / directory / "file").write_text("initial")
    git("add", ".")
    git("commit", "-m", "initial")
    records = tmp_path / ".git/chitty/coverage"
    report = tmp_path / "report.json"

    def run(total):
        report.write_text(json.dumps({"totals": {"percent_covered": total}}))
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path(__file__).resolve().parent.parent / "src")
        return subprocess.run(
            [sys.executable, "-m", "chitty_dev.coverage_floor", git("write-tree"), str(report)],
            cwd=tmp_path,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )

    result = run(90.0)
    assert result.returncode == 0 and "no baseline" in result.stdout
    git("branch", "-m", "main")
    for record in records.iterdir():
        record.unlink()
    result = run(90.0)
    assert result.returncode == 0 and "no baseline" in result.stdout
    (tmp_path / "src/file").write_text("92")
    git("add", "src")
    git("commit", "-m", "source")
    assert run(92.0).returncode == 0
    (tmp_path / "ticket").write_text("note")
    git("add", "ticket")
    git("commit", "-m", "ticket")
    (tmp_path / "src/file").write_text("new")
    git("add", "src")
    before = set(records.iterdir())
    result = run(91.995)
    assert result.returncode != 0
    assert "91.995" in result.stderr and "92.0" in result.stderr
    assert set(records.iterdir()) == before
    assert run(92.0).returncode == 0
    assert len(set(records.iterdir()) - before) == 1
