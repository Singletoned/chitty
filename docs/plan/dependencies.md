# Dependencies

- `depends_on` may name a ticket in any context of the same repository
  (`TASK-3` waiting on `HUMAN-1` is the common case).
- An ID that does not exist is a `check` error. An archived ticket is fine.
- `check` warns when a blocked ticket has dependencies and all are done or archived.
- `move` gives the ticket a new ID and rewrites every reference to the old one,
  reporting the files it touched.
- For work in another repository, send a request with `chitty insist` and add its
  `REQ-<n>` ID to `depends_on`. Only a request whose tracked ticket is done
  releases the dependency. Request state comes from local shared records.
