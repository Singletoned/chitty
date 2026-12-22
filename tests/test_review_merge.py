import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from unittest import mock

from chitty import run as runner
from chitty.git import rebase_in_progress
from chitty.run import _changed_agents_block
from chitty.store import Repo
from tests.conftest import ReviewMergeRepo
from tests.timeout_support import command_timeout_after


def test_agents_file_present_only_on_branch_is_detected(review_repo: ReviewMergeRepo):
    """An `AGENTS.md` that exists only on the branch counts as a managed-block change, so a branch
    cannot re-add the guide behind `main`'s back.
    """
    review_repo.branch_for_review()
    review_repo.git("switch", "--quiet", "main")
    (review_repo.root / "AGENTS.md").unlink()
    review_repo.git("add", "-u", "AGENTS.md")
    review_repo.git("commit", "--quiet", "-m", "remove agents guide")
    review_repo.git("switch", "--quiet", "task-1")
    (review_repo.root / "AGENTS.md").write_text("branch-only instructions\n")

    assert _changed_agents_block(review_repo.root)


def test_main_only_managed_block_change_does_not_change_branch(review_repo: ReviewMergeRepo):
    """A managed-block change made only on `main` is not blamed on the branch, so `chitty init`
    upgrades never fail reviews.
    """
    review_repo.branch_for_review()
    agents = review_repo.root / "AGENTS.md"
    agents.write_text(
        agents.read_text().replace(
            "Tasks live in `chitty/`; use the `chitty` CLI or MCP, and do not hand-edit",
            "Tasks live in `tickets/`; use the `chitty` CLI or MCP, and do not hand-edit",
        )
    )
    review_repo.git("add", "AGENTS.md")
    review_repo.git("commit", "--quiet", "-m", "refresh managed guide")
    review_repo.git("switch", "--quiet", "task-1")

    assert not _changed_agents_block(review_repo.root)


def test_branch_managed_block_change_is_detected_after_main_changes_too(
    review_repo: ReviewMergeRepo,
):
    """A branch's own managed-block change is still caught after `main` changes the block too, by
    comparing with the merge base.
    """
    review_repo.branch_for_review()
    review_repo.git("switch", "--quiet", "task-1")
    agents = review_repo.root / "AGENTS.md"
    branch_text = agents.read_text()
    changed_branch_text = branch_text.replace(
        "Tasks live in `chitty/`", "Tasks live in `branch-tickets/`"
    )
    assert branch_text != changed_branch_text
    agents.write_text(changed_branch_text)
    review_repo.git("add", "AGENTS.md")
    review_repo.git("commit", "--quiet", "-m", "change branch managed guide")
    review_repo.git("switch", "--quiet", "main")
    agents.write_text(review_repo.git("show", "main:AGENTS.md"))
    main_text = agents.read_text()
    agents.write_text(
        main_text.replace("<!-- chitty:end -->", "Main refresh.\n<!-- chitty:end -->")
    )
    review_repo.git("add", "AGENTS.md")
    review_repo.git("commit", "--quiet", "-m", "refresh main managed guide")
    review_repo.git("switch", "--quiet", "task-1")
    agents.write_text(review_repo.git("show", "task-1:AGENTS.md"))

    assert review_repo.git("show", "task-1:AGENTS.md") != review_repo.git("show", "main:AGENTS.md")
    merge_base = review_repo.git("merge-base", "main", "task-1").strip()
    assert review_repo.git("show", f"{merge_base}:AGENTS.md") != review_repo.git(
        "show", "task-1:AGENTS.md"
    )
    assert _changed_agents_block(review_repo.root, "main")


def test_managed_block_change_fails_without_starting_review(review_repo: ReviewMergeRepo):
    """A branch that changes Chitty's managed block in `AGENTS.md` fails review before any agent or
    setup runs, since only `chitty init` may change it.
    """
    review_repo.branch_for_review()
    review_repo.git("switch", "--quiet", "task-1")
    agents = review_repo.root / "AGENTS.md"
    agents.write_text(
        agents.read_text().replace(
            "Tasks live in `chitty/`; use the `chitty` CLI or MCP, and do not hand-edit",
            "Tasks live elsewhere; use the `chitty` CLI or MCP, and do not hand-edit",
        )
    )
    review_repo.git("add", "AGENTS.md")
    review_repo.git("commit", "--quiet", "-m", "change managed guide")
    review_repo.git("switch", "--quiet", "main")

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout == "TASK-1: review → doing\n"
    assert not (review_repo.logs / "agent").exists()
    assert not (review_repo.logs / "setup").exists()
    assert (
        "Review failed (work): the branch changes Chitty's managed block in AGENTS.md; "
        "only chitty init on the main checkout may change it. Restore that block from main."
        in (review_repo.ticket().section("Notes") or "")
    )


