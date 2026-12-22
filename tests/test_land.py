import re
import subprocess
import sys
import threading
from concurrent.futures import Future
from contextlib import contextmanager
from datetime import date
from pathlib import Path
from unittest.mock import patch

import pytest
import yaml
from hypothesis import given, settings
from hypothesis import strategies as st

import chitty.land as landing_module
from chitty import git, ids, locks, model
from chitty.errors import ChittyError
from chitty.land import land
from chitty.store import Repo
from tests import examples
from tests.conftest import LandingRepo, new_landing

DEADLOCK_TIMEOUT = 30


@given(
    numbers=st.lists(st.integers(1, 99999), min_size=1, max_size=20, unique=True),
    subjects=st.lists(st.sampled_from(["first", "second", "third"]), max_size=10),
)
def test_land_message(numbers, subjects):
    ticket_ids = [f"TASK-{number}" for number in numbers]
    ordered = sorted(ticket_ids)
    subject = "chitty: plan " + ", ".join(ordered[:5])
    if len(ordered) > 5:
        subject += f" and {len(ordered) - 5} more"
    distinct = list(dict.fromkeys(subjects))
    expected = subject + ("\n\n" + "\n".join(distinct) if distinct else "")
    assert landing_module.land_message(ticket_ids, subjects) == expected


@given(
    prefix=st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ", min_size=1, max_size=8),
    suffix=st.one_of(st.integers(min_value=1, max_value=99999), st.sampled_from(["ABC", "A1"])),
    others=st.sets(st.text(alphabet="ABCDEFGHIJKLMNOPQRSTUVWXYZ", min_size=1, max_size=8)),
    invalid=st.text().filter(lambda name: ids.ID_RE.fullmatch(name) is None),
)
def test_ticket_branch_id(prefix, suffix, others, invalid):
    task_id = ids.TaskId(prefix, suffix)
    name = str(task_id).lower()
    assert ids.ticket_branch_id(others | {prefix}, name) == task_id
    assert ids.ticket_branch_id(others - {prefix}, name) is None
    assert ids.ticket_branch_id(others | {prefix}, name.upper()) is None
    assert ids.ticket_branch_id(others | {prefix}, name[0].upper() + name[1:]) is None
    assert ids.ticket_branch_id(others | {prefix}, "plan/" + name) is None
    assert ids.ticket_branch_id(others | {prefix}, invalid) is None


def test_land_ticket_branch_other_prefix(tmp_path, monkeypatch):
    case = new_landing(tmp_path, monkeypatch, "CIRCUIT")
    monkeypatch.chdir(case.worktree)
    case.run("edit", "CIRCUIT-1", "-s", "to-plan", "--note", "Needs planning.")
    before = case.git("rev-parse", "main").strip()
    case.run("land")
    assert case.git("rev-parse", "main^").strip() == before
    ticket = next((case.root / "chitty/tasks").glob("CIRCUIT-1--*.md"))
    assert "Needs planning." in ticket.read_text()


def test_land_done_ticket_branch_other_prefix(tmp_path, monkeypatch):
    case = new_landing(tmp_path, monkeypatch, "CIRCUIT")
    case.finish_ticket()
    (case.worktree / "work.txt").write_text("work\n")
    case.git("add", "work.txt", cwd=case.worktree)
    case.git("commit", "--quiet", "-m", "work", cwd=case.worktree)
    monkeypatch.chdir(case.worktree)
    result = case.run("land")
    monkeypatch.chdir(case.root)
    assert "landed CIRCUIT-1" in result.output
    assert (case.root / "work.txt").read_text() == "work\n"
    assert not case.worktree.exists()
    assert not case.git("branch", "--list", "circuit-1").strip()


def test_land_ticket_branch(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch, subtests
):
    """`chitty land` on a ticket branch lands its ticket edit, renamed or not, as one
    commit on main, so a ticket sent back to planning reaches main without the runner.
    """
    for rename in (False, True):
        with subtests.test(rename=rename):
            case = new_landing(tmp_path_factory.mktemp("landing"), monkeypatch)
            monkeypatch.chdir(case.worktree)
            args = ["edit", "TASK-1", "-s", "to-plan", "--note", "Needs planning."]
            if rename:
                args += ["-t", "Renamed landing"]
            case.run(*args)
            before = case.git("rev-parse", "main").strip()
            case.run("land")
            assert case.git("rev-parse", "main^").strip() == before
            monkeypatch.chdir(case.root)
            case.run("edit", "TASK-1", "-s", "planning")
            ticket = next((case.root / "chitty/tasks").glob("TASK-1--*.md"))
            assert "Needs planning." in ticket.read_text()
            if rename:
                assert ticket.name == "TASK-1--renamed-landing.md"


