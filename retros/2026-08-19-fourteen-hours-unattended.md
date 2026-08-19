# Retro: fourteen hours unattended

> The target repository is a private parity build and is left unnamed
> throughout. It appears below as `<product>`, and its campaign as
> `<campaign>`. Every setpoint path, commit and file name is exact.

The previous retro ends with a person doing by hand what the tool could not do
all day. This one is about the first stretch where that person was asleep.

`setpoint fleet campaign` ran against `<product>` from **2026-08-18 19:22 to
roughly 2026-08-19 10:00 — 14 hours 40 minutes with nobody watching**. The
previous longest unattended stretch was 2 hours 56 minutes. It planned and ran
ten waves (14 through 23), twelve members each, two engines. Measured in
`<product>` with `git rev-list` over that window: **206 commits landed on the
trunk** (61 merge commits, 145 member commits), and 239 commits exist across
all refs, the difference being branches that never merged. The suite the
campaign's own `checks` runs went from roughly 1,750 passing tests to
**4,295**, across 134 → 253 test files. The trunk's own typecheck was green at
every merge.

That is the headline and it is the least interesting part of the run.

**The interesting part is that the campaign stuttered for ten hours in a
pattern nobody could read from its own output**, and that the first confident
explanation of the pattern was wrong. Epics closed per wave, waves 14 to 23:

```
12, 12, 0, 0, 12, 0, 0, 12, 0, 0
```

Sources: `~/.setpoint/campaigns/<campaign>/status.md` (waves 14–23) and its
twelve archived siblings, `~/.setpoint/campaigns/<campaign>/result.json`,
`~/.setpoint/campaigns/<campaign>/run-*.log`, the wave bundles under
`~/.setpoint/campaigns/<campaign>/wave-*/`, read-only `git` in both
repositories, and `.superpowers/sdd/2026-08-17-fleet-campaign/` — the
convergence, fault-injection, autonomy-gaps, worktree-race and wasted-waves
reports. Nothing in `<product>` was mutated to write this.

---

## 1. The stutter, and the diagnosis that was wrong

**Zero-close waves were blamed on capped members. They were not.** **FIXED**
(`Let one lost member cost only its own epic`, c67334d).

A `completed-capped` member — scoped gate green, repository-wide gate red — is
the obvious suspect for a wave that merges work and closes nothing, and it was
the first answer. It is not correlated at all. From `status.md`, waves 14–22:

| wave | closed | merged | the member that did it |
|---|---|---|---|
| 14 | 12 | 7 | — |
| 15 | 12 | 9 | — |
| 16 | **0** | 8 (7 capped) | three members ended `stopped` |
| 17 | **0** | 6 (1 capped) | two members ended `gate-passed` |
| 18 | 12 | 6 (1 capped) | — |
| 19 | **0** | 4, 7 rejected | one member ended `gate-passed` |
| 20 | **0** | 9 (4 capped) | one member ended `stopped` |
| 21 | 12 | 2 (2 capped) | — |
| 22 | **0** | 4 (3 capped) | one `completed-capped`, one `gate-passed` |

Wave 18 closed twelve epics with a capped merge in it and wave 21 closed twelve
with two, while wave 16 capped seven of the eight members it merged and closed
nothing. The exact correlation, nine waves out of nine, is **"at least one
member came back with a status the merge step never sees."**

The rule at fault was one line: a wave marks its epics done only when
`accounted == set(statuses)`, every member either merged or rejected. A member
that reached neither list held the whole batch open. One lost member cost
eleven finished epics, four times in nine waves, and the epics it cost were
replanned from scratch the next wave — which is how the five stranded epics in
§3 came to be stranded.

A member the merge step never saw now gets a repair epic at the front of the
backlog: the same mechanism a rejected member's scope has always used, naming
the member and the status that produced it, claiming no branch it cannot prove.
A member the merge step **was** given and returned in neither list still holds
the wave open — that is a merge step losing a branch and it must stay loud.

**Why the wrong answer was attractive.** Capping is visible. Every capped
member prints a line in `status.md`, and waves 16, 20 and 22 are full of them.
The member that actually caused the zero close prints one line at the bottom of
the same file, in the generic bucket, saying `did not reach merge: gate-passed`
— a status that reads like a near-success. The loud signal was innocent and the
quiet one was the cause.

