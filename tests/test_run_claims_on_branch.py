import subprocess

from tests.conftest import ClaimsRepo


def test_new_branch_claims_before_agent(claims: ClaimsRepo):
    main = claims.git("rev-parse", "main").strip()
    claims.run("run", exit_code=1)
    assert claims.git("rev-parse", "main").strip() == main
    rel = claims.ticket(claims.root).relative_to(claims.root)
    assert "status: todo" in claims.git("show", f"main:{rel}")
    commits = claims.git("rev-list", "--reverse", "main..task-1").splitlines()
    assert "status: doing" in claims.git("show", f"{commits[0]}:{rel}")
    assert (claims.logs / "head").read_text().strip() == commits[0]
    assert "status: doing" in (claims.logs / "agent").read_text()
    assert '"status": "doing"' in (claims.logs / "show").read_text()


def test_existing_branch_keeps_note_and_claims_before_agent(claims: ClaimsRepo):
    worktree = claims.worktree()
    subprocess.run(
        ["chitty", "edit", "TASK-1", "--note", "Branch note."],
        cwd=worktree,
        check=True,
        capture_output=True,
        text=True,
    )
    previous = claims.git("rev-parse", "task-1").strip()
    main = claims.git("rev-parse", "main").strip()
    claims.run("run", exit_code=1)
    assert claims.git("rev-parse", "main").strip() == main
    claim = (claims.logs / "head").read_text().strip()
    assert claims.git("rev-parse", f"{claim}^").strip() == previous
    assert "status: doing" in (claims.logs / "agent").read_text()
    assert "Branch note." in (claims.logs / "agent").read_text()


def assert_failure_leaves_main_unchanged(claims: ClaimsRepo, phase: str):
    config = claims.root / "chitty.toml"
    config.write_text(config.read_text().replace(f'{phase} = "true"', f'{phase} = "false"'))
    claims.git("add", "chitty.toml")
    claims.git("commit", "--quiet", "-m", f"fail {phase}")
    main = claims.git("rev-parse", "main").strip()
    claims.run("run", exit_code=1 if phase == "check" else 0)
    assert claims.git("rev-parse", "main").strip() == main
    status = "todo" if phase == "check" else "error"
    assert f"status: {status}" in claims.ticket(claims.root / ".worktrees/task-1").read_text()
    assert not (claims.logs / "agent").exists()


def test_setup_failure_leaves_main_unchanged(claims: ClaimsRepo):
    assert_failure_leaves_main_unchanged(claims, "setup")


def test_check_failure_leaves_main_unchanged(claims: ClaimsRepo):
    assert_failure_leaves_main_unchanged(claims, "check")


def test_unfinished_rebase_does_not_claim(claims: ClaimsRepo):
    code = claims.root / "code.txt"
    code.write_text("original\n")
    claims.git("add", "code.txt")
    claims.git("commit", "--quiet", "-m", "code")
    worktree = claims.worktree()
    (worktree / "code.txt").write_text("branch\n")
    claims.git("add", "code.txt", cwd=worktree)
    claims.git("commit", "--quiet", "-m", "branch code", cwd=worktree)
    code.write_text("main\n")
    claims.git("add", "code.txt")
    claims.git("commit", "--quiet", "-m", "main code")
    rebase = subprocess.run(
        ["git", "rebase", "main"], cwd=worktree, capture_output=True, check=False
    )
    assert rebase.returncode != 0
    main = claims.git("rev-parse", "main").strip()
    branch = claims.git("rev-parse", "task-1").strip()
    claims.run("run", exit_code=1)
    assert claims.git("rev-parse", "main").strip() == main
    assert claims.git("rev-parse", "task-1").strip() == branch
    assert "status: todo" in claims.ticket(claims.root).read_text()
    assert "status: todo" in claims.ticket(worktree).read_text()


def test_dirty_worktree_ticket_is_rejected(claims: ClaimsRepo):
    worktree = claims.worktree()
    ticket = claims.ticket(worktree)
    ticket.write_text(ticket.read_text() + "\nUncommitted.\n")
    main = claims.git("rev-parse", "main").strip()
    branch = claims.git("rev-parse", "task-1").strip()
    result = claims.run("run", exit_code=1)
    assert str(ticket) in result.stderr
    assert claims.git("rev-parse", "main").strip() == main
    assert claims.git("rev-parse", "task-1").strip() == branch
    assert "Uncommitted." in ticket.read_text()
    assert not (claims.logs / "agent").exists()
