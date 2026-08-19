# Invariants

Every rule below was bought. Each entry names the incident that produced it,
where the rule is enforced today, and the source you can read to check it.

The point of the pairing is that a rule without its incident is advice, and
advice is negotiable. An agent that knows *why* the loop refuses to merge does
not argue for an exception at 3am; an agent that has only been told not to
merge will find a reason.

**How to read the citations.** `setpoint/…` paths are in the public setpoint
repository. `retros/…` are copied into this repo. `ledger` refers to the SDD
progress ledger for the campaign work,
`setpoint/.superpowers/sdd/2026-08-17-fleet-campaign/progress.md`, and `smoke`
to `smoke-test-report.md` in the same directory, which carries six live runs
appended in order. Invariants 19 and 20 are marked **operator-reported**: they
are real incidents from sessions that left no artifact in either repository, so
a reader cannot verify them here. They are flagged rather than dropped, and
rather than dressed up as verified.

Invariants 21–27 come from the first time this system was pointed at a real
product build rather than a feature. Their primary source is
`retros/2026-08-18-first-autonomous-build.md`.

Invariants 28–32 come from the first stretch the system ran with nobody
watching — fourteen hours and forty minutes. Their primary source is
`retros/2026-08-19-fourteen-hours-unattended.md`. Invariant 32 is
**operator-reported**, with the same caveat as 19 and 20.

**Where an earlier entry has been corrected by later evidence, it is corrected
in place rather than left standing beside its replacement.** A rules document
that accumulates superseded claims is worse than one that is merely behind,
because a reader cannot tell which half is live. Entries 11, 17, 18 and 25 all
carry a later incident that changed what they say.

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

**The standard this hardened into: deliberate fault injection against real
scratch repositories.** Before the long unattended run, the campaign loop was
broken on purpose in a throwaway git repository — real `loop/*` branches, real
member logs in the exact directory the fleet writes them to, real merges, real
preflights — and the real `run_campaign` / `merge_wave` / `run_fleet` driven
through it. It found seven bugs, each of which would have cost an unattended
night, and the report says the thing worth quoting: *a mock-only test would
have passed against every one of them, which is how they reached production*.
See invariant 30 for the sharpest instance.

> Source: ledger (SMOKE RUN 1/2, FINAL); `smoke-test-report.md` runs 1–3;
> `fault-injection-report.md`;
> `retros/2026-08-19-fourteen-hours-unattended.md` §8.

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

**The same sentinel then failed a second way, in a different layer.** Fault
injection found that a rate-limited wave sleeps fifteen minutes and re-runs
itself — and `run_fleet` clears the sentinel on entry, so a stop pressed during
that window was deleted by the retry, and the between-waves check never saw it.
The documented kill switch did nothing, fifteen minutes after you pressed it,
on exactly the wave you most wanted to stop. The retry now checks the sentinel
*before* the sleep and falls through, so the loop stops at the top of the next
iteration.

Two independent bugs, one sentinel, both of the form "a layer that clears
shared state on entry destroyed a signal a different layer was waiting for".
The general rule is narrower than the entry title suggests: **shared mutable
state read by two layers needs one owner for every operation on it, not just
for the clear.**

> Source: ledger (sentinel fix, finding 1);
> `retros/2026-08-19-fourteen-hours-unattended.md` §8 item 2;
> `setpoint/campaign/runner.py`, `setpoint/campaign/backoff.py`.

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

> **Extended by invariant 31.** Both of these bound a member that *repeats* or
> *crashes*. Neither bounds one that **hangs**, and for a long time nothing
> did.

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

**Scanning the tail was necessary and it was not sufficient**, and the
correction is the more interesting half. The detector was handed *every*
member's log, and `log.md` records each iteration's own summary and its gate
output — so a member that passed, was reviewed, approved and merged, and whose
last iteration read *"added rate limit handling to the API client so a 429
response retries with exponential backoff"*, matched the detector's patterns in
its own success. The wave slept fifteen minutes and re-ran itself with
`fresh=True`, force-resetting delivery branches that had already landed. Every
wave that touched HTTP, retry or API-client code paid it.

The fix is a statement about causality rather than about text: **a cap is what
*ends* a run, so only the members a wave failed to get a mergeable outcome from
can have hit one.** Only their logs are read. Narrowing the population you
measure is usually a better instrument than sharpening the pattern you match.

