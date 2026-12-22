import io
import os
import shutil
import subprocess
import sys
from contextlib import redirect_stderr

import pytest

from chitty.errors import ChittyError
from chitty.git import add_task_trailers
from chitty.ids import TaskId
from chitty.run import LandingCheckFailed, _land, _land_pending
from chitty.store import NextAction, Repo
from tests.conftest import LandingRepo


def test_landing_squashes_bookkeeping_commits(landing: LandingRepo):
    """Landing folds `chitty:` bookkeeping commits into one `chitty: land` commit after
    the real work, so main's history shows the work, not every status edit.
    """
    base = landing.git("rev-parse", "main").strip()
    task = next((landing.worktree / "chitty/tasks").glob("TASK-1--*.md"))
    task.write_text(task.read_text().replace("Description.", "Updated description."))
    landing.git("add", str(task), cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "chitty: edit TASK-1", cwd=landing.worktree)
    work = landing.worktree / "src/work.py"
    work.parent.mkdir()
    work.write_text("work = True\n")
    landing.git("add", str(work), cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "work", cwd=landing.worktree)
    task.write_text(task.read_text().replace("status: todo", "status: done"))
    landing.git("add", str(task), cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "chitty: edit TASK-1", cwd=landing.worktree)
    tree = landing.git("rev-parse", "HEAD^{tree}", cwd=landing.worktree).strip()

    landing.land()

    assert landing.git("log", "--reverse", "--format=%s", f"{base}..main").splitlines() == [
        "work",
        "chitty: land TASK-1",
    ]
    assert landing.git("rev-parse", "main^{tree}").strip() == tree


def test_landing_adds_trailers_and_preserves_commit_data(landing: LandingRepo):
    """Landing adds one `Task:` trailer to each commit while keeping author, date and
    tree, so every commit on main traces to its ticket without rewriting the work.
    """
    landing.run("init")
    landing.git("add", "chitty.toml", "AGENTS.md", "CLAUDE.md")
    landing.git("commit", "--allow-empty", "--quiet", "-m", "setup")
    landing.git("merge", "--quiet", "main", cwd=landing.worktree)
    messages = (
        "first subject",
        "second subject\n\nSigned-off-by: A <a@example.com>",
        "third subject\n\nTask: TASK-1",
    )
    before = {}
    for index, message in enumerate(messages):
        path = landing.worktree / f"file-{index}"
        path.write_text(f"{index}\n")
        landing.git("add", path.name, cwd=landing.worktree)
        landing.git(
            "-c",
            "user.name=Author",
            "-c",
            "user.email=author@example.com",
            "commit",
            "--quiet",
            "-m",
            message,
            cwd=landing.worktree,
        )
        sha = landing.git("rev-parse", "HEAD", cwd=landing.worktree).strip()
        before[message.splitlines()[0]] = (
            landing.git(
                "show", "-s", "--format=%an%x00%ae%x00%ad", "--date=raw", sha, cwd=landing.worktree
            ).strip(),
            landing.git("rev-parse", f"{sha}^{{tree}}", cwd=landing.worktree).strip(),
        )
    landing.finish_ticket()
    result = landing.run("run")
    assert "landed TASK-1" in result.stdout
    for subject, (author, tree) in before.items():
        sha = landing.git("log", "--format=%H", "--grep", subject, "main").splitlines()[0]
        body = landing.git("show", "-s", "--format=%B", sha).rstrip().splitlines()
        last = body
        for index in range(len(body) - 1, -1, -1):
            if not body[index].strip():
                last = body[index + 1 :]
                break
        assert last.count("Task: TASK-1") == 1
        assert (
            landing.git("show", "-s", "--format=%an%x00%ae%x00%ad", "--date=raw", sha).strip()
            == author
        )
        assert landing.git("rev-parse", f"{sha}^{{tree}}").strip() == tree


@pytest.mark.parametrize(("signing", "signature"), [("true", "G"), ("false", "N"), (None, "N")])
def test_add_task_trailers_respects_git_signing(landing: LandingRepo, signing, signature):
    key = landing.tmp / "signing-key"
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], check=True)
    allowed = landing.tmp / "allowed-signers"
    allowed.write_text(f"test@example.com {key.with_suffix('.pub').read_text()}")
    for setting, value in (
        ("gpg.format", "ssh"),
        ("user.signingkey", str(key)),
        ("gpg.ssh.allowedSignersFile", str(allowed)),
    ):
        landing.git("config", setting, value, cwd=landing.worktree)
    for index in range(2):
        landing.git(
            "commit", "--allow-empty", "--quiet", "-m", f"work {index}", cwd=landing.worktree
        )
    if signing is not None:
        landing.git("config", "commit.gpgsign", signing, cwd=landing.worktree)

    assert add_task_trailers(landing.worktree, "main", landing.branch, TaskId.parse("TASK-1")) == 2
    assert landing.git("log", "--format=%G?", "main..HEAD", cwd=landing.worktree).splitlines() == [
        signature,
        signature,
    ]


