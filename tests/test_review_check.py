import re
import sys
import tomllib

import pytest
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

from chitty.ids import TaskId
from chitty.store import Edit, Repo
from tests import examples
from tests.conftest import ReviewMergeRepo


def configure_check(review_repo: ReviewMergeRepo, command):
    config = review_repo.root / "chitty.toml"
    config.write_text(
        re.sub(r"^check = .*$", f'check = "{command}"', config.read_text(), flags=re.MULTILINE)
    )
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure check")


def prepare(review_repo: ReviewMergeRepo, command):
    configure_check(review_repo, command)
    review_repo.git("switch", "--quiet", "-c", "task-1")
    review_repo.run("edit", "1", "-s", "doing")
    review_repo.git("commit", "--allow-empty", "--quiet", "-m", "work")


def configure_format(review_repo: ReviewMergeRepo, body: str) -> str:
    path = review_repo.tmp / "format.py"
    path.write_text(body)
    command = f"{sys.executable} {path}"
    config = review_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("check = ", f'format_command = "{command}"\ncheck = ', 1)
    )
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure format")
    return command


@settings(
    max_examples=examples(8),
    deadline=None,
    suppress_health_check=[HealthCheck.function_scoped_fixture],
)
@example(autocommit=False, subset={0})
@given(autocommit=st.booleans(), subset=st.sets(st.integers(min_value=0, max_value=2)))
def test_format_command_commits_exactly_what_it_changed(review_repo, autocommit, subset):
    if not review_repo.git("tag", "--list", "test-base").strip():
        review_repo.git("tag", "test-base")
    base = review_repo.git("rev-parse", "test-base").strip()
    review_repo.git("reset", "--hard")
    review_repo.git("checkout", "--quiet", "main")
    review_repo.git("reset", "--hard", base)
    if review_repo.git("branch", "--list", "task-1").strip():
        review_repo.git("branch", "-D", "task-1")
    ticket = next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md"))
    paths = ["one.txt", "two.txt", str(ticket.relative_to(review_repo.root))]
    for name in paths[:2]:
        (review_repo.root / name).write_text("original\n")
    config = review_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = true", f"autocommit = {str(autocommit).lower()}")
    )
    review_repo.git("add", "-u")
    review_repo.git("add", *paths[:2])
    review_repo.git("commit", "--quiet", "-m", "files")
    selected = [paths[i] for i in sorted(subset)]
    body = (
        f"from pathlib import Path\nfor name in {selected!r}:\n p = Path(name)\n"
        " text = p.read_text().replace('Description.', 'Formatted description.')\n"
        " p.write_text(text if name.endswith('.md') else 'formatted\\n')\n"
    )
    command = configure_format(review_repo, body)
    check = review_repo.tmp / "verify.py"
    check.write_text(
        f"from pathlib import Path\nfor name in {selected!r}:\n"
        " assert 'formatted' in Path(name).read_text().lower()\n"
    )
    prepare(review_repo, f"{sys.executable} {check}")
    if not autocommit:
        review_repo.git("add", "-u")
        review_repo.git("commit", "--quiet", "-m", "doing")
    before = review_repo.git("rev-parse", "HEAD").strip()
    review_repo.run("edit", "1", "-s", "review")
    commits = review_repo.git("log", "--format=%s", f"{before}..HEAD").splitlines()
    message = f"Format with `{command}`"
    assert commits.count(message) == bool(subset)
    if subset:
        changed = review_repo.git(
            "diff-tree", "--no-commit-id", "--name-only", "-r", f":/{message}"
        ).splitlines()
        assert set(changed) == set(selected)
    if 2 in subset:
        assert "Formatted description." in ticket.read_text()


