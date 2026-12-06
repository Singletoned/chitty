import os
import subprocess
import sys
from pathlib import Path

from coverage import CoverageData

ROOT = Path(__file__).resolve().parent.parent


def test_subprocess_lines_carry_test_id(tmp_path: Path) -> None:
    config = tmp_path / "coverage.toml"
    config.write_text(
        '[run]\nbranch = true\npatch = ["subprocess"]\nparallel = true\n'
        f'source = ["{tmp_path}"]\ndata_file = "{tmp_path / ".coverage"}"\n'
    )
    child = tmp_path / "child.py"
    child.write_text('import sys\nshared = 1\nif sys.argv[1] == "a":\n    only_a = 1\n')
    (tmp_path / "parent.py").write_text(
        "import subprocess, sys\nfrom tests.support import label_coverage\n"
        'for label in ("a", "b"):\n'
        "    label_coverage(label)\n"
        '    subprocess.run([sys.executable, "child.py", label], check=True)\n'
    )
    env = {key: value for key, value in os.environ.items() if not key.startswith("COVERAGE_")}
    env["PYTHONPATH"] = str(ROOT)
    subprocess.run(
        [sys.executable, "-m", "coverage", "run", f"--rcfile={config}", "parent.py"],
        cwd=tmp_path,
        env=env,
        check=True,
    )
    subprocess.run(
        [sys.executable, "-m", "coverage", "combine", f"--rcfile={config}"],
        cwd=tmp_path,
        env=env,
        check=True,
    )
    data = CoverageData(basename=str(tmp_path / ".coverage"))
    data.read()
    contexts = data.contexts_by_lineno(str(child))
    assert set(contexts[2]) == {"a", "b"}
    assert set(contexts[4]) == {"a"}
