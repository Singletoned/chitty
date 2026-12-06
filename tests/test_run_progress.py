"""`chitty run` says when the check has passed and the agent has started."""

from tests.conftest import ReviewMergeRepo


def test_passing_check_announces_the_agent(review_repo: ReviewMergeRepo):
    """`chitty run` announces the check and then the agent, so a person can tell which stage a slow
    run is in.
    """
    review_repo.branch_for_review()

    result = review_repo.run("run", "--mode", "review")

    check = result.stderr.splitlines().index(
        "TASK-1 (Review me): running check in .worktrees/task-1..."
    )
    agent = result.stderr.splitlines().index("Check passed; review agent is working on TASK-1...")
    assert check < agent


def test_failing_check_does_not_announce_the_agent(review_repo: ReviewMergeRepo):
    """A failed check is followed by no agent announcement, so the output never claims an agent
    started when it did not.
    """
    review_repo.branch_for_review()
    (review_repo.logs / "fail_landing_check").write_text("fail")
    (review_repo.root / "main-late.txt").write_text("make the check fail\n")
    review_repo.git("add", "main-late.txt")
    review_repo.git("commit", "--quiet", "-m", "fail the check")

    result = review_repo.run("run", "--mode", "review")

    assert "TASK-1: review → error" in result.stdout
    assert "running check in" in result.stderr
    assert "agent is working" not in result.stderr


def test_review_log_path_is_relative(review_repo: ReviewMergeRepo):
    """The run prints its log path relative to the repository, so it is short and works from the
    main checkout.
    """
    review_repo.branch_for_review()
    result = review_repo.run("run", "--mode", "review")
    assert any(
        line.startswith("log: .git/chitty/run/TASK-1-") for line in result.stderr.splitlines()
    )
