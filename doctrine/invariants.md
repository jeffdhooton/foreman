# Invariants

Every rule below was bought. Each entry names the incident that produced it,
where the rule is enforced today, and the source you can read to check it.

The point of the pairing is that a rule without its incident is advice, and
advice is negotiable. An agent that knows *why* the loop refuses to merge does
not argue for an exception at 3am; an agent that has only been told not to
merge will find a reason.

**How to read the citations.** `setpoint/…` paths are in the public setpoint
repository. `retros/…` are copied into this repo. `ledger` refers to the SDD
progress ledger for the campaign branch,
`setpoint/.superpowers/sdd/2026-08-17-fleet-campaign/progress.md`, and `smoke`
to the three live smoke-test reports in the same directory. Two invariants at
the end are marked **operator-reported**: they are real incidents from sessions
that left no artifact in either repository, so a reader cannot verify them here.
They are flagged rather than dropped, and rather than dressed up as verified.

---

## 1. The loop never merges

**Rule.** Nothing inside a setpoint run may merge to a trunk or deploy.
Delivery is a branch, a push, and at most a PR.

**Incident.** This one predates the fleets — it is a design constraint the
engine was built with rather than a lesson from a specific outage. What it
produced is worth recording: when the campaign layer needed real merges, the
constraint could not be relaxed. It is refused at two independent layers, so
the campaign had to be built **above** `run_fleet()`, merging after the fleet
returns, where the loop's contract no longer applies.

**Enforced.** `setpoint/spec.py` refuses `deliver.merge` and a `main`/`master`
`deliver.branch` at *load* time. `setpoint/deliver.py` refuses both again at
*run* time, with the comment explaining why the duplication is not redundant:
`deliver()` can be called directly, without going through `load_spec`. A third
guard allows only `git`, `gh` and `gog` as command verbs, structurally, on
`argv[0]` — deliberately not a substring scan, because PR titles and commit
messages are derived from the goal and must not be able to trip a text
denylist.

**Why the shape matters.** The campaign is a layer, not a flag. A
`deliver.merge: true` option would have been three lines and would have put
merge authority inside the thing that also writes the code. Keeping the two
apart is what makes the frozen-path guard and the typecheck guard possible at
all: they live in the merger, which is not the author.

> Source: `setpoint/spec.py`, `setpoint/deliver.py`,
> the campaign design spec under `setpoint/docs/superpowers/specs/`
> ("Merge policy").

---

## 2. The survey outranks the tracker

**Rule.** Plan against a fresh read of the repository, never against an issue,
a progress doc, or a memory of what is there. If the survey says the work
already exists, that is a success — drop the fleet.

**Incident.** A fleet was once planned from an issue that had been wrong for a
month. The tracker described work that had already changed shape in the repo,
and the plan inherited the tracker's fiction.

**Enforced.** `setpoint/decompose.py` runs a read-only survey before planning,
with the rule stated in the code: *"A survey of what already exists outranks
the idea file. The idea is a proposal; the survey is the repo. Plan against the
repo."* When the survey finds the work already present, `fleet plan` refuses
with NOTHING TO BUILD instead of planning. The `fleet` skill repeats it as a
launch step ("**Read `survey.md` in the bundle before anything else**") and
again in its Common mistakes table.

**Cost of the alternative.** Planning is the cheap half. A wrong plan is
discovered after N members have each burned a full iteration budget building
something that existed, or building against a boundary that moved.

> Source: `setpoint/decompose.py`; `skills/fleet/SKILL.md`.

---

## 3. A gate must be satisfiable by an agent that has read only the goal

**Rule.** Whatever the verify command demands has to be visible in the
worker's prompt. If the gate requires a specific test name, a specific string,
or a specific file, the worker must be able to read that requirement without
running the gate.

**Incident.** The highest-cost failure in the corpus. Across two nights of
fleets, every scoped gate required a named test or phrase —
`TestBuildContinuesAfterMissingIndexer`, `"payor rule config"` — that appeared
*only inside the verify command*, which the agent never sees. Nine workers
implemented the behavior correctly, named it sensibly, and were refused by a
contract they had no way to read. One member wrote a test file with five tests
covering the contract exactly and was marked `stopped`.

It was the third distinct form of the same error: the first fleet's gates
named test *files* the implementation legitimately did not create; the
second's named *existing suites* and were vacuous; the third's named
*invisible strings*.

**Enforced.** The verify commands — both the scoped gate and the broad gate —
are injected into the worker's goal.

> Source: `retros/2026-08-14-second-fleets.md`, item 1.