@settings(max_examples=examples(8), deadline=None)
@given(dependencies=st.lists(st.tuples(st.booleans(), st.booleans()), min_size=1, max_size=4))
def test_land_ticket_branch_follow_ups(tmp_path_factory, monkeypatch, dependencies):
    case = new_landing(tmp_path_factory.mktemp("follow-ups"), monkeypatch)
    existing = case.root / "chitty/tasks/TASK-2--existing.md"
    existing.write_text(
        "---\ntitle: Existing\nstatus: todo\ncreated: 2026-01-01\n---\n\n## Description\n\nBody.\n"
    )
    case.git("add", "chitty/tasks")
    case.git("commit", "--quiet", "-m", "existing")
    case.git("rebase", "main", cwd=case.worktree)
    ticket = next((case.worktree / "chitty/tasks").glob("TASK-1--*.md"))
    ticket.write_text(ticket.read_text().replace("Description.", "Changed."))
    refused = []
    for index, (own, other) in enumerate(dependencies):
        path = case.worktree / f"chitty/tasks/TASK-ABC{index}--follow-{index}.md"
        refs = [ref for ref, include in (("TASK-1", own), ("TASK-2", other)) if include]
        path.write_text(
            f"---\ntitle: Follow {index}\nstatus: todo\ncreated: 2026-01-01\n"
            f"provisional: true\ndepends_on: {refs!r}\n---\n\n## Description\n\nBody.\n"
        )
        if not own:
            refused.append(str(path.relative_to(case.worktree)))
    case.git("add", "chitty/tasks", cwd=case.worktree)
    case.git("commit", "--quiet", "-m", "follow-ups", cwd=case.worktree)
    tip = case.git("rev-parse", "HEAD", cwd=case.worktree)
    before = case.git("rev-parse", "main")
    if refused:
        with pytest.raises(ChittyError) as exc:
            land(Repo.open(case.worktree))
        assert str(exc.value) == f"changes outside TASK-1: {', '.join(sorted(refused))}"
        assert case.git("rev-parse", "main") == before
        assert case.git("rev-parse", "HEAD", cwd=case.worktree) == tip
        assert not case.git("status", "--porcelain", cwd=case.worktree)
    else:
        land(Repo.open(case.worktree))
        for index, (own, other) in enumerate(dependencies):
            path = next((case.root / "chitty/tasks").glob(f"TASK-*--follow-{index}.md"))
            task_id, _ = ids.parse_filename(path.name)
            assert isinstance(task_id.number, int)
            assert model.parse(path.read_text()).frontmatter.depends_on == [
                ref for ref, include in (("TASK-1", own), ("TASK-2", other)) if include
            ]
        assert sorted(
            int(ids.parse_filename(p.name)[0].number)
            for p in (case.root / "chitty/tasks").glob("TASK-*--follow-*.md")
        ) == list(range(3, 3 + len(dependencies)))


def test_task_land_guards(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch, subtests
):
    """`chitty land` on a ticket branch refuses other tickets, other files, an invalid
    ticket or a dirty main, and leaves both branches untouched.
    """
    for reason in (
        "pass",
        "other-ticket",
        "non-ticket",
        "invalid",
        "main-dirty",
        "invalid-follow-up",
        "existing-follow-up",
    ):
        with subtests.test(reason=reason):
            case = new_landing(tmp_path_factory.mktemp("landing"), monkeypatch)
            if reason == "invalid-follow-up":
                config = case.root / "chitty.toml"
                config.write_text(
                    config.read_text().replace("autocommit = true", "autocommit = false")
                )
                case.git("add", "chitty.toml")
                case.git("commit", "--quiet", "-m", "disable autocommit")
                case.git("rebase", "main", cwd=case.worktree)
            if reason == "existing-follow-up":
                path = case.root / "chitty/tasks/TASK-2--existing.md"
                path.write_text(
                    "---\ntitle: Existing\nstatus: todo\ncreated: 2026-01-01\n"
                    "depends_on: [TASK-1]\n---\n\n## Description\n\nBody.\n"
                )
                case.git("add", "chitty/tasks")
                case.git("commit", "--quiet", "-m", "existing")
                case.git("rebase", "main", cwd=case.worktree)
            monkeypatch.chdir(case.worktree)
            case.run("edit", "TASK-1", "-s", "to-plan", "--note", "Needs planning.")
            ticket = next((case.worktree / "chitty/tasks").glob("TASK-1--*.md"))
            expected = ""
            if reason == "invalid-follow-up":
                path = case.worktree / "chitty/tasks/TASK-ABCDEF--follow.md"
                path.write_text(
                    "---\ntitle: Follow\nstatus: todo\ncreated: 2026-01-01\n"
                    "priority: nonexistent\nprovisional: true\ndepends_on: [TASK-1]\n"
                    "---\n\n## Description\n\nBody.\n"
                )
                expected = "ticket check failed:"
            elif reason == "existing-follow-up":
                path = case.worktree / "chitty/tasks/TASK-2--existing.md"
                path.write_text(path.read_text().replace("Body.", "Edited."))
                expected = "TASK-2--existing.md"
            elif reason == "other-ticket":
                path = case.worktree / "chitty/tasks/TASK-2--other.md"
                path.write_text(ticket.read_text())
                expected = "TASK-2--other.md"
            elif reason == "non-ticket":
                (case.worktree / "other.txt").write_text("other")
                expected = "to-plan"
            elif reason == "invalid":
                ticket.write_text(ticket.read_text().replace("title: Landing", "title: Wrong"))
                expected = "filename slug is stale"
            if reason == "main-dirty":
                config = case.root / "chitty.toml"
                config.write_text(config.read_text() + "\n# local change\n")
                expected = "working tree is dirty"
            elif reason != "pass":
                case.git("add", "--all", cwd=case.worktree)
                case.git("commit", "--quiet", "-m", "extra change", cwd=case.worktree)
            tip = case.git("rev-parse", "HEAD", cwd=case.worktree)
            before = case.git("rev-parse", "main")
            result = case.run("land", exit_code=0 if reason == "pass" else 1)
            if reason == "pass":
                assert case.git("rev-parse", "main") != before
            else:
                assert expected in result.output
                if reason == "invalid-follow-up":
                    assert "priority 'nonexistent' is not configured" in result.output
                assert case.git("rev-parse", "main") == before
                assert case.git("rev-parse", "HEAD", cwd=case.worktree) == tip
                assert not case.git("status", "--porcelain", cwd=case.worktree)