def test_change_outside_managed_block_passes_review(review_repo: ReviewMergeRepo):
    """Edits to `AGENTS.md` outside the managed block pass review, so projects keep control of their
    own guidance.
    """
    review_repo.branch_for_review()
    review_repo.git("switch", "--quiet", "task-1")
    agents = review_repo.root / "AGENTS.md"
    agents.write_text("Heading outside the guide.\n\n" + agents.read_text())
    review_repo.git("add", "AGENTS.md")
    review_repo.git("commit", "--quiet", "-m", "change outside managed guide")
    review_repo.git("switch", "--quiet", "main")
    review_repo.move_main()

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout == "TASK-1: review → done\n"
    assert (review_repo.logs / "agent").exists()


def test_branchless_review_ticket_is_reviewed_and_landed(review_repo: ReviewMergeRepo):
    """A branchless review creates a branch, runs the reviewer and lands the verdict."""
    review_repo.branch_for_review()
    review_repo.git("worktree", "add", "--quiet", str(review_repo.worktree), "task-1")
    review_repo.git("worktree", "remove", "--force", str(review_repo.worktree))
    review_repo.git("branch", "-D", "task-1")
    review_repo.run("edit", "1", "-s", "review")
    assert (
        Repo.open(review_repo.root)
        .find(Repo.open(review_repo.root).resolve("1"))
        .task.frontmatter.status
        == "review"
    )

    assert not review_repo.git("branch", "--list", "task-1").strip()
    assert not review_repo.worktree.exists()

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout == "TASK-1: review → done\n"
    assert (review_repo.logs / "agent").exists()
    ticket = Repo.open(review_repo.root).find(Repo.open(review_repo.root).resolve("1")).task
    assert ticket.frontmatter.status == "done"
    assert not review_repo.git("branch", "--list", "task-1").strip()
    assert not review_repo.worktree.exists()


def test_review_lands_directly_without_an_extra_review(review_repo: ReviewMergeRepo):
    """A passed review fast-forwards `main` with no merge commit, marks the ticket done and removes
    the branch and worktree.
    """
    review_repo.branch_for_review()
    base = review_repo.git("rev-parse", "main").strip()

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout.splitlines()[-1] == "TASK-1: review → done"
    assert review_repo.git("merge-base", base, "main").strip() == base
    assert review_repo.git("rev-parse", "main").strip() != base
    assert review_repo.git("rev-list", "--merges", "--count", "main").strip() == "0"
    assert (
        "status: done" in next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    )
    assert not review_repo.worktree.exists()
    assert not review_repo.git("branch", "--list", "task-1").strip()


def test_dirty_main_at_landing_keeps_ticket_done(review_repo: ReviewMergeRepo):
    review_repo.branch_for_review()
    hook = review_repo.tmp / "dirty_main.py"
    hook.write_text(
        f"from pathlib import Path\np = Path({str(review_repo.root / 'chitty.toml')!r})\n"
        "p.write_text(p.read_text() + '\\n# dirty\\n')\n"
    )
    (review_repo.logs / "review_hook").write_text(str(hook))
    head = review_repo.git("rev-parse", "main")

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout == "TASK-1: review → done\n"
    assert (
        "not landed TASK-1 yet: the main checkout is dirty; a later run retries it" in result.stderr
    )
    assert "working tree is dirty" in result.stderr
    assert review_repo.git("rev-parse", "main") == head
    ticket = review_repo.git("show", "task-1:chitty/tasks/TASK-1--review-me.md")
    assert "status: done" in ticket
    assert "Runner error" not in ticket
    assert review_repo.worktree.exists()


def test_landing_waits_for_main_checkout_write(review_repo: ReviewMergeRepo):
    """Landing waits for another process holding the main-checkout lock, so it never trips over a
    write in progress.
    """
    review_repo.branch_for_review(shared="branch\n")
    (review_repo.logs / "advance_main").write_text(str(review_repo.root))
    (review_repo.logs / "hold_main").write_text(str(review_repo.root))

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout == "TASK-1: review → done\n"
    assert review_repo.git("show", "main:shared.txt") == "branch\n"
    assert review_repo.git("status", "--porcelain") == ""
    assert not review_repo.worktree.exists()
    assert not review_repo.git("branch", "--list", "task-1").strip()