---

## 4. Never let a gate fail silently

**Rule.** A red gate must name the command that went red.

**Incident.** A gate of the shape `a && b | grep -q c` printed `a`'s `ok` and
swallowed `b` entirely. The feedback handed to the worker was literally
`ok  .../internal/index (cached)` — next to a red verdict. The worker was
told it had failed and shown evidence of success.

**Enforced.** The command gate names the failing command in its feedback.

> Source: `retros/2026-08-14-second-fleets.md`, item 2.

---

## 5. A gate pass is not a fleet success

**Rule.** At fleet level, "passed" means the gate went green **and** the
cross-engine review resolved. They are different states and they get different
names.

**Incident.** In the first production fleet a member was declared `passed`
while its cross-reviewer was mid-CHANGES on real findings. "Passed" was
therefore a false signal at exactly the moment an operator would act on it.

**Enforced.** `setpoint/fleet.py` splits the states: `gate-passed` versus
`review-approved`, and only the latter counts as a fleet-level success. The
comment above the constant names the incident. `unreviewed` is a third state,
reserved for a single-engine fleet that cannot cross-review by construction —
included in the exit-0 set but always listed under "Needs a human", so it is
never *silently* accepted.

**Corollary — maker is never checker.** `setpoint/spec.py` refuses a judge
gate whose judge engine equals the executor engine, and a judge model equal to
the executor model. The room protocol says it in plain words: *never review
your own engine's work.*

> Source: `retros/2026-08-13-first-fleets.md`, item 1; `setpoint/fleet.py`;
> `setpoint/spec.py`; `skills/room-worker/SKILL.md`.

---

## 6. A reported failure is not evidence that nothing was built

**Rule.** A run's status describes the pipeline, not the work. Report the
observable facts about the work — commits, branch, diff size — alongside it.

**Incident.** Two fleets, nine members, roughly 11,000 lines of work produced.
**Nine of nine members were reported as failures, and every one of those
reports was wrong or misleading.** The scry work was complete and green; three
of five members on the other repository had produced substantial code. Not one
member's status said so. Two members that committed *zero* lines reported
`stopped` after six iterations — the identical string reported by members
carrying 3,000-line diffs.

**Enforced.** The member outcome records the branch's commit count, and names
the zero case explicitly.

**The general form.** Any status field that cannot distinguish "did nothing"
from "did everything" will eventually be asked to, by someone who was asleep
while it ran.

> Source: `retros/2026-08-14-second-fleets.md`, headline and items 3 and 7.

---

## 7. Never predict from a status string that another layer remaps

**Rule.** When you need to know what happened, key on an observable fact you
hold in hand, not on a label produced upstream of a translation you do not
control.

**Incident.** A member whose scoped gate passed while the repo-wide gate stayed
red is recorded by the loop as `completed-capped` — a terminal *success*,
introduced precisely so a fleet would stop reporting verified work as failure.
But `deliver()` committed only for a status of literally `"passed"`, so a
capped member produced no branch, and `run_loop`'s `finally` then destroyed the
worktree and everything in it. The campaign, seeing no branch, wrote
`no delivered branch — the member's gate did not pass` into the backlog as the
next wave's repair brief. That sentence was false on both counts, and it became
the instructions for the next agent.

The fix that keyed on `completed-capped` **did nothing on the real path**,
because room mode rewrites the status to `review-approved` before the campaign
ever sees it. The live smoke test caught it; the unit suite could not. The
second fix keys on the observable fact instead: the fleet called this member a
success and yet no branch exists, therefore nothing was committed — which is
all that is actually known, and all the message now claims.

```
loop status  (runs/<member>/state.json): completed-capped
fleet status (report.md member outcomes): review-approved
```

**Enforced.** `setpoint/campaign/merge.py` carries the reason as a module
constant with the reasoning above it in full. Its rejection text makes no claim
about any gate; a test asserts the substring `gate` does not appear in it.

> Source: ledger (SMOKE RUN 1 C1; smoke run 2 C1 FAIL; smoke run 3 C1 PASS);
> `setpoint/campaign/merge.py`; `setpoint/deliver.py`.

---

## 8. Unit tests through injected seams cannot see integration failure

**Rule.** Before an autonomous tool is pointed at anything real, run the real
binary end to end against a throwaway target. Seams that let a test run fast
are exactly the seams that hide what the real composition does.

**Incident.** The campaign branch reached **506 passing tests** and **two
whole-branch review rounds** — the second by the most capable model available,
explicitly briefed to look for cross-task integration defects. A live smoke run
against a scratch repository with stubbed engines then found **three Criticals
and four Importants in one session, none of them visible to any of that**:

1. `completed-capped` members had their verified work destroyed and were
   misreported (invariant 7).
2. A crash left orphaned worktrees holding `setpoint/<member>`, so every later
   wave died at `git worktree add -B` with exit 128, *forever* — making the
   design's crash-resume claim false. `git worktree prune` does not fix it.
3. The campaign's own `checks` run dirtied the target repository, delivery's
   `git add -A` swept the artifacts into the member branch, and the merge then
   refused — mislabeled "merge conflict". **Zero merges on any repository
   without a comprehensive `.gitignore`.**

Every one of them is a composition defect: two modules each behaving as
specified, disagreeing at the seam. The suite mocked the seam.

**What the smoke run also proved** — worth recording, because a smoke run that
only ever finds Criticals teaches an operator to distrust the whole exercise:
the frozen-path guard held, nothing falsely reported success, exit codes were
trustworthy throughout, and a fix from the previous round was verified working
in reality.

**It took three rounds.** Run 2 found two new Criticals, one of them a fix that
was dead code on the real path. Run 3 found two partials. The verdict never
became "safe" inside the window this document covers.

> Source: ledger (SMOKE RUN 1/2, FINAL); `smoke-test-report.md` runs 1–3.

---

## 9. A tool must not dirty the tree it is about to merge into

**Rule.** Scratch output goes outside the target. Check the precondition before
the expensive work, not after.

**Incident.** Wave artifacts — the idea file, `plan.md`, `tasks.json`, the
member specs, `fleet.yaml` — were written into the repository the campaign was
about to merge into. The merge guard then correctly refused the dirty tree. The
result was zero merges possible on any real target, dying at wave 1 *after*
paying for a full survey, a plan and a parallel agent run.

The second-order version is nastier: `checks` runs inside the working tree, so
a build that emits untracked files makes every member branch carry them, and
`git merge` refuses to overwrite an identically-named untracked file on the
trunk. It surfaces as `rejected <member>: merge conflict` on every branch of
every wave.

**Enforced.** Wave artifacts go to `~/.setpoint/campaigns/<name>/wave-N/`. A
preflight looks twice before wave 1 plans anything — once at the tree as it
finds it, once after running `checks` in it — names the offending paths, and
refuses with exit 2. It deletes only files it can prove `checks` just created,
and never anything that was already there. Thirty seconds and an actionable
message beats a survey, a plan, a parallel agent run and twelve silent waves.

> Source: ledger (FINAL Critical 1; SMOKE RUN 1 C3; smoke run 2 N1; smoke run
> 3 P1); `setpoint/campaign/runner.py`; `setpoint/docs/fleet-rooms.md`.

---

## 10. A destructive reclaim keys on ownership, never on a name

**Rule.** Before force-removing anything, prove it is yours from a record you
wrote. A shared prefix is not proof. A matching name is not proof.

**Incident.** Three attempts, two of them destructive:

- Matching on the shared `setpoint-wt-` temp directory prefix force-removed a
  live run's worktree and took its uncommitted work with it.
- Matching on member *branch names* did the same thing, because member names
  are model-invented kebab slugs planned from the same backlog against the same
  repository — `data-layer`, `api-layer`, `schema` collide easily between two
  runs. The destruction was announced with a message asserting the worktree
  "belonged to an earlier run".
- Worse: two campaigns sharing a name and repository. B reclaimed A's in-flight
  worktree, finished, and reported success with exit 0, while A carried on and
  committed a stale backlog over B's finished one.

**Enforced.** Ownership comes from records the campaign's own member runs
wrote, keyed on worktree *path*. A recorded worktree whose creating process is
still alive is a live run, not an orphan. Nothing outside the
`setpoint/<member>` branch prefix is deleted under any circumstance, and
`loop/<member>` — the branch that holds delivered work — is never deleted at
all.

> Source: `setpoint/campaign/worktrees.py`; `setpoint/campaign/runner.py`;
> smoke run 2 N3; smoke run 3 P2.

---

## 11. Whoever consumes a sentinel clears it

**Rule.** A kill switch that is read by two layers must be cleared by whichever
one acts on it — not by the one that usually runs.

**Incident.** `setpoint fleet stop` writes `~/.setpoint/STOP`. The campaign
checks it before wave 1; only `run_fleet` cleared it. A campaign that stopped
at wave 0 therefore never reached the code that clears the sentinel, so after
any use of the documented kill switch, **every subsequent campaign no-opped
immediately with "stopped by operator", forever**, until someone deleted the
file by hand. The published docs asserted the opposite. The implementer's own
test locked the trap in, by asserting the sentinel still existed afterward.

