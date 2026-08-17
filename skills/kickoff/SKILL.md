---
name: kickoff
description: |
  Turn a rough goal into a kickoff prompt for an ambitious autonomous agent run, using
  the "How I Prompt Fable" method: goal-not-steps, house rules, a hard verifiable done
  bar graded by an independent fresh-context sub-agent, loop-until-bar, prior-work
  pointers, and autonomy grants. Runs a short interview (max 4 questions), then outputs
  a ready-to-paste prompt and saves it to the prompt library. Use when starting a big
  build, a creative project, or a long autonomous run.
user-invocable: true
argument-hint: "[rough goal]"
---

# Kickoff

Turn a rough goal into a kickoff prompt that gets next-generation results. The method
comes from `references/how-i-prompt-fable.md` — read it before your first interview of
the session so the principles are fresh. The output skeleton is
`references/template.md`.

Portability rule: this skill runs in both Claude Code and Codex. Ask interview
questions as plain text in the conversation. Do not use harness-specific question or
todo tools.

## Step 1: Context scan (before asking anything)

Never ask a question the context already answers.

1. The rough goal is in the arguments. If the arguments are empty, ask for the goal
   first — that question does not count against the interview budget.
2. Scan the current repo (if any): conventions, test commands, CLAUDE.md / AGENTS.md
   rules. These seed the default house rules.
3. Scan the prompt library at `~/dotfiles/ai/prompts/` for related past kickoffs
   (grep the frontmatter `goal:` lines, excluding README.md). Related past prompts —
   especially ones with
   `status: done` and outcome notes — become "Build on prior work" material.

## Step 2: Interview (max 4 questions, one at a time)

Ask in this order, skipping anything the context scan or the user's own words already
settled. One question per message. Offer a concrete default with each question so the
user can just say "yes".

1. **Done bar.** "What's the concrete, checkable test for done?" Push past adjectives:
   "high quality" is not a bar; "a stranger can't tell it from the real one" is. If the
   user genuinely can't define a measure, that's fine — the prompt will delegate
   inventing the measuring stick to the agent.
2. **House rules.** Propose 3-6 defaults drawn from the repo's conventions and the
   user's standing rules, and ask what to add or cut. Rules are invariants ("never X",
   "always Y"), not steps.
3. **Mode.** Single loop / engineering team + integrator / creative fan-out with
   parallel attempts. Recommend one based on the goal: team for multi-task feature
   work, fan-out for creative work with separable pieces, single loop otherwise.
4. **Autonomy grants.** Budget for paid services, where credentials live, anything the
   agent may do without asking. For huge, consequential builds, also ask whether to
   require an up-front plan (the article's one exception to "get out of its way").

## Step 3: Assemble the prompt

Fill `references/template.md` top to bottom. Non-negotiables — never omit these even
if the user waves them off, because they are what makes the method work:

- The goal is an outcome, not steps. If the user handed you steps, translate them back
  into the outcome and put any true constraints under House rules.
- The Grading section always requires a fresh-context sub-agent that tries to
  **disprove** done, pointed at the real output. The builder never grades itself.
- The Loop section always denies the agent the right to declare itself finished.

Match the loop phrasing to where the prompt will run (`/loop` for Claude Code,
iterate-in-session for Codex); if unknown, keep both variants' text. Square brackets in
the template are fill-in notation — never emit literal brackets.

## Step 4: Save to the library

Write the finished prompt to `~/dotfiles/ai/prompts/YYYY-MM-DD-<slug>.md` (create the
directory if missing), where `<slug>` is a 2-4 word kebab-case summary of the goal.
Prepend this frontmatter:

    ---
    goal: <one-line goal>
    mode: single-loop | team | creative-fanout
    date: YYYY-MM-DD
    status: generated
    ---

After the run finishes, the user (or a later session) updates `status` and appends an
`## Outcome` section — what worked, what didn't. Future kickoffs mine these notes.

## Step 5: Hand off

1. Copy the prompt body (not the frontmatter) to the clipboard: pipe it to `pbcopy`
   (if unavailable, skip the clipboard step and say so).
2. Print the full prompt in a fenced code block.
3. Close with one line noting where it was saved and that it's on the clipboard.

Do not launch the run yourself. The prompt is the deliverable.
