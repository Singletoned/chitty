import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
# Every target that runs `uv`, which syncs into `.venv` and would rewrite a shared one.
UV_TARGETS = ["install", "check", "test", "thorough", "format", "mutate", "build"]


@pytest.mark.parametrize("target", UV_TARGETS)
def test_target_refuses_symlinked_venv(tmp_path: Path, target: str):
    """Every `uv` target refuses a symlinked `.venv` before touching it, so one checkout cannot
    rewrite a venv shared with another.
    """
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    shutil.copy(ROOT / "Makefile", checkout / "Makefile")
    shared = tmp_path / "shared-venv"
    shared.mkdir()
    (checkout / ".venv").symlink_to(shared)

    result = subprocess.run(
        ["make", target], cwd=checkout, capture_output=True, text=True, check=False
    )

    assert result.returncode != 0
    assert ".venv is a symlink" in result.stderr
    assert list(shared.iterdir()) == []
    assert not (checkout / "node_modules").exists()