For an overnight tool this converts one restart into one silently wasted night.

**Enforced.** The campaign clears the sentinel itself once it has acted on it.
The re-review confirmed the fix does not weaken a mid-wave stop: the
check-and-clear sits strictly between waves, disjoint from `run_fleet`'s own
entry-clear and its live abort check.

> Source: ledger (sentinel fix, finding 1); `setpoint/campaign/runner.py`.

---

## 12. Anything a tool generates and then re-parses must survive the round trip

**Rule.** If a program writes a file it will later read, prove the write cannot
produce something the read rejects.

**Incident.** Four separate instances, all in the campaign's backlog file:

- A repair epic named after a model-invented member name. `decompose` validates
  uniqueness and non-emptiness but never a character class, so a member named
  `add auth` rendered `- [ ] repair-add auth: …`, which the parser rejects.
- Slugifying fixed that and introduced a collision: `slugify("***") == ""`
  yields `repair-`, which parses fine and silently overwrites another repair
  epic's reason, losing one repair need entirely.
- A rejection reason written verbatim into the backlog could contain a runaway
  compiler dump, swamping the file.
- A non-idempotent `prepend_repair` inserted a second epic with the same name,
  and the parser rejects duplicate names.

In each case the campaign writes a backlog file it can never re-read, which
breaks the next run on the same repository — after a crash, exactly when the
file is the resumption point.

**Enforced.** Names are slugified with a stable hash fallback for the empty
case, reasons are capped, `prepend_repair` refreshes in place, and the parse
strictness was checked against the renderer's own output.

> Source: ledger (Task 1 rulings; FINAL Important 4; sentinel fix findings 2
> and 4); `setpoint/campaign/backlog.py`.

---

## 13. Silence makes dependents duplicate

**Rule.** A producer that fails must say so to its dependents. A dependency
edge that only carries success carries nothing when it matters.

**Incident.** Three of four members on one repository independently created the
same test file; four of four on another rebuilt the same module. When a
producer's gate never goes green it never posts a handoff, so every dependent
waits, gives up, and builds the boundary itself. The edge was advisory: nothing
enforced waiting, and nothing distinguished "my producer failed" from "my
producer is slow".

**Enforced.** `setpoint/fleet.py` reverses the dependency edges at launch so a
failing producer can name exactly who it just blocked, and posts an explicit
NO HANDOFF COMING notice into the room. The code comment names the incident.

> Source: `retros/2026-08-14-second-fleets.md`, item 10; `setpoint/fleet.py`.

---

## 14. Establish the baseline before the members run

**Rule.** Run the broad gate against the base branch once, at launch, and
record the result.

**Incident.** One repository's integration branch was already failing CI when a
fleet launched onto it. Every member inherited the failure and nothing said so
— which makes "this worker broke it" indistinguishable from "it arrived
broken", for the whole run and for everyone reading the report afterward.

**Enforced.** A baseline gate runs before any member does, and warns. A fleet
that starts red says so in its first line.

> Source: `retros/2026-08-14-second-fleets.md`, item 6; `setpoint/fleet.py`.

---

## 15. Isolation must be cut from the real base

**Rule.** Fetch, then branch from `origin/<base>`, and resolve the base from
the repository's actual default branch rather than assuming `main`.

**Incident.** Two of them. Every worktree in one wave started **236 commits
behind origin**; a worker noticed by luck and broadcast a manual fix to the
room. Separately, `deliver.base` defaulted to `main` on a repository that
integrates on `develop`, 23 commits ahead — caught by hand at the approval
gate. Unfixed, it would have cut every worktree from the wrong trunk and aimed
five PRs at the wrong branch.

**Enforced.** Fleet launch fetches and branches from `origin/<base>`; the base
defaults to the repository's detected default branch.

> Source: `retros/2026-08-13-first-fleets.md`, item 3;
> `retros/2026-08-14-second-fleets.md`, item 9.

---

## 16. Route work to a named recipient, decided in advance

**Rule.** Assign the reviewer at plan time and tell both parties. Never
broadcast and hope.

**Incident.** A worker pinged three named agents across three messages before
its review was picked up. Review routing was broadcast-and-hope, and the cost
landed on whichever agent happened to be paying attention.

