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

## 2026-08-18 — the first autonomous product build

The first time the system was asked to build a *product* rather than a feature:
nine campaign runs over about eighteen hours against a repository that had
existed for forty minutes.

Two findings dominate it, and they compound.

> **Everything the campaign ever called a "merge conflict" was this
> repository's own `commit-msg` hook refusing a lowercase subject line.**

`git merge` runs `commit-msg` on the merge commit it is about to write, so git
left a fully merged index with zero unmerged paths, identically, on every
branch and every retry. Four hypotheses were falsified by experiment before the
cause surfaced, and it surfaced only after the campaign was changed to record
git's own stderr rather than its own inference about it. Two "it merges fine by
hand" experiments were false negatives for two *different* reasons, both of
them exemptions in the hook.

Meanwhile the survey was marking epics done because the work existed — on the
branches that had just failed to merge. The campaign reported **18 of 93 epics
complete while the web application held two placeholder files**. A false-success
accounting layer sitting on a silent failure is the most dangerous shape in the
system, because it removes the signal that would have brought someone to look.

The retro also carries the defect arithmetic for the whole campaign effort
(17 plan-mandated Importants across six per-task reviews, 2 Criticals from the
whole-branch review, then three more Criticals from the first live smoke run
that 506 passing tests had missed), what the cross-engine reviews genuinely
caught — including a cross-tenant SQL injection reproduced with a working
exploit string — and an honest account of how much of the loop was still a
human at roughly one wrong hypothesis per 45 minutes.

Invariants 21 through 27 come from this run.

## 2026-08-19 — fourteen hours unattended

The first stretch with nobody watching: **14 hours 40 minutes**, ten waves,
twelve members each, 206 commits on a trunk that stayed green. The previous
longest unattended stretch was 2 hours 56 minutes.

The number is the least interesting part of it. Read the epics-closed column
instead:

```
12, 12, 0, 0, 12, 0, 0, 12, 0, 0
```

Every one of those waves merged real work and produced a locally reasonable
report. **The failure only exists in the column**, and nothing printed the
column until a convergence report was added for an unrelated reason.

Three things make this retro worth the read beyond the mechanics.

**The first diagnosis was wrong.** Zero-close waves were blamed on capped
members — the loud, visible signal that appears all over those waves. Capping
does not correlate with them at all. The exact correlation, nine waves out of
nine, is "one member came back with a status the merge step never sees",
printed as a single line in a generic bucket.

**A cheap gate on the merge path let a red trunk feed itself.** Branches were
admitted by `typecheck` while members were judged by `checks`, so a branch that
compiled and broke tests landed; the wave then filed one repair epic, and every
member of the next six waves was cut from a trunk they could not satisfy. The
fix is the doctrine worth taking away: validate with the gate you judge by, and
batch the validation so the stronger gate is the affordable one.

**A rejected option is recorded with its measurement.** *Rebase and retry* was
proposed for five branches that conflicted on one append-only registry file,
and was measured: `git rebase` conflicts identically on the same hunk and would
have rescued none of them. It was declined, and the declining is in the record.

Invariants 28 through 32 come from this run.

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