def test_land_plan_branch_removes_worktree(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch, subtests
):
    # A fixed sequence covers ordinary plans and resumable plan loops.
    for branch in ("plan/example", "plan/loop-task-1"):
        with subtests.test(branch=branch):
            case = new_landing(tmp_path_factory.mktemp("landing"), monkeypatch)
            case.git("branch", "-m", branch, cwd=case.worktree)
            ticket = next((case.worktree / "chitty/tasks").glob("TASK-1--*.md"))
            ticket.write_text(ticket.read_text().replace("Description.", "Plan change."))
            case.git("add", "chitty/tasks", cwd=case.worktree)
            case.git("commit", "--quiet", "-m", "plan change", cwd=case.worktree)
            monkeypatch.chdir(case.worktree)
            case.run("land")
            monkeypatch.chdir(case.root)
            assert "Plan change." in (case.root / ticket.relative_to(case.worktree)).read_text()
            retained = branch.startswith("plan/loop-")
            assert case.worktree.exists() == retained
            assert bool(case.git("branch", "--list", branch).strip()) == retained


def test_land_process_removes_own_directory(landing: LandingRepo):
    landing.git("branch", "-m", "plan/example", cwd=landing.worktree)
    ticket = next((landing.worktree / "chitty/tasks").glob("TASK-1--*.md"))
    ticket.write_text(ticket.read_text().replace("Description.", "Plan change."))
    landing.git("add", str(ticket), cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "plan change", cwd=landing.worktree)
    result = subprocess.run(
        [str(Path(sys.executable).parent / "chitty"), "land"],
        cwd=landing.worktree,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "landed" in result.stdout
    assert not landing.worktree.exists()


@pytest.mark.parametrize("branch", ["plan/example", "hotfix/example"])
def test_land_preserves_untracked_main_file(landing: LandingRepo, monkeypatch, branch):
    landing.git("branch", "-m", branch, cwd=landing.worktree)
    ticket = next((landing.worktree / "chitty/tasks").glob("TASK-1--*.md"))
    ticket.write_text(ticket.read_text().replace("Description.", "Plan change."))
    landing.git("add", str(ticket), cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "change", cwd=landing.worktree)
    untracked = landing.root / "personal.txt"
    untracked.write_text("keep me")
    before = landing.git("rev-parse", "main")
    monkeypatch.chdir(landing.worktree)
    landing.run("land")
    assert landing.git("rev-parse", "main") != before
    assert untracked.read_text() == "keep me"


def test_land_hotfix_branch(landing: LandingRepo, monkeypatch: pytest.MonkeyPatch):
    landing.git("branch", "-m", "hotfix/example", cwd=landing.worktree)
    (landing.worktree / "work.txt").write_text("work\n")
    landing.git("add", "work.txt", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "hotfix work", cwd=landing.worktree)
    monkeypatch.chdir(landing.worktree)
    result = landing.run("land")
    monkeypatch.chdir(landing.root)
    assert "landed hotfix/example" in result.output
    assert (landing.root / "work.txt").read_text() == "work\n"
    assert "Task:" not in landing.git("log", "-1", "--format=%B")
    assert not landing.worktree.exists()
    assert not landing.git("branch", "--list", "hotfix/example").strip()


def test_land_hotfix_branch_changes_config(landing: LandingRepo, monkeypatch: pytest.MonkeyPatch):
    landing.git("branch", "-m", "hotfix/example", cwd=landing.worktree)
    config = landing.worktree / "chitty.toml"
    change = '\n[plan_commands]\nstart = "true {session} {prompt}"\n'
    config.write_text(config.read_text() + change)
    landing.git("add", "chitty.toml", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "configure planning", cwd=landing.worktree)
    monkeypatch.chdir(landing.worktree)
    landing.run("land")
    monkeypatch.chdir(landing.root)
    assert change in (landing.root / "chitty.toml").read_text()


def test_land_hotfix_branch_refuses_invalid_config(
    landing: LandingRepo, monkeypatch: pytest.MonkeyPatch
):
    landing.git("branch", "-m", "hotfix/example", cwd=landing.worktree)
    config = landing.worktree / "chitty.toml"
    config.write_text(config.read_text() + "\n[invalid\n")
    landing.git("add", "chitty.toml", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "invalid config", cwd=landing.worktree)
    before = landing.git("rev-parse", "main")
    tip = landing.git("rev-parse", "HEAD", cwd=landing.worktree)
    content = config.read_text()
    monkeypatch.chdir(landing.worktree)
    result = landing.run("land", exit_code=1)
    assert "invalid TOML" in result.output
    assert landing.git("rev-parse", "main") == before
    assert landing.git("rev-parse", "hotfix/example") == tip
    assert landing.git("rev-parse", "HEAD", cwd=landing.worktree) == tip
    assert config.read_text() == content
    assert not landing.git("status", "--porcelain", cwd=landing.worktree)


def test_land_hotfix_branch_refuses(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch, subtests
):
    for reason, expected in (
        ("dirty", "uncommitted changes"),
        ("protected", "protected files"),
        ("check", "landing check exited"),
    ):
        with subtests.test(reason=reason):
            case = new_landing(tmp_path_factory.mktemp("landing"), monkeypatch)
            case.git("branch", "-m", "hotfix/example", cwd=case.worktree)
            config = case.root / "chitty.toml"
            if reason == "protected":
                config.write_text('protected_paths = ["work.txt"]\n' + config.read_text())
            if reason == "check":
                config.write_text(config.read_text().replace('check = "true"', 'check = "false"'))
            if reason != "dirty":
                case.git("add", "chitty.toml")
                case.git("commit", "--quiet", "-m", "configure")
                case.git("reset", "--hard", "main", cwd=case.worktree)
            (case.worktree / "work.txt").write_text("work\n")
            if reason != "dirty":
                case.git("add", "work.txt", cwd=case.worktree)
                case.git("commit", "--quiet", "-m", "work", cwd=case.worktree)
            before = case.git("rev-parse", "main")
            monkeypatch.chdir(case.worktree)
            result = case.run("land", exit_code=1)
            assert expected in result.output
            assert case.git("rev-parse", "main") == before
            assert case.worktree.exists()
            assert case.git("branch", "--list", "hotfix/example").strip()


def test_land_hotfix_without_commits(landing: LandingRepo, monkeypatch: pytest.MonkeyPatch):
    landing.git("branch", "-m", "hotfix/example", cwd=landing.worktree)
    before = landing.git("rev-parse", "main")
    monkeypatch.chdir(landing.worktree)
    result = landing.run("land", exit_code=1)
    assert "no commits ahead" in result.output
    assert landing.git("rev-parse", "main") == before
    assert landing.worktree.exists()
    assert landing.git("branch", "--list", "hotfix/example").strip()


def test_land_done_task_branch_with_code_change(
    landing: LandingRepo, monkeypatch: pytest.MonkeyPatch
):
    landing.finish_ticket()
    (landing.worktree / "work.txt").write_text("work\n")
    landing.git("add", "work.txt", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "work", cwd=landing.worktree)
    monkeypatch.chdir(landing.worktree)
    result = landing.run("land")
    monkeypatch.chdir(landing.root)
    assert "landed TASK-1" in result.output
    assert (landing.root / "work.txt").read_text() == "work\n"
    assert not landing.worktree.exists()
    assert "task-1" not in landing.git("branch", "--list")


def test_land_refreshes_main_setup(landing: LandingRepo, monkeypatch):
    script = landing.tmp / "setup.sh"
    script.write_text('if test -f work.txt; then cp work.txt "$PWD/../marker"; fi\n')
    config = landing.root / "chitty.toml"
    config.write_text(config.read_text().replace('setup = "true"', f'setup = "sh {script}"'))
    landing.git("add", "chitty.toml")
    landing.git("commit", "--quiet", "-m", "configure setup")
    landing.finish_ticket()
    (landing.worktree / "work.txt").write_text("landed\n")
    landing.git("add", "work.txt", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "work", cwd=landing.worktree)
    monkeypatch.chdir(landing.worktree)
    landing.run("land")
    assert (landing.root.parent / "marker").read_text() == "landed\n"


def test_land_main_setup_failure_keeps_landing(landing: LandingRepo, monkeypatch):
    script = landing.tmp / "setup.sh"
    script.write_text(f'test "$PWD" != "{landing.root}" || {{ echo setup-failed; exit 7; }}\n')
    config = landing.root / "chitty.toml"
    config.write_text(config.read_text().replace('setup = "true"', f'setup = "sh {script}"'))
    landing.git("add", "chitty.toml")
    landing.git("commit", "--quiet", "-m", "configure setup")
    landing.finish_ticket()
    (landing.worktree / "work.txt").write_text("landed\n")
    landing.git("add", "work.txt", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "work", cwd=landing.worktree)
    monkeypatch.chdir(landing.worktree)
    result = landing.run("land", exit_code=1)
    assert str(landing.root) in result.output
    assert str(landing.root / ".chitty/check.log") in result.output
    assert "setup-failed" in (landing.root / ".chitty/check.log").read_text()
    assert (landing.root / "work.txt").read_text() == "landed\n"
    assert "status: done" in next((landing.root / "chitty/tasks").glob("TASK-1--*.md")).read_text()
    assert not landing.worktree.exists()


def test_land_task_branch_with_code_change_refuses(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch, subtests
):
    for reason in ("review", "setup", "check"):
        with subtests.test(reason=reason):
            case = new_landing(tmp_path_factory.mktemp("landing"), monkeypatch)
            case.finish_ticket()
            if reason == "review":
                ticket = next((case.worktree / "chitty/tasks").glob("TASK-1--*.md"))
                ticket.write_text(ticket.read_text().replace("status: done", "status: review"))
                case.git("add", "chitty/tasks", cwd=case.worktree)
                case.git("commit", "--quiet", "-m", "review", cwd=case.worktree)
            else:
                config = case.root / "chitty.toml"
                config.write_text(config.read_text().replace(f'{reason} = "true"\n', ""))
                case.git("add", "chitty.toml")
                case.git("commit", "--quiet", "-m", "remove setting")
            (case.worktree / "work.txt").write_text("work\n")
            case.git("add", "work.txt", cwd=case.worktree)
            case.git("commit", "--quiet", "-m", "work", cwd=case.worktree)
            before = case.git("rev-parse", "main")
            monkeypatch.chdir(case.worktree)
            result = case.run("land", exit_code=1)
            assert reason in result.output
            assert case.git("rev-parse", "main") == before


def test_land_waits_for_main_checkout_lock(landing: LandingRepo):
    landing.git("branch", "-m", "plan/example", cwd=landing.worktree)
    ticket = next((landing.worktree / "chitty/tasks").glob("TASK-1--*.md"))
    ticket.write_text(ticket.read_text().replace("Description.", "Plan change."))
    landing.git("add", "chitty/tasks", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "plan change", cwd=landing.worktree)
    main_repo = Repo.open(landing.root)

    reached_lock = threading.Event()
    excluded = []
    result: Future[None] = Future()
    real_lock = locks.main_checkout_lock

    @contextmanager
    def observed_lock(root):
        if threading.current_thread() is thread:
            acquired = locks._MAIN_CHECKOUT_LOCK_GUARD.acquire(blocking=False)
            if acquired:
                locks._MAIN_CHECKOUT_LOCK_GUARD.release()
            excluded.append(not acquired)
            reached_lock.set()
        with real_lock(root):
            yield

    def write_main():
        try:
            main_repo.add(main_repo.context("tasks"), "Other write", "Body.", [], {}, date.today())
        except BaseException as exc:  # noqa: BLE001 - propagate thread failures to the test
            result.set_exception(exc)
        else:
            result.set_result(None)
        finally:
            reached_lock.set()

    thread = threading.Thread(target=write_main, daemon=True)
    real_rebase = git.rebase_onto

    def concurrent_rebase(root, base):
        thread.start()
        assert reached_lock.wait(DEADLOCK_TIMEOUT), "writer did not reach the main checkout lock"
        if not excluded:
            result.result()
            pytest.fail("writer finished without reaching the main checkout lock")
        assert excluded == [True], "landing did not exclude the writer"
        return real_rebase(root, base)

    with patch.object(locks, "main_checkout_lock", observed_lock):
        try:
            with patch.object(git, "rebase_onto", wraps=concurrent_rebase):
                land(Repo.open(landing.worktree))
        finally:
            if thread.ident is not None:
                thread.join(timeout=DEADLOCK_TIMEOUT)
        assert not thread.is_alive(), "writer did not finish after landing"
        result.result()
    assert "Plan change." in (landing.root / ticket.relative_to(landing.worktree)).read_text()
    assert list((landing.root / "chitty/tasks").glob("*--other-write.md"))


def _add_provisional(case, old, slug):
    path = case.worktree / f"chitty/tasks/{old}--{slug}.md"
    path.write_text(
        f"---\ntitle: {slug}\nstatus: todo\ncreated: 2026-01-01\n"
        "provisional: true\n---\n\n## Description\n\nBody.\n"
    )


def test_land_prints_renumbered_ids(landing, monkeypatch):
    landing.git("branch", "-m", "plan/example", cwd=landing.worktree)
    for old, slug in (("TASK-ABCDEF", "first"), ("TASK-ABCXYZ", "second")):
        _add_provisional(landing, old, slug)
    existing = next((landing.worktree / "chitty/tasks").glob("TASK-1--*.md"))
    existing.write_text(existing.read_text().replace("Description.", "Edited."))
    landing.git("add", "chitty/tasks", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "plan", cwd=landing.worktree)
    monkeypatch.chdir(landing.worktree)
    result = landing.run("land")
    lines = result.stdout.splitlines()
    expected = {
        f"renumbered {old} -> "
        + next((landing.root / "chitty/tasks").glob(f"*--{slug}.md")).name.split("--")[0]
        for old, slug in (("TASK-ABCDEF", "first"), ("TASK-ABCXYZ", "second"))
    }
    assert set(lines[:-1]) == expected
    assert len(lines) == 3
    assert lines[-1].startswith("landed ")


def test_land_prints_renumbered_ids_on_failure(tmp_path_factory, monkeypatch, capsys):
    for collision in (False, True):
        case = new_landing(tmp_path_factory.mktemp("output-failure"), monkeypatch)
        case.git("branch", "-m", "plan/example", cwd=case.worktree)
        _add_provisional(case, "TASK-ABCDEF", "new")
        case.git("add", "chitty/tasks", cwd=case.worktree)
        case.git("commit", "--quiet", "-m", "new", cwd=case.worktree)
        directory = case.root / ".git/chitty/plan"
        directory.mkdir(parents=True)
        (directory / "TASK-ABCDEF.yaml").write_text("id: TASK-ABCDEF\n")
        if collision:
            (directory / "TASK-2.yaml").write_text("id: TASK-2\n")
            with pytest.raises(ChittyError):
                land(Repo.open(case.worktree))
            assert capsys.readouterr().out == ""
        else:
            with (
                patch("chitty.land.rename_records", side_effect=OSError("write failed")),
                pytest.raises(OSError, match="write failed"),
            ):
                land(Repo.open(case.worktree))
            assert capsys.readouterr().out == "renumbered TASK-ABCDEF -> TASK-2\n"
            assert list((case.root / "chitty/tasks").glob("TASK-2--new.md"))


def test_land_hotfix_prints_renumbered_id(landing, monkeypatch):
    landing.git("branch", "-m", "hotfix/example", cwd=landing.worktree)
    _add_provisional(landing, "TASK-ABCDEF", "new")
    landing.git("add", "chitty/tasks", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "new", cwd=landing.worktree)
    monkeypatch.chdir(landing.worktree)
    result = landing.run("land")
    assert result.stdout.splitlines() == [
        "renumbered TASK-ABCDEF -> TASK-2",
        "landed hotfix/example",
    ]
    assert (landing.root / "chitty/tasks/TASK-2--new.md").exists()


def test_land_renames_planning_record(tmp_path_factory, monkeypatch):
    final_id = None
    for collision in (False, True):
        case = new_landing(tmp_path_factory.mktemp("record-landing"), monkeypatch)
        case.git("branch", "-m", "plan/example", cwd=case.worktree)
        ticket = case.worktree / "chitty/tasks/TASK-ABCDEF--new.md"
        ticket.write_text(
            "---\ntitle: New\nstatus: todo\ncreated: 2026-01-01\n"
            "provisional: true\n---\n\n## Description\n\nBody.\n"
        )
        case.git("add", "chitty/tasks", cwd=case.worktree)
        case.git("commit", "--quiet", "-m", "new ticket", cwd=case.worktree)
        directory = case.root / ".git/chitty/plan"
        directory.mkdir(parents=True)
        old = directory / "TASK-ABCDEF.yaml"
        old.write_text("id: TASK-ABCDEF\nextra: preserved\n")
        before_main = case.git("rev-parse", "main")
        before_tip = case.git("rev-parse", "HEAD", cwd=case.worktree)
        if collision:
            target = directory / f"{final_id}.yaml"
            target.write_text("id: existing\n")
            before = {p.name: p.read_bytes() for p in directory.iterdir()}
            with pytest.raises(ChittyError):
                land(Repo.open(case.worktree))
            assert case.git("rev-parse", "main") == before_main
            assert case.git("rev-parse", "HEAD", cwd=case.worktree) == before_tip
            assert {p.name: p.read_bytes() for p in directory.iterdir()} == before
        else:
            land(Repo.open(case.worktree))
            final_id = next((case.root / "chitty/tasks").glob("*--new.md")).name.split("--")[0]
            assert yaml.safe_load((directory / f"{final_id}.yaml").read_text()) == {
                "id": final_id,
                "extra": "preserved",
            }
            assert not old.exists()


def test_land_keeps_landed_branch_if_record_rename_fails(landing: LandingRepo):
    landing.git("branch", "-m", "plan/example", cwd=landing.worktree)
    ticket = next((landing.worktree / "chitty/tasks").glob("TASK-1--*.md"))
    ticket.write_text(ticket.read_text().replace("Description.", "Plan change."))
    landing.git("add", "chitty/tasks", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "plan change", cwd=landing.worktree)
    before = landing.git("rev-parse", "main")
    with (
        patch("chitty.land.rename_records", side_effect=OSError("write failed")),
        pytest.raises(OSError, match="write failed"),
    ):
        land(Repo.open(landing.worktree))
    assert landing.git("rev-parse", "main") != before
    assert landing.git("rev-parse", "main") == landing.git(
        "rev-parse", "HEAD", cwd=landing.worktree
    )


def test_land_edit(landing: LandingRepo, monkeypatch: pytest.MonkeyPatch):
    """`chitty land` on a `plan/` branch lands an edit to an existing ticket in any context."""
    path = landing.root / "chitty/other/OTHER-1--x.md"
    path.parent.mkdir()
    path.write_text("original\n")
    landing.git("add", "chitty/other")
    landing.git("commit", "--quiet", "-m", "existing ticket")
    landing.git("reset", "--hard", "main", cwd=landing.worktree)
    landing.git("branch", "-m", "plan/example", cwd=landing.worktree)
    (landing.worktree / path.relative_to(landing.root)).write_text("edited\n")
    landing.git("add", "chitty/other", cwd=landing.worktree)
    landing.git("commit", "--quiet", "-m", "edit ticket", cwd=landing.worktree)
    before = landing.git("rev-parse", "main").strip()
    monkeypatch.chdir(landing.worktree)
    landing.run("land")
    assert landing.git("rev-parse", "main^").strip() == before
    assert path.read_text() == "edited\n"


@settings(max_examples=examples(4), deadline=None)
@given(count=st.integers(1, 3), autocommit=st.booleans(), moved=st.booleans(), edited=st.booleans())
def test_land_tickets(
    tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
    count,
    autocommit,
    moved,
    edited,
):
    """Landing a `plan/` branch puts its tickets on main as one `chitty: plan` commit,
    renumbering provisional IDs and keeping main's own changes, so planning never loses work.
    """
    case = new_landing(tmp_path_factory.mktemp("landing"), monkeypatch)
    case.git("branch", "-m", "plan/example", cwd=case.worktree)
    config = case.worktree / "chitty.toml"
    # Configuration must not change on the branch.
    if not autocommit:
        config.write_text(config.read_text().replace("autocommit = true", "autocommit = false"))
        case.git("add", "chitty.toml", cwd=case.worktree)
        case.git("commit", "--quiet", "-m", "config", cwd=case.worktree)
        case.git("cherry-pick", "plan/example", cwd=case.root)
        case.git("reset", "--hard", "main", cwd=case.worktree)
    existing = next((case.worktree / "chitty/tasks").glob("TASK-1--*.md"))
    for index in range(count):
        if edited and index == count - 1:
            existing.write_text(existing.read_text().replace("Description.", "Edited body."))
            continue
        ticket_id = "TASK-ABCDEF" if index == 0 else f"TASK-{index + 2}"
        path = case.worktree / f"chitty/tasks/{ticket_id}--new-{index}.md"
        provisional = "provisional: true\n" if index == 0 else ""
        path.write_text(
            f"---\ntitle: New {index}\nstatus: todo\ncreated: 2026-01-01\n"
            f"{provisional}---\n\n## Description\n\nBody {index}.\n"
        )
    case.git("add", "chitty/tasks", cwd=case.worktree)
    case.git("commit", "--quiet", "-m", "tickets", cwd=case.worktree)
    if moved:
        path = case.root / "chitty/human/HUMAN-1--unrelated.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(
            "---\ntitle: Unrelated\nstatus: todo\ncreated: 2026-01-01\n---\n"
            "\n## Description\n\nUnrelated body.\n"
        )
        case.git("add", "chitty/human")
        case.git("commit", "--quiet", "-m", "main change")

    # Snapshot all tracked files, adding the independent main-only ticket when present.
    def snapshot(root):
        files = case.git("ls-files", "-z", cwd=root).split("\0")
        return {name: (root / name).read_bytes() for name in files if name}

    expected = snapshot(case.worktree)
    if moved:
        name = "chitty/human/HUMAN-1--unrelated.md"
        expected[name] = (case.root / name).read_bytes()
    before = case.git("rev-parse", "main").strip()
    land(Repo.open(case.worktree))
    actual = snapshot(case.root)

    # Renumbering changes the provisional filename and front matter, not its body.
    provisional = "chitty/tasks/TASK-ABCDEF--new-0.md"
    final = None
    if provisional in expected:
        final = next(name for name in actual if name.endswith("--new-0.md"))
        expected[final] = expected.pop(provisional)
    assert set(actual) == set(expected)
    for name, content in expected.items():
        if name.startswith(("chitty/tasks/", "chitty/human/")):
            task_id, _ = ids.parse_filename(name.rsplit("/", 1)[-1])
            assert isinstance(task_id.number, int)
            assert b"provisional: true" not in actual[name]
            body = actual[name].split(b"\n---\n", 1)[1]
            if name == final:
                body, removed = re.subn(
                    rb"\n## History\n\n- [^\n]+: renumbered from TASK-ABCDEF\n$",
                    b"",
                    body,
                )
                assert removed == 1
            assert body == content.split(b"\n---\n", 1)[1], name
        else:
            assert actual[name] == content, name
    assert case.git("rev-parse", "main^").strip() == before
    changed_ids = []
    for index in range(count):
        if edited and index == count - 1:
            changed_ids.append("TASK-1")
        else:
            ticket = next((case.root / "chitty/tasks").glob(f"*--new-{index}.md"))
            changed_ids.append(ticket.name.split("--")[0])
    changed_ids.sort()
    assert case.git("log", "-1", "--format=%s").strip() == "chitty: plan " + ", ".join(changed_ids)
    assert case.git("log", "-1", "--format=%b").strip() == "tickets"
    for index in range(count):
        if edited and index == count - 1:
            assert "Edited body." in (case.root / existing.relative_to(case.worktree)).read_text()
            continue
        ticket = next((case.root / "chitty/tasks").glob(f"*--new-{index}.md"))
        assert f"Body {index}." in ticket.read_text()
        assert "provisional: true" not in ticket.read_text()