> Source: `retros/2026-08-13-first-fleets.md`, item 11;
> `retros/2026-08-19-fourteen-hours-unattended.md` §8 item 1;
> `setpoint/fleet.py`; `setpoint/campaign/backoff.py`; ledger (Task 4 rulings).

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

## 21. Record what the tool said, not what you concluded it meant

**Rule.** When a subprocess fails, capture its own bytes — stderr, stdout, and
the state of the world at that instant — into the record a human or an agent
will read afterward. An inference about the failure is not a substitute for it,
however accurate the inference is.

**Incident.** The single most expensive bug in the corpus. Every "merge
conflict" a campaign reported — across five runs and a full day — was this
machine's own `commit-msg` hook rejecting the generated message `campaign:
merge <member>` for a lowercase subject line. `git merge` runs `commit-msg` on
the merge commit it is about to write; it printed `Not committing merge`,
exited non-zero, and left **a fully merged index with zero unmerged paths**.
The merge always succeeded. Only the commit was refused.

What the campaign wrote instead was its own reading of that: *"git refused the
merge and left no unmerged paths behind, so no file can be named as the one
that collided."* True, careful, and useless. **Four hypotheses were formed and
falsified by experiment** — a staged backlog commit, a lost race for the index,
the per-branch typecheck dirtying the tree, and merging in the live working
tree rather than a dedicated worktree — before anybody saw the actual cause.

It surfaced within an hour of a change that recorded git's own words. The very
next rejection carried `Not committing merge`, which is a hook verdict and not
a merge failure.

**Enforced.** `setpoint/campaign/merge.py`: `_git_said` joins stderr then
stdout at the moment of the failed attempt — *before* `--abort` or
`_reestablish` touch anything — collapses whitespace and **head**-trims to 300
characters, because git puts its reason on the first line and the file list
after it. `_tree_state` captures plain `git status --porcelain` at the same
instant (not `--untracked-files=no`: an untracked path can itself be what a
merge refuses over). Both are appended through the existing sanitizer, so the
backlog round trip of invariant 12 still holds, and both are only ever handed
to a reason on the *final* failure — a refusal that clears on retry leaves no
diagnostics behind, exactly as before.

**The general form.** A diagnostic layer that paraphrases is a diagnostic layer
that can only report failures its author already anticipated.

> Source: `retros/2026-08-18-first-autonomous-build.md`, item 1;
> `merge-diagnostics-report.md` and `merge-root-cause-report.md` beside the
> ledger; `setpoint/campaign/merge.py`.

---

## 22. A machine's generated commits must not be gated on a human prose linter

**Rule.** Any commit a program composes — a merge, a bookkeeping commit, a
delivery sweep — passes `--no-verify`. A prose standard applies to messages a
person wrote. Machine bookkeeping is not authored prose, and a message hook is
not a merge gate.

**Incident.** The same one as invariant 21, seen from the other side. This is
not a hypothetical exposure: `deliver()` and `runner._commit_backlog` **already
passed `--no-verify`, for exactly this reason, with the reasoning in a comment
next to each**. The merge did not. One commit shipped the message-hook fix
everywhere except the single place that mattered, and the gap cost a day and
nine campaign relaunches.

**Enforced.** `git merge --no-verify --no-ff -m …` in
`setpoint/campaign/merge.py`; `git commit --no-verify` in
`runner._commit_backlog` and `setpoint/deliver.py`. Nothing else is bypassed —
preflight, the repo lock, the tree lock, the base move and restore, frozen
paths, the sequential per-branch typecheck-and-revert and the retry policy all
still run. `tests/test_campaign_merge.py` reproduces the failure in a real repo
with a repo-local `core.hooksPath` lint hook and delivered branches in real
linked worktrees; a **companion test asserts the unbypassed merge still
fails**, so the fix cannot be silently dropped by someone tidying the flag away.

Requires git 2.36 or newer (`git merge --no-verify`, May 2022).

**The general form.** Every hook, linter and policy gate on a developer machine
is a component of the environment your unattended tool runs in. It will meet
all of them, at 3am, on somebody else's configuration.

> Source: `retros/2026-08-18-first-autonomous-build.md`, item 1;
> `merge-root-cause-report.md`; `setpoint/campaign/merge.py`,
> `setpoint/deliver.py`.

---

## 23. An accounting layer that can report success while nothing landed is worse than no accounting

**Rule.** Completion is judged against the trunk, and the judge asks version
control rather than a model, a file, or a survey of the working directory.

**Incident.** While invariant 21's bug was refusing every merge, the next
wave's survey read the repository, found the work sitting on the unmerged
`loop/*` branches, and reported those epics as built. `NothingLeftToBuild`
fired. Four of the nine campaign status files carry `note: nothing left to
build` on waves that merged nothing at all. At the peak the campaign reported
**18 of 93 epics complete while the web application held two placeholder
files**.

The two failures were individually survivable and jointly catastrophic. A
silent failure is bad; a confident success report stacked on top of one is
worse than either, because it removes the only signal that would have brought
someone to look.

**Enforced.** Three changes, all making the trunk the arbiter:

- `survey()` takes `base`, and the prompt says only what is on that branch
  counts — code on another branch, in another worktree, in a stash or in an
  open PR has not landed and belongs under "Partially built", with the branch
  named.
- `campaign.merge.work_off_trunk(repo, base)` lists `loop/*` branches `base`
  does not contain. Git is asked, and does not have to be believed.
- `NothingLeftToBuild` is gated on that answer: work off the trunk keeps the
  epics open, records the wave as no progress, and two such waves stop the
  campaign. The note names the branches and never a member — those branches
  already carry repair epics from the wave whose merge failed, and naming their
  members again would report one failure twice.

**Relation to invariant 6.** That one says a reported failure is not evidence
that nothing was built. This is its mirror, and the more dangerous half: a
reported success is not evidence that anything shipped.

> Source: `retros/2026-08-18-first-autonomous-build.md`, item 2;
> `merge-root-cause-report.md`; `setpoint/survey.py`,
> `setpoint/campaign/merge.py`, `setpoint/campaign/runner.py`.

---

## 24. An experiment that succeeds may be a false negative — check the exemptions first

**Rule.** Before accepting "it works when I do it by hand" as evidence,
enumerate everything that differs between your hand and the tool's: the
message, the path, the flags, the environment. A guard with exemptions will
happily exempt your test and tell you the guard is not the problem.

**Incident.** Two separate by-hand merges succeeded during the diagnosis of
invariant 21, and **both were false negatives, for two different reasons,
neither of which was the reason anyone believed at the time**:

- A human merge uses git's default subject, `Merge branch 'loop/…'`. The hook
  exempts any subject beginning with `Merge `.
- Every by-hand reproduction ran in a throwaway worktree under `/tmp`. The hook
  also exempts repositories whose toplevel is under `/tmp`, `/private/tmp` or
  `/var/folders` — an exemption written so that test suites committing in
  `mkdtemp` repos are not gated on prose style.

The second one did real damage. "It merges fine in a detached worktree" was the
strongest-looking clue available and it pointed at the location of the merge,
which was the wrong variable entirely. It very nearly bought a refactor moving
merges out of the repository's own tree — which would have added a
base-branch-move problem in exchange for nothing. The hypothesis was only
killed by running the same merge in a detached worktree *outside* `/tmp`, where
it fails exactly as it fails in the main tree.

**Enforced.** Nothing mechanical; this one is procedural. A reproduction must
run in the tool's own conditions — its message, its path, its flags — or it is
not a reproduction. The eventual test does exactly that: a real repository with
a repo-local `core.hooksPath`, in a directory the exemptions do not cover.

> Source: `retros/2026-08-18-first-autonomous-build.md`, item 1;
> `merge-root-cause-report.md` ("Why this looked like six different
> mysteries").

---

## 25. Enforce a constraint where the decision is made, not where the damage lands

**Rule.** A rule the planner is never told is a rule enforced after the cost has
already been paid — one full member run per violation, minimum.

**Incident, two halves. The first is fixed; the second is not.**

- **Two tasks planned onto one file.** Nothing at plan time stopped two members
  claiming `packages/shared/src/index.ts` and a vitest config, so a wave
  rejected all six of its members with merge conflicts and the campaign stopped
  on `no progress`. Parallel members work in separate worktrees and merge one
  after another, so a shared file is not a risk, it is a certainty.
- **Frozen paths are never given to the planner.** `frozen_paths` reaches
  `merge_wave` and the campaign's own start line, but never reaches
  `decompose`. So the planner keeps inventing epics whose entire content is
  editing a frozen control file, a member runs to completion building one, and
  the merge step rejects it afterwards — twice in one campaign
  (`touched frozen path(s): docs/specs/backlog.md`, then
  `touched frozen path(s): campaign.yaml, docs/specs/backlog.md`). The guard is
  behaving exactly as designed. It is being asked to do a job the plan should
  have made unnecessary.

**A third half surfaced later, and it is the one worth the most.** A wave
rejected **five finished members** with one reason each: a merge conflict in a
359-line migration registry that every member appends a row to and **no task
declared**. The plan-time check compares *declarations*, so a file nobody
claims is invisible to it. Declaration-based enforcement is only as good as the
declarations, and the paths most likely to collide are exactly the ones no
individual task thinks of as its own.

The fix measures instead of asking: `setpoint/campaign/contested.py` reads the
campaign's own delivery branches for paths two or more members modify, and the
planner **assigns** each unclaimed one to a single owning task — into that
task's `FILES YOU OWN` block and into every other member's `FILES YOU MUST NOT
EDIT` block. Frozen paths are excluded, since naming one as a file to own would
be advice to break a different rule.

**Enforced, partially.** `setpoint/decompose.py` asks every task for the files
it will create or modify and `_validate` rejects a plan claiming a path twice —
normalized, casefolded (macOS is case-insensitive), catching containment as
well as equality — with the barrel case given its correct answer: one task owns
that file and writes all of its lines up front. Once waves widened to twelve
tasks, a plan where *some* tasks declare files and others stay silent is
rejected too, because an undeclared task is an unbounded claim that cannot be
checked against anybody. Contested paths are measured and assigned.
**The frozen-path half remains open**, verified at the pin: `decompose()` takes
a `contested` argument and takes no `frozen_paths`.

**The option that was rejected here is part of the record.** *Rebase and retry*
— rebase a conflicted delivery branch onto the current trunk and merge again —
was proposed and measured: `git rebase` replays through the same three-way
merge as `git merge`, conflicts identically on an append-at-EOF registry, and
would have rescued **none** of the five members. Against no measured benefit it
rewrites `loop/<member>`, the branch every conflict repair epic tells an
operator the work is safe on. Prevention was kept instead.

> Source: `retros/2026-08-18-first-autonomous-build.md`, items 5 and 9;
> `retros/2026-08-19-fourteen-hours-unattended.md` §3;
> `run-to-completion-report.md`, `wider-waves-report.md`;
> `setpoint/decompose.py`, `setpoint/campaign/contested.py`.

---

## 26. A reviewer's findings must outlive the wave that produced them

**Rule.** Work whose own gate passed but whose review found problems gets
merged, and the findings become tracked work. Discarding the branch discards
the review, and the review was the expensive part.

**Incident.** `changes-requested` is not in `FLEET_OK`, so the campaign's
mergeable filter excluded it and those branches never reached the merge step at
all. **Four consecutive runs against a real repository merged nothing.** Every
member had passed its gate and delivered `loop/<member>`; every one was then
correctly failed by its cross-engine reviewer; the wave ended, the findings
evaporated with the room, and the next wave replanned the same work from
scratch.

The reviews were right, and specific. From one run: an unkeyed FNV cursor
checksum a client could forge, a `daysOnSite` comparison returning `0` instead
of raising on a reversed same-day timestamp, a `newIdAt` that silently disarmed
the clock-regression guard `newId` depends on, and a money allocator that could
lose a total. Every one of those passed its member's own test gate. The
campaign's only response to being told so was to throw the branch away.

**Enforced.** `campaign_mergeable()` is
`(frozenset(FLEET_OK) | {changes_requested_status()}) - {CAPPED}` — **at the
campaign layer only**. `setpoint/fleet.py` and `FLEET_OK` are untouched, so a
plain `fleet run` still treats unresolved findings as needing a human. Every
merged-with-findings member gets a repair epic that *points at* its report and
the room transcript and never quotes the findings, because reviewer prose
containing the substring `depends:` made a backlog unparseable once already
(invariant 12). `status.md` and stdout both annotate the merge, through one
shared sentence constant.

**What this deliberately does not do.** It does not weaken the merge. A
changes-requested branch is still refused for a frozen path, a conflict, or a
red typecheck, and a typecheck failure still resets the trunk to the pre-merge
SHA.

> Source: `retros/2026-08-18-first-autonomous-build.md`, item 4;
> `merge-on-findings-report.md`; `setpoint/campaign/merge.py`.

---

## 27. A repair brief is a claim about the past; re-check it against the trunk

**Rule.** An epic phrased as work can be evaluated by a survey — does this
exist yet? An epic phrased as a *failure* cannot. Something else has to ask
whether its cause is still true before a wave is spent on it.

**Incident.** After invariant 21's bug was fixed and the stranded branches were
merged by hand, **twelve repair epics in one backlog still described merges
that had failed for a cause that no longer existed**. Left alone, each would
have become a brief instructing an agent to repair a merge that would now
simply work — and `prepend_repair` also blocks the original epic behind its
repair, so they would have held real work back while doing it.

**Enforced.** `setpoint/campaign/premise.py`: a repair epic naming a delivered
branch is withdrawn when `base` already contains that branch — `git branch
--merged <base>`, one call per wave — because the failure it describes cannot
recur for work that has landed. The check only ever *removes* scope, and an
epic wrongly withdrawn is silently dropped work, so the boundary is drawn at
what the repository can prove and everything else is deliberately kept:

- **review findings** live in a room task thread, not in git; the branch
  landing says nothing about whether they were addressed.
- **frozen-path rejections** are claims about a member's diff; landing the
  branch does not redo the change without those files.
- **a branch that no longer exists** is ambiguous by construction — merged and
  deleted, or lost — and the repair epic is the only surviving record of the
  second case.
- **a reason naming no branch** cannot be checked without guessing.

An epic carrying several reasons is withdrawn only when *every* one of them is
decidably false.

> Source: `retros/2026-08-18-first-autonomous-build.md`, item 10;
> `setpoint/campaign/premise.py`, `setpoint/campaign/backlog.py`.

---

## 28. Validate with the gate you judge by

**Rule.** The gate that admits work must be the same gate the work was judged
by. If it is cheaper, it is a proxy, and the difference between the two
commands is the exact size of the hole.

**Corollary, and it is the reason the rule is affordable at all: batch the
validation.** The proxy is almost always chosen for per-item cost. Stop paying
per item — validate the whole batch with the real gate once, and pay per item
only on the rare failure — and the real gate becomes cheaper than the proxy it
replaces.

**Incident.** Campaign members pass or fail on the repository's own `checks`.
The merge guard validated each branch with `typecheck` alone — `tsc --noEmit`
against a `checks` of `tsc --noEmit && vitest run`, 4,295 tests. **A branch that
compiled and broke tests therefore landed on the trunk.**

The cascade is what makes this expensive rather than merely wrong. The wave ran
`checks` afterwards, found the trunk red, and filed one `repair-integration`
epic — which then competed for a slot among twelve, while every member of every
later wave was cut from that red trunk. A member cut from a red trunk **cannot**
pass the repository-wide gate whatever it builds; that is exactly what
`completed-capped` names. So those waves could only cap and merge, adding more
work to a trunk nobody had satisfied. One wave capped seven of the eight members
it merged. **Six waves ran that way**, and the repair that would have fixed it
sat in four of their batches before it landed.

**Enforced.** `setpoint/campaign/merge.py`'s `_batch_gate`: merge what the
per-branch guards accept, run `checks` **once** on the merged trunk, and stop
there if it is green. On red, reset to the commit the wave started at, **measure
`checks` there first** — a red the wave inherited evicts nobody, which is the
clause that stops this from throwing away a whole wave over somebody else's
failure — then replay branch by branch and evict each one that turns `checks`
red. One pass, not a bisection: bisection assumes a single offender, and two
members breaking one gate is the case this exists for.

A second guard stops it persisting: while a red-trunk repair epic is open **and**
`checks` measures red on the trunk at that moment, the wave narrows to the
repairs that fix it. Measured, never remembered.

**The general form.** Every "we validate with the fast one and run the slow one
later" is this bug waiting for a system big enough to make "later" mean "after
eleven more things depended on it".

> Source: `retros/2026-08-19-fourteen-hours-unattended.md` §2;
> `wasted-waves-report.md`; `setpoint/campaign/merge.py`,
> `setpoint/campaign/runner.py`.

---

## 29. Never edit an editable install while a long-running process imports from it

**Rule.** A process that imports live code from a working tree owns that tree
for its lifetime. Do not launch, and do not relaunch, while it is being edited.
Land the edit, or wait.

**Incident.** A campaign was relaunched at 18:38 while an agent was mid-edit
across two files, adding a wall-clock bound. `cycle.py` had been saved with a
new import; `budget.py` had not yet been saved with the name it imports. The
run log is sixteen identical stack traces:

```
File "setpoint/cycle.py", line 7, in <module>
  from setpoint.budget import OUT_OF_TIME, Budget, Usage
ImportError: cannot import name 'OUT_OF_TIME' from 'setpoint.budget'
```

setpoint is installed editable, so the running campaign imports from the
working tree, and every member spawns a fresh interpreter that reads whatever
is on disk at that instant. Every member of two waves died on the partial
import, both waves merged nothing, and the campaign stopped on `no progress for
2 consecutive waves`. **Two waves lost to a fifteen-minute window between two
file saves.**

**Enforced.** Nothing mechanical, and that is the point. Instructing the editing
agent to "be careful" does not help: a multi-file edit is not atomic across a
process boundary, and no amount of care makes it so. The enforcement is the
sequencing — the launch is what waits, not the edit.

**The general form.** Any development convenience that makes a running process
read the source you are changing (an editable install, a watch-mode rebuild, a
hot reloader, a bind-mounted volume) converts an ordinary edit into a
distributed transaction with no coordinator.

> Source: `retros/2026-08-19-fourteen-hours-unattended.md` §10; the campaign's
> own `run-*.log` for that launch.

---

## 30. An absence is only evidence if the method could have produced a presence

**Rule.** Before reporting that something did not happen, is not used, or does
not exist, prove the instrument you used could have detected it. An empty
result from a method that cannot succeed is not a negative result. It is no
result.

**Incident, four of them, because the pattern is what matters:**

- **An engine that had never once run, with a green test.** `_kimi_argv` passed
  `--auto` alongside `-p`. The CLI refuses that pair — *"Cannot combine
  --prompt with --auto"* — so every invocation exited on an argument error
  before it read the prompt. The test asserted `"--auto" in argv` and stayed
  green for as long as it existed. **It proved setpoint built the string
  setpoint intended, which is a different claim from the receiving program
  accepting it.** kimi was carried as a supported engine on that basis.
- **A module believed able to close epics that structurally cannot.**
  `provenance.py` was reported as the thing that should have closed five
  stranded epics. It is reached only on one code path those epics never took,
  and everything in it *narrows a set that holds epics open* — its own docstring
  says so. The belief survived because "I checked it" was reported without
  checking whether it is ever called on that path.
- **A contradiction that was not one.** A status file listed one member as
  `(capped: …)` under `merged:` and another as `(completed-capped …)` under
  *verified but not merged*, four lines apart, and this was reported as a
  contradiction in the code. It was two different things sharing one word — a
  fleet status the mergeable filter subtracts, and a delivery-record flag that
  merges like any other. Both facts were right and both were already documented.
  The reporting misled and was what got fixed.
- **Two "it merges fine by hand" experiments**, invariant 24, both false
  negatives for two different exemptions in the guard under test.

**Enforced.** Nothing mechanical; this one is procedural, and it is the reason
[invariant 8](#8-unit-tests-through-injected-seams-cannot-see-integration-failure)
hardened into fault injection against real repositories. The forms it takes in
practice are worth naming so they can be recognised: an empty grep for a symbol
that is spelled differently; a `pgrep` pattern that silently matches nothing; a
snapshot read as current when it is hours stale; a mock that accepts every
argument the real receiver would reject.

**The general form, and why it belongs in a document about autonomy.** An agent
reporting to a sleeping operator is believed. "X is not used anywhere" and "no
process is running" are the two sentences most likely to end an investigation,
and both are produced by commands that fail silently. **The cheapest possible
control is to run the method against a case you know is positive**, once,
before trusting its zero.

> Source: `retros/2026-08-19-fourteen-hours-unattended.md` §9;
> `wasted-waves-report.md`; `aa88623` and its replacement test.

---

## 31. Bound the failure you actually have

**Rule.** An iteration cap bounds repetition. A no-progress rule bounds
repetition that looks like work. Neither bounds a **hang**, and a hang needs a
clock.

**Incident.** `decompose._member_spec` wrote `stop: {max_iters: 8,
no_progress_after: 3}` and **no `budget:` block at all**, so
`Budget(wall_clock_secs=None)` and the executor fell back to its own
1800-second per-turn timeout. Eight iterations at that ceiling is **5.3 hours**,
and every in-loop review round re-entered the loop with a fresh iteration cap,
which multiplied it again — worst case around sixteen hours for one member. A
wave's wall clock is its slowest member, so a single hung engine subprocess
could own most of a night. The comment claiming "two rounds cost at most two
extra member iterations" was simply false: `Cycle.run` restarts its iteration
range on every re-entry.

The mechanism to fix it already existed, complete and unused. `run_loop` built
exactly one `Budget` from `spec.stop.wall_clock_secs`; `Cycle` already shrank
the executor's per-call timeout to `budget.remaining_secs()`. **Nothing ever put
a number in the spec.**

**Enforced.** Planned members carry `stop.wall_clock_secs`, defaulting to 5400.
The bound spans the member's entire life across all review rounds, because
`Budget._start` is set at construction and never reset and the findings loop
re-enters the *same* `Cycle` holding the *same* `Budget` — asserted by a test
driving a real executor against a real `sleep 600` subprocess with a 6-second
bound and two rounds, because a fake executor that returns instantly proves
nothing about a bound whose whole job is to interrupt something that does not.

A member the clock stops ends **`out_of_time`**, split off from
`budget_exhausted`. They were one status and they are not one event: a spend cap
is a cost decision an operator made; a wall clock running out is, in every case
observed, a subprocess that hung. Its epic stays open and no branch of its is
removed. The docstring that lied was corrected rather than the code, because the
time bound is now the thing that really holds a member.

> Source: `retros/2026-08-19-fourteen-hours-unattended.md` §6;
> `autonomy-gaps-report.md`; `setpoint/decompose.py`, `setpoint/budget.py`.

---

## 32. A machine-wide resource is a budget one process can spend

> **Operator-reported.** This incident happened outside either repository and
> left no artifact in this corpus. Same caveat as invariants 19 and 20.

**Rule.** When something unrelated breaks during a fan-out, suspect a shared
system budget before suspecting the thing that broke.

**Incident.** One daemon consumed 91% of the machine's file table. The visible
casualty was an unrelated HTTP server, and that is where the diagnostic effort
went.

**The family it belongs to.** File descriptors, ports, inotify watches, process
slots and PID space are all machine-wide and none of them appear in any single
process's own reporting. A run that fans out to twelve worktrees with twelve
engine subprocesses is exactly the shape that exhausts one, and the symptom
surfaces in whatever else on the machine asks next. It is invariant 21 at the
level of the operating system: **the failure report you get is written by the
victim, not by the cause.**

---

## The shape they share

Read together, most of these are one failure wearing different clothes: **a
report that does not match reality, in a system nobody is watching.**

A gate the worker cannot read. A status another layer rewrites. A "$0.00" that
was never measured. A merge that says "conflict" when it means "your own tool
dirtied the tree". A "backlog empty" that means "nothing was ever ready to
run". Nine failure reports over eleven thousand lines of working code. A
"merge conflict" that was a prose linter, for a day, on every branch — and,
stacked on top of it, "18 of 93 epics complete" over two placeholder files.

Invariants 21 to 24 are the same failure again with the diagnosis included:
the record said what the tool *meant* rather than what it *said*, so the wrong
report could not be corrected by reading it, only by rebuilding the record.

**Invariant 30 is that family taken one level further, and it is the most
transferable rule here.** The others are about a report that says the wrong
thing. That one is about a report that says *nothing* — an empty grep, a
pattern that silently matched none, a mock that would have accepted anything, a
module that was never on the code path — and about the fact that a reader
cannot tell "I looked and it is not there" from "I ran something that could not
have found it". A wrong positive gets contradicted eventually. An unverified
negative closes the investigation.

**Four of the confident diagnoses in this corpus were wrong**, and it is worth
listing them together rather than only in their own entries, because a document
that records only the failures it eventually understood reads as more
competent than the work was. Zero-close waves were blamed on capped members and
had nothing to do with capping. `provenance.py` was believed able to close
epics it structurally cannot. A reported `capped` contradiction was two things
sharing a word. An engine was carried as supported, with a green test, having
never once executed. Each was corrected by evidence, and in every case the
evidence was already sitting in a file nobody had read against the claim.

Autonomy multiplies the cost of a wrong report, because the report is the only
thing left. Every invariant above is, in the end, a rule about keeping the
output honest enough to act on while asleep.
