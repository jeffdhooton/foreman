# 3. Campaigns

> ## Shipped, then met a real product, then ran a night unattended
>
> `setpoint fleet campaign` is **merged**. The driver landed on setpoint's
> `main` at `259a584` on 2026-08-17, after six live smoke runs — *NOT SAFE*
> four times running, the last of those *"NOT SAFE, but this is the first
> round that is close,"* before the fifth and sixth each answered "would I run
> this unattended for eight hours" with **yes**.
>
> Forty minutes after that merge it was pointed at a real greenfield product
> build and run **nine times over about eighteen hours**, with a person
> restarting it roughly every 45 minutes. That is the first time this layer
> had been asked to build a product rather than a feature, and it found more
> than all six smoke runs put together — including the single most expensive
> defect in this corpus, in which every "merge conflict" the campaign had ever
> reported was the operator's own `commit-msg` prose linter. Everything under
> [What the first real product build
> changed](#what-the-first-real-product-build-changed) is post-sign-off.
>
> On 2026-08-18/19 the same campaign then ran **14 hours 40 minutes with
> nobody watching** — the previous best was 2h56m — over ten waves, putting
> 206 commits on a trunk that stayed green. It stuttered the whole time, in a
> pattern invisible from any single wave, and the first confident diagnosis of
> the stutter was wrong. Everything under [What fourteen hours unattended
> changed](#what-fourteen-hours-unattended-changed) is newer still, and parts
> of the sections above it are corrected there rather than in place.
>
> Written against setpoint's `main`; see [`MANIFEST.json`](../MANIFEST.json)
> for the pin. `retros/2026-08-18-first-autonomous-build.md` and
> `retros/2026-08-19-fourteen-hours-unattended.md` are the primary accounts.

A fleet run is one wave. A **campaign** runs waves until the work is done: it
plans from a backlog, runs a fleet, merges what passed, turns what failed into
repair work, and goes again — unattended, overnight.

```yaml
name: my-campaign
repo: ~/workspace/myapp
engines: [claude, codex]
backlog: docs/specs/backlog.md
checks: npm run check
typecheck: npx tsc --noEmit
install: npm ci
frozen_paths:
  - packages/shared/
  - db/migrations/
wave_size: 4
max_waves: 3
repair_budget: 8
max_tasks: 12
concurrency: 8
member_wall_clock_secs: 5400
churn_stop: false
```

`checks` and `typecheck` are both required at load: `checks` is every member's
broad gate, the post-merge detector **and** the gate the whole wave is
validated against; `typecheck` guards each individual merge. `repo` must
already be a git repository — members work in worktrees and the campaign
merges their branches.

Everything after `frozen_paths` is eagerly validated and defaulted, so a
campaign file written before any of it existed behaves exactly as it did.
`repair_budget` defaults to `2 * wave_size`; `member_wall_clock_secs` defaults
to 5400 and is covered under [Bounds](#a-member-has-a-life-not-just-an-iteration-count);
`install` is inferred as `npm ci` for a repository with a root
`package-lock.json`, inferred as nothing else, and `false` turns it off.
`max_tasks` and `concurrency` are covered under
[How wide a wave runs](#how-wide-a-wave-runs).

## The layer boundary that makes it legal

The campaign merges. The loop must never merge. Both are true because the
campaign is a **layer above `run_fleet()`**, acting after the fleet returns,
where the loop's delivery contract no longer applies. It never sets
`deliver.merge`; that field is still refused at two layers, in `spec.py` and
independently inside `deliver()` itself, so it holds even if something calls
`deliver()` directly.

This is not a technicality. Keeping merge authority outside the thing that
writes the code is what makes the frozen-path guard and the typecheck guard
possible at all — they live in the merger, which is not the author. See
[invariant 1](invariants.md#1-the-loop-never-merges).

## Preflight: proving the tree, then moving it

Before wave 1 plans anything, the campaign looks at the repository twice —
once as it finds it, once after running `checks` in it — and refuses on any
untracked, unignored path, or on `checks` modifying a *tracked* file. Either
way it names the paths and exits 2.

The reason is
[invariant 9](invariants.md#9-a-tool-must-not-dirty-the-tree-it-is-about-to-merge-into):
delivery does `git add -A` in each worktree, so an untracked file lands on
every member branch, and `git merge` then refuses to overwrite the
identically-named file sitting on the trunk. Unfixed, that surfaces as
`rejected <member>: merge conflict` on every branch of every wave — the
campaign merges nothing for its entire run, after paying for a survey, a plan
and a parallel agent run. A `checks` command that merely *fails* does not
block the start: a red repository-wide gate is the normal state of an early
campaign. The preflight undoes what it finds — files `checks` created are
deleted, tracked files it changed are restored with `git checkout --` — and
touches nothing that was already dirty before it ran.

**The same preflight moves the checkout onto `base`, and restores it on every
exit.** This closed a real defect, and it is worth stating exactly what the
defect was: member worktrees are cut from `origin/<base>` when the repository
has a remote and from the local `HEAD` when it does not. On a repository with
no remote — a freshly `git init`ed project, before anyone adds one — an
operator sitting on a feature branch with work in progress had that work
branched into every member and then **merged onto the trunk by the wave that
followed**, because `HEAD` was their branch, not `base`. The fix moves the
repository onto `base` before wave 1 plans anything, prints that it did so,
and restores the operator's original branch when the campaign ends —
including when it ends by refusing.

Two cases refuse the move outright rather than attempt it:

- **`base` does not exist as a local branch.** Create it, or point `base:` in
  the campaign file at the branch you mean.
- **The tree carries uncommitted changes to tracked files while sitting on a
  different branch.** Switching would carry those changes onto `base`, so the
  campaign asks you to commit or stash first. An operator already sitting on
  `base` with their own edits is untouched — no switch is needed, so nothing
  is checked, and the old behavior applies: a refusal at the first merge,
  naming the paths.

After the restore, the working copy shows the *pre-campaign* backlog again,
because the campaign committed its own backlog updates onto `base`. Nothing is
lost — the accurate file and every merge are one `git checkout` away — and the
restore line says so by name.

## One campaign per repo

**Two campaigns against one repository destroy each other.** The incident that
forced this: campaign B force-removed campaign A's in-flight worktree,
finished, and exited 0 with `backlog empty`, while campaign A — still
alive — carried on and committed a stale backlog over B's, marking B's merged
epics `[ ]` again. One repository, two exit codes, and the file this doc calls
"campaign history and the resumption point after a crash" left lying about
what was actually built.

The likeliest trigger is not two deliberate launches. It is an operator who
thinks a campaign has hung and starts another — and a campaign in its
rate-limit backoff sleeps fifteen minutes in total silence, which is precisely
the state that invites a relaunch.

**Enforced.** A campaign takes a lock at `<repo>/.git/setpoint-campaign.lock`
for its whole run and refuses to start while another holds it. The lock is
keyed on the *repository*, not the campaign name — two differently-named
campaigns collide just as badly, because member names are model-invented
slugs planned from the same backlog, and two fleets reach `setpoint/data-layer`
independently. A lock whose recorded process is gone is reclaimed on the next
launch, with a line saying so, so a `kill -9` never locks a repository out of
campaigns forever. A lock recorded on another host cannot be probed for
liveness, so it is refused rather than guessed at — delete the file by hand if
you are certain.

The lock does not cover a plain `setpoint run` or `setpoint fleet run` started
against a repository a campaign is using. That still races the campaign for
the member branch name, and whoever asks second loses: git refuses the
worktree and that run exits 2 naming the branch and the other run. Nothing is
force-removed and no work is lost — the gap is an unfriendly error, not a
data-loss hole.

## The backlog owns the scope

A markdown checklist in the target repository:

```
- [ ] data-layer: D1 schema and zod contracts
- [ ] customer-crm: accounts and sites (depends: data-layer)
```

Ordering matters — a repair epic is inserted at the front and therefore runs
next. Dependencies are the only mechanism enforcing sequencing, so a malformed
`depends:` clause that parsed to "no dependencies" would make a blocked epic
look ready. It is a hard parse error for that reason.

**Give wave 1 a single epic with no dependencies** — the contracts and the data
layer — and make everything else depend on it. Boundary pressure is highest
when the repository is empty, so wave 1 is deliberately serial.

The backlog is the one campaign artifact that lives *inside* the repository:
the campaign commits its own updates to it onto `base` after every wave, so
the file doubles as campaign history and as the resumption point after a
crash. Everything else — the idea file, `plan.md`, `tasks.json`, member specs,
`fleet.yaml` — goes to `~/.setpoint/campaigns/<name>/wave-N/` and never into
the repository, because the campaign must leave the tree it merges into clean.

## How wide a wave runs

Three numbers, and they are not the same one:

| Setting | Default | What it controls |
|---|---|---|
| `wave_size` | 4 | how many backlog epics one wave carries |
| `max_tasks` | 12 | the ceiling on parallel tasks the planner may cut those epics into |
| `concurrency` | 8 | how many of those members run at once, clamped down to the task count, never up |

`max_tasks` and `concurrency` used to be hardcoded in `decompose` at 6 and 4,
so raising `wave_size` gave the planner more *scope* rather than more *agents*
and every campaign ran four to six concurrent members whatever its file said.
A plain `fleet plan` outside a campaign still gets 6 and 4, byte for byte.

**What made a wider wave safe is plan-time file ownership.** Every task
declares the files and directories it will create or modify, and `_validate`
rejects a plan that claims a path twice — normalized, casefolded (macOS is
case-insensitive, so `Shared/x.ts` and `shared/x.ts` are one file on checkout),
and catching containment as well as equality. The barrel case gets its correct
answer stated in the prompt: one task owns that file and writes all of its
lines up front, including the lines for work the other tasks have not written
yet.

The rule exists because a wave once rejected all six of its members with merge
conflicts over `packages/shared/src/index.ts` and a vitest config, having
handed the same two files to six parallel agents in six separate worktrees. At
twelve tasks a single collision costs a twelve-member wave, so `_validate` also
rejects a plan where *some* tasks declare files and others stay silent — an
undeclared task is an unbounded claim that cannot be checked against anybody.
Silence from *every* task is still allowed, because that is what a bundle
planned before the feature existed looks like. See
[invariant 25](invariants.md#25-enforce-a-constraint-where-the-decision-is-made-not-where-the-damage-lands).

**Engine assignment is rebalanced after planning rather than trusted to the
prompt.** Each engine is a separately rate-limited account and the usage-cap
backoff sleeps fifteen minutes when one trips, so a twelve-task wave that lands
nine members on one engine stalls where a six/six split would not. The
planner's own choice is kept wherever it fits under an even share; only the
overflow moves, ties broken by the caller's engine order. A single-engine fleet
is a no-op and an already-even plan is untouched, so nothing shuffles between
re-plans. `plan.md` states the resulting split.

Merging stays strictly sequential — merge, typecheck, then the next branch —
because the per-branch typecheck-and-revert is what keeps the trunk
compiling. Twelve typechecks was measured rather than assumed: about 1.5s warm
against a real TypeScript monorepo, so roughly twenty seconds of added merge
time per wave, against members that each run for minutes.

**Sequential typechecks are not the whole gate, and believing they were cost
six waves.** See [Validate with the gate you judge
by](#validate-with-the-gate-you-judge-by).

**The residual risk is stated rather than hidden.** A model that plans two
tasks onto one file now fails the wave at planning, which counts as no
progress, and two such waves stop the campaign. That is the loud failure the
design wanted, but a model that collides *deterministically* would stop a
campaign that previously merged partially.

## The guarded merge

Per wave: plan from the ready epics (with the survey on), run the fleet, then
merge each `loop/<member>` branch **one at a time**:

```
for each mergeable member branch:
    no branch exists              -> reject; the epic stays open
    diff touches a frozen path    -> reject
    git merge --no-verify --no-ff -> unmerged paths? a real conflict, reject
                                  -> failed with NO unmerged paths?
                                     re-establish a clean base and retry (x3)
    diff changed a manifest?      -> install; failed? revert; reject
    typecheck                     -> red? revert to the captured SHA; reject
    otherwise                     -> keep
after the wave, ONCE:
    checks on the merged trunk    -> green? done
                                  -> red? reset to the wave's starting commit,
                                     measure checks THERE first (an inherited
                                     red evicts nobody), then replay branch by
                                     branch and evict whoever turns it red
still red, and not this wave's doing:
                                  -> one repair-integration epic, and the next
                                     wave plans only that
```

**`--no-verify` is load-bearing and it is the most expensive line on this
page.** `git merge` runs the `commit-msg` hook on the merge commit it is about
to write; on a machine that lints commit prose globally through
`core.hooksPath`, the generated message `campaign: merge <member>` fails the
lint, git prints `Not committing merge`, exits non-zero, and leaves a fully
merged index with **zero unmerged paths**. That surfaced as `merge conflict` on
every branch of every wave for a full day. See
[invariant 22](invariants.md#22-a-machines-generated-commits-must-not-be-gated-on-a-human-prose-linter).

**Mergeable is wider than fleet-OK.** A member whose own gate passed and whose
cross-engine reviewer asked for changes merges anyway, and its findings become
a repair epic — see [Merge on findings](#merge-on-findings) below.

A rejected branch does not stop the campaign. It becomes a `repair-*` epic at
the front of the backlog, and **the rejected member's own epic gains a
dependency it did not have** — `(depends: repair-<member>)` — so the next wave
fixes before it rebuilds. Without that edge both epics are dependency-free,
both sit at the front, and the next wave plans the same work twice.

Details that each cost a review round:

- The frozen-path diff uses `-z` (git C-escapes non-ASCII paths behind a quote
  by default, which never prefix-matches), `--no-renames` (pinned, not
  inherited from ambient gitconfig), and a **three-dot** range so it means
  "what this branch changed" outright rather than by luck — earlier members of
  the same wave have already moved `base` under it.
- Paths are compared casefolded, because macOS is case-insensitive and
  `Packages/Shared/x.ts` would otherwise walk past a guard protecting
  `packages/shared/`.
- The revert target is a captured **absolute SHA**, not `HEAD~1`: `--no-ff`
  does not always create a commit, and on an already-contained branch a
  `HEAD~1` reset would destroy the *previous* member's merge.
- `merge_wave` checks out `base` itself and refuses outright on a dirty tree.
  Raising rather than rejecting every member is deliberate — a dirty tree is an
  environment fault, and rejecting would manufacture N spurious repair epics.
- **The failure signature decides the verdict.** A merge that fails to *finish*
  leaves unmerged index entries; a merge git declines to *start* leaves none.
  The campaign treated both as one verdict until it learned better. A
  no-unmerged-paths refusal now re-establishes a clean checkout of `base` and
  retries up to three times, two seconds apart, because an index or a ref
  another git process holds for the length of a command produces exactly that
  shape and really does clear. A content conflict, a frozen-path violation and
  a typecheck failure are verdicts about the branch and are **never** retried;
  each has a test pinning that.
- **Whatever git actually said is in the rejection.** `_git_said` captures
  stderr then stdout at the moment of the failed attempt, before `--abort`
  touches anything; `_tree_state` captures `git status --porcelain` at the same
  instant. This is the change that made the `commit-msg` bug findable at all —
  see [invariant 21](invariants.md#21-record-what-the-tool-said-not-what-you-concluded-it-meant).

### One writer at a time inside the process

The campaign writes to one checkout from two places: `merge_wave` merging
member branches into `base`, and `_commit_backlog` committing the backlog onto
the same branch in the same tree the member worktrees share.
`campaign/treelock.py`'s `working_tree(repo)` is a per-repo, process-wide,
**re-entrant** lock. The runner holds it around the whole merge seam — around
the seam rather than inside `merge_wave`, so an injected merge step gets the
same guarantee — and `merge_wave` takes it again for itself, which is why it
has to be re-entrant: a plain lock would deadlock the campaign at its first
merge, and there is a test pinning that. `_commit_backlog` takes it and
**waits** rather than skipping: the backlog is the resumption record, and a
skipped update is a file that lies about what was built.

Cross-*process* exclusion was already handled by the campaign lock. This closes
the in-process window.

A capped member (see below) goes through this same step like any other
member's branch, and can be rejected here for a frozen path, a conflict, or a
typecheck failure exactly as a green member can.

## Capped members: verified work surviving a red trunk

A member whose *own* scoped gate passed while the repository's broad `checks`
stayed red is a **`completed-capped`** fleet success — a status that exists so
a fleet stops reporting verified work as a failure. Under a red trunk, that is
every member of every wave, which is the normal condition of a campaign whose
`checks` command has broken for reasons outside any one member's task.

> **Corrected 2026-08-19.** Capped members were later blamed for a pattern
> they had nothing to do with — waves that merged work and closed no epics.
> Across nine waves the correlation was exact and it was something else
> entirely; see [The zero-close waves were not about
> capping](#the-zero-close-waves-were-not-about-capping). The word `capped`
> was also doing two jobs at once, which made one status file read as
> self-contradictory; see [One word, two kinds of
> member](#one-word-two-kinds-of-member).

**The original defect (the first live smoke run's Critical 1): `deliver()`
only committed a branch on `"passed"`.** A capped run got no branch at all, so
`run_loop`'s cleanup destroyed its worktree and every file it had written.
Nothing was committed on any ref — no dangling object to recover, no diff
anywhere — and the campaign's own reporting then asserted the member's *gate*
had not passed, which was false: the gate had passed, and the wrong sentence
became the *next wave's repair brief*.

**The fix — `setpoint/deliver.py` — was the first change to core setpoint code
in the entire campaign effort**, everything else having been additive in
`setpoint/campaign/`. `DELIVERABLE` now includes both `"passed"` and
`completed-capped`, so a capped run commits a local `loop/<member>` branch like
any other. Push, PR and the sheet update stay gated on `"passed"` alone: a
capped run's broad gate is red, and nothing whose gate is red may reach a
remote or a tracker. A capped delivery is a branch and a report, for the merge
step and a human to look at — never more.

Getting the *reporting* right took four further attempts, and it is worth
naming why, because it is the same species of failure as the review layer's
own argument: each fix was true when written and became false when something
else changed underneath it. A fleet running in room mode — the only mode a
campaign has — remaps `completed-capped` to `review-approved` before the
campaign ever sees the status string, so three successive attempts to detect
capped members from that string were dead code. The eventual fix reads a
`delivery.json` record `deliver()` itself writes beside each member's report —
the one place that still knows the fact after the remap. Even once that
plumbing was right, the sentence describing it was wrong twice more: it first
claimed a capped member "committed and merged its branch," which was false
whenever the branch was *rejected* at the merge for a frozen path or a
conflict; and separately, the fallback line for a capped member whose *room
reporting itself* failed still read "no branch was delivered and there is
nothing to merge" — provably false the moment `deliver()` started committing
for capped runs, since `git rev-parse loop/<member>` would answer with a
commit. Both are fixed now, checked against `git log` and `git branch` rather
than against their own wording, across every shape a capped member can take:
merged, rejected, and unreported.

## Worktree ownership, twice wrong before it was right

Members run in linked worktrees checked out on `setpoint/<member>`, and a
`kill -9`, an OOM or a sleeping laptop skips the cleanup that would otherwise
remove one. Left registered, it bricks every later wave at `git worktree add
-B` with exit 128 — forever, since `git worktree prune` does not clear a
registration whose directory still exists.

Reclaiming those worktrees safely took two destructive wrong answers first:
matching the shared `setpoint-wt-*` temp directory prefix (shared with every
other campaign and every plain fleet run against the same repository), then
matching on the campaign's own member *branch names* (model-invented slugs
planned from the same backlog, which collide between two unrelated runs
constantly). Each in turn force-removed a live run's worktree and destroyed
its uncommitted work while printing that it had reclaimed something "left by
an earlier run."

**Enforced.** Ownership comes from records the campaign's own member runs
wrote, keyed on worktree *path*, checked against whether the recording process
is still alive. Nothing outside the `setpoint/<member>` branch prefix is
deleted under any circumstance, and `loop/<member>` — the branch holding
delivered work — is never deleted at all. See
[invariant 10](invariants.md#10-a-destructive-reclaim-keys-on-ownership-never-on-a-name).

## How it stops

One line, and a trustworthy exit code:

| Reason | Exit | Meaning |
|---|---|---|
| `backlog empty` | 0 | **the only success**, and since `0c1dc76` it is a flag (`CampaignResult.finished`) rather than a string comparison |
| `backlog stalled: <epic> waiting on <deps>` | ≠0 | unmet, misspelled, or cyclic dependency |
| `wave cap reached (N)` | ≠0 | `max_waves` exhausted, epics still open |
| `no progress for 2 consecutive waves` | ≠0 | nothing new reached the trunk |
| `too many open repair epics (>N)` | ≠0 | repeated failure crowding out real work; `repair_budget`, default `2 * wave_size` |
| `merge refused: <reason>` | 2 | an environment fault at merge time — a dirty tree, a failed checkout of `base` |
| `stopped by operator` | ≠0 | `setpoint fleet stop` |

There is an eighth signal that is deliberately **not** a stop: the churn
warning. See [A backlog that turns over without
draining](#a-backlog-that-turns-over-without-draining).

The runbook still lists six of these; `merge refused` is the seventh and it is
the one an operator meets in practice. It exists because `merge_wave` raises
rather than rejecting on an environment fault, and the CLI was wired to catch
that and exit 2 — the same code as a bad config file, because both mean "a
person must fix something before rerunning".

The stalled case is the one that matters most for an unattended run. It was
originally reported as `backlog empty` — a backlog whose only epic depended on
a nonexistent epic ran **zero waves and reported the success string** while the
work sat untouched. For an unattended campaign that is the worst class of wrong
answer: indistinguishable from "your product is built."

`no progress` needed its own correction: a replanned epic whose work already
landed merges again as a no-op every wave, git exits 0, and counting that as
progress kept the rule from ever firing — the campaign livelocked to the wave
cap. Only a merge that puts a new commit on the trunk counts, and the
reporting marks the rest `(already on trunk)` so stdout cannot contradict the
stop reason.

`setpoint fleet stop` writes a sentinel that halts the fleet mid-wave; the
campaign checks the same sentinel between waves so a stop before wave 1 also
works, and clears it itself once acted on — otherwise a stale sentinel from
one campaign silently no-ops every campaign launched after it. See
[invariant 11](invariants.md#11-whoever-consumes-a-sentinel-clears-it).

**`setpoint fleet stop --now` is the stop you do not wait out.** Plain `stop`
lets in-flight members finish the iteration they are in, which on a long member
turn is a long wait. `--now` writes the same sentinel — so every graceful
consumer still sees it and still starts nothing new — with the text `stop-now`.
A watchdog thread, started only by the CLI and only for `run`, `campaign` and
`supervise`, polls it once a second and kills this process's **descendants**
(`pgrep -P` walk, SIGTERM, three seconds' grace, SIGKILL), then exits 130.

Descendants rather than the process group, deliberately: agent turns are plain
`subprocess.run` calls and share this process's group, but on a shell without
job control so does the operator's own shell. No new teardown was invented — a
campaign halted this way leaves its lock file and its member worktrees
registered, and the lock and worktree reclaim already handle exactly that from
a killed run. Committed work is safe, because members commit to their own
`loop/<member>` branches as they go and the trunk only moves through a merge
that has already finished. A sentinel written before the watch began is
ignored, so a stop asked of a run that is already over cannot kill the next
one. Measured end to end: parent and child both dead within ~3.5s.

## Unattended operations

- **Rate limits arrive as prose.** The engines run against subscriptions, so a
  cap appears in a member's log as English, not as an HTTP status. The campaign
  scans the log's **tail** — one incidental `RATE_LIMIT_ERROR` printed earlier
  in a transcript otherwise poisons that member permanently — sleeps 15
  minutes, and reruns that one wave once. A cap that outlasts the wait shows up
  as a wave that merged nothing, and two of those stop the campaign.
  **Scanning the tail was necessary and not sufficient**: reading *every*
  member's log meant a member that passed while building retry handling wrote
  the detector's own patterns into its summary. Only the members a wave **lost**
  are scanned now, because a cap is what ends a run. See
  [Seven bugs from deliberate fault
  injection](#seven-bugs-from-deliberate-fault-injection), item 1.
- **`status.md` streams after every wave**, and a relaunch rolls the previous
  one aside rather than erasing it. Wave planning bundles under
  `~/.setpoint/campaigns/<name>/wave-N/` are archived the same way, so a
  crash and a resume leave two readable halves rather than one overwritten.
- **An empty `frozen_paths` is legal and disarms the only guard** standing
  between parallel agents and shared contract files, so the start line prints
  the effective list in as many words.

## The review-branch fix: landed, and now validated

Every member is reviewed by a **different engine** before its work counts as a
fleet success — the mechanism [02-fleets.md](02-fleets.md) documents in
general. Dispatching that review at the right *branch* turned out to matter
more than it looks.

`deliver()` runs `git checkout -B loop/<member>` in the worktree and commits
there, so the worktree branch `setpoint/<member>` keeps only whatever commits
the worker made *itself* — never the delivery sweep. A worker that leaves
everything to the sweep, which is common and not a fault, leaves that branch
identical to `base`. Pointing a reviewer at it shows an empty diff, **and an
empty diff is easy to approve.** `branch_to_review()` now resolves at review
*dispatch* time — not at task-post time, before `loop/<member>` even
exists — to the delivered branch when one exists, falling back to the
worktree branch only when it does not.

**This fix was unvalidated when it landed, and the first live product run
validated it.** Every review across all six smoke runs had been answered by a
stub engine that posts a verdict without reading a diff, so no run in the
hardening effort could tell a correct review from a review of nothing. That is
why the fix was flagged rather than made for the first five rounds, and it
landed anyway on the call that a one-line, well-tested change should not wait
indefinitely for a harness that cannot exercise the thing it changes.

Nine campaign runs later, with real reviewers on both engines, the answer is
unambiguous. Reviewers cited exact line ranges in the delivered code
(`api/src/db/scope.ts:17,64-75`), reproduced findings against real fixtures,
independently re-ran the branch's gate from a clean archive, and mutation-tested
guards to prove the gate held them. Not one review reported an empty diff.
Whatever the reviewers were reading, it was the delivered work.

That is one of the two things this layer had never had evidence for. The other
is still open — see [the classifier and the
supervisor](#the-classifier-and-the-supervisor-unproven).

## Six smoke runs, and what each found

The honest shape of hardening this layer was not a straight line. Six live
runs against a real scratch repository, stub engines, no model calls:

1. **NOT SAFE** — three Criticals, four Importants, none visible to 506
   passing tests or two whole-branch reviews. Capped members destroyed;
   crashed members bricked every later wave; the campaign's own `checks` run
   dirtied the repository it was about to merge into.
2. **Still NOT SAFE** — four of seven fixes held. The capped-member fix was
   dead code on the real path, defeated by the room's status remap; the
   dirty-tree fix was defeated by its own side effect; and the crash-recovery
   worktree reclaim — matching on a shared temp-directory prefix — destroyed
   a concurrent run's uncommitted work and deleted delivered `loop/<member>`
   branches. Two new Criticals, four new Importants.
3. **NOT SAFE, but the first round that is close** — every run-2 defect
   addressed; two fixes scoped slightly too narrowly, each leaving a live
   hole (the preflight didn't see a tracked-file dirtying gate; worktree
   ownership was still partly name-based).
4. **NOT SAFE as a blanket statement, one guard away, and safe today on any
   repo with a remote** — the worktree lock (see [One campaign per
   repo](#one-campaign-per-repo)) landed and held under direct attack in
   every form tried. What was left, both new: on a repository with **no**
   remote, a campaign started off `base` still merged the operator's own
   unfinished work onto the trunk — the worst finding of the whole
   effort — and a capped member now merged with no marker anywhere in
   `status.md`, contradicting the runbook outright.
5. **Yes — I would run it** — the base-branch guard and the capped marker both
   landed and held under a fresh regression sweep in the exact deployment
   shape (fresh `git init`, no remote, an operator on a feature branch with
   real work in progress, an `npm run check`-shaped gate). One flaw
   remained: a capped-and-rejected member's status line claimed a merge that
   had not happened.
6. **Sign-off confirmed** — the run-5 flaw fixed and checked against `git
   log` and `git branch` rather than its own wording, across every shape a
   capped member can take. One finding, pre-existing and outside campaign
   code entirely (a fleet-level report line, not the campaign's own).

**Each of the first five rounds found something the previous round's fixes
had introduced or missed.** That is not a footnote to the hardening — it is
the fact this repository considers worth trading. A test suite that roughly
tripled over the same arc never found any of the Criticals; only running the
real binary against a real repository did.

And the sixth round's sign-off was still not the end. The next section is what
the first real product found, after all of this.

## What the first real product build changed

Everything above this line was true when the branch merged. Then it was
pointed at a real greenfield product — a parity build of a commercial SaaS,
93 epics, two engines, a repository that had existed for forty minutes — and
run nine times over about eighteen hours. Six live smoke runs against a
scratch repository could not simulate: a machine with a global prose hook, a
product spec that contradicts a task brief, models inventing their own epic
names, or reviewers that actually read the code.

Every subsection here is a defect the sign-off did not catch. The forensic
account is `retros/2026-08-18-first-autonomous-build.md`.

### The merge that was never a merge failure

**Every "merge conflict" the campaign reported, across five runs and a full
day, was the repository's own `commit-msg` hook rejecting `campaign: merge
<member>` for a lowercase subject line.** `git merge` runs `commit-msg` on the
merge commit it is about to write; git printed `Not committing merge`, exited
non-zero, and left a fully merged index with **zero unmerged paths**, identical
on every branch and every retry. The merge always succeeded. Only the commit
was refused.

Four hypotheses were formed and falsified by experiment before the cause
surfaced, and it surfaced only after the campaign was changed to record git's
own stderr instead of its own inference about it. Two "it merges fine by hand"
experiments were **false negatives for two different reasons** — git's default
merge subject is exempt from that hook, and so is any repository whose toplevel
sits under `/tmp`, `/private/tmp` or `/var/folders`, which is where every
by-hand reproduction had been run. The strongest-looking clue in the whole
diagnosis was that path exemption, not the worktree everyone thought it
implicated.

The fix is one flag. The reasoning behind it was already written down in two
other places in the same codebase.

Three invariants come out of this one bug:
[21](invariants.md#21-record-what-the-tool-said-not-what-you-concluded-it-meant),
[22](invariants.md#22-a-machines-generated-commits-must-not-be-gated-on-a-human-prose-linter),
and
[24](invariants.md#24-an-experiment-that-succeeds-may-be-a-false-negative--check-the-exemptions-first).

### Trunk-based epic completion

The bug above hid a second one, and the second one is worse.

While merges were failing, the next wave's survey read the repository, found
the work sitting on the unmerged `loop/*` branches, and **marked those epics
done**. `NothingLeftToBuild` fired. Four of the nine status files record
`nothing left to build` on waves that merged nothing. At the peak the campaign
reported **18 of 93 epics complete while the web application held two
placeholder files**.

An accounting layer that can report success while the work never landed is the
most dangerous shape in the system, because it removes the one signal that
would have brought a person to look. Completion is now judged against the
trunk: `survey()` takes `base` and is told only what is on that branch counts;
`work_off_trunk(repo, base)` asks git which `loop/*` branches `base` does not
contain; and `NothingLeftToBuild` closes an epic only when the answer is
nothing. See
[invariant 23](invariants.md#23-an-accounting-layer-that-can-report-success-while-nothing-landed-is-worse-than-no-accounting).

### Merge on findings

A member whose own gate passed and whose cross-engine reviewer asked for
changes is now merged, and its findings become a repair epic for the next wave.

Before that, `changes-requested` was simply not in `FLEET_OK`, so those
branches never reached the merge step at all and **four consecutive runs merged
nothing**. The findings evaporated with the room and the next wave replanned
the same work from scratch. The reviews were right and specific — an unkeyed
cursor checksum a client could forge, a money allocator that could lose a
total — and the campaign's only response to being told so was to discard the
branch.

The widening is at the campaign layer only: `fleet.py` and `FLEET_OK` are
untouched, so a plain `fleet run` still treats unresolved findings as needing a
human. The merge itself was not weakened — a changes-requested branch is still
refused for a frozen path, a conflict or a red typecheck. The repair epic
*points at* the findings and never quotes them, because reviewer prose
containing `depends:` made a backlog unparseable once already. See
[invariant 26](invariants.md#26-a-reviewers-findings-must-outlive-the-wave-that-produced-them).

### A partly merged wave advances

The wave-completion rule was "everything merged". One conflicted member out of
six therefore held its whole batch open and the next wave replanned all of it —
which is how a campaign reported `0/76` epics done with 3,465 lines of its own
work already on the trunk. A wave now advances when something merged **and**
every member is accounted for, merged or rejected-and-carried-forward as a
repair epic. Two cases deliberately still do not advance: nothing merged at
all, and a member accounted for by neither list, whose scope nothing carries.

### Repair epics get a budget and a premise check

`repair_budget` is now a campaign setting rather than a hardcoded
`2 * wave_size`, because a long unattended run legitimately accumulates more
repairs than a short one, and the default is unchanged for any file that does
not set it.

The deeper problem is that a repair epic is phrased as a *failure*, and no
survey can evaluate a failure. After the merge bug was fixed and the stranded
branches were merged by hand, **twelve repair epics in one backlog still
described merges that had failed for a cause that no longer existed** — each
one a brief to repair a merge that would now simply work, and each one blocking
its original epic behind it.

`setpoint/campaign/premise.py` withdraws a repair epic naming a delivered
branch when `base` already contains that branch: one `git branch --merged`
call per wave, no model involved. It only ever removes scope, so its boundary
is drawn at what git can prove — review findings, frozen-path rejections, a
branch that no longer exists, and a reason naming no branch are all
deliberately kept. See
[invariant 27](invariants.md#27-a-repair-brief-is-a-claim-about-the-past-re-check-it-against-the-trunk).

### The classifier and the supervisor: unproven

Before this, the campaign had exactly one response to any failure: file a
repair epic against the *product* repo and replan. That response is wrong for a
whole class of failure, and the merge bug is the proof — six members rejected
with a byte-identical git refusal, one bug in the merge step, filed as six
product repair epics, a wave spent repairing code that was never broken, and a
stop on `no progress`.

`setpoint fleet supervise <campaign.yaml>` closes that loop:

```
run the campaign
  └─ campaign stops
       ├─ backlog empty          -> done, exit 0
       ├─ product-class failure  -> relaunch (repair epics already queued)
       └─ engine-class failure   -> capture an evidence bundle
                                    run a fleet against the setpoint repo
                                    verify, then relaunch the campaign
```

**The classifier rule, stated exactly.** A cluster of rejections is
**engine**-class when its verbatim reasons name *no file that exists in the
campaign's own repo*, **and** it is shared by at least 3 members of one wave or
its signature has now been seen in 2 distinct waves. Otherwise it is
**product**-class. The first condition is the conservative half and is
evaluated first, because pointing a fleet at the wrong repository is expensive
and confusing and modifies the tool over a mistake in the work. Relative paths
are deliberately *not* normalized away: six members conflicting on six
different files is six product problems, and collapsing those would manufacture
the exact verdict the module exists to avoid.

The guardrails matter more than the mechanism. The campaign runs as a
subprocess, because setpoint is installed editable and a fix adopted in-process
would change nothing for the relaunch. The repair fleet is blocked while a
campaign holds the repo's lock, and vice versa. The fix must pass setpoint's
own full suite **and not shrink it** — a repair that goes green by deleting
tests is refused. Delivery is a local `setpoint-repair/…` branch; nothing is
pushed, PR'd or merged, and adoption is announced with the command to undo it.
Self-repair is capped at two cycles, and the same signature returning after a
repair escalates rather than repairing again.

**None of it has ever seen a live failure.** 36 tests, every seam injected — no
test runs a real campaign, a real fleet, a real git command or a real suite,
because a supervisor whose own tests could start a fleet would be the least
safe thing in the repository. It *would* have classified the merge bug
correctly: six members, one byte-identical reason, naming no product file. But
the member threshold is 3 **because that failure had six**, which makes it a
fit to the incident rather than a test of the rule. Treat this section as a
design, not as evidence.

### What worked, and what it cost a human

Stated because a chapter that only lists defects misrepresents the run.

Cross-engine review found a **cross-tenant SQL injection** in the shared query
builder and did not stop at inspection: it seeded a row in each of two
tenants, ran the query as one tenant with a hostile predicate bound to the
other, and got both rows back. The branch's own test file carried a security
comment asserting that channel was safe by construction. The gate was green.
A different engine reading adversarially found a working exploit in one pass.

Reviewers mutation-tested rather than trusting green — deleting the identifier
guard that is the kernel's only defence against a caller-supplied table name
reaching the SQL string left the suite fully passing, which is a gate proving
nothing about the thing the layer exists to do.

A member **overrode its own task brief** because the code that had actually
landed contradicted it, opened a contract negotiation in the room before
writing a line, named the nine files it would author instead, offered the
counterparty a veto, and was right — the alternative was the barrel collision
that had already cost an earlier wave its entire set of branches.

And the campaign filed and then fixed its own reviewers' findings: the
cross-tenant escape, a false-success CAS, unscoped child foreign keys and a
weak password KDF all became repair epics, were planned into a later wave,
built by different members, and proved by a third. That whole loop closed with
no human in it.

The human was the merge step. Nine launches, roughly **one hypothesis-fix-
relaunch cycle per 45 minutes, with the hypothesis wrong more often than
right**, and a final `git log` full of commits landing by hand what the tool
had been unable to land all day. The classifier and the supervisor exist to
remove that person from that loop. They have not been tested doing it.

## What fourteen hours unattended changed

Everything above this line was true when the nine-run product build ended, with
a person restarting the campaign every 45 minutes. Then it ran **14 hours 40
minutes with nobody watching** — ten waves, twelve members each, two engines,
206 commits on a trunk that stayed green.

Read the epics-closed column of those ten waves:

```
12, 12, 0, 0, 12, 0, 0, 12, 0, 0
```

Every wave in that sequence merged real work. Every zero-close wave looks
locally reasonable — members merged, the trunk stayed green, one member came
back with a status that reads like a near-miss. The pattern only exists in the
column, and nothing printed the column until a convergence report was added for
an unrelated reason. The forensic account is
`retros/2026-08-19-fourteen-hours-unattended.md`.

### The zero-close waves were not about capping

The first diagnosis blamed capped members, and it was wrong. Capping is the
loud signal: every capped member prints a line, and the zero-close waves are
full of them. It does not correlate at all — one wave closed twelve epics with
a capped merge in it and another closed twelve with two, while a wave that
capped seven of the eight members it merged closed nothing.

Across nine waves the correlation was exact and it was this: **at least one
member came back with a status the merge step never sees.** The rule at fault
was one line — a wave marks its epics done only when every member is
`accounted` for, merged or rejected — so one member reaching neither list held
eleven finished epics open, four times in nine waves. Those epics were then
replanned from scratch, which is how five other epics ended up stranded with
their work already on the trunk.

A member the merge step never saw now gets a repair epic at the front of the
backlog: the same mechanism a rejected member's scope has always used, naming
the member and the status that produced it, claiming no branch it cannot prove
(`c67334d`). A member the merge step **was** given and returned in neither list
still holds the wave open — that is a merge step losing a branch and it must
stay loud.

**The transferable half.** The loud signal was innocent and the quiet one was
the cause. A status that reads like a near-success (`gate-passed`) printed one
line in a generic bucket, while the harmless condition printed a line per
member. Diagnostic prominence had nothing to do with diagnostic value.

### One word, two kinds of member

A live `status.md` listed one member under `merged:` as `(capped: …)` and
another four lines below under *verified but not merged* as
`(completed-capped …)`. That was reported as a contradiction in the code. **It
was not one.** `campaign_mergeable()` subtracts the *fleet status*
`completed-capped`; room mode remaps that status before the campaign ever sees
it, so cappedness is read from the *delivery record's* flag and a member
carrying it merges like any other. Both facts were right and both were already
documented in the function's own docstring.

The reporting was what misled. The word now names the status alone, and a merge
of work with a red repository-wide gate reports what the delivery record
observed (`1614274`). Filed here because a doctrine repository that records only
real bugs teaches an incomplete lesson: **a reported contradiction is a claim
about the code, and it needs the same evidence as any other.**

### Validate with the gate you judge by

The merge guard validated each branch with `typecheck` while every member was
judged on `checks`. On the product repository `typecheck` is `tsc --noEmit`
twice over and `checks` is `tsc --noEmit && vitest run` — 4,295 tests. **A
branch that compiles and breaks tests therefore landed on the trunk.**

The wave then ran `checks` on the merged trunk, found it red, and filed one
`repair-integration` epic — which had to compete for a slot among twelve while
every member of every later wave was cut from that red trunk. A member cut from
a red trunk cannot pass the repository-wide gate whatever it builds; that is
precisely what `completed-capped` names. So those waves could only cap and
merge, adding more work to a trunk nobody had satisfied. The repair appears in
four waves' batches and merged in one of them. **Six waves ran on a red trunk.**

Two fixes, in different places.

**`c6dc43a` stops it starting.** Running `checks` per branch would buy the
whole suite twelve times a wave, which is why the cheap proxy was there. So
validate the **batch** instead: merge what the per-branch guards accept, run
`checks` once, and pay more only when it goes red. A green wave costs one run
of a command the campaign already ran afterwards. A red wave resets to the
commit it started from, **measures `checks` there first** — a red the wave
inherited evicts nobody — and replays one branch at a time, evicting each
branch that turns `checks` red. One pass rather than a bisection, deliberately:
bisection assumes a single offender, and two members breaking one gate is the
case this exists for.

**`d9e7d33` stops it persisting.** While a red-trunk repair epic is open **and**
`checks` is red on the trunk at that moment, the wave narrows to the repairs
that fix it. The red is measured at the moment of the decision, never
remembered, so a repair left open over a trunk that has since gone green
narrows nothing.

**The doctrine, which is the most portable thing on this page:**

- **Validate with the gate you judge by.** A cheaper proxy on the merge path is
  a hole exactly the size of the difference between the two commands, and every
  layer downstream inherits it.
- **Batching is what makes the stronger gate affordable.** The proxy was chosen
  for per-item cost. Stop paying per item — validate the batch, pay per item
  only on the rare failure — and the real gate becomes cheaper than the proxy
  it replaces.

### The file every member appends to

One wave rejected **five finished members** with one reason each: a merge
conflict in a 359-line migration registry. Every member that adds a migration
appends a row to it. No task declared it, and the plan-time claim check
compares only what tasks *declare* — a file nobody claims is invisible to a
check about claims.

`setpoint/campaign/contested.py` measures rather than guesses: from the
campaign's own delivery branches, find the paths two or more members modify,
and hand them to the planner. Each unclaimed contested path is **assigned** to
exactly one task — the one already declaring most paths in that directory —
which puts it in that member's `FILES YOU OWN` block and in every other
member's new `FILES YOU MUST NOT EDIT` block. That second sentence is the one
that reaches the agent holding the editor. Frozen paths are excluded, because
naming one as a file to own would be advice to break a different rule
(`9811556`). The merge guard is untouched; the aim is a wave that never writes
the conflict.

**The option that was rejected, and why it is recorded.** The proposal was
*rebase and retry*: rebase a rejected branch onto the current trunk and merge
again, on the reasoning that members branch from one base at wave start and are
never rebased, which is why they collide on exactly the append-only files a
rebase would usually settle. It was measured in a scratch repository — a base
with a registry, two branches each appending one row, the first merged:

```
=== plain merge of b into main ===
CONFLICT (content): Merge conflict in README.md
=== rebase b onto main ===
CONFLICT (content): Merge conflict in README.md
error: could not apply a4f7888... b
```

`git rebase` replays through the same three-way merge as `git merge`, on the
same hunk, and conflicts identically. **It would have rescued none of the five
members it was proposed for.** Against no measured benefit it rewrites
`loop/<member>` — the branch every conflict repair epic tells an operator the
work is safe on, and which the campaign promises never to touch. Declined.

Two more were declined the same way: speculative execution (members already run
in parallel; the merge is a short serial tail, not the bottleneck) and
topological merge order (`merge_wave` merges `sorted(members)` and ignores
`depends_on`; no instance of the resulting failure was visible in the nine
waves, so it is named as the next thing to look at rather than changed under a
live campaign).

**A doctrine repository that only lists what worked teaches less than one that
records what was tried and refused, with the measurement.**

### The reviewer is answered inside the member's own loop

Cross-engine review used to run *after* `run_loop` returned — which is after
the member's worktree had been removed. There was nothing left to iterate in,
so the only answer to a CHANGES verdict was to merge the branch and file a
repair epic. Fixing one finding therefore cost a whole wave: a replan, a fresh
worktree, and a fresh engine with no memory of the code. Over seven waves that
produced **18 epics completed, 16 added, open work 80 → 78**.

The review now runs inside `run_loop`, after `deliver()` has committed
`loop/<member>` and before the `finally` removes the worktree (`6aac85f`). That
window is the only place where all three things a fix round needs are alive at
once: the delivered branch a reviewer can diff, the worktree holding the work,
and the `Cycle` whose memory spine, iteration numbering and budget carry
straight on. A second `run_loop` call could not have done it — `Worktree.create`
resets the member branch to the base, which would have handed the member an
empty tree and asked it to start over.

Bounded at **two rounds**. The second exists because the first round's fix is
itself unreviewed work, and an incomplete fix is exactly what a reviewer
catches. After the budget the outcome is **exactly what it was**: the branch
merges with its findings, the campaign files the repair epic, `status.md`
reports both. This refines the merge-anyway policy of
[invariant 26](invariants.md#26-a-reviewers-findings-must-outlive-the-wave-that-produced-them);
it does not reverse it.

The re-review goes to the **same** reviewer, and the strongest reason is not
context — the reviewer is a stateless one-shot either way. It is that a fresh
reviewer re-derives its findings from the whole diff, which is a moving bar: a
member could satisfy round 1 perfectly and still get CHANGES for a new reason,
which is a member that can never converge, which is the failure the mechanism
exists to end.

**Measured over the ten unattended waves.** The first wave merged seven
members, six of which had drawn a CHANGES verdict; all six converged in their
own loops and the wave filed **no** findings repairs at all. Across the ten
waves the run record counts **47 members converging** against **6 merging with
unresolved findings**, and wave-level accounting of **48 epics closed, 16
added, open work 72 → 40**. The baseline it replaced was 8 of 9 merges carrying
unresolved findings and eight repair epics opened.

`status.md` names each member that converged and how many rounds it took, for a
specific reason: a converged member is reported `review-approved` and files no
repair epic, so without that line **the mechanism working looks identical to
the mechanism never firing.**

### A backlog that turns over without draining

Every stop rule asked whether a wave merged, and through the seven-wave
sequence above all of them said yes. The failure mode the campaign was actually
in was the one it could not detect.

`setpoint/campaign/convergence.py` counts net remaining work as a second
signal, with **every open epic counted and repairs at full weight**. That is
the decision the signal rests on. A repair epic is not new scope — it is the
previous epic not being finished — and the wave that files `repair-alpha` marks
`alpha` done in the same breath. Netting repairs out would score a campaign
that repairs everything it builds identically to one that finishes everything
it builds, and would have read 80 → 78 as a clean 18-epic drain.

It fires when the last three waves closed at least three epics and open work
fell by less than half of what they closed. Three waves, because one bad wave
is not a churning campaign, and three waves is about two and a half hours of
run time — early enough to save most of a night. Half, because the only thing
that adds an epic to a campaign backlog is a repair.

**It warns and does not stop** (`70e1924`). It counts epics, not the work
inside them, and putting an unvalidated heuristic in charge of terminating an
unattended run is how a false stop costs a whole night; the run is already
bounded three other ways. `churn_stop: true` makes it terminal for an operator
who has watched it fire correctly on their own backlog. `status.md` gains a
convergence section rewritten every wave, computed by the same function the
loop uses, so the file and the decision can never disagree.

### A member has a life, not just an iteration count

`stop.max_iters` bounds a member that **crashes**. Nothing bounded one that
**hangs**. `decompose` wrote no `budget:` block at all, so
`Budget(wall_clock_secs=None)`, so the executor fell back to its own
1800-second per-turn timeout: eight iterations at that ceiling is **5.3 hours**,
and every in-loop review round re-entered the loop with a fresh iteration cap,
which multiplied it again. A wave's wall clock is its slowest member.

The mechanism already existed and was simply never given a number. Planned
members now carry `stop.wall_clock_secs`, defaulting to 5400 (`1e06da8`). The
bound spans the member's **entire life across all review rounds**, because
`Budget._start` is set at construction and never reset and `address_findings`
re-enters the same `Cycle` holding the same `Budget` — asserted by a test that
drives a real executor against a real `sleep 600` subprocess with a 6-second
bound and two rounds, not assumed.

A member the clock stops ends **`out_of_time`**, split off from
`budget_exhausted`. They were one status and they are not one event: a spend cap
is a cost decision an operator made; a wall clock running out is, in every case
observed, an engine subprocess that hung. Its epic stays open and no branch of
its is removed.

**Iteration counts never bounded a hang.** They bound repetition. The comment
claiming "two rounds cost at most two extra member iterations" was false —
`Cycle.run` restarts its iteration range on every re-entry — and the docstring
was corrected rather than the code, because the time bound is now the thing
that really holds a member.

### Four ways the campaign stopped over-claiming completion

- **A finished backlog can be recognised as finished** (`0c1dc76`).
  `work_off_trunk` names every `loop/*` branch the trunk is missing, and the
  campaign read all of it as live work of the batch in front of it. Nothing
  merges or deletes an abandoned run's delivery branches, so that answer is
  never empty — **one branch from a run three days earlier held every epic
  open**, and a campaign that had finished its backlog reported `no progress`
  instead. The question narrowed from "is anything unmerged?" to "is any of
  *this batch's* work unmerged?", tied three ways from records the campaign
  already keeps: the backlog's own repair text, the wave bundle, and the member
  name. Each way can only *add* a branch to the set that holds an epic open, so
  a reading that fails keeps work rather than closing it.
- **An empty member no longer closes its epic** (`c03a516`). Git cannot tell a
  member that built nothing from one whose work was already built: both leave a
  delivery branch with no diff and both merge as a no-op. So the campaign stops
  asking git and asks the epic's own gate — the `verify_command` recorded at
  plan time, run against the trunk. Green means the epic's stated done-condition
  holds on `base`, which is trunk-based completion in the epic's own words. Red,
  missing, slow or erroring proves nothing and the epic stays open. The residue
  is stated rather than hidden: a `verify_command` that is trivially green will
  close an epic nobody built, and the fix for that is a real verify command, not
  more machinery.
- **An epic whose branch never merged closes only on strong evidence**
  (`93131a5`). After the contested-file rejections, the next wave rebuilt the
  same work under `repair-*` branches and merged it; nothing tied a repair
  branch to the epic it repaired, so five epics stayed open with about 17,000
  lines of their work already on the trunk. `setpoint/campaign/superseded.py`
  closes such an epic only when **all** of this holds: the branch exists and is
  unmerged, it adds at least one file, `base` holds **every** file it adds
  (asked of the commit, never of the working tree), an earlier wave recorded a
  `verify_command` for that member at plan time, and that command exits 0 on a
  clean checkout of `base` and leaves the tree clean. Paths and command are both
  required because neither is sufficient — the recorded command was a suite that
  passes on a trunk that never heard of the epic, and paths existing proves
  files are present rather than working. **A re-run costs a wave; a false
  completion costs the product.**
- **One lost member costs one epic**, not eleven (`c67334d`, above).

### Seven bugs from deliberate fault injection

Ahead of the long run the campaign loop was broken on purpose in a **real**
throwaway git repository — real `loop/*` branches, real member logs in the exact
directory the fleet writes them to, real merges, real preflights — and the real
`run_campaign` / `merge_wave` / `run_fleet` driven through it. Each fix carries
a regression test of the same kind. **A mock-only test would have passed against
every one of them**, which is how they reached production in the first place.

1. **The usage-cap detector read the logs of members that succeeded**
   (`193a3b8`). A wave whose member passed, was reviewed, approved and merged,
   and whose log ended *"added rate limit handling so a 429 retries"*, slept 900
   seconds and re-ran the whole wave with `fresh=True`, force-resetting branches
   that had already landed. Only the members a wave **lost** are scanned now.
2. **The rate-limit retry waited out, and erased, an operator's stop**
   (`193a3b8`). `run_fleet` clears the STOP sentinel on entry, so a stop pressed
   during a rate-limited wave was deleted by the retry. The documented kill
   switch did nothing, fifteen minutes after you pressed it, on exactly the wave
   you most wanted to stop. Compare
   [invariant 11](invariants.md#11-whoever-consumes-a-sentinel-clears-it): same
   sentinel, second failure, different layer.
3. **A `status.md` the disk would not take ended the campaign** (`271a98d`).
   The rule was already written down for `result.json` and never applied to the
   file written after every merge. A full disk killed a run whose merge was
   already on the trunk.
4. **A backlog left uncommitted by a crash made every relaunch fatal**
   (`eca1729`). Every relaunch ran a full survey, plan and fleet wave, then died
   at the merge refusing a dirty tree and blamed *"an edit made in the repo
   while the campaign was running"*. It was the campaign's own file, and the
   campaign is its only writer.
5. **The backlog was read before the preflight moved the checkout to `base`**
   (`eca1729`). A campaign launched from a feature branch planned *that
   branch's* backlog and committed it onto the trunk. Silent, and the wrong
   scope for the whole run.
6. **An `install` that rewrites a tracked file was never refused** (`866020f`).
   The preflight proves `checks` leaves tracked files alone; it never asked the
   same of `install`, which is the likelier of the two to make the mess, because
   every install verb rewrites its lockfile.
7. **A re-review that rendered no verdict re-read the previous round's
   `changes`** (`df8693e`). A reviewer that was capped or timed out came back as
   a *fresh* request for changes, and the member spent every remaining round
   re-fixing findings it had already addressed. At 3am a capped reviewer engine
   is the normal state.

### Infrastructure that stopped costing waves

- **Monotonic wave numbering** (`49e53b4`). The number came from a per-process
  counter, so it restarted at 1 on relaunch and nine runs of one campaign wrote
  into four fleet directories. A status tool then reported members from a run
  that had ended ten hours earlier as live, and the usage-cap detector could
  read a member log from the day before.
- **Serialized worktree creation** (`369e735`). Twelve `git worktree add`
  commands against one git directory in the same second; one lost the race, and
  the whole account of it was one line, because `create()` ran git with
  `capture_output=True, check=True` and `CalledProcessError` carries no stderr.
  Git's explanation died in the pipe, and `git worktree add` exits 128 for at
  least four unrelated reasons. Git's output is kept now, a cross-process
  `flock` on the shared git directory is held around the add, and a bounded
  retry reads git's own words rather than the exit status, treating anything
  unrecognised as genuine.
- **A member that never started is reported, not dropped** (`1821c3b`). The
  race lost a member and the loss read as `error` — the same word a member gets
  after running for an hour and crashing. `did-not-start` is its own outcome
  now, with git's words, no pointer to a run log that does not exist, and an
  epic that stays open.
- **Post-merge dependency install** (`4cf9dc3`). Git ignores `node_modules`, so
  only a manifest reaches the trunk; the merge typecheck then ran against a tree
  that predated the dependency, answered TS2307, reverted a correct branch and
  filed a repair epic for it. That cost one epic two waves.
- **Revert repairs are planned before findings repairs** (`268076c`). A revert
  repair's work is *not* on the trunk and everything downstream waits on it; a
  findings repair's work is on the trunk, just suspect, and blocks nothing. Run
  first-in-first-out, the one epic missing from the trunk waited an extra wave
  behind six that were merely polish.

### And one engine that had never run

`kimi` was carried as a supported engine, with a green test, **having never
once executed** (`aa88623`). `_kimi_argv` passed `--auto` alongside `-p`; the
CLI refuses that pair, so every invocation exited on an argument error before it
read the prompt. The test asserted `"--auto" in argv` and therefore stayed green
for as long as it existed: it proved setpoint built the string setpoint
intended, which is a different claim from the CLI accepting it. See
[invariant 30](invariants.md#30-an-absence-is-only-evidence-if-the-method-could-have-produced-a-presence).

## Known holes

Stated plainly because an honest defect list is more useful than a feature
list. As of the pin in [`MANIFEST.json`](../MANIFEST.json):

- **The classifier and the supervisor are unproven against a live failure**,
  and their thresholds are fitted to the one incident that motivated them —
  still the single largest open question in this chapter. Fourteen hours
  unattended did not exercise them: the campaign stopped for no reason the
  classifier is built to tell apart.
- **`frozen_paths` never reaches the planner.** It reaches `merge_wave` and the
  campaign's start line, so the planner keeps proposing epics whose entire
  content is editing a frozen control file and the merge rejects them after a
  full member run has been paid for. Twice in the first campaign and again in
  the unattended run, on the same file. Verified still open at the pin:
  `decompose()` takes `contested` and does not take `frozen_paths`. Contested
  paths are now measured and assigned, which is the same *shape* of fix applied
  to a different problem — the argument for closing this one is now stronger,
  not weaker.
- **A backlog epic's text goes stale against the trunk within one wave.** The
  survey is re-run every wave; the epic *text* is written once. A member found
  its own brief contradicted by code a previous wave had landed, and had to
  negotiate its way out in the room. Premise validation and the superseded
  sweep both cover the repair-epic case only.
- **`merge_wave` merges `sorted(members)` and ignores `depends_on`.** A
  dependent merged before its producer can fail the per-branch typecheck and be
  rejected for work that is not broken. No instance was visible across the nine
  analysed waves, the ordering data lives in the wave bundle rather than in
  `merge_wave`'s arguments, and the batch gate's replay assumes merge order
  equals `sorted` — so it is named as the next thing to look at rather than
  changed under a live campaign.
- **A trivially green `verify_command` closes an epic nobody built.** It is the
  one place the empty-member check fails toward *closed*. The instrument is the
  gate the plan chose, and the fix is a real verify command rather than more
  machinery here.
- **A recycled pid makes the campaign lock un-reclaimable.** `process_alive`
  asks whether a process with this pid exists, not whether the process that
  wrote this lock still exists. The window is small and the refusal names the
  file to delete, so it is residual rather than likely; the real fix is
  `fcntl.flock`, which is a rewrite of the lock's internals.
- **The rate-limit retry re-runs the whole wave, not the capped members.** A
  genuine cap on one member of eight re-runs all eight with `fresh=True`,
  discarding seven successful members' run state. Re-running only the lost
  members needs a partial fleet run, which is a feature.
- **An all-engine cap ends a night in about an hour.** Members fail, the
  campaign sleeps 15 minutes, retries once, merges nothing, and two such waves
  stop it. That is the documented stop rule behaving correctly, and the
  alternative — sleeping indefinitely — is worse. Worth knowing before
  launching at 11pm.
- `_commit_backlog`'s `git add`/`git commit` invocations pass the backlog's
  relative path unquoted rather than `:(literal)`-wrapped, so a backlog file
  whose path happens to start with a git pathspec magic character could be
  interpreted as pathspec syntax instead of a literal path.
- `_commit_backlog`'s "onto `base`" guarantee is unenforced on the
  `NothingLeftToBuild` path — self-healing (the next successful commit lands
  correctly) but capable of leaving a stray uncommitted backlog change
  between wave attempts.

Two entries that were on this list are now closed. `status.md` reading one wave
stale after a merge-time fault is superseded by `271a98d`, which makes the
status write best-effort so a reporting file can never end a run — the
remaining exposure is a *missing* line, not a stale one. And the campaign could
not previously conclude `backlog empty` at all once any branch had permanently
failed to merge; `0c1dc76` closed that.

Read [05-review-layer.md](05-review-layer.md) for how the earlier rounds of
these were found, and
`setpoint/.superpowers/sdd/2026-08-17-fleet-campaign/` for the primary
record — six scenario-by-scenario smoke reports and the fix reports beside
them.
