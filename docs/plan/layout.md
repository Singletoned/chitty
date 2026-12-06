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
  tickets in `chitty/tasks/archive/`.
- Tickets in other `chitty/` directories (such as `human/` or `backlog/` with
  `HUMAN-` or `BACKLOG-` IDs) keep their IDs and can be shown, listed, edited
  and archived, but `chitty next` and `chitty run` never select them.
- A missing `chitty/tasks/` directory is empty and created on first write.
  `init` creates only `chitty/tasks/`. Git does not track empty directories, so
  a fresh clone may have none.
- Root discovery (CLI and MCP): `CHITTY_ROOT` if set, else the nearest parent
  directory with `chitty.toml` or a `[tool.chitty]` table in `pyproject.toml`.
  Both in one directory is an error; neither found is an error.
