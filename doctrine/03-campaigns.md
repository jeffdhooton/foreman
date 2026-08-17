# 3. Campaigns

> ## ⚠️ UNRELEASED
>
> `setpoint fleet campaign` is **not shipped**. At the time of writing it lives
> on an unmerged branch and its third live smoke run
> returned *"NOT SAFE, but this is the first round that is close."* Do not read
> this chapter as a description of released behavior.
>
> It is documented anyway, and early, because it is the most interesting part
> of the flow to compare processes against — and because the *record* of it
> being hardened is more useful than the feature. See
> [05-review-layer.md](05-review-layer.md) for what three review rounds and
> three smoke runs actually found.
>
> Written against the unmerged campaign branch of setpoint @ `2a04803`. Update this
> banner when the branch merges.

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

## The layer boundary that makes it legal

The campaign merges. The loop must never merge. Both are true because the
campaign is a **layer above `run_fleet()`**, acting after the fleet returns,
where the loop's delivery contract no longer applies. It never sets
`deliver.merge`; that field is still refused at two layers.

This is not a technicality. Keeping merge authority outside the thing that
writes the code is what makes the frozen-path guard and the typecheck guard
possible at all — they live in the merger, which is not the author. See
[invariant 1](invariants.md#1-the-loop-never-merges).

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
the campaign commits its own updates to it onto the base branch after every
wave, so the file doubles as campaign history and as the resumption point after
a crash. Everything else — the idea file, `plan.md`, `tasks.json`, member
specs, `fleet.yaml` — goes to `~/.setpoint/campaigns/<name>/wave-N/` and never
into the repository, because the campaign must leave the tree it merges into
clean. See [invariant 9](invariants.md#9-a-tool-must-not-dirty-the-tree-it-is-about-to-merge-into).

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
- `merge_wave` checks out the base itself and refuses outright on a dirty tree.
  Raising rather than rejecting every member is deliberate — a dirty tree is an
  environment fault, and rejecting would manufacture N spurious repair epics.

## Preflight

Before wave 1 plans anything, the campaign looks at the tree twice: once as it
finds it, and once after running `checks` in it. Any untracked, unignored file
is fatal, with the paths named and exit 2.

The reason is [invariant 9](invariants.md#9-a-tool-must-not-dirty-the-tree-it-is-about-to-merge-into):
delivery does `git add -A` in each worktree, so such files land on every member
branch, and `git merge` then refuses to overwrite the identically-named
untracked file on the trunk. It surfaces as `rejected <member>: merge conflict`
on every branch of every wave — the campaign merges nothing for its entire run.
Thirty seconds and an actionable message beats a survey, a plan, a parallel
agent run and twelve silent waves.

A `checks` command that merely *fails* is fine and does not block the start: a
red repository-wide gate is the normal state of an early campaign.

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
answer: indistinguishable from "your product is built".

`no progress` needed its own correction: a replanned epic whose work already
landed merges again as a no-op every wave, git exits 0, and counting that as
progress kept the rule from ever firing — the campaign livelocked to the wave
cap. Only a merge that puts a new commit on the trunk counts, and the reporting
marks the rest `(already on trunk)` so stdout cannot contradict the stop
reason.

## Unattended operations

- **Rate limits arrive as prose.** The engines run against subscriptions, so a
  cap appears in a member's log as English, not as an HTTP status. The campaign
  scans each member log's **tail** — one incidental `RATE_LIMIT_ERROR` printed
  earlier in a transcript otherwise poisons that member permanently — sleeps 15
  minutes, and reruns that one wave once. A cap that outlasts the wait shows up
  as a wave that merged nothing, and two of those stop the campaign.
- **Crash recovery.** Members run in linked worktrees; a `kill -9`, an OOM or a
  sleeping laptop skips their cleanup, leaving the worktree registered and
  holding the branch. Every later wave then dies at `git worktree add -B` with
  exit 128 — forever, and `git worktree prune` does not fix it. The campaign
  reclaims worktrees it can prove are its own, from records its own runs wrote,
  keyed on path. See
  [invariant 10](invariants.md#10-a-destructive-reclaim-keys-on-ownership-never-on-a-name)
  for the two destructive versions that preceded this one.
- **`status.md` streams after every wave**, and a relaunch rolls the previous
  one aside rather than erasing it.
- **An empty `frozen_paths` is legal and disarms the only guard** standing
  between parallel agents and shared contract files, so the start line says so
  in as many words.

## Known holes, as of `2a04803`

Stated plainly because an unreleased feature's honest defect list is more
useful than its feature list:

- The preflight does not see a `checks` command that dirties a **tracked**
  file.
- Worktree ownership is decided partly by branch name, which still allows a
  campaign to destroy a concurrent run's in-flight work when member names
  collide.
- Several deferred minors are ledgered and unfixed: `status.md` can be one wave
  stale after a merge environment fault; an untracked/merge collision is
  reachable and misreported as "merge conflict"; git pathspecs are not
  `:(literal)`-quoted.

Read [05-review-layer.md](05-review-layer.md) for how these were found, and
`setpoint/.superpowers/sdd/2026-08-17-fleet-campaign/` for the primary record.
