#!/bin/sh
set -eu

index=$(git rev-parse --git-path index)
copy=$(mktemp "${TMPDIR:-/tmp}/chitty-index.XXXXXXXXXX")
trap 'rm -f "$copy"' EXIT
cp "$index" "$copy"
export GIT_INDEX_FILE="$copy"
git add -A
git write-tree
