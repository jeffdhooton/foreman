---
name: loop
description: |
  Turn a goal into an autonomous setpoint loop (or a fleet of loops) that both Claude Code
  and Codex can launch and watch. Authors a .setpoint.yaml spec — outcome goal, a real
  verify gate, a fresh cross-engine grader, stop conditions, and PR-only delivery
  (never merges, never deploys) — using the kickoff method, then runs it via the setpoint
  CLI. Use when you want to hand a repeatable, gate-verified job to an agent and walk
  away, or run several such jobs in parallel overnight.
user-invocable: true
argument-hint: "[goal] [in <repo path>]"
---

# Loop

Hand a goal to setpoint — the standalone DISCOVER→PLAN→EXECUTE→VERIFY→ITERATE engine at
`~/workspace/setpoint` — and let it run to a verified outcome on its own, delivering a
reviewable PR. This skill is the front door: it authors the spec and launches setpoint.
The engine does the work.

Portability rule: this skill runs in both Claude Code and Codex. Talk in plain text;
do not use harness-specific question or todo tools. setpoint itself is engine-agnostic —
it shells `claude -p` or `codex exec` per the spec's `execute.engine`, so a loop
authored in one tool runs identically from the other.

Full spec + fleet schema and worked examples: `references/spec-reference.md`. The
goal/done-bar/grader philosophy comes from the `kickoff` skill
(`../kickoff/references/how-i-prompt-fable.md`) — the loop's goal is an *outcome*, its
gate is the *done bar*, and its judge is the *fresh-context grader that tries to
disprove done*.

## When a loop is worth it (say so if it isn't)

A loop earns its cost only when all of these hold (from the source articles):
the task repeats or is worth automating; **something can automatically fail the work**
(a test, type-check, build, lint, or a rubric a different model scores); the agent can
do it end to end; and "done" is objective enough to gate. If there is no gate, it is
not a loop — it is an expensive script. If the task fails this test, tell the user and
stop; don't author a loop that can't verify itself.

## Step 1: Context scan (before asking anything)

1. Confirm setpoint is available: `command -v setpoint` (or `~/workspace/setpoint` with its venv).
   If missing, point the user there and stop.
2. The goal + target repo are in the arguments, or the current repo. Scan that repo for
   its **verify command** — the single most important field. Look at CLAUDE.md /
   AGENTS.md / package.json / Makefile / CI for the real test/lint/build invocation, and
   for the corner of a monorepo the goal touches (e.g. `pnpm -C packages/x test`). Note
   any branching/deploy rules (setpoint already never merges/deploys, but honor extra ones).
3. Check the setpoint runs dir (`setpoint ls`) and `~/dotfiles/ai/prompts/` for related prior
   work to build on.

## Step 2: Settle the few things the context didn't (max ~3 questions, one at a time)

Skip anything already answered. Offer a concrete default with each so the user can say
"yes".

1. **The gate.** "What automatically decides done?" Prefer a **command gate** (exit
   code — the trusted half) when a test/build exists. Use a **judge gate** (rubric +
   `judge_engine`, cross-engine, `artifact: "@diff"`) only when done is a judgment call;
   put every objective/countable criterion in `checks:` (deterministic, fail-fast) and
   reserve the LLM judge for genuinely subjective quality. maker != checker is required.
2. **Engine + scale.** Which engine does the work (`claude` | `codex` | `deepseek`;
   default `claude`), and is this one loop or a **fleet** of parallel loops? Recommend a
   fleet only when there are several independent jobs.
3. **Autonomy + caps.** `stop.max_iters` (default 8) and `stop.wall_clock_secs` (agent
   engines are unmetered on tokens, so time + iters are the real governors); whether to
   open a PR (`deliver.pr`) and update a tracker (`deliver.sheet_task`). Never propose
   merging or deploying.

## Step 3: Author the spec(s)

Write a `.setpoint.yaml` per `references/spec-reference.md`. Non-negotiable defaults —
never drop these, they are what make the loop safe and honest:

- `workspace.worktree: true` and `branch: loop/<name>` — every loop runs isolated off
  the repo; setpoint never touches the trunk.
- A real `verify` gate (command or judge). No gate → refuse (Step 0 rule).
- Judge loops: cross-engine (`judge_engine` != `execute.engine`), `artifact: "@diff"`
  for coding work, objective criteria in `checks:`.
- `deliver`: `branch` + `push`/`pr` as chosen + optional `sheet_task`. **Never** set
  `merge` (setpoint rejects it) and never add deploy steps.
- The goal is an outcome, not a step list. Translate any steps the user gave into the
  outcome + `verify` gate.

Where specs live: with the **target repo** (e.g. `<repo>/.setpoint/<name>.setpoint.yaml`), not
in dotfiles — they are project content. For a fleet, also write a `fleet.yaml`
(members + `concurrency`, default 4) alongside them.

If the target repo still has an old-style `<repo>/.loom/` directory (setpoint was
previously named loom), run `setpoint migrate <repo>` first — it converts the
directory and specs to `.setpoint/`. Add `--dry-run` to preview. It refuses and
changes nothing if anything is ambiguous; fix what it reports, then re-run.

## Step 4: Launch

- One loop: `setpoint run <spec.setpoint.yaml> [--fresh]`. For an unattended run, launch it in a
  tmux window (or before bed) — setpoint loops internally; it does not need a scheduler.
- Fleet: `setpoint fleet run <fleet.yaml> [--fresh]`.
- Kill switch: `setpoint fleet stop` (drops the `~/.setpoint/STOP` sentinel; members finish the
  current iteration and exit, resumable).

## Step 5: Watch + report

- `setpoint fleet status <fleet.yaml>` (per-member table + `~/.setpoint/fleets/<name>/status.md`)
  or `setpoint ls` for single runs; `setpoint logs <name>` for the memory spine of one loop.
- Report to the user: what was launched, the branch/PR each loop delivers to, how to
  check status, and how to stop it. Watch the **cost-per-accepted-change** signal — if
  loops keep failing their gate or you'd reject their output, tighten the goal/gate
  rather than spending more.

Do not merge or deploy anything the loop produced — that stays a human decision.
