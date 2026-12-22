from pathlib import Path

import pytest

from chitty import git as chitty_git
from chitty.errors import ChittyError
from tests.conftest import RunnerRepo
from tests.support import git


def test_target_lifecycle(runner: RunnerRepo) -> None:
    main = runner.git("rev-parse", "main").strip()
    result = runner.run("target", "feature/x")
    assert "created branch feature/x from main" in result.stderr
    assert runner.git("branch", "--show-current").strip() == "feature/x"
    assert runner.git("rev-parse", "HEAD").strip() == main
    (runner.root / "chitty.toml").write_text((runner.root / "chitty.toml").read_text() + "\n")
    assert runner.run("target").stdout.strip() == "feature/x"
    runner.run("target", "--clear", exit_code=1)
    runner.git("restore", "chitty.toml")
    (runner.root / "feature").write_text("feature")
    runner.git("add", "feature")
    runner.git("commit", "-m", "feature")
    feature = runner.git("rev-parse", "HEAD").strip()
    runner.run("target", "--clear")
    assert runner.git("branch", "--show-current").strip() == "main"
    runner.run("target", "feature/x")
    assert runner.git("rev-parse", "HEAD").strip() == feature


def test_target_ignores_global(runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(runner.tmp / "global-gitconfig"))
    runner.git("config", "--global", "chitty.target", "missing")
    assert runner.run("target").stdout.strip() == "none"
    runner.run("add", "-s", "todo", "Ticket", "-d", "Description")


def test_missing_target(runner: RunnerRepo) -> None:
    runner.run("target", "feature/x")
    runner.git("switch", "main")
    runner.git("branch", "-D", "feature/x")
    for args in (("add", "Ticket", "-d", "Description"), ("land",)):
        result = runner.run(*args, exit_code=1)
        assert "chitty target --clear" in result.output
    runner.run("target", "--clear")
    assert runner.json("add", "-s", "todo", "Ticket", "-d", "Description")["id"] == "TASK-1"


def test_target_rejects_invalid_and_dirty(runner: RunnerRepo) -> None:
    runner.git("switch", "-c", "previous")
    runner.git("switch", "main")
    for name in ("bad..name", "@{-1}"):
        runner.run("target", name, exit_code=1)
        assert runner.git("branch", "--show-current").strip() == "main"
        assert runner.run("target").stdout.strip() == "none"
    path = runner.root / "chitty.toml"
    path.write_text(path.read_text() + "\n")
    runner.run("target", "feature/x", exit_code=1)
    assert runner.git("branch", "--show-current").strip() == "main"
    assert runner.run("target").stdout.strip() == "none"


def diverged_target(runner: RunnerRepo) -> tuple[str, str]:
    runner.git("branch", "feature/x")
    assert runner.json("add", "-s", "todo", "Main only", "-d", "Description")["id"] == "TASK-1"
    (runner.root / "main-code").write_text("main")
    runner.git("add", "main-code")
    runner.git("commit", "-m", "main code")
    main_tip = runner.git("rev-parse", "main").strip()
    runner.run("target", "feature/x")
    assert runner.json("add", "-s", "todo", "Feature first", "-d", "Description")["id"] == "TASK-1"
    feature_ticket = runner.json("add", "Feature only", "-d", "Description", "-s", "todo")["id"]
    assert feature_ticket == "TASK-2"
    (runner.root / "feature-code").write_text("feature")
    runner.git("add", "feature-code")
    runner.git("commit", "-m", "feature code")
    return feature_ticket, main_tip


