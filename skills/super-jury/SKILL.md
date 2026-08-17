---
name: super-jury
description: Run an independent three-model jury using GPT-5.6 Sol through Codex plus Fable and Opus through Claude, then synthesize consensus, dissent, risks, and confidence. Use only when the user explicitly asks for "super jury", three judges, a multi-model vote, or independent Claude and Codex opinions on a hard decision, disputed answer, architecture choice, product tradeoff, or other problem.
---

# Super Jury

Ask the same neutral question independently of GPT-5.6 Sol, Claude Fable, and Claude Opus. The bundled runner launches all three in parallel and returns structured verdicts; the current agent acts only as the foreperson that compares them.

This workflow makes three model calls. Do not auto-run it for ordinary questions or imply that it is free.

## Run the jury

1. Turn the user's request into one self-contained problem statement. Preserve their constraints and relevant evidence. Include small code or document excerpts when needed because jurors cannot inspect the workspace.
2. Exclude secrets, credentials, private keys, `.env` values, and unrelated personal data. If those are essential, ask for a redacted version.
3. Use `scripts/super_jury.py` adjacent to this file. Pass the problem through stdin or an owner-readable temporary file, never by interpolating untrusted text into a shell command.
4. Run the script and capture stdout as JSON. Example with a safe file input:

   ```bash
   python3 /absolute/path/to/super-jury/scripts/super_jury.py \
     --problem-file /absolute/path/to/problem.txt
   ```

5. If `complete` is false, do not present the result as a jury verdict. Name the failed judge and error, preserve any successful opinions as incomplete evidence, and offer to retry the same model. Never silently substitute a model.
6. If all three succeed, synthesize the result yourself. Do not call a fourth model unless the user explicitly asks for an arbiter.

The runner starts jurors in an empty temporary working directory, puts the jury policy in trusted system/developer instructions, disables Claude tools and persistence, and keeps Codex ephemeral and read-only. Codex also receives an isolated home so global `AGENTS.md` guidance cannot contaminate its verdict; cached file auth is handed over through a one-read FIFO that immediately unlinks. Codex has no true no-tools CLI switch, so this is still not a filesystem confidentiality boundary. Put every fact the judges need in the problem statement and do not include sensitive paths.

## Present the verdict

Use this compact structure:

- **Jury answer:** the best-supported answer in plain language.
- **Vote:** unanimous, 2-1, or no stable majority. Do not force unlike answers into a vote.
- **Reasoning:** the strongest shared reasoning, with material assumptions.
- **Dissent:** the strongest disagreement or counterargument, even when unanimous.
- **Confidence:** a calibrated foreperson assessment, not a blind average.
- **Judge notes:** one concise line each for Sol, Fable, and Opus.

Separate facts from model judgment. Agreement among models is evidence, not proof, and the user's decision remains theirs.

## Defaults and overrides

The fixed default roster is:

- Sol: Codex model `gpt-5.6-sol`, effort `high`
- Fable: Claude model alias `fable`, effort `high`
- Opus: Claude model alias `opus`, effort `high`

The aliases intentionally follow the locally installed Claude CLI's latest Fable and Opus versions. Advanced users can override binaries, models, or effort with `SUPER_JURY_CODEX_BIN`, `SUPER_JURY_CLAUDE_BIN`, `SUPER_JURY_SOL_MODEL`, `SUPER_JURY_FABLE_MODEL`, `SUPER_JURY_OPUS_MODEL`, `SUPER_JURY_CODEX_EFFORT`, and `SUPER_JURY_CLAUDE_EFFORT`.

Use `python3 scripts/super_jury.py --dry-run` to verify resolution and exact commands without making model calls. Use `--help` for timeout, retry, size-limit, and optional Claude budget controls.
