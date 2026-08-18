# examples/

**Authored, not extracted.** These three files are written for this repository,
modeled on the shapes documented in setpoint's own runbook
(`docs/fleet-rooms.md`) and its campaign design spec. They are not a dump of a
real run: a real campaign's artifacts name a private client project.

They are here so a reader can see the *shape* of each input without installing
anything.

| File | Feeds | Layer |
|---|---|---|
| `idea.md` | `setpoint fleet plan idea.md --repo <path> --engines claude,codex` | fleet |
| `backlog.md` | `backlog:` in a campaign config | campaign |
| `campaign.yaml` | `setpoint fleet campaign campaign.yaml` | campaign |

Read [`doctrine/02-fleets.md`](../doctrine/02-fleets.md) and
[`doctrine/03-campaigns.md`](../doctrine/03-campaigns.md) alongside them. The
campaign layer has shipped; `campaign.yaml` here omits the three later
settings — `repair_budget`, `max_tasks` and `concurrency` — which all have
defaults, so the file is still valid. That chapter documents them.

## What each one is trying to get right

**`idea.md`** — prose, not a task list. The decomposer does the splitting, and
it plans against a fresh survey of the repository rather than against this
file. What the idea file is actually for: naming the shared boundaries out
loud, and stating the real test command. Both are things the survey cannot
infer and both are expensive to get wrong.

**`backlog.md`** — a markdown checklist where ordering and dependency edges are
the whole mechanism. Wave 1 is deliberately one epic with no dependencies:
boundary pressure is highest when the repository is empty. Every other epic
depends on it.

**`campaign.yaml`** — note `frozen_paths`. It is the only enforcement standing
between parallel agents and shared contract files, an empty list is legal and
silently disarms it, and a scalar written where a list belongs used to iterate
character by character into `['d','b','/',...]` with no error at all. That is
now a hard config error.