## 2. Validated by one gate, judged by another

**The merge guard validated each branch with `typecheck` while every member was
judged on `checks`.** **FIXED** (`Hold the trunk to the gate members answer
to`, c6dc43a).

On `<product>`, `typecheck` is `tsc --noEmit` twice over and `checks` is
`npm run typecheck && npm run test` — 4,295 tests. A branch that compiles and
breaks tests therefore passed the per-branch guard and landed. The wave then
ran `checks` on the merged trunk, found it red, and filed one
`repair-integration` epic.

That one epic then had to compete for a slot among twelve, while **every member
of every later wave was cut from that red trunk**. A member cut from a red trunk
cannot pass the repository-wide gate whatever it builds; that is exactly what
`completed-capped` names. So those waves could only cap and merge, adding more
work to a trunk nobody had satisfied. `repair-integration` appears in the
batches of waves 16, 17, 18 and 21 and only merged in 21. Six waves ran on a
red trunk.

Running `checks` per branch would buy the whole suite twelve times a wave. The
fix is to validate the **batch**: merge what the per-branch guards accept, run
`checks` once on the merged trunk, and pay more only when it goes red. A green
wave costs one run of a command the campaign already ran afterwards. A red wave
resets to the commit it started from, **measures `checks` there first** — a red
the wave inherited evicts nobody — and then replays one branch at a time,
evicting each branch that turns `checks` red.

One pass rather than a bisection, deliberately: bisection assumes a single
offender, and two members breaking one gate is the case this exists for.

The second half, `Give a red trunk a wave of its own` (d9e7d33): while a
red-trunk repair epic is open **and** `checks` is red on the trunk at that
moment, the wave narrows to the repairs that fix it. The red is measured at the
moment of the decision, never remembered, so a repair epic left open over a
trunk that has since gone green narrows nothing.

**The doctrine, stated plainly, because it is the most portable thing in this
retro:**

- **Validate with the gate you judge by.** A cheaper proxy gate on the merge
  path is a hole exactly the size of the difference between the two commands,
  and everything downstream inherits it.
- **Batching is what makes the stronger gate affordable.** The reason the
  weaker gate was chosen was per-item cost. Stop paying per item — validate the
  batch and pay per item only on the rare failure — and the real gate becomes
  cheaper than the proxy was.

## 3. One shared file, five finished members, and a rebase that was measured

**Wave 19 rejected five finished members with one reason each: a merge conflict
in `db/migrations/README.md`.** **FIXED** (`Own the file every member appends
to`, 9811556; `Close an epic the trunk already holds`, 93131a5).

That file is a 359-line migration registry. Every member that adds a migration
appends a row to it. No task declared it, and the plan-time claim check — the
guard that stops two tasks claiming one path — compares only what tasks
*declare*. A file nobody claims is invisible to a check about claims.

The fix measures rather than guesses: from the campaign's own delivery branches
(newest 40, `git diff --name-only base...loop/*`), find the paths two or more
members modify, and hand them to the planner. Each unclaimed contested path is
**assigned** to exactly one task — the one already declaring most paths in that
directory — which puts it in that member's `FILES YOU OWN` block and in every
other member's new `FILES YOU MUST NOT EDIT` block. That sentence is what
reaches the agent holding the editor. Frozen paths are excluded, because naming
one as a file to own would be advice to break a different rule.

The merge guard is untouched. It still refuses to resolve a content conflict
and still rejects the branch carrying one. The aim is a wave that never writes
the conflict.

### The rejected option, and why it is recorded

The proposal on the table was **rebase and retry**: rebase a rejected branch
onto the current trunk and merge again, on the reasoning that members all
branch from one base at wave start and are never rebased, which is why they
collide on exactly the append-only files a rebase would usually settle.

It was measured in a scratch repository — a base with a registry, two branches
each appending one row, the first merged:

```
=== plain merge of b into main ===
Auto-merging README.md
CONFLICT (content): Merge conflict in README.md
=== rebase b onto main ===
Rebasing (1/1) Auto-merging README.md
CONFLICT (content): Merge conflict in README.md
error: could not apply a4f7888... b
```

