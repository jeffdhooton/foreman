# Build report — milestone 1

> **Superseded in part, twice.** This is the record of how the repository was
> first built and it is kept as written; the counts and the "unreleased"
> language below are as of 2026-08-17.
>
> **2026-08-18.** The campaign layer merged to setpoint's `main` and was run
> against a real product build, `doctrine/03-campaigns.md` gained a section on
> what that found, a third retro was synced in, and `doctrine/invariants.md`
> grew from 20 rules to 27 (21–27 all from the product run, all verified from
> primary sources).
>
> **2026-08-19.** The campaign ran 14 hours 40 minutes unattended. Chapter 03
> gained a second post-hoc section, several of its earlier claims were
> corrected in place rather than appended to, a fourth retro was synced in, and
> the invariants grew from 27 to 32 (28–31 verified from primary sources, 32
> operator-reported). Two judgement calls below were also reversed on purpose:
> the skills are no longer copied with their author's first name in them (see
> `skills/README.md` for why that is a correctness fix rather than only a
> redaction), and **the repository is being prepared for a public remote**, so
> "shared by invitation" no longer describes it. The publication rules now live
> in `AGENTS.md`.

Date: 2026-08-17
Built by: an agent, from `docs/superpowers/specs/2026-08-17-praxis-doctrine-repo-design.md`
Repository: `~/workspace/foreman`, local git only. **No remote was created and
nothing was pushed** — publishing is the owner's decision.

## What was built

The full M1 structure from the spec:

```
README.md          the flow in one page
AGENTS.md          reading order and rules for an agent
engines.md         setpoint @ 2a04803, scry @ 001ce1e, with what is where
doctrine/
  01-the-loop.md   spec, gates, scoped vs broad, stop conditions, delivery
  02-fleets.md     survey, approval gate, rooms, statuses, failure modes
  03-campaigns.md  waves, backlog-owns-scope, guarded merge — UNRELEASED
  04-memory.md     scry: code intelligence, rooms, memory graph
  05-review-layer.md   the argument, with the ledger's numbers
  invariants.md    20 rules, each with its incident
skills/            7 skills, allowlisted, copied verbatim (2 files withheld)
retros/            2 retros, copied verbatim
examples/          idea.md, backlog.md, campaign.yaml — authored, not extracted
scripts/sync.py    registry-driven; allowlist, secret scan, provenance, lint
MANIFEST.json      per-file source path and source commit
```

Everything under `skills/` and `retros/` was produced by running
`scripts/sync.py`, not by hand-copying, so the manifest describes what is
actually on disk.

## Invariants: 20 documented, 18 verified from source

| Verification | Count | Notes |
|---|---|---|
| Verified from a primary source | 18 | retro item, code comment, or SDD ledger line, cited inline |
| Operator-reported, marked as such | 2 | §19 file-based handoff, §20 verify referents |

**§19 and §20 could not be verified.** The caller supplied both incidents (five
sibling `general-purpose` subagents being mutually unaddressable; three
nonexistent vendor names consuming fan-out budget). Neither appears in
`setpoint/docs/retros/`, in the SDD ledger, in the smoke reports, in
`~/dotfiles/docs/`, or in the setpoint or scry source. A scry memory recall for
each returned nothing matching. They are included because they are load-bearing
for how fan-out is run, and each carries an explicit **operator-reported**
banner saying a reader cannot check it against this corpus. Nothing else in the
document is unsourced.

Where the caller's framing and the sources differed, the sources won:

- The caller described the review-layer evidence as "2 Critical and 17
  Important, **nearly all** plan-mandated". The ledger is stronger and more
  specific: the 17 Importants come from the six per-task reviews and the
  reviewer labeled **all 17** plan-mandated; the 2 Criticals come from a
  separate whole-branch review that also raised 7 further Importants. Chapter
  05 states it that way, with the split visible.
- "A green gate is not a correct result" turned out to be two distinct
  incidents in the sources — `passed` firing before review resolved, and nine
  members reporting failure over working code. They are split into invariants 5
  and 6 rather than merged.
