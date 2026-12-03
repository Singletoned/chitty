import json
import sys
from pathlib import Path
from unittest import mock

from chitty.git import rebase_in_progress
from chitty.run import RunInterrupted
from chitty.store import Repo
from tests.conftest import ReviewMergeRepo

# The timeout case (exit code 124) uses a short limit and an agent that sleeps
# far past it. Every other case runs with no limit (`0`), so it cannot time out
# however slowly the machine runs.
TIMEOUT_CASE_SECONDS = 1
NO_LIMIT = 0


def configure_rebase_agent(
    review_repo: ReviewMergeRepo, exit_code: int, finish: bool, dirty: bool
) -> None:
    timeout = TIMEOUT_CASE_SECONDS if exit_code == 124 else NO_LIMIT
    script = review_repo.tmp / "rebase-agent.py"
    script.write_text(
        "import os, subprocess, sys, time\n"
        "from pathlib import Path\n"
        "mode = sys.argv[1]\n"
        "print(mode + '-stdout', flush=True)\n"
        "print(mode + '-stderr', file=sys.stderr, flush=True)\n"
        f"exit_code = {exit_code}\n"
        f"finish = {finish!r}\n"
        f"dirty = {dirty!r}\n"
        f"log = Path({str(review_repo.tmp / 'agent.log')!r})\n"
        "if mode == 'rebase':\n"
        "    task = next(Path('chitty/tasks').glob('TASK-1--*.md'))\n"
        f"    Path({str(review_repo.tmp / 'ticket-start')!r}).write_bytes(task.read_bytes())\n"
        f"    Path({str(review_repo.tmp / 'prompt')!r}).write_text(sys.argv[3])\n"
        "    log.open('a').write('rebase ' + repr(sys.argv[4:]) + '\\n')\n"
        "    if finish:\n"
        "        subprocess.run(['git', 'add', 'shared.txt'], check=True)\n"
        "        subprocess.run(\n"
        "            ['git', 'rebase', '--continue'], check=True,\n"
        "            env={**os.environ, 'GIT_EDITOR': 'true'},\n"
        "        )\n"
        "    if dirty:\n"
        "        Path('leftover.txt').write_text('uncommitted')\n"
        "    if exit_code == 124:\n"
        "        time.sleep(60)\n"
        "    if finish:\n"
        f"        Path({str(review_repo.tmp / 'ticket-end')!r}).write_bytes(task.read_bytes())\n"
        "    raise SystemExit(0 if exit_code == 124 else exit_code)\n"
        "log.open('a').write('review ' + repr(sys.argv[4:]) + '\\n')\n"
        "task = next(Path('chitty/tasks').glob('TASK-1--*.md'))\n"
        "task.write_text(task.read_text().replace('status: review', 'status: done'))\n"
        "subprocess.run(['git', 'add', str(task)], check=True)\n"
        "subprocess.run(['git', 'commit', '-m', 'review'], check=True)\n"
    )
    (review_repo.tmp / "agent.log").write_text("")
    config = review_repo.root / "chitty.toml"
    text = config.read_text()
    start = text.index("agent_command = ")
    end = text.index("\n", start)
    text = (
        text[:start]
        + f'agent_command = "{sys.executable} {script} '
        + '{mode} {id} {prompt}"'
        + text[end:]
    )
    text = text.replace(
        "[contexts.tasks]",
        'rebase_model = "cheap/model"\nreview_model = "review-model"\n'
        f"agent_timeout = {timeout}\n\n[contexts.tasks]",
    )
    config.write_text(text)


def branch_ticket_before_conflict(review_repo: ReviewMergeRepo):
    review_repo.git("switch", "--quiet", "-c", "task-1")
    review_repo.run("edit", "1", "-s", "doing")
    review_repo.run("edit", "1", "-s", "review")
    (review_repo.root / "work.txt").write_text("work\\n")
    (review_repo.root / "shared.txt").write_text("branch\\n")
    review_repo.git("add", "--all")
    review_repo.git("commit", "--quiet", "-m", "conflicting code work")
    review_repo.git("switch", "--quiet", "main")


def run_conflicted_review(review_repo: ReviewMergeRepo, exit_code: int, finish: bool, dirty: bool):
    configure_rebase_agent(review_repo, exit_code, finish, dirty)
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure test agent")
    branch_ticket_before_conflict(review_repo)
    review_repo.move_main(shared="main\n")
    result = review_repo.run("run", "--mode", "review", exit_code=0)
    repo = Repo.open(review_repo.worktree if review_repo.worktree.exists() else review_repo.root)
    return result, repo.find(repo.resolve("1")).task