`git rebase` replays through the same three-way merge as `git merge`, on the
same hunk, and conflicts identically. **It would have rescued none of the five
members it was proposed for.** Against no measured benefit, rebasing a delivery
branch mid-campaign rewrites `loop/<member>` — the branch every conflict repair
epic tells an operator the work is safe on, and which the campaign promises
never to touch. Declined; prevention kept instead.

Two other options were declined the same way and are named in the wasted-waves
report rather than silently dropped: speculative execution (members already run
in parallel; the merge is a short serial tail, not the bottleneck) and
topological merge order (`merge_wave` merges `sorted(members)` and ignores
`depends_on`; no instance of the resulting failure is visible in waves 14–22,
so it is named as the next thing to look at rather than changed under a live
campaign).

### The epics the repairs orphaned

Wave 20 rebuilt all five members' work under `loop/repair-*` branches and
merged it. Nothing tied a repair branch to the epic it repaired, so all five
epics stayed open with about 17,000 lines of their work already on the trunk,
and every later wave carried them again.

`setpoint/campaign/superseded.py` closes such an epic only on evidence a
machine can produce, every time, all of it:

1. the epic is open and is not itself a repair epic;
2. its delivery branch exists and `base` does not contain it;
3. that branch **adds at least one file**, and `base` holds **every** file it
   adds — asked of the commit (`git cat-file -e base:<path>`), never of the
   working tree;
4. an earlier wave of this campaign recorded a `verify_command` for a member of
   that name, at plan time, in that wave's `tasks.json`;
5. that command exits 0 on a clean checkout of `base` within its timeout and
   **leaves the tree clean**.

3 and 5 are both required because neither is sufficient. The five epics'
recorded command was the API test suite, which passes on a trunk that never
heard of the epic — so the command alone would close anything. Paths existing
proves files are present, not that they work. Together they say: this epic's
files are on the trunk, and the condition the epic itself was given holds
there.

Anything else leaves it open — no branch, no added file, one missing path, no
recorded command, a non-zero exit, a timeout, a dirtied tree, or any read that
failed. **A re-run costs a wave; a false completion costs the product.**

## 4. The reviewer is answered inside the loop

**FIXED** (`Let a member answer its reviewer in its loop`, 6aac85f).

Cross-engine review used to run after `run_loop` returned — which is after the
member's worktree had already been removed. There was nothing left to iterate
in, so the only available answer to a CHANGES verdict was to merge the branch
and file a repair epic. Fixing one finding therefore cost a whole wave: a
replan, a fresh worktree, and a fresh engine with no memory of the code. Over
seven waves that produced **18 epics completed, 16 added, open work 80 → 78**.

The review now runs inside `run_loop`, after `deliver()` has committed
`loop/<member>` and before the `finally` removes the worktree. That window is
the only place where all three things a fix round needs are alive at once: the
delivered branch a reviewer can diff, the worktree holding the work, and the
`Cycle` whose memory spine, iteration numbering and dollar budget carry
straight on. A second `run_loop` call could not have done it —
`Worktree.create()` runs `git worktree add -B` against the base, which would
have handed the member an empty tree and asked it to start over.

Two rounds by default. The second exists because the first round's fix is
itself unreviewed work, and an incomplete fix is exactly what a reviewer
catches. After the budget the outcome is **exactly what it was**: the branch
merges with its findings, the campaign files the repair epic, `status.md`
reports both. This refines the merge-anyway policy; it does not reverse it.

The re-review goes to the **same** reviewer, and the strongest reason is not
context — the reviewer is a stateless one-shot either way. It is that a fresh
reviewer re-derives its own findings from the whole diff, which is a moving
bar: the member could satisfy round 1 perfectly and still get CHANGES for a new
reason, which is a member that can never converge, which is the failure the
mechanism exists to end. Rubber-stamping is answered in the prompt instead.

**Measured over the ten waves.** Wave 14 merged seven members, six of which had
drawn a CHANGES verdict; all six converged in their own loops and the wave
filed **no** findings repairs at all. Across waves 14–23, `result.json` records
**47 members converging** against **6 merging with unresolved findings**. The
baseline it replaced was 8 of 9 merges carrying unresolved findings and eight
repair epics opened.

