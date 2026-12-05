# Your AI usage report

Generated 2026-12-05 12:32 by ratemyprompts 0.1.1, from 7 Claude Code sessions and 36 prompts (2026-11-02 → 2026-11-08).
Everything was computed locally. Excerpts are redacted, but review this file before sharing it.

**Overall: 3.5 / 5** across 8 scored dimensions.

| Dimension | Score | Source |
|---|---|---|
| Prompt clarity | ●●●○○ 3 | metrics (outcome proxy; being calibrated against blind ratings) |
| Context management | ●●○○○ 2 | metrics |
| Task decomposition | ●●●○○ 3 | metrics (proxy; judge in v0.2) |
| Verification | ●●●●● 5 | metrics |
| Steering | ●●●●○ 4 | metrics (+ judge in v0.2 for correction quality) |
| Tool fluency | ●●●○○ 3 | metrics |
| Safety habits | ●●●○○ 3 | metrics |
| Efficiency | ●●●●● 5 | metrics |
| Ownership | —  | practical mode (planned) |

## Recommendations

### 1. Rotate the keys you pasted, and stop pasting them

**Why:** 1 prompt(s) look like they contain a secret. It's now in your local logs.

**Do this:** Rotate those keys today. Put secrets in environment variables or a `.env` file the agent reads, never in the chat.

### 2. Make opening prompts actionable, not longer

**Why:** 29% of your opening prompts led to a clarifying question or a correction within 3 replies. Openers that named a target or a constraint needed it 0% of the time vs 67% for the rest.

**Do this:** Before sending, check that the prompt answers three things: what to change (file, test, function), what must not change, and how you'll know it's done. One line can do all three.

```
Fix the failing test in tests/cart.test.ts. Keep Cart's public API unchanged. Done when `npm test` passes.
```


## Details

### Prompt clarity: ●●●○○

- Opening prompts followed by a clarifying question or a correction within 3 replies: 29% (agent asked: 14%, you corrected: 14%; 7 openers)
- Openers naming a concrete target (file, `symbol`, error, line): 57%
- Openers stating a constraint or success criterion: 29%
- Your own data: specific openers needed follow-up 0% of the time (n=4), unspecific ones 67% (n=3)
- Median opener: 6 words (reported, not scored)

*Tip:* Make openers actionable, not longer: name the target, the constraint, and what done means. “Fix the failing test in tests/cart.test.ts; keep Cart's public API” is enough.

### Context management: ●●○○○

- Prompts that reference a file/path: 11%
- Working folders with a CLAUDE.md: 0%
- Sessions over 20 prompts or compacted: 14% (0 compactions)

*Tip:* Add a CLAUDE.md to every project you return to, point at files by path, and start a new session when the topic changes instead of stretching one session.

### Task decomposition: ●●●○○

- Sessions with code edits that used plan mode: 20%
- Median prompts per session: 2

*Tip:* For anything touching more than 2 files, start in plan mode (shift+tab) and approve the plan before code gets written.

### Verification: ●●●●●

- Sessions with edits: 5
- …that ran tests/build/lint or a browser check after the last edit: 80%
- …where you asked for testing/checking yourself: 60%

*Tip:* End every coding request with how to verify it: 'run the tests', 'open it in the browser and screenshot', 'show me the diff'. Don't accept 'done' without proof.

### Steering: ●●●●○

- Replies that are corrections ('no', 'I meant', 'não', 'na verdade'...): 7%
- Interruptions per session: 0.14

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

- Recorded cost: $7.96 over 7 sessions (median $0.55/session)
- Active time: 1.3 h; output tokens: 14,800
- Abandoned sessions (1 prompt, nothing done): 14%

*Tip:* Cost alone isn't a skill signal; watch for abandoned sessions and very long ones that keep re-reading the same context.

### Ownership: —

- Can't be measured from logs. Planned: a practical mode with a short 'explain this change' quiz after each task.

*Tip:* After a big AI change, explain it back in two sentences before you commit it.

## Evidence

**Opening prompts that needed a follow-up**

- `2026-11-03 s02-vagu` — “fix the cart” → then you wrote: “no, I meant the discount, not tax”
- `2026-11-08 s07-clar` — “update the docs” → agent had to ask first

**Corrections you had to make**

- `2026-11-03 s02-vagu` — “no, I meant the discount, not tax”
- `2026-11-03 s02-vagu` — “na verdade é o cupom que está errado”

**Sessions that edited code without a check after the last edit (opening prompt)**

- `2026-11-03 s02-vagu` — “fix the cart”

## Limits

- Scores come from heuristics on logs and haven't been calibrated against human ratings yet.
- Logs show the chat, not your editor, so manual review and testing you did yourself is invisible.
- Correction detection keys on opening phrases (EN/PT) and misses polite or indirect corrections.
- Prompt clarity is scored by what followed the prompt, never by its length. A follow-up can also come from a hard task, not a vague prompt.
