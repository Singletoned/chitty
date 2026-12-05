#!/bin/sh
# Checks committed HEAD only; uncommitted changes are not included.
set -eu

# Python's timeout works on both macOS and Linux, unlike GNU timeout.
python3 - <<'PY'
import subprocess
import sys

try:
    subprocess.run(
        ["docker", "info"], stdout=subprocess.DEVNULL, check=True, timeout=10
    )
except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
    print(f"Docker readiness check failed: {error}. Check the Docker service or context.", file=sys.stderr)
    sys.exit(1)
PY

docker build --quiet -t chitty-linux-check \
    -f scripts/linux-check.Dockerfile scripts
# `CI=true` matches GitHub Actions, where some tools (Hypothesis) change their
# defaults; without it this check passed while the 0.7.0 release check failed.
git archive --format=tar HEAD | docker run --rm -i -e CI=true \
    -v chitty-linux-uv:/home/node/.cache/uv \
    -v chitty-linux-npm:/home/node/.npm \
    chitty-linux-check sh -c '
        set -e
        mkdir work
        tar -xf - -C work
        cd work
        git init -q -b main
        git add -A
        git -c user.name=check -c user.email=check@example.invalid \
            commit -qm snapshot
        make install
        make check test
    '