def test_add_task_trailers_signing_failure_leaves_branch_unchanged(landing: LandingRepo):
    landing.git("commit", "--allow-empty", "--quiet", "-m", "work", cwd=landing.worktree)
    head = landing.git("rev-parse", "HEAD", cwd=landing.worktree)
    landing.git("config", "gpg.format", "ssh", cwd=landing.worktree)
    landing.git("config", "user.signingkey", str(landing.tmp / "missing"), cwd=landing.worktree)
    landing.git("config", "commit.gpgsign", "true", cwd=landing.worktree)

    with pytest.raises(ChittyError, match="git commit-tree.*failed"):
        add_task_trailers(landing.worktree, "main", landing.branch, TaskId.parse("TASK-1"))
    assert landing.git("rev-parse", "HEAD", cwd=landing.worktree) == head


def test_add_task_trailers_noop_and_merge_rejection(landing: LandingRepo):
    """`add_task_trailers` leaves a branch alone when every commit has its trailer, and
    refuses merge commits it cannot rewrite safely.
    """
    (landing.worktree / "tracked").write_text("work\n")
    landing.git("add", "tracked", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "work\n\nTask: TASK-1", cwd=landing.worktree)
    head = landing.git("rev-parse", "HEAD", cwd=landing.worktree)
    assert add_task_trailers(landing.worktree, "main", landing.branch, TaskId.parse("TASK-1")) == 0
    assert landing.git("rev-parse", "HEAD", cwd=landing.worktree) == head
    tree = landing.git("rev-parse", "HEAD^{tree}", cwd=landing.worktree).strip()
    base = landing.git("rev-parse", "main", cwd=landing.worktree).strip()
    merge = landing.git(
        "commit-tree", tree, "-p", head.strip(), "-p", base, "-m", "merge", cwd=landing.worktree
    ).strip()
    landing.git(
        "update-ref", f"refs/heads/{landing.branch}", merge, head.strip(), cwd=landing.worktree
    )
    with pytest.raises(ChittyError, match="merge commits"):
        add_task_trailers(landing.worktree, "main", landing.branch, TaskId.parse("TASK-1"))


def test_missing_ticket_branch_is_noop_even_when_main_is_dirty(landing: LandingRepo):
    """Landing a ticket whose branch is gone does nothing, even on a dirty main,
    so a finished cleanup never blocks the runner.
    """
    landing.finish_ticket()
    landing.git("worktree", "remove", str(landing.worktree))
    landing.git("branch", "-D", landing.branch)
    (landing.root / "untracked").write_text("local change")

    landing.land()

    assert (landing.root / "untracked").exists()


def test_landing_renumbers_provisional_ticket(landing: LandingRepo, capsys):
    """Landing renumbers a provisional ticket and its references, keeping
    `moved_from`, so tickets made on a branch get a real ID on main.
    """
    provisional = landing.worktree / "chitty/tasks/TASK-ABCDEF--new.md"
    provisional.write_text(
        "---\ntitle: New\nstatus: todo\ncreated: 2026-01-01\n"
        "provisional: true\n---\n\n## Description\n\nSee TASK-ABCDEF.\n"
    )
    landing.git("add", str(provisional), cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "add provisional", cwd=landing.worktree)
    landing.finish_ticket()
    landing.land()
    assert capsys.readouterr().out.splitlines().count("renumbered TASK-ABCDEF -> TASK-2") == 1
    ticket = landing.root / "chitty/tasks/TASK-2--new.md"
    assert "moved_from: TASK-ABCDEF" in ticket.read_text()
    assert "See TASK-2." in ticket.read_text()
    assert not list((landing.root / "chitty/tasks").glob("TASK-ABCDEF--*"))
    assert "chitty: renumber" in landing.git("log", "--format=%s", "main")


