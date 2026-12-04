import re
from typing import Literal

import pytest
from hypothesis import example, given
from hypothesis import strategies as st

from chitty.errors import ChittyError
from chitty.run import named_worktree, worktree_directory


@given(kind=st.sampled_from(["plan", "hotfix", "detached"]), name=st.text())
@example(kind="plan", name="a/b")
@example(kind="hotfix", name="a b")
@example(kind="plan", name="-a")
@example(kind="hotfix", name=".a")
@example(kind="plan", name="a\n")
def test_worktree_directory(kind: Literal["plan", "hotfix", "detached"], name: str) -> None:
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name):
        assert worktree_directory(kind, name) == f"{kind}-{name}"
    else:
        with pytest.raises(ChittyError):
            worktree_directory(kind, name)


@given(kind=st.sampled_from(["plan", "hotfix"]), name=st.text())
@example(kind="plan", name="a/b")
@example(kind="hotfix", name="a b")
@example(kind="plan", name="-a")
@example(kind="hotfix", name=".a")
@example(kind="plan", name="a\n")
def test_named_worktree(kind: Literal["plan", "hotfix"], name: str) -> None:
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name):
        assert named_worktree(kind, name) == (f"{kind}/{name}", f"{kind}-{name}")
    else:
        with pytest.raises(ChittyError):
            named_worktree(kind, name)
