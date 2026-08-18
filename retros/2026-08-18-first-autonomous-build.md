# Retro: the first autonomous product build

> The target repository is a private parity build and is left unnamed
> throughout. It appears below as `<product>`, and its campaign as
> `<campaign>`. Every setpoint path, commit and file name is exact.

The fleet campaign driver was specified, built, reviewed, hardened over six
live smoke runs, merged to `main` at 16:02, and pointed at a real greenfield
product forty minutes later. It ran **nine times** between 2026-08-17 16:16
and 2026-08-18 10:13 against `<product>`, a parity clone of a commercial
dumpster-rental SaaS scaffolded at 15:54 the same afternoon.

This is the first time the system has been asked to build a *product* rather
than a feature, and it is the first retro where the engine and the work it
produced have to be judged separately. They failed in opposite directions:
the product code was mostly good and the reviews of it were excellent, while
the machinery that was supposed to collect that work reported a merge
conflict that never existed, for a full day, on every branch.

**Everything the campaign ever called a "merge conflict" was this repository's
own `commit-msg` hook refusing a lowercase subject line.** That is item 1, and
it cost more than every other finding here combined.

Sources: `.superpowers/sdd/2026-08-17-fleet-campaign/` (the SDD ledger, the
smoke-test report with six live runs appended, and the fix reports beside it),
`~/.setpoint/campaigns/<campaign>/status.md` and its eight archived
siblings, `~/.setpoint/fleets/<campaign>-wave-*/report.md`, the product
repo's `docs/research/DECISIONS.md`,
and `git log` in both repositories.

---

## 1. The one that cost the day

**Every "merge conflict" across five runs was a prose linter.** **FIXED**
(`Bypass the message hook on a campaign merge`, 2f21607).

`git merge` runs the `commit-msg` hook on the merge commit it is about to
write. This machine lints commit prose globally through `core.hooksPath`. The
campaign's generated message is `campaign: merge <member>`, which fails
`CommitSubject.Capitalized` every single time. Git printed `Not committing
merge`, exited non-zero, and left a **fully merged index with zero unmerged
paths**.

The merge always succeeded. Only the commit was refused.

Six mysteries, one cause:

| Observation | What it actually was |
|---|---|
| Six for six, never once a real content conflict | The message is identical on every branch, so the hook's verdict is identical on every branch |
| Retried three times from a clean checkout, refused every time | The retry replays the same message. It was never going to clear |
| No unmerged paths, so no file could be named | There was no content collision to name |
| Every manual merge succeeded | A human merge uses git's default subject `Merge branch 'loop/…'`, and the hook exempts any subject starting with `Merge ` |
| Every manual merge was in a `/tmp` detached worktree | The hook *also* exempts repos whose toplevel is under `/tmp`, `/private/tmp` or `/var/folders`. The strongest-looking clue was this exemption, not the worktree |
| The tree was "dirty" at the moment of refusal — 133 modified files | The staged merge result. The diagnostic was reading the merge git had just declined to commit |

**Four hypotheses were formed and falsified by experiment before the real
cause surfaced**: a staged backlog commit, a lost race for the index, the
per-branch typecheck dirtying the tree, and — the last and most expensive —
that merging in the live working tree rather than a dedicated worktree was
the problem. That last one was tested directly: `git worktree add --detach
~/.cache/repro-merge main`, merge, and it fails there exactly as it fails in
the main tree. Moving merges into a worktree would have bought nothing and
added a base-branch-move problem in exchange.

**Two "it merges fine by hand" experiments were false negatives for two
different reasons, and both reasons were exemptions in the hook.** A
successful experiment is not evidence until you have checked what the thing
under test exempts.

**It surfaced only after a change was made to record git's own words.**
`_git_said` captures stderr-then-stdout at the moment of the failed attempt,
before `--abort` or `_reestablish` touch anything; `_tree_state` captures
`git status --porcelain` at the same instant. The very next rejection carried
`Not committing merge` in its text, which is a hook verdict and not a merge
failure, and the day was over in an hour. Before that change the campaign had
been reporting its *inference* about the failure — "git refused the merge and
left no unmerged paths behind" — which was true, accurate, well-worded, and
useless.

