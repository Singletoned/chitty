"""Prepare a Chitty ticket worktree and run its configured agent."""

import json
import os
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import traceback
from collections.abc import Callable, Generator, Sequence
from collections.abc import Set as AbstractSet
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path, PurePosixPath
from types import FrameType
from typing import Any, BinaryIO, Literal, Self, cast
from uuid import uuid4

import yaml

from chitty import __version__, git, locks, planning, recall
from chitty.actor import actor, run_actor
from chitty.commands import (
    RUN_LOG,
    CommandTimedOut,
    add_git_exclude,
    code_block,
    command_environment,
    managed_process,
    run_git,
    run_logged,
    terminate_process_tree,
)
from chitty.config import (
    BACKLOG_DIR,
    CHITTY_VERSION,
    CONFIG_NAME,
    PYPROJECT_NAME,
    config_source,
    git_common_dir,
    landing_command,
    usage_path,
    version_key,
)
from chitty.errors import NO_NEXT_TICKET_EXIT, ChittyError, ManagedGuideError, NoNextTicket
from chitty.git import has_work_beyond_tickets
from chitty.ids import ID_RE, IdError, TaskId, ticket_branch_id
from chitty.land import is_ticket_path, land
from chitty.model import Task, parse
from chitty.planning import run_plan
from chitty.store import (
    AGENTS_FILE,
    Edit,
    NextAction,
    Repo,
    StoredTask,
    guide,
    managed_block,
    next_action,
    ticket_action,
)

ERROR_RETRY = (
    "Retry: fix the cause, then `chitty run --errors` starts a repair agent, "
    "which returns it to `review` or sets it to `blocked` with the reason."
)
# Each lost race removes a candidate, so a few attempts are plenty.
RUN_LOG_RETENTION = timedelta(days=30)
PLAN_BRANCH_RETENTION = timedelta(hours=24)
REPORT_LOG_TAIL_LINES = 40
RUN_LOCK_ATTEMPTS = 10
MAIN_CHECK_TAIL_LINES = 30
LANDING_LOG_TAIL_LINES = 40
LANDING_ATTEMPTS = 3
QUICK_LANDING_ATTEMPTS = 10
RUN_LOOP_PAUSE_SECONDS = 60
# An agent that leaves its ticket unchanged is continued this many times at most.
MAX_CONTINUATIONS = 1
AGENT_OUTPUT_TAIL_LINES = 40
AGENT_POLL_SECONDS = 5
CONTINUE_ARGUMENT = "-c"  # Each agent CLI's flag for resuming its latest session.


def inhibitor_command(found: Callable[[str], bool], pid: int) -> list[str] | None:
    """Choose an available inhibitor that follows the runner process."""
    if found("caffeinate"):
        return ["caffeinate", "-i", "-w", str(pid)]
    if found("systemd-inhibit"):
        return [
            "systemd-inhibit",
            "--what=idle:sleep",
            "--who=chitty",
            "--why=chitty run",
            "tail",
            f"--pid={pid}",
            "-f",
            "/dev/null",
        ]
    return None


@contextmanager
def keep_awake() -> Generator[None]:
    command = inhibitor_command(lambda name: shutil.which(name) is not None, os.getpid())
    if command is None:
        yield
        return
    process = subprocess.Popen(command)
    try:
        yield
    finally:
        process.terminate()
        process.wait()


class MainSetupFailed(ChittyError):
    """The code landed, but refreshing the main checkout failed."""


class LandingCheckFailed(ChittyError):
    """The landing check ran and exited unsuccessfully."""


def _rebase_work_worktree(
    worktree: Path, task_id: TaskId, main_branch: str, *, stop_on_conflict: bool
) -> bool:
    ref = f"refs/chitty/stash/{task_id}"
    saved = git.save_work(worktree, ref, f"chitty {task_id} before rebase")
    try:
        unresolved = git.rebase_onto(worktree, main_branch)
        while unresolved:
            both_modified = git.both_modified_conflicts(worktree)
            if not all(
                PurePosixPath(path).parent == PurePosixPath("chitty/tasks")
                and PurePosixPath(path).name.startswith(f"{task_id}--")
                and path in both_modified
                for path in unresolved
            ):
                break
            git.resolve_with_theirs(worktree, unresolved)
            unresolved = git.continue_rebase(worktree)
    except ChittyError:
        if saved:
            git.restore_work(worktree, ref)
        raise
    if unresolved:
        if stop_on_conflict:
            return True
        git.abort_rebase(worktree)
        if saved:
            git.restore_work(worktree, ref)
        return False
    if saved:
        git.restore_work(worktree, ref)
    return False


def _has_work(paths: Sequence[PurePosixPath]) -> bool:
    return any(len(path.parts) < 2 or path.parts[0] != BACKLOG_DIR for path in paths)


def _branch_has_work(worktree: Path, main_branch: str) -> bool:
    return _has_work(git.changed_paths(worktree, main_branch, "HEAD"))


def _only_ticket_paths(paths: Sequence[str]) -> bool:
    """Whether paths are all beneath valid context directories."""
    return all(is_ticket_path(PurePosixPath(path)) for path in paths)


def _return_to_planning(
    main_repo: Repo, worktree: Path, task_id: TaskId, *, recalled: bool = False
) -> None:
    if dirty := git.uncommitted_paths(worktree):
        raise ChittyError(f"uncommitted changes: {', '.join(dirty)}")
    main = main_repo.main_branch()
    commits = run_git(worktree, "rev-list", "--reverse", f"{main}..HEAD").splitlines()
    code = [
        commit
        for commit in commits
        if not _only_ticket_paths(
            [
                path
                for path in run_git(
                    worktree, "diff-tree", "--no-commit-id", "--name-only", "-r", "-z", commit
                ).split("\0")
                if path
            ]
        )
    ]
    repo = Repo(worktree, main_repo.config)
    if not code and not recalled:
        with locks.landing_lock(main_repo.root):
            land(repo)
        return
    note = (
        "Branch removed on return to planning. Earlier work, oldest first "
        "(git cherry-pick if useful):\n" + "\n".join(code)
    )
    if code and note not in (repo.find(task_id).task.section("Notes") or ""):
        if recalled:
            stored = repo.find(task_id)
            task = stored.task.with_stamped_note([note], datetime.now(UTC), actor())
            _commit_recall_task(repo, stored, task)
        else:
            repo.edit(
                task_id,
                Edit(note=note, skip_verdicts=True, skip_current_version=True),
            )
    path = repo.find(task_id).path.relative_to(worktree)
    with locks.landing_lock(main_repo.root), locks.main_checkout_lock(main_repo.root):
        content = git.file_at(worktree, "HEAD", path)
        current = git.file_at(main_repo.root, main, path)
        if git.dirty_paths(main_repo.root, path) or current not in (
            content,
            git.file_at_merge_base(worktree, main, "HEAD", path),
        ):
            raise ChittyError(f"ticket changed on main: {path}")
        if content is None:
            raise ChittyError(f"ticket missing on branch: {path}")
        if current != content:
            (main_repo.root / path).write_text(content)
            git.commit(
                main_repo.root, [main_repo.root / path], f"chitty: return {task_id} to planning"
            )
    git.remove_worktree(main_repo.root, worktree)
    git.force_delete_branch(main_repo.root, str(task_id).lower())


def _commit_recall_task(repo: Repo, stored: StoredTask, task: Task) -> None:
    with repo._all_or_nothing():  # pyright: ignore[reportPrivateUsage]
        change = repo._save(stored, task, allow_stale=True)  # pyright: ignore[reportPrivateUsage]
        repo._commit(change, "edit")  # pyright: ignore[reportPrivateUsage]
        if change.paths and not repo.config.autocommit:
            git.commit(repo.root, change.paths, f"chitty: recall {stored.id}")


def _plan_recall_worktree(root: Path, directory: Path, task_id: TaskId) -> Path | None:
    for suffix in ("yaml", "session"):
        path = directory / f"{task_id}.{suffix}"
        if path.exists():
            try:
                data: Any = yaml.safe_load(path.read_text())
            except yaml.YAMLError as error:
                raise ChittyError(f"invalid planning record {path}: {error}") from error
            if not isinstance(data, dict):
                raise ChittyError(f"invalid planning record: {path}")
            cwd = cast(dict[str, Any], data).get("cwd")
            if not isinstance(cwd, str):
                raise ChittyError(f"invalid planning record: {path}")
            worktree = Path(cwd)
            if worktree.is_dir():
                return worktree
    return git.worktree_for_branch(root, f"plan/loop-{str(task_id).lower()}")


def _apply_recall_edit(
    repo: Repo, task_id: TaskId, mark: str, plan_tree: Path | None, mark_key: str
) -> None:
    heading, text = mark.rstrip("\n").split("\n\n", 1)
    timestamp, name = heading.removeprefix("### ").split(" ", 1)
    when = datetime.fromisoformat(timestamp)
    stored = repo._working_task(task_id)  # pyright: ignore[reportPrivateUsage]
    if stored is None:
        raise ChittyError(f"{task_id} has no copy in {repo.root}")
    task = stored.task
    event = f"- {timestamp} {name}: applied recall {mark_key}"
    if event not in (task.section("History") or "").splitlines():
        task = task.with_stamped_note([text], when, name)
        if plan_tree is not None:
            task = task.with_note(f"Planning worktree kept: `{plan_tree}`")
        old_status = task.frontmatter.status
        task = task.with_field("status", "planning").with_owner(name)
        task = task.with_history(when, name, old_status, "planning")
        task = task.with_history_event(when, name, f"applied recall {mark_key}")
        _commit_recall_task(repo, stored, task)


def _apply_one_recall(repo: Repo, task_id: TaskId, mark: str) -> None:
    stored = repo._working_task(task_id)  # pyright: ignore[reportPrivateUsage]
    if stored is None:
        raise ChittyError(f"{task_id} has no copy on main")
    if stored.task.frontmatter.status == "done":
        recall.mark_path(repo.root, str(task_id)).unlink()
        raise ChittyError(
            f"{task_id} has landed; recalled by {mark.strip()}; "
            "revert the landed commit or add a replacement ticket"
        )
    directory = planning.plan_directory(repo.root)
    # Distinguish separate identical recalls while recognizing this mark after a crash.
    mark_stat = recall.mark_path(repo.root, str(task_id)).stat()
    mark_key = f"{mark_stat.st_ino:x}-{mark_stat.st_mtime_ns:x}"
    plan_tree = _plan_recall_worktree(repo.root, directory, task_id)
    branch = str(task_id).lower()
    if git.has_local_branch(repo.root, branch):
        worktree = git.worktree_for_branch(repo.root, branch)
        if worktree is not None:
            if git.rebase_in_progress(worktree):
                raise ChittyError(f"{task_id}: unfinished rebase in {worktree}")
            if dirty := git.uncommitted_paths(worktree):
                raise ChittyError(
                    f"{task_id}: uncommitted changes in {worktree}: {', '.join(dirty)}"
                )
        else:
            worktree = repo.root / ".worktrees" / branch
            worktree_git(repo.root, "add", str(worktree), branch)
        branch_repo = Repo(worktree, repo.config)
        _apply_recall_edit(branch_repo, task_id, mark, plan_tree, mark_key)
        _return_to_planning(repo, worktree, task_id, recalled=True)
    else:
        _apply_recall_edit(repo, task_id, mark, plan_tree, mark_key)
    for suffix in ("yaml", "session"):
        (directory / f"{task_id}.{suffix}").unlink(missing_ok=True)
    recall.mark_path(repo.root, str(task_id)).unlink()


def apply_recalls(repo: Repo, task_id: TaskId | None = None) -> None:
    """Apply available recall marks, skipping tickets held by another session."""
    directory = recall.mark_path(repo.root, "placeholder").parent
    names = (
        [str(task_id)]
        if task_id is not None
        else (
            sorted(path.name for path in directory.iterdir() if not path.name.startswith("."))
            if directory.exists()
            else []
        )
    )
    failures: list[str] = []
    for name in names:
        try:
            with locks.run_lock(repo.root, name, actor=actor(), mode="work"):
                if (mark := recall.read_mark(repo.root, name)) is not None:
                    _apply_one_recall(repo, TaskId.parse(name), mark)
        except locks.TicketLocked:
            continue
        except ChittyError as error:
            failures.append(f"{name}: {error}")
    if failures:
        raise ChittyError("\n".join(failures))