- Invariant 7's incident is richer than "a fix keyed on `completed-capped` did
  nothing": the smoke reports show the first fix was dead code on the real
  path, the second keys on the missing branch instead, and the false rejection
  text had been written into the backlog as the *next wave's repair brief*.

## Withheld: two files, both caught by the scan

Both are inside allowlisted skills, both are recorded in `MANIFEST.json` under
`withheld`, and neither was copied:

1. **`loop/references/spec-reference.md`** — its two worked examples are real
   loop specs against a private client project, naming the project, its local
   repository path and its tracker ids (12 scan hits).
2. **`kickoff/references/how-i-prompt-fable.md`** — a verbatim archive of a
   third party's published article whose source-attribution line carries a
   `?key=` share token for that author's private document. The article is also
   someone else's copyrighted text being redistributed.

The second was found by reading the file, not by the scan — the scan had no
pattern for a share key in a URL. A `url share key` pattern was added, the file
now trips it, and both withheld files were re-verified as hits before the final
sync.

Nothing else in the seven skills or the two retros tripped the scan or looked
unsafe. Every copied file was read in full, including both ~870-line jury
runners and their test suites.

## Judgement calls worth surfacing

- **The denyword list is not committed.** A denylist of client and project
  names in a repository you intend to share is itself the disclosure. It lives
  at `scripts/denywords.local.txt` (git-ignored) or `$PRAXIS_DENYWORDS`, and
  **the sync refuses to run without it** rather than running with half a
  scanner. `scripts/denywords.local.txt` exists on this machine and holds 8
  entries; it will need recreating on any other.
- **A `--lint` mode scans this repository's own hand-written prose**, not just
  the copies. It caught a real hit on its first run: `MANIFEST.json` was
  recording setpoint's working *branch name*, which is named after a private
  project. `engine_pins()` now records only whether the pin is on the default
  branch. Three doctrine files that named the same branch were fixed the same
  way. `python3 scripts/sync.py --lint` is clean over 32 files.
- **Skills are copied verbatim, including the owner's first name and machine
  paths.** Genericizing them would make them no longer evidence of what is
  actually run. `skills/README.md` says so. The `jury` skill's frontmatter
  addresses a different user — it was adapted from an upstream skill and never
  rewritten; flagged rather than edited, since editing a copy is exactly what
  the sync forbids.
- **`examples/` is authored, not extracted** (an open item in the spec). A real
  campaign's artifacts name a private client project. The files are modeled on
  the shapes in setpoint's own runbook and design spec; `examples/README.md`
  states this plainly.
- **`engines.md` pins are read by `sync.py`, not typed** (the spec's other open
  item), and mirrored into `MANIFEST.json`.
- **Chapter 03 is banner-marked UNRELEASED** in three places, lists its known
  holes as of the pinned commit, and says the third smoke run returned "NOT
  SAFE, but this is the first round that is close."

## Caveats

- **setpoint's HEAD moved during the build** (`265d0e0` → `2a04803`; another
  session is committing to that branch). The pins in `engines.md`, chapter 03
  and `MANIFEST.json` are all `2a04803`, but chapter 03's prose was written
  against the state at `265d0e0` and the two newest commits — a runbook
  correction after the third smoke test, and a status.md change — are not
  reflected in it. Re-run `python3 scripts/sync.py` and re-read chapter 03
  against the runbook before sharing.
- **The campaign layer was still being hardened while this was written.** Its
  "known holes" list is as of the pin and will be stale sooner than anything
  else here.
- **Nothing outside this repository was modified.** `~/dotfiles` and
  `~/workspace/setpoint` were read only; the pre-existing uncommitted
  `setpoint/workspace.py` change was left untouched.
- **Verification available:** `python3 scripts/sync.py --check` (drift),
  `python3 scripts/sync.py --lint` (scan this repo's own prose). There is no
  test suite — this repository has no runtime.