The fix is one flag: `git merge --no-verify --no-ff -m …`. The same flag and
the same reasoning were already applied to `runner._commit_backlog` and to
`deliver()`. The commit that shipped the message-hook fix shipped it
everywhere except the merge.

The reproduction now lives in `tests/test_campaign_merge.py` as a real repo
with a repo-local `core.hooksPath` lint hook and delivered branches in real
linked worktrees. A companion test asserts the *unbypassed* merge still
fails, so the fix cannot be silently dropped.

## 2. The compounding failure: a false-success layer on top of a silent one

**The survey marked epics done because the work existed — on the branches
that had just failed to merge.** **FIXED** (`Judge an epic done against the
trunk`, 4e50770).

While item 1 was refusing every merge, the next wave's survey read the repo,
found the work sitting on `loop/*`, and reported it as built.
`NothingLeftToBuild` fired. Four of the nine status files carry `note:
nothing left to build` on waves that merged nothing. At the peak the campaign
reported **18 of 93 epics complete while `web/src` held two placeholder
files**.

This is the most dangerous shape in the system: an accounting layer that can
report success sitting on top of a silent failure. Neither half is visible
from the other's output, and the accounting half is the one a sleeping
operator reads.

Three changes enforce trunk-grounded completion:

- `survey()` takes `base` and the prompt now says only what is on that branch
  counts — code on another branch, in another worktree, in a stash or in an
  open PR has not landed and belongs under "Partially built", with the branch
  named.
- `campaign.merge.work_off_trunk(repo, base)` asks git for `loop/*` branches
  `base` does not contain. Git is asked, and does not have to be believed.
- `NothingLeftToBuild` is gated on that answer. Work off the trunk means the
  epics stay open, the wave records no progress, and two such waves stop the
  campaign.

The note names the branches, never a member: those branches already carry
repair epics from the wave whose merge failed, and naming their members again
would report one failure twice.

## 3. The defect arithmetic

Every number below is from the ledger and the smoke reports, not from memory.

**Before any code was written.** A pre-flight read of the plan against the
code it referenced found **3 defects in the plan's own text** — a dead
`if False else` branch from an abandoned mechanism, an argv-matching order
trap in a test harness, and a test seam that would have made the suite write
into the operator's home directory. All three were transcription errors.

**Six per-task reviews.**

| Task | Verdict | Important | Minor | Fix rounds |
|---|---|---|---|---|
| 1 | spec ✅, quality Approved | 2 | 3 | 1 |
| 2 | spec ✅, Needs fixes | 3 | 2 | 1 |
| 3 | spec ✅, Needs fixes | 4 (+1 ⚠️) | 3 | 2 |
| 4 | spec ✅, Needs fixes | 3 | 3 | 2 |
| 5 | spec ✅, Needs fixes | 3 | 2 | 1 |
| 6 | spec ✅, quality **Approved** | 2 | 2 | 1 |

**17 Important findings, and the reviewer labelled all 17 plan-mandated** —
written into the plan, transcribed faithfully, and passed by the
implementer's own self-review. Two of the six tasks were "Approved" and still
carried Importants; the verdict only means the implementer did not deviate.

**Whole-branch review** (most capable model, 18 commits / ~146KB, briefed for
cross-task integration): **DO NOT SHIP — 2 Critical, 7 Important, ~10 Minor**,
every finding reproduced against real throwaway git repos. Both Criticals were
the same shape: a ruling in one module violating an assumption in another,
invisible to any single-task review. Two further fix waves followed — a
three-item sentinel fix and a one-line fix the re-review found in the fix.

**Six live smoke runs against the real binary**, stub engines, throwaway repo:

| Run | Verdict | New Critical | New Important | New Minor |
|---|---|---|---|---|
| 1 | NOT SAFE | 3 | 4 | 6 observability |
| 2 | still NOT SAFE | 2 (one of them run 1's C1 surviving its own fix; the other introduced by the C3 fix) | 3 | 3 |
| 3 | NOT SAFE, first round that is close | 0 | 3 | 2 |
| 4 | one guard away | 0 | 2 | 4 |
| 5 | **yes, I would run it** | 0 | 1 | 1 |
| 6 | sign-off confirmed | 0 | 0 | 1 (pre-existing, `fleet.py`, outside campaign code) |

Two source discrepancies worth flagging rather than smoothing: run 2's verdict
line says "four new Importants" while its own findings list itemizes three
(N3–N5), and run 2's N2 is not a new defect at all but run 1's C1 restated
after its fix proved to be dead code on the real path. The table above counts
the itemized findings.

Run 1's three Criticals were **invisible to 506 passing tests and to both
whole-branch review rounds**. The suite went 380 → 506 → 536 → 558 → 584 →
… → 747 across the arc and never found a Critical. Only running the real
binary against a real repository did.

**Then the real campaign found more still** — items 1, 2, 4, 5, 6 and 9 below
are all post-sign-off, from nine runs against a repo the smoke harness could
not simulate: one with a global prose hook, a real product spec, and models
inventing their own epic names.

## 4. The rest

4. **`changes-requested` discarded whole branches.** **FIXED** (`Merge a
   member the reviewer asked changes on`, 7cb3772). Four consecutive runs
   merged nothing because every member passed its gate, delivered
   `loop/<member>`, and was then reported `changes-requested` by its
   cross-engine reviewer. That status is not in `FLEET_OK`, so the branch
   never reached the merge step; the findings evaporated with the wave and
   the next wave replanned the same work from scratch. The reviews were
   right — an unkeyed FNV cursor checksum a client could forge, a money
   allocator that could lose a total — and the campaign's only response to
   being right was to throw the branch away. `campaign_mergeable()` now
   admits it at the campaign layer only (`fleet.py` and `FLEET_OK` untouched,
   so `fleet run` outside a campaign still needs a resolved review), and each
   merged-with-findings member gets a repair epic pointing at where to read
   the findings — never quoting them, because reviewer prose containing
   `depends:` made the backlog unparseable once already.

5. **Two tasks planned onto one file is a guaranteed lost branch.** **FIXED**
   (`Give every planned task the files it owns`, 93b6c2f). After four real
   runs, a wave rejected all six of its members at once: parallel agents in separate
   worktrees, each handed `packages/shared/src/index.ts` and a vitest config,
   because nothing at plan time stopped two tasks claiming one file. The
   planner now declares `files` per task and `_validate` rejects a plan that
   claims a path twice — normalized, casefolded (macOS), and catching
   containment as well as equality — with the barrel case given its correct
   answer: one task owns that file and writes all of its lines up front.

6. **A partly merged wave held its whole batch open.** **FIXED** (`Let a
   partly merged wave advance its epics`, 96e676a). One conflicted member out
   of six kept the wave from advancing, so the next wave replanned all of it.
   That is what produced `0/76 epics done` with 3,465 lines of the campaign's
   own work already on the trunk. A wave now advances when something merged
   and every member is accounted for — merged, or rejected and therefore
   already carried forward as a repair epic. Nothing-merged and
   member-accounted-for-by-neither deliberately still do not advance.

7. **The wave width was hardcoded and the campaign file could not reach it.**
   **FIXED** (`Let a campaign choose how wide a wave runs`, fbe1ba6).
   `decompose` asked for 2–6 tasks and wrote `concurrency: min(4,
   len(tasks))`, so raising `wave_size` gave the planner more scope rather
   than more agents; every campaign ran four to six concurrent members
   whatever the file said. `max_tasks` (12) and `concurrency` (8) are now
   campaign settings. Engine assignment is rebalanced after planning rather
   than trusted to the prompt — each engine is a separately rate-limited
   account, so a twelve-task wave landing nine members on `claude` stalls
   where six/six would not. Twelve sequential post-merge typechecks were
   measured against the product repo at ~1.5s warm, about 19 seconds per wave, so
   merging stays strictly sequential.

8. **`setpoint fleet stop` could not be waited out.** **FIXED** (`Add a stop
   the operator does not wait out`, c4a58db). `stop --now` writes the same
   sentinel with the text `stop-now`; a watchdog thread started only by the
   CLI for `run`, `campaign` and `supervise` polls it once a second and kills
   this process's *descendants* (`pgrep -P` walk, SIGTERM, 3s grace,
   SIGKILL). Descendants rather than the process group, because on a shell
   without job control the operator's own shell shares this process's group.
   Measured: parent and child dead within ~3.5s.