def test_refusals(
    tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch, subtests
):
    """`chitty land` refuses a wrong branch, uncommitted changes, non-ticket files,
    no changes or a conflict, leaving main, the branch and Git state untouched.
    """
    for reason in ("branch", "dirty", "non-ticket", "non-ticket-root", "empty", "conflict"):
        with subtests.test(reason=reason):
            case = new_landing(tmp_path_factory.mktemp("landing"), monkeypatch)
            if reason != "branch":
                case.git("branch", "-m", "plan/example", cwd=case.worktree)
            ticket = next((case.worktree / "chitty/tasks").glob("TASK-1--*.md"))
            if reason in ("branch", "conflict"):
                ticket.write_text(ticket.read_text() + "branch change\n")
                case.git("add", "chitty/tasks", cwd=case.worktree)
                case.git("commit", "--quiet", "-m", "change", cwd=case.worktree)
            if reason == "dirty":
                ticket.write_text(ticket.read_text() + "dirty\n")
            if reason == "non-ticket":
                (case.worktree / "chitty/tasks/notes.txt").write_text("not a ticket")
                case.git("add", "chitty/tasks", cwd=case.worktree)
                case.git("commit", "--quiet", "-m", "notes", cwd=case.worktree)
            if reason == "non-ticket-root":
                (case.worktree / "README.md").write_text("not a ticket")
                case.git("add", "README.md", cwd=case.worktree)
                case.git("commit", "--quiet", "-m", "readme", cwd=case.worktree)
            if reason == "conflict":
                main_ticket = case.root / ticket.relative_to(case.worktree)
                main_ticket.write_text(main_ticket.read_text() + "main change\n")
                case.git("add", "chitty/tasks")
                case.git("commit", "--quiet", "-m", "main change")
            main_before = case.git("rev-parse", "main")
            branch_before = case.git("rev-parse", "HEAD", cwd=case.worktree)
            with pytest.raises(ChittyError) as exc:
                land(Repo.open(case.worktree))
            if reason in ("non-ticket", "non-ticket-root"):
                assert "plan/` branches land ticket files only" in str(exc.value)
                assert "chitty worktree hotfix" in str(exc.value)
            assert case.git("rev-parse", "main") == main_before
            assert case.git("rev-parse", "HEAD", cwd=case.worktree) == branch_before
            assert not git.rebase_in_progress(case.worktree)