Wave-level accounting over the same window: **48 epics closed, 16 added, open
work 72 → 40.** The churn is not gone, but the shape has changed — a wave that
closes twelve and opens none is now the normal wave, and the openings cluster
in the waves §1 and §2 explain.

`status.md` names each member that converged and how many rounds it took, for a
specific reason: a member that converges is reported `review-approved` and
files no repair epic, so without that line **the mechanism working looks
identical to the mechanism never firing**.

## 5. A signal for a backlog that turns over without draining

**FIXED** (`Warn when the backlog turns over but never drains`, 70e1924).

The stop rules asked whether a wave merged. All of them said yes through the
seven-wave sequence above. The one failure mode the campaign was actually in
was the one it could not detect: real work every wave, and a backlog that did
not move.

`remaining_work` counts every open epic, **repairs at full weight**. That is
the decision the whole signal rests on. A repair epic is not new scope — it is
the previous epic not being finished — and the wave that files `repair-alpha`
marks `alpha` done in the same breath. A signal that netted repairs out would
score a campaign that repairs everything it builds identically to one that
finishes everything it builds, and would have read the observed 80 → 78 as a
clean 18-epic drain.

It fires when the last three waves closed at least three epics and open work
fell by less than half of what they closed. Three waves because one bad wave is
not a churning campaign, and three waves is about two and a half hours at the
observed wave time — early enough to save most of a night. Half because the
only thing that adds an epic to a campaign backlog is a repair.

**It warns and does not stop**, unless `churn_stop: true`. It counts epics, not
the work inside them, and putting an unvalidated heuristic in charge of
terminating an unattended run is how a false stop costs a whole night. The run
is already bounded three other ways. It fired on waves 17–19, 18–20 and 19–21
of this run and was quiet by wave 23, which is the behaviour its tests predict.

## 6. What bounded a hang, and what never did

**A member's whole life is now bounded at 90 minutes.** **FIXED** (`Bound a
member's whole life at ninety minutes`, 1e06da8).

`stop.max_iters` bounds a member that *crashes*. Nothing bounded one that
*hangs*. `decompose._member_spec` wrote no `budget:` block at all, so
`Budget(wall_clock_secs=None)`, so `AgentCLIExecutor` fell back to its own
1800-second per-turn timeout: eight iterations at the ceiling is **5.3 hours**,
and every in-loop review round re-entered the loop with a fresh iteration cap,
which multiplied it again. A wave's wall clock is its slowest member, so one
hung member could own most of a night.

The whole mechanism already existed and was simply never given a number.
`run_loop` built exactly one `Budget` from `spec.stop.wall_clock_secs`; `Cycle`
already shrank the executor's per-call timeout to `budget.remaining_secs()`;
`Budget._start` is set at construction and never reset, and `address_findings`
re-enters the *same* `Cycle` holding the *same* `Budget`. So the bound spans a
member's entire life across all review rounds — and that is asserted rather
than assumed, by a test that drives a real executor against a real `sleep 600`
subprocess with a 6-second bound and two review rounds.

A member the clock stops ends `out_of_time`, split off from `budget_exhausted`.
They were one status and they are not one event: a spend cap is a cost decision
an operator made, and a wall clock running out is, in every case observed, an
engine subprocess that hung. Its epic stays open and no branch of its is
removed.

