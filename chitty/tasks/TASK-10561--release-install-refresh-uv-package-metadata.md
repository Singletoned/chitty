---
title: 'Release install: refresh `uv` package metadata'
status: done
labels:
  - bug
created: 2026-12-18
moved_from: TASK-KP6566
---

## Description

The `v0.16.0` publish workflow succeeded, but `make release` stopped at the local install. In `tmp/release/20261218T110251Z.log`, all ten `uv` attempts say `chitty==0.16.0` does not exist. PyPI records both distributions as uploaded before the retry window ended. The retries in `scripts/watch_release.py` do not request fresh metadata, so a stale package listing can defeat the whole retry loop. The log does not establish whether the stale listing came from the local cache or an upstream cache.

Make the exact-version install refresh `chitty` metadata with `uv tool install --refresh-package chitty`. Keep the existing retry budget and installed-version check. Do not change publishing or rerun the release.

## Acceptance Criteria

- [x] `tests/test_watch_release.py::test_install_retries_with_fresh_package_metadata` uses a fake `uv` that starts with the old version, rejects the first install, and can only install the requested version on a later attempt if `chitty` metadata is refreshed. The watcher succeeds without a live index or real install; the test fails without the change. A fixed example covers the external command contract and the stale-to-ready transition.

## Plan

Add a fake uv retry test that requires refreshed chitty metadata, verify it fails, then add the refresh option and run checks.

## Notes

### 2026-12-18T14:50:30Z brisk-navy-wren

Regression test failed before the fix: watcher exhausted ten installs and raised SystemExit because the fake uv kept the old version without refreshed metadata.

### 2026-12-18T15:23:53Z brisk-maroon-quail

Reviewed: The refresh implementation already existed at the branch base; this branch adds the requested contract test.
1: pass - `make check` and `.venv/bin/pytest -q tests/test_watch_release.py` passed (3 tests). In a detached HEAD worktree, removing `--refresh-package chitty` and running `.venv/bin/pytest -q tests/test_watch_release.py::test_install_retries_with_fresh_package_metadata` failed with `SystemExit: release: global chitty is not 1.2.3 after installing it` after exhausting retries.

## Summary

Release installs now refresh chitty metadata on every retry. A fake uv verifies the stale-to-ready transition and exact command; the test failed before the fix and passes afterward. make check passes.

## History

- 2026-12-18T11:19:33Z brisk-violet-adder → todo
- 2026-12-18T11:19:41Z brisk-violet-adder: renumbered from TASK-KP6566
- 2026-12-18T14:46:36Z brisk-navy-wren todo → doing
- 2026-12-18T14:49:57Z brisk-navy-wren: ran work with agent_command
- 2026-12-18T14:50:08Z brisk-navy-wren: wrote the plan
- 2026-12-18T14:50:30Z brisk-navy-wren: changed notes
- 2026-12-18T14:56:19Z brisk-navy-wren: changed owner, summary
- 2026-12-18T14:56:19Z brisk-navy-wren doing → review
- 2026-12-18T15:22:48Z brisk-maroon-quail: ran review with agent_command
- 2026-12-18T15:23:53Z brisk-maroon-quail: changed notes; ticked acceptance criteria
- 2026-12-18T15:23:53Z brisk-maroon-quail review → done
