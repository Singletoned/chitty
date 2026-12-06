# IDs

- `<PREFIX>-<n>`, such as `TASK-13`. The ID is not repeated in frontmatter.
- `PREFIX` is `[A-Z]+` for `tasks/` (`TASK` for new repositories; custom
  prefixes keep working). It does not name a type: a ticket's type can change
  but its ID cannot, so type is a label. Tickets in other `chitty/`
  directories, such as `HUMAN-` and `BACKLOG-` tickets, keep their IDs and can
  be shown, listed, edited and archived, but `chitty next` and `chitty run`
  never select them.
- `n` is unpadded: one above the highest number in the ticket files of the
  main checkout with the current prefix, active or archived, committed or not (with
  `archive = "delete"`, also numbers deleted on any branch). Only `main`
  hands out sequential numbers; elsewhere new tickets get provisional IDs.

## Filenames

- `<ID>--<slug>.md`, or `<ID>.md` when the slug is empty.
- The slug comes from the title: lower case, `[a-z0-9-]`, hyphens collapsed, at
  most 60 characters, empty without ASCII letters or digits. It never contains
  `--`, so the ID is everything before the first `--`.
- `edit --title` renames the file (`git mv` when tracked); `chitty fix` renames
  stale slugs. The slug only makes `ls` readable, so renames break nothing.

## Collisions

- Uncommitted tickets in other worktrees and unpushed work elsewhere are not
  visible, so they can collide. `chitty check` reports the files;
  `chitty renumber PATH` gives one the next number ([CLI](cli.md)); a unique
  ticket can also be selected by ID.
- Moving the highest-numbered ticket out of a context lets its number be
  reused; accepted.

## References

- Commands take `TASK-13` or bare `13` for `tasks`.
- Stored references (`depends_on`, `moved_from`) are always full
  `PREFIX-n`.
