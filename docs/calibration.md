# Calibrating prompt clarity

## The problem this protocol guards against

An easy clarity metric is prompt length, and it's wrong. "Fix the failing test in
`cart.test.ts`; preserve the public API" is clearer than most 200-word prompts. A tool that
rewards length teaches people to pad their prompts without making them better.
*(This point was raised by a commenter on the launch post. Thanks.)*

So v0.1.1 changed the score:

- **Scored:** what happened after the opening prompt. Did the agent have to ask a clarifying
  question before acting, or did you have to correct it within the next 3 replies?
- **Shown, not scored:** whether the opener names a concrete target (file, `symbol`, error,
  line) and whether it states a constraint or a success criterion.
- **Reported only:** length. It never contributes to the score.

Follow-up is still a proxy. A hard task can need clarification even after a perfect prompt,
which is why the score has to be checked against human judgment.

## Protocol

1. **Export a blind sample.**
   ```bash
   python -m ratemyprompts sample -n 30
   ```
   This writes `calibration/rate-me.csv` (prompt + project name only) and
   `calibration/key.csv` (the hidden metrics and outcome). `calibration/` is gitignored
   because it contains real prompts.

2. **Rate without seeing any score.** For each row, a reviewer answers one question:

   > Reading only this prompt and the project name, did the agent have enough information to act?
   > **2** = yes, it could start right away · **1** = partly, it would have to guess or ask · **0** = no

   Reviewers must not see the heuristic score, the prompt's length bucket, or what happened
   next. A second reviewer fills `rating_2` independently.

3. **Compare.**
   ```bash
   python -m ratemyprompts calibrate
   ```
   The output shows:
   - Spearman ρ between the blind rating and each signal: length, target, constraint,
     specificity, and *no follow-up needed*
   - the follow-up rate for prompts rated 0, 1 and 2
   - Cohen's κ between the two reviewers

## Decision rules

- A signal stays in the score only if it tracks the blind rating (ρ clearly above 0).
- **If length correlates and specificity doesn't, the rubric is rewarding padding.** Change it.
- If reviewers disagree (κ < 0.6), sharpen the question before trusting any correlation.
- If prompts rated 2 need follow-up as often as prompts rated 0, the follow-up outcome
  isn't measuring clarity in that project (the tasks may just be hard). Report it per project.

## Known limits

- Reviewers see only the prompt, but the agent also saw CLAUDE.md, earlier sessions and the
  code itself. A terse prompt can be enough in a project with good context.
- Corrections are detected from opening phrases (EN/PT), so polite redirections are missed.
- One person rating their own prompts is biased. Use a second reviewer when you can.
