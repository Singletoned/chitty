#!/bin/sh
# Release from a temporary worktree, so the main checkout may be dirty and
# commits landing on `main` meanwhile (runners, other sessions) cannot break
# the release. Run by `make release`; takes no arguments.
#
# Steps: fetch; create and set up a detached worktree at `main` with Chitty;
# choose the version, bump `src/chitty/__init__.py`, run `make check test`,
# rewrite `CHANGELOG.md`, commit, run the Linux check, and tag there; push the
# commit to `origin/main` and the tag atomically; merge the tag into the local
# `main`; remove the worktree; wait for the publish workflow; run
# `scripts/public_check.py` (`docs/public-project-checklist.md`).
#
# All output also goes to `tmp/release/<UTC time>.log`. On any failure the
# script prints that path and captures the failure in Sump, with the log's tail.
set -eu

root=$(git rev-parse --show-toplevel)

if [ -z "${CHITTY_RELEASE_LOG:-}" ]; then
	mkdir -p "$root/tmp/release"
	CHITTY_RELEASE_LOG="$root/tmp/release/$(date -u +%Y%m%dT%H%M%SZ).log"
	export CHITTY_RELEASE_LOG
	# Run this script again with its output copied to the log and to stderr,
	# keeping its exit status.
	exec 4>&2
	status=$({ { sh "$0" 2>&1 && echo 0 >&3 || echo $? >&3; } | tee "$CHITTY_RELEASE_LOG" >&4; } 3>&1)
	if [ "$status" -ne 0 ]; then
		python3 "$root/scripts/report_release_failure.py" "$CHITTY_RELEASE_LOG"
	fi
	exit "$status"
fi
worktree="$root/.worktrees/detached-release"

git -C "$root" fetch origin
if ! git -C "$root" merge-base --is-ancestor origin/main main; then
	echo "release: main is behind origin/main; merge origin/main first" >&2
	exit 1
fi
if [ -e "$worktree" ]; then
	echo "release: $worktree exists; remove it with git worktree remove --force $worktree" >&2
	exit 1
fi

trap '[ ! -d "$worktree" ] || git -C "$root" worktree remove --force "$worktree"' EXIT
if ! chitty worktree detached release --at main; then
	if [ -f "$worktree/.chitty/check.log" ]; then
		cat "$worktree/.chitty/check.log" >&2
	fi
	echo "release: worktree setup failed" >&2
	exit 1
fi
cd "$worktree"

# Use the release worktree's own environment, not one exported by direnv.
unset VIRTUAL_ENV
export UV_PROJECT_ENVIRONMENT="$worktree/.venv"

version=$(uv run python -m chitty_dev.release_version)
python3 -c '
import re, sys
from pathlib import Path
path = Path("src/chitty/__init__.py")
path.write_text(re.sub(r"__version__ = \"[^\"]+\"", f"__version__ = \"{sys.argv[1]}\"", path.read_text()))
' "$version"
if ! make check test; then
	echo "release: checks failed at $version; nothing was committed" >&2
	exit 1
fi
uv run python -m chitty_dev.release_notes changelog --next "$version"
git add src/chitty/__init__.py CHANGELOG.md
git commit --quiet -m "Release $version"
if ! sh scripts/check_linux.sh; then
	echo "release: Linux check failed at $version; nothing was pushed" >&2
	exit 1
fi
git tag "v$version"
if ! git push --atomic origin "HEAD:refs/heads/main" "v$version"; then
	echo "release: push failed; delete the local tag with git tag -d v$version" >&2
	exit 1
fi

# The release commit's parent is the `main` this script started from. If
# `main` has moved since, this makes a merge commit; otherwise it fast-forwards.
if ! git -C "$root" merge --quiet --no-edit "v$version"; then
	echo "release: v$version is published, but merging it into main failed;" \
		"run git merge v$version in $root" >&2
	exit 1
fi

pending="${XDG_DATA_HOME:-$HOME/.local/share}/chitty/pending-release"
mkdir -p "$(dirname "$pending")"
echo "$version" >"$pending"
python3 "$root/scripts/watch_release.py" "$version"
# The public face (About box, CI, GitHub Release, PyPI metadata) is checked
# last, once the release workflow has published everything it touches.
python3 "$root/scripts/public_check.py" "$root"