def test_main_advances_during_review_and_landing_checks_merged_branch(review_repo: ReviewMergeRepo):
    """When `main` moves during review, landing rebases and checks the combined result before fast-
    forwarding, so untested combinations never land.
    """
    review_repo.branch_for_review()
    (review_repo.logs / "advance_main").write_text(str(review_repo.root))
    before = review_repo.git("rev-parse", "main").strip()

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout.splitlines()[-1] == "TASK-1: review → done"
    assert (review_repo.logs / "landing_check").read_text() == "checked merged main"
    assert (review_repo.root / "main-late.txt").read_text() == "main advanced during review\n"
    assert review_repo.git("rev-parse", "main").strip() != before
    assert review_repo.git("rev-list", "--merges", "--count", "main").strip() == "0"
    assert (
        "status: done" in next((review_repo.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    )
    assert not review_repo.worktree.exists()
    assert not review_repo.git("branch", "--list", "task-1").strip()


def test_review_setup_failure_records_error_on_branch(review_repo: ReviewMergeRepo):
    """A setup failure before review records the error on the ticket branch and leaves `main`
    untouched.
    """
    review_repo.branch_for_review()
    config = review_repo.root / "chitty.toml"
    # Keep the failing setup command in a main commit so review preflight uses it.
    config.write_text(
        re.sub(r"^setup = .*$", 'setup = "false"', config.read_text(), flags=re.MULTILINE)
    )
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure failing setup")
    main_head = review_repo.git("rev-parse", "main").strip()
    ticket_path = "chitty/tasks/TASK-1--review-me.md"
    main_ticket = review_repo.git("show", f"main:{ticket_path}")

    result = review_repo.run("run", "--mode", "review")

    assert "review → error" in result.stdout
    assert review_repo.git("rev-parse", "main").strip() == main_head
    assert review_repo.git("show", f"main:{ticket_path}") == main_ticket
    branch_ticket = review_repo.git("show", f"task-1:{ticket_path}")
    assert "status: error" in branch_ticket
    assert "Runner error (setup)" in branch_ticket
    assert "setup exited with status 1" in branch_ticket
    prior_ticket = review_repo.git("show", f"task-1~1:{ticket_path}")
    assert "status: review" in prior_ticket
    assert "Runner error" not in prior_ticket


def test_landing_failure_escalates_after_two_failures(review_repo: ReviewMergeRepo):
    """A landing failure counts as a failed review, so the third failure blocks the ticket for a
    human.
    """
    review_repo.branch_for_review(failures=2)
    (review_repo.logs / "advance_main").write_text(str(review_repo.root))
    (review_repo.logs / "fail_landing_check").write_text("fail")
    review_repo.run("run", "--mode", "review")
    ticket = review_repo.ticket()
    assert ticket.frontmatter.status == "blocked"
    assert ticket.frontmatter.owner == "human"
    notes = ticket.section("Notes") or ""
    assert "Escalated to human review: failed review 3 times" in notes
    assert "Review failed (integration):" in notes


def test_failing_check_after_main_advances_preserves_main_and_worktree(
    review_repo: ReviewMergeRepo,
):
    """A landing check that fails on the rebased branch sends the ticket back to `doing` with the
    log and keeps `main`, branch and worktree for the fix.
    """
    review_repo.branch_for_review()
    (review_repo.logs / "advance_main").write_text(str(review_repo.root))
    (review_repo.logs / "fail_landing_check").write_text("fail")

    result = review_repo.run("run", "--mode", "review")

    assert "done → doing" in result.stdout
    notes = review_repo.ticket().section("Notes") or ""
    assert "landing check exited with status 7" in notes
    assert "landing check exited with status 7; output in `.chitty/check.log`" in notes
    assert "LANDING_MARKER" in notes
    assert "Review failed (integration):" in notes
    assert "Resolve the landing problem" not in notes
    review_repo.git("merge-base", "--is-ancestor", "main", "task-1")
    log = (review_repo.worktree / ".chitty/check.log").read_text()
    assert log.startswith("# chitty landing check: ")
    assert "LANDING_MARKER" in log
    assert log.endswith("# exit 7\n")
    assert str(review_repo.worktree) in notes
    assert (review_repo.logs / "landing_check").read_text() == "checked merged main"
    assert "main advanced" in review_repo.git("log", "-3", "--format=%s", "main")
    assert review_repo.git("rev-list", "--merges", "--count", "main").strip() == "0"
    assert review_repo.git("status", "--porcelain") == ""
    assert review_repo.worktree.exists()
    assert review_repo.git("branch", "--list", "task-1").strip()


def _review_change(review_repo: ReviewMergeRepo, path: str, content: str) -> None:
    script = review_repo.tmp / "review_change.py"
    script.write_text(
        "from pathlib import Path\nimport subprocess\n"
        f"Path({path!r}).write_text({content!r})\n"
        f"subprocess.run(['git', 'add', {path!r}], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'review change'], check=True)\n"
    )
    (review_repo.logs / "review_hook").write_text(str(script))


def _assert_landing_error(review_repo: ReviewMergeRepo, output: str, main_head: str, cause: str):
    assert "done → error" in output
    assert review_repo.git("rev-parse", "main").strip() == main_head.strip()
    ticket = review_repo.git("show", "task-1:chitty/tasks/TASK-1--review-me.md")
    assert "status: error" in ticket
    assert "Runner error (landing)" in ticket
    assert cause in ticket
    assert review_repo.worktree.exists()


def test_protected_change_during_review_ends_in_landing_error(review_repo: ReviewMergeRepo):
    config = review_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            "autocommit = true", "protected_paths = ['shared.txt']\nautocommit = true"
        )
    )
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "protect shared file")
    review_repo.run("init")
    review_repo.branch_for_review()
    _review_change(review_repo, "shared.txt", "review change\n")
    main_head = review_repo.git("rev-parse", "main")

    result = review_repo.run("run", "--mode", "review")

    _assert_landing_error(
        review_repo, result.stdout, main_head, "the branch changes protected files"
    )


