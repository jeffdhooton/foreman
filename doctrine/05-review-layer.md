# 5. The review layer

This is the chapter the rest of the repository exists to support.

The claim is narrow and it is measurable: **on this evidence, the review layer
caught defects the generation layer could not prevent, and no amount of care in
planning moved them upstream.** Not "review is good practice". Not "AI code
needs a human". Something more specific and more uncomfortable — a plan written
with unusual care, transcribed faithfully, and self-reviewed by its implementer
still shipped 17 Important defects into review, and every one of them was
traceable to the plan itself.

## The layer, in order

```
brainstorm  ->  spec  ->  plan  ->  per-task implement  ->  per-task review
                                          ^                       |
                                          +-------- fix round <----+
                                                        |
                              whole-branch review  <----+
                                        |
                                  live smoke run
                                        |
                            a real target, real conditions
                                        |
                              a long run, nobody watching
```

Each arrow is a context boundary. The implementer never grades itself; the
reviewer never wrote the code; the whole-branch reviewer never saw a single
task in isolation; the smoke run never read the code at all and drives the real
binary against a throwaway target. Every stage exists because the stage before
it has a blind spot the next one can see and it cannot.

The engine-side halves of this are documented in
[01-the-loop.md](01-the-loop.md) (the gate, the fresh-context grader) and
[02-fleets.md](02-fleets.md) (cross-engine review inside a room). This chapter
is about the human-directed version — the one that runs when a change is too
consequential to hand to a loop.

## The evidence

One branch: the campaign branch in setpoint, adding the campaign layer, since
merged to `main`. Six planned tasks, roughly 18 commits, about 146KB of diff. Every number below
comes from the SDD ledger at
`setpoint/.superpowers/sdd/2026-08-17-fleet-campaign/progress.md` and the smoke
reports beside it. Nothing here is estimated.

### Before any code was written

A pre-flight pass read the plan against the code it referenced and found
**three defects in the plan's own text** — a dead branch left from an abandoned
mechanism, an argv-matching order trap in a test harness, and a test seam that
would have made the suite write into the operator's home directory. All three
were transcription errors, not design questions. Fixing them cost nothing;
letting an implementer discover them would have burned a fix round each.

That is the first data point: **the plan was wrong before anyone read it
carefully, and reading it carefully was cheap.**

### Per-task review

| Task | Reviewer verdict | Important | Minor | Fix rounds |
|---|---|---|---|---|
| 1 | spec ✅, quality Approved | 2 | 3 | 1 |
| 2 | spec ✅, quality Needs fixes | 3 | 2 | 1 |
| 3 | spec ✅, quality Needs fixes | 4 (+1 ⚠️) | 3 | 2 |
| 4 | spec ✅, quality Needs fixes | 3 | 3 | 2 |
| 5 | spec ✅, quality Needs fixes | 3 | 2 | 1 |
| 6 | spec ✅, quality **Approved** | 2 | 2 | 1 |

**17 Important findings. The reviewer labeled all 17 plan-mandated** — meaning
the defect was written into the plan, the implementer transcribed it correctly,
and the implementer's own self-review passed it. Nothing an implementer could
have done differently would have caught them, because the implementer was doing
exactly what it was told.

Two rows deserve emphasis:

- **Task 6 was "Approved" and still carried 2 Importants.** The verdict only
  means the implementer did not deviate from the plan. Approved-with-Importants
  still enters the fix loop. A repo where "approved" ends the conversation
  would have shipped both.
- **Task 3, the frozen-path guard, went from 7 tests to 17 across two fix
  rounds.** All four Important findings were bypasses of the single guard the
  whole design leans on: git C-escaping non-ASCII paths behind a quote so the
  prefix match fails; rename detection inherited from ambient gitconfig; config
  entries written `./packages/shared/` matching nothing and silently protecting
  *nothing*; and a two-dot diff range that was correct only by luck, via an
  invisible cross-guard invariant. Every one of them was in the plan's own
  reference code.

### Fix rounds are not free of the same problem

Three findings were introduced *by fixes*, and found by the re-review of the
fix:

- Task 3's fix instruction said "then `git checkout <base>`" without saying to
  check the result — while every neighbouring git call in the module was
  returncode-checked. A silently failed checkout would have pointed the frozen
  path diff, the merge target and the revert base at the wrong ref while
  reporting success.
