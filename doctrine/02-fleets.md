# 2. Fleets

A **fleet** is N loops running in parallel against one repository, coordinated
through a shared room, reviewing each other across engines.

One command decomposes an idea into member specs; a human approves the plan;
the members run in isolated worktrees and deliver PR-only.

```
setpoint fleet plan idea.md --repo <ABSOLUTE path> --engines claude,codex
  -> survey the repo, then plan against what it found
  -> fleets/<idea-stem>/: survey.md, plan.md, tasks.json,
     <task>.setpoint.yaml per member, fleet.yaml

  [APPROVAL GATE — a human reads plan.md and edits member specs]

setpoint fleet run <bundle>/fleet.yaml
  -> create a scry room, post every task to its board
  -> run members concurrently in linked worktrees
  -> deliver the branch, then cross-engine review INSIDE the member's own
     loop, while its worktree still exists: CHANGES goes back to the member
     that wrote the code, bounded at 2 rounds
  -> deliver PR-only; report.md carries the full room transcript
```

**The review moved inside the loop**, and the ordering above is load-bearing:
the reviewer needs the delivered branch to diff, which only exists after
`deliver()`, and the member needs its worktree to fix anything, which the
`finally` removes on the way out. That window is the only place both are alive.
See [03-campaigns.md](03-campaigns.md#the-reviewer-is-answered-inside-the-members-own-loop).

## Planning is a survey, not a transcription

`fleet plan` surveys the repository read-only before it plans anything, and
plans against what it finds. If the survey concludes the work already exists,
the command **refuses to plan** and says NOTHING TO BUILD — which is a success,
not an error.

This is [invariant 2](invariants.md#2-the-survey-outranks-the-tracker), and it
is the single highest-leverage rule in the fleet layer, because everything
downstream is expensive and planning is not.

Two more things the planner does that are easy to underrate:

- It detects the repository's **own required check** (`bar`, `ci`, `check`,
  `verify`) and wires it in as each member's broad gate, with the task's own
  command as the scoped gate. A member gate that skips the repository's real
  check lets a PR pass green while the repository's own required check is red —
  which happened, and was caught only by a reviewer's initiative.
- It **assigns a named cross-engine reviewer per task at plan time**, not at
  review time. See [invariant 16](invariants.md#16-route-work-to-a-named-recipient-decided-in-advance).

## The approval gate is the point

Nothing runs until a human reads `plan.md`. This is not ceremony: it is the
only cheap moment in the whole pipeline. The plan is text; the run is N agents
with iteration budgets.

The operator's job at this gate is to check the things the planner is
systematically bad at — whether the boundaries are right, whether the verify
commands are satisfiable, whether the base branch is the one the repository
actually integrates on, whether a repository with no remote needs
`deliver: {push: false, pr: false}` on every member.

## The room

Members coordinate through a **scry room**: a task board plus a message
channel, served by the scry daemon over MCP, reachable by every engine through
its own MCP configuration.

The protocol every worker follows is `skills/room-worker/SKILL.md`. Its
essentials:

- **Claim before working.** One task per claim, never work an unclaimed task.
- **Negotiate contracts before building a boundary.** The producing side posts
  a concrete shape — routes, types, names — and waits for the consuming side to
  post an explicit acceptance. Implementing before acceptance, or deviating
  silently afterward, is *"the one failure the room exists to prevent"*.
- **Poll at natural pauses**, carrying a cursor, and honor what has arrived.
- **Post handoffs naming the exact artifact** when your output unblocks a
  dependent.
- **Request review from the named reviewer**, in-thread, and answer every
  finding in-thread — fix and reply, or argue with evidence.
- **Never open the PR yourself.** Delivery opens exactly one per branch.
- **Fail loudly.** A blocked worker posts what state it left things in and
  marks the task abandoned, which clears the claim so a relaunched worker can
  pick it up. *"The channel history is the next worker's memory: write the
  message you would want to read."*

### The orientation cache

A worker's worktree survives between iterations; its context does not. Each
worker keeps `.setpoint/orientation.md` in its worktree — room ids, the last
read cursor, accepted contracts, environment gotchas already cleared, where the
work stands, and the single next action if this iteration is cut off. It is the
first thing read and the last thing updated.

This exists because workers were re-reading the protocol skill and
re-exploring the repository *every iteration*. Two members on one engine burned
all six iterations and committed **zero lines** doing that, while three members
on the identical setup with a different engine produced 957–2,951 line diffs.
The skill now says it plainly: *"If you find yourself re-orienting on iteration
3, you are the failure this cache exists to prevent."*

The cache is private to the worker. Coordination still goes through the room —
it must never become a second, private channel.

## Statuses mean different things at different layers

| Status | Layer | Meaning |
|---|---|---|
| `passed` | loop | the gate went green |
| `completed-capped` | loop | scoped gate green, repo-wide gate red |
| `out_of_time` | loop | the member's wall clock ran out — in every observed case, a hung engine subprocess |
| `budget_exhausted` | loop | a spend cap an operator chose. **Not** the same event as the one above, which is why they were split |
| `gate-passed` | fleet | gate green, review **not** resolved |
| `changes-requested` | fleet | gate green, reviewer asked for changes and the in-loop rounds did not settle it |
| `review-approved` | fleet | gate green and review resolved — the real success |
| `unreviewed` | fleet | single-engine fleet, cross-review impossible by construction |
| `did-not-start` | fleet | no worktree was ever created, so no branch, no run state, no report |

Only `review-approved` (and, with a caveat, `unreviewed`) counts as a
fleet-level success. `unreviewed` is always listed under "Needs a human", so it
is never silently accepted.

**`did-not-start` exists because a member that never ran used to be reported
with the same word as one that ran for an hour and crashed** — `error`, one
line, with a pointer to a run log that did not exist because nothing had
written one. An epic nobody attempted was indistinguishable from an epic that
ran and failed. Its line now claims only what git and the file system agree
with.

**The statuses the merge step never sees are the expensive ones.** A campaign
marks a wave's epics done only when every member is accounted for. `gate-passed`
and `out_of_time` are outside the mergeable set, so a single member holding one
of them used to hold its whole wave's epics open — eleven finished epics lost to
one member, four times in nine waves. See
[03-campaigns.md](03-campaigns.md#the-zero-close-waves-were-not-about-capping),
which is also where the wrong diagnosis of that pattern is recorded.

**In room mode the fleet remaps loop statuses before anything downstream sees
them.** A `completed-capped` member is presented as `review-approved`. Any
consumer that predicts behavior from a status string is predicting from a
translation — see
[invariant 7](invariants.md#7-never-predict-from-a-status-string-that-another-layer-remaps),
which is the most expensive lesson in this document.

## Failure modes worth knowing before your first fleet

Each of these cost a night. All are fixed in the engine; they are listed
because they describe the *shape* of coordination failure, which will recur in
any system built this way.

- **Worktrees cut from stale refs.** Every worktree in one wave started 236
  commits behind origin.
- **A red baseline nobody mentioned.** The base branch was already failing CI;
  every member inherited it, and nothing distinguished "this worker broke it"
  from "it arrived broken".
- **Duplicate PRs**, because both the worker protocol and the delivery step
  opened one.
- **Run state global per spec name**, so a second wave reusing a member spec
  overwrote the first wave's state and a finished fleet displayed as 3/4.
- **A failing producer's silence**, which makes every dependent rebuild the
  boundary itself: three of four members independently created the same test
  file.
- **Port collisions between worktrees**, which produced a measurement of the
  wrong tree that the agent itself later retracted.
- **A lost race for a worktree.** Twelve members create twelve worktrees
  against one git directory in the same second. One lost, exited 128, and left
  an epic unbuilt — and the entire account of it was one line, because git ran
  with `capture_output=True, check=True` and `CalledProcessError` carries no
  stderr. `git worktree add` exits 128 for at least four unrelated reasons, so
  the exit status classified nothing and the one signal that would have was
  discarded into a pipe. Creation is serialized behind a cross-process `flock`
  now, and git's own words are always kept.
- **A member with no time bound.** Iteration caps bound a member that repeats
  or crashes; nothing bounded one that hangs, and a wave's wall clock is its
  slowest member. See
  [invariant 31](invariants.md#31-bound-the-failure-you-actually-have).

The full accounts are in [`retros/`](../retros/). They are worth reading in
full before running an unattended fleet, and they are the artifact this
repository most wants to trade for its equivalent.

## What to read next

- [03-campaigns.md](03-campaigns.md) — many waves of fleets from one backlog.
- [04-memory.md](04-memory.md) — the daemon that serves the room.
- `skills/fleet/SKILL.md` — the operator procedure.
- `skills/room-worker/SKILL.md` — the worker protocol, verbatim.
