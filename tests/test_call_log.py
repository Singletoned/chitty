import json
from datetime import UTC, datetime

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from chitty.call_log import call_project, calls_path, record_call
from tests.conftest import RepoDirs


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    calls=st.lists(
        st.tuples(
            st.one_of(st.none(), st.text()),
            st.lists(st.text(), max_size=5),
            st.one_of(st.none(), st.text()),
            st.sampled_from(["cli", "mcp"]),
            st.one_of(st.none(), st.integers()),
            st.floats(min_value=0, max_value=10000, allow_nan=False),
        ),
        max_size=8,
    )
)
def test_records_round_trip(repo: RepoDirs, calls: list, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(repo.root)
    monkeypatch.setenv("CHITTY_ACTOR", "tester")
    started = datetime(2024, 3, 1, 1, 2, 3, 456, tzinfo=UTC)
    path = calls_path(started)
    path.unlink(missing_ok=True)
    expected = []
    from chitty.config import load_repo_config

    project = load_repo_config(repo.root).project
    for command, options, error, front_end, exit_code, seconds in calls:
        record_call(
            project=call_project(),
            front_end=front_end,
            command=command,
            options=options,
            exit_code=exit_code,
            error=error,
            started=started,
            seconds=seconds,
        )
        expected.append(
            {
                "started": "2024-03-01T01:02:03.000456Z",
                "seconds": round(seconds, 3),
                "front_end": front_end,
                "command": command,
                "options": sorted(set(options)),
                "exit": exit_code,
                "error": error,
                "project": project,
                "actor": "tester",
            }
        )
    assert (
        [json.loads(line) for line in path.read_text().splitlines()] == expected
        if calls
        else not path.exists()
    )


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture])
@given(
    st.datetimes(
        min_value=datetime(2, 1, 2), max_value=datetime(9998, 12, 30), timezones=st.timezones()
    )
)
def test_calls_path_uses_utc_month(repo: RepoDirs, started: datetime) -> None:
    utc = started.astimezone(UTC)
    assert calls_path(started).name == f"{utc.year:04d}-{utc.month:02d}.jsonl"
    with pytest.raises(ValueError):
        calls_path(started.replace(tzinfo=None))


def test_project_and_actor(repo: RepoDirs, monkeypatch: pytest.MonkeyPatch) -> None:
    started = datetime(2024, 1, 1, tzinfo=UTC)
    monkeypatch.chdir(repo.root)
    monkeypatch.setenv("CHITTY_ACTOR", "tester")
    config = repo.root / "chitty.toml"
    config.write_text('project = "example-project"\n' + config.read_text())

    def log() -> dict:
        record_call(
            project=call_project(),
            front_end="cli",
            command=None,
            options=[],
            exit_code=None,
            error=None,
            started=started,
            seconds=0,
        )
        return json.loads(calls_path(started).read_text().splitlines()[-1])

    entry = log()
    assert (entry["project"], entry["actor"]) == ("example-project", "tester")
    monkeypatch.chdir(repo.tmp)
    assert log()["project"] is None
    monkeypatch.chdir(repo.root)
    (repo.root / "chitty.toml").write_text("invalid = [")
    assert log()["project"] is None
    (repo.root / "chitty.toml").write_text("")
    assert log()["project"] is None
    monkeypatch.delenv("CHITTY_ACTOR")
    assert log()["actor"] is None


def test_write_failure_warns(repo: RepoDirs, capsys: pytest.CaptureFixture[str]) -> None:
    started = datetime(2024, 1, 1, tzinfo=UTC)
    path = calls_path(started)
    path.parent.parent.mkdir(parents=True, exist_ok=True)
    path.parent.write_text("not a directory")
    record_call(
        project=None,
        front_end="cli",
        command=None,
        options=[],
        exit_code=None,
        error=None,
        started=started,
        seconds=0,
    )
    lines = capsys.readouterr().err.splitlines()
    assert len(lines) == 1
    assert lines[0].startswith("warning: cannot write call log: ")

    record_call(
        project=None,
        front_end="cli",
        command=None,
        options=[],
        exit_code=None,
        error=None,
        started=started.replace(tzinfo=None),
        seconds=0,
    )
    assert capsys.readouterr().err == (
        "warning: cannot write call log: started must be timezone-aware\n"
    )


def test_call_project_failure_warns(monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    def fail(_path):
        raise RuntimeError("lookup failed")

    monkeypatch.setattr("chitty.call_log.find_root", fail)
    assert call_project() is None
    assert capsys.readouterr().err == "warning: cannot write call log: lookup failed\n"