def test_config_change_during_review_ends_in_landing_error(review_repo: ReviewMergeRepo):
    review_repo.branch_for_review()
    config = (review_repo.root / "chitty.toml").read_text()
    _review_change(review_repo, "chitty.toml", config + "\n# review change\n")
    main_head = review_repo.git("rev-parse", "main")

    result = review_repo.run("run", "--mode", "review")

    _assert_landing_error(review_repo, result.stdout, main_head, "the branch changes `chitty.toml`")


def test_main_conflict_during_review_ends_in_landing_error(review_repo: ReviewMergeRepo):
    review_repo.branch_for_review()
    review_repo.git("switch", "--quiet", "task-1")
    (review_repo.root / "main-late.txt").write_text("branch version\n")
    review_repo.git("add", "main-late.txt")
    review_repo.git("commit", "--quiet", "-m", "add conflicting file")
    review_repo.git("switch", "--quiet", "main")
    (review_repo.logs / "advance_main").write_text(str(review_repo.root))

    result = review_repo.run("run", "--mode", "review")

    main_head = (review_repo.logs / "advance_main_head").read_text()
    _assert_landing_error(review_repo, result.stdout, main_head, "conflicts in `main-late.txt`")


def test_missing_landing_command_records_error(review_repo: ReviewMergeRepo):
    """A missing landing check command puts the ticket in `error` with a retry hint, since this is a
    setup problem, not a work defect.
    """
    config = review_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            "autocommit = true",
            f'autocommit = true\nlanding_check = "{review_repo.tmp / "missing-command"}"',
        )
    )
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure missing check")
    review_repo.branch_for_review()
    result = review_repo.run("run", "--mode", "review")
    assert "done → error" in result.stdout
    ticket = review_repo.git("show", "task-1:chitty/tasks/TASK-1--review-me.md")
    assert "Runner error (landing)" in ticket
    assert "command not found" in ticket
    assert (
        "Retry: fix the cause, then `chitty run --errors` retries the landing without an agent."
        in ticket
    )