def test_successful_rebase_session_precedes_reviewer_and_logs_mode(review_repo: ReviewMergeRepo):
    """On a conflict, a rebase agent on the cheap `rebase_model` resolves it before the reviewer
    starts, sharing one run log and its own usage record.
    """
    result, _ = run_conflicted_review(review_repo, 0, True, False)
    logs = [
        line.removeprefix("log: ")
        for line in result.stderr.splitlines()
        if line.startswith("log: ")
    ]
    assert len(logs) == 1, result.stderr
    path = review_repo.root / Path(logs[0])
    assert list((review_repo.root / ".git/chitty/run").glob("*.log")) == [path]
    markers = {"rebase-stdout", "rebase-stderr", "review-stdout", "review-stderr"}
    assert [line for line in path.read_text().splitlines() if line in markers] == [
        "rebase-stdout",
        "rebase-stderr",
        "review-stdout",
        "review-stderr",
    ]
    starts = (review_repo.tmp / "agent.log").read_text().splitlines()
    assert len(starts) == 2
    assert starts[0].startswith("rebase ")
    assert starts[1].startswith("review ")
    assert "A rebase onto the integration branch" in (review_repo.tmp / "prompt").read_text()
    assert (review_repo.tmp / "ticket-start").read_bytes() == (
        review_repo.tmp / "ticket-end"
    ).read_bytes()
    assert "--model" in starts[0]
    assert "cheap/model" in starts[0]
    assert "review-model" in starts[1]
    usage = review_repo.tmp / "data" / "chitty" / "usage" / "repo.jsonl"
    records = [json.loads(line) for line in usage.read_text().splitlines()]
    rebase_record = next(record for record in records if record["mode"] == "rebase")
    assert rebase_record["status_before"] == "review"
    assert rebase_record["status_after"] == "review"
    assert rebase_record["seconds"] >= 0


def test_rebase_command_requires_prompt(review_repo: ReviewMergeRepo):
    """An `agent_command` without `{prompt}` cannot start a rebase session, so the ticket goes back
    to `doing` with a note instead of a blind agent.
    """
    configure_rebase_agent(review_repo, 0, True, False)
    config = review_repo.root / "chitty.toml"
    config.write_text(config.read_text().replace(" {prompt}", ""))
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "remove agent prompt")
    branch_ticket_before_conflict(review_repo)
    review_repo.move_main(shared="main\n")
    review_repo.run("run", "--mode", "review")
    repo = Repo.open(review_repo.worktree)
    task = repo.find(repo.resolve("1")).task
    assert task.frontmatter.status == "doing"
    assert "the rebase session needs {prompt}" in (task.section("Notes") or "")
    assert not (review_repo.tmp / "agent.log").read_text()


def test_interrupt_aborts_rebase_without_starting_reviewer(review_repo: ReviewMergeRepo):
    """Interrupting the rebase session aborts the rebase and leaves the ticket in review without
    starting the reviewer.
    """
    configure_rebase_agent(review_repo, 0, True, False)
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure test agent")
    branch_ticket_before_conflict(review_repo)
    review_repo.move_main(shared="main\\n")

    def interrupt(*args, **kwargs):
        raise RunInterrupted("agent")

    with mock.patch("chitty.run._run_session", side_effect=interrupt):
        result = review_repo.run("run", "--mode", "review", exit_code=130)
    assert "interrupted during rebase" in result.stderr
    assert not rebase_in_progress(review_repo.worktree)
    assert review_repo.ticket().frontmatter.status == "review"
    assert not (review_repo.tmp / "agent.log").read_text()


def assert_failed_outcome(review_repo: ReviewMergeRepo, exit_code: int, finish: bool, dirty: bool):
    _, task = run_conflicted_review(review_repo, exit_code, finish, dirty)
    assert task.frontmatter.status == "doing"
    note = task.section("Notes") or ""
    assert "Review failed (integration)" in note
    assert "`shared.txt`" in note
    if exit_code == 0 and finish and dirty:
        assert "`leftover.txt`" in note
    elif exit_code == 0 and not finish:
        assert "rebase still in progress" in note
    elif exit_code == 1:
        assert "agent exited with status 1:" in note
    elif exit_code == 124:
        assert f"agent timed out after {TIMEOUT_CASE_SECONDS} seconds:" in note
    starts = (review_repo.tmp / "agent.log").read_text().splitlines()
    assert not [start for start in starts if start.startswith("review ")]
    if exit_code != 124:
        # A timed-out agent may be killed before it logs its start.
        assert len(starts) == 1
    review_repo.assert_no_rebase_in_progress()


def _failure_test(exit_code: int, finish: bool, dirty: bool):
    def test(review_repo: ReviewMergeRepo):
        """A rebase session that fails, times out, leaves the rebase unfinished or leaves files
        behind sends the ticket to `doing` with the reason and never starts the reviewer.
        """
        assert_failed_outcome(review_repo, exit_code, finish, dirty)

    return test


for _exit, _finished, _dirty in (
    (0, False, False),
    (0, False, True),
    (0, True, True),
    (1, False, False),
    (1, False, True),
    (1, True, False),
    (1, True, True),
    (124, False, False),
    (124, False, True),
    (124, True, False),
    (124, True, True),
):
    _name = f"test_exit_{_exit}_finish_{_finished}_dirty_{_dirty}"
    globals()[_name] = _failure_test(_exit, _finished, _dirty)
