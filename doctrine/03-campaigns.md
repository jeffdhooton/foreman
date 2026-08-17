# 3. Campaigns

> ## ⚠️ UNRELEASED
>
> `setpoint fleet campaign` is **not shipped**. At the time of writing it lives
> on an unmerged branch. Six live smoke runs were needed to harden it — *NOT
> SAFE* four times running, the last of those *"NOT SAFE, but this is the
> first round that is close,"* before the fifth and sixth runs each answered
> "would I run this unattended for eight hours" with **yes**. The sign-off is
> real and it is also not the same thing as shipped: the branch has not
> merged, and one of its fixes — see
> [The review-branch fix](#the-review-branch-fix-landed-not-yet-validated)
> below — has never been checked against a real reviewer.
>
> It is documented anyway, and early, because the *record* of it being
> hardened is more useful than the feature, and because six rounds of a real
> tool failing in real ways is the most interesting thing in this repository
> to compare processes against.
>
> Written against the unmerged campaign branch of setpoint @ `a679e32`. Update
> this banner when the branch merges.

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
frozen_paths:
  - packages/shared/
  - db/migrations/
wave_size: 4
max_waves: 3
```

`checks` and `typecheck` are both required at load: `checks` is every member's
broad gate and the post-merge detector, `typecheck` guards each individual
merge. `repo` must already be a git repository — members work in worktrees and
the campaign merges their branches.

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

## The guarded merge

Per wave: plan from the ready epics (with the survey on), run the fleet, then
merge each `loop/<member>` branch **one at a time**:

```
for each fleet-OK member branch:
    no branch exists              -> reject; the epic stays open
    diff touches a frozen path    -> reject
    git merge --no-ff             -> conflict? reject
    typecheck                     -> red? revert to the captured SHA; reject
    otherwise                     -> keep
after the wave:
    checks on the merged trunk    -> red? one repair-integration epic
```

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

A capped member (see below) goes through this same step like any other
member's branch, and can be rejected here for a frozen path, a conflict, or a
typecheck failure exactly as a green member can.

## Capped members: verified work surviving a red trunk

A member whose *own* scoped gate passed while the repository's broad `checks`
stayed red is a **`completed-capped`** fleet success — a status that exists so
a fleet stops reporting verified work as a failure. Under a red trunk, that is
every member of every wave, which is the normal condition of a campaign whose
`checks` command has broken for reasons outside any one member's task.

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

Six reasons, one line, and a trustworthy exit code:

| Reason | Exit | Meaning |
|---|---|---|
| `backlog empty` | 0 | **the only success** |
| `backlog stalled: <epic> waiting on <deps>` | ≠0 | unmet, misspelled, or cyclic dependency |
| `wave cap reached (N)` | ≠0 | `max_waves` exhausted, epics still open |
| `no progress for 2 consecutive waves` | ≠0 | nothing new reached the trunk |
| `too many open repair epics (>N)` | ≠0 | repeated failure crowding out real work |
| `stopped by operator` | ≠0 | `setpoint fleet stop` |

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

## Unattended operations

- **Rate limits arrive as prose.** The engines run against subscriptions, so a
  cap appears in a member's log as English, not as an HTTP status. The campaign
  scans each member log's **tail** — one incidental `RATE_LIMIT_ERROR` printed
  earlier in a transcript otherwise poisons that member permanently — sleeps 15
  minutes, and reruns that one wave once. A cap that outlasts the wait shows up
  as a wave that merged nothing, and two of those stop the campaign.
- **`status.md` streams after every wave**, and a relaunch rolls the previous
  one aside rather than erasing it. Wave planning bundles under
  `~/.setpoint/campaigns/<name>/wave-N/` are archived the same way, so a
  crash and a resume leave two readable halves rather than one overwritten.
- **An empty `frozen_paths` is legal and disarms the only guard** standing
  between parallel agents and shared contract files, so the start line prints
  the effective list in as many words.

## The review-branch fix: landed, not yet validated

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

**This fix is unvalidated against a real reviewer.** Every review across all
six smoke runs was answered by a stub engine that posts a verdict without
reading a diff, so no run in this whole effort could tell a correct review
from a review of nothing — which is exactly why the fix was flagged rather
than made for the first five rounds. It landed on the branch anyway, on the
call that a one-line, well-tested change should not wait indefinitely for a
harness that cannot exercise the thing it changes. The evidence behind it
today is unit tests and the mechanics of `deliver()`, not an observed review,
and it is scheduled to be checked against a real reviewer on the first live
campaign run. If a reviewer on that run reports an empty or a wrong diff, this
is the first place to look.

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

## Known holes, as of `a679e32`

Stated plainly because an unreleased feature's honest defect list is more
useful than its feature list:

- **The review-branch fix above is unvalidated against a real reviewer** —
  the single largest open question on the branch.
- `_commit_backlog`'s `git add`/`git commit` invocations pass the backlog's
  relative path unquoted rather than `:(literal)`-wrapped, so a backlog file
  whose path happens to start with a git pathspec magic character could be
  interpreted as pathspec syntax instead of a literal path.
- `_commit_backlog`'s "onto `base`" guarantee is unenforced on the
  `NothingLeftToBuild` path — self-healing (the next successful commit lands
  correctly) but capable of leaving a stray uncommitted backlog change
  between wave attempts.
- `status.md` can read one wave stale after a merge-time environment fault,
  since the write that would have recorded it is the one the fault
  interrupted.

Read [05-review-layer.md](05-review-layer.md) for how the earlier rounds of
these were found, and
`setpoint/.superpowers/sdd/2026-08-17-fleet-campaign/` for the primary
record — six scenario-by-scenario smoke reports and the fix reports beside
them.