- Task 4's fix solved a word-order problem with an unbounded `[\s\w]+` span.
  `\s` includes `\n`, so it spliced two unrelated log lines into a false match
  and matched a sentence that explicitly said the quota was fine.

By the fourth consecutive round, the standing instruction to the next reviewer
became: *assume this round introduced something, because four rounds in a row
have either introduced a defect or missed one they were explicitly told to
cover.*

### The whole-branch review

The six task reviews each saw one task. Nobody had judged the six modules as
one system. The whole-branch review was dispatched over the full 18-commit
diff, on the most capable model available, with three specific instructions:
look for **cross-task integration** defects; triage the deferred-minor list;
and treat the **spec** as binding rather than the plan, *because the plan's own
code blocks had by then proved defective 14 times.*

Verdict: **DO NOT SHIP. 2 Critical, 7 Important, ~10 Minor — every finding
reproduced against real throwaway git repositories.**

- Critical 1: the campaign wrote its wave artifacts into the target repository,
  and then its own merge guard refused to merge because the tree was dirty.
  Zero merges possible on any real target, dying at wave 1 after paying for a
  full survey, plan and parallel agent run.
- Critical 2: a crashed member was invisible to the wave-completion predicate,
  so the campaign marked every epic done and exited 0 with "backlog empty".

Both are the same shape: **a ruling in one module violating an assumption in
another, invisible to any single-task review.** That shape is the reason this
stage exists, and it is exactly what six competent per-task reviews could not
see.

### And then the smoke run saw what review could not

After the fix wave (473 → 497 tests), a re-review (all 12 addressed), a
sentinel fix wave (→ 504), and one more one-line fix, the branch stood at **506
passing tests and two whole-branch review rounds behind it**.

The first live run of the actual binary against a scratch repository found
**three Criticals and four Importants, none of them visible to any of that** —
including a campaign that wrote artifacts into its own target repository and
then refused to merge because the tree was dirty, and orphaned worktrees that
bricked every subsequent wave with exit 128, forever, making the design's
crash-resume claim false.

Run 2, against the fixed branch: *"still NOT SAFE"* — four of seven fixes held,
one was **dead code on the real path**, one destroyed work it should not touch;
two new Criticals and four new Importants. Run 3: *"NOT SAFE, but this is the
first round that is close"* — every run-2 defect addressed, two fixes scoped
slightly too narrowly, each leaving a live hole.

Test count across the whole arc: 380 → 473 (task work) → 497 (whole-branch
fixes) → 506 → 536 → 558, and on past 740 as the layer was extended. The suite
roughly doubled and then doubled again, and the suite was never the thing that
found the Criticals.

### And then the product build saw what the smoke runs could not

Runs 5 and 6 signed the branch off, it merged, and it was pointed at a real
greenfield product forty minutes later. Nine campaign runs over eighteen hours
found more than all six smoke runs together — including a defect in which
**every "merge conflict" the campaign had ever reported was the operator's own
`commit-msg` prose linter**, and a survey layer that sat on top of that silent
failure reporting 18 of 93 epics complete over two placeholder files.

The smoke harness could not have found either. It ran in `/tmp`, which the hook
exempts; its engines were stubs that could not contradict a task brief; and its
scratch backlog had three epics, not ninety-three. That is a sixth stage, and
the chapter's own argument predicts it: **each stage's blind spot is the shape
of the harness that makes it cheap.** See
`retros/2026-08-18-first-autonomous-build.md`.

### And then fourteen hours unattended saw what a supervised run could not

The nine product runs had a person restarting the campaign roughly every 45
minutes. The next stretch ran **14 hours 40 minutes with nobody watching**, and
the defect it exposed is one no shorter run can produce: the campaign closed
epics in the sequence `12, 12, 0, 0, 12, 0, 0, 12, 0, 0`. Every one of those
waves merged real work and left a locally reasonable report. **The failure only
exists in the column**, and no single wave's output contains it.

That is a seventh stage, and it is a different kind from the six above it. The
first six each look at a *thing* — a plan, a task, a branch, a binary, a real
environment. This one looks at a **sequence**, and the only harness that
produces a sequence long enough to read is time with nobody in it.

Two further properties of this stage are worth stating because they are not
obvious:

- **It found a defect in the diagnosis, not only in the system.** The first
  confident explanation of the stutter blamed capped members and was wrong;
  capping does not correlate with it at all. The correction came out of the
  campaign's own recorded numbers, which is only possible because an earlier
  stage's lesson — record what the tool said — had already been applied.
- **It graded the review layer itself, for the first time, with a number.**
  Cross-engine review used to end at a verdict; the member's worktree was gone
  and a CHANGES verdict became a repair epic for the next wave. Moving the
  review inside the member's own loop, bounded at two rounds, produced **47
  members converging against 6 merging with unresolved findings** across ten
  waves, where the baseline was 8 of 9 merges carrying findings forward. Review
  that the reviewed party can *answer* is a materially different mechanism from
  review that only records.

See `retros/2026-08-19-fourteen-hours-unattended.md`.

## What this argues

**1. The generation layer cannot review itself, and self-review does not
count.** Seventeen Importants passed an implementer's own review because the
implementer was faithfully executing a defective instruction. Fidelity to the
plan is exactly the wrong lens for finding a defect in the plan.

**2. Care in planning does not remove the need for review; it relocates the
defects.** This plan was written carefully, with reference code inline. That
care is why the tasks were transcribable and why the branch converged. It also
means the reviewer's finding list is a list of the *planner's* mistakes. The
plan's code blocks proved defective 14 times.

**3. Review has a resolution limit, and it is one task wide.** Six clean
per-task reviews stacked up to a system with two Criticals in it. Somebody has
to look at the whole thing at once, and be told to look at the seams.

**4. Review has a second limit, and it is the boundary of the code.** Two
whole-branch reviews and 506 tests could not see three Criticals that a live
run found in minutes. Test seams that make a suite fast are the same seams that
hide the composition. Run the real binary.

**4b. A smoke run has a third limit, and it is the boundary of the harness.**
Six live runs signed the branch off and the first real product build broke it
in an hour, on a defect the harness was structurally unable to reproduce. Run
the real binary *in the conditions it will actually meet* — someone's hooks,
someone's paths, someone's scale.

**4c. A supervised run has a fourth limit, and it is duration.** Some defects
are properties of a *sequence* of runs rather than of any run. A person
restarting the system every 45 minutes cannot see them, because each restart
resets the sequence and each individual wave reads as fine. The only instrument
is uninterrupted time.

**4d. Review the reviewed party can answer beats review that only records.**
Measured: 47 members converged on their reviewer's findings inside their own
loops, against a baseline where 8 of 9 merges carried findings forward into a
repair epic and a fresh engine with no memory of the code. The cost of a
finding is not the finding; it is the distance between the reviewer's words and
the context that wrote the code.

**5. Every layer has a false-negative rate, including this one.** Fixes
introduced defects. Re-reviews of re-reviews found more. Three smoke runs did
not converge to safe. The layer's value is not that it terminates — it is that
each stage's blind spot is covered by a stage that does not share it.

## The comparison this is offered for

A peer built a 600-commit repository with no human oversight beyond initial
planning. This branch is 18 commits with the oversight described above, and it
was still not safe to point at a real project after three live smoke runs.

The system it produced has since put **206 commits on a green trunk in 14 hours
40 minutes with nobody watching**, which is a comparable-looking number and is
offered here specifically to argue that the number is not the interesting part.
Over that same run the campaign closed 48 epics and opened 16, spent six waves
building onto a trunk whose own gate was red, and produced a stutter that its
operator's first confident reading got wrong. **A commit count is a measure of
the generation layer.** The thing worth trading is the column of numbers that
shows what the generation layer did to the backlog.

Those two facts are not in contradiction, and the interesting question is not
which number is bigger. It is: **what would have had to be true for the
600-commit run to have surfaced defects of this class, and what did it use in
place of each stage above?**

The honest reading of this evidence is that commit count measures the
generation layer and says nothing about the review layer, and that the defects
which actually threaten an unattended system — a status string another layer
rewrites, a guard disarmed by its own side effect, a tool that dirties the tree
it merges into — are invisible to a green suite and to a confident report. The
question to trade is not "how many commits". It is "what found your Criticals,
and how do you know it found them all".

That is why this repository ships the retros and the ledger rather than a
feature list.
