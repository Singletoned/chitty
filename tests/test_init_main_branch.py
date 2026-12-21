import subprocess
import tomllib
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from chitty.store import default_branch_choice
from tests.conftest import CliRepo

branches = st.sampled_from(["main", "master", "trunk", "feature/x", "gone"])


@given(
    origin_head=st.one_of(st.none(), branches),
    current=st.one_of(st.none(), branches),
    local=st.sets(branches),
    origin=st.sets(branches),
)
def test_default_branch_choice(origin_head, current, local, origin):
    candidates = [
        origin_head if origin_head in origin else None,
        current if current in ("main", "master") else None,
        "main" if "main" in local | origin else None,
        "master" if "master" in local | origin else None,
        current,
    ]
    assert default_branch_choice(origin_head, current, local, origin) == next(
        (candidate for candidate in candidates if candidate is not None), None
    )


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True)


@pytest.mark.parametrize(
    ("local_main", "origin_head", "origin_branches", "expected"),
    [
        (True, None, (), None),
        (False, "trunk", ("trunk",), "trunk"),
        (True, "gone", (), None),
        (False, None, ("master",), "master"),
    ],
)
def test_init_on_feature_branch(
    cli: CliRepo,
    monkeypatch: pytest.MonkeyPatch,
    local_main: bool,
    origin_head: str | None,
    origin_branches: tuple[str, ...],
    expected: str | None,
):
    root = cli.tmp / "fresh"
    root.mkdir()
    git(root, "init", "-b", "feature/x")
    git(
        root,
        "-c",
        "user.name=Test",
        "-c",
        "user.email=test@example.com",
        "commit",
        "--allow-empty",
        "-m",
        "base",
    )
    if local_main:
        git(root, "branch", "main")
    for branch in origin_branches:
        git(root, "update-ref", f"refs/remotes/origin/{branch}", "HEAD")
    if origin_head:
        git(root, "symbolic-ref", "refs/remotes/origin/HEAD", f"refs/remotes/origin/{origin_head}")
    monkeypatch.chdir(root)
    cli.run("init")
    assert tomllib.loads((root / "chitty.toml").read_text()).get("main_branch") == expected
