# skills/

Copied verbatim from a private dotfiles repository by `scripts/sync.py`.
**Do not edit anything here** — edits are destroyed on the next sync and make
`MANIFEST.json` lie. Fix the upstream source.

Skills are the procedural layer: what turns "spin up a fleet on this repo" into
the right commands in the right order, with the approval gate in the middle and
the invariants intact. Each is a markdown file an agent loads on demand.

## What ships, and why only these

| Skill | Role |
|---|---|
| `fleet` | operator procedure for planning, launching and monitoring a fleet |
| `room-worker` | the protocol a worker follows inside a scry room |
| `loop` | authoring a `.setpoint.yaml` spec and launching it |
| `kickoff` | turning a rough goal into a prompt for a long autonomous run |
| `consensus` | three parallel reviewers on a diff, plan or question |
| `jury` | three independent models, isolated, with structured verdicts |
| `super-jury` | the predecessor of `jury`; kept because it is still installed |

The upstream directory holds roughly 36 skills. The rest are client work,
personal automation, and vendor integrations, and **none of them ship**. The
sync uses an explicit allowlist (`SKILL_ALLOWLIST` in `scripts/sync.py`), never
a denylist: a denylist fails open on every skill added upstream, which is the
one failure mode that cannot be recovered from once the repository has been
shared.

Adding a skill here means editing the allowlist. There is no other door.

## Withheld files

Two files inside allowlisted skills were withheld by the secret scan. Both are
recorded in `MANIFEST.json` under `withheld`, with their reasons:

- **`loop/references/spec-reference.md`** — its worked examples are real loop
  specs against a private client project, naming its repository path and its
  tracker ids. `loop/SKILL.md` references this file; the reference is dangling
  here on purpose. The YAML schema it documents is covered by
  [`doctrine/01-the-loop.md`](../doctrine/01-the-loop.md) and by setpoint's own
  `examples/`.
- **`kickoff/references/how-i-prompt-fable.md`** — a verbatim archive of a
  third party's article, whose source-attribution line carries the share key
  for that author's private document. `kickoff/SKILL.md` references it; the
  method it describes is summarized in
  [`doctrine/01-the-loop.md`](../doctrine/01-the-loop.md) under "Authoring:
  outcome, not steps".

Both were caught by the scan rather than by review, which is the argument for
having the scan.

## Notes for a reader

- **These are still verbatim copies, but the upstream sources changed once for
  this repository's sake.** `fleet` addressed its author by first name nine
  times and `jury` addressed a different person three times — the latter left
  over from the upstream skill `jury` was adapted from. Both now say "the user".
  The edit was made **upstream and synced**, never here, so the copies remain
  exactly what is installed and running; the reasoning is that a procedure
  naming one person reads as that person's note to self rather than as
  something another operator or another agent can pick up. Nothing else about
  either skill was touched, and no other allowlisted skill named anybody.
- They still reference their author's machine paths (`~/workspace/setpoint`,
  `~/dotfiles/ai/prompts/`), and those are kept: a rewritten path is no longer
  evidence of what is actually run. Read them as "wherever you keep this".
- `jury` and `super-jury` overlap heavily; `jury` is the newer one and adds the
  effort levels. `super-jury` is retained because it is still installed and
  because its Codex auth handling differs (a one-read FIFO, where `jury` uses a
  `0600` file — the FIFO broke when Codex opened the auth file twice, which is
  documented in `jury`'s own source comment).
