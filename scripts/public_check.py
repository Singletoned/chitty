#!/usr/bin/env python3
"""Check that a repository's public face on GitHub and PyPI is presentable.

Usage: python3 public_check.py [REPO_DIR]

Runs every deterministic item of `docs/public-project-checklist.md` and prints
one line per item. Exits 1 if any fail. Needs `git`, an authenticated `gh` and
network access. Uses only the standard library so other projects can run it
from a chitty checkout without installing anything.
"""

import json
import re
import subprocess
import sys
import tomllib
import urllib.error
import urllib.request
from pathlib import Path

PYPI_URL = "https://pypi.org/pypi/{name}/json"
PYPI_TIMEOUT_SECONDS = 20
README_DEMO_LINES = 40
# Markdown files that belong at the top level; anything else goes under docs/.
ROOT_DOCS = {"README.md", "CHANGELOG.md", "LICENSE.md", "AGENTS.md", "CLAUDE.md", "CONTRIBUTING.md"}


def run(root: Path, *args: str) -> str:
    return subprocess.run(args, cwd=root, check=True, capture_output=True, text=True).stdout


def gh_json(root: Path, *args: str) -> object:
    return json.loads(run(root, "gh", *args))


def pypi_info(name: str) -> dict[str, object] | None:
    try:
        with urllib.request.urlopen(
            PYPI_URL.format(name=name), timeout=PYPI_TIMEOUT_SECONDS
        ) as response:
            return json.load(response)["info"]
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def checks(root: Path) -> list[tuple[bool, str, str]]:
    results: list[tuple[bool, str, str]] = []

    def check(passed: bool, name: str, detail: str = "") -> None:
        results.append((passed, name, detail))

    run(root, "git", "fetch", "--quiet", "--tags", "origin")
    ahead = int(run(root, "git", "rev-list", "--count", "origin/main..main"))
    check(ahead == 0, "main pushed", f"{ahead} commits not on origin/main" if ahead else "")

    repo = gh_json(root, "repo", "view", "--json", "name,description,homepageUrl,repositoryTopics")
    assert isinstance(repo, dict)
    name = str(repo["name"])
    description = str(repo["description"] or "")
    check(bool(description), "GitHub description")
    check(bool(repo["homepageUrl"]), "GitHub homepage")
    check(bool(repo["repositoryTopics"]), "GitHub topics")
    check(name == name.lower(), "lowercase repository name", name)

    runs = gh_json(root, "run", "list", "--branch", "main", "--limit", "50",
                   "--json", "workflowName,status,conclusion")  # fmt: skip
    assert isinstance(runs, list)
    latest: dict[str, str] = {}
    for item in runs:
        if item["status"] == "completed":
            latest.setdefault(item["workflowName"], item["conclusion"])
    failing = sorted(workflow for workflow, outcome in latest.items() if outcome != "success")
    check(bool(latest) and not failing, "CI green on main", ", ".join(failing) or "")
    workflows = "".join(path.read_text() for path in root.glob(".github/workflows/*.y*ml"))
    check("pull_request" in workflows, "CI runs on pull requests")

    readme_path = root / "README.md"
    readme = readme_path.read_text() if readme_path.exists() else ""
    title = next((line[2:].strip() for line in readme.splitlines() if line.startswith("# ")), "")
    check(title == title.lower() and bool(title), "README title lowercase", title)
    check("badge" in readme or "shields.io" in readme, "README badges")
    opening = "\n".join(readme.splitlines()[:README_DEMO_LINES])
    check("```" in opening, "README demo near the top")
    check((root / "LICENSE").exists() or (root / "LICENSE.md").exists(), "LICENSE")
    stray = sorted(p.name for p in root.glob("*.md") if p.name not in ROOT_DOCS)
    check(not stray, "no planning docs at the top level", ", ".join(stray))

    tags = run(root, "git", "tag", "--list", "v*", "--sort=-v:refname").split()
    changelog = root / "CHANGELOG.md"
    check(changelog.exists(), "CHANGELOG.md")
    if tags:
        tag = tags[0]
        check(changelog.exists() and tag in changelog.read_text(), "CHANGELOG has latest tag", tag)
        released = subprocess.run(
            ["gh", "release", "view", tag], cwd=root, capture_output=True, check=False
        )
        check(released.returncode == 0, "GitHub Release for latest tag", tag)

    pyproject = root / "pyproject.toml"
    if pyproject.exists():
        project = tomllib.loads(pyproject.read_text()).get("project", {})
        package = project.get("name", "")
        info = pypi_info(package) if package else None
        if info is not None:
            check(bool(info.get("author")), "PyPI author")
            summary = str(info.get("summary") or "")
            check(summary == description, "PyPI summary matches GitHub", summary)
            project_urls = info.get("project_urls") or {}
            assert isinstance(project_urls, dict)
            urls = " ".join(str(url) for url in project_urls.values())
            github = re.compile(rf"github\.com/[^/]+/{re.escape(name)}\b", re.IGNORECASE)
            check(github.search(urls) is not None, "PyPI links to GitHub")
    return results


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    results = checks(root)
    for passed, name, detail in results:
        print(f"{'ok  ' if passed else 'FAIL'} {name}{f': {detail}' if detail else ''}", flush=True)
    if not all(passed for passed, _, _ in results):
        print(
            "public check failed; see docs/public-project-checklist.md in chitty", file=sys.stderr
        )
        raise SystemExit(1)


if __name__ == "__main__":
    main()
