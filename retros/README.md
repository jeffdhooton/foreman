# retros/

Copied verbatim from `setpoint/docs/retros/` by `scripts/sync.py`. Do not edit
them here.

These are the audit substrate: forensic accounts of a real autonomous system
failing in ways that were invisible from its own output. They are the primary
evidence behind most of [`doctrine/invariants.md`](../doctrine/invariants.md),
and they are the artifact this repository most wants to trade for its
equivalent from another practitioner.

Read them in date order.

## 2026-08-13 — the first real fleets

Two coordinated fleets shipping one feature end to end: 6 member runs, ~90 room
messages, 6 PRs merged, the target independently verified. On the surface, a
success.

The retro is 19 numbered findings about the *coordination system*, deliberately
excluding application bugs. The one that matters most is first: **`passed`
fired before review resolved** — a member was declared passed while its
reviewer was mid-CHANGES on real findings, which makes "passed" a false signal
at exactly the moment an operator acts on it.

Also here: worktrees cut 236 commits behind origin, a declared gate that
diverged from the repository's own CI, duplicate PRs from two layers each
opening one, review routing by broadcast-and-hope, and run state that was
global per spec name so a second wave overwrote the first's.

## 2026-08-14 — the second pair of fleets

The important one.

> Two fleets, nine members, ~11,000 lines of work produced. **Nine of nine
> members were reported as failures. Every one of those reports was wrong or
> misleading.** [...] This retro is about why a system that did the work could
> not tell anyone it had.

The root cause is the first finding: **the gate contract was invisible to the
worker.** Every scoped gate required a named test or phrase that appeared only
inside the verify command — which the agent never sees. Nine workers
implemented the behavior correctly and were refused by a contract they had no
way to read. One wrote five tests covering the contract exactly and was marked
`stopped`.

The invariant it produced is the sharpest sentence in either document:

> A gate the worker cannot read is not a gate, it is a trap. **A gate must be
> satisfiable by an agent that has read only the goal.**

## Why these are worth reading even if you never run setpoint

Almost nothing in either retro is specific to this engine. They are about
properties any multi-agent system needs and mostly lacks:

- a status vocabulary that can distinguish "did nothing" from "did everything"
- a gate whose contract is legible to the thing being gated
- a failing producer that tells its dependents it failed
- a baseline established before the run, so inherited failure is attributable
- feedback that names what failed, rather than printing evidence of success
  next to a red verdict

Every one of those was learned by shipping without it.

## What is deliberately not here

The `**FIXED**` annotations throughout are the maintainer marking items closed
against specific commits. They are kept because they show the loop closing, and
because an unannotated finding list would read as a system that never learned.
The fixes themselves live in the setpoint repository — see
[`engines.md`](../engines.md).