**Iteration counts were never a bound on a hang.** They bound repetition. The
comment in `findings.py` claiming "two rounds cost at most two extra member
iterations" was simply false — `Cycle.run` restarts its `for i in range(1,
max_iters + 1)` on every re-entry. The docstring was corrected rather than the
code, because the time bound is now the thing that really holds a member.

## 7. Honesty about completion

Four changes, all in the same direction: make it harder for the campaign to
claim something finished.

**A finished backlog can now be recognised as finished** (`Let a finished
backlog be recognised as finished`, 0c1dc76). `work_off_trunk` names every
`loop/*` branch the trunk is missing, and the campaign read all of it as live
work of the batch in front of it. Nothing merges or deletes an abandoned run's
delivery branches, so that answer is never empty — **one branch from a run three
days earlier held every epic open**, and a campaign that had finished its
backlog reported `no progress` instead. The question narrowed from "is anything
unmerged?" to "is any of *this batch's* work unmerged?", tied three ways from
records the campaign already keeps (the backlog's own repair text, the wave
bundle, and the member name). Each way can only *add* a branch to the set that
holds an epic open, so a reading that fails keeps work rather than closing it.

**An empty member no longer closes its epic** (`Stop an empty member from
closing its epic`, c03a516). Git cannot tell a member that built nothing from
one whose work was already built: both leave a delivery branch with no diff and
both merge as a no-op. So the campaign stops asking git and asks the epic's own
gate — the `verify_command` recorded at plan time, run against the trunk. Green
means the epic's stated done-condition holds on `base`, which is trunk-based
completion in the epic's own words. Red, missing, slow or erroring proves
nothing and the epic stays open. The residue is stated rather than hidden: a
`verify_command` that is trivially green will close an epic nobody built, and
the fix for that is a real verify command, not more machinery.

**An epic whose branch never merged closes only on strong evidence** — §3.

**One lost member costs one epic** — §1.

## 8. Seven bugs, found by breaking it on purpose

Ahead of a long unattended run, the campaign loop was deliberately broken in a
**real** throwaway git repository — real `loop/*` branches, real member
`log.md` files in the exact directory the fleet writes them to, real merges,
real preflights — and the real `run_campaign` / `merge_wave` / `run_fleet`
driven through it. Seven bugs, each now with a regression test of the same
kind. **A mock-only test would have passed against every one of them**, which
is how they reached production.

1. **The usage-cap detector read the logs of members that succeeded**
   (`193a3b8`). `log.md` records each iteration's summary and its gate output,
   and the detector matches `rate limit`, `429` and friends in the tail. A wave
   whose single member passed, was reviewed, approved and merged, and whose log
   ended *"added rate limit handling to the API client so a 429 response
   retries"*, slept 900 seconds and re-ran the entire wave — at
   `run_fleet(fresh=True)`, which force-resets every `loop/<member>`. Every wave
   that touched HTTP or retry code paid it. **A cap is what ends a run, so only
   the members a wave lost can have hit one**, and only their logs are read now.
2. **The rate-limit retry waited out, and erased, an operator's stop**
   (`193a3b8`). `run_fleet` clears the STOP sentinel on entry, so a stop pressed
   during a rate-limited wave was deleted by the retry and the between-waves
   check never saw it. The documented kill switch did nothing, fifteen minutes
   after you pressed it, on exactly the wave you most wanted to stop.
3. **A `status.md` the disk would not take ended the campaign** (`271a98d`).
   `_write_result` already stated the rule — a reporting file must never turn a
   finished campaign into a failed one — and `_write_status` was never given
   it. With the state directory made unwritable mid-wave, the run died with a
   bare `PermissionError` *after* its merge was on the trunk and its backlog
   committed, and lost every remaining hour.
4. **A backlog left uncommitted by a crash made every relaunch fatal**
   (`eca1729`). The campaign writes its backlog and commits it as two steps.
   Killed in between, the file stays modified; nothing cleared it; every
   relaunch then ran a full survey, plan and fleet wave, died at the merge
   refusing a dirty tree, and blamed *"an edit made in the repo while the
   campaign was running — yours, an editor's, or another tool's"*. It was the
   campaign's own file, and the campaign is its only writer.
5. **The backlog was read before the preflight moved the checkout to `base`**
   (`eca1729`). A campaign launched from a feature branch planned *that
   branch's* backlog and then committed it onto the trunk. Silent: the wrong
   scope for the whole run.
6. **An `install` that rewrites a tracked file was never refused** (`866020f`).
   The preflight proves `checks` leaves tracked files alone. It never asked the
   same of `install`, which is the likelier of the two to make the mess —
   *every* install verb rewrites its lockfile.
7. **A re-review that rendered no verdict re-read the previous round's
   `changes`** (`df8693e`). `review_verdict` took the last verdict on the whole
   task thread, so a reviewer that was capped or timed out came back as a
   *fresh* request for changes, and the member spent every remaining round
   re-fixing findings it had already addressed. At 3am, a capped reviewer engine
   is the normal state.

Three more were found and left alone because they needed a policy decision
rather than a correction; all three are §6 and §7 above.

## 9. The unverified negative

This is the pattern under most of the wrong answers in this corpus, and it is
the most transferable thing in it.

**An unverified negative reported as evidence.** A command runs, produces
nothing, and the nothing is read as proof of absence — when the command could
not have produced a true positive in the first place.

Four concrete cases, three of them from this window:

- **kimi had never once executed.** `_kimi_argv` passed `--auto` alongside
  `-p`. The CLI refuses that pair — *"Cannot combine --prompt with --auto"* —
  so every kimi invocation exited on an argument error before it read the
  prompt. The test asserted `"--auto" in argv` and stayed green throughout. It
  proved setpoint built the string setpoint intended, which is a different
  claim from the CLI accepting it. kimi was carried as a supported engine, with
  a green test, for as long as that test existed (`aa88623`).
- **`provenance.py` was believed able to close epics.** It cannot, structurally,
  and neither reason is a bug in it: it is only reached on the
  `NothingLeftToBuild` path, which the five stranded epics never took; and
  everything in it *narrows a set that holds epics open*. Its own docstring
  says so. Asked about a stranded epic it answers correctly with that epic's
  unmerged branch. The belief survived because "I checked provenance" was
  reported without checking that provenance is ever called on that path.
- **The `capped` contradiction that was not one.** One `status.md` listed a
  member under `merged:` as `(capped: ...)` and another four lines below under
  *verified but not merged* as `(completed-capped ...)`. That reads as a
  contradiction and was reported as one. It was two different things sharing a
  word: `campaign_mergeable()` subtracts the *fleet status* `completed-capped`,
  while a member whose *delivery record* carries the capped flag merges like any
  other. Both facts were right and both were already documented. **The
  reporting was what misled**, and the word now names the status alone
  (`1614274`).
- **Two "it merges fine by hand" experiments**, from the previous retro, both
  false negatives, for two different exemptions in the hook under test.

The generalisation: an empty grep, a `pgrep` pattern that silently matched
nothing, a stale snapshot read as current, a mock-only test. In every case the
instrument was incapable of the positive it was being asked to rule out, and
nobody checked the instrument. **Before reporting an absence, prove the method
could have detected a presence.**

## 10. Two operational rules that cost real hours

### Never edit an editable install while a long-running process imports from it

This one has an artifact. `run-20260818-183828.log` is 16 identical stack
traces:

```
File "setpoint/cycle.py", line 7, in <module>
  from setpoint.budget import OUT_OF_TIME, Budget, Usage
ImportError: cannot import name 'OUT_OF_TIME' from 'setpoint.budget'
```

The campaign was relaunched at 18:38 while an agent was mid-edit on the
wall-clock bound (`1e06da8`, committed at 18:54). `cycle.py` had been saved
with the new import; `budget.py` had not yet been saved with the new name.
setpoint is installed editable, so the running campaign imports live code from
the working tree, and each member spawns a fresh interpreter that reads
whatever is on disk at that instant. Every member of waves 12 and 13 died on
the partial import; both waves merged nothing; the campaign stopped on `no
progress for 2 consecutive waves`. **Two waves lost to a fifteen-minute window
between two file saves.**

Instructing the editing agent to "be careful" does not help. A multi-file edit
is not atomic across a process boundary, and no amount of care makes it so. The
rule is the boundary: **do not launch, and do not relaunch, while the tree the
running process imports from is being edited.**

### A single process can exhaust a system-wide resource, and the failure will surface nowhere near its cause

> **Operator-reported.** This one happened outside either repository and left
> no artifact here.

One daemon consumed 91% of the machine's file table. The visible casualty was
an unrelated HTTP server, which is where all the diagnostic effort went. The
class matters more than the instance: file descriptors, ports, inotify watches
and process slots are all machine-wide, and a run that fans out to twelve
worktrees with twelve engine subprocesses is exactly the shape that exhausts
one. When something unrelated breaks during a fan-out, suspect a shared budget
before suspecting the thing that broke.

## 11. Infrastructure that stopped costing waves

- **Monotonic wave numbering** (`49e53b4`). The wave number came from a
  per-process counter, so it restarted at 1 on relaunch and nine runs of one
  campaign wrote into four fleet directories. A status tool read members from a
  run that had ended ten hours earlier and reported them as live; the usage-cap
  detector could read a member log from the day before. The counter now lives
  in `wave-counter.json`, written whole and flushed before the number is handed
  out, with the wave bundles on disk as a second record.
- **Serialized worktree creation** (`369e735`). A twelve-member wave runs twelve
  `git worktree add` commands against one git directory in the same second, and
  one of them lost that race: exit 128, a member with no workspace, an epic left
  unbuilt. The whole account of that failure was one line, because `create()`
  ran git with `capture_output=True, check=True` and `CalledProcessError`
  carries no stderr — so git's explanation died in the pipe, and `git worktree
  add` exits 128 for at least four unrelated reasons. Git's output is kept now;
  a cross-process `flock` on the shared git directory is held around the add;
  and a bounded retry reads git's own words rather than the exit status,
  treating anything unrecognised as genuine.
- **A member that never started is reported, not dropped** (`1821c3b`). The
  worktree race lost a member, and the loss read as `error` — the same word a
  member gets after running for an hour and crashing. `did-not-start` is now its
  own outcome, with git's words under `NEVER STARTED`, no pointer to a run log
  that does not exist, and an epic that stays open. Each line claims only what
  git and the file system agree with.
- **Post-merge dependency install** (`4cf9dc3`). A member that adds a dependency
  declares it on its branch and installs it in its own worktree; git ignores
  `node_modules`, so only the manifest reaches the trunk, and the merge
  typecheck then ran against a tree that predated the dependency. Tsc answered
  TS2307, the guard reverted a correct branch and filed a repair epic for it.
  That cost one epic two waves. A merge that changes a manifest or a lockfile
  now installs before it typechecks, off the diff the frozen-path check already
  computed.
- **Revert repairs are planned before findings repairs** (`268076c`). A revert
  repair's work is *not* on the trunk and everything downstream waits on it; a
  findings repair's work is on the trunk, just suspect, and it blocks nothing.
  Run first-in-first-out, the one epic missing from the trunk waited an extra
  wave behind six that were merely polish. Each repair epic now carries its kind
  in its own text — the only state that survives a relaunch.

## What worked

Stated as plainly as the failures.

**The system ran for fourteen hours and forty minutes with nobody watching, and
the trunk was green at the end of it.** Every previous stretch had been ended by
a person. Nothing was lost in this one: every rejected branch is still on
`loop/<member>`, no member pushed or opened a PR, the campaign lock and the
working-tree lock held, and the base-branch move and restore did their job
across every launch.

**Convergence closed the loop that used to need a wave.** 47 members took a
reviewer's findings and fixed them in the same worktree, on the same memory
spine, within two rounds. Six did not, and merged with their findings tracked,
which is the designed fallback and not a failure.

**The guards that were supposed to hold, held.** A member that touched a frozen
path was rejected for it, correctly, in wave 21. The per-branch typecheck
reverted what it should. The dirty-tree refusal fired only on genuine dirt.

**The campaign's own reporting is now good enough to argue with.** Every number
in §1 came out of `status.md` and `result.json` without a single line of new
instrumentation. The wrong diagnosis in §1 was corrected by reading the
campaign's own records, which is only possible because the previous retro's
lesson — record what the tool said — had already been applied.

## The human, honestly

Fourteen hours and forty minutes of nobody, and then a morning spent reading
ten waves of `status.md` to work out why a system that merged 206 commits had
closed 40 of 72 epics.

The stutter was invisible from any single wave. Every zero-close wave looks
locally reasonable: members merged, work landed, the trunk stayed green, and
one member came back with a status that reads like a near-miss. It only becomes
a pattern in a column of ten numbers, and nothing printed that column until the
convergence section was added for a different reason entirely.

That is the standing lesson of this run. **The bound on unattended operation is
not how long the machine can run. It is how long its output stays readable.**
Fourteen hours produced a `status.md` that a person could still reconstruct the
truth from — but only just, and only after the first confident reading of it
turned out to be wrong.
