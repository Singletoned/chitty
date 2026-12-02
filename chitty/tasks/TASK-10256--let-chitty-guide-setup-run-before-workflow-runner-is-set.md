---
title: Let `chitty guide setup` run before `workflow = "runner"` is set
status: planning
labels:
  - bug
owner: plan-loop
created: 2026-12-02
---

## Description

Setting up the runner in `~/src/efficio/tiro` (chitty 0.10.0), `chitty guide setup` refused with `Error: chitty guide setup needs workflow = "runner" in the Chitty config`. But the setup guide is the thing that should tell you to set `workflow = "runner"`, and that line is not in the commented template `chitty init` writes to `chitty.toml` (it has `setup`, `check`, `agent_command`, model lines, but no `workflow`). I found it only by copying another repo's config and grepping the README.

Suggestion: let `chitty guide setup` work under any workflow, with step 1 saying to set `workflow = "runner"`; and add `# workflow = "runner"` to the template `chitty init` writes. After changing it, `chitty check` warned that the AGENTS.md block was stale and `chitty init` fixed it; `chitty guide setup` could say that too.

## Notes

### 2026-12-02T15:48:37Z kind-ebony-gannet

Suggestion origin: tiro

### 2026-12-02T18:10:22Z kind-ebony-gannet

Decided (the person, 2026-12-02): `chitty guide setup` only prints information, so it must not refuse under any workflow. Separate from TASK-331.

## History

- 2026-12-02T15:48:37Z kind-ebony-gannet → backlog
- 2026-12-02T15:48:37Z kind-ebony-gannet: changed notes
- 2026-12-02T15:51:12Z kind-ebony-gannet: changed labels
- 2026-12-02T18:10:22Z kind-ebony-gannet: changed notes
- 2026-12-02T18:10:22Z kind-ebony-gannet backlog → to-plan
- 2026-12-02T22:44:46Z plan-loop: changed owner
- 2026-12-02T22:44:46Z plan-loop to-plan → planning