9. **The planner is never told what is frozen.** **NOT FIXED.**
   `cfg.frozen_paths` reaches `merge_wave` and the campaign's own start line,
   but never reaches `decompose`. So the planner invents epics whose entire
   content is editing a frozen control file, a member runs to completion on
   one, and the merge step rejects it after the fact:
   `rejected sync-backlog-with-shipped-reality: touched frozen path(s):
   docs/specs/backlog.md`, and later `rejected
   reconcile-campaign-policy-and-backlog: touched frozen path(s):
   campaign.yaml, docs/specs/backlog.md`. The guard is working exactly as
   designed; it is being asked to do its job because the plan could not know
   better. A full member run is an expensive way to learn a path is frozen.

10. **A backlog epic's text goes stale against the trunk within one wave.**
    **PARTIALLY FIXED** (`Withdraw an epic whose premise stopped being true`,
    f5725a1). In wave 3 of run 8, a
    member found that its own task brief ("add the export lines to the barrel
    alphabetically") was contradicted by code `land-foundations` had landed in
    wave 2, whose `package.json` comment reads *"a domain task adds its file
    and it is importable immediately, with ZERO edits to `src/index.ts`"*.
    Following the brief would have been a review reject by that file's own
    comment. The survey is re-run per wave, but the *epic text* is written
    once when the backlog is authored and never revisited.
    `setpoint/campaign/premise.py` (f5725a1) closes the half of this the
    repository can prove: a repair epic naming a delivered branch is withdrawn
    once `base` already contains that branch, which is what twelve stale
    repair epics in one backlog needed after the merge bug was fixed and the
    branches were landed by hand. It only ever removes scope, so review
    findings, frozen-path rejections, a branch that no longer exists and a
    reason naming no branch are all deliberately kept. **A non-repair epic
    whose text has gone stale is still not covered**, and the mitigation there
    is the member noticing — see the next section, where one did.

11. **The classifier and the supervisor are unproven.** **NEW, UNVALIDATED**
    (`Tell an engine failure from a product one`, 376b250; `Let a campaign
    repair the engine that runs it`, a6683cd). A cluster of rejections is
    engine-class when its verbatim reasons name no file that exists in the
    campaign's own repo, **and** it is shared by ≥3 members of one wave or has
    recurred across 2 waves. `setpoint fleet supervise` then captures an
    evidence bundle, points a fleet at *setpoint itself* on a local branch,
    requires setpoint's own suite to pass and not shrink, caps self-repair at
    two cycles, escalates on a repeated signature, and withdraws the repair
    epics the campaign misfiled before resuming. 36 new tests, every seam
    injected — no test runs a real campaign, fleet, git command or suite.
    None of it has ever seen a live failure. It would have classified item 1
    correctly (six members, one byte-identical reason, naming no product
    file) — but the threshold of 3 was chosen *because* that failure had six,
    so that is a fit to the incident, not a test of the rule.

## What actually worked

Stated as plainly as the failures, because a retro that only ever finds
Criticals teaches an operator to distrust the exercise.

**Cross-engine review found a cross-tenant SQL injection and proved it.** The
codex reviewer of `loop/land-foundations` found that `scoped()`'s public
`where(predicate: string, …binds)` channel emits `… AND (${predicate.sql})`,
so a predicate of `1 = 1) OR "org_id" = ? --` closes the group early and
comments out the closer, bypassing the tenant filter entirely. It did not
stop at inspection: it seeded one row in ORG_A and one in ORG_B, queried as
ORG_A with that predicate bound to ORG_B, and got **both** ids back. The
branch's own test file carried a security comment asserting the predicate
channel was safe by construction and that only identifier interpolation was a
hole. The gate was green. Its author, its tests and its comments all agreed
it was fine; a different engine reading it adversarially found a working
exploit in one pass.

**Reviewers mutation-tested rather than trusting green.** The
`repository-kernel` review deleted `if (!IDENTIFIER.test(value)) throw` at
`api/src/db/scope.ts:6` — the kernel's only defence against a caller-supplied
table or column name reaching the SQL string — and watched the suite stay
18/18 green. Two other guards were mutation-survivable the same way. That is
a gate proving nothing about the three things the layer exists to do, found
by someone deliberately breaking the code rather than reading it.

**A member overrode its own task brief, negotiated it in the room, and was
right.** `claude-pricing-and-disposal-domain` opened a `[contract]` post
before writing a line: its brief and the peer task it depended on both said
to add export lines to the shared barrel, but the code that had actually
landed said in prose not to, the export map already published `./pricing/*`
and `./disposal/*`, and a sibling had already shipped that way with zero
barrel edits. It named the nine files it would author instead, offered the
counter-party a veto, and stated it would ship if unanswered by the time its
gate went green. It was right, and the alternative was the exact barrel
collision that cost run 4 its entire wave (item 5).

**Members corrected each other's briefs from the room.** `land-foundations`
posted one message fixing four members at once: the kernel's real export
names (`scoped`/`keysetPage`/`withAudit`, not the briefs'
`scopedQuery`/`page`/`auditedTx`), a closed audit vocabulary, the migration
block table with the double-claimed `0010` corrected, and the role set —
*"@claude-auth-and-tenancy this is the one your brief got wrong."* It also
accepted a defect a peer had caught in its own test fixture, and said which
of the two disputed spellings was the peer's and why.

**The campaign filed and then fixed its own reviewers' findings.** The
cross-tenant escape, the false-success CAS, the unscoped child foreign keys
and the weak KDF all became repair epics, were planned into a later wave,
built, and passed their gates —
`fix-tenant-scope-escape` shipped `api/test/db/scope-tenant-isolation.test.ts`
executing the exact exploit string against real D1 rows, and its reviewer then
hand-checked the containment argument formally *and* ran ten more hostile
predicates. The loop from "a reviewer found a security hole" to "a different
member fixed it and a third proved the fix" closed without a human in it.
They were then rejected at the merge by item 1 and landed by hand.

**The guards that were supposed to hold, held.** Frozen paths rejected every
branch that touched them (item 9 is a complaint about *when*, not whether).
No member pushed, opened a PR or touched a remote. Exit codes stayed
trustworthy. The campaign lock, the working-tree lock and the base-branch
move-and-restore all did their jobs across nine launches. Nothing was ever
lost: every rejected branch is still sitting on `loop/<member>`, which is why
the day's work could be landed by hand at all.

## The human, honestly

Nine launches over about eighteen hours. Most iterations were the same cycle:
notice a stopped campaign, read the logs, form a hypothesis, dispatch a fix,
relaunch — **roughly one cycle per 45 minutes, with the hypothesis wrong more
often than right**. Four consecutive hypotheses about item 1 were wrong. The
one that broke it was not a hypothesis about the cause at all; it was a
decision to stop guessing and record what the tool actually said.

The engine-versus-product classifier and the supervisor exist to remove that
human from that loop. They are written, tested through injected seams, and
have never run against a live failure. The next real campaign is their first
test, and the honest expectation is item 11's caveat: a rule tuned on one
incident is a fit to that incident until a second one confirms it.

The other thing worth saying: **the human was the merge step**. Nine runs
produced a repository of real, reviewed, gated work that no automated step
could collect, and the final `git log` — `Land fix-tenant-scope-escape from a
stranded branch`, `Land the design system the campaign could not merge` — is
a person doing by hand what the tool had been unable to do all day. The work
was there the whole time. The machine could not tell anyone.
