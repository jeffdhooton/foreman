# AGENTS.md

Navigation for an agent reading this repository cold.

## What this repository is and is not

praxis is **documentation about how a build system is operated**. It contains
no runnable engine. Nothing here is imported by anything; there is no build, no
test suite, and no service to start.

It exists so that a reader — human or agent — can learn the operating doctrine
of the setpoint + scry flow without access to the private repository the skills
live in.

## Read in this order

1. **[`README.md`](README.md)** — the flow in one page. Five minutes. Do not
   skip it; the rest assumes the shape it draws.
2. **[`doctrine/invariants.md`](doctrine/invariants.md)** — the highest-value
   file. 27 rules, each paired with the incident that produced it. If you only
   read one file, read this one. If you are about to *act* on any part of this
   system, read it first and completely.
3. **[`retros/`](retros/)** — three retrospectives from real runs, in date
   order. These are the primary evidence behind most of the invariants.
4. **[`doctrine/01-the-loop.md`](doctrine/01-the-loop.md)** →
   **[`02-fleets.md`](doctrine/02-fleets.md)** →
   **[`03-campaigns.md`](doctrine/03-campaigns.md)** — the execution layers,
   innermost first. Each builds on the last. Chapter 03 has shipped and has
   since been run against a real product; read its final sections, which are
   the newest and least settled material in the repository.
5. **[`doctrine/04-memory.md`](doctrine/04-memory.md)** — the daemon under all
   of it.
6. **[`doctrine/05-review-layer.md`](doctrine/05-review-layer.md)** — the
   argument the repository exists to make, with the numbers behind it.
7. **[`skills/`](skills/)** — the procedures themselves, verbatim. Read
   `fleet/SKILL.md` and `room-worker/SKILL.md` as a pair: one is the operator's
   side, the other the worker's.

## Answering a specific question

| Question | Go to |
|---|---|
| "why won't it merge?" | `doctrine/invariants.md` §1; if a campaign says "merge conflict" with no files named, §21 and §22 |
| "what does status X mean?" | `doctrine/02-fleets.md`, statuses table; then invariants §5–7 |
| "how do I run a fleet?" | `skills/fleet/SKILL.md` |
| "I am a worker in a room, what do I do?" | `skills/room-worker/SKILL.md` |
| "how do I write a loop spec?" | `skills/loop/SKILL.md` + `doctrine/01-the-loop.md` |
| "what actually broke in production?" | `retros/` |
| "where does the code live?" | `engines.md` |
| "is this file a copy, and of what?" | `MANIFEST.json` |

## Rules for working *in* this repository

- **`skills/` and `retros/` are copies. Never edit them here.** They are
  regenerated one-way by `scripts/sync.py` from a private dotfiles repository
  and from setpoint. An edit made here is silently destroyed on the next sync,
  and worse, it makes the manifest lie. Fix the upstream source.
- **`MANIFEST.json` is generated.** Do not hand-edit it.
- **Never commit `scripts/denywords.local.txt`.** It is git-ignored, and it
  holds the private half of the secret scan. A denylist of client names in a
  shareable repository is itself the disclosure it exists to prevent. If it is
  missing, the sync refuses to run — that is intended, not a bug to work
  around.
- **Adding a skill is an allowlist edit, never a copy.** `SKILL_ALLOWLIST` in
  `scripts/sync.py` is the only door. The upstream directory holds ~36 skills,
  most of them personal or client work; default-deny is the entire safety
  property.
- **Do not paste engine source in here.** Cite a path and a commit instead.
  Copied code rots silently; a citation with a pin does not.

## Verifying the repository is intact

```bash
python3 scripts/sync.py --check   # drift against sources; writes nothing
python3 scripts/sync.py           # refresh copies + MANIFEST.json
```

`--check` exits non-zero when a copy has drifted from its source. A hit in the
secret scan exits 2 and writes nothing at all, at any time.

Both commands need the local working copies of the private dotfiles repository
and of setpoint. On a machine without them, the sync refuses with a missing
source root — which is correct: a reader's clone is meant to be read, not
refreshed.

## Tone note for anything you write here

Both audiences are technical and skeptical: a peer practitioner comparing
approaches, and an agent that will act on what it reads. Write explicit
invariants and named failure modes. No marketing register, no unsupported
superlatives. If a claim cannot be traced to a file in `retros/`, a cited path
in an engine, or the SDD ledger, either leave it out or mark it as
operator-reported the way `invariants.md` §19 and §20 do.
