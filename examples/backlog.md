# Backlog: scheduling

The campaign reads this file, plans each wave from the epics that are ready,
and commits its own updates back onto the base branch after every wave — so it
doubles as campaign history and as the resumption point after a crash.

Format rules that are load-bearing:

- A line starting with `- [` is an item. Anything else is prose and ignored.
- `- [x]` is done. `- [ ]` is open.
- `(depends: a, b)` is the *only* sequencing mechanism. A malformed clause is a
  hard parse error, not a silent empty list — a blocked epic that looks ready
  is how wave 1 ends up running four members in parallel against an empty
  repository.
- Order matters. A `repair-*` epic is inserted at the front and therefore runs
  next.
- Names must be unique, and must survive being written and re-read.

Wave 1 is deliberately one epic with no dependencies. Boundary pressure is
highest when the repository is empty; every later wave consumes something
already settled.

---

- [ ] data-layer: schema, migrations, and the shared week payload types
- [ ] slots-endpoint: GET a week of slots for a resource (depends: data-layer)
- [ ] week-view: render the week from the endpoint (depends: slots-endpoint)
- [ ] rules-admin: CRUD for recurring availability rules (depends: data-layer)
- [ ] rules-engine: expand recurring rules into slots (depends: data-layer)

---

What it looks like mid-run, after a rejected member. The campaign wrote both
lines itself:

    - [ ] repair-week-view: repair week-view: reported success but delivered no
          branch — its work was never committed, so there is nothing to merge
          and its epic stays open
    - [ ] week-view: render the week from the endpoint (depends: slots-endpoint,
          repair-week-view)

The dependency on its own repair epic is added automatically. Without it both
epics are dependency-free, both sit at the front, and the next wave plans the
same work twice. Leave it in place if you are hand-editing the file; `ready()`
releases the original as soon as the repair is `[x]`.
