import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).parents[1] / "scripts" / "retro.py"

COLD_READ_PASSED = """---
title: First
status: done
created: 2026-11-02
---

## Notes

Cold read by a fresh agent.

Reviewed: all good.

## History

- 2026-11-02T10:00:00Z a → backlog
- 2026-11-03T10:00:00Z a doing → review
- 2026-11-03T11:00:00Z b review → done
"""

FAILED_THEN_PASSED = """---
title: Second
status: done
created: 2026-11-02
---

## Notes

Review failed (tests): no test fails without the change.

Reviewed: fixed.

## History

- 2026-11-03T10:00:00Z a doing → review
- 2026-11-03T11:00:00Z b review → doing
- 2026-11-10T10:00:00Z a doing → review
- 2026-11-10T11:00:00Z b review → done
"""


class RetroRepo:
    def __init__(self, tmp_path: Path):
        self.root = tmp_path / "repo"
        self.data = tmp_path / "data"
        tasks = self.root / "chitty" / "tasks"
        tasks.mkdir(parents=True)
        (self.root / "chitty.toml").write_text('project = "demo"\n')
        (tasks / "TASK-1--first.md").write_text(COLD_READ_PASSED)
        (tasks / "TASK-2--second.md").write_text(FAILED_THEN_PASSED)
        usage = self.data / "chitty" / "usage"
        usage.mkdir(parents=True)
        records = [
            {"started": "2026-11-03T09:00:00Z", "seconds": 3600, "status_after": "review"},
            {"started": "2026-11-04T09:00:00Z", "seconds": 1800, "status_after": "error"},
        ]
        (usage / "demo.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
        self.git("init", "--quiet", "-b", "main")
        self.git("config", "user.email", "test@example.com")
        self.git("config", "user.name", "Test")
        self.commit("2026-11-03T12:00:00", "chitty: edit TASK-1 First")
        self.commit("2026-11-03T13:00:00", "Implement the first ticket")

    def git(self, *args: str, env: dict[str, str] | None = None) -> None:
        subprocess.run(["git", *args], cwd=self.root, check=True, capture_output=True, env=env)

    def commit(self, date: str, subject: str) -> None:
        env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
        self.git("commit", "--quiet", "--allow-empty", "-m", subject, env=env)

    def run_retro(self) -> str:
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(self.root)],
            env={**os.environ, "XDG_DATA_HOME": str(self.data)},
            check=True,
            capture_output=True,
            text=True,
        )
        return result.stdout


@pytest.fixture
def retro_repo(tmp_path: Path) -> RetroRepo:
    return RetroRepo(tmp_path)


def test_reports_reviews_cold_reads_sessions_and_commits_by_week(retro_repo: RetroRepo):
    """`retro.py` reports per ISO week the review pass rates, cold reads, runner hours and
    autocommit share, plus failure causes and repeat failures.
    """
    output = retro_repo.run_retro()
    assert "## demo" in output
    assert "| 2026-W45 | 1/1 | 100% of 1 | 0% of 1 | 2 | 1.5 | 1 | 2 | 50% |" in output
    assert "| 2026-W46 | 1/0 | - of 0 | - of 0 | 0 | 0.0 | 0 | 0 | - |" in output
    assert "Failed reviews by cause: tests 1" in output
    assert "- 1 TASK-2" in output


def test_letter_id_ticket_is_read(retro_repo: RetroRepo):
    (retro_repo.root / "chitty" / "tasks" / "TASK-AB12CD--broken.md").write_text(
        "---\ntitle: x\n---\n"
    )
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(retro_repo.root)],
        env={**os.environ, "XDG_DATA_HOME": str(retro_repo.data)},
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "TASK-AB12CD: no `created:` date" in result.stderr


def test_ticket_without_created_date_fails_loudly(retro_repo: RetroRepo):
    """`retro.py` fails naming a ticket with no `created:` date, rather than dropping it from the
    weekly figures.
    """
    (retro_repo.root / "chitty" / "tasks" / "TASK-3--broken.md").write_text("---\ntitle: x\n---\n")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(retro_repo.root)],
        env={**os.environ, "XDG_DATA_HOME": str(retro_repo.data)},
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "TASK-3: no `created:` date" in result.stderr
