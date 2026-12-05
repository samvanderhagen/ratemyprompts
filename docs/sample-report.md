# Your AI usage report

Generated 2026-12-05 11:38 by ratemyprompts 0.1.0, from 5 Claude Code sessions and 32 prompts (2026-11-02 → 2026-11-06).
Everything was computed locally. Excerpts are redacted, but review this file before sharing it.

**Overall: 3.2 / 5** across 8 scored dimensions.

| Dimension | Score | Source |
|---|---|---|
| Prompt clarity | ●●○○○ 2 | metrics (proxy; judge in v0.2) |
| Context management | ●●○○○ 2 | metrics |
| Task decomposition | ●●●○○ 3 | metrics (proxy; judge in v0.2) |
| Verification | ●●●●○ 4 | metrics |
| Steering | ●●●●○ 4 | metrics (+ judge in v0.2 for correction quality) |
| Tool fluency | ●●●○○ 3 | metrics |
| Safety habits | ●●●○○ 3 | metrics |
| Efficiency | ●●●●● 5 | metrics |
| Ownership | —  | practical mode (planned) |

## Top 3 habits to change

1. **Prompt clarity (2/5).** Open each session with goal + where the code is + constraints + what 'done' looks like. A 3-line opener saves 5 correction turns later.
2. **Context management (2/5).** Add a CLAUDE.md to every project you return to, point at files by path, and start a new session when the topic changes instead of stretching one session.
3. **Task decomposition (3/5).** For anything touching more than 2 files, start in plan mode (shift+tab) and approve the plan before code gets written.

## Details

### Prompt clarity: ●●○○○

- Median opening prompt: 10 words
- Openers under 8 words: 50%
- Openers stating a goal/constraint ('should', 'must', 'so that', 'deve'...): 25%
- Openers pointing at a file or path: 50%

*Tip:* Open each session with goal + where the code is + constraints + what 'done' looks like. A 3-line opener saves 5 correction turns later.

### Context management: ●●○○○

- Prompts that reference a file/path: 10%
- Working folders with a CLAUDE.md: 0%
- Sessions over 20 prompts or compacted: 20% (0 compactions)

*Tip:* Add a CLAUDE.md to every project you return to, point at files by path, and start a new session when the topic changes instead of stretching one session.

### Task decomposition: ●●●○○

- Sessions with code edits that used plan mode: 25%
- Median prompts per session: 2

*Tip:* For anything touching more than 2 files, start in plan mode (shift+tab) and approve the plan before code gets written.

### Verification: ●●●●○

- Sessions with edits: 4
- …that ran tests/build/lint or a browser check after the last edit: 75%
- …where you asked for testing/checking yourself: 50%

*Tip:* End every coding request with how to verify it: 'run the tests', 'open it in the browser and screenshot', 'show me the diff'. Don't accept 'done' without proof.

### Steering: ●●●●○

- Replies that are corrections ('no', 'I meant', 'não', 'na verdade'...): 7%
- Interruptions per session: 0.20

*Tip:* When you correct, say what was wrong AND what you want instead, in one message. Frequent corrections usually trace back to an underspecified opener.

### Tool fluency: ●●●○○

- Using: plan mode, subagents
- Not using: 3+ different slash commands, skills, hooks
- Slash commands you typed: init

*Tip:* Try one new feature per week from the 'not using' list.

### Safety habits: ●●●○○

- Prompts that look like they contain a secret: 1
- Sessions with permission bypass: 0
- Destructive shell commands run (rm -rf, force push, reset --hard…): 0; tool calls you rejected: 0

*Tip:* Keep keys in env vars or a password manager, never in the chat. Stay out of bypass-permissions mode on projects with real data.

### Efficiency: ●●●●●

- Recorded cost: $7.44 over 5 sessions (median $0.84/session)
- Active time: 1.1 h; output tokens: 13,200
- Abandoned sessions (1 prompt, nothing done): 20%

*Tip:* Cost alone isn't a skill signal; watch for abandoned sessions and very long ones that keep re-reading the same context.

### Ownership: —

- Can't be measured from logs. Planned: a practical mode with a short 'explain this change' quiz after each task.

*Tip:* After a big AI change, explain it back in two sentences before you commit it.

## Evidence

**Shortest opening prompts**

- `2026-11-04 s03-aban` — “hello?”
- `2026-11-03 s02-vagu` — “fix the cart”
- `2026-11-06 s05-long` — “Build a settings page in app/settings.tsx with a dark-mode toggle that persists, then check it in the browser.”

**Corrections you had to make**

- `2026-11-03 s02-vagu` — “no, I meant the discount, not tax”
- `2026-11-03 s02-vagu` — “na verdade é o cupom que está errado”

**Sessions that edited code without a check after the last edit (opening prompt)**

- `2026-11-03 s02-vagu` — “fix the cart”

## Limits

- Scores come from heuristics on logs and haven't been calibrated against human ratings yet.
- Logs show the chat, not your editor, so manual review and testing you did yourself is invisible.
- Correction detection keys on opening phrases (EN/PT) and misses polite or indirect corrections.
