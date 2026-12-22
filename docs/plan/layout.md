# Layout

```
repo/
  chitty.toml
  chitty/
    tasks/
      TASK-2--add-search.md
      archive/
        TASK-1--bootstrap.md
```

- `chitty/` is the root; active tickets live in `chitty/tasks/`, with done
  tickets in `chitty/tasks/archive/`. Only these folders are read, including
  when looking at Git branches. A whole-repository `chitty check` reports any
  other folder containing tickets and asks for `chitty init`.
- `chitty init` moves tickets from old directories such as `human/` and
  `backlog/` into `tasks/`, preserving IDs and archive state. Open unowned
  active tickets from `human/` become human-owned. Colliding paths are refused.
- A missing `chitty/tasks/` directory is empty and created on first write.
  Git does not track empty directories, so a fresh clone may have none.
- Root discovery (CLI and MCP): `CHITTY_ROOT` if set, else the nearest parent
  directory with `chitty.toml` or a `[tool.chitty]` table in `pyproject.toml`.
  Both in one directory is an error; neither found is an error.
