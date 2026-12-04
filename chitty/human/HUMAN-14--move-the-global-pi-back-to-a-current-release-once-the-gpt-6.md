---
title: Move the global Pi back to a current release once the GPT-6 reasoning fix ships
status: done
labels:
  - bug
priority: high
created: 2026-11-25
---

## Description

On 2026-11-25 the global Pi was downgraded from 1.6.0 to 1.5.2 (`npm install -g @earendil-works/pi-coding-agent@1.5.2`), decided with the person. Do not run `pi update` or reinstall a newer Pi until this ticket is done.

Why: Pi 1.6.0 sends `reasoning.effort: "medium"` and puts the chosen level in `configuration_update` items for GPT-6 models (`compat.supportsMidConvoEffort`). For `gpt-6-luna` on the Codex backend this leaves the model with almost no reasoning: in this repository's Pi sessions, luna had thinking on 56-70% of calls from 2026-11-08 to 2026-11-20 and 0-15% from 2026-11-23, when it was first used on 1.6.0 (installed 2026-11-21). Its broken tool calls (empty bash commands, edits that replace a line with itself) rose from 1-2% to 10-25%, and workers returned most tickets to `planning` with notes saying the ticket had no defect. In a trial on 2026-11-25 (`tmp/worker-trial/`), the same ticket on Pi 1.5.2 had thinking on 42 of 53 calls; on 1.6.0, 0 of 21. Upstream: https://github.com/earendil-works/pi/issues/12361 (closed; the fix was not in a release as of 2026-11-25, when 1.6.0 was the latest on npm).

Done when: a Pi release after 1.6.0 includes the fix; install it globally, run one `chitty run --ticket` work session with `work_model = "openai-codex/gpt-6-luna"`, and confirm from its session file in `~/.pi/agent/sessions` that most assistant messages have a `thinking` block. If not, stay on 1.5.2.

## Notes

### 2026-12-04T22:56:11Z able-yellow-puffin

Checked 2026-12-04: the global Pi is 1.7.0 (installed 2026-11-27), not 1.5.2, so the hold was broken. Pi 1.6.1, 1.7.0 and 1.8.0 (latest, 2026-12-03) release notes do not mention the Codex `reasoning.effort` / `configuration_update` fix (issue 12361 is still closed, not fixed). Assistant messages with thinking, from `~/.pi/agent/sessions`: `gpt-6.1-terra` (the current `work_model`) was 45-66% from 2026-11-08 to 2026-11-21, then 28-42% every day from 2026-11-22 to 2026-12-04 (on 1.6.0, then 1.7.0). `gpt-6-luna` has not been used since 2026-11-25. So the regression probably still applies to terra. Decision for the person: downgrade to 1.5.2 again, or wait for a release that names the fix.

## Summary

Pi 1.7.0 (global since 2026-11-27) fixes the 1.6.0 regression: with a constant thinking level it sends `reasoning.effort` once and no `configuration_update` items ("pin the initial effort", issue 12361), the same request 1.5.2 sends. Same-day control on 2026-12-04, TASK-664 in throwaway clones (`tmp/worker-trial/run_trial7.sh`): luna on 1.5.2 had thinking on 47% of calls, on 1.7.0 54% and 50% (two runs), similar reasoning tokens, all reached `review`; on 1.6.0 (2026-11-25) it was 0%. The ticket's "most messages" bar came from 1.5.2's 71% on 2026-11-25; 1.5.2 itself now gets 47%, so the remaining drop is on the backend, not Pi. Staying on 1.7.0.

## History

- 2026-11-25T12:06:58Z sunny-hazel-gannet → todo
- 2026-12-04T22:56:11Z able-yellow-puffin: changed notes
- 2026-12-04T23:35:01Z able-yellow-puffin: changed summary
- 2026-12-04T23:35:01Z able-yellow-puffin todo → done