def test_format_command_failures(review_repo: ReviewMergeRepo):
    marker = review_repo.tmp / "marker"
    command = configure_format(
        review_repo,
        "from pathlib import Path\nPath('shared.txt').write_text('formatted')\n"
        "raise SystemExit(3)\n",
    )
    check = review_repo.tmp / "verify.py"
    check.write_text(f"from pathlib import Path\nPath({str(marker)!r}).write_text('checked')\n")
    prepare(review_repo, f"{sys.executable} {check}")
    before = review_repo.git("rev-parse", "HEAD")
    result = review_repo.run("edit", "1", "-s", "review", exit_code=1)
    assert command in result.output
    assert (review_repo.root / "shared.txt").read_text() == "formatted"
    assert review_repo.git("rev-parse", "HEAD") == before
    assert not marker.exists()
    assert_doing(review_repo)
    review_repo.git("checkout", "--", "shared.txt")
    (review_repo.tmp / "format.py").write_text(
        "from pathlib import Path\nPath('shared.txt').write_text('formatted')\n"
    )
    check.write_text("raise SystemExit(4)\n")
    review_repo.run("edit", "1", "-s", "review", exit_code=1)
    assert_doing(review_repo)
    assert review_repo.git("log", "-1", "--format=%s").strip() == f"Format with `{command}`"
    assert review_repo.git("status", "--porcelain") == ""


@pytest.mark.parametrize("missing", [True, False])
def test_format_command_cannot_start_or_times_out(review_repo: ReviewMergeRepo, missing: bool):
    command = configure_format(review_repo, "import time\ntime.sleep(5)\n")
    config = review_repo.root / "chitty.toml"
    if missing:
        command = "missing-format-command"
        config.write_text(
            re.sub(
                r"^format_command = .*$",
                f'format_command = "{command}"',
                config.read_text(),
                flags=re.MULTILINE,
            )
        )
    else:
        config.write_text(
            config.read_text().replace(
                "autocommit = true", "autocommit = true\ncommand_timeout = 1"
            )
        )
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure failure")
    prepare(review_repo, "true")
    result = review_repo.run("edit", "1", "-s", "review", exit_code=1)
    assert command in result.output
    assert ("not found" if missing else "timed out") in result.output
    assert_doing(review_repo)


def test_format_command_skipped_with_check(review_repo: ReviewMergeRepo):
    marker = review_repo.tmp / "marker"
    configure_format(
        review_repo, f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n"
    )
    review_repo.run("edit", "1", "-s", "doing")
    review_repo.run("edit", "1", "-s", "review")
    assert not marker.exists()


def test_runner_main_skips_check(review_repo: ReviewMergeRepo):
    """In the runner workflow, moving to review with `HEAD` already on `main` skips the check and
    says so, since there is no branch work to check.
    """
    marker = review_repo.tmp / "marker"
    configure_check(
        review_repo,
        script(
            review_repo,
            f"from pathlib import Path\nPath({str(marker)!r}).write_text('x')\n"
            "raise SystemExit(3)\n",
        ),
    )
    review_repo.run("edit", "1", "-s", "doing")
    result = review_repo.run("edit", "1", "-s", "review")
    assert (
        "status: review"
        in next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    )
    assert not marker.exists()
    assert "skipped check: HEAD is already on main" in result.stderr
    assert "running check" not in result.stderr
    assert "check finished in" not in result.stderr


def test_merge_only_runs_check(review_repo: ReviewMergeRepo):
    """A branch whose only new commit is a merge still runs the check before review, so merged-in
    breakage is caught.
    """
    configure_check(review_repo, script(review_repo, "raise SystemExit(3)\n"))
    review_repo.git("switch", "--quiet", "-c", "side")
    (review_repo.root / "side.txt").write_text("side")
    review_repo.git("add", "side.txt")
    review_repo.git("commit", "--quiet", "-m", "side")
    review_repo.git("switch", "--quiet", "main")
    review_repo.run("edit", "1", "-s", "doing")
    review_repo.git("branch", "task-1")
    review_repo.git("switch", "--quiet", "task-1")
    review_repo.git("merge", "--quiet", "--no-ff", "side", "-m", "merge side")
    result = review_repo.run("edit", "1", "-s", "review", exit_code=1)
    assert "check failed with status 3" in result.output


