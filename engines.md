# Engines

foreman contains no engine code. It points at two public repositories and
explains how they compose. Read the doctrine here; run the engines there.

Commits below were read from the working copies on 2026-08-19 and are recorded
per-file in [`MANIFEST.json`](MANIFEST.json), which `scripts/sync.py` refreshes.
The manifest is authoritative; this page is prose about it.

## setpoint — the loop, fleet and campaign engine

**`github.com/jeffdhooton/setpoint`** — MIT, Python 3.11+, macOS/Linux.

| | |
|---|---|
| Pinned at | `b6e9de3` |
| Branch read | `main` |
| Public trunk | `main` |

A closed-loop engine: given a spec file it runs
DISCOVER → PLAN → EXECUTE → VERIFY → ITERATE until the work passes a real,
deterministic gate or hits an iteration, budget or wall-clock limit. Its
default executor drives a cheap frontier-class model through its own
tool-calling loop; alternatively it shells out to the `claude` or `codex` CLI
and lets that agent own the EXECUTE stage. Either way the gate — not the
model's self-assessment — decides when the work is done.

> **`kimi` is listed in the engine table and has not been observed to execute.**
> Its argv carried a flag the CLI refuses alongside prompt mode, so every
> invocation exited on an argument error before reading the prompt — for as
> long as the engine had been "supported", behind a test that asserted the flag
> was present. The flag is gone (`aa88623`); whether kimi's prompt mode may use
> tools at all is still unverified, and that is what decides whether it can be
> a fleet member or only a reviewer. Treat the two-engine configuration as the
> one with evidence behind it. See
> [invariant 30](doctrine/invariants.md#30-an-absence-is-only-evidence-if-the-method-could-have-produced-a-presence).

Layers, in the order the doctrine chapters cover them:

| Layer | Command | Chapter | Status |
|---|---|---|---|
| Loop | `setpoint run <spec>` | [01](doctrine/01-the-loop.md) | shipped |
| Fleet + rooms | `setpoint fleet plan` / `fleet run` | [02](doctrine/02-fleets.md) | shipped |
| Campaign | `setpoint fleet campaign` | [03](doctrine/03-campaigns.md) | shipped |
| Supervisor | `setpoint fleet supervise` | [03](doctrine/03-campaigns.md) | shipped, **unproven** |

**The campaign layer merged to `main` on 2026-08-17** after six live smoke
runs, was then run nine times against a real product build with a person
restarting it every 45 minutes, and on 2026-08-18/19 ran **14 hours 40 minutes
unattended** over ten waves. Chapter 03 covers all three, newest last. The
supervisor is shipped code that has never been exercised by a live failure;
chapter 03 says so where it is described, and the unattended run did not change
that — the campaign never stopped for a reason the classifier exists to tell
apart.

Worth reading in the engine repo:

- `README.md` — install, quickstart, CLI surface
- `docs/fleet-rooms.md` — the fleet and campaign runbook
- `docs/retros/` — the source of [`retros/`](retros/) here
- `setpoint/deliver.py`, `setpoint/spec.py`, `setpoint/fleet.py`,
  `setpoint/decompose.py` — the comments encode specific failures; several
  entries in [`doctrine/invariants.md`](doctrine/invariants.md) cite them
  directly

## scry — code intelligence, rooms and memory

**`github.com/jeffdhooton/scry`** — single static Go binary, no runtime
dependencies.

| | |
|---|---|
| Pinned at | `001ce1e` |
| Branch read | `main` |

A unified code-intelligence daemon: pre-computed semantic indexes across code
symbols, git history, database schemas, HTTP traffic, a cross-domain graph, and
a global episodic memory, exposed as millisecond-latency local queries through
one daemon and one MCP server (27 tools across 6 domains, plus the room tools).

It plays three roles in this system — the index every agent queries, the room
server a fleet coordinates through, and the memory graph that resolves
referents across sessions. See [04-memory.md](doctrine/04-memory.md).

Worth reading in the engine repo:

- `README.md` — install, `scry setup`, the agent routing block
- `docs/MEMORY_SPEC.md` — the memory domain design
- `docs/DECISIONS.md` — architectural decisions

## What is not in either repository

The connective tissue, which is what foreman is:

- the operating skills, which live in a private dotfiles repository — seven of
  them are allowlisted and copied into [`skills/`](skills/) here, and that
  copy is the only public form they have
- the invariants (`doctrine/invariants.md`), which live in incident memory and
  scattered code comments
- the argument for the review layer (`doctrine/05-review-layer.md`), which
  lives in an SDD ledger nobody would find

## Drift

Doctrine chapters are written against the pins above. Retros and invariants are
historical and do not rot — an incident that happened stays happened, whatever
the code does next. Chapters describing current behavior can drift, and
`MANIFEST.json` plus these pins are how you tell.

Re-pin with `python3 scripts/sync.py`, which reads the commits from the local
working copies rather than trusting this page.
