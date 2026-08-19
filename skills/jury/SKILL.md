---
name: jury
description: Use when the user says "/jury", "jury this", "ask the jury", "what do the three models think", "get a multi-model opinion", "poll the models", or asks for independent second opinions from Opus, Fable, and GPT-5.6 Sol on a hard decision, disputed answer, architecture choice, tradeoff, or judgment call.
---

# Jury

Put the same question independently to **Opus 5**, **Fable 5**, and **GPT-5.6 Sol**, then report where they agree and where they split. The bundled runner launches all three in parallel and returns structured verdicts. You are only the foreperson: you compare and synthesize, you do not vote.

This makes three paid model calls. Do not auto-run it for ordinary questions.

## Effort levels

The first word after `/jury` may set effort. Everything after it is the question.

| Invocation | Effort | Use for |
|---|---|---|
| `/jury <question>` | `medium` (default) | Normal questions |
| `/jury low <question>` | `low` | Quick gut-check, cheapest |
| `/jury high <question>` | `high` | Meaty tradeoffs |
| `/jury xhigh <question>` | `xhigh` | Hard, high-stakes |
| `/jury max <question>` | `max` | Maximum reasoning, slowest and priciest |

`low, medium, high, xhigh, max` are accepted by both the Claude CLI (`--effort`) and the `gpt-5.6-sol` reasoning enum, so one level applies to all three judges. `low` is the floor the two providers share — do not try `none` or `minimal`, Claude rejects them.

If the leading word is not one of those five levels, treat the whole argument as the question and use the default.

## Run it

1. Turn the request into one self-contained problem statement. Jurors cannot see the workspace, the conversation, or each other — paste in every constraint, decision, and code or document excerpt they need.
2. Strip secrets, credentials, keys, `.env` values, and unrelated personal data. If redacting would gut the question, ask the user for a redacted version instead.
3. Write the problem to a file and pass it by path. Never interpolate the question into the shell command.

```bash
python3 ~/.claude/skills/jury/scripts/jury.py \
  --problem-file /absolute/path/to/problem.txt \
  --effort max
```

Stdout is JSON. Exit `0` means all three returned; exit `2` means at least one failed.

Use `--dry-run` to print the exact commands without making model calls. `--help` covers timeout, retries, size caps, and `--claude-max-budget-usd`.

## When a judge fails

If `complete` is `false`, do not present it as a jury verdict. Name the judge and its error, keep the successful opinions as partial evidence, and offer to retry that same model. **Never substitute a different model to fill an empty seat** — a jury of Opus, Opus, and Fable is not this jury, and silently swapping one makes the vote a lie.

## Present the verdict

- **Jury answer** — the best-supported answer, plainly.
- **Vote** — unanimous, 2-1, or no stable majority. Do not force genuinely different answers into a tidy vote.
- **Reasoning** — the strongest shared reasoning, plus material assumptions.
- **Dissent** — the strongest disagreement or counterargument, *even when unanimous*.
- **Confidence** — your calibrated read, not an average of their numbers.
- **Judge notes** — one line each for Sol, Fable, Opus.

Separate fact from model judgment. Agreement among three models is evidence, not proof, and the call remains the user's.

## Isolation

Judges run in an empty temp directory with the jury policy in trusted system instructions, Claude tools and session persistence off, and Codex ephemeral, read-only, and pointed at an isolated `CODEX_HOME` so global `AGENTS.md` cannot contaminate a verdict. Cached Codex auth is copied into that isolated home as a `0600` file and deleted when the judge exits.

Codex has no true no-tools switch, so this is **not** a filesystem confidentiality boundary. Put everything the judges need in the problem text and keep sensitive paths out of it.

## Overrides

`JURY_CODEX_EFFORT` / `JURY_CLAUDE_EFFORT` override `--effort` per provider. `JURY_SOL_MODEL`, `JURY_FABLE_MODEL`, `JURY_OPUS_MODEL` change models; `JURY_CODEX_BIN` / `JURY_CLAUDE_BIN` change binaries. The `fable` and `opus` aliases intentionally track the locally installed Claude CLI's latest versions.
