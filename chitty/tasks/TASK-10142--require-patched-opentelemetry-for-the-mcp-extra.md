---
title: Require patched OpenTelemetry for the MCP extra
status: done
priority: high
difficulty: low
created: 2026-11-29
moved_from: TASK-BRSVGP
---

## Description

`pip-audit` found `CVE-2026-126360` (`GHSA-mf5v-w3w3-f6cg`) in the locked `opentelemetry-api==1.45.1`, pulled in by the `mcp` extra. The locked MCP SDK enables trace-context extraction from request metadata by default. Chitty serves MCP over stdio; the finding does not imply Chitty exposes a public HTTP service.

In `pyproject.toml` require `opentelemetry-api>=1.45.2` in the `mcp` extra so the floor applies to published installs as well as this checkout. Update `uv.lock`; a scratch run of `uv lock --upgrade-package opentelemetry-api` selected `1.45.2`, and `pip-audit` reported no known vulnerabilities after `uv export --locked --no-dev --all-extras --no-emit-project --no-hashes -o runtime-requirements.txt` and `uvx pip-audit -r runtime-requirements.txt --no-deps --disable-pip`. Leave unrelated dependencies and MCP behavior alone. No property test: this change is dependency metadata and a lock refresh.

## Acceptance Criteria

- [x] The installed metadata for `chitty[mcp]` requires `opentelemetry-api>=1.45.2`; the base install does not require it.
- [x] A locked runtime export with `--all-extras` passes `pip-audit` for `CVE-2026-126360`. Regression tests: `TEST_TIER=check uv run --extra mcp pytest -q tests/test_mcp.py`.

## Plan

Add the patched OpenTelemetry API floor only to the MCP extra, refresh only its lock entry, verify installed metadata and audit the locked runtime export, then run the MCP regression suite and project checks.

## Notes

Reviewed: Dependency floor and lock refresh meet the criteria; no unrelated dependency changes.
1: pass - Installed metadata evaluated with packaging.Requirement: base has no opentelemetry-api requirement; mcp has opentelemetry-api>=1.45.2.
2: pass - uv export --locked --no-dev --all-extras --no-emit-project --no-hashes followed by uvx pip-audit --no-deps --disable-pip reported no known vulnerabilities; TEST_TIER=check uv run --extra mcp pytest -q tests/test_mcp.py passed 25 tests and 3 subtests.

## Summary

Added the MCP-only OpenTelemetry API >=1.45.2 dependency and locked 1.45.2 without changing other dependencies. Installed metadata marker verified for MCP and base; locked all-extras runtime export passed pip-audit with no known vulnerabilities; MCP regression tests passed (25 tests, 3 subtests); make check passed (1452 tests, 816 subtests). Commit 96746823.

## History

- 2026-11-29T09:01:57Z honest-bronze-crane → planning
- 2026-11-29T09:02:04Z honest-bronze-crane planning → cold-read
- 2026-11-29T09:03:05Z honest-bronze-crane: changed acceptance criteria
- 2026-11-29T09:03:05Z honest-bronze-crane cold-read → todo
- 2026-11-29T09:10:48Z honest-bronze-crane: renumbered from TASK-BRSVGP
- 2026-11-29T09:10:56Z rosy-coral-zander todo → doing
- 2026-11-29T09:13:31Z rosy-coral-zander: wrote the plan
- 2026-11-29T09:16:13Z rosy-coral-zander: changed summary
- 2026-11-29T09:18:33Z rosy-coral-zander doing → review
- 2026-11-29T09:22:19Z brisk-lilac-yellowhammer: changed notes; ticked acceptance criteria
- 2026-11-29T09:22:19Z brisk-lilac-yellowhammer review → done