def test_tickets_workflow_runs_check(review_repo: ReviewMergeRepo):
    """The tickets workflow with review on also runs the check before review, not only the runner
    workflow.
    """
    config = review_repo.root / "chitty.toml"
    text = config.read_text().replace('workflow = "runner"', 'workflow = "tickets"')
    config.write_text(text.replace('prefix = "TASK"', 'prefix = "TASK"\nreview = true'))
    configure_check(review_repo, script(review_repo, "raise SystemExit(3)\n"))
    review_repo.run("edit", "1", "-s", "doing")
    result = review_repo.run("edit", "1", "-s", "review", exit_code=1)
    assert "check failed with status 3" in result.output


def script(review_repo: ReviewMergeRepo, body):
    script = review_repo.tmp / "check.py"
    script.write_text(body)
    return f"{sys.executable} {script}"


def assert_doing(review_repo: ReviewMergeRepo):
    assert (
        "status: doing"
        in next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    )


def test_check_progress_passes(review_repo: ReviewMergeRepo):
    """Moving to review prints the check command, where its log goes and how long it took, so a slow
    check is not mistaken for a hang.
    """
    command = script(review_repo, "")
    prepare(review_repo, command)
    result = review_repo.run("edit", "1", "-s", "review")
    start = result.stderr.index("running check")
    command_pos = result.stderr.index(command, start)
    assert result.stderr.index("check finished in", command_pos) > command_pos
    assert f"running check {command} before review (output in .chitty/check.log)" in result.stderr
    assert re.search(r"check finished in \d+s\n", result.stderr)


def test_check_progress_fails(review_repo: ReviewMergeRepo):
    """A failing check still reports how long it took."""
    prepare(review_repo, script(review_repo, "raise SystemExit(3)\n"))
    result = review_repo.run("edit", "1", "-s", "review", exit_code=1)
    assert re.search(r"check finished in \d+s\n", result.stderr)


def assert_refused_review(review_repo: ReviewMergeRepo, result):
    assert "Nothing from this edit was saved." in result.output
    text = next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    assert "status: doing" in text
    assert "## Summary" not in text


