"""Copy landed tests onto a trial without losing Git path boundaries."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    directory, branch, ref, variant, ticket = sys.argv[1:]
    changed = subprocess.check_output(
        [
            "git",
            "-C",
            directory,
            "diff",
            "--no-renames",
            "--diff-filter=ACMRT",
            "--name-only",
            "-z",
            f"{ref}^",
            ref,
            "--",
            "tests/",
        ]
    )
    files = [os.fsdecode(path) for path in changed.split(b"\0") if path]
    modules = [
        path for path in files if Path(path).name.startswith("test_") and path.endswith(".py")
    ]
    if not modules:
        sys.exit(f"no landed test modules for {ticket}")

    with tempfile.TemporaryDirectory() as checkout:
        subprocess.run(
            ["git", "-C", directory, "worktree", "add", "--quiet", "--detach", checkout, branch],
            check=True,
        )
        try:
            subprocess.run(
                [
                    "git",
                    "-C",
                    checkout,
                    "--literal-pathspecs",
                    "checkout",
                    "--quiet",
                    ref,
                    "--",
                    *files,
                ],
                check=True,
            )
            result = subprocess.run(
                [f"{directory}/.venv/bin/python", "-m", "unittest", *modules],
                cwd=checkout,
                env={**os.environ, "PYTHONPATH": f"{checkout}/src"},
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                check=False,
            )
        finally:
            subprocess.run(
                ["git", "-C", directory, "worktree", "remove", "--force", checkout], check=True
            )
    output = result.stdout
    Path(f"{directory}.hidden.out").write_text(output)
    lines = output.splitlines()
    ran = next((line for line in reversed(lines) if line.startswith("Ran ")), "")
    status = next((line for line in reversed(lines) if line.startswith(("OK", "FAILED"))), "")
    print(f"{variant}\t{ticket}\t{ran}; {status}")


if __name__ == "__main__":
    main()
