---
name: consensus
description: |
  Multi-model consensus review for high-stakes changes. Spawns parallel reviewers
  (Claude Opus, Claude Sonnet, OpenAI Codex) to independently evaluate a diff, plan,
  or freeform question. Surfaces agreement, disagreement, and blind spots.
  Use before landing migrations, auth changes, schema changes, or anything scary.
user-invocable: true
argument-hint: "[question or leave blank for auto-detect]"
---

# Consensus

Multi-model second-opinion review. Three independent reviewers evaluate the same context in parallel, then you synthesize their verdicts.

## Context detection

Determine what to review based on what's available, in priority order:

1. **User provided a question** -- use `$ARGUMENTS` as the review prompt
2. **Dirty working tree** -- run `git diff` and `git diff --cached` to capture the current changes
3. **Active plan** -- if a plan exists in the conversation, review that
4. **Nothing detected** -- ask the user what they want reviewed

For cases 2 and 3, still check if the user passed a focusing question via `$ARGUMENTS` and include it as additional guidance to the reviewers.

## Gather context

Collect the minimum context each reviewer needs. Keep it lean -- bloated context degrades review quality.

For a **diff review**:
- The diff itself (`git diff` + `git diff --cached`)
- File list with brief descriptions of what each changed file does (read first 5-10 lines or check existing comments/docstrings)
- The most recent 5 commit messages for style/trajectory context (`git log --oneline -5`)

For a **plan review**:
- The plan text
- Key files the plan references (read them)

For a **freeform question**:
- The question
- Any files or code the user references
- Current git branch and recent commits for context

## Spawn reviewers

Launch exactly 3 reviewers in parallel using the Agent tool. Each gets the same context bundle but different instructions tuned to their strengths.

### Reviewer 1: Claude Opus (architecture + correctness)

```
Agent(
  description: "Consensus: Opus architecture review",
  model: "opus",
  prompt: <see template below>
)
```

Focus areas: architectural soundness, correctness, edge cases, data integrity, backwards compatibility. This is the "will this break something?" reviewer.

### Reviewer 2: Claude Sonnet (pragmatics + risk)

```
Agent(
  description: "Consensus: Sonnet risk review",
  model: "sonnet",
  prompt: <see template below>
)
```

Focus areas: deployment risk, rollback plan, performance implications, security surface, operational concerns. This is the "what could go wrong in prod?" reviewer.

### Reviewer 3: OpenAI Codex (independent outside opinion)

Run via Bash (non-interactive exec mode):

```bash
npx @openai/codex exec \
  --model o4-mini \
  --quiet \
  --approval-mode full-auto \
  "Review the following changes for correctness, security, and risk. Be specific about what could break. Context: <context>"
```

This is the "completely independent model family" reviewer. Different training data, different blind spots.

**Important:** All three reviewers MUST be spawned in a single message (parallel tool calls). Do not wait for one before spawning the next -- independence requires they don't see each other's work.

### Reviewer prompt template

Each reviewer gets this structure (adapt the focus areas per reviewer):

```
You are reviewing [diff/plan/question] for a [solo developer / small team].

## Context
[paste the gathered context here]

## Your focus areas
[reviewer-specific focus areas from above]

## Instructions
- Be specific. Reference exact lines, functions, or table names.
- State your confidence level for each finding (high/medium/low).
- Classify each finding: [blocker] [warning] [suggestion] [looks-good]
- If you find nothing concerning, say so explicitly -- don't invent issues.
- Keep your review under 300 words. No preamble, no summary -- just findings.

## Output format
Return a list of findings, each as:
- [blocker|warning|suggestion|looks-good] **Finding title** -- Description. Confidence: high/medium/low.
```

## Synthesize verdicts

Once all three reviewers return, produce the consensus report:

### AGREEMENT
Findings that 2+ reviewers flagged independently. These are high-signal. List each with which reviewers caught it.

### DISAGREEMENT
Findings where reviewers conflict -- one says it's fine, another says it's a blocker. Present both sides. These need your judgment call.

### UNIQUE FINDS
Findings only one reviewer caught. Could be noise, could be the one thing the others missed. Flag which model found it.

### BLIND SPOTS
Things none of the reviewers addressed that you'd expect them to. For example: if reviewing a migration and nobody mentioned rollback, flag that.

### VERDICT
One of:
- **SHIP IT** -- no blockers, warnings are manageable
- **FIX FIRST** -- blockers found, list what needs to change
- **DISCUSS** -- disagreement on critical points, needs human judgment

## Guidelines

- Do NOT auto-fix anything. This is a review skill, not a fix skill.
- Do NOT run the reviewers sequentially. Parallel or nothing -- sequential reviews are contaminated.
- If Codex fails (not installed, API key missing, network error), proceed with 2 reviewers and note the gap.
- If the diff is enormous (>1000 lines), warn the user and suggest scoping to specific files before running.
- Keep the final synthesis concise. The user wants signal, not three regurgitated reviews.
- If all three reviewers say "looks good" with high confidence, say so in one line and move on. Don't pad.
