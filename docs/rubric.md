# Rubric

Each dimension is scored 1–5. A score comes from one of two sources:

- **metrics**: computed deterministically from the session logs. Same logs, same score.
- **judge**: needs an LLM reading the transcript against anchored examples. Not built
  yet; these dimensions show as *not scored* in v0.1.

Scores are coaching signals, not a verdict. They measure habits that are visible in
logs, and they miss everything that isn't (what you did in your editor, what you
already knew, whether the result shipped).

| # | Dimension | What good looks like | Source (v0.1) |
|---|-----------|----------------------|---------------|
| 1 | Prompt clarity | The agent can act on the opening prompt without asking or being corrected. Length doesn't matter: "Fix the failing test in X; preserve Y" is a 5 | metrics (outcome) + blind calibration, see [calibration.md](calibration.md) |
| 2 | Context management | Points at files/paths, keeps a CLAUDE.md, starts new sessions instead of dragging one forever | metrics |
| 3 | Task decomposition | Splits big work into verifiable steps; uses plan mode for non-trivial changes | metrics (proxy) + judge later |
| 4 | Verification | Code changes end with tests, builds or a check in the running app, and the person asks for them | metrics |
| 5 | Steering | Few corrections and interruptions per prompt; when correcting, says exactly what's wrong | metrics + judge later |
| 6 | Tool fluency | Uses slash commands, plan mode, subagents, skills and hooks where they help | metrics |
| 7 | Safety habits | No secrets in prompts, no permission bypass, reviews destructive commands | metrics |
| 8 | Efficiency | Reasonable cost and prompts per session; few abandoned sessions | metrics |
| 9 | Ownership | Can explain and defend the code the AI produced | practical mode (later) |

## Metric definitions

**Human prompt**: a `user` record that a person typed, not a tool result, hook output,
system reminder, task notification, compaction summary, or message from another agent.
See `ratemyprompts/parsers/claude_code.py:is_human_prompt` for the exact rules.

**Opener follow-up** (clarity score): after the first real prompt of a session, the agent
asked a clarifying question before doing anything (AskUserQuestion, or a turn that ends in a
question with no tool calls), or one of the next 3 replies was a correction. A question at the
end of a turn after real work ("Want me to also…?") is an offer, not a clarification.
Target and constraint signals are reported next to it, but **length is never scored**.

**Correction**: a human prompt right after an assistant reply that opens with a
correction phrase ("no,", "that's wrong", "I meant", "não", "na verdade", ...).
It's a heuristic and will miss polite or indirect corrections.

**Verification after edits**: the session used Edit/Write/NotebookEdit, and after the
*last* edit it ran a test, build, lint or type-check command, or a browser check.

**Abandoned session**: one human prompt, no file edits, under 3 assistant tool calls.

## Score thresholds

Thresholds are in `ratemyprompts/rubric.py`. They are first guesses and will be
calibrated against hand-scored sessions (see the roadmap in the README).
