"""Make a deterministic, ticket-free copy of a linear target history."""

import os
import subprocess
import tempfile
from pathlib import Path

from chitty.commands import run_git
from chitty.errors import ChittyError
from chitty.store import GUIDE_BEGIN, GUIDE_END


def strip_additions(path: str, text: str) -> str | None:
    if path == "AGENTS.md":
        start = text.find(GUIDE_BEGIN)
        if start >= 0:
            end = text.find(GUIDE_END, start)
            if end < 0:
                raise ChittyError("invalid Chitty guide markers in AGENTS.md")
            end += len(GUIDE_END)
            if text[end : end + 1] == "\n":
                end += 1
            if start and text[start - 1] == "\n":
                start -= 1
            text = text[:start] + text[end:]
    elif path == ".gitignore":
        text = "".join(
            line for line in text.splitlines(keepends=True) if line.rstrip("\n") != ".worktrees/"
        )
    return text or None


def _git(
    root: Path, args: list[str], data: bytes | None = None, env: dict[str, str] | None = None
) -> bytes:
    result = subprocess.run(
        ["git", *args], cwd=root, input=data, capture_output=True, env=env, check=False
    )
    if result.returncode:
        raise ChittyError(result.stderr.decode(errors="replace").strip())
    return result.stdout


def _tree(root: Path, commit: str, env: dict[str, str]) -> str:
    _git(root, ["read-tree", commit], env=env)
    entries = _git(root, ["ls-files", "--stage", "-z"], env=env).split(b"\0")
    paths: dict[bytes, tuple[bytes, bytes]] = {}
    for entry in entries:
        if entry:
            meta, path = entry.split(b"\t", 1)
            mode, oid, _ = meta.split(b" ")
            paths[path] = (mode, oid)
    removals = [p for p in paths if p == b"chitty.toml" or p.startswith(b"chitty/")]
    agents_removed = False
    for path in (b"AGENTS.md", b".gitignore"):
        if path not in paths:
            continue
        mode, oid = paths[path]
        if mode not in (b"100644", b"100755"):
            continue
        original = _git(root, ["cat-file", "blob", oid.decode()])
        stripped = strip_additions(path.decode(), original.decode("utf-8"))
        if stripped is None:
            removals.append(path)
            if path == b"AGENTS.md":
                agents_removed = True
        elif stripped.encode() != original:
            new_oid = _git(root, ["hash-object", "-w", "--stdin"], stripped.encode()).strip()
            _git(
                root,
                ["update-index", "--cacheinfo", mode.decode(), new_oid.decode(), path.decode()],
                env=env,
            )
    if agents_removed and b"CLAUDE.md" in paths:
        mode, oid = paths[b"CLAUDE.md"]
        if mode == b"120000" and _git(root, ["cat-file", "blob", oid.decode()]) == b"AGENTS.md":
            removals.append(b"CLAUDE.md")
    if removals:
        _git(
            root,
            ["update-index", "--force-remove", "-z", "--stdin"],
            b"\0".join(removals) + b"\0",
            env,
        )
    return _git(root, ["write-tree"], env=env).decode().strip()


def stripped_copy(root: Path, target: str, base: str) -> str:
    commits = run_git(
        root, "rev-list", "--reverse", "--topo-order", target, "--not", base
    ).splitlines()
    parents: dict[str, str] = {}
    for commit in commits:
        fields = run_git(root, "rev-list", "--parents", "-n", "1", commit).split()
        if len(fields) != 2:
            raise ChittyError(f"cannot rewrite merge commit or root commit {commit}")
        parents[commit] = fields[1]
    rewritten: dict[str, str] = {}
    with tempfile.TemporaryDirectory() as directory:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(directory) / "index")}
        for commit in commits:
            parent = rewritten.get(parents[commit], parents[commit])
            tree = _tree(root, commit, env)
            if tree == run_git(root, "rev-parse", f"{parent}^{{tree}}").strip():
                rewritten[commit] = parent
                continue
            raw = _git(root, ["cat-file", "commit", commit])
            headers, message = raw.split(b"\n\n", 1)
            lines = headers.split(b"\n")
            lines[0] = b"tree " + tree.encode()
            lines[1] = b"parent " + parent.encode()
            new = b"\n".join(lines) + b"\n\n" + message
            rewritten[commit] = (
                _git(root, ["hash-object", "-t", "commit", "-w", "--stdin"], new).decode().strip()
            )
    return rewritten.get(target, target)