def agent_exit(
    returncode: int, timed_out: bool
) -> Literal["interrupted", "timed out", "failed", "ok"]:
    if timed_out:
        return "timed out"
    if returncode == -signal.SIGINT:
        return "interrupted"
    if returncode:
        return "failed"
    return "ok"


def status_outcome(old_status: str, new_status: str) -> Literal["unchanged", "land", "changed"]:
    if old_status == new_status:
        return "unchanged"
    if new_status == "done":
        return "land"
    return "changed"


def loop_step(returncode: int, forever: bool) -> tuple[bool, int]:
    if returncode == 0:
        return True, 0
    if returncode == NO_NEXT_TICKET_EXIT:
        return forever, 0
    return False, returncode if returncode > 0 else 128 - returncode


class RunInterrupted(Exception):
    """The user interrupted a `chitty run` phase; the command must stop a shell loop."""

    def __init__(self, phase: str) -> None:
        self.phase = phase


class TicketRecalled(Exception):
    """A ticket agent stopped after a recall was requested."""

    def __init__(self, worktree: Path) -> None:
        self.worktree = worktree


class AgentSessionFailed(ChittyError):
    """An agent session exited unsuccessfully."""


class AgentStalled(ChittyError):
    """A work agent left its ticket unchanged after continuing."""


class AgentStartFailed(ChittyError):
    """An agent failed without committing work."""


@dataclass(frozen=True)
class RunResult:
    action: NextAction
    old_status: str
    new_status: str


def run_with_plan_fallback(
    repo: Repo, modes: tuple[Literal["work", "review"], ...]
) -> RunResult | None:
    """Run work or review first, planning only when selection is idle."""
    try:
        return run(repo, None, modes=modes)
    except NoNextTicket:
        run_plan(repo)
        return None


def run(
    repo: Repo,
    ticket: str | None,
    arguments: tuple[str, ...] = (),
    agent: str | None = None,
    modes: tuple[Literal["work", "review", "errors"], ...] = (),
    owner: str | None = None,
    labels: tuple[str, ...] = (),
) -> RunResult:
    """Prepare the selected ticket and run Pi with inherited streams."""
    # Set identity before validating arguments or selecting a ticket so this
    # command also works when launched from an ordinary human shell.
    os.environ.pop("CHITTY_ACTOR", None)
    os.environ["CHITTY_ACTOR"] = run_actor(str(uuid4()))
    main_repo = repo
    context: dict[str, Any] = {
        "actor": actor(),
        "phase": "startup",
        "ticket": None,
        "mode": None,
        "worktree": None,
    }
    try:
        if modes and ticket is not None:
            # A named ticket already decides its mode, so a mode could only disagree.
            raise ChittyError("--mode cannot be used with --ticket")
        if ticket is not None and owner is not None:
            raise ChittyError("--owner cannot be used with --ticket")
        if owner in ("", "human"):
            raise ChittyError("--owner must name an agent, not human or empty")
    except ChittyError as error:
        report_error(main_repo, str(error), context)
        raise
    try:
        main_root = git.main_checkout(repo.root)
        main_repo = Repo.open(main_root)
        _refuse_stale_linked_worktree(repo, main_repo)
        context["phase"] = "preflight"
        _preflight(main_repo, agent)
        main_repo.refresh_setup()
        if owner is not None and owner not in main_repo.config.agent_commands:
            raise ChittyError(f"--owner {owner!r} must name an agent_commands entry")
        project = main_repo.config.project
        if project is None:
            raise ChittyError("`chitty run` requires a project name after setup refresh")
        context["project"] = project

        context["phase"] = "recall"
        apply_recalls(main_repo)
        main_repo = Repo(main_repo.root, main_repo.config)
        with locks.landing_lock(main_repo.root):
            _remove_merged_branches(main_repo)

        _prune_run_logs(main_repo.root)
        if ticket is None:
            if main_repo.config.error_source is not None:
                context["phase"] = "triage"
                _triage(main_repo, agent)
            if "errors" in modes:
                _reopen_failed_landings(main_repo)
                # Branch edits invalidate the source snapshots held by this Repo.
                main_repo = Repo(main_repo.root, main_repo.config)
            landed = _land_pending(main_repo)
            if landed is not None:
                return landed

        with ExitStack() as held:
            context["phase"] = "selection"
            action = _lock_ticket(held, main_repo, ticket, modes, owner, labels)
            held.enter_context(keep_awake())
            context.update(ticket=str(action.id), mode=action.mode, phase="ticket")
            task = main_repo.find(action.id).task.frontmatter
            if (
                agent is None
                and action.mode == "work"
                and task.owner in main_repo.config.agent_commands
            ):
                agent = task.owner
            try:
                return _run_ticket(main_repo, project, action, arguments, agent, context)
            except TicketRecalled as recalled:
                if git.rebase_in_progress(recalled.worktree):
                    git.abort_rebase(recalled.worktree)
                held.close()
                context["phase"] = "recall"
                apply_recalls(main_repo, action.id)
                if recall.read_mark(main_repo.root, str(action.id)) is None:
                    print(f"{action.id} was recalled", file=sys.stderr)
                    return RunResult(action, task.status, "planning")
                print(f"{action.id} recall mark left for the next run's start", file=sys.stderr)
                return RunResult(action, task.status, task.status)
    except RunInterrupted as interrupted:
        report_error(
            main_repo,
            f"interrupted during {interrupted.phase}",
            {**context, "phase": interrupted.phase},
        )
        raise
    except ChittyError as error:
        if not isinstance(error, NoNextTicket):
            report_error(main_repo, str(error), context)
        raise
    except Exception as error:
        context["traceback"] = traceback.format_exc()
        report_error(main_repo, f"{type(error).__name__}: {error}", context)
        raise


