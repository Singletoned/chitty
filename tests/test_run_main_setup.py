import json
import sys

from tests.conftest import ReviewMergeRepo


def test_runner_reports_main_setup_failure_after_landing(review_repo: ReviewMergeRepo):
    setup = review_repo.tmp / "main_setup.py"
    setup.write_text(
        "from pathlib import Path\n"
        "import sys\n"
        f"if Path.cwd() == Path({str(review_repo.root)!r}) and Path('work.txt').exists():\n"
        "    print('main setup failed')\n"
        "    sys.exit(7)\n"
    )
    report = review_repo.tmp / "report.json"
    reporter = review_repo.tmp / "report.py"
    reporter.write_text(
        f"import json, sys\nopen({str(report)!r}, 'w').write(json.dumps(sys.argv[1:]))\n"
    )
    config = review_repo.root / "chitty.toml"
    text = config.read_text()
    lines = text.splitlines()
    lines = [
        f'setup = "{sys.executable} {setup}"' if line.startswith("setup = ") else line
        for line in lines
    ]
    text = "\n".join(lines) + "\n"
    config.write_text(
        text.replace(
            "autocommit = true",
            f'autocommit = true\nerror_reporter = "{sys.executable} {reporter} '
            '{message} {context}"',
        )
    )
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure setup and reporter")
    review_repo.branch_for_review()
    review_repo.run("run", "--mode", "review", exit_code=1)
    message, context = json.loads(report.read_text())
    assert str(review_repo.root) in message
    assert str(review_repo.root / ".chitty/check.log") in message
    assert json.loads(context)["phase"] == "landing"
    assert (review_repo.root / "work.txt").exists()
    assert (
        "status: done" in next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    )
    assert not review_repo.worktree.exists()
