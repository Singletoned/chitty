"""Run mutation testing on main and write a report for a planner."""

import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path


@dataclass
class Survivor:
    file: str
    line: int
    name: str
    status: str
    diff: str


def format_report(survivors: list[Survivor]) -> str:
    if not survivors:
        return "No surviving mutants."
    sections: list[str] = []
    for file in sorted({survivor.file for survivor in survivors}):
        sections.append(f"## {file}")
        for survivor in sorted(
            (s for s in survivors if s.file == file), key=lambda s: (s.line, s.name)
        ):
            longest = max((len(run) for run in re.findall(r"`+", survivor.diff)), default=0)
            fence = "`" * max(3, longest + 1)
            sections.append(
                f"### line {survivor.line}: {survivor.status}: {survivor.name}\n\n"
                f"{fence}\n{survivor.diff}\n{fence}"
            )
    return "\n\n".join(sections) + "\n"


def parse_show(name: str, status: str, output: str) -> Survivor:
    header, diff = output.split("\n", 1)
    if header != f"# {name}: {status}":
        raise ValueError(f"Unexpected mutant header: {header!r}")
    lines = diff.splitlines()
    if not lines or not lines[0].startswith("--- "):
        raise ValueError(f"Missing diff for {name}")
    file = lines[0][4:].split("\t", 1)[0]
    old_line = None
    for line in lines[1:]:
        if line.startswith("@@ "):
            match = re.match(r"@@ -(\d+)(?:,\d+)? \+\d+(?:,\d+)? @@", line)
            if not match:
                raise ValueError(f"Invalid hunk header: {line}")
            old_line = int(match.group(1))
        elif old_line is not None:
            if line.startswith("-"):
                return Survivor(file, old_line, name, status, diff.rstrip("\n"))
            if line.startswith(" "):
                old_line += 1
    raise ValueError(f"No removed line in diff for {name}")


def run(command: list[str], cwd: Path) -> str:
    try:
        return subprocess.run(
            command, cwd=cwd, check=True, text=True, stdout=subprocess.PIPE
        ).stdout
    except subprocess.CalledProcessError as error:
        print(error.stdout, file=sys.stderr, end="")
        raise


def main() -> None:
    root = Path.cwd()
    timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    worktree = root / ".worktrees" / f"mutate-{timestamp}"
    run(["git", "worktree", "add", "--detach", str(worktree), "main"], root)
    try:
        run(["make", "install"], worktree)
        mutmut = [sys.executable, "-m", "mutmut"]
        run([*mutmut, "run"], worktree)
        results = run([*mutmut, "results"], worktree)
        survivors: list[Survivor] = []
        for line in results.splitlines():
            match = re.fullmatch(r"\s+(.+): (survived|no tests)", line)
            if match:
                name, status = match.groups()
                output = run([*mutmut, "show", name], worktree)
                survivors.append(parse_show(name, status, output))
        report = root / "tmp" / "mutate" / f"{timestamp}.md"
        report.parent.mkdir(parents=True, exist_ok=True)
        report.write_text(format_report(survivors))
    finally:
        run(["git", "worktree", "remove", "--force", str(worktree)], root)
    print(report)


if __name__ == "__main__":
    main()
