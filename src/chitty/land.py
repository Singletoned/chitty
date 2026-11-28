"""Land ticket-only planning branches."""

import subprocess
from pathlib import PurePosixPath

from chitty import git, ids, locks
from chitty.check import check, errors
from chitty.errors import ChittyError
from chitty.store import Repo


def _ticket_id(path: PurePosixPath, repo: Repo) -> str:
    if len(path.parts) < 3 or path.parts[0] != "chitty" or path.parts[1] not in repo.config.contexts:
        raise ChittyError(f"not a ticket file: `{path}`")
    try:
        task_id, _ = ids.parse_filename(path.name)
    except ids.IdError as error:
        raise ChittyError(f"not a ticket file: `{path}`") from error
    return str(task_id)


def land(repo: Repo) -> str:
    root = repo.root
    branch = git.current_branch(root)
    task_id = None
    if branch is not None and branch.startswith("task-"):
        task_id = ids.TaskId.parse(branch)
    elif branch is None or not branch.startswith("plan/"):
        raise ChittyError("landing requires a plan/ or task- branch")
    if dirty := git.uncommitted_paths(root):
        raise ChittyError(f"uncommitted changes: {', '.join(dirty)}")
    main = repo.config.main_branch
    base = git.ref_commit(root, main)
    if base is None:
        raise ChittyError(f"branch `{main}` does not exist")
    paths = git.changed_paths(root, base, "HEAD")
    if not paths:
        raise ChittyError("branch has no ticket changes")
    if task_id is None:
        for path in paths:
            _ticket_id(path, repo)
    conflicts = git.rebase_onto(root, base)
    if conflicts:
        git.abort_rebase(root)
        raise ChittyError(f"rebase conflicts: {', '.join(conflicts)}")
    result = repo.renumber_provisional()
    if result.skipped:
        raise ChittyError(f"provisional tickets not renumbered: {', '.join(result.skipped)}")
    subprocess.run(["git", "reset", "--soft", base], cwd=root, check=True, capture_output=True)
    add_paths = ["chitty"] if task_id is None else ["."]
    subprocess.run(["git", "add", "-A", "--", *add_paths], cwd=root, check=True, capture_output=True)
    diff = subprocess.run(
        ["git", "diff", "--cached", "--no-renames", "--name-only", "-z"],
        cwd=root, check=True, capture_output=True,
    ).stdout
    changed = [PurePosixPath(path.decode()) for path in diff.split(b"\0") if path]
    if not changed:
        raise ChittyError("branch has no ticket changes after rebasing")
    if task_id is not None:
        other: list[str] = []
        for path in changed:
            try:
                matches = _ticket_id(path, repo) == str(task_id)
            except ChittyError:
                matches = False
            if not matches:
                other.append(str(path))
        if other:
            raise ChittyError(f"changes outside {task_id}: {', '.join(other)}")
        current = [root / path for path in changed if (root / path).is_file()]
        if not current:
            raise ChittyError(f"no current ticket file for {task_id}")
        if blocking := errors(check(repo, repo.discovered_contexts(), current)):
            raise ChittyError("ticket check failed:\n" + "\n".join(map(str, blocking)))
    ticket_ids = sorted({_ticket_id(path, repo) for path in changed})
    subprocess.run(
        ["git", "commit", "--quiet", "-m", f"chitty: plan {', '.join(ticket_ids)}"],
        cwd=root, check=True, capture_output=True,
    )
    main_root = git.main_checkout(root)
    with locks.main_checkout_lock(main_root):
        if git.current_branch(main_root) != main:
            raise ChittyError(f"the main checkout must be on branch {main}")
        git.require_clean(main_root)
        git.fast_forward(main_root, branch)
    return git.ref_commit(root, "HEAD") or ""
