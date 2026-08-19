# 1. The loop

The unit of work is a **loop**, not a prompt.

A loop is a YAML spec handed to setpoint, which then runs
DISCOVER → PLAN → EXECUTE → VERIFY → ITERATE until the work passes a real,
deterministic gate or hits a stop condition. The model does not decide when it
is finished. The gate does.

Engine: [`github.com/jeffdhooton/setpoint`](https://github.com/jeffdhooton/setpoint).
This chapter is the doctrine around it — what the fields mean in practice and
which defaults are non-negotiable. The CLI reference lives in the engine's own
README.

## The thesis

Loops beat one-shot prompting, but only when two things hold:

1. **The verify gate is real** — an exit code, not a judgment. `pytest -q`,
   `npm run check`, `go build ./...`. Something that can fail without asking
   anyone's opinion.
2. **The loop is affordable** — because the whole value proposition is running
   it more than once.

If nothing can automatically fail the work, it is not a loop, it is an
expensive script. The `loop` skill is written to refuse in that case rather
than author a spec that cannot verify itself.

## The five stages

**DISCOVER** reads the context the spec names: files, notes, and optionally a
scry query. For agent engines (`claude`, `codex`, `kimi`) this stage is mostly
vestigial — those engines do their own exploration inside EXECUTE — which is
why the fleet layer appends coordination context to the *goal* rather than to
the notes. A field the executor never reads is not a channel.

**PLAN** produces an approach. Again, agent engines supply their own; the
planning client is a no-op for them.

**EXECUTE** is the model doing the work, either through setpoint's own
tool-calling loop (the DeepSeek path) or by shelling out to `claude -p` /
`codex exec` and letting that agent own the stage.

> A supported engine is one that has been observed to execute, not one whose
> argv-building test is green. `kimi` was listed here for months while every
> invocation exited on an argument error before it read the prompt, because the
> test asserted the flag setpoint intended to pass rather than that the CLI
> accepts it. See
> [invariant 30](invariants.md#30-an-absence-is-only-evidence-if-the-method-could-have-produced-a-presence).

**VERIFY** runs the gate. Two gate types:

- **command** — a shell command, exit code decides. The trusted half.
- **judge** — a rubric scored by a *different* model, with objective criteria
  split out into deterministic `checks:` that fail fast. Reserved for work
  where "done" is genuinely a judgment call.

**ITERATE** feeds the gate's failure output back as the next iteration's
context and goes again, until a stop condition fires.

## Scoped and broad gates

A single gate has to answer two different questions: *did this worker do its
job?* and *is the repository healthy?* Conflating them is how verified work
gets reported as failure.

So a spec can carry both. `verify.scoped_command` is the task's own gate — the
one that drives iteration. `verify.command` is the repository's own check. The
loop then distinguishes:

| Scoped | Broad | Status | Meaning |
|---|---|---|---|
| green | green | `passed` | done |
| green | red | `completed-capped` | this worker's job is verified; the repo is red for reasons outside its task |
| red | — | `stopped` / failure | not done |

`completed-capped` is a terminal **success**. It exists because a red
repository-wide gate is the normal state of an early multi-wave build, and
without it every member of every wave reports failure. Read
[invariants 6 and 7](invariants.md) before assuming any status string means
what it says: this one has caused more trouble than any other single field in
the system.

## Stop conditions

- `stop.max_iters` (default 8) — bounds a member that **repeats**. Note that
  each in-loop review round re-enters the cycle with a fresh count; it is a cap
  per entry, not per member.
- `stop.no_progress_after` — **the one that matters for a broken gate.** Four
  members once burned all six iterations against byte-identical gate feedback.
  Raising the cap would have doubled the waste; stopping when nothing changes
  surfaces a broken gate at iteration 3.
- `stop.wall_clock_secs` — **the only one that bounds a hang**, and for a long
  time nothing set it. Campaign members were planned with no `budget:` block at
  all, so the executor fell back to its own 1800-second per-turn timeout and a
  wedged subprocess could run for hours. It defaults to 5400 for a planned
  member now, and it spans the member's whole life including every review
  round. A member the clock stops ends `out_of_time`, deliberately not the same
  status as a spend cap. See
  [invariant 31](invariants.md#31-bound-the-failure-you-actually-have).
- `budget.max_usd` / `max_tokens` — meaningful only on the API-metered engine.
  For the CLI engines, tokens bill through the vendor's own subscription and
  are not visible to setpoint's accounting at all, which is why the wall clock
  and the iteration count carry the whole load there.

## Isolation and delivery

Non-negotiable defaults, in the sense that every skill that authors a spec sets
them and none of them are worth "just this once":

- `workspace.worktree: true` with `branch: loop/<name>`. Every loop runs in its
  own linked git worktree. The trunk is never checked out by a run.
- `workspace.prepare` — a command run once per fresh worktree. Fresh worktrees
  have no build output, so a gate needing `dist/` fails cold through every
  iteration. Five of five members died this way one night; auto-detection
  brought it to zero for nine the next.
- **`deliver.merge` is refused, twice over.** Load time and run time, on the
  grounds that `deliver()` can be called without going through the loader. See
  [invariant 1](invariants.md#1-the-loop-never-merges).
- Delivery is branch → commit → optional push → optional PR. A capped run gets
  the branch and a report and nothing else: nothing whose repository-wide gate
  is red may reach a remote or a tracker.
- Delivery excludes setpoint's own scaffolding from the commit by pathspec —
  the derived port file and the worker's orientation cache. `git add -A` swept
  both into a real PR before that exclusion existed.

## Authoring: outcome, not steps

The goal field is an **outcome** — what is true when the work is done — never a
step list. If a user hands over steps, they are translated back into the
outcome they were aiming at, and any real constraints move into house rules.

This comes from the kickoff method (`skills/kickoff/`), which is the front half
of the same idea: give the model the goal, fence it with a small number of
invariants, hand it a hard bar it cannot argue with, and never let it grade
itself. In loop terms: the goal is the outcome, the house rules are the
invariants, the verify gate is the done bar, and the cross-engine judge is the
fresh-context grader.

Where specs live: with the **target repository**, at
`<repo>/.setpoint/<name>.setpoint.yaml`. They are project content, not personal
configuration.

## What to read next

- [02-fleets.md](02-fleets.md) — many loops at once, coordinated.
- [invariants.md](invariants.md) — the rules this chapter alludes to, each with
  the failure that produced it.
- `skills/loop/SKILL.md` — the authoring procedure an agent follows.
- The engine's `README.md` and `docs/fleet-rooms.md` for the CLI surface.