def test_landing_check_timeout_records_error_without_advancing_main(review_repo: ReviewMergeRepo):
    """A landing check that times out records an error, logs it and leaves `main`, the branch and
    the worktree as they were.
    """
    setup = review_repo.tmp / "setup.py"
    setup.write_text("import time\ntime.sleep(2)\n" + setup.read_text())
    slow = review_repo.tmp / "slow-landing"
    slow.write_text(
        f"#!{sys.executable}\nimport time\nprint('landing', flush=True)\ntime.sleep(5)\n"
    )
    slow.chmod(slow.stat().st_mode | stat.S_IXUSR)
    config = review_repo.root / "chitty.toml"
    config.write_text(
        config.read_text().replace(
            "agent_command = ", f'landing_check = "{slow}"\nagent_command = '
        )
    )
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure landing timeout")
    review_repo.branch_for_review()
    main_head = review_repo.git("rev-parse", "main").strip()

    landing_check = runner._landing_check
    with (
        command_timeout_after(b"\nlanding\n", slow),
        mock.patch.object(
            runner,
            "_landing_check",
            side_effect=lambda command, worktree, timeout: landing_check(command, worktree, 1),
        ),
    ):
        result = review_repo.run("run", "--mode", "review")

    assert "done → error" in result.stdout
    assert review_repo.git("rev-parse", "main").strip() == main_head
    branch_ticket = review_repo.git("show", "task-1:chitty/tasks/TASK-1--review-me.md")
    assert "Runner error (landing)" in branch_ticket
    assert "landing check timed out after 1 seconds" in branch_ticket
    log = (review_repo.worktree / ".chitty/check.log").read_text()
    assert log.startswith("# chitty landing check: ")
    assert "\nlanding\n" in log
    assert log.endswith("# timed out after 1 seconds\n")
    assert (review_repo.logs / "setup").exists()
    assert review_repo.worktree.exists()
    assert not review_repo.git("status", "--porcelain", cwd=review_repo.worktree).strip()
    assert review_repo.git("branch", "--list", "task-1").strip()


def test_cleanup_failure_after_landing_keeps_ticket_done(review_repo: ReviewMergeRepo):
    """If worktree cleanup fails after landing, the ticket stays `done` and the worktree is kept,
    since the work already landed.
    """
    review_repo.branch_for_review()
    check_script = review_repo.tmp / "landing_check.py"
    check_script.write_text(
        "from pathlib import Path\n"
        "ticket = next(Path('chitty/tasks').glob('TASK-1--*.md'))\n"
        "if 'status: done' in ticket.read_text():\n"
        "    Path('stray.txt').write_text('stray')\n"
    )
    result = review_repo.run("run", "--mode", "review")
    assert result.stdout.splitlines()[-1] == "TASK-1: review → done"
    assert "kept worktree" in result.stderr
    for branch in ("main", "task-1"):
        ticket = review_repo.git("show", f"{branch}:chitty/tasks/TASK-1--review-me.md")
        assert "status: done" in ticket
        assert "Runner error" not in ticket