def _triage(repo: Repo, agent: str | None) -> None:
    source = repo.config.error_source
    assert source is not None
    with locks.triage_lock(repo.root) as acquired:
        if not acquired:
            return
        try:
            words = shlex.split(source)
            result = subprocess.run(
                words,
                cwd=repo.root,
                env=command_environment(),
                capture_output=True,
                text=True,
                timeout=repo.config.command_timeout or None,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            stderr = (error.stderr or b"").decode(errors="replace")
            raise ChittyError(f"error_source timed out: {stderr}") from error
        except (OSError, ValueError) as error:
            raise ChittyError(f"error_source could not run: {error}") from error
        if result.returncode:
            raise ChittyError(
                f"error_source exited with status {result.returncode}: {result.stderr}"
            )
        output = result.stdout.strip()
        if not output:
            return
        setting, command = _agent_setting(repo, agent)
        try:
            words = shlex.split(command)
        except ValueError as error:
            raise ChittyError(f"invalid {setting}: {error}") from error
        prompt = guide("triage", None, directory=repo.root, workflow=repo.config.workflow)
        rendered = render_command(words, "triage", "", f"{prompt}\n\n{output}", repo.config.project)
        argv = _resolve_argv(repo, setting, rendered)
        session = (*argv, *_model_arguments(repo, "triage", argv, (), setting))
        try:
            result = subprocess.run(
                session,
                cwd=repo.root,
                stdin=subprocess.DEVNULL,
                env=command_environment(),
                timeout=repo.config.agent_timeout or None,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise ChittyError(
                f"{setting} timed out after {repo.config.agent_timeout} seconds"
            ) from error
        except OSError as error:
            raise ChittyError(f"{setting} could not run: {error}") from error
        if result.returncode:
            raise ChittyError(f"{setting} exited with status {result.returncode}")


def cold_read(repo: Repo, task_id: str, doubts: str | None) -> int:
    resolved = repo.resolve(task_id)
    status = repo.find(resolved).task.frontmatter.status
    if status not in {"planning", "cold-read"}:
        raise ChittyError(f"{task_id} is {status} in this checkout, not planning or cold-read")
    if status == "planning":
        for warning in repo.edit_current(resolved, Edit(status="cold-read")).warnings:
            print(warning, file=sys.stderr)
    command = repo.config.cold_read_command
    if command is None:
        raise ChittyError(
            "cold_read_command is not configured. Add to chitty.toml:\n"
            '  cold_read_command = "pi -p {prompt}"'
        )
    try:
        words = shlex.split(command)
    except ValueError as exc:
        raise ChittyError(f"invalid cold_read_command: {exc}") from exc
    if not any("{prompt}" in word for word in words):
        raise ChittyError("cold_read_command must contain {prompt}")
    prompt = guide("cold-read", task_id, directory=repo.root, workflow=repo.config.workflow)
    if doubts is not None:
        prompt += f"\n\nThe planner doubts: {doubts}"
    argv = render_command(words, "cold-read", str(task_id), prompt, repo.config.project)
    environment = command_environment()
    environment["CHITTY_READ_ONLY"] = "1"
    with tempfile.TemporaryDirectory() as directory:
        _agent_path(environment, Path(directory))
        result = subprocess.run(
            argv, cwd=repo.root, env=environment, stdin=subprocess.DEVNULL, check=False
        ).returncode
    if result == 0:
        repo.record_cold_read(resolved)
        for warning in repo.edit_current(resolved, Edit(status="planning")).warnings:
            print(warning, file=sys.stderr)
    else:
        print(
            f"{task_id} stays in cold-read; rerun chitty cold-read {task_id}, "
            "or move it to planning",
            file=sys.stderr,
        )
    return result


def session_marker(role: str, ticket_id: str | None, project: str | None) -> str:
    fields = [f"role={role}"]
    if ticket_id is not None:
        fields.append(f"ticket={ticket_id}")
    if project is not None:
        fields.append(f"project={project}")
    fields.append(f"version={__version__}")
    return "chitty-session: " + " ".join(fields)


def render_command(
    words: Sequence[str], mode: str, ticket_id: str, prompt: str, project: str | None
) -> tuple[str, ...]:
    """Expand command words in order, keeping placeholder text in prompt literal."""
    marked_prompt = session_marker(mode, ticket_id or None, project) + "\n\n" + prompt
    return tuple(
        os.path.expanduser(word)
        .replace("{mode}", mode)
        .replace("{id}", ticket_id)
        .replace("{prompt}", marked_prompt)
        for word in words
    )


_PLACEHOLDER = re.compile(r"\{(message|context)\}")


def report_error(repo: Repo, message: str, context: dict[str, Any]) -> None:
    """Run `error_reporter`; a failing reporter only warns."""
    command = repo.config.error_reporter
    if command is None:
        return
    context = context.copy()
    path = None
    if context.get("phase") in {"setup", "check"}:
        if context.get("worktree"):
            path = Path(context["worktree"]) / RUN_LOG
    elif context.get("log"):
        path = Path(context["log"])
    if path is not None and path.is_file():
        context["log_tail"] = "\n".join(
            path.read_text(errors="replace").splitlines()[-REPORT_LOG_TAIL_LINES:]
        )
    values = {"message": message, "context": json.dumps(context, sort_keys=True)}
    _run_notification(command, "error_reporter", values)


def _run_notification(command: str, name: str, values: dict[str, str]) -> None:
    try:
        argv = [
            _PLACEHOLDER.sub(lambda match: values.get(match.group(1), match.group(0)), word)
            for word in shlex.split(command)
        ]
        completed = subprocess.run(argv, check=False, env=command_environment())
    except (OSError, ValueError) as reporter_error:
        print(f"warning: {name} did not run: {reporter_error}", file=sys.stderr)
        return
    if completed.returncode:
        print(
            f"warning: {name} exited with status {completed.returncode}",
            file=sys.stderr,
        )


def idle_summary_path(root: Path) -> Path:
    common = git_common_dir(root)
    if common is None:
        raise ChittyError(f"git common directory not found for {root}")
    return common / "chitty" / "idle-summary.txt"


def write_idle_summary(root: Path, message: str) -> None:
    path = idle_summary_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(message)


def _loop_rule(label: str) -> str:
    """Format a terminal-width rule for one loop event."""
    title = f"━━━━ {label} "
    return title + "━" * max(0, shutil.get_terminal_size().columns - len(title))


class LoopSignals:
    """Forward interruptions to an attempt, which owns its agent cleanup."""

    def __init__(self) -> None:
        self.process: subprocess.Popen[bytes] | None = None
        self.launching = False
        self.interrupted = False
        self.previous: dict[signal.Signals, Any] = {}

    def handle(self, signum: int, frame: FrameType | None) -> None:
        self.interrupted = True
        if self.process is not None:
            try:
                self.process.terminate()
            except ProcessLookupError:
                pass
        elif not self.launching:
            raise KeyboardInterrupt

    def __enter__(self) -> Self:
        if threading.current_thread() is threading.main_thread():
            for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
                handler = signal.getsignal(sig)
                if sig == signal.SIGHUP and handler == signal.SIG_IGN:
                    continue
                self.previous[sig] = handler
                signal.signal(sig, self.handle)
        return self

    def __exit__(self, *args: object) -> None:
        for sig, handler in self.previous.items():
            signal.signal(sig, handler)

    def attempt(self, argv: list[str]) -> subprocess.CompletedProcess[bytes]:
        self.launching = True
        try:
            self.process = subprocess.Popen(argv)
        finally:
            self.launching = False
        if self.interrupted:
            self.process.terminate()
        code = self.process.wait()
        self.process = None
        if self.interrupted:
            raise KeyboardInterrupt
        return subprocess.CompletedProcess(argv, code)


def run_loop(repo: Repo, arguments: tuple[str, ...], *, forever: bool = False) -> int:
    """Run each attempt in a fresh process so newly landed code is used."""
    loop_actor = run_actor(str(uuid4()))
    executable = Path(sys.executable).parent / "chitty"
    if not executable.is_file():
        raise ChittyError(f"runner chitty executable not found: {executable}")
    with LoopSignals() as signals:
        return _run_loop(repo, arguments, forever, loop_actor, executable, signals)


def _run_loop(
    repo: Repo,
    arguments: tuple[str, ...],
    forever: bool,
    loop_actor: str,
    executable: Path,
    signals: LoopSignals,
) -> int:
    idle = False
    while True:
        print(_loop_rule(f"chitty run · {datetime.now():%H:%M:%S}"), file=sys.stderr)
        completed = signals.attempt([str(executable), "run", *arguments])
        is_idle = completed.returncode == NO_NEXT_TICKET_EXIT
        if is_idle and not idle and repo.config.idle_command is not None:
            message = idle_summary_path(repo.root).read_text()
            _run_notification(repo.config.idle_command, "idle_command", {"message": message})
        keep_running, exit_code = loop_step(completed.returncode, forever)
        if not keep_running:
            if is_idle:
                print(_loop_rule("no ticket · stopped"), file=sys.stderr)
                return 0
            print(_loop_rule(f"stopped · exit {exit_code}"), file=sys.stderr)
            report_error(
                repo,
                f"chitty run --loop stopped: exit {exit_code}",
                {
                    "actor": loop_actor,
                    "phase": "loop",
                    "arguments": list(arguments),
                    "exit_code": exit_code,
                },
            )
            return exit_code
        idle = is_idle
        # Schedule from completion, so attempt duration does not shorten the wait.
        next_run = datetime.now() + timedelta(seconds=RUN_LOOP_PAUSE_SECONDS)
        outcome = "no ticket" if completed.returncode == NO_NEXT_TICKET_EXIT else "finished"
        print(
            _loop_rule(f"{outcome} · next run at {next_run:%H:%M:%S}"),
            file=sys.stderr,
        )
        time.sleep(RUN_LOOP_PAUSE_SECONDS)


def session_stop(elapsed: float, idle: float, timeout: int, idle_timeout: int) -> str | None:
    if timeout and elapsed >= timeout:
        return "timed out"
    if idle_timeout and idle >= idle_timeout:
        return "idle"
    return None


def _activity_snapshot(
    cwd: Path, log: BinaryIO
) -> tuple[int, str | None, bytes, tuple[int | None, ...]]:
    status = subprocess.run(
        ["git", "--no-optional-locks", "status", "--porcelain", "-z", "--untracked-files=all"],
        cwd=cwd,
        check=True,
        capture_output=True,
    ).stdout
    records = status.split(b"\0")
    times: list[int | None] = []
    index = 0
    while index < len(records) and records[index]:
        record = records[index]
        paths = [record[3:]]
        if b"R" in record[:2] or b"C" in record[:2]:
            index += 1
            paths.append(records[index])
        for path in paths:
            try:
                times.append((cwd / os.fsdecode(path)).lstat().st_mtime_ns)
            except FileNotFoundError:
                times.append(None)
        index += 1
    return os.fstat(log.fileno()).st_size, git.ref_commit(cwd, "HEAD"), status, tuple(times)


def _run_agent(
    command: list[str],
    *,
    cwd: Path,
    env: dict[str, str],
    timeout: int,
    idle_timeout: int,
    log: BinaryIO,
) -> subprocess.CompletedProcess[bytes]:
    """Write merged agent output to log, terminating stalled process trees."""
    log.flush()
    log.seek(0, os.SEEK_END)
    offset = log.tell()
    snapshot = _activity_snapshot(cwd, log) if idle_timeout else None
    started = last_activity = time.monotonic()
    descriptor = locks.agent_lock_descriptor.get()
    process = subprocess.Popen(
        command,
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=log,
        stderr=subprocess.STDOUT,
        pass_fds=() if descriptor is None else (descriptor,),
    )
    reason = None
    with managed_process(process):
        while True:
            now = time.monotonic()
            wait = AGENT_POLL_SECONDS
            if timeout:
                wait = min(wait, max(0, timeout - (now - started)))
            if idle_timeout:
                wait = min(wait, max(0, idle_timeout - (now - last_activity)))
            try:
                process.wait(timeout=wait)
                break
            except subprocess.TimeoutExpired:
                pass
            now = time.monotonic()
            if idle_timeout:
                current = _activity_snapshot(cwd, log)
                if current != snapshot:
                    snapshot = current
                    last_activity = now
            reason = session_stop(now - started, now - last_activity, timeout, idle_timeout)
            if reason:
                terminate_process_tree(process)
                break

    end = os.fstat(log.fileno()).st_size
    log.seek(offset)
    output = log.read(end - offset)
    result = subprocess.CompletedProcess(command, process.returncode, stdout=output)
    if reason:
        result.stderr = reason.encode()
    return result


def worktree_git(root: Path, *args: str) -> str:
    """Run a Git worktree command under the clone-wide worktree lock."""
    with locks.worktree_lock(root):
        return run_git(root, "worktree", *args)


def _remove_merged_branches(main_repo: Repo) -> None:
    """Remove eligible merged ticket and old plan branches and their clean worktrees."""
    root = main_repo.root
    # A missing worktree directory leaves stale metadata; prune before looking up branches.
    worktree_git(root, "prune")
    prefixes = tuple(
        f"{prefix.lower()}-" for context in main_repo.contexts() for prefix in context.prefixes
    )
    main_tip = main_repo.main_branch()
    for branch in git.local_branches(root):
        is_plan = branch.startswith("plan/")
        if not is_plan and (not branch.startswith(prefixes) or not ID_RE.fullmatch(branch)):
            continue
        if not git.is_ancestor(root, branch, main_tip):
            continue
        reason = None
        if is_plan:
            timestamp = git.newest_reflog_timestamp(root, branch)
            if timestamp is None:
                reason = "no reflog"
            elif (
                datetime.fromtimestamp(timestamp, UTC) >= datetime.now(UTC) - PLAN_BRANCH_RETENTION
            ):
                reason = "reflog entry is less than 24 hours old"
        else:
            task_id = branch.upper()
            stored = main_repo.lookup(TaskId.parse(task_id))
            if (
                stored is not None
                and not stored.archived
                and stored.task.frontmatter.status != "done"
            ):
                reason = f"{task_id} is {stored.task.frontmatter.status}"
            elif locks.is_locked(root, task_id):
                reason = "run lock is held"
        if reason:
            print(f"kept merged branch {branch}: {reason}", file=sys.stderr)
            continue
        try:
            _remove_merged_branch(main_repo, branch)
        except ChittyError as error:
            print(f"kept merged branch {branch}: {error}", file=sys.stderr)
            continue
        print(f"removed merged branch {branch}", file=sys.stderr)


def _remove_merged_branch(main_repo: Repo, branch: str) -> None:
    """Remove a merged branch and its clean worktree; caller holds the landing lock."""
    root = main_repo.root
    if not git.is_ancestor(root, branch, main_repo.main_branch()):
        raise ChittyError(f"branch {branch} is not merged into {main_repo.main_branch()}")
    worktree = git.worktree_for_branch(root, branch)
    if worktree is not None:
        if worktree.resolve() == root.resolve():
            raise ChittyError("is the main checkout")
        if git.uncommitted_paths(worktree):
            raise ChittyError("worktree has uncommitted changes")
        if git.rebase_in_progress(worktree):
            raise ChittyError("rebase in progress")
        if git.merge_in_progress(worktree):
            raise ChittyError("merge in progress")
        git.remove_worktree(root, worktree)
    git.delete_branch(root, branch)


def _report_dirty_main(task_id: TaskId, error: git.DirtyWorkingTree) -> None:
    print(
        f"not landed {task_id} yet: the main checkout is dirty; a later run retries it\n{error}",
        file=sys.stderr,
    )


def _reopen_failed_landings(main_repo: Repo) -> None:
    """Return branch-backed landing failures to the pending landing queue."""
    branches = set(git.local_branches(main_repo.root))
    for stored in main_repo.all_tasks():
        if (
            stored.archived
            or stored.task.frontmatter.status != "error"
            or not stored.task.only_failed_to_land()
            or str(stored.id).lower() not in branches
        ):
            continue
        worktree = _worktree(
            main_repo.root, NextAction("review", stored.id), main_repo.main_branch()
        )
        Repo(worktree, main_repo.config).edit(
            stored.id,
            Edit(
                status="done",
                note="Landing retry: the review passed and only the landing failed, so "
                "`chitty run --errors` retries it without an agent.",
                retry_landing=True,
                skip_verdicts=True,
                skip_current_version=True,
            ),
        )


def _land_pending(main_repo: Repo) -> RunResult | None:
    """Retry completed local ticket branches before choosing new work."""
    tasks = {str(task.id).lower(): task.id for task in main_repo.all_tasks()}
    pending: list[StoredTask] = []
    for branch in git.local_branches(main_repo.root):
        task_id = tasks.get(branch)
        if task_id is None:
            continue
        stored = main_repo.find(task_id)
        if not stored.archived and stored.task.frontmatter.status == "done":
            if stored.branch != branch:
                print(
                    f"not landing {branch}: {task_id} is read from {stored.branch}", file=sys.stderr
                )
                continue
            pending.append(stored)
    pending.sort(key=lambda stored: stored.id)
    if not pending:
        return None
    setup = main_repo.config.setup
    check = main_repo.config.check
    assert setup is not None
    assert check is not None
    for stored in pending:
        task_id = stored.id
        action = NextAction("review", task_id)
        worktree = _worktree(main_repo.root, action, main_repo.main_branch())
        try:
            landed = _land(
                main_repo,
                worktree,
                action,
                setup,
                landing_command(main_repo.config.check, main_repo.config.landing_check),
            )
        except git.DirtyWorkingTree as error:
            _report_dirty_main(task_id, error)
            return None
        if landed:
            print(f"landed {task_id} ({stored.task.frontmatter.title})")
            return RunResult(action, "done", "done")
    return None


def _lock_ticket(
    held: ExitStack,
    main_repo: Repo,
    ticket: str | None,
    modes: tuple[Literal["work", "review", "errors"], ...],
    owner: str | None,
    labels: tuple[str, ...],
) -> NextAction:
    """Choose the ticket and take its run lock, which `held` releases."""
    if ticket is not None:
        action = ticket_action(main_repo, main_repo.resolve(ticket))
        held.enter_context(
            locks.run_lock(main_repo.root, str(action.id), actor=actor(), mode=action.mode)
        )
        return action
    for _ in range(RUN_LOCK_ATTEMPTS - 1):
        action = next_action(main_repo, modes=modes, owner=owner, labels=labels)
        try:
            held.enter_context(
                locks.run_lock(main_repo.root, str(action.id), actor=actor(), mode=action.mode)
            )
        except locks.TicketLocked:
            # Another run locked it after `next_action` looked; it skips it now.
            continue
        return action
    action = next_action(main_repo, modes=modes, owner=owner, labels=labels)
    held.enter_context(
        locks.run_lock(main_repo.root, str(action.id), actor=actor(), mode=action.mode)
    )
    return action


def should_prune_log(
    name: str, modified: datetime, now: datetime, locked_ids: AbstractSet[str]
) -> bool:
    if not name.endswith(".log"):
        return False
    task, separator, stamp = name[:-4].rpartition("-")
    if not separator or re.fullmatch(r"[0-9]{20}Z", stamp) is None:
        return False
    try:
        task_id = TaskId.parse(task)
    except IdError:
        return False
    return task == str(task_id) and task not in locked_ids and now - modified > RUN_LOG_RETENTION


def _prune_run_logs(root: Path) -> None:
    common = git_common_dir(root)
    if common is None:
        return
    directory = common / "chitty" / "run"
    if not directory.exists():
        return
    locked = locks.locked_ids(root)
    now = datetime.now(UTC)
    for path in directory.iterdir():
        try:
            info = path.stat(follow_symlinks=False)
        except FileNotFoundError:
            continue
        if not stat.S_ISREG(info.st_mode):
            continue
        if should_prune_log(path.name, datetime.fromtimestamp(info.st_mtime, UTC), now, locked):
            try:
                path.unlink()
            except FileNotFoundError:
                continue
            except OSError as error:
                print(f"warning: could not prune {path}: {error}", file=sys.stderr)


def log_path(git_common_dir: Path, ticket_id: TaskId, now: datetime) -> Path:
    """Return the persistent agent log path for a UTC run timestamp."""
    utc = now.astimezone(UTC)
    stamp = f"{utc.year:04d}{utc:%m%d%H%M%S%f}Z"
    return git_common_dir / "chitty" / "run" / f"{ticket_id}-{stamp}.log"


def _run_ticket(
    main_repo: Repo,
    project: str,
    action: NextAction,
    arguments: tuple[str, ...],
    agent: str | None,
    context: dict[str, Any],
) -> RunResult:
    """Own the persistent agent log for one locked ticket attempt."""
    common_dir = git_common_dir(main_repo.root)
    if common_dir is None:
        raise ChittyError(f"{main_repo.root} is not in a Git repository")
    path = log_path(common_dir, action.id, datetime.now(UTC))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        log = path.open("x+b")
    except OSError as error:
        raise ChittyError(f"cannot create agent log {path}: {error}") from error
    context["log"] = str(path)
    try:
        with log, tempfile.TemporaryDirectory(prefix="chitty-agent-") as bin_dir:
            return _run_ticket_with_log(
                main_repo, project, action, arguments, agent, context, log, path, Path(bin_dir)
            )
    finally:
        print(f"log: {display_path(path, main_repo.root)}", file=sys.stderr)


def _agent_path(environment: dict[str, str], bin_dir: Path) -> None:
    """Expose only the runner's Chitty executable to the agent."""
    executable = Path(sys.executable).parent / "chitty"
    if not executable.is_file():
        raise ChittyError(f"runner chitty executable not found: {executable}")
    (bin_dir / "chitty").symlink_to(executable.absolute())
    environment["PATH"] = os.pathsep.join((str(bin_dir), environment.get("PATH", "")))


def _run_ticket_with_log(
    main_repo: Repo,
    project: str,
    action: NextAction,
    arguments: tuple[str, ...],
    agent: str | None,
    context: dict[str, Any],
    log: BinaryIO,
    run_log_path: Path,
    bin_dir: Path,
) -> RunResult:
    """Prepare the locked ticket's worktree and run its agent."""
    main_root = main_repo.root
    stored = main_repo.find(action.id)
    selected_status = stored.task.frontmatter.status
    repairing = selected_status == "error"
    agent_environment = command_environment()
    planned_worktree = main_root / ".worktrees" / str(action.id).lower()
    agent_command = _agent_command(
        main_repo, action, agent, worktree=planned_worktree, mode=action.mode
    )
    existing_worktree = git.worktree_for_branch(main_root, str(action.id).lower())
    relative_ticket = stored.path.relative_to(main_root)
    if existing_worktree is not None and git.dirty_paths(existing_worktree, relative_ticket):
        raise ChittyError(f"{existing_worktree / relative_ticket} has uncommitted changes")
    worktree = _worktree(main_root, action, main_repo.main_branch())
    context["worktree"] = str(worktree)
    stopped = False
    if action.mode == "work":
        try:
            stopped = _rebase_work_worktree(
                worktree,
                action.id,
                main_repo.main_branch(),
                stop_on_conflict=not git.uncommitted_paths(worktree),
            )
        except ChittyError as error:
            return _record_ticket_error(
                Repo(worktree, main_repo.config), action, "rebase", error, run_log_path, context
            )
    branch_repo = Repo(worktree, main_repo.config)
    if action.mode == "work" and not stopped:
        ref = f"refs/chitty/stash/{action.id}"
        result = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", ref],
            cwd=worktree,
            stdout=subprocess.DEVNULL,
            check=False,
        )
        if result.returncode == 0:
            branch_repo.edit(
                action.id,
                Edit(
                    note=(
                        "Uncommitted changes from before the rebase did not apply cleanly; "
                        f"they are in {ref}."
                    ),
                    skip_verdicts=True,
                    skip_current_version=True,
                ),
            )
        elif result.returncode != 1:
            raise subprocess.CalledProcessError(result.returncode, result.args)
    if action.mode == "work" and selected_status == "todo" and not stopped:
        branch_repo.edit(
            action.id,
            Edit(status="doing", skip_verdicts=True, skip_current_version=True),
        )
    agent_command = _agent_command(
        Repo(worktree, main_repo.config), action, agent, worktree=worktree, mode=action.mode
    )
    setup = main_repo.config.setup
    check = main_repo.config.check
    assert setup is not None  # `_preflight` rejects an unset setup command.
    assert check is not None  # `_preflight` rejects an unset check command.
    if action.mode == "work" and not stopped:
        context["phase"] = "setup"
        try:
            _setup(setup, worktree, main_repo.config.command_timeout)
        except ChittyError as error:
            failed = _record_ticket_error(
                branch_repo, action, "setup", error, run_log_path, context
            )
            return RunResult(action, selected_status, failed.new_status)

    if action.mode == "review":
        context["phase"] = "review preparation"
        # The config may be deleted on a branch, so use main's config until the
        # review preflight has confirmed that the branch still has one.
        work_repo = Repo(worktree, main_repo.config)
        # The run's own actor never worked on the ticket, so it may fail it.
        context["phase"] = "review preparation"
        try:
            _agent_path(agent_environment, bin_dir)
        except ChittyError as error:
            failed = _record_ticket_error(
                work_repo, action, "review preparation", error, run_log_path, context
            )
            return RunResult(action, selected_status, failed.new_status)
        failed = _prepare_review(
            work_repo,
            worktree,
            action,
            main_repo.main_branch(),
            agent,
            project,
            agent_environment,
            log,
        )
        if failed is not None:
            return failed
        work_repo = Repo.open(worktree)
        # After the merge, because the merge can change dependencies.
        context["phase"] = "setup"
        try:
            _setup(setup, worktree, main_repo.config.command_timeout)
        except ChittyError as error:
            return _record_ticket_error(branch_repo, action, "setup", error, run_log_path, context)
    else:
        work_repo = Repo.open(worktree)
    context["phase"] = "check"
    if not stopped and (
        failed := _run_check(
            branch_repo,
            main_root,
            action,
            check,
            selected_status,
            main_repo.config.command_timeout,
            log,
            run_log_path,
            context,
        )
    ):
        if action.mode == "work" and selected_status == "todo":
            return RunResult(action, selected_status, failed.new_status)
        return failed
    if action.mode == "review" and (blocked := _block_dirty_review(work_repo, worktree, action)):
        return blocked
    old_status = work_repo.find(action.id).task.frontmatter.status
    expected = (
        "doing"
        if action.mode == "work" and selected_status == "todo" and not stopped
        else selected_status
    )
    if old_status != expected:
        print(
            f"{action.id} changed to `{old_status}` while the runner prepared it; "
            "not starting an agent",
            file=sys.stderr,
        )
        return RunResult(action, expected, old_status)
    _record_agent_attempt(main_repo, worktree, action, agent)
    started = datetime.now(UTC)
    elapsed_start = time.monotonic()
    new_status: str | None = None
    handoff: RunResult | None = None
    context["phase"] = "agent"
    print(f"Check passed; {action.mode} agent is working on {action.id}...", file=sys.stderr)
    try:
        if action.mode != "review":
            agent_environment = command_environment()
            _agent_path(agent_environment, bin_dir)
        head = run_git(worktree, "rev-parse", "HEAD").strip()
        try:
            session = (
                *agent_command,
                *arguments,
                *_model_arguments(
                    main_repo,
                    action.mode,
                    agent_command,
                    arguments,
                    _agent_setting(main_repo, agent)[0],
                ),
            )
            context["model"] = session_model(session) or "agent default"
            new_status = _agent_sessions(
                main_repo,
                action,
                agent,
                agent_command,
                arguments,
                worktree,
                agent_environment,
                "error" if repairing else old_status,
                log,
            )
        except (AgentSessionFailed, AgentStalled) as error:
            if run_git(worktree, "rev-parse", "HEAD").strip() != head:
                raise
            repo = Repo(worktree, main_repo.config)
            if repo.find(action.id).task.frontmatter.status != selected_status:
                repo.edit(
                    action.id,
                    Edit(status=selected_status, skip_verdicts=True, skip_current_version=True),
                )
            raise AgentStartFailed(
                f"agent failed before committing anything; {action.id} left at "
                f"{selected_status}: {error}"
            ) from error
        if not repairing and worktree.exists():
            try:
                if action.mode in {"work", "review"} and new_status == "to-plan":
                    _return_to_planning(main_repo, worktree, action.id)
                elif (
                    action.mode in {"work", "review"}
                    and new_status in {"blocked", "dropped"}
                    and not _branch_has_work(worktree, main_repo.main_branch())
                ):
                    with locks.landing_lock(main_repo.root):
                        land(Repo(worktree, main_repo.config))
            except ChittyError as error:
                print(f"not landed {action.id}: {error}", file=sys.stderr)
        repair_failure = None
        if repairing and new_status not in {"review", "blocked"}:
            repair_failure = (
                f"repair agent left {action.id} in invalid status {new_status}; "
                "expected review or blocked"
            )
        if repairing:
            if new_status == "review":
                ticket_path = Repo(worktree, main_repo.config).find(action.id).path
                relative = ticket_path.relative_to(worktree).as_posix()
                committed = parse(run_git(worktree, "show", f"HEAD:{relative}"))
                if committed.frontmatter.status != "review":
                    repair_failure = f"repair agent set {action.id} to review without committing it"
            if repair_failure:
                agent_head = run_git(worktree, "rev-parse", "HEAD").strip()
                note = (
                    f"{repair_failure}\n\nWorktree: `{worktree}`\n"
                    f"Branch HEAD: `{agent_head}`\nRun log: `{run_log_path}`"
                )
                Repo(worktree, main_repo.config).edit(
                    action.id,
                    Edit(
                        status="blocked", note=note, skip_verdicts=True, skip_current_version=True
                    ),
                )
                report_error(main_repo, repair_failure, context)
                new_status = "blocked"
                return RunResult(action, old_status, new_status)
            if new_status == "blocked":
                # Keep the repair outcome on its ticket branch; the agent's note
                # remains first, followed by the runner's handoff context.
                work_repo = Repo(worktree, main_repo.config)
                work_repo.edit(
                    action.id,
                    Edit(
                        note="Repair agent determined that human action is required.",
                        skip_verdicts=True,
                        skip_current_version=True,
                    ),
                )
        if status_outcome(old_status, new_status) == "land":
            context["phase"] = "landing"
            try:
                _land(
                    main_repo,
                    worktree,
                    action,
                    setup,
                    landing_command(main_repo.config.check, main_repo.config.landing_check),
                )
            except git.DirtyWorkingTree as error:
                _report_dirty_main(action.id, error)
    except RunInterrupted:
        raise
    except AgentStartFailed:
        raise
    except MainSetupFailed:
        raise
    except LandingCheckFailed as error:
        old = branch_repo.find(action.id).task.frontmatter.status
        tail = "\n".join(
            (worktree / ".chitty/check.log").read_text().splitlines()[-LANDING_LOG_TAIL_LINES:]
        )
        note = (
            "Review failed (integration): after rebasing onto `main`, "
            f"the landing check failed: {error}"
            f"\n\n{code_block(tail)}\n\nWorktree: `{worktree}`"
        )
        change = branch_repo.edit(
            action.id,
            Edit(status="doing", note=note, skip_verdicts=True, skip_current_version=True),
        )
        handoff = RunResult(action, old, change.task.task.frontmatter.status)
    except ChittyError as error:
        handoff = _record_ticket_error(
            branch_repo, action, context["phase"], error, run_log_path, context
        )
    finally:
        if new_status is None:
            try:
                new_status = _status_after_agent(main_root, worktree, action)
            except Exception:  # noqa: BLE001 - logging must not mask the agent error
                new_status = None
        _record_usage(
            project,
            {
                "ticket": str(action.id),
                "mode": action.mode,
                "actor": actor(),
                "started": started.isoformat().replace("+00:00", "Z"),
                "seconds": round(time.monotonic() - elapsed_start, 3),
                "status_before": old_status,
                "status_after": new_status,
            },
        )
    if handoff is not None:
        return handoff
    assert new_status is not None
    return RunResult(action, old_status, new_status)


def continuation_step(progress: Sequence[bool], cap: int) -> Literal["continue", "stop"]:
    """Stop after more than cap consecutive idle sessions."""
    return "stop" if len(progress) > cap and not any(progress[-(cap + 1) :]) else "continue"


def stop_reason(output: str) -> str | None:
    """Return the text on the last line marked as a stop reason."""
    marker = "Stopped because:"
    for line in reversed(output.split("\n")):
        line = line.strip()
        if line.startswith(marker):
            return line[len(marker) :].strip() or None
    return None


def stalled_agent_message(first_line: str, seconds: int, returncode: int, output: str) -> str:
    """Describe the last session of a stalled agent."""
    tail = output.splitlines()[-AGENT_OUTPUT_TAIL_LINES:] if output else ["(no output)"]
    return "\n".join(
        [
            first_line,
            f"Stopped because: {stop_reason(output) or '(not given)'}",
            f"last session: exit {returncode} after {seconds}s",
            *tail,
        ]
    )


def _agent_sessions(
    main_repo: Repo,
    action: NextAction,
    agent: str | None,
    agent_command: tuple[str, ...],
    arguments: tuple[str, ...],
    worktree: Path,
    environment: dict[str, str],
    old_status: str,
    log: BinaryIO,
) -> str:
    """Run the agent, continuing it while its ticket stays unchanged; return the new status."""
    continuations = 0
    progress: list[bool] = []
    ticket_directories = [
        PurePosixPath(context.directory.relative_to(main_repo.root).as_posix())
        for context in main_repo.discovered_contexts()
    ]
    command = agent_command
    while True:
        continuing = continuations > 0
        before = git.ref_commit(worktree, "HEAD")
        completed, seconds = _run_session(
            main_repo,
            action,
            agent,
            command,
            arguments,
            worktree,
            environment,
            continuing,
            action.mode,
            log,
            continuations + 1,
        )
        # Pi commonly commits from this worktree. Reopen so history is re-read.
        new_status = _status_after_agent(main_repo.root, worktree, action)
        if old_status == "error" and new_status == "error":
            return new_status
        if status_outcome(old_status, new_status) != "unchanged":
            return new_status
        after = git.ref_commit(worktree, "HEAD")
        progress.append(
            bool(
                before
                and after
                and before != after
                and has_work_beyond_tickets(
                    git.paths_between(worktree, before, after), ticket_directories
                )
            )
        )
        stopped = continuation_step(progress, MAX_CONTINUATIONS) == "stop"
        accepts_prompt = _accepts_prompt(main_repo, agent)
        if stopped and accepts_prompt:
            command = _agent_command(
                main_repo,
                action,
                agent,
                worktree=worktree,
                mode=action.mode,
                continuation=True,
                reason=True,
            )
            completed, seconds = _run_session(
                main_repo,
                action,
                agent,
                command,
                arguments,
                worktree,
                environment,
                True,
                action.mode,
                log,
                continuations + 2,
            )
            new_status = _status_after_agent(main_repo.root, worktree, action)
            if status_outcome(old_status, new_status) != "unchanged":
                return new_status
        if stopped or not accepts_prompt:
            idle = 0
            for made_progress in reversed(progress[:-1]):
                if made_progress:
                    break
                idle += 1
            first_line = (
                f"{action.id} is still `{new_status}` after {idle} "
                f"{'continuation' if idle == 1 else 'continuations'} with no new work committed; "
                "only committed changes are visible to `chitty run`"
            )
            output = completed.stdout.decode(errors="replace") if completed.stdout else ""
            error_type = AgentStalled if action.mode == "work" else ChittyError
            raise error_type(
                stalled_agent_message(first_line, seconds, completed.returncode, output)
            )
        continuations += 1
        command = _agent_command(
            main_repo, action, agent, worktree=worktree, mode=action.mode, continuation=True
        )


def _run_session(
    repo: Repo,
    action: NextAction,
    agent: str | None,
    command: tuple[str, ...],
    arguments: tuple[str, ...],
    worktree: Path,
    environment: dict[str, str],
    continuing: bool,
    mode: str,
    log: BinaryIO,
    session_number: int,
) -> tuple[subprocess.CompletedProcess[bytes], int]:
    """Run one agent session; raise unless it exits 0 within `agent_timeout`."""
    setting, _ = _agent_setting(repo, agent)
    session = [*command, *arguments, *_model_arguments(repo, mode, command, arguments, setting)]
    if continuing:
        session.append(CONTINUE_ARGUMENT)
    model = session_model(session) or "agent default"
    log.write(f"chitty run session {session_number}: agent {session[0]}, model {model}\n".encode())
    log.flush()
    try:
        started = time.monotonic()
        completed = _run_agent(
            session,
            cwd=worktree,
            env=environment,
            timeout=repo.config.agent_timeout,
            idle_timeout=repo.config.agent_idle_timeout,
            log=log,
        )
    except FileNotFoundError:
        raise AgentSessionFailed(f"agent command not found: {command[0]}") from None
    except KeyboardInterrupt:
        raise RunInterrupted("agent") from None
    seconds = round(time.monotonic() - started)
    if recall.read_mark(repo.root, str(action.id)) is not None:
        raise TicketRecalled(worktree)
    if completed.stderr == b"idle":
        output = completed.stdout.decode(errors="replace") if completed.stdout else "(no output)"
        raise ChittyError(
            f"agent made no progress for {repo.config.agent_idle_timeout} seconds "
            f"(no output, commit or worktree change):\n{output}"
        )
    timed_out = completed.stderr == b"timed out"
    outcome = agent_exit(completed.returncode, timed_out)
    if outcome == "interrupted":
        raise RunInterrupted("agent")
    if outcome == "timed out":
        output = completed.stdout.decode(errors="replace") if completed.stdout else "(no output)"
        raise ChittyError(f"agent timed out after {repo.config.agent_timeout} seconds:\n{output}")
    if outcome == "failed":
        output = completed.stdout.decode(errors="replace") if completed.stdout else "(no output)"
        raise AgentSessionFailed(f"agent exited with status {completed.returncode}:\n{output}")
    return completed, seconds


def stop_reason_prompt() -> str:
    """Ask a stalled agent for its reason and next concrete step."""
    return (
        "Stop working. End your reply with a single line: "
        "Stopped because: <reason>. Next step: <the first concrete step it would take next>"
    )


def continuation_prompt(mode: Literal["work", "review"], ticket_id: str) -> str:
    """Return the prompt that resumes an agent session which left its ticket unfinished."""
    if mode == "work":
        return (
            f"Continue working only on Chitty ticket {ticket_id}. Either finish it and set "
            "it to `review`, return it to `to-plan` for a defect in the ticket with a note "
            "explaining the problem and decision needed, or set it to `blocked` with a note "
            "giving the "
            "external obstacle. There is no token, time or context budget, so none is an "
            "obstacle; a ticket too large for one session goes to `to-plan` with a note "
            "proposing a split. Do not stop with it unfinished."
        )
    return (
        f"Continue reviewing only Chitty ticket {ticket_id}. Either pass it (`done`) or "
        "fail it (`doing`, with the failures in one note), return it to `to-plan` for "
        "a defect in the ticket with a review note explaining the problem and decision "
        "needed, or set it "
        "to `blocked` with a note giving the external obstacle. Keep one verdict per "
        "criterion. Do not merge or remove branches or worktrees."
    )


def _record_usage(project: str, record: dict[str, Any]) -> None:
    try:
        _append_usage(project, record)
    except Exception as error:  # noqa: BLE001 - logging must not change the exit code
        print(f"warning: cannot write usage log: {error}", file=sys.stderr)


def _append_usage(project: str, record: dict[str, Any]) -> None:
    path = usage_path(project)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as stream:
        stream.write(json.dumps(record, separators=(",", ":")) + "\n")


def _status_after_agent(main_root: Path, worktree: Path, action: NextAction) -> str:
    if worktree.exists():
        return Repo.open(worktree).find(action.id).task.frontmatter.status

    # A passed review may merge and remove its worktree before `run` reports the result.
    main_repo = Repo.open(main_root)
    new_status = main_repo.find(action.id).task.frontmatter.status
    branch = str(action.id).lower()
    if git.has_local_branch(main_root, branch):
        return new_status
    if new_status != "done":
        raise ChittyError(f"{action.id} was lost after its worktree and branch were removed")
    return new_status


def _refuse_stale_linked_worktree(repo: Repo, main_repo: Repo) -> None:
    if not git.is_linked_worktree(repo.root):
        return
    recorded = main_repo.config.chitty_version
    if recorded is not None and version_key(recorded) >= version_key(CHITTY_VERSION):
        return
    recorded_name = recorded if recorded is not None else "unrecorded"
    raise ChittyError(
        f"linked worktree uses Chitty {CHITTY_VERSION}, but the main checkout setup "
        f"records {recorded_name}; run `chitty run` from the main checkout"
    )


def _preflight(repo: Repo, agent: str | None) -> None:
    source = config_source(repo.root)
    assert source is not None  # `Repo.open` rejects repositories without config.
    config_file = source.relative_to(repo.root)
    problems: list[str] = []
    if not repo.config.autocommit:
        problems.append(
            f"`chitty run` requires `autocommit = true` in {config_file}, "
            "so ticket changes reach every branch; `chitty init --autocommit` sets it"
        )
    if repo.config.setup is None:
        problems.append(
            f"`chitty run` requires `setup` in {config_file}: the command that installs "
            "a new ticket worktree's environment before the agent starts, for example "
            'setup = "make install"'
        )
    if repo.config.check is None:
        problems.append(
            f"`chitty run` requires `check` in {config_file}: the command that validates "
            'a ticket worktree before the agent starts, for example check = "make check"'
        )
    if agent is None and not (repo.config.agent_command or "").strip():
        problems.append(
            'agent_command is the default agent command; example: agent_command = "pi -p {prompt}"'
        )
    command = repo.config.agent_command if agent is None else repo.config.agent_commands.get(agent)
    if repo.config.error_source and command and command.strip() and "{prompt}" not in command:
        problems.append("error_source requires the selected agent command to include {prompt}")
    if problems:
        details = "\n".join(f"- {problem}" for problem in problems)
        raise ChittyError(f"`chitty run` configuration is incomplete in {config_file}:\n{details}")
    if git.current_branch(repo.root) != repo.main_branch():
        raise ChittyError(f"the main checkout must be on branch {repo.main_branch()}")


def session_model(session: Sequence[str]) -> str | None:
    """Return the last selected model in an agent command."""
    model = None
    words = iter(session)
    for word in words:
        if word == "--model":
            selected = next(words, None)
            if selected is not None:
                model = selected
        elif word.startswith("--model=") and word[len("--model=") :]:
            model = word[len("--model=") :]
    return model


def _model_arguments(
    repo: Repo, mode: str, command: tuple[str, ...], arguments: tuple[str, ...], setting: str
) -> tuple[str, ...]:
    """Supply the mode default only for the default command without an explicit model."""
    model_settings = {
        "work": repo.config.work_model,
        "review": repo.config.review_model,
        "rebase": repo.config.rebase_model,
        "triage": repo.config.triage_model,
    }
    if mode not in model_settings:
        raise ChittyError(f"unknown session mode {mode!r}")
    model = model_settings[mode]
    if (
        setting != "agent_command"
        or model is None
        or any(word == "--model" or word.startswith("--model=") for word in (*command, *arguments))
    ):
        return ()
    return ("--model", model)


def _record_agent_attempt(
    repo: Repo, worktree: Path, action: NextAction, agent: str | None
) -> None:
    setting, _ = _agent_setting(repo, agent)
    Repo(worktree, repo.config).edit(
        action.id,
        Edit(
            event=f"ran {action.mode} with {setting}", skip_verdicts=True, skip_current_version=True
        ),
    )


def _agent_setting(repo: Repo, agent: str | None) -> tuple[str, str]:
    """Return the setting name and command text of the selected agent."""
    if agent is None:
        setting = "agent_command"
        command = repo.config.agent_command
    else:
        available = sorted(repo.config.agent_commands)
        if agent not in repo.config.agent_commands:
            names = ", ".join(available) if available else "none"
            raise ChittyError(f"unknown agent {agent!r}; available names: {names}")
        setting = f"agent_commands.{agent}"
        command = repo.config.agent_commands[agent]
    example = 'agent_command = "pi -p {prompt}"'
    if command is None or not command.strip():
        if setting == "agent_command":
            raise ChittyError(f"`chitty run` requires agent_command; for example: {example}")
        raise ChittyError(f"`chitty run` requires {setting}")
    return setting, command


def _accepts_prompt(repo: Repo, agent: str | None) -> bool:
    """Whether the selected command takes `{prompt}`, which only continuation supports."""
    return "{prompt}" in _agent_setting(repo, agent)[1]


def _agent_command(
    repo: Repo,
    action: NextAction,
    agent: str | None,
    worktree: Path,
    mode: str,
    continuation: bool = False,
    reason: bool = False,
) -> tuple[str, ...]:
    """Parse and validate the selected command after setup refreshes it."""
    setting, command = _agent_setting(repo, agent)
    try:
        words = shlex.split(command)
    except ValueError as error:
        raise ChittyError(f"invalid {setting}: {error}") from None
    if mode == "rebase" and "{prompt}" not in command:
        raise ChittyError("the rebase session needs {prompt} in agent_command")
    if ("{mode}" not in command or "{id}" not in command) and "{prompt}" not in command:
        raise ChittyError(f"{setting} must contain both {{mode}} and {{id}}, or {{prompt}}")
    prompt = ""
    if "{prompt}" in command:
        ticket = str(action.id)
        if reason:
            prompt = stop_reason_prompt()
        elif continuation:
            prompt = continuation_prompt(action.mode, ticket)
        elif mode == "rebase":
            prompt = guide(
                "rebase",
                ticket,
                directory=worktree if worktree.is_dir() else repo.root,
                workflow=repo.config.workflow,
            )
        elif repo.find(action.id).task.frontmatter.status == "error":
            prompt = guide(
                "repair",
                ticket,
                directory=worktree if worktree.is_dir() else repo.root,
                workflow=repo.config.workflow,
            )
        else:
            prompt = guide(
                mode,
                ticket,
                directory=worktree if worktree.is_dir() else repo.root,
                workflow=repo.config.workflow,
            )
    is_repair = repo.find(action.id).task.frontmatter.status == "error"
    command_mode = mode if mode == "rebase" else "repair" if is_repair else mode
    rendered = render_command(words, command_mode, str(action.id), prompt, repo.config.project)
    return _resolve_argv(repo, setting, rendered)


def _resolve_argv(repo: Repo, setting: str, rendered: tuple[str, ...]) -> tuple[str, ...]:
    first = rendered[0]
    if "/" in first and not Path(first).is_absolute():
        raise ChittyError(f"{setting} must use an absolute path when its first word contains '/'")
    executable = shutil.which(first)
    if executable is None:
        raise ChittyError(f"{setting} executable is not on PATH: {first}")
    # Resolve now: a relative PATH entry can point elsewhere after changing to the worktree.
    resolved = Path(executable)
    if not resolved.is_absolute():
        resolved = repo.root / resolved
    return (str(resolved.resolve()), *rendered[1:])


def _prepare_review(
    work_repo: Repo,
    worktree: Path,
    action: NextAction,
    main_branch: str,
    agent: str | None,
    project: str,
    environment: dict[str, str],
    log: BinaryIO,
) -> RunResult | None:
    """Rebase a review ticket onto main, or fail it back to its worker.

    The reviewer then sees exactly what would land. Returns the status change
    when the ticket fails here, so no review session is spent on it.
    """
    if blocked := _block_dirty_review(work_repo, worktree, action):
        return blocked
    try:
        conflicts = git.rebase_onto(worktree, main_branch)
    except KeyboardInterrupt:
        if git.rebase_in_progress(worktree):
            git.abort_rebase(worktree)
        raise RunInterrupted("rebase") from None
    if conflicts:
        listed = ", ".join(f"`{path}`" for path in conflicts)
        old_status = work_repo.find(action.id).task.frontmatter.status
        started = datetime.now(UTC)
        elapsed_start = time.monotonic()
        failure: str | None = None
        try:
            command = _agent_command(work_repo, action, agent, worktree=worktree, mode="rebase")
            _run_session(
                work_repo,
                action,
                agent,
                command,
                (),
                worktree,
                environment,
                False,
                "rebase",
                log,
                1,
            )
            if git.rebase_in_progress(worktree):
                raise ChittyError("rebase still in progress")
            if uncommitted := git.uncommitted_paths(worktree):
                raise ChittyError(", ".join(f"`{path}`" for path in uncommitted))
        except (RunInterrupted, KeyboardInterrupt):
            if git.rebase_in_progress(worktree):
                git.abort_rebase(worktree)
            raise RunInterrupted("rebase") from None
        except ChittyError as error:
            failure = str(error).splitlines()[0]
            if git.rebase_in_progress(worktree):
                git.abort_rebase(worktree)
            # Repo caches the current branch; during a stopped rebase it cached
            # detached HEAD, which is stale after abort restores the ticket branch.
            work_repo = Repo(worktree, work_repo.config)
        finally:
            try:
                status_after = work_repo.find(action.id).task.frontmatter.status
            except Exception:  # noqa: BLE001 - preserve the session outcome
                status_after = old_status
            _record_usage(
                project,
                {
                    "ticket": str(action.id),
                    "mode": "rebase",
                    "actor": actor(),
                    "started": started.isoformat().replace("+00:00", "Z"),
                    "seconds": round(time.monotonic() - elapsed_start, 3),
                    "status_before": "review",
                    "status_after": status_after,
                },
            )
        if failure is not None:
            return _fail_review(
                work_repo,
                action,
                "Review failed (integration): rebasing onto `main` conflicts in "
                f"{listed}; the rebase session failed: {failure}",
            )
    if refusal := review_refusal(worktree, main_branch, work_repo.config.protected_paths):
        return _fail_review(work_repo, action, f"Review failed (work): {refusal}")
    return None


def review_refusal(worktree: Path, main_branch: str, protected_paths: Sequence[str]) -> str | None:
    """Describe a forbidden branch change, if any."""
    if changed := _changed_config(worktree, main_branch):
        return (
            f"the branch changes `{changed}`; "
            "only `chitty init` on the main checkout may change it."
        )
    if _changed_agents_block(worktree, main_branch):
        return (
            "the branch changes Chitty's managed block in AGENTS.md; "
            "only chitty init on the main checkout may change it. Restore that block from main."
        )
    if changed := git.changed_files(worktree, main_branch, protected_paths):
        listed = ", ".join(f"`{path}`" for path in changed)
        return f"the branch changes protected files: {listed}. Restore them from `{main_branch}`."
    return None


def _block_dirty_review(work_repo: Repo, worktree: Path, action: NextAction) -> RunResult | None:
    if not (uncommitted := git.uncommitted_paths(worktree)):
        return None
    listed = ", ".join(f"`{path}`" for path in uncommitted)
    old_status = work_repo.find(action.id).task.frontmatter.status
    change = work_repo.edit(
        action.id,
        Edit(
            status="blocked",
            owner="human",
            note="Review blocked (work): the worktree has uncommitted changes: "
            f"{listed}. A human must resolve the files and decide when to resume.",
            skip_verdicts=True,
        ),
    )
    return RunResult(action, old_status, change.task.task.frontmatter.status)


def _changed_agents_block(worktree: Path, main_branch: str | None = None) -> bool:
    """Return whether the branch changes or damages the managed guide block."""
    if main_branch is None:
        main_branch = Repo.open(git.main_checkout(worktree)).main_branch()
    agents = worktree / AGENTS_FILE
    branch_text = agents.read_text() if agents.exists() else None
    main_text = git.file_at_merge_base(worktree, main_branch, "HEAD", AGENTS_FILE)
    if (branch_text is None) != (main_text is None):
        return True
    try:
        branch_block = managed_block(branch_text) if branch_text is not None else None
    except ManagedGuideError:
        return True
    try:
        main_block = managed_block(main_text) if main_text is not None else None
    except ManagedGuideError:
        main_block = None
    return branch_block != main_block


def _changed_config(worktree: Path, main_branch: str) -> str | None:
    """Return the Chitty config path when the merged branch changed it."""
    source = config_source(worktree)
    if source is None:
        # A deleted config has no current source to compare, but its path is
        # still present in main and must be reported as a branch change.
        return _main_config_path(worktree, main_branch)
    relative = source.relative_to(worktree)
    if source.name == CONFIG_NAME:
        result = subprocess.run(
            ["git", "diff", "--quiet", f"{main_branch}...HEAD", "--", str(relative)],
            cwd=worktree,
            check=False,
        )
        if result.returncode == 1:
            return str(relative)
        if result.returncode:
            raise ChittyError(f"cannot compare {relative} with `{main_branch}`")
        return None

    current = tomllib.loads(source.read_text()).get("tool", {}).get("chitty")
    try:
        main_text = run_git(worktree, "show", f"{main_branch}:{relative}")
    except ChittyError:
        return str(relative)
    main = tomllib.loads(main_text).get("tool", {}).get("chitty")
    return str(relative) if current != main else None


def _main_config_path(worktree: Path, main_branch: str) -> str | None:
    """Return the Chitty config path recorded in the integration tree."""
    try:
        run_git(worktree, "show", f"{main_branch}:{CONFIG_NAME}")
    except ChittyError:
        pass
    else:
        return CONFIG_NAME

    try:
        text = run_git(worktree, "show", f"{main_branch}:{PYPROJECT_NAME}")
        data = tomllib.loads(text)
    except (ChittyError, tomllib.TOMLDecodeError):
        return None
    tool = data.get("tool")
    return PYPROJECT_NAME if isinstance(tool, dict) and "chitty" in tool else None


def claim_edit() -> Edit:
    """Return the fixed edit used to claim a todo ticket."""
    return Edit(status="doing")


def fail_review_edit(note: str) -> Edit:
    """Return the fixed edit used when a review cannot proceed."""
    return Edit(status="doing", note=note, skip_verdicts=True)


def _fail_review(work_repo: Repo, action: NextAction, note: str) -> RunResult:
    """Move a review ticket to `doing` through `Repo.edit`, so escalation counts it."""
    change = work_repo.edit(action.id, fail_review_edit(note))
    return RunResult(action, "review", change.task.task.frontmatter.status)


def worktree_directory(kind: Literal["plan", "hotfix", "detached"], name: str) -> str:
    """Map a valid name to its worktree directory."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name):
        raise ChittyError(f"invalid worktree name: {name!r}")
    return f"{kind}-{name}"


def named_worktree(kind: Literal["plan", "hotfix"], name: str) -> tuple[str, str]:
    """Map a valid name to its branch and worktree directory."""
    return f"{kind}/{name}", worktree_directory(kind, name)


def _prepare_worktree(repo: Repo, worktree: Path) -> Path:
    if repo.config.setup:
        try:
            _setup(repo.config.setup, worktree, repo.config.command_timeout)
        except ChittyError as error:
            raise ChittyError(f"{error}; worktree: {worktree}") from error
    return worktree.resolve()


def create_worktree(
    repo: Repo, kind: Literal["task", "plan", "hotfix", "detached"], name: str, at: str | None
) -> Path:
    """Create or reuse a suitable worktree and run setup."""
    main_repo = Repo.open(git.main_checkout(repo.root))
    if kind != "detached" and (paths := git.uncommitted_paths(main_repo.root)):
        listed = ", ".join(f"`{path}`" for path in paths)
        print(
            f"warning: {listed} are uncommitted in the main checkout and "
            "will not be in the worktree",
            file=sys.stderr,
        )
    worktree_git(main_repo.root, "prune")
    if kind == "detached":
        directory = worktree_directory(kind, name)
        ref = at if at is not None else main_repo.main_branch()
        try:
            commit = run_git(
                repo.root, "rev-parse", "--verify", "--end-of-options", f"{ref}^{{commit}}"
            ).strip()
        except ChittyError as error:
            raise ChittyError(f"cannot resolve commit {ref!r}: {error}") from error
        worktree = main_repo.root / ".worktrees" / directory
        if worktree.exists() or worktree.is_symlink():
            listing = run_git(main_repo.root, "worktree", "list", "--porcelain", "-z")
            for record in listing.split("\0\0"):
                fields = record.split("\0")
                if f"worktree {worktree}" in fields:
                    if "detached" in fields and f"HEAD {commit}" in fields:
                        return _prepare_worktree(main_repo, worktree)
                    raise ChittyError(
                        f"worktree at {worktree} is not detached at {commit}; "
                        f"remove it with `git worktree remove --force {worktree}`"
                    )
            raise ChittyError(f"worktree directory already exists: {worktree}")
        worktree_git(main_repo.root, "add", "--detach", str(worktree), commit)
        return _prepare_worktree(main_repo, worktree)
    if kind != "task":
        branch, directory = named_worktree(kind, name)
        if git.has_local_branch(main_repo.root, branch):
            raise ChittyError(f"branch {branch} already exists")
        worktree = main_repo.root / ".worktrees" / directory
        worktree_git(
            main_repo.root,
            "add",
            "-b",
            branch,
            str(worktree),
            main_repo.main_branch(),
        )
        if kind == "plan":
            add_git_exclude(worktree, "/tmp/")
        return _prepare_worktree(main_repo, worktree)
    owner = actor()
    task_id = main_repo.resolve(name)
    stored = main_repo.find(task_id)
    if stored.archived:
        raise ChittyError(f"cannot create worktree for archived ticket {task_id}")
    status = stored.task.frontmatter.status
    if status in ("done", "dropped"):
        raise ChittyError(f"cannot create worktree for {task_id}: ticket is {status}")
    action = NextAction("review" if status == "review" else "work", task_id)
    with locks.run_lock(
        main_repo.root, str(task_id), actor=run_actor(str(uuid4())), mode=action.mode
    ):
        worktree = _worktree(main_repo.root, action, main_repo.main_branch())
        if action.mode == "review":
            _prepare_manual_review(main_repo, worktree, str(task_id))
        elif _rebase_work_worktree(
            worktree,
            task_id,
            main_repo.main_branch(),
            stop_on_conflict=not git.uncommitted_paths(worktree),
        ):
            raise ChittyError(
                f"rebase conflicts in {worktree}; run `git rebase --continue` or "
                f"`git rebase --abort` there, then run `chitty worktree task {task_id}` again"
            )
        if status in ("todo", "doing"):
            Repo(worktree, main_repo.config).edit(
                task_id,
                Edit(
                    status="doing" if status == "todo" else None,
                    owner=owner,
                    skip_verdicts=True,
                    skip_current_version=True,
                ),
            )
        path = _prepare_worktree(main_repo, worktree)
        if action.mode == "review":
            _check_manual_review(main_repo, path, str(task_id))
        return path


def _check_manual_review(repo: Repo, worktree: Path, task_id: str) -> None:
    def refuse(message: str) -> None:
        raise ChittyError(f"cannot prepare {task_id} for review: {message}; worktree: {worktree}")

    if command := repo.config.check:
        try:
            status = run_logged("check", command, worktree, repo.config.command_timeout)
        except FileNotFoundError:
            refuse(f"check command not found: {command}")
        except CommandTimedOut:
            refuse(
                f"check timed out after {repo.config.command_timeout} seconds; "
                "output in `.chitty/check.log`"
            )
        except KeyboardInterrupt:
            raise RunInterrupted("check") from None
        else:
            if status:
                refuse(f"check exited with status {status}; output in `.chitty/check.log`")
    if uncommitted := git.uncommitted_paths(worktree):
        refuse("uncommitted files: " + ", ".join(f"`{path}`" for path in uncommitted))


def _prepare_manual_review(repo: Repo, worktree: Path, task_id: str) -> None:
    def refuse(message: str) -> None:
        raise ChittyError(f"cannot prepare {task_id} for review: {message}; worktree: {worktree}")

    if uncommitted := git.uncommitted_paths(worktree):
        refuse("uncommitted files: " + ", ".join(f"`{path}`" for path in uncommitted))
    try:
        conflicts = git.rebase_onto(worktree, repo.main_branch())
    except KeyboardInterrupt:
        if git.rebase_in_progress(worktree):
            git.abort_rebase(worktree)
        raise RunInterrupted("rebase") from None
    if conflicts:
        git.abort_rebase(worktree)
        refuse("rebase conflicts in " + ", ".join(f"`{path}`" for path in conflicts))
    if refusal := review_refusal(worktree, repo.main_branch(), repo.config.protected_paths):
        refuse(refusal)


def _worktree(main_root: Path, action: NextAction, main_branch: str) -> Path:
    branch = str(action.id).lower()
    destination = main_root / ".worktrees" / branch
    # An unfinished operation needs a person, not a second worktree. Its own
    # `.git` file means a stray directory never reads the main checkout's state.
    if (destination / ".git").exists():
        if git.merge_in_progress(destination):
            raise ChittyError(
                f"{destination} has an unfinished merge; finish it or run `git merge --abort` there"
            )
        if git.rebase_in_progress(destination):
            raise ChittyError(
                f"{destination} has an unfinished rebase; finish it or run "
                "`git rebase --abort` there"
            )
    existing = git.worktree_for_branch(main_root, branch)
    if existing is not None:
        if existing.resolve() == main_root.resolve():
            raise ChittyError(f"branch {branch} is checked out in the main checkout")
        if git.merge_in_progress(existing):
            raise ChittyError(
                f"{existing} has an unfinished merge; finish it or run `git merge --abort` there"
            )
        if git.rebase_in_progress(existing):
            raise ChittyError(
                f"{existing} has an unfinished rebase; finish it or run `git rebase --abort` there"
            )
        return existing.resolve()
    if git.has_local_branch(main_root, branch):
        worktree_git(main_root, "add", str(destination), branch)
    else:
        worktree_git(main_root, "add", "-b", branch, str(destination), main_branch)
    return destination


def land_branch(repo: Repo) -> str:
    """Land code-changing task and hotfix branches, or delegate ticket-only landing."""
    repo.main_branch()
    root = repo.root
    branch = git.current_branch(root)
    if branch and branch.startswith("hotfix/"):
        main_repo = Repo.open(git.main_checkout(root))
        setup, check = _landing_commands(main_repo)
        with locks.landing_lock(main_repo.root):
            _land_code_locked(main_repo, root, branch, branch, None, setup, check)
        return branch
    if branch and branch.startswith("plan/"):
        main_root = git.main_checkout(root)
        with locks.landing_lock(main_root):
            result = land(repo)
            if not branch.startswith("plan/loop-"):
                _remove_landed_worktree(main_root, root, branch, branch)
        return result
    prefixes = {prefix for context in repo.contexts() for prefix in context.prefixes}
    task_id = ticket_branch_id(prefixes, branch) if branch is not None else None
    if task_id is None:
        return land(repo)
    paths = git.changed_paths(root, repo.main_branch(), "HEAD")
    if all(is_ticket_path(path) for path in paths):
        return land(repo)
    main_repo = Repo.open(git.main_checkout(root))
    status = main_repo.find(task_id).task.frontmatter.status
    if status != "done":
        raise ChittyError(f"cannot land {task_id}: ticket is {status}")
    setup, check = _landing_commands(main_repo)
    if not _land(main_repo, root, NextAction("review", task_id), setup, check):
        raise ChittyError(f"cannot land {task_id}")
    return str(task_id)


def _landing_commands(main_repo: Repo) -> tuple[str, str]:
    setup = main_repo.config.setup
    check = main_repo.config.check
    if not setup:
        raise ChittyError("cannot land: setup is not configured")
    if not check:
        raise ChittyError("cannot land: check is not configured")
    return setup, landing_command(check, main_repo.config.landing_check)


def _land(main_repo: Repo, worktree: Path, action: NextAction, setup: str, check: str) -> bool:
    """Serialize landing operations that mutate the shared main branch."""
    with locks.landing_lock(main_repo.root):
        return _land_locked(main_repo, worktree, action, setup, check)


def _renumber_and_fast_forward(main_repo: Repo, worktree: Path, branch: str) -> None:
    result = Repo(worktree, main_repo.config).renumber_provisional()
    for change in result.changes:
        old = change.task.task.frontmatter.moved_from
        assert old is not None
        print(f"renumbered {old} -> {change.task.id}")
    for message in result.skipped:
        print(f"not renumbered {message}", file=sys.stderr)
    paths = git.changed_paths(main_repo.root, "HEAD", branch)
    git.fast_forward(main_repo.root, branch)
    from chitty.request_tracking import record_changed_tickets

    record_changed_tickets(main_repo.root, paths)


def _land_locked(
    main_repo: Repo, worktree: Path, action: NextAction, setup: str, check: str
) -> bool:
    """Land a completed ticket and remove its linked worktree."""
    main_root = main_repo.root
    branch = str(action.id).lower()
    # A prior run or a reviewer may already have removed this ticket entirely.
    if not git.has_local_branch(main_root, branch) and not worktree.exists():
        return True
    status = Repo.open(main_root).find(action.id).task.frontmatter.status
    if status != "done":
        print(f"not landing {action.id}: it is {status}", file=sys.stderr)
        return False
    return _land_code_locked(main_repo, worktree, branch, str(action.id), action.id, setup, check)


def _land_code_locked(
    main_repo: Repo,
    worktree: Path,
    branch: str,
    label: str,
    ticket: TaskId | None,
    setup: str,
    check: str,
) -> bool:
    main_root = main_repo.root
    main_branch = main_repo.main_branch()
    if git.current_branch(main_root) != main_branch:
        raise ChittyError(f"the main checkout must be on branch {main_branch} to land {label}")
    with locks.main_checkout_lock(main_root):
        git.require_clean_tracked(main_root)
    # A session may have landed its own ticket before returning.
    if ticket is not None and not worktree.exists():
        return True
    if uncommitted := git.uncommitted_paths(worktree):
        listed = ", ".join(f"`{path}`" for path in uncommitted)
        raise ChittyError(f"cannot land {label}; its worktree has uncommitted changes: {listed}")
    if ticket is not None and (changed := _changed_config(worktree, main_branch)):
        raise ChittyError(
            f"cannot land {label}; the branch changes `{changed}`; "
            "only `chitty init` on the main checkout may change it"
        )
    if _changed_agents_block(worktree, main_branch):
        raise ChittyError(
            f"cannot land {label}; the branch changes Chitty's managed block in AGENTS.md"
        )
    if ticket is None and git.is_ancestor(worktree, "HEAD", main_branch):
        raise ChittyError(f"cannot land {label}; branch has no commits ahead of {main_branch}")
    _land_code_attempts(main_repo, worktree, branch, label, ticket, setup, check)
    _remove_landed_worktree(main_root, worktree, branch, label)
    try:
        _setup(setup, main_root, main_repo.config.command_timeout)
    except ChittyError as error:
        raise MainSetupFailed(
            f"{label} landed, but setup in main checkout `{main_root}` failed: {error}; "
            f"output in `{main_root / '.chitty/check.log'}`"
        ) from error
    return True


def _remove_landed_worktree(main_root: Path, worktree: Path, branch: str, label: str) -> None:
    try:
        git.remove_worktree(main_root, worktree)
        git.delete_branch(main_root, branch)
    except ChittyError as error:
        kept = (
            f"worktree {worktree} and branch {branch}" if worktree.exists() else f"branch {branch}"
        )
        print(
            f"kept {kept} after landing {label}: {' '.join(str(error).splitlines())}",
            file=sys.stderr,
        )


def _land_code_attempts(
    main_repo: Repo,
    worktree: Path,
    branch: str,
    label: str,
    ticket: TaskId | None,
    setup: str,
    check: str,
) -> None:
    main_root = main_repo.root
    main_branch = main_repo.main_branch()
    ticket_directories = (
        [
            PurePosixPath(context.directory.relative_to(main_repo.root).as_posix())
            for context in main_repo.discovered_contexts()
        ]
        if ticket is not None
        else []
    )
    quick_attempts = 0
    for attempt in range(LANDING_ATTEMPTS):
        try:
            conflicts = git.rebase_onto(worktree, main_branch)
        except KeyboardInterrupt:
            if git.rebase_in_progress(worktree):
                git.abort_rebase(worktree)
            raise RunInterrupted("rebase") from None
        if conflicts:
            git.abort_rebase(worktree)
            listed = ", ".join(f"`{path}`" for path in conflicts)
            raise ChittyError(
                f"cannot land {label}; rebasing onto `{main_branch}` conflicts in {listed}"
            )
        if ticket is not None:
            git.add_task_trailers(worktree, main_branch, branch, ticket)
            git.squash_bookkeeping(worktree, main_branch, branch, ticket, ticket_directories)
        if ticket is not None and (changed := _changed_config(worktree, main_branch)):
            raise ChittyError(
                f"cannot land {label}; the merged branch changes `{changed}`; "
                "only `chitty init` on the main checkout may change it"
            )
        if changed := git.changed_files(worktree, main_branch, main_repo.config.protected_paths):
            listed = ", ".join(f"`{path}`" for path in changed)
            raise ChittyError(f"cannot land {label}; the branch changes protected files: {listed}")
        _setup(setup, worktree, main_repo.config.command_timeout)
        _landing_check(check, worktree, main_repo.config.command_timeout)
        try:
            with locks.main_checkout_lock(main_root):
                git.require_clean_tracked(main_root)
                _renumber_and_fast_forward(main_repo, worktree, branch)
        except ChittyError:
            if not git.is_ancestor(main_root, main_branch, branch):
                while quick_attempts < QUICK_LANDING_ATTEMPTS:
                    base = git.merge_base(main_root, branch, main_branch)
                    paths = [str(path) for path in git.changed_paths(main_root, base, main_branch)]
                    if not _only_ticket_paths(paths):
                        break
                    quick_attempts += 1
                    try:
                        conflicts = git.rebase_onto(worktree, main_branch)
                    except KeyboardInterrupt:
                        if git.rebase_in_progress(worktree):
                            git.abort_rebase(worktree)
                        raise RunInterrupted("rebase") from None
                    if conflicts:
                        git.abort_rebase(worktree)
                        listed = ", ".join(f"`{path}`" for path in conflicts)
                        raise ChittyError(
                            f"cannot land {label}; rebasing onto `{main_branch}` "
                            f"conflicts in {listed}"
                        )
                    try:
                        with locks.main_checkout_lock(main_root):
                            git.require_clean_tracked(main_root)
                            _renumber_and_fast_forward(main_repo, worktree, branch)
                    except ChittyError:
                        if not git.is_ancestor(main_root, main_branch, branch):
                            continue
                        raise
                    break
                else:
                    base = git.merge_base(main_root, branch, main_branch)
                    paths = [str(path) for path in git.changed_paths(main_root, base, main_branch)]
                    if not _only_ticket_paths(paths):
                        if attempt + 1 < LANDING_ATTEMPTS:
                            continue
                        raise ChittyError(
                            f"main moved during each of the {LANDING_ATTEMPTS} landing attempts"
                        ) from None
                    raise ChittyError(
                        f"main moved during each of the {QUICK_LANDING_ATTEMPTS} "
                        "quick landing attempts"
                    ) from None
                if git.is_ancestor(main_root, main_branch, branch):
                    break
                if quick_attempts < QUICK_LANDING_ATTEMPTS and attempt + 1 < LANDING_ATTEMPTS:
                    continue
                if quick_attempts == QUICK_LANDING_ATTEMPTS:
                    raise ChittyError(
                        f"main moved during each of the {QUICK_LANDING_ATTEMPTS} "
                        "quick landing attempts"
                    ) from None
                if attempt + 1 < LANDING_ATTEMPTS:
                    continue
                raise ChittyError(
                    f"main moved during each of the {LANDING_ATTEMPTS} landing attempts"
                ) from None
            raise
        break


def _landing_check(command: str, worktree: Path, timeout: int) -> None:
    """Run landing validation without changing the ticket on failure."""
    try:
        returncode = run_logged("landing check", command, worktree, timeout)
    except FileNotFoundError:
        raise ChittyError(f"landing check command not found: {command}") from None
    except KeyboardInterrupt:
        raise RunInterrupted("check") from None
    if returncode:
        raise LandingCheckFailed(
            f"landing check exited with status {returncode}; output in `.chitty/check.log`"
        )


def _setup(command: str, worktree: Path, timeout: int) -> None:
    try:
        returncode = run_logged("setup", command, worktree, timeout)
    except FileNotFoundError:
        raise ChittyError(f"setup command not found: {command}") from None
    except KeyboardInterrupt:
        raise RunInterrupted("setup") from None
    if returncode:
        raise ChittyError(f"setup exited with status {returncode}; output in `.chitty/check.log`")


def _runner_error_note(
    phase: str, error: str, worktree: Path, log_path: Path, model: str | None
) -> str:
    """Put the first error line in the heading and any remaining output in a fence."""
    lines = error.splitlines() or [""]
    note = f"Runner error ({phase}): {lines[0]}\n\nWorktree: `{worktree}`\n\nLog: `{log_path}`"
    if model is not None:
        note += f"\n\nModel: {model}"
    if any(line.strip() for line in lines[1:]):
        note += "\n\nError output:\n\n" + code_block("\n".join(lines[1:]))
    retry = (
        "Retry: fix the cause, then `chitty run --errors` retries the landing without an agent."
        if phase == "landing"
        else ERROR_RETRY
    )
    return note + "\n\n" + retry


def _record_ticket_error(
    branch_repo: Repo,
    action: NextAction,
    phase: str,
    error: ChittyError,
    log_path: Path,
    context: dict[str, Any],
) -> RunResult:
    """Persist a recoverable runner failure on the ticket branch."""
    worktree = branch_repo.root
    if not worktree.exists():
        raise ChittyError(
            f"cannot record runner error for {action.id}: worktree {worktree} is gone; "
            f"original error: {error}"
        )
    old_status = branch_repo.find(action.id).task.frontmatter.status
    note = _runner_error_note(
        phase, str(error), worktree, log_path, context.get("model") if phase == "agent" else None
    )
    try:
        change = branch_repo.edit(
            action.id,
            Edit(
                status="error",
                note=note,
                skip_verdicts=True,
                skip_current_version=True,
            ),
        )
    except ChittyError as handoff_error:
        raise ChittyError(
            f"cannot record runner error for {action.id}: {handoff_error}; original error: {error}"
        ) from handoff_error
    context["phase"] = phase
    report_error(
        branch_repo, f"{action.id} moved to error ({phase}): {str(error).splitlines()[0]}", context
    )
    return RunResult(action, old_status, change.task.task.frontmatter.status)


def display_path(path: Path, main_root: Path) -> str:
    if ".." in path.parts:
        return str(path)
    return str(path.relative_to(main_root)) if path.is_relative_to(main_root) else str(path)


def main_check_failure_message(reason: str, check_log: str, run_log: Path, output: str) -> str:
    message = f"main fails the check ({reason}; output in `{check_log}`, saved in `{run_log}`)"
    lines = output.splitlines()
    return message + "\n\n" + "\n".join(lines[-MAIN_CHECK_TAIL_LINES:]) if lines else message


def _file_main_check_failure(repo: Repo, command: str, detail: str) -> TaskId:
    description = (
        f"Check command:\n\n{code_block(command)}\n\n{code_block(detail)}\n\n"
        "Fix the cause without lowering thresholds, changing saved coverage records, "
        "or skipping or deleting tests."
    )
    with locks.main_checkout_lock(repo.root):
        repo = Repo.open(repo.root)
        for stored in (
            task for context in repo.contexts() for task in repo.tasks(context, "active")
        ):
            fm = stored.task.frontmatter
            if (
                not stored.archived
                and fm.status not in {"done", "dropped"}
                and "main-check-failed" in fm.labels
            ):
                repo.edit(stored.id, Edit(note=description))
                return stored.id
        priority = repo.config.priority_names[0]
        fields: dict[str, Any] = {"labels": ["main-check-failed", "bug"], "status": "todo"}
        if priority:
            fields["priority"] = priority
        change = repo.add(
            repo.context(repo.config.default_context),
            "`main` fails the check",
            description,
            [],
            fields,
            datetime.now(UTC).date(),
        )
        return change.task.id


def _run_check(
    branch_repo: Repo,
    main_root: Path,
    action: NextAction,
    command: str,
    selected_status: str,
    timeout: int,
    log: BinaryIO,
    run_log_path: Path,
    context: dict[str, Any],
) -> RunResult | None:
    """Validate the prepared worktree before spending an agent or review session."""
    title = branch_repo.find(action.id).task.frontmatter.title
    print(
        f"{action.id} ({title}): running check in {display_path(branch_repo.root, main_root)}...",
        file=sys.stderr,
    )
    uncommitted = git.uncommitted_paths(branch_repo.root)
    timed_out = False
    try:
        returncode = run_logged("check", command, branch_repo.root, timeout)
    except CommandTimedOut:
        timed_out = True
        reason = f"check timed out after {timeout} seconds"
    except FileNotFoundError:
        output = f"check command not found: {command}"
        return _handle_check_failure(
            branch_repo,
            action,
            output,
            run_log_path,
            context,
            uncommitted,
            exited=False,
            selected_status=selected_status,
        )
    except KeyboardInterrupt:
        raise RunInterrupted("check") from None
    else:
        if returncode == 0:
            return None
        reason = f"check exited with status {returncode}"
    detail = f"{reason}; output in `.chitty/check.log`"
    if uncommitted and not timed_out:
        listed = ", ".join(f"`{path}`" for path in uncommitted)
        detail += f"; the worktree had uncommitted changes before the check: {listed}"
    if (
        not uncommitted
        and action.mode == "work"
        and selected_status == "todo"
        and "main-check-failed" not in branch_repo.find(action.id).task.frontmatter.labels
        and not _branch_has_work(branch_repo.root, branch_repo.main_branch())
    ):
        raw_bytes = (branch_repo.root / RUN_LOG).read_bytes()
        log.write(raw_bytes)
        log.flush()
        check_log = display_path(branch_repo.root / RUN_LOG, main_root)
        branch_repo.edit(
            action.id,
            Edit(
                status="todo",
                note=(
                    f"Not started: `main` fails the check: {reason}; "
                    f"output in `{check_log}` (saved in `{run_log_path}`)"
                ),
                skip_verdicts=True,
                skip_current_version=True,
            ),
        )
        message = main_check_failure_message(
            reason, check_log, run_log_path, raw_bytes.decode("utf-8", errors="replace")
        )
        main_repo = Repo.open(main_root)
        fix_id = _file_main_check_failure(main_repo, command, message)
        report_error(main_repo, message, context)
        print(f"{message}\n\nFix ticket: {fix_id}", file=sys.stderr)
        return RunResult(action, selected_status, "todo")
    return _handle_check_failure(
        branch_repo,
        action,
        detail,
        run_log_path,
        context,
        uncommitted,
        exited=True,
        selected_status=selected_status,
    )


def _handle_check_failure(
    branch_repo: Repo,
    action: NextAction,
    detail: str,
    run_log_path: Path,
    context: dict[str, Any],
    uncommitted: Sequence[str],
    *,
    exited: bool,
    selected_status: str,
) -> RunResult | None:
    """Start the agent on an unfinished work ticket whose check exited non-zero."""
    if (
        action.mode == "work"
        and exited
        and (
            selected_status in {"doing", "error"}
            or (
                selected_status == "todo"
                and (
                    "main-check-failed" in branch_repo.find(action.id).task.frontmatter.labels
                    or _has_work([PurePosixPath(path) for path in uncommitted])
                    or _branch_has_work(branch_repo.root, branch_repo.main_branch())
                )
            )
        )
    ):
        branch_repo.edit(
            action.id,
            Edit(note=f"Check failed before this session: {detail}", skip_verdicts=True),
        )
        return None
    return _record_ticket_error(
        branch_repo, action, "check", ChittyError(detail), run_log_path, context
    )
