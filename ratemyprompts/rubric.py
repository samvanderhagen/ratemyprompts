"""Turn metrics into 1–5 scores. Thresholds are first guesses, to be calibrated
against hand-scored sessions. Each score returns the reasons behind it."""
from __future__ import annotations

from dataclasses import dataclass

from .metrics import Aggregate


@dataclass
class Score:
    key: str
    name: str
    score: int | None  # None = not scored yet
    reasons: list[str]
    tip: str
    source: str = "metrics"


def _clamp(x: float) -> int:
    return max(1, min(5, round(x)))


def _bucket(x: float, cuts: tuple[float, float, float, float]) -> int:
    """1 + number of cuts that x reaches (higher is better)."""
    return 1 + sum(x >= c for c in cuts)


def pct(x: float) -> str:
    return f"{x * 100:.0f}%"


def score_all(a: Aggregate) -> list[Score]:
    v = a.values
    out: list[Score] = []

    # Scored on outcome: did the agent have enough to act? Length is never scored;
    # "Fix the failing test in X; preserve Y" can beat a 200-word prompt.
    fr = v["opener_followup_rate"]
    s = None if not v["openers_evaluated"] else 5 if fr < 0.10 else 4 if fr < 0.20 else 3 if fr < 0.30 else 2 if fr < 0.45 else 1
    reasons = [
        f"Opening prompts followed by a clarifying question or a correction within 3 replies: {pct(fr)} "
        f"(agent asked: {pct(v['opener_asked_rate'])}, you corrected: {pct(v['opener_corrected_rate'])}; "
        f"{v['openers_evaluated']:.0f} openers)",
        f"Openers naming a concrete target (file, `symbol`, error, line): {pct(v['opener_target_share'])}",
        f"Openers stating a constraint or success criterion: {pct(v['opener_constraint_share'])}",
    ]
    if v["followup_specific_n"] >= 3 and v["followup_unspecific_n"] >= 3:
        reasons.append(
            f"Your own data: specific openers needed follow-up {pct(v['followup_specific_rate'])} of the time "
            f"(n={v['followup_specific_n']:.0f}), unspecific ones {pct(v['followup_unspecific_rate'])} "
            f"(n={v['followup_unspecific_n']:.0f})")
    if v["followup_short_n"] >= 3 and v["followup_long_n"] >= 3:
        reasons.append(
            f"Length check (not scored): openers ≤15 words needed follow-up {pct(v['followup_short_rate'])} "
            f"(n={v['followup_short_n']:.0f}), openers >40 words {pct(v['followup_long_rate'])} "
            f"(n={v['followup_long_n']:.0f}). Run the blind calibration before reading much into this.")
    reasons.append(f"Median opener: {v['opener_words_median']:.0f} words (reported, not scored)")
    out.append(Score(
        "clarity", "Prompt clarity", s, reasons,
        "Make openers actionable, not longer: name the target, the constraint, and what done means. "
        "“Fix the failing test in tests/cart.test.ts; keep Cart's public API” is enough.",
        "metrics (outcome proxy; being calibrated against blind ratings)",
    ))

    pts = 1 + (v["prompt_file_ref_share"] >= 0.15) + (v["prompt_file_ref_share"] >= 0.3) \
        + (v["claude_md_share"] >= 0.5) + (v["long_session_share"] <= 0.2)
    out.append(Score(
        "context", "Context management", _clamp(pts),
        [f"Prompts that reference a file/path: {pct(v['prompt_file_ref_share'])}",
         f"Working folders with a CLAUDE.md: {pct(v['claude_md_share'])}",
         f"Sessions over 20 prompts or compacted: {pct(v['long_session_share'])} ({v['compactions']:.0f} compactions)"],
        "Add a CLAUDE.md to every project you return to, point at files by path, and start a "
        "new session when the topic changes instead of stretching one session.",
    ))

    pts = 1 + _bucket(v["plan_mode_share_edit_sessions"], (0.05, 0.15, 0.3, 0.5)) * 0.6 \
        + (3 <= v["prompts_per_session_median"] <= 20) * 1.4
    out.append(Score(
        "decomposition", "Task decomposition", _clamp(pts),
        [f"Sessions with code edits that used plan mode: {pct(v['plan_mode_share_edit_sessions'])}",
         f"Median prompts per session: {v['prompts_per_session_median']:.0f}"],
        "For anything touching more than 2 files, start in plan mode (shift+tab) and approve "
        "the plan before code gets written.",
        "metrics (proxy; judge in v0.2)",
    ))

    s = _bucket(v["verified_after_edit_share"], (0.2, 0.4, 0.6, 0.8)) if v["edit_sessions"] else None
    out.append(Score(
        "verification", "Verification", s,
        [f"Sessions with edits: {v['edit_sessions']:.0f}",
         f"…that ran tests/build/lint or a browser check after the last edit: {pct(v['verified_after_edit_share'])}",
         f"…where you asked for testing/checking yourself: {pct(v['asks_for_verification_share'])}"],
        "End every coding request with how to verify it: 'run the tests', 'open it in the "
        "browser and screenshot', 'show me the diff'. Don't accept 'done' without proof.",
    ))

    cr = v["correction_rate"]
    s = 5 if cr < 0.05 else 4 if cr < 0.10 else 3 if cr < 0.20 else 2 if cr < 0.30 else 1
    out.append(Score(
        "steering", "Steering", s,
        [f"Replies that are corrections ('no', 'I meant', 'não', 'na verdade'...): {pct(cr)}",
         f"Interruptions per session: {v['interrupts_per_session']:.2f}"],
        "When you correct, say what was wrong AND what you want instead, in one message. "
        "Frequent corrections usually trace back to an underspecified opener.",
        "metrics (+ judge in v0.2 for correction quality)",
    ))

    used = {
        "3+ different slash commands": v["distinct_slash_commands"] >= 3,
        "plan mode": v["plan_mode_share"] > 0,
        "subagents": v["subagent_calls"] > 0,
        "skills": v["skill_calls"] > 0,
        "hooks": v["hooks_used"] > 0,
    }
    out.append(Score(
        "fluency", "Tool fluency", _clamp(1 + 0.8 * sum(used.values())),
        [f"Using: {', '.join(k for k, ok in used.items() if ok) or 'none'}",
         f"Not using: {', '.join(k for k, ok in used.items() if not ok) or 'none'}",
         f"Slash commands you typed: {', '.join(list(a.slash_commands)[:10]) or 'none'}"],
        "Try one new feature per week from the 'not using' list.",
    ))

    s = 5 - 2 * (v["secrets_in_prompts"] > 0) - 2 * (v["bypass_sessions"] > 0) \
        - (v["destructive_cmds"] > 0 and v["manual_rejections"] == 0)
    out.append(Score(
        "safety", "Safety habits", _clamp(s),
        [f"Prompts that look like they contain a secret: {v['secrets_in_prompts']:.0f}",
         f"Sessions with permission bypass: {v['bypass_sessions']:.0f}",
         f"Destructive shell commands run (rm -rf, force push, reset --hard…): {v['destructive_cmds']:.0f}; "
         f"tool calls you rejected: {v['manual_rejections']:.0f}"],
        "Keep keys in env vars or a password manager, never in the chat. Stay out of "
        "bypass-permissions mode on projects with real data.",
    ))

    s = 5 - (v["abandoned_share"] > 0.2) - (v["abandoned_share"] > 0.35) \
        - (v["long_session_share"] > 0.25) - (v["prompts_per_session_median"] > 25)
    out.append(Score(
        "efficiency", "Efficiency", _clamp(s),
        [f"Recorded cost: ${v['cost_total_usd']:.2f} over {v['sessions_with_cost']:.0f} sessions "
         f"(median ${v['cost_median_usd']:.2f}/session)",
         f"Active time: {v['active_hours']:.1f} h; output tokens: {v['output_tokens']:,.0f}",
         f"Abandoned sessions (1 prompt, nothing done): {pct(v['abandoned_share'])}"],
        "Cost alone isn't a skill signal; watch for abandoned sessions and very long ones "
        "that keep re-reading the same context.",
    ))

    out.append(Score(
        "ownership", "Ownership", None,
        ["Can't be measured from logs. Planned: a practical mode with a short "
         "'explain this change' quiz after each task."],
        "After a big AI change, explain it back in two sentences before you commit it.",
        "practical mode (planned)",
    ))
    return out
