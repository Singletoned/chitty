---
title: 'Release install: refresh `uv` package metadata'
status: todo
labels:
  - bug
created: 2026-12-18
moved_from: TASK-KP6566
---

## Description

The `v0.16.0` publish workflow succeeded, but `make release` stopped at the local install. In `tmp/release/20261218T110251Z.log`, all ten `uv` attempts say `chitty==0.16.0` does not exist. PyPI records both distributions as uploaded before the retry window ended. The retries in `scripts/watch_release.py` do not request fresh metadata, so a stale package listing can defeat the whole retry loop. The log does not establish whether the stale listing came from the local cache or an upstream cache.

Make the exact-version install refresh `chitty` metadata with `uv tool install --refresh-package chitty`. Keep the existing retry budget and installed-version check. Do not change publishing or rerun the release.

## Acceptance Criteria

- [ ] `tests/test_watch_release.py::test_install_retries_with_fresh_package_metadata` uses a fake `uv` that starts with the old version, rejects the first install, and can only install the requested version on a later attempt if `chitty` metadata is refreshed. The watcher succeeds without a live index or real install; the test fails without the change. A fixed example covers the external command contract and the stale-to-ready transition.

## History

- 2026-12-18T11:19:33Z brisk-violet-adder → todo
- 2026-12-18T11:19:41Z brisk-violet-adder: renumbered from TASK-KP6566