def test_ticket_fast_forwards_main_and_cleans_up(landing: LandingRepo):
    """Landing fast-forwards main with a single-parent commit and removes the ticket's
    worktree and branch.
    """
    landing.finish_ticket()
    landing.land()
    commit = landing.git("rev-list", "--parents", "-n", "1", "main").split()
    assert len(commit) == 2
    assert "status: done" in next((landing.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    assert not landing.worktree.exists()
    assert landing.git("branch", "--list", landing.branch) == ""


def test_landing_preserves_managed_block_refreshed_on_main(landing: LandingRepo):
    """Landing keeps a guide block refreshed on main, so a ticket branch made earlier
    never reverts it.
    """
    landing.git("worktree", "remove", str(landing.worktree))
    landing.git("branch", "-D", landing.branch)
    landing.run("init")
    landing.git("add", "AGENTS.md", "CLAUDE.md", "chitty.toml")
    landing.git("commit", "--allow-empty", "--quiet", "-m", "install managed guide")
    landing.git("branch", landing.branch)
    landing.git("worktree", "add", "--quiet", str(landing.worktree), landing.branch)
    agents = landing.root / "AGENTS.md"
    agents.write_text(
        agents.read_text().replace(
            "Tasks live in `chitty/`; use the `chitty` CLI or MCP, and do not hand-edit",
            "Tasks live in `tickets/`; use the `chitty` CLI or MCP, and do not hand-edit",
        )
    )
    landing.git("add", "AGENTS.md")
    landing.git("commit", "--quiet", "-m", "refresh managed guide")
    landing.finish_ticket()

    landing.land()

    assert "Tasks live in `tickets/`" in agents.read_text()
    assert not landing.worktree.exists()


def test_moved_main_is_merged_into_ticket_branch_before_landing(landing: LandingRepo):
    """Landing brings in commits main gained after the branch started, so they are
    not lost.
    """
    landing.finish_ticket()
    (landing.root / "main-change").write_text("main advanced\n")
    landing.git("add", "main-change")
    landing.git("commit", "--quiet", "-m", "move main")
    landing.land()
    assert (landing.root / "main-change").read_text() == "main advanced\n"
    assert not landing.worktree.exists()
    assert landing.git("branch", "--list", landing.branch) == ""


def test_merge_conflict_keeps_main_unchanged_and_worktree_present(landing: LandingRepo):
    """A conflict with main stops the landing with main unchanged and the worktree
    kept, so the conflict can be resolved.
    """
    landing.finish_ticket()
    shared = landing.worktree / "shared.txt"
    shared.write_text("ticket version\n")
    landing.git("add", "shared.txt", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "ticket shared change", cwd=landing.worktree)
    (landing.root / "shared.txt").write_text("main version\n")
    landing.git("add", "shared.txt")
    landing.git("commit", "--quiet", "-m", "main shared change")
    main_head = landing.git("rev-parse", "HEAD")
    with pytest.raises(ChittyError, match="conflicts"):
        landing.land()
    assert landing.git("rev-parse", "HEAD") == main_head
    assert landing.worktree.exists()


def test_pending_landing_skips_dirty_main_then_lands(landing: LandingRepo, capsys):
    landing.finish_ticket()
    dirty = landing.root / "chitty.toml"
    original = dirty.read_text()
    dirty.write_text(original + "\n# local change\n")
    head = landing.git("rev-parse", "main")

    assert _land_pending(landing.main_repo) is None
    assert (
        "not landed TASK-1 yet: the main checkout is dirty; a later run retries it"
        in capsys.readouterr().err
    )
    assert landing.git("rev-parse", "main") == head
    assert landing.worktree.exists()
    assert landing.git("branch", "--list", landing.branch).strip()

    dirty.write_text(original)
    assert _land_pending(landing.main_repo) is not None
    assert landing.git("rev-parse", "main") != head
    assert not landing.worktree.exists()


@pytest.mark.parametrize("change", ["modified", "staged"])
def test_dirty_main_checkout_refuses_without_changing_history(landing: LandingRepo, change):
    """Landing refuses a dirty main checkout, so uncommitted work is never swept into
    a landing commit.
    """
    landing.finish_ticket()
    if change == "modified":
        config = landing.root / "chitty.toml"
        config.write_text(config.read_text() + "\n# local change\n")
    else:
        (landing.root / "staged").write_text("local change")
        landing.git("add", "staged")
    main_head = landing.git("rev-parse", "HEAD")
    with pytest.raises(ChittyError, match="working tree is dirty"):
        landing.land()
    assert landing.git("rev-parse", "HEAD") == main_head
    assert landing.worktree.exists()


def test_landing_refuses_untracked_file_conflict(landing: LandingRepo):
    landing.finish_ticket()
    (landing.worktree / "conflict.txt").write_text("incoming")
    landing.git("add", "conflict.txt", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "add conflict", cwd=landing.worktree)
    untracked = landing.root / "conflict.txt"
    untracked.write_text("personal")
    head = landing.git("rev-parse", "main")
    with pytest.raises(ChittyError, match="(?s)would be overwritten.*conflict.txt"):
        landing.land()
    assert landing.git("rev-parse", "main") == head
    assert untracked.read_text() == "personal"


def test_wrong_main_branch_refuses_without_changing_history(landing: LandingRepo):
    """Landing refuses when the main checkout is on another branch, so it never moves
    the wrong branch.
    """
    landing.finish_ticket()
    landing.git("switch", "-c", "not-main")
    main_head = landing.git("rev-parse", "HEAD")
    with pytest.raises(ChittyError, match="must be on branch main"):
        landing.land()
    assert landing.git("rev-parse", "HEAD") == main_head
    assert landing.worktree.exists()


def test_dirty_worktree_refuses_without_changing_main(landing: LandingRepo):
    """Landing refuses a ticket worktree with uncommitted changes, so unfinished work
    is never landed or deleted.
    """
    landing.finish_ticket()
    (landing.worktree / "untracked").write_text("local change")
    main_head = landing.git("rev-parse", "HEAD")
    with pytest.raises(ChittyError, match="worktree has uncommitted changes"):
        landing.land()
    assert landing.git("rev-parse", "HEAD") == main_head
    assert landing.worktree.exists()


def test_ignored_main_file_does_not_prevent_landing(landing: LandingRepo):
    """Ignored files do not make main count as dirty, and they survive the landing."""
    landing.finish_ticket()
    (landing.root / ".gitignore").write_text(".worktrees/\nignored.txt\n")
    landing.git("add", ".gitignore")
    landing.git("commit", "--quiet", "-m", "ignore file")
    (landing.root / "ignored.txt").write_text("keep")
    landing.land()
    assert (landing.root / "ignored.txt").read_text() == "keep"
    assert not landing.worktree.exists()


def test_pending_tickets_land_in_order_one_per_run(landing: LandingRepo):
    """The runner lands one `done` ticket per pass, in ID order, so each landing is
    checked on its own.
    """
    landing.finish_ticket()
    landing.run("add", "-s", "todo", "Second", "-d", "Description.")
    second = landing.root / ".worktrees" / "task-2"
    landing.git("worktree", "add", "--quiet", "-b", "task-2", str(second))
    task = next((second / "chitty/tasks").glob("TASK-2--*.md"))
    task.write_text(task.read_text().replace("status: todo", "status: done"))
    landing.git("add", str(task), cwd=second)
    landing.git("commit", "--quiet", "-m", "finish second", cwd=second)

    first = _land_pending(landing.main_repo)
    assert first is not None

    assert str(first.action.id) == "TASK-1"
    assert not landing.worktree.exists()
    assert second.exists()
    later = _land_pending(Repo.open(landing.root))
    assert later is not None
    assert str(later.action.id) == "TASK-2"
    assert not second.exists()


def test_pending_landing_failure_stops_before_later_ticket(landing: LandingRepo):
    """A failed landing stops before later tickets and is retried once fixed,
    so tickets land in order.
    """
    landing.finish_ticket()
    landing.run("add", "-s", "todo", "Second", "-d", "Description.")
    second = landing.root / ".worktrees" / "task-2"
    landing.git("worktree", "add", "--quiet", "-b", "task-2", str(second))
    task = next((second / "chitty/tasks").glob("TASK-2--*.md"))
    task.write_text(task.read_text().replace("status: todo", "status: done"))
    landing.git("add", str(task), cwd=second)
    landing.git("commit", "--quiet", "-m", "finish second", cwd=second)
    git_dir = landing.git("-C", str(landing.worktree), "rev-parse", "--git-dir").strip()
    (landing.worktree / git_dir / "rebase-merge").mkdir(parents=True)

    with pytest.raises(ChittyError, match="unfinished"):
        _land_pending(landing.main_repo)

    assert second.exists()
    shutil.rmtree(landing.worktree / git_dir / "rebase-merge")
    landed = _land_pending(landing.main_repo)
    assert landed is not None
    assert str(landed.action.id) == "TASK-1"


def test_run_lands_pending_before_agent_and_next_run_selects_work(landing: LandingRepo):
    """`chitty run` lands a finished ticket before starting an agent, and the next
    run picks up new work.
    """
    landing.run("add", "-s", "todo", "Next", "-d", "Description.")
    landing.run("init")
    landing.git("add", "chitty.toml", "AGENTS.md", "CLAUDE.md")
    landing.git("commit", "--allow-empty", "--quiet", "-m", "setup")
    landing.git("merge", "--quiet", "main", cwd=landing.worktree)
    landing.finish_ticket()
    fake = landing.tmp / "bin" / "pi"
    fake.parent.mkdir()
    fake.write_text(
        "#!" + sys.executable + "\n"
        "import pathlib, subprocess\n"
        "task = pathlib.Path('chitty/tasks/TASK-2--next.md')\n"
        "task.write_text(task.read_text().replace('status: doing', 'status: blocked'))\n"
        "subprocess.run(['git', 'add', str(task)], check=True)\n"
        "subprocess.run(['git', 'commit', '--quiet', '-m', 'agent'], check=True)\n"
    )
    fake.chmod(fake.stat().st_mode | 0o100)
    previous = os.environ.get("PATH", "")
    os.environ["PATH"] = f"{fake.parent}:{previous}"
    try:
        first = landing.run("run")
        assert first.stdout == "landed TASK-1 (Landing)\nTASK-1: done → done\n"
        second = landing.run("run")
    finally:
        os.environ["PATH"] = previous
    assert second.stdout == "TASK-2: doing → blocked\n"


def test_pending_landing_failure_is_completed_by_a_later_run(landing: LandingRepo):
    """A landing blocked by uncommitted changes is finished by a later `chitty run`
    once the cause is fixed.
    """
    landing.finish_ticket()
    landing.run("init")
    landing.git("add", "chitty.toml", "AGENTS.md", "CLAUDE.md")
    landing.git("commit", "--allow-empty", "--quiet", "-m", "setup")
    landing.git("merge", "--quiet", "main", cwd=landing.worktree)
    (landing.worktree / "uncommitted").write_text("block landing")

    failed = landing.run("run", exit_code=1)
    assert "worktree has uncommitted changes" in failed.stderr
    assert landing.worktree.exists()

    (landing.worktree / "uncommitted").unlink()
    retried = landing.run("run")
    assert "landed TASK-1" in retried.stdout
    assert not landing.worktree.exists()


def test_cleanup_failure_after_main_advances_still_lands(landing: LandingRepo):
    """If cleanup fails after main moves, the landing still counts and the worktree is
    kept with a message, so landed work is never reported as failed.
    """
    landing.finish_ticket()
    action = NextAction("review", landing.main_repo.resolve(landing.ticket))
    stderr = io.StringIO()
    with redirect_stderr(stderr):
        landed = _land(landing.main_repo, landing.worktree, action, "true", "touch stray.txt")
    assert landed
    assert landing.git("rev-parse", "main") == landing.git("rev-parse", landing.branch)
    assert landing.worktree.exists()
    assert landing.git("branch", "--list", landing.branch).strip()
    assert "kept worktree" in stderr.getvalue()
    assert "after landing TASK-1:" in stderr.getvalue()


def test_failed_worktree_removal_is_retried_after_removal_cause_is_fixed(landing: LandingRepo):
    """A later `chitty run` removes a landed ticket's worktree and branch once the
    cause of the failed cleanup is gone.
    """
    landing.finish_ticket()
    action = NextAction("review", landing.main_repo.resolve(landing.ticket))
    assert _land(landing.main_repo, landing.worktree, action, "true", "touch stray.txt")
    (landing.worktree / "stray.txt").unlink()
    result = landing.run("run", exit_code=3)
    assert "removed merged branch task-1" in result.stderr
    assert not landing.worktree.exists()
    assert not landing.git("branch", "--list", landing.branch).strip()


def test_failed_landing_check_keeps_main_unchanged(landing: LandingRepo):
    """A failing landing check leaves main and the worktree untouched, so broken work
    never lands.
    """
    landing.finish_ticket()
    main_head = landing.git("rev-parse", "HEAD")
    action = NextAction("review", landing.main_repo.resolve(landing.ticket))
    with pytest.raises(LandingCheckFailed, match="landing check exited"):
        _land(landing.main_repo, landing.worktree, action, "true", "false")
    assert landing.git("rev-parse", "HEAD") == main_head
    assert landing.worktree.exists()
