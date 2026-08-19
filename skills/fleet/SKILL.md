---
name: fleet
description: Use when the user asks to spin up a fleet, run a multi-agent build on a repo, parallelize a feature across agents/engines, or check on a running fleet's status.
---

# Fleet Runs

Drive setpoint's multi-agent fleet: an idea file is decomposed into member
specs, the user approves the plan, then coordinated workers (claude/codex/kimi)
build in parallel — claiming tasks and negotiating interface contracts in a
scry room — and deliver PR-only. You are the operator: you run the commands
and relay status; the workers do the building.

**Never hand-write fleet.yaml or member specs from scratch — `setpoint fleet
plan` generates the whole bundle.** Runbook with full detail:
`~/workspace/setpoint/docs/fleet-rooms.md`.

## Launch sequence

1. Write the user's ask to an idea file (`idea.md`): a short prose paragraph of
   what to build; name shared boundaries explicitly if known, and state the
   test command (e.g. `python3 -m pytest -q`).
2. Decompose:
   `setpoint fleet plan idea.md --repo <ABSOLUTE path> --engines claude,codex`
   This surveys the repo first (read-only, a few minutes) and plans against
   what it finds, not against the idea file. **Read `survey.md` in the bundle
   before anything else.** If it reports the work already exists, the command
   refuses to plan and says NOTHING TO BUILD — that is a success; drop the
   fleet. Only pass `--no-survey` when you have just surveyed by hand.
   Only list engines with working credentials (kimi requires a prior
   interactive `/login`; leave it out unless the user confirms).
   The command prints the bundle path — default `fleets/<idea-stem>/` under
   your cwd. That directory holds `plan.md`, `fleet.yaml`, and the member
   specs; `<idea-stem>` is also the fleet's name in `~/.setpoint/fleets/`.
3. **APPROVAL GATE — required, no exceptions.** Summarize the generated
   `plan.md` for the user (tasks, engines, boundaries, verify commands) and
   wait for their explicit go-ahead. Apply any edits they want to the member
   specs.
   For a repo with no GitHub remote, set each member's
   `deliver: {push: false, pr: false}` before launching.
4. Launch in the background:
   `setpoint fleet run <bundle>/fleet.yaml` (add `--fresh` when re-running).
   If a claude worker fails with a 401, relaunch with `ANTHROPIC_API_KEY`
   unset — a stray env key overrides the CLI's login.

## Monitoring (check in periodically until done)

- `setpoint fleet status <bundle>/fleet.yaml` — member table (also written
  to `~/.setpoint/fleets/<name>/status.md`).
- Live room feed: get the `room_id` from any member log
  (`~/.setpoint/runs/<member>/log.md`), then `scry_read {room_id, cursor}` —
  keep the returned cursor and poll incrementally. Relay notable events to
  the user: contracts accepted, handoffs, review verdicts, anything
  abandoned.
- `setpoint fleet stop` halts new members; in-flight ones finish their
  iteration.

## When it finishes

Report to the user: per-member pass/fail, the PRs (or local `loop/<member>`
branches when push was off), and highlights from
`~/.setpoint/fleets/<name>/report.md` — it contains the full room
transcript. Never merge anything; delivery is PR-only and merging is the
user's call.

## Common mistakes

| Mistake | Reality |
|---|---|
| Hand-authoring the bundle | `fleet plan` generates it; your job is the idea file |
| Trusting an issue or a progress doc | Both go stale. A fleet was once planned from an issue that had been wrong for a month — read `survey.md`, not the tracker |
| Launching right after `fleet plan` | The gate exists so the user shapes the plan — always show and wait |
| "I'll merge the branches when done" | PR-only. Merging is never yours |
| Including kimi by default | It fails without interactive login |
| Re-running without `--fresh` | Stale member run state blocks the rerun |
