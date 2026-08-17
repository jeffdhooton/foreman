# 4. Memory and code intelligence

Engine: [`github.com/jeffdhooton/scry`](https://github.com/jeffdhooton/scry).

scry is a local daemon that pre-computes indexes across six domains and serves
them over a Unix socket and MCP. It does three distinct jobs in this system,
and it is worth keeping them apart:

1. **Code intelligence** — answering structural questions about a repository in
   milliseconds instead of thirty seconds of grepping.
2. **Rooms** — the coordination substrate a fleet runs on.
3. **Memory** — a global, cross-session graph of what happened before.

## 1. Code intelligence: the routing rule

The doctrine here is one sentence: **check the index before reaching for grep,
git, or reading files to understand structure.**

The routing rule that lives in the global agent instructions:

| Question | Tool |
|---|---|
| "what is this codebase?" | `scry_graph_report` — god nodes, communities, cross-domain edges |
| "where is X used / defined?" | `scry_refs` / `scry_defs` |
| "what calls X / what does X call?" | `scry_callers` / `scry_callees` |
| "what implements this interface?" | `scry_impls` |
| "is this tested?" | `scry_tests` |
| "who wrote this / why / what changed?" | `scry_blame`, `scry_history`, `scry_intent` |
| "what changes together / where are the hotspots?" | `scry_cochange`, `scry_hotspots` |
| "how does X connect to Y?" | `scry_graph_path` |
| "what tables and columns exist?" | `scry_describe`, `scry_relations`, `scry_enums` |

Fall back to grep and file reads for what an index genuinely cannot answer:
strings inside comments and error messages, TODO hunting, regex over content,
and any repository that is not indexed.

**Why this is doctrine rather than a convenience.** An agent's context window
is the scarce resource in every one of these flows. A structural question
answered by an index costs one tool call and a few lines; the same question
answered by exploration costs a dozen file reads that then sit in context for
the rest of the run, crowding out the actual work. In a fleet, that cost is
paid N times in parallel.

## 2. Rooms: the coordination substrate

A **room** is a task board plus a message channel, served by the daemon,
reachable by every engine through its own MCP configuration. This is what makes
a fleet a team rather than N independent runs.

Properties that matter, each of which was learned by not having it:

- **Rooms are addressable and enumerable.** `room.get(run_id)` and a room list
  had to be added natively; their absence bit three separate flows — the
  viewer, a wave relaunch, and mid-run monitoring — before manifest files
  papered over it.
- **Messages carry citable identity.** Reviewers had begun hand-citing "seq 24"
  and "at seq 8 you accepted" because posts did not return an addressable id.
  Agents invented structural citation because the protocol lacked it, which is
  usually the strongest possible argument for adding something. `reply_to` is
  now first-class.
- **Verdicts are structured, not prose.** APPROVED/CHANGES, severities and PR
  links all lived in free text, and the closing ceremony regex-harvested PRs out
  of it. They are fields now.
- **The channel outlives the run.** After a room closes, the transcript remains
  readable forever and feeds the memory graph. The fleet report embeds the full
  transcript: contracts negotiated, reviews, handoffs.

The room's design is also the reason
[invariant 19](invariants.md#19-hand-artifacts-between-agents-as-files-not-messages)
is phrased the way it is. A room gives every worker a distinct identity, every
task an id, and every message a sequence number, all persisted by a daemon —
so messaging works. Ad-hoc subagent fan-out has none of those properties, so it
gets files instead.

## 3. Memory: the cross-session graph

The memory domain is a **global** (not per-repository) episodic graph built
from past agent transcripts: entities — projects, machines, people, decisions —
carrying time-stamped facts with provenance.

What it is for: resolving a referent that the current session has never been
told about. "Set this up on the mini" is unanswerable from a repository; it is
answerable from memory.

Doctrine around it:

- **Recall before assuming.** When a project, machine, service or past decision
  is named that the conversation has not defined, query memory first. This is
  the same instinct as
  [invariant 20](invariants.md#20-verify-a-referent-before-spending-fan-out-on-it):
  establish the referent before spending anything on it.
- **Store durable facts as facts.** Deploys, choices made, lasting preferences
  go into the graph rather than into prose that the next session will not read.
  This replaces hand-editing memory markdown, which decays exactly as fast as
  it is written.
- **It is opt-in and dormant by default.** Extraction needs an API key;
  with none set, every memory command reports dormancy and exits 0 — nothing is
  extracted and nothing is billed. Extraction defaults to a cheap provider on
  purpose, because the sweep runs unattended over every transcript on the
  machine.
- **Dormancy must be loud.** It once went silent when an environment key was
  lost across a daemon restart, and a fact was dropped entirely to
  `extract: invalid JSON after retry`. Silent dormancy in a memory system is
  indistinguishable from having nothing to remember.

## The composition

```
        scry daemon
        ├── code / git / schema / http indexes ──> every agent, every session
        ├── rooms ───────────────────────────────> fleet coordination
        └── memory graph ────────────────────────> cross-session referents
                ^
                └── fed by past sessions and fleet transcripts
```

The loop consumes the first, the fleet runs on the second, and the third is
what makes a session started tomorrow able to pick up a thread from tonight.

> Written against scry `main` @ `001ce1e`. See [engines.md](../engines.md).
