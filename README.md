# praxis

**How the autonomous build flow actually works — the doctrine, not the code.**

Private. Shared by invitation, for comparing development processes.

The engines are already public. The doctrine is not, and the doctrine is the
part that took the damage to learn.

| Piece | Where | Visibility |
|---|---|---|
| setpoint — loop, fleet, campaign | `github.com/jeffdhooton/setpoint` | public |
| scry — daemon, rooms, memory graph | `github.com/jeffdhooton/scry` | public |
| the operating skills | a private dotfiles repository | **private** |
| the retros — what actually broke | inside setpoint | public, unfindable |

praxis is not a copy of the engines and nobody is expected to run it. It is an
extraction of the connective tissue: what composes with what, which rules are
non-negotiable, and which incident bought each one.

---

## The flow in one page

```
   an idea, spoken
        |
        v
  [ kickoff ]  goal not steps · house rules · a hard done bar · a grader
        |         that tries to DISPROVE done · the builder never grades itself
        v
  [ spec ]  ->  [ plan ]        a design doc, then a task-by-task plan.
        |                       Both are read adversarially before any code.
        v
  ~~~~~~~~~~~~~~~ one loop ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
  DISCOVER -> PLAN -> EXECUTE -> VERIFY -> ITERATE
        |                          |
        |                   a REAL gate: an exit code, not an opinion
        |
        v  deliver: branch, push, PR.  NEVER merge.  NEVER deploy.
  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
        |
        v
  ~~~~~~~~~~~~~~~ a fleet: N loops, one repo ~~~~~~~~~~~~~~~~~
  survey the repo  ->  decompose  ->  [ HUMAN APPROVAL GATE ]  ->  run
        |                                                          |
        |   members work in isolated worktrees, coordinating in a  |
        |   scry ROOM: claim a task, negotiate the interface       |
        |   contract BEFORE building a boundary, hand off, and get |
        |   reviewed by a DIFFERENT ENGINE.                        |
        |                                                          |
        v  gate green + review resolved = success. Either alone is not.
  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
        |
        v
  ~~~~~~~~~~~~~~~ a campaign: waves, from a backlog ~~~~~~~~~~~~~~~~
  read backlog -> plan the ready epics -> run a wave -> merge, guarded
        ^                                                      |
        +--- a rejected branch becomes a repair epic at the ---+
             front of the backlog; the campaign keeps going
             an epic is done when its work is on the TRUNK
  ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
        |
        v
  [ review layer ]  per-task review -> fix rounds -> whole-branch review
        |            -> LIVE SMOKE RUN of the real binary
        v
  scry MEMORY: the transcript outlives the run and feeds the next session
```

Read left to right, each stage exists to catch what the stage before it cannot
see. That is the whole argument, and
[doctrine/05-review-layer.md](doctrine/05-review-layer.md) is where it is
defended with numbers.

## How the pieces compose

**setpoint owns execution.** A spec becomes a loop; a loop runs in its own git
worktree; a gate decides when it is done; delivery stops at a branch or a PR.
The engine refuses to merge, at two layers, and that refusal is why every layer
above it had to be built as a layer rather than a flag.

**scry owns knowing things.** Structure of the code, history of the repository,
shape of the schema — pre-computed and answered in milliseconds, so an agent
spends its context on the work instead of on exploration. It also serves the
rooms fleets coordinate in, and a cross-session memory graph that survives the
session it was created in.

**The skills own procedure.** They are what turns "spin up a fleet on this
repo" into the right eight commands in the right order, with the approval gate
in the middle and the invariants intact. They are the part that is normally
invisible, and the reason this repository exists.

**The invariants own the hard edges.** Never merge from inside the loop. The
survey outranks the tracker. A green gate is not a correct result. Never
predict from a status string another layer remaps. Record what the tool said,
not what you concluded it meant. Each is paired with the incident that produced
it, because a rule without its incident is advice, and advice gets negotiated
away at 3am.

## What is in here

| Path | What it is |
|---|---|
| [`doctrine/`](doctrine/) | six chapters: the loop, fleets, campaigns, memory, the review layer, and the invariants |
| [`doctrine/invariants.md`](doctrine/invariants.md) | **start here.** 27 rules, each with the failure that bought it |
| [`retros/`](retros/) | forensic accounts of real autonomous runs failing in ways invisible from their own output |
| [`skills/`](skills/) | the seven orchestration skills, copied verbatim, allowlisted |
| [`examples/`](examples/) | a campaign config, a backlog, an idea file |
| [`engines.md`](engines.md) | pointers to setpoint and scry, with pinned commits |
| [`scripts/sync.py`](scripts/sync.py) | refreshes the copies: allowlist, secret scan, provenance |
| [`MANIFEST.json`](MANIFEST.json) | per-file source path and source commit |
| [`AGENTS.md`](AGENTS.md) | reading order for an agent |

## The two documents that carry the value

**[`doctrine/invariants.md`](doctrine/invariants.md)** — the rules, each with
its incident. This is the file a reader cannot reconstruct from the code, and
the one worth arguing with.

**[`retros/`](retros/)** — three retrospectives from real runs. The second
opens: *"Nine of nine members were reported as failures. Every one of those
reports was wrong or misleading."* The third is the first autonomous *product*
build, where every merge conflict the system reported for a day was the
operator's own commit-message linter, and a survey layer sat on top of that
silent failure reporting 18 of 93 epics complete over two placeholder files.
Those are the artifacts to trade with anyone claiming a large unattended run,
and the thing to ask for in return.

## Provenance and safety

Everything under `skills/` and `retros/` is a **copy**, refreshed one-way by
`scripts/sync.py` and never edited here. The script default-denies (an explicit
allowlist of seven skills out of ~36 upstream, most of which are personal or
client work), scans every candidate file for credentials and private names
*before* writing anything, and refuses the whole sync on a hit rather than
scrubbing afterward — a scrub that runs after the write has already lost.

Two files were withheld by that scan and are recorded as withheld in
`MANIFEST.json` with their reasons. The private half of the scan's word list is
deliberately not committed: a denylist of client names in a repository you
intend to share is itself the disclosure.

## Status

**Milestone 1** — read-only doctrine: this repository.
**Milestone 2** — an installer that wires the skills, MCP servers and daemon
onto a fresh machine. Deferred deliberately; none of it is needed to compare
processes.
