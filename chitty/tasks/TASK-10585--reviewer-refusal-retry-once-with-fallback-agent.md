---
title: 'Reviewer refusal: retry once with `fallback_agent`'
status: dropped
labels:
  - epic:agent-refusals
priority: medium
created: 2026-12-21
moved_from: TASK-P8VF5N
---

## Description

A review agent sometimes ends every session without a verdict, for example because its model's policy stops it reviewing the change. `chitty run` then moves the ticket to `error`, although nothing needs repairing, and tickets that depend on it wait until a person notices. This happened to echonomicon `TASK-280`; a different model later passed it.

Add an optional `fallback_agent` setting to the repository config. It names an `[agent_commands]` entry:

```toml
fallback_agent = "claude"
```

When a review stalls (today's `is still review after N continuations` error in `_agent_sessions`, `src/chitty/run.py`), the runner starts a fresh review with the fallback agent, in the same run and worktree:

- The fallback follows the same session rules as the first reviewer, and its verdict counts like any other.
- Arguments forwarded after `--` are not passed to it, because they belong to the first agent's command.
- The ticket's History records its attempt, as it does for the first agent (`ran review with agent_commands.claude`).
- If the fallback stalls or exits non-zero, the ticket moves to `error`. The error note gives the first agent's `Stopped because:` reason and the fallback's failure. (Today a reviewer's non-zero exit leaves the ticket in `review`, so the next run would repeat both failures.)
- There is no second attempt when `fallback_agent` is unset or is the agent that just stalled. The ticket moves to `error` as today.

Every other ending (timeout, Ctrl-C, recall, and landing after a pass) keeps today's handling and needs no new test.

The runner acts on the missing verdict and does not look for refusal wording, which differs between models.

A `fallback_agent` that is not in `[agent_commands]` is a config error naming the setting and the value. Check it beside the same check for `label_owners` in `load_repo_config`, which already includes commands from the machine config.

Describe the setting in `docs/plan/config.md` and the retry in `docs/plan/next-action-and-runner.md`.

Out of scope: work agents that refuse (TASK-10586); first agents that time out or exit non-zero; setting `fallback_agent` in any repository's config.

No property test: the cases are a small fixed set and the behaviour is in external processes.

## Acceptance Criteria

- [ ] `tests/test_run_fallback.py::test_stalled_review_uses_fallback`, parametrized over the fallback's verdict: with `fallback_agent` set, the first agent leaves a `review` ticket unchanged. When the fallback fails the review, the run ends with the ticket in `doing`; when it passes, the runner lands the ticket on `main` as `done`. In both cases History names both agents' attempts, and an argument forwarded after `--` reaches only the first agent.
- [ ] `tests/test_run_fallback.py::test_failed_fallback_moves_to_error`, parametrized over a fallback that stalls with its own, different stop reason and one that prints a message and exits non-zero: the fallback was started, the ticket ends in `error`, and its note contains both the first agent's stop reason and the fallback's stop reason or message.
- [ ] `tests/test_config.py::test_unknown_fallback_agent`: loading a config whose `fallback_agent` is not in `[agent_commands]` raises `ChittyError` naming the setting and the value. Regression tests: `tests/test_run_fallback.py::test_no_second_attempt`, parametrized over `fallback_agent` unset and `--agent` selecting the fallback itself, shows a stalled review moves to `error` with no further agent started.

## Summary

When a review agent refuses to review a change, `chitty run` moves the ticket to `error`, although nothing needs repairing. Tickets that depend on it then wait until a person notices.


A new optional setting, `fallback_agent`, names one of the `[agent_commands]`. When a reviewer stops without giving a verdict, the runner starts one fresh review with that agent in the same run. The ticket goes to `error` only if the fallback fails too.


A second model can often review what the first refused, as happened with echonomicon's "Remove invites" ticket (`TASK-280`), so work continues without a person.

The benefit is modest: I found one clear review refusal, among about 2,400 runner logs from chitty, echonomicon and plinth. I rejected detecting refusal wording, because it differs between models, and handing the ticket to a person, because that still stalls the work.

## History

- 2026-12-21T20:41:43Z quick-zinc-ibis → backlog
- 2026-12-21T20:41:43Z quick-zinc-ibis: changed notes
- 2026-12-21T20:47:44Z quick-zinc-ibis: changed title, labels, priority
- 2026-12-21T20:47:44Z quick-zinc-ibis backlog → to-plan
- 2026-12-21T20:48:12Z quick-zinc-ibis: renumbered from TASK-P8VF5N
- 2026-12-21T22:23:24Z plan-loop to-plan → planning
- 2026-12-21T22:25:05Z plan-loop: replaced notes; changed title, description, acceptance criteria
- 2026-12-21T22:25:14Z plan-loop planning → cold-read
- 2026-12-21T22:26:01Z plan-loop: cold read
- 2026-12-21T22:26:07Z plan-loop cold-read → planning
- 2026-12-21T22:26:21Z plan-loop: changed acceptance criteria
- 2026-12-21T22:26:29Z plan-loop planning → cold-read
- 2026-12-21T22:27:08Z plan-loop: cold read
- 2026-12-21T22:27:12Z plan-loop cold-read → planning
- 2026-12-21T22:27:31Z plan-loop: changed description
- 2026-12-21T22:27:34Z plan-loop planning → cold-read
- 2026-12-21T22:28:09Z plan-loop: cold read
- 2026-12-21T22:28:11Z plan-loop cold-read → planning
- 2026-12-21T22:28:25Z plan-loop: changed description, acceptance criteria
- 2026-12-21T22:28:27Z plan-loop planning → cold-read
- 2026-12-21T22:28:57Z plan-loop: cold read
- 2026-12-21T22:28:58Z plan-loop cold-read → planning
- 2026-12-21T22:29:11Z plan-loop planning → to-approve
- 2026-12-21T23:23:33Z human: changed summary
- 2026-12-21T23:23:33Z human to-approve → dropped