def test_diverged_target_ticket_and_worktree_bases(
    runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    feature_ticket, main_tip = diverged_target(runner)
    assert "Feature only" in runner.run("show", feature_ticket).stdout
    runner.run("edit", feature_ticket, "--note", "Feature note")
    assert "Feature note" in runner.run("show", feature_ticket).stdout
    assert runner.json("add", "-s", "todo", "Next", "-d", "Description")["id"] == "TASK-3"
    feature_tip = runner.git("rev-parse", "feature/x").strip()
    task_path = runner.run("worktree", "task", feature_ticket).stdout.strip()
    plan_path = runner.run("worktree", "plan", "test").stdout.strip()
    direct_hotfix = runner.run("worktree", "hotfix", "direct").stdout.strip()
    monkeypatch.chdir(plan_path)
    hotfix_path = runner.run("worktree", "hotfix", "test").stdout.strip()
    for path in (task_path, plan_path, direct_hotfix, hotfix_path):
        assert git(Path(path), "merge-base", feature_tip, "HEAD").strip() == feature_tip
        assert (Path(path) / "feature-code").exists()
        assert not (Path(path) / "main-code").exists()
    assert runner.git("rev-parse", "main").strip() == main_tip


def test_runner_rebases_and_lands_on_target(runner: RunnerRepo) -> None:
    _, main_tip = diverged_target(runner)
    ticket = runner.ticket()
    runner.write_fake("""
text = path.read_text().replace('status: doing', 'status: review')
Path('work.txt').write_text('work')
subprocess.run(['git', 'add', 'work.txt'], check=True)
""")
    runner.run("run", "--ticket", ticket)
    (runner.root / "feature-new").write_text("new base")
    runner.git("add", "feature-new")
    runner.git("commit", "-m", "advance target")
    base = runner.git("rev-parse", "feature/x").strip()
    runner.write_fake("""
assert Path('feature-new').read_text() == 'new base'
assert Path('feature-code').read_text() == 'feature'
assert not Path('main-code').exists()
text = path.read_text().replace('status: review', 'status: done')
""")
    runner.run("run", "--mode", "review")
    assert runner.git("merge-base", base, "feature/x").strip() == base
    assert (runner.root / "work.txt").read_text() == "work"
    assert runner.git("rev-parse", "main").strip() == main_tip


def test_cleanup_uses_target(runner: RunnerRepo) -> None:
    _, main_tip = diverged_target(runner)
    feature_tip = runner.git("rev-parse", "feature/x").strip()
    runner.git("branch", "task-999")
    result = runner.run("run", "--errors", exit_code=3)
    assert "removed merged branch task-999" in result.stderr
    assert not runner.git("branch", "--list", "task-999").strip()
    assert runner.git("rev-parse", "main").strip() == main_tip
    assert runner.git("merge-base", feature_tip, "feature/x").strip() == feature_tip


def test_clear_restores_main_landing(runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch) -> None:
    runner.run("target", "feature/x")
    runner.run("target", "--clear")
    feature = runner.git("rev-parse", "feature/x").strip()
    main = runner.git("rev-parse", "main").strip()
    path = Path(runner.run("worktree", "hotfix", "fix").stdout.strip())
    (path / "fixed").write_text("fixed")
    git(path, "add", "fixed")
    git(path, "commit", "-m", "fix")
    monkeypatch.chdir(path)
    runner.run("land")
    assert runner.git("rev-parse", "main").strip() != main
    assert runner.git("rev-parse", "feature/x").strip() == feature


def test_target_rejects_linked_worktree_and_conflicting_options(
    runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    runner.run("target", "feature/x", "--clear", exit_code=2)
    runner.run("target", "--clear")
    path = runner.run("worktree", "plan", "test").stdout.strip()
    monkeypatch.chdir(path)
    result = runner.run("target", "feature/x", exit_code=1)
    assert "main checkout" in result.output


def test_target_config_failure_is_reported(runner: RunnerRepo) -> None:
    with pytest.raises(ChittyError, match="cannot read local chitty.target"):
        chitty_git.local_target(runner.tmp)


def test_manual_landing_moves_target(runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch) -> None:
    runner.run("target", "feature/x")
    main = runner.git("rev-parse", "main").strip()
    base = runner.git("rev-parse", "feature/x").strip()
    path = Path(runner.run("worktree", "hotfix", "target-fix").stdout.strip())
    (path / "fixed").write_text("fixed")
    git(path, "add", "fixed")
    git(path, "commit", "-m", "fix")
    monkeypatch.chdir(path)
    runner.run("land")
    assert runner.git("rev-parse", "feature/x").strip() != base
    assert runner.git("rev-parse", "main").strip() == main


def test_manual_reviewed_ticket_lands_on_target(
    runner: RunnerRepo, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, main = diverged_target(runner)
    ticket = runner.ticket()
    base = runner.git("rev-parse", "feature/x").strip()
    runner.write_fake("""
text = path.read_text().replace('status: doing', 'status: review')
Path('work.txt').write_text('work')
subprocess.run(['git', 'add', 'work.txt'], check=True)
""")
    runner.run("run", "--ticket", ticket)
    path = runner.root / ".worktrees" / ticket.lower()
    monkeypatch.chdir(path)
    monkeypatch.setenv("CHITTY_ACTOR", "reviewer")
    runner.run("edit", ticket, "-s", "done", "--note", "Reviewed: passed.")
    runner.run("land")
    assert (runner.root / "work.txt").read_text() == "work"
    assert (runner.root / "feature-code").read_text() == "feature"
    assert not (runner.root / "main-code").exists()
    assert runner.git("rev-parse", "feature/x").strip() != base
    assert runner.git("rev-parse", "main").strip() == main