def test_already_dirty(review_repo: ReviewMergeRepo):
    """Review is refused when the worktree has uncommitted changes, and nothing is saved, so the
    reviewed commit is the real work.
    """
    prepare(review_repo, script(review_repo, ""))
    (review_repo.root / "untracked").write_text("dirty")
    result = review_repo.run("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
    assert_refused_review(review_repo, result)
    assert "the worktree has uncommitted changes" in result.output
    assert "never set up" not in result.output


def test_passing_review_dirty(review_repo: ReviewMergeRepo):
    """Passing a review is refused when the worktree is dirty, so unreviewed changes never land with
    a `done` ticket.
    """
    prepare(review_repo, script(review_repo, ""))
    review_repo.run("edit", "1", "-s", "review")
    (review_repo.root / "untracked").write_text("dirty")
    result = review_repo.run("edit", "1", "-s", "done", "--note", "Reviewed.", exit_code=1)
    assert "Nothing from this edit was saved." in result.output
    assert (
        "status: review"
        in next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    )


def test_timeout(review_repo: ReviewMergeRepo):
    """A check that exceeds `command_timeout` refuses the move to review without saving, rather than
    hanging the agent.
    """
    config = review_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace("autocommit = true", "autocommit = true\ncommand_timeout = 1")
    )
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure timeout")
    prepare(review_repo, script(review_repo, "import time\ntime.sleep(5)\n"))
    result = review_repo.run("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
    assert_refused_review(review_repo, result)
    assert "never set up" not in result.output


def test_failure_without_setup(review_repo: ReviewMergeRepo):
    """With no `setup` configured, a failed check does not suggest running setup."""
    config = review_repo.root / "chitty.toml"
    config.write_text(re.sub(r"^setup = .*\n", "", config.read_text(), flags=re.MULTILINE))
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "remove setup")
    prepare(review_repo, script(review_repo, "raise SystemExit(3)\n"))
    result = review_repo.run("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
    assert_refused_review(review_repo, result)
    assert "never set up" not in result.output


def test_failure(review_repo: ReviewMergeRepo):
    """A failed check refuses review, saves nothing, logs output to `.chitty/check.log` and suggests
    `setup` in case the worktree was never set up.
    """
    prepare(review_repo, script(review_repo, "print('boom')\nraise SystemExit(3)\n"))
    before = review_repo.git("rev-parse", "HEAD")
    setup = tomllib.loads((review_repo.root / "chitty.toml").read_text())["setup"]
    result = review_repo.run("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
    assert_refused_review(review_repo, result)
    assert f"If this worktree was never set up, run `{setup}` first." in result.output
    assert "check failed with status 3" in result.output
    assert "boom" in (review_repo.root / ".chitty/check.log").read_text()
    assert_doing(review_repo)
    assert before == review_repo.git("rev-parse", "HEAD")


def test_missing(review_repo: ReviewMergeRepo):
    """A check command that does not exist refuses review with `check command not found`, not an
    obscure shell error.
    """
    prepare(review_repo, "nonexistent-chitty-check-command")
    result = review_repo.run("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
    assert "check command not found" in result.output
    assert_refused_review(review_repo, result)
    assert "never set up" not in result.output


def test_dirty(review_repo: ReviewMergeRepo):
    """A check that creates files refuses review and names them, since they are usually unformatted
    or generated files to fix on `main`.
    """
    prepare(
        review_repo,
        script(review_repo, "from pathlib import Path\nPath('made.txt').write_text('x')\n"),
    )
    result = review_repo.run("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
    assert (
        "cannot move TASK-1 to review; the check command changed files: `made.txt`. "
        "They are probably unformatted or generated on main; fix them there." in result.output
    )
    assert_refused_review(review_repo, result)
    assert "never set up" not in result.output


@pytest.mark.parametrize("format_configured", [False, True])
def test_check_changes_files_names_format_command(review_repo: ReviewMergeRepo, format_configured):
    if format_configured:
        configure_format(review_repo, "pass\n")
    prepare(
        review_repo,
        script(
            review_repo, "from pathlib import Path\nPath('tracked.txt').write_text('changed')\n"
        ),
    )
    (review_repo.root / "tracked.txt").write_text("original")
    review_repo.git("add", "tracked.txt")
    review_repo.git("commit", "--quiet", "-m", "add tracked file")
    result = review_repo.run("edit", "1", "-s", "review", exit_code=1)
    message = (
        "cannot move TASK-1 to review; the check command changed files: `tracked.txt`. "
        "They are probably unformatted or generated on main; fix them there."
    )
    guidance = (
        " If a formatter changed them, set `format_command` in the main checkout's Chitty "
        "configuration; Chitty then formats and commits before the check."
    )
    expected = message + ("" if format_configured else guidance)
    assert expected + " Nothing from this edit was saved." in result.output
    assert_refused_review(review_repo, result)


def test_check_changes_tracked_file(review_repo: ReviewMergeRepo):
    """A check that rewrites a tracked file also refuses review and names the file."""
    prepare(
        review_repo,
        script(
            review_repo, "from pathlib import Path\nPath('tracked.txt').write_text('changed')\n"
        ),
    )
    (review_repo.root / "tracked.txt").write_text("original")
    review_repo.git("add", "tracked.txt")
    review_repo.git("commit", "--quiet", "-m", "add tracked file")
    result = review_repo.run("edit", "1", "-s", "review", "--summary", "Done.", exit_code=1)
    assert (
        "cannot move TASK-1 to review; the check command changed files: `tracked.txt`. "
        "They are probably unformatted or generated on main; fix them there." in result.output
    )
    assert_refused_review(review_repo, result)


def test_skip(review_repo: ReviewMergeRepo):
    """Runner edits with `skip_current_version` skip the check, since the runner runs its own
    checks.
    """
    marker = review_repo.tmp / "marker"
    prepare(
        review_repo,
        script(
            review_repo,
            f"from pathlib import Path\nPath({str(marker)!r}).write_text('x')\n"
            "raise SystemExit(3)\n",
        ),
    )
    Repo.open(review_repo.root).edit(
        TaskId.parse("TASK-1"), Edit(status="review", skip_current_version=True)
    )
    assert not marker.exists()
    assert (
        "status: review"
        in next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    )
