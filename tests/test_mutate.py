import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "mutate.py"
_spec = importlib.util.spec_from_file_location("mutate_script", SCRIPT)
assert _spec is not None and _spec.loader is not None
module = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = module
_spec.loader.exec_module(module)


@given(
    st.lists(
        st.builds(
            module.Survivor,
            file=st.sampled_from(["a.py", "b.py", "c.py"]),
            line=st.integers(),
            name=st.text(),
            status=st.text(),
            diff=st.text(),
        ),
        max_size=10,
    )
)
def test_format(survivors):
    """The mutation report groups survivors by file and line and fences each diff with more
    backticks than it contains, so every diff renders intact.
    """
    report = module.format_report(survivors)
    if not survivors:
        assert report == "No surviving mutants."
        return
    remainder = report
    for file in sorted({s.file for s in survivors}):
        prefix = f"## {file}\n\n"
        assert remainder.startswith(prefix)
        remainder = remainder[len(prefix) :]
        for survivor in sorted(
            (s for s in survivors if s.file == file), key=lambda s: (s.line, s.name)
        ):
            heading = f"### line {survivor.line}: {survivor.status}: {survivor.name}\n\n"
            assert remainder.startswith(heading)
            remainder = remainder[len(heading) :]
            fence, remainder = remainder.split("\n", 1)
            assert len(fence) >= 3
            assert set(fence) == {"`"}
            assert fence not in survivor.diff
            block = survivor.diff + "\n" + fence + "\n"
            assert remainder.startswith(block)
            remainder = remainder[len(block) :]
            if remainder:
                assert remainder.startswith("\n")
                remainder = remainder[1:]
    assert remainder == ""


def write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=root, check=True, capture_output=True, text=True
    ).stdout


def run_script(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.fixture
def root(tmp_path: Path) -> Path:
    root = tmp_path.resolve()
    git(root, "init", "--quiet", "-b", "main")
    git(root, "config", "user.email", "test@example.com")
    git(root, "config", "user.name", "Test")
    write(root, "Makefile", "install:\n\t@echo $(CURDIR) >> ../../install.log\n")
    write(
        root,
        "pyproject.toml",
        '[tool.mutmut]\nsource_paths = ["src/foo/"]\n'
        'pytest_add_cli_args_test_selection = ["tests/"]\n',
    )
    write(root, "src/foo/__init__.py", "")
    write(root, "src/foo/mod.py", "def add(a, b):\n    return a + b\n")
    write(
        root,
        "tests/test_mod.py",
        "from foo.mod import add\n\n\ndef test_add():\n    add(1, 2)\n",
    )
    git(root, "add", ".")
    git(root, "commit", "--quiet", "-m", "initial")
    return root


def test_survivors(root: Path):
    """`scripts/mutate.py` runs mutmut in a throwaway worktree, writes one report and removes the
    worktree, so `make mutate` leaves the checkout clean.
    """
    result = run_script(root)
    assert result.returncode == 0, result.stderr
    reports = list((root / "tmp/mutate").glob("*.md"))
    assert len(reports) == 1
    assert result.stdout.strip() == str(reports[0])
    report = reports[0].read_text()
    assert "## src/foo/mod.py" in report
    assert "### line 2: survived:" in report
    assert "-    return a + b" in report
    installs = (root / "install.log").read_text().splitlines()
    assert len(installs) == 1
    assert installs[0].startswith(str(root / ".worktrees/mutate-"))
    assert git(root, "worktree", "list", "--porcelain").count("worktree ") == 1


def test_unmutated_failure(root: Path):
    """When the tests fail before mutation, the script fails loudly, writes no report and still
    removes its worktree.
    """
    write(
        root,
        "tests/test_mod.py",
        "def test_add():\n    assert False\n",
    )
    git(root, "add", "tests/test_mod.py")
    git(root, "commit", "--quiet", "-m", "fail")
    result = run_script(root)
    assert result.returncode != 0
    assert "CalledProcessError" in result.stderr
    assert "mutmut', 'run'" in result.stderr
    assert not list((root / "tmp/mutate").glob("*"))
    assert git(root, "worktree", "list", "--porcelain").count("worktree ") == 1
