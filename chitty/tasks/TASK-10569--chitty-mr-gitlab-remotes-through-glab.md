---
title: '`chitty mr`: GitLab remotes through `glab`'
status: todo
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

- [ ] `tests/test_mr.py::test_repository`, rewritten as a Hypothesis property over a pure function from remote URL to tool and repository: for generated lowercase hosts, optional SSH user, an optional port (HTTPS and `ssh://` only), 1–4 group segments and a project name, in all three URL forms with and without `.git`, `github.com` with exactly one owner gives `gh` and `github.com/<owner>/<name>`, and with more segments raises `invalid GitHub repository URL`; a host containing `gitlab` gives `glab` and `https://<host>/<path>`, with the port only for HTTPS; any other host raises `unsupported remote host: <host>`. `tests/test_mr.py::test_invalid_urls` adds GitLab URLs with an empty segment or a single segment, which raise.
- [ ] New `tests/test_mr.py::test_publish_gitlab` (bare remote via `insteadOf`, a stub `glab` logging its arguments, as `stub_gh` does), with remote `https://gitlab.example.com/acme/team/project.git`: `chitty mr` pushes the target, calls `glab mr list` then `glab mr create` with the arguments above; the stub's create prints several lines as `glab` does (a status line, `!1 <title> (<branch>)`, then the URL), and `chitty mr` prints only the URL; a rerun with one open MR adds exactly a list call and a `glab mr update <iid>` call and prints its `web_url`; with two open MRs it exits non-zero having added only a list call; a stub `glab` that fails makes `chitty mr` exit non-zero showing its stderr. Every call has `--repo https://gitlab.example.com/acme/team/project`, and `gh` is never called.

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
