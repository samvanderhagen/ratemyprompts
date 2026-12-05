"""Recommendations triggered by specific findings in the person's own data.

Each rule fires only when its metric shows a gap, says why with the person's numbers,
and gives one action plus an example. No finding, no advice.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .metrics import Aggregate
from .rubric import pct


@dataclass
class Recommendation:
    title: str
    why: str  # the finding, with numbers
    action: str  # what to do, concretely
    example: str = ""  # a prompt, command or snippet
    weight: float = 0.0  # how big the gap is; higher comes first


def recommend(a: Aggregate) -> list[Recommendation]:
    v = a.values
    out: list[Recommendation] = []

    if v["openers_evaluated"] >= 3 and v["opener_followup_rate"] >= 0.2:
        why = (f"{pct(v['opener_followup_rate'])} of your opening prompts led to a clarifying question "
               f"or a correction within 3 replies.")
        if v["followup_specific_n"] >= 3 and v["followup_unspecific_n"] >= 3 and \
                v["followup_unspecific_rate"] > v["followup_specific_rate"]:
            why += (f" Openers that named a target or a constraint needed it {pct(v['followup_specific_rate'])} "
                    f"of the time vs {pct(v['followup_unspecific_rate'])} for the rest.")
        out.append(Recommendation(
            "Make opening prompts actionable, not longer",
            why,
            "Before sending, check that the prompt answers three things: what to change (file, test, function), "
            "what must not change, and how you'll know it's done. One line can do all three.",
            "Fix the failing test in tests/cart.test.ts. Keep Cart's public API unchanged. Done when `npm test` passes.",
            weight=v["opener_followup_rate"] * 3,
        ))

    if a.cwds_without_claude_md:
        names = ", ".join(f"`{Path(c).name}`" for c in a.cwds_without_claude_md[:5])
        out.append(Recommendation(
            "Give your recurring projects a CLAUDE.md",
            f"You returned to {len(a.cwds_without_claude_md)} folder(s) at least twice without one: {names}. "
            "Each new session there starts from zero.",
            "Run `/init` once in each, then add the build and test commands and 2–3 conventions the agent keeps getting wrong.",
            "## Commands\n- test: `npm test`\n- build: `npm run build`\n## Conventions\n- Use pnpm, never npm install",
            weight=1.5 + 0.2 * len(a.cwds_without_claude_md),
        ))

    if v["edit_sessions"] >= 2 and v["plan_mode_share_edit_sessions"] < 0.2:
        out.append(Recommendation(
            "Use plan mode for changes that touch several files",
            f"Plan mode was on in {pct(v['plan_mode_share_edit_sessions'])} of your {v['edit_sessions']:.0f} "
            "sessions that changed code.",
            "Press shift+tab until the mode reads “plan”, describe the change, and approve or correct the plan "
            "before any file is touched. Mistakes are cheaper to fix in the plan than in the diff.",
            weight=1.2 + (0.2 - v["plan_mode_share_edit_sessions"]) * 5,
        ))

    if v["edit_sessions"] >= 2 and v["verified_after_edit_share"] < 0.6:
        out.append(Recommendation(
            "Ask for proof, not “done”",
            f"Only {pct(v['verified_after_edit_share'])} of your code-changing sessions ran a test, build or "
            f"browser check after the last edit, and you asked for one in {pct(v['asks_for_verification_share'])}.",
            "End coding requests with how to verify the result. Once that works, make it automatic with a Stop "
            "hook in `.claude/settings.json` that runs your test command.",
            "…then run `npm test` and show me the output. If anything fails, fix it before you stop.",
            weight=(0.6 - v["verified_after_edit_share"]) * 4,
        ))

    if v["prompt_file_ref_share"] < 0.1 and v["prompts"] >= 20:
        out.append(Recommendation(
            "Point at files instead of describing them",
            f"Only {pct(v['prompt_file_ref_share'])} of your prompts reference a file or path.",
            "Type `@` and pick the file. The agent then reads the right file instead of searching for it, "
            "which saves time and tokens and avoids edits to the wrong file.",
            "@src/cart.ts the discount is applied twice when a coupon and a sale overlap",
            weight=0.9,
        ))

    if v["long_session_share"] > 0.2:
        out.append(Recommendation(
            "Start a fresh session per task",
            f"{pct(v['long_session_share'])} of your sessions ran past 20 prompts or hit compaction "
            f"({v['compactions']:.0f} compactions). Old context crowds out the new task.",
            "When the topic changes, use `/clear` or open a new session, and paste a 2-line summary of what carries over.",
            weight=(v["long_session_share"] - 0.2) * 4 + 0.5,
        ))

    if v["correction_rate"] >= 0.1:
        out.append(Recommendation(
            "Correct with “what’s wrong + what instead”",
            f"{pct(v['correction_rate'])} of your replies to the agent are corrections.",
            "Say what was wrong and what you want instead in one message, so the next attempt has new information.",
            "Not the tax logic. The bug is in applyCoupon(): the sale price is discounted again. Apply only the larger discount.",
            weight=v["correction_rate"] * 4,
        ))

    if v["secrets_in_prompts"]:
        out.append(Recommendation(
            "Rotate the keys you pasted, and stop pasting them",
            f"{v['secrets_in_prompts']:.0f} prompt(s) look like they contain a secret. It's now in your local logs.",
            "Rotate those keys today. Put secrets in environment variables or a `.env` file the agent reads, never in the chat.",
            weight=5,
        ))

    if v["bypass_sessions"]:
        out.append(Recommendation(
            "Drop permission bypass on real projects",
            f"{v['bypass_sessions']:.0f} session(s) ran with all permission checks off.",
            "Use auto mode or allowlist the specific commands you trust instead.",
            weight=3,
        ))

    if v["destructive_cmds"] and not v["manual_rejections"]:
        out.append(Recommendation(
            "Put guardrails on destructive commands",
            f"{v['destructive_cmds']:.0f} destructive command(s) ran (rm -rf, force push, reset --hard…) "
            "and you never rejected a tool call.",
            "Add deny rules for the commands you never want run unattended.",
            '"permissions": { "deny": ["Bash(git push --force:*)", "Bash(git reset --hard:*)"] }',
            weight=1.0,
        ))

    if v["subagent_calls"] == 0 and v["sessions"] >= 10:
        out.append(Recommendation(
            "Use subagents for wide searches",
            "No session delegated work to a subagent.",
            "For “find every place that…” or research questions, ask for a subagent so the main session's "
            "context stays clean.",
            "Use a subagent to find every call site of applyDiscount and report back a list.",
            weight=0.4,
        ))

    if v["abandoned_share"] > 0.2:
        out.append(Recommendation(
            "Fewer dead-end sessions",
            f"{pct(v['abandoned_share'])} of your sessions ended after one prompt with nothing done.",
            "If you're only checking something, ask it in a session you already have open; open a new one when you have a task.",
            weight=(v["abandoned_share"] - 0.2) * 3,
        ))

    return sorted(out, key=lambda r: -r.weight)