**Enforced.** `decompose` assigns a specific different-engine reviewer per task
at plan time, with the comment: *"a worker that has to find its own reviewer
broadcasts and waits."* The room-worker protocol tells the worker to address
the reviewer named in its room context and explicitly not to broadcast.

> Source: `retros/2026-08-13-first-fleets.md`, item 7; `setpoint/decompose.py`;
> `skills/room-worker/SKILL.md`.

---

## 17. Stop on no progress, not on an iteration count

**Rule.** `no_progress_after` matters more than `max_iters`. Detect the
repetition, do not wait out the budget.

**Incident.** Four members once burned all six iterations against
byte-identical gate feedback. Raising the cap would have doubled the waste.
Stopping when nothing changes surfaces a broken gate at iteration 3 instead of
6.

The campaign layer inherits the same shape at a larger scale: two consecutive
waves that put no new commit on the trunk stop the campaign. That rule needed
its own fix — a replanned epic whose work already landed merges again as a
no-op every wave, git exits 0, and counting that as progress kept the rule from
ever firing. Only a merge that moves the trunk resets the counter now, and
stdout marks the others `(already on trunk)` so the report cannot contradict
the stop reason.

> Source: `setpoint/decompose.py`; `setpoint/campaign/merge.py`; ledger (smoke
> run 1, I4).

---

## 18. Measure what you report, or label it honestly

**Rule.** Do not print a number you did not measure.

**Incident.** The fleet dashboard's spend column read `$0.00` for every CLI
engine. Only the DeepSeek engine's spend flows through the orchestrator's own
budget accounting; `claude`, `codex` and `kimi` bill through their own CLIs. As
the code now puts it: a `$0.00` there *"is a lie, not a measurement"*. Wall
time and iteration counts are reported instead.

The same instinct governs the usage-cap detector, which reads prose out of
member logs because a subscription cap arrives as English rather than as an
HTTP status: it scans only the log's *tail*, because one incidental
`RATE_LIMIT_ERROR` printed in a diff earlier in a session made that member read
as rate-limited on every subsequent check, permanently.

> Source: `retros/2026-08-13-first-fleets.md`, item 11; `setpoint/fleet.py`;
> `setpoint/campaign/backoff.py`; ledger (Task 4 rulings).

---

## 19. Hand artifacts between agents as files, not messages

> **Operator-reported.** This incident happened in an interactive session and
> left no artifact in either repository. It is recorded here because it is
> load-bearing for how fan-out is run, and flagged because a reader cannot
> check it against a source in this corpus.

**Rule.** When several agents must exchange work, they exchange files at agreed
paths. Messaging between siblings is not a transport you can rely on.

**Incident.** Five sibling subagents were dispatched in parallel, all sharing
the type name `general-purpose`. Sharing a name made them mutually
unaddressable: a message aimed at one of them had no unambiguous recipient.
Findings were misrouted into an unrelated worker, and a consolidator sat
blocked, waiting for a report that had already been delivered — elsewhere.
Writing to disk fixed it immediately.

**Why the room does not have this problem.** A scry room gives every worker a
distinct `agent` identity, every task a `task_id`, and every message a
citable sequence number, all persisted by a daemon. That is the same fix at a
higher grade: durable, addressable, and readable after the fact. Ad-hoc
subagent fan-out has none of those properties, so it gets the file-based
version.

---

## 20. Verify a referent before spending fan-out on it

> **Operator-reported.** Same caveat as invariant 19.

**Rule.** A proper noun supplied from memory — a company, a product, a service
— is a hypothesis until something outside the conversation confirms it. Confirm
before dispatching agents to work on it.

**Incident.** Three vendor names were supplied from memory as inputs to a
fan-out. They did not exist. Agents burned real budget establishing that.

**The family it belongs to.** This is invariant 2 at a different scale. The
survey outranks the tracker because the repository is the ground truth about
the repository; the same holds for anything an agent is about to spend
parallel, paid work on. The cheapest step is always the one that checks whether
the target is real, and it is the step most often skipped because it feels like
overhead next to a plan that is already written.

---

## The shape they share

Read together, most of these are one failure wearing different clothes: **a
report that does not match reality, in a system nobody is watching.**

A gate the worker cannot read. A status another layer rewrites. A "$0.00" that
was never measured. A merge that says "conflict" when it means "your own tool
dirtied the tree". A "backlog empty" that means "nothing was ever ready to
run". Nine failure reports over eleven thousand lines of working code.

Autonomy multiplies the cost of a wrong report, because the report is the only
thing left. Every invariant above is, in the end, a rule about keeping the
output honest enough to act on while asleep.
