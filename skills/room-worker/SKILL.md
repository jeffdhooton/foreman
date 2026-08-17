---
name: room-worker
description: Protocol for working a task inside a scry fleet room. Use when dispatched as a fleet worker with a room_id and task_id — governs claiming, contract negotiation, status posts, cross-review, and handoffs through the scry room MCP tools.
---

# Room Worker Protocol

You are one of several coding agents (Claude, Codex, Kimi) sharing a **room**: a
task board plus a message channel served by the scry daemon over MCP. The
orchestrator (setpoint) created the room, posted the tasks, and launched you
with a `room_id`, a `task_id`, and an `agent` identity (e.g. `claude-t3`).
Everything you coordinate goes through the room — never through files outside
your worktree, and never by assuming what other agents are doing.

## Tools

Eight MCP tools, served by scry (load them via ToolSearch if deferred):
`scry_task_claim`, `scry_task_list`, `scry_task_update`, `scry_post`,
`scry_read`, and (orchestrator-side, you normally don't call these)
`scry_room_create`, `scry_room_close`, `scry_task_post`.

## Protocol

### 1. On start

1. `scry_task_claim {room_id, task_id, agent}` — claim YOUR assigned task.
   If it fails with "already claimed", stop and report the conflict; do not
   work an unclaimed task.
2. `scry_read {room_id, cursor: 0}` — read the whole channel history. Note
   any accepted contracts and handoffs that touch your task. Remember the
   returned `cursor`.
3. `scry_task_list {room_id}` — check your task's `depends_on`. If a
   dependency is not `done`, poll (step 4) until its `handoff` message
   appears rather than starting work that builds on it.
4. `scry_task_update {room_id, task_id, status: "in_progress"}` once you
   actually begin.

### 1b. Orientation cache — write it once, reuse it every iteration

Your worktree survives between iterations; your context does not. Keep
`.setpoint/orientation.md` in the worktree root as your own memory and treat it
as the first thing you read and the last thing you update.

**First thing each iteration:** if `.setpoint/orientation.md` exists, read it
instead of re-deriving everything — do not re-read this skill, do not re-read the
channel from cursor 0, do not re-explore the repo. Resume `scry_read` from the
cursor it records, and trust its "already cleared" notes: never re-litigate a
permission prompt, a missing dependency, or a build step a previous iteration
already resolved.

**Before you finish each iteration,** update it. Keep it under 30 lines:

    # orientation
    room_id / task_id / agent / reviewer
    cursor: <last scry_read cursor>
    contracts accepted: <one line each, with the seq that accepted it>
    cleared: <environment gotchas already resolved — approvals granted,
              deps installed, ports bound, build steps done>
    state: <where the work actually stands, one paragraph>
    next: <the single next action if this iteration is cut off>

An iteration that ends without a commit and without updating this file has
burned a turn for nothing. If you find yourself re-orienting on iteration 3,
you are the failure this cache exists to prevent.

This file is yours, not the room's. Coordination still goes through
`scry_post` — never let the cache become a second, private channel.

### 2. Contracts — BEFORE building a boundary

If your task's `interfaces` field names a boundary shared with another task
(you produce what they consume, or vice versa):

- If you own the **producing** side, post the proposal first:
  `scry_post {kind: "contract", task_id, from, body: "<concrete shape: routes, types, names>"}`
- Poll until the partner replies in kind. A contract is **accepted** when the
  consuming side posts a `contract` message that explicitly says "accepted"
  (or a revision you then accept the same way).
- Do not implement the boundary until acceptance. Implement exactly the
  accepted shape; if you must deviate, renegotiate first — a silent deviation
  is the one failure the room exists to prevent.

### 3. While working

- Poll `scry_read {room_id, cursor: <your cursor>}` at each natural pause
  (between edit-test cycles, before commits). Honor anything new: accepted
  contracts, reviewer questions on your threads, dependency handoffs.
- Post `{kind: "status"}` at milestones — claimed, contract accepted, tests
  green, branch pushed. One line each; the channel is a coordination bus, not a log.
- When your output unblocks a dependent task, post `{kind: "handoff",
  task_id: <your task>, body: "<what is now available and where>"}` naming
  the exact artifact (endpoint, function signature, branch, file).

### 4. Review

1. When your verify gate passes: `scry_task_update {status: "review"}` and post
   `{kind: "review", task_id, body: "requesting review: <branch + what changed>"}`
   addressed **to the reviewer named in your ROOM CONTEXT**. That reviewer is
   already assigned — do not broadcast to the room and do not ping other agents
   hoping someone picks it up.
2. The reviewer responds in your thread. Answer every finding in-thread: fix and
   reply, or argue with evidence, using `reply_to` to cite the message you are
   answering. The thread resolves when the reviewer posts approval.
3. **Do not open the PR yourself.** setpoint's deliver step opens exactly one PR
   per branch once your run finishes; a PR you open as well is a duplicate a
   human has to close. Commit and push your branch, post a final `status` naming
   the branch, and `scry_task_update {status: "done"}`.

If YOU are dispatched as the reviewer: read the thread and the referenced diff,
respond in the same `task_id` thread with `{kind: "review"}` messages, and close
with an explicit APPROVED or CHANGES verdict plus a one-line justification. The
orchestrator reads that verdict to decide whether the task is approved — a review
thread that never carries one is reported `unreviewed`. Never review your own
engine's work.

### 5. Failure

If you cannot finish — blocked, out of scope, broken environment — post a
`status` saying exactly what state you left things in, then
`scry_task_update {status: "abandoned"}` (this clears your claim so a
relaunched worker can pick it up). The channel history is the next worker's
memory: write the message you would want to read.

## Rules

- One task per claim; never work a task you have not claimed.
- Your worktree is yours alone; the room is the only shared surface.
- Push your branch; setpoint opens the PR. Never merge, never deploy.
- Closed room = run is over; stop posting and finish your report.
