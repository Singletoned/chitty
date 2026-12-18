"""Compare coverage with the newest recorded tree in merge-base history."""

import json
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True).strip()


def key(tree: str) -> str:
    return "-".join(git("rev-parse", f"{tree}:src", f"{tree}:tests").splitlines())


def historical_keys(trees: Iterable[str]) -> Iterable[str]:
    for tree in trees:
        names = set(git("ls-tree", "--name-only", tree, "src", "tests").splitlines())
        if {"src", "tests"} <= names:
            yield key(tree)


def baseline(keys: Iterable[str], records: Path) -> tuple[str, float] | None:
    for record_key in keys:
        path = records / f"{record_key}.json"
        if path.exists():
            return record_key, json.loads(path.read_text())["percent_covered"]
    return None


def passes(current: float, base: tuple[str, float] | None) -> bool:
    return base is None or current >= base[1]


def main(tree: str, coverage_json: Path) -> None:
    records = (
        Path(git("rev-parse", "--path-format=absolute", "--git-common-dir")) / "chitty/coverage"
    )
    has_main = (
        subprocess.run(
            ["git", "show-ref", "--verify", "--quiet", "refs/heads/main"], check=False
        ).returncode
        == 0
    )
    merge_base = git("merge-base", "HEAD", "main") if has_main else None
    trees = (
        git("log", "--first-parent", "--format=%T", merge_base).splitlines() if merge_base else []
    )
    base = baseline(historical_keys(trees), records)
    totals = json.loads(coverage_json.read_text())["totals"]
    current = totals["percent_covered"]
    print(f"Coverage: {current:.2f}% (baseline: {f'{base[1]:.2f}%' if base else 'no baseline'})")
    if not passes(current, base):
        assert base is not None
        sys.exit(f"Coverage fell: {current!r} < {base[1]!r}")
    records.mkdir(parents=True, exist_ok=True)
    (records / f"{key(tree)}.json").write_text(json.dumps(totals) + "\n")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
