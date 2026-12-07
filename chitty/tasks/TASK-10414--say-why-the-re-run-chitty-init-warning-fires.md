---
title: Say why the re-run chitty init warning fires
status: planning
labels:
  - owner:plan-loop
created: 2026-12-07
moved_from: TASK-PEQWG8
---

## Description

The user ran `chitty init --autocommit` in taidy just before a planning session on 2026-12-04 (commit `9a39b63 chitty: initialize and enable autocommit`, which wrote `chitty_version = "0.10.0"` to `chitty.toml`). During the session `chitty --version` was 0.11.0, and every Chitty command, including each step of a chained `&&` sequence, printed `warning: re-run chitty init to refresh repository setup`. That came to dozens of identical lines in agent context. `chitty check` added `AGENTS.md: warning: the Chitty guide block does not match workflow = "runner"; re-run chitty init`, though `workflow = "runner"` had not changed and `init` had just written that block.

Neither message said what was stale. The cause seems to be that the binary was newer than the version recorded by the last `init` (0.10.0 vs 0.11.0), so the managed block text had changed. But an agent cannot tell that from the warning, and to the user it looked as if the `init` they had just run had not worked. Agents are told not to run `init` themselves without reason, so the warning was only noise for the whole session. A later `chitty init` (commit `f246b23 chitty: upgrade repository setup`) cleared it.

Suggested:
1. Name the cause, for example `warning: chitty.toml was set up by chitty 0.10.0; this is 0.11.0. Run chitty init to update AGENTS.md and chitty.toml.`
2. Print it once per process at most, and consider only from `check`, `list`, and `guide`, not from every write.
3. In the `check` guide-block warning, say that the block differs from what this version would write, not that it fails to match `workflow`.

Related, same commit: `chitty init` 0.11.0 still writes trailing comments on long key lines in `chitty.toml` (`work_model = "..." # default for work sessions`), the pattern behind the npm taplo panic reported separately.

## Notes

### 2026-12-07T21:40:14Z kind-ochre-toad

Suggestion origin: taidy

## History

- 2026-12-07T21:40:13Z kind-ochre-toad → backlog
- 2026-12-07T21:40:14Z kind-ochre-toad: changed notes
- 2026-12-07T21:40:35Z kind-ochre-toad: renumbered from TASK-PEQWG8
- 2026-12-07T22:21:09Z kind-ochre-toad backlog → to-plan
- 2026-12-07T23:30:58Z plan-loop: changed owner
- 2026-12-07T23:30:58Z plan-loop to-plan → planning
