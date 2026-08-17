# Kickoff Prompt Template

The skeleton for every generated kickoff prompt. Fill each [bracketed] slot from the
context scan and interview. Keep the user's own words for the goal where possible.
Drop a section only when it truly does not apply — the Grading and Loop sections are
never dropped.

Everything after the `---` marker below is the prompt to emit.

---

# [Short title of the run]

## Goal

[The ambitious outcome, stated as what exists when this is done — never as steps.
No "first do X, then Y". If the user gave steps, translate them back into the outcome
they were aiming at. Big and underspecified is correct; the fences below make it safe.]

## House rules

These hold no matter how you get to the goal:

- [Rule 1 — an invariant, not an instruction. Example: "Don't hard-code special cases;
  describe the behavior in the prompt and let the model reason."]
- [Rule 2]
- [3-6 rules total. Short list; if it grows past 6, the goal is over-specified.]

Before anything is pushed, shipped, or declared final, hand a sub-agent one job: check
the work against these house rules. If it flags a violation, fix it before proceeding.

## Done means

[The concrete, checkable bar. No adjectives. Examples: "A stranger can't tell our
render from the real photo." / "All 22 Playwright journeys pass and p95 turn latency
is under 1.5s on staging."]

[Include this paragraph ONLY when the user could not define a measure:]
You must first invent the measuring stick: work out how to objectively measure
[the quality in question], build that measurement, and then work until you pass it.

## Grading

You never grade your own work. To evaluate, spawn a fresh sub-agent with a clean
context window, point it at the real output (the actual pixels, the actual running
app — not your description of it), and instruct it to try to prove the work does NOT
meet the bar. Only a failed disproof counts as passing.

## Loop

Build, grade, find the biggest gap, close it, repeat. You do not get to decide you are
finished. Stop only when [the user] says done, or when the grader genuinely cannot find
anything left to fix. [Claude Code: run this under /loop. Codex: keep iterating
in-session until the grader passes on two consecutive checks.]

## Build on prior work

[Pointers to existing code, past kickoff prompts from ~/dotfiles/ai/prompts/, and old
session traces. Phrase as: "Read X. Match its quality bar and go beyond it." or "Read
the traces from Y and learn what worked." Omit only if genuinely greenfield.]

## Autonomy

- [Budget: "You may spend up to $N on API calls / paid services without asking."]
- [Credentials: where keys live, e.g. "API keys are in ~/.config/<service>/…".]
- [For long runs: post progress updates (screenshots, notes) somewhere [the user] can
  glance at from their phone.]
- Make your own calls. Come back only if truly blocked, or facing a decision only
  [the user] can make.
- [For huge, consequential builds only: "Plan first. Ask me everything you are unsure
  about up front; once the plan is settled, run without stopping."]

## Mode

[Pick one of the three blocks below, or combine them if the goal warrants it.]

[Single loop:]
Work alone, looping against the bar until the grader passes.

[Engineering team:]
You are one of several parallel sessions. Pull tasks from [board / list / file].
Triple-check your own work with sub-agents before opening a PR, and attach the grader's
evidence to the PR. A dedicated integrator session merges PRs, runs everything, tests
like a real user, and keeps main green. If your work overlaps another session's, watch
their traces, flag conflicts early, and stay compatible.

[Creative fan-out:]
Fan out sub-agents to perfect individual pieces: [list the pieces]. Run [N] completely
separate attempts in parallel, keep the best, and carry what worked into the next round.
