---
title: '`chitty mr`: GitLab remotes through `glab`'
status: done
labels:
  - epic:mr-workflow
depends_on:
  - TASK-10567
created: 2026-12-20
moved_from: TASK-Q3G3QV
---

## Description

Design: `docs/plan/merge-requests.md`. `chitty mr` (`src/chitty/mr.py`) refuses non-GitHub remotes with `unsupported remote host`. Extend it so a remote whose host contains `gitlab` (`gitlab.com` or self-hosted, such as `gitlab.example.com`) uses `glab`, with the same push, selection, draft and refusals as GitHub.

- URLs: HTTPS, scp-style SSH (`git@host:path`) and `ssh://` (optional user and port), with any number of nested groups (`group/sub/project`), `.git` optional. An empty path segment or fewer than two segments is refused. Other hosts (not exactly `github.com`, and without `gitlab`) stay refused with `unsupported remote host: <host>`.
- Every `glab` call passes `--repo https://<host>/<path>`, path without `.git`: `glab` reads a bare `GROUP/SUB/PROJECT` as relative to its default host, so the full URL is the only unambiguous form. An HTTPS remote keeps its port (`https://<host>:<port>/<path>`); an SSH port is dropped, as it is never the web port.
- Find: `glab mr list --repo … --source-branch <target> --target-branch <main> -F json` (open MRs by default). More than one match is an error, as for GitHub.
- Update: `glab mr update <iid> --repo … --title … --description …`, then print the MR's `web_url`.
- Create: `glab mr create --repo … --source-branch <target> --target-branch <main> --title … --description … --yes`, then print the new MR's URL.
- Update the GitHub section of `docs/plan/merge-requests.md` and `chitty mr` in `docs/plan/cli.md` to cover GitLab.

Out of scope: upper-case letters in hosts; GitLab hosts whose name lacks `gitlab`; a setting to choose the host type; forks (`--head`); checking that `glab` is installed or logged in.

`tests/test_mr.py::test_alternate_remote_and_refusals` uses `gitlab.com` as its unsupported host; switch it to one still unsupported, such as `bitbucket.org`.

Regression tests: `tests/test_mr.py::test_publish_and_update`, `tests/test_mr.py::test_alternate_remote_and_refusals`.

## Acceptance Criteria

- [x] `tests/test_mr.py::test_repository`, rewritten as a Hypothesis property over a pure function from remote URL to tool and repository: for generated lowercase hosts, optional SSH user, an optional port (HTTPS and `ssh://` only), 1–4 group segments and a project name, in all three URL forms with and without `.git`, `github.com` with exactly one owner gives `gh` and `github.com/<owner>/<name>`, and with more segments raises `invalid GitHub repository URL`; a host containing `gitlab` gives `glab` and `https://<host>/<path>`, with the port only for HTTPS; any other host raises `unsupported remote host: <host>`. `tests/test_mr.py::test_invalid_urls` adds GitLab URLs with an empty segment or a single segment, which raise.
- [x] New `tests/test_mr.py::test_publish_gitlab` (bare remote via `insteadOf`, a stub `glab` logging its arguments, as `stub_gh` does), with remote `https://gitlab.example.com/acme/team/project.git`: `chitty mr` pushes the target, calls `glab mr list` then `glab mr create` with the arguments above; the stub's create prints several lines as `glab` does (a status line, `!1 <title> (<branch>)`, then the URL), and `chitty mr` prints only the URL; a rerun with one open MR adds exactly a list call and a `glab mr update <iid>` call and prints its `web_url`; with two open MRs it exits non-zero having added only a list call; a stub `glab` that fails makes `chitty mr` exit non-zero showing its stderr. Every call has `--repo https://gitlab.example.com/acme/team/project`, and `gh` is never called.

## Plan

Parse remote URLs into a host-specific tool and repository, add GitLab list/create/update alongside existing GitHub behavior, and cover URL parsing and publishing with property and integration tests. Update the MR design and CLI docs, run checks and tests, and commit.

## Notes

### 2026-12-21T14:14:05Z nimble-white-yellowhammer

Full make test exposed my incorrectly double-escaped hostname generator: it generated invalid hosts such as a\\[example\\]com, causing five property-test failures. Correcting the generator to produce valid lowercase DNS names; this was not a flaky rerun.

### 2026-12-21T14:36:51Z lively-lilac-kestrel

Reviewed: GitLab remote parsing, publishing, documentation and complete diff checked; make check and make test passed (2266 tests).
1: pass - test_repository and test_invalid_urls pass; on the merge base with the new tests and a compatibility wrapper, pytest tests/test_mr.py::test_repository fails with unsupported remote host: gitlab.com.
2: pass - test_publish_gitlab and both named regression tests pass in make test; on the merge base, pytest tests/test_mr.py::test_publish_gitlab fails with unsupported remote host: gitlab.example.com.

## Summary

Added GitLab remote parsing and glab merge request creation and updates, including nested groups and port handling. Added URL property tests and a bare-remote glab integration test; updated MR documentation. Confirmed the new tests fail against the old implementation. make check and make test pass (2259 tests).

## History

- 2026-12-20T09:43:10Z plan-loop → to-plan
- 2026-12-20T09:43:59Z plan-loop: renumbered from TASK-Q3G3QV
- 2026-12-21T12:23:17Z plan-loop to-plan → planning
- 2026-12-21T12:24:29Z plan-loop: changed description, acceptance criteria
- 2026-12-21T12:24:40Z plan-loop: changed description, acceptance criteria
- 2026-12-21T12:24:48Z plan-loop: changed acceptance criteria
- 2026-12-21T12:24:54Z plan-loop planning → cold-read
- 2026-12-21T12:25:28Z plan-loop: cold read
- 2026-12-21T12:25:29Z plan-loop cold-read → planning
- 2026-12-21T12:25:44Z plan-loop: changed description, acceptance criteria
- 2026-12-21T12:25:46Z plan-loop planning → cold-read
- 2026-12-21T12:26:15Z plan-loop: cold read
- 2026-12-21T12:26:17Z plan-loop cold-read → planning
- 2026-12-21T12:26:27Z plan-loop: changed description, acceptance criteria
- 2026-12-21T12:26:28Z plan-loop planning → cold-read
- 2026-12-21T12:27:02Z plan-loop: cold read
- 2026-12-21T12:27:03Z plan-loop cold-read → planning
- 2026-12-21T12:27:14Z plan-loop: changed description, acceptance criteria
- 2026-12-21T12:27:15Z plan-loop planning → cold-read
- 2026-12-21T12:27:35Z plan-loop: cold read
- 2026-12-21T12:27:36Z plan-loop cold-read → planning
- 2026-12-21T12:27:41Z plan-loop planning → to-approve
- 2026-12-21T13:17:53Z human to-approve → todo
- 2026-12-21T14:00:31Z nimble-white-yellowhammer todo → doing
- 2026-12-21T14:06:17Z nimble-white-yellowhammer: ran work with agent_command
- 2026-12-21T14:06:32Z nimble-white-yellowhammer: wrote the plan
- 2026-12-21T14:14:05Z nimble-white-yellowhammer: changed notes
- 2026-12-21T14:22:35Z nimble-white-yellowhammer: changed owner, summary
- 2026-12-21T14:22:35Z nimble-white-yellowhammer doing → review
- 2026-12-21T14:32:58Z lively-lilac-kestrel: ran review with agent_command
- 2026-12-21T14:36:51Z lively-lilac-kestrel: changed notes; ticked acceptance criteria
- 2026-12-21T14:36:51Z lively-lilac-kestrel review → done
