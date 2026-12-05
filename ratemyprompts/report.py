"""Render a Markdown report. Prompt excerpts are redacted before they are written."""
from __future__ import annotations

from datetime import datetime

from . import __version__
from .metrics import Aggregate
from .recommend import Recommendation
from .redact import redact
from .rubric import Score


def _bar(score: int | None) -> str:
    return "—" if score is None else "●" * score + "○" * (5 - score)


def render(a: Aggregate, scores: list[Score], recs: list[Recommendation] | None = None) -> str:
    v = a.values
    starts = [m.session.start for m in a.sessions if m.session.start]
    span = f"{min(starts):%Y-%m-%d} → {max(starts):%Y-%m-%d}" if starts else "n/a"
    scored = [s for s in scores if s.score is not None]
    overall = sum(s.score for s in scored) / len(scored) if scored else 0

    lines = [
        "# Your AI usage report",
        "",
        f"Generated {datetime.now():%Y-%m-%d %H:%M} by ratemyprompts {__version__}, from "
        f"{v['sessions']:.0f} Claude Code sessions and {v['prompts']:.0f} prompts ({span}).",
        "Everything was computed locally. Excerpts are redacted, but review this file before sharing it.",
        "",
        f"**Overall: {overall:.1f} / 5** across {len(scored)} scored dimensions.",
        "",
        "| Dimension | Score | Source |",
        "|---|---|---|",
    ]
    lines += [f"| {s.name} | {_bar(s.score)} {s.score or ''} | {s.source} |" for s in scores]

    recs = recs or []
    lines += ["", "## Recommendations", ""]
    if not recs:
        lines.append("No clear gaps found in your logs. Nice.")
    for i, r in enumerate(recs[:6], 1):
        lines += [f"### {i}. {r.title}", "", f"**Why:** {redact(r.why, 600)}", "", f"**Do this:** {r.action}", ""]
        if r.example:
            lines += ["```", r.example, "```", ""]
    if len(recs) > 6:
        lines += ["**Also worth a look:** " + "; ".join(r.title for r in recs[6:]), ""]

    lines += ["", "## Details", ""]
    for s in scores:
        lines += [f"### {s.name}: {_bar(s.score)}", ""]
        lines += [f"- {r}" for r in s.reasons]
        lines += ["", f"*Tip:* {s.tip}", ""]

    lines += ["## Evidence", ""]
    sections = {
        "followup_openers": "Opening prompts that needed a follow-up",
        "corrections": "Corrections you had to make",
        "unverified_edits": "Sessions that edited code without a check after the last edit (opening prompt)",
    }
    for key, title in sections.items():
        items = a.examples.get(key) or []
        if not items:
            continue
        lines += [f"**{title}**", ""]
        for sess, text, *note in items:
            when = f"{sess.start:%Y-%m-%d}" if sess.start else "?"
            extra = f" → {redact(note[0], 160)}" if note else ""
            lines.append(f"- `{when} {sess.session_id[:8]}` — “{redact(text)}”{extra}")
        lines.append("")

    lines += [
        "## Limits",
        "",
        "- Scores come from heuristics on logs and haven't been calibrated against human ratings yet.",
        "- Logs show the chat, not your editor, so manual review and testing you did yourself is invisible.",
        "- Correction detection keys on opening phrases (EN/PT) and misses polite or indirect corrections.",
        "- Prompt clarity is scored by what followed the prompt, never by its length. A follow-up can also come from a hard task, not a vague prompt.",
        "",
    ]
    return "\n".join(lines)
