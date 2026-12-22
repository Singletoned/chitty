"""Land ticket-only planning branches."""

import subprocess
from collections.abc import Sequence
from pathlib import PurePosixPath

from chitty import git, ids, locks, model
from chitty.check import check, errors
from chitty.config import CONTEXT_NAME_RE, RESERVED_CONTEXT_NAMES
from chitty.errors import ChittyError
from chitty.planning import check_record_targets, plan_directory, rename_records
from chitty.request_tracking import record_changed_tickets
from chitty.store import Repo

LAND_SUBJECT_ID_LIMIT = 5


def land_message(ticket_ids: Sequence[str], subjects: Sequence[str]) -> str:
    ordered = sorted(ticket_ids)
    subject = "chitty: plan " + ", ".join(ordered[:LAND_SUBJECT_ID_LIMIT])
    if len(ordered) > LAND_SUBJECT_ID_LIMIT:
        subject += f" and {len(ordered) - LAND_SUBJECT_ID_LIMIT} more"
    body = "\n".join(dict.fromkeys(subjects))
    return subject + "\n\n" + body if body else subject


def is_ticket_path(path: PurePosixPath) -> bool:
    parts = path.parts
    return (
        len(parts) >= 3
        and parts[0] == "chitty"
        and CONTEXT_NAME_RE.fullmatch(parts[1]) is not None
        and parts[1] not in RESERVED_CONTEXT_NAMES
    )


def _ticket_id(path: PurePosixPath) -> str:
    if not is_ticket_path(path):
        raise ChittyError(f"not a ticket file: `{path}`")
    try:
        task_id, _ = ids.parse_filename(path.name)
    except ids.IdError as error:
        raise ChittyError(f"not a ticket file: `{path}`") from error
    return str(task_id)


def _check_ticket_branch_paths(repo: Repo, base: str, task_id: ids.TaskId) -> None:
    root = repo.root
    base_files = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "-z", base],
        cwd=root,
        check=True,
        capture_output=True,
    ).stdout.split(b"\0")
    base_ids: set[str] = set()
    for name in base_files:
        if name:
            try:
                base_ids.add(_ticket_id(PurePosixPath(name.decode())))
            except ChittyError:
                pass
    other: list[str] = []
    for path in git.changed_paths(root, base, "HEAD"):
        try:
            changed_id = _ticket_id(path)
        except ChittyError:
            other.append(str(path))
            continue
        if changed_id == str(task_id):
            continue
        file = root / path
        parsed_id, _ = ids.parse_filename(path.name)
        if isinstance(parsed_id.number, str) and changed_id not in base_ids and file.is_file():
            task = model.parse(file.read_text())
            if task.frontmatter.provisional and str(task_id) in task.frontmatter.depends_on:
                continue
        other.append(str(path))
    if other:
        raise ChittyError(f"changes outside {task_id}: {', '.join(other)}")


def land(repo: Repo) -> str:
    root = repo.root
    branch = git.current_branch(root)
    prefixes = {prefix for context in repo.contexts() for prefix in context.prefixes}
    task_id = ids.ticket_branch_id(prefixes, branch) if branch is not None else None
    if branch is None or (task_id is None and not branch.startswith("plan/")):
        raise ChittyError("landing requires a plan/ or ticket branch")
    if dirty := git.uncommitted_paths(root):
        raise ChittyError(f"uncommitted changes: {', '.join(dirty)}")
    tip = git.ref_commit(root, "HEAD")
    if tip is None:
        raise ChittyError("branch has no HEAD commit")
    main = repo.main_branch()
    main_root = git.main_checkout(root)
    with locks.main_checkout_lock(main_root):
        base = git.ref_commit(root, main)
        if base is None:
            raise ChittyError(f"branch `{main}` does not exist")
        paths = git.changed_paths(root, base, "HEAD")
        if not paths:
            raise ChittyError("branch has no ticket changes")
        if task_id is None:
            for path in paths:
                try:
                    _ticket_id(path)
                except ChittyError as error:
                    raise ChittyError(
                        f"{error}; `plan/` branches land ticket files only: put other changes "
                        "on a `chitty worktree hotfix <name>` branch"
                    ) from error
        landed = False
        try:
            conflicts = git.rebase_onto(root, base)
            if conflicts:
                git.abort_rebase(root)
                raise ChittyError(f"rebase conflicts: {', '.join(conflicts)}")
            if task_id is not None:
                _check_ticket_branch_paths(repo, base, task_id)
            subjects = [
                commit.message.split("\n", 1)[0] for commit in git.branch_commits(root, base)
            ]
            result = repo.renumber_provisional()
            mapping: dict[str, str] = {}
            for change in result.changes:
                old = change.task.task.frontmatter.moved_from
                assert old is not None
                mapping[old] = str(change.task.id)
            directory = plan_directory(main_root)
            check_record_targets(directory, mapping)
            if result.skipped:
                raise ChittyError(
                    f"provisional tickets not renumbered: {', '.join(result.skipped)}"
                )
            subprocess.run(
                ["git", "reset", "--soft", base], cwd=root, check=True, capture_output=True
            )
            add_paths = ["chitty"] if task_id is None else ["."]
            subprocess.run(
                ["git", "add", "-A", "--", *add_paths], cwd=root, check=True, capture_output=True
            )
            diff = subprocess.run(
                ["git", "diff", "--cached", "--no-renames", "--name-only", "-z"],
                cwd=root,
                check=True,
                capture_output=True,
            ).stdout
            changed = [PurePosixPath(path.decode()) for path in diff.split(b"\0") if path]
            if not changed:
                raise ChittyError("branch has no ticket changes after rebasing")
            if task_id is not None:
                current = [root / path for path in changed if (root / path).is_file()]
                if not current:
                    raise ChittyError(f"no current ticket file for {task_id}")
                if blocking := errors(check(repo, repo.discovered_contexts(), current)):
                    raise ChittyError("ticket check failed:\n" + "\n".join(map(str, blocking)))
            ticket_ids = sorted({_ticket_id(path) for path in changed})
            subprocess.run(
                ["git", "commit", "--quiet", "-m", land_message(ticket_ids, subjects)],
                cwd=root,
                check=True,
                capture_output=True,
            )
            if git.current_branch(main_root) != main:
                raise ChittyError(f"the main checkout must be on branch {main}")
            git.require_clean_tracked(main_root)
            git.fast_forward(main_root, branch)
            landed = True
            for old, new in mapping.items():
                print(f"renumbered {old} -> {new}")
            record_changed_tickets(main_root, changed)
            rename_records(directory, mapping)
        except BaseException:
            if not landed:
                subprocess.run(
                    ["git", "reset", "--hard", tip], cwd=root, check=True, capture_output=True
                )
                subprocess.run(["git", "clean", "-fd"], cwd=root, check=True, capture_output=True)
            raise
    return git.ref_commit(root, "HEAD") or ""