def test_landing_failure_records_error_on_branch_without_advancing_main(
    review_repo: ReviewMergeRepo,
):
    """A failed landing check records the integration failure on the branch in a commit touching
    only the ticket, and does not advance `main`.
    """
    review_repo.branch_for_review()
    fake = review_repo.tmp / "bin" / "fake"
    fake.parent.mkdir(exist_ok=True)
    fake.write_text(
        "#!" + sys.executable + "\n"
        "from pathlib import Path\n"
        "import subprocess\n"
        "ticket = next(Path('chitty/tasks').glob('TASK-1--*.md'))\n"
        "ticket.write_text(ticket.read_text().replace('status: review', 'status: done'))\n"
        "Path('review-marker').write_text('fail landing check')\n"
        "subprocess.run(['git', 'add', 'review-marker'], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-am', 'reviewed'], "
        "check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | stat.S_IXUSR)
    check_script = review_repo.tmp / "landing_check.py"
    check_script.write_text(
        "from pathlib import Path\nif Path('review-marker').exists():\n    raise SystemExit(7)\n"
    )
    config = review_repo.root / "chitty.toml"
    config.write_text(
        re.sub(
            r"^check = .*",
            f'check = "{sys.executable} {check_script}"',
            config.read_text(),
            flags=re.MULTILINE,
        )
    )
    review_repo.git("add", "chitty.toml")
    review_repo.git("commit", "--quiet", "-m", "configure marker check")
    main_head = review_repo.git("rev-parse", "main").strip()

    result = review_repo.run("run", "--mode", "review")

    assert "done → doing" in result.stdout
    assert review_repo.git("rev-parse", "main").strip() == main_head
    ticket_path = "chitty/tasks/TASK-1--review-me.md"
    branch_ticket = review_repo.git("show", f"task-1:{ticket_path}")
    assert "status: doing" in branch_ticket
    assert "Review failed (integration):" in branch_ticket
    assert "landing check exited with status 7; output in `.chitty/check.log`" in branch_ticket
    assert str(review_repo.worktree) in branch_ticket
    assert "Resolve the landing problem" not in branch_ticket
    assert "status: done" in review_repo.git("show", f"task-1~1:{ticket_path}")
    latest_paths = review_repo.git(
        "diff-tree", "--no-commit-id", "--name-only", "-r", "task-1"
    ).splitlines()
    assert latest_paths == [ticket_path]


def test_agent_and_setup_see_the_branch_merged_with_main(review_repo: ReviewMergeRepo):
    """Setup and the review agent run on the branch rebased onto current `main`, so reviewers judge
    what will land.
    """
    review_repo.branch_for_review()
    review_repo.move_main()
    main_head = review_repo.git("rev-parse", "main").strip()

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout.splitlines()[-1] == "TASK-1: review → done"
    assert (review_repo.logs / "setup").read_text() == "merged"
    assert (review_repo.logs / "agent").read_text() == "merged"
    assert (review_repo.logs / "review-starts").read_text() == "0\n"
    assert (review_repo.logs / "main.txt").read_text() == "from main\n"
    landed_head = review_repo.git("rev-parse", "main").strip()
    assert landed_head != main_head
    assert review_repo.git("rev-list", "--merges", "--count", "main").strip() == "0"
    assert not review_repo.worktree.exists()
    assert not review_repo.git("branch", "--list", "task-1").strip()


def test_conflict_moves_the_ticket_to_doing_without_starting_the_agent(
    review_repo: ReviewMergeRepo,
):
    """A rebase conflict with `main` sends the ticket back to `doing` naming the file, and leaves a
    clean worktree without starting the agent.
    """
    review_repo.branch_for_review(shared="from the branch\n")
    review_repo.move_main(shared="from main\n")
    branch_head = review_repo.git("rev-parse", "task-1").strip()

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout.splitlines()[-1] == "TASK-1: review → doing"
    assert not (review_repo.logs / "agent").exists()
    assert not (review_repo.logs / "setup").exists()
    assert not (review_repo.logs / "review-starts").exists()
    assert not rebase_in_progress(review_repo.worktree)
    assert review_repo.git("status", "--porcelain", cwd=review_repo.worktree) == ""
    assert review_repo.git("rev-parse", "task-1~1").strip() == branch_head
    notes = review_repo.ticket().section("Notes") or ""
    assert "Review failed (integration): rebasing onto `main` conflicts in `shared.txt`" in notes


def test_a_recorded_resolution_is_not_replayed_into_the_review(review_repo: ReviewMergeRepo):
    """A conflict Git's `rerere` would resolve silently is still treated as a conflict, so no
    unreviewed resolution lands.
    """
    # With `rerere.autoupdate`, Git stages a replayed resolution, leaving no
    # unmerged path, yet the merge still stops.
    review_repo.git("config", "rerere.enabled", "true")
    review_repo.git("config", "rerere.autoupdate", "true")
    review_repo.branch_for_review(shared="from the branch\n")
    review_repo.move_main(shared="from main\n")
    branch_head = review_repo.git("rev-parse", "task-1").strip()
    review_repo.git("switch", "--quiet", "task-1")
    subprocess.run(["git", "merge", "main"], cwd=review_repo.root, capture_output=True, check=False)
    (review_repo.root / "shared.txt").write_text("resolved\n")
    review_repo.git("add", "shared.txt")
    subprocess.run(
        ["git", "commit", "--quiet", "--no-edit"],
        cwd=review_repo.root,
        capture_output=True,
        check=True,
        env={**os.environ, "GIT_EDITOR": "true"},
    )
    review_repo.git("reset", "--quiet", "--hard", branch_head)
    review_repo.git("switch", "--quiet", "main")

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout.splitlines()[-1] == "TASK-1: review → doing"
    assert not (review_repo.logs / "agent").exists()
    assert not rebase_in_progress(review_repo.worktree)
    assert review_repo.git("status", "--porcelain", cwd=review_repo.worktree) == ""
    notes = review_repo.ticket().section("Notes") or ""
    assert "Review failed (integration):" in notes
    assert "`shared.txt`" in notes


def test_uncommitted_files_block_for_human_without_starting_the_agent(review_repo: ReviewMergeRepo):
    """Uncommitted files in the review worktree block the ticket for a human, naming them, since
    only a human knows whether to keep them.
    """
    review_repo.branch_for_review()
    review_repo.git("worktree", "add", "--quiet", str(review_repo.worktree), "task-1")
    (review_repo.worktree / "work.txt").write_text("changed\n")
    (review_repo.worktree / "stray.txt").write_text("untracked\n")

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout.splitlines()[-1] == "TASK-1: review → blocked"
    assert not (review_repo.logs / "agent").exists()
    ticket = review_repo.ticket()
    assert ticket.frontmatter.owner == "human"
    notes = ticket.section("Notes") or ""
    assert "Review blocked (work):" in notes
    assert "human" in notes
    assert "`stray.txt`" in notes
    assert "`work.txt`" in notes


def test_conflict_fails_a_ticket_with_criteria_without_verdict_lines(review_repo: ReviewMergeRepo):
    """An automatic integration failure needs no per-criterion verdict lines, since no criterion was
    judged.
    """
    review_repo.run("edit", "1", "--ac", "It works")
    review_repo.branch_for_review(shared="from the branch\n")
    review_repo.move_main(shared="from main\n")

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout.splitlines()[-1] == "TASK-1: review → doing"
    assert "Review failed (integration):" in (review_repo.ticket().section("Notes") or "")


def test_uncommitted_files_fail_a_ticket_with_criteria_without_verdict_lines(
    review_repo: ReviewMergeRepo,
):
    """Blocking for uncommitted files needs no per-criterion verdict lines either."""
    review_repo.run("edit", "1", "--ac", "It works")
    review_repo.branch_for_review()
    review_repo.git("worktree", "add", "--quiet", str(review_repo.worktree), "task-1")
    (review_repo.worktree / "stray.txt").write_text("untracked\n")

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout.splitlines()[-1] == "TASK-1: review → blocked"
    assert review_repo.ticket().frontmatter.owner == "human"
    assert "Review blocked (work):" in (review_repo.ticket().section("Notes") or "")


def test_check_that_dirties_review_worktree_blocks_before_agent(review_repo: ReviewMergeRepo):
    """A check that leaves files in the review worktree blocks the ticket for a human before the
    agent starts.
    """
    review_repo.branch_for_review()
    check_script = review_repo.tmp / "landing_check.py"
    check_script.write_text(
        check_script.read_text() + "Path('check-created.txt').write_text('left over')\n"
    )

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout.splitlines()[-1] == "TASK-1: review → blocked"
    assert review_repo.ticket().frontmatter.owner == "human"
    assert not (review_repo.logs / "agent").exists()
    assert "`check-created.txt`" in (review_repo.ticket().section("Notes") or "")


def test_dirty_branch_cannot_enter_review_until_committed(review_repo: ReviewMergeRepo):
    """Work with untracked or staged changes cannot enter review until committed, though `chitty
    check` still runs on it.
    """
    review_repo.git("switch", "--quiet", "-c", "task-1")
    review_repo.run("edit", "1", "-s", "doing")
    (review_repo.root / "untracked.txt").write_text("unfinished\n")
    review_repo.run("check")  # Work can be checked before the changes are committed.

    rejected = review_repo.run("edit", "1", "-s", "review", exit_code=1)
    assert "uncommitted changes" in rejected.output
    assert "untracked.txt" in rejected.output
    assert (
        Repo.open(review_repo.root)
        .find(Repo.open(review_repo.root).resolve("1"))
        .task.frontmatter.status
        == "doing"
    )

    review_repo.git("add", "untracked.txt")
    staged = review_repo.run("edit", "1", "-s", "review", exit_code=1)
    assert "untracked.txt" in staged.output
    review_repo.git("commit", "--quiet", "-m", "finish work\n\nTask: TASK-1")
    review_repo.run("edit", "1", "-s", "review")


def test_dirty_review_worktree_cannot_be_marked_done_but_can_be_blocked(
    review_repo: ReviewMergeRepo,
):
    """A dirty review worktree cannot be passed, but the reviewer can still block it for a human."""
    review_repo.branch_for_review()
    review_repo.git("worktree", "add", "--quiet", str(review_repo.worktree), "task-1")
    (review_repo.worktree / "untracked.txt").write_text("unfinished\n")
    os.chdir(review_repo.worktree)
    try:
        rejected = review_repo.run(
            "edit",
            "1",
            "-s",
            "done",
            "--note",
            "Reviewed: ready.",
            "--override-review-independence",
            exit_code=1,
        )
        assert "uncommitted changes" in rejected.output
        review_repo.run(
            "edit",
            "1",
            "-s",
            "blocked",
            "--owner",
            "human",
            "--note",
            "Review blocked (work): untracked.txt needs human resolution.",
        )
    finally:
        os.chdir(review_repo.root)
    assert review_repo.ticket().frontmatter.owner == "human"
    assert review_repo.ticket().frontmatter.status == "blocked"


def test_check_flags_a_review_worktree_that_became_dirty(review_repo: ReviewMergeRepo):
    """`chitty check` flags a review worktree that has uncommitted changes, naming the files."""
    review_repo.branch_for_review()
    review_repo.git("worktree", "add", "--quiet", str(review_repo.worktree), "task-1")
    (review_repo.worktree / "untracked.txt").write_text("unfinished\n")
    os.chdir(review_repo.worktree)
    try:
        result = review_repo.run("check", exit_code=1)
    finally:
        os.chdir(review_repo.root)
    assert "review worktree has uncommitted changes" in result.output
    assert "untracked.txt" in result.output


def test_a_manual_review_failure_still_requires_verdict_lines(
    review_repo: ReviewMergeRepo, monkeypatch
):
    """A reviewer's own failure note must still have per-criterion verdict lines."""
    review_repo.run("edit", "1", "--ac", "It works")
    review_repo.branch_for_review()
    review_repo.git("switch", "--quiet", "task-1")
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")

    result = review_repo.run(
        "edit",
        "1",
        "-s",
        "doing",
        "--note",
        "nope",
        "--override-review-independence",
        exit_code=1,
    )

    assert "Review verdicts: missing 1" in result.stderr
    assert "1: pass - <evidence>" in result.stderr


def test_an_unfinished_merge_fails_loudly_without_a_status_change(review_repo: ReviewMergeRepo):
    """An unfinished merge in the review worktree stops the runner loudly without changing the
    ticket, so no one's merge is lost.
    """
    review_repo.branch_for_review(shared="from the branch\n")
    review_repo.move_main(shared="from main\n")
    review_repo.git("worktree", "add", "--quiet", str(review_repo.worktree), "task-1")
    merge = subprocess.run(
        ["git", "merge", "main"], cwd=review_repo.worktree, capture_output=True, check=False
    )
    assert merge.returncode != 0

    result = review_repo.run("run", "--mode", "review", exit_code=1)

    assert "unfinished merge" in result.stderr
    assert review_repo.ticket().frontmatter.status == "review"
    assert not (review_repo.logs / "agent").exists()


def test_automatic_and_reviewer_failures_count_together(review_repo: ReviewMergeRepo):
    """Automatic integration failures and reviewer failures share one count, so a ticket cannot loop
    forever on conflicts.
    """
    review_repo.branch_for_review(shared="from the branch\n", failures=2)
    review_repo.move_main(shared="from main\n")

    result = review_repo.run("run", "--mode", "review")

    assert result.stdout == "TASK-1: review → blocked\n"
    frontmatter = review_repo.ticket().frontmatter
    assert (frontmatter.status, frontmatter.owner) == ("blocked", "human")
    assert "failed review 3 times" in (review_repo.ticket().section("Notes") or "")


def test_interrupting_the_rebase_aborts_it_and_exits_130(review_repo: ReviewMergeRepo):
    """Interrupting the pre-review rebase aborts it and exits 130, leaving the ticket in review and
    no rebase in progress.
    """
    review_repo.branch_for_review(shared="from the branch\n")
    review_repo.move_main(shared="from main\n")

    def interrupted(root: Path, onto: str) -> list[str]:
        subprocess.run(["git", "rebase", onto], cwd=root, capture_output=True, check=False)
        raise KeyboardInterrupt

    with mock.patch("chitty.git.rebase_onto", side_effect=interrupted):
        result = review_repo.run("run", "--mode", "review", exit_code=130)

    assert "interrupted during rebase" in result.stderr
    assert not rebase_in_progress(review_repo.worktree)
    assert review_repo.ticket().frontmatter.status == "review"
