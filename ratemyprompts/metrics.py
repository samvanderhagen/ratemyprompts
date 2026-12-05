"""Deterministic metrics computed from parsed sessions. No network, no LLM."""
from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field
from pathlib import Path

from .parsers.claude_code import HumanPrompt, Session

EDIT_TOOLS = {"Edit", "Write", "NotebookEdit", "MultiEdit"}
# Only edits to code need a test/build check; notes and docs don't.
CODE_EXT = re.compile(
    r"\.(py|ipynb|ts|tsx|js|jsx|mjs|cjs|vue|svelte|html|css|scss|rs|go|kt|kts|java|swift|c|cc|cpp|h|"
    r"rb|php|lua|sh|sql|gradle)$",
    re.I,
)


def is_code_edit(t) -> bool:
    return t.name in EDIT_TOOLS and bool(CODE_EXT.search(t.path))
VERIFY_CMD = re.compile(
    r"\b(pytest|unittest|npm (run )?(test|build|lint|typecheck)|pnpm (test|build|lint)|"
    r"yarn (test|build|lint)|bun test|vitest|jest|tsc\b|eslint|ruff|mypy|cargo (test|build|check|clippy)|"
    r"go (test|build|vet)|make( test| check)?$|gradle\w* (test|build|assemble)|expo (doctor|export)|"
    r"node --test|python3? -m (pytest|unittest|py_compile))",
    re.M,
)
VERIFY_TOOL_PREFIXES = ("mcp__Claude_Browser__", "mcp__claude-in-chrome__", "mcp__terminal__read")
PLAN_TOOLS = {"EnterPlanMode", "ExitPlanMode"}

CORRECTION = re.compile(
    r"^\s*(no\b|nope|not (what|that)|that'?s (wrong|not)|wrong|actually\b|i (meant|mean|said|asked)\b|"
    r"you (forgot|missed|didn'?t)|stop\b|undo|revert|why did you|"
    r"n[ãa]o\b|errado|na verdade|eu (quis|falei|pedi)|voc[eê] (esqueceu|n[ãa]o)|pare\b|desfa[çz])",
    re.I,
)
FILE_REF = re.compile(r"(@[\w./-]+|[\w./-]+\.(py|ts|tsx|js|jsx|json|md|lua|rs|go|kt|java|sql|toml|yaml|yml|sh|css|html)\b|~/|/home/|\bsrc/)")
DONE_CRITERIA = re.compile(
    r"\b(should|must|so that|until|make sure|expected|acceptance|done when|tests? pass|"
    r"deve|precisa|para que|at[ée] que|garant[ae]|esperado)\b",
    re.I,
)
SECRET = re.compile(
    r"(sk-ant-[\w-]{10,}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_\w{20,}|AKIA[0-9A-Z]{16}|"
    r"AIza[0-9A-Za-z_-]{30,}|xox[abp]-[\w-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
    r"\b(password|passwd|senha|api[_-]?key|secret)\s*[:=]\s*\S{6,})",
    re.I,
)
# Specificity signals: they don't depend on length. "Fix the failing test in X; preserve Y" has both.
TARGET = re.compile(
    FILE_REF.pattern + r"|`[^`]+`|\b(traceback|stack ?trace|exception|error:|line \d+|issue #?\d+|PR #?\d+)",
    re.I,
)
CONSTRAINT = re.compile(
    r"\b(preserve|keep|don'?t|do not|without|only|never|avoid|instead of|unchanged|"
    r"mantenha|manter|sem|apenas|somente|evite|n[ãa]o (mude|altere|mexa|quebre))\b",
    re.I,
)
DESTRUCTIVE = re.compile(r"(rm -rf|git push (-f|--force)|git reset --hard|git clean -f|DROP TABLE|mkfs|dd if=)", re.I)


@dataclass
class OpenerOutcome:
    """What followed the first real prompt of a session, within its next 3 replies."""
    prompt: HumanPrompt
    asked: bool  # the agent had to ask before acting
    corrected: HumanPrompt | None  # the person had to correct course

    @property
    def needed_followup(self) -> bool:
        return self.asked or self.corrected is not None


def specific(text: str) -> tuple[bool, bool]:
    """(names a concrete target, states a constraint or success criterion)"""
    return bool(TARGET.search(text)), bool(CONSTRAINT.search(text) or DONE_CRITERIA.search(text))


def opener_outcome(s: Session) -> OpenerOutcome | None:
    for i, p in enumerate(s.prompts):
        if slash_name(p):
            continue
        if not (p.reply_text or p.reply_tools):
            return None
        # A question that ends a turn after real work is usually an offer ("Want me to…?"),
        # so only count questions asked before the agent did anything.
        asked = "AskUserQuestion" in p.reply_tools or (
            p.reply_text.rstrip().endswith("?") and not p.reply_tools
        )
        corrected = next((q for q in s.prompts[i + 1 : i + 4] if CORRECTION.search(q.text)), None)
        return OpenerOutcome(p, asked, corrected)
    return None


def words(text: str) -> int:
    return len(text.split())


def slash_name(p: HumanPrompt) -> str | None:
    if p.slash_command:
        return p.slash_command
    m = re.match(r"^/([\w:.-]+)", p.text)
    return m.group(1) if m else None


@dataclass
class SessionMetrics:
    session: Session
    n_prompts: int
    first_prompt_words: int
    corrections: list[HumanPrompt]
    edited: bool
    verified_after_edit: bool
    used_plan_mode: bool
    is_abandoned: bool
    secrets_in_prompts: int
    destructive_cmds: list[str]
    opener: OpenerOutcome | None = None


@dataclass
class Aggregate:
    sessions: list[SessionMetrics] = field(default_factory=list)
    values: dict[str, float] = field(default_factory=dict)
    slash_commands: dict[str, int] = field(default_factory=dict)
    examples: dict[str, list[tuple]] = field(default_factory=dict)  # (session, text[, note])
    cwds_without_claude_md: list[str] = field(default_factory=list)


def session_metrics(s: Session) -> SessionMetrics:
    # Only replies to the assistant can be corrections; the first prompt never is.
    corrections = [p for p in s.prompts if p.after_assistant and CORRECTION.search(p.text)]
    edit_idx = [i for i, t in enumerate(s.tools) if is_code_edit(t)]
    edited = bool(edit_idx)
    verified = False
    if edited:
        after = s.tools[edit_idx[-1] + 1 :]
        verified = any(
            (t.name == "Bash" and VERIFY_CMD.search(t.command))
            or t.name.startswith(VERIFY_TOOL_PREFIXES)
            for t in after
        )
    first = s.prompts[0].text if s.prompts else ""
    return SessionMetrics(
        session=s,
        n_prompts=len(s.prompts),
        first_prompt_words=words(first),
        corrections=corrections,
        edited=edited,
        verified_after_edit=verified,
        used_plan_mode="plan" in s.permission_modes or any(t.name in PLAN_TOOLS for t in s.tools),
        is_abandoned=len(s.prompts) == 1 and not any(t.name in EDIT_TOOLS for t in s.tools) and len(s.tools) < 3,
        secrets_in_prompts=sum(1 for p in s.prompts if SECRET.search(p.text)),
        destructive_cmds=[t.command for t in s.tools if t.name == "Bash" and DESTRUCTIVE.search(t.command)],
        opener=opener_outcome(s),
    )


def _throwaway(cwd: str) -> bool:
    """Home, temp and app scratch folders aren't projects you'd write a CLAUDE.md for."""
    p = Path(cwd)
    return p == Path.home() or "/tmp" in cwd or "/scratch" in cwd or str(p).startswith(str(Path.home() / ".config"))


def _ratio(n: float, d: float) -> float:
    return n / d if d else 0.0


def aggregate(sessions: list[Session]) -> Aggregate:
    ms = [session_metrics(s) for s in sessions]
    agg = Aggregate(sessions=ms)
    if not ms:
        return agg
    prompts = [p for s in sessions for p in s.prompts]
    real_prompts = [p for p in prompts if not slash_name(p)]
    openers = [s.prompts[0] for s in sessions if s.prompts and not slash_name(s.prompts[0])]
    replies = [p for p in prompts if p.after_assistant]
    edited = [m for m in ms if m.edited]
    tool_names = [t.name for s in sessions for t in s.tools]
    cwds = {s.cwd for s in sessions if s.cwd}
    cwds_with_claude_md = {c for c in cwds if (Path(c) / "CLAUDE.md").exists() or (Path(c) / ".claude" / "CLAUDE.md").exists()}
    visits: dict[str, int] = {}
    for s in sessions:
        if s.cwd and s.cwd not in cwds_with_claude_md and Path(s.cwd).is_dir() and not _throwaway(s.cwd):
            visits[s.cwd] = visits.get(s.cwd, 0) + 1
    # Folders you keep coming back to, most visited first.
    agg.cwds_without_claude_md = [c for c, n in sorted(visits.items(), key=lambda kv: -kv[1]) if n >= 2]
    costs = [s.cost_usd for s in sessions if s.cost_usd is not None]

    slash: dict[str, int] = {}
    for p in prompts:
        name = slash_name(p)
        if name:
            slash[name] = slash.get(name, 0) + 1
    agg.slash_commands = dict(sorted(slash.items(), key=lambda kv: -kv[1]))

    v = agg.values
    v["sessions"] = len(ms)
    v["prompts"] = len(prompts)
    v["prompts_per_session_median"] = statistics.median(m.n_prompts for m in ms)
    v["opener_words_median"] = statistics.median(words(p.text) for p in openers) if openers else 0
    outs = [m.opener for m in ms if m.opener]
    v["openers_evaluated"] = len(outs)
    v["opener_followup_rate"] = _ratio(sum(o.needed_followup for o in outs), len(outs))
    v["opener_asked_rate"] = _ratio(sum(o.asked for o in outs), len(outs))
    v["opener_corrected_rate"] = _ratio(sum(o.corrected is not None for o in outs), len(outs))
    spec = [(o, *specific(o.prompt.text)) for o in outs]
    v["opener_target_share"] = _ratio(sum(t for _, t, _ in spec), len(outs))
    v["opener_constraint_share"] = _ratio(sum(c for _, _, c in spec), len(outs))
    # Does specificity (or length) actually predict fewer follow-ups, for THIS person?
    groups = {
        "specific": [o for o, t, c in spec if t or c],
        "unspecific": [o for o, t, c in spec if not (t or c)],
        "short": [o for o in outs if words(o.prompt.text) <= 15],
        "long": [o for o in outs if words(o.prompt.text) > 40],
    }
    for name, g in groups.items():
        v[f"followup_{name}_n"] = len(g)
        v[f"followup_{name}_rate"] = _ratio(sum(o.needed_followup for o in g), len(g))
    v["prompt_file_ref_share"] = _ratio(sum(bool(FILE_REF.search(p.text)) for p in real_prompts), len(real_prompts))
    v["claude_md_share"] = _ratio(len(cwds_with_claude_md), len(cwds))
    v["long_session_share"] = _ratio(sum(m.n_prompts > 20 or m.session.compactions > 0 for m in ms), len(ms))
    v["compactions"] = sum(s.compactions for s in sessions)
    v["plan_mode_share"] = _ratio(sum(m.used_plan_mode for m in ms), len(ms))
    v["plan_mode_share_edit_sessions"] = _ratio(sum(m.used_plan_mode for m in edited), len(edited))
    v["edit_sessions"] = len(edited)
    v["verified_after_edit_share"] = _ratio(sum(m.verified_after_edit for m in edited), len(edited))
    v["asks_for_verification_share"] = _ratio(
        sum(any(re.search(r"\b(test|verify|check|run it|testa|verifi|confere|roda)\w*", p.text, re.I) for p in m.session.prompts) for m in edited),
        len(edited),
    )
    v["correction_rate"] = _ratio(sum(len(m.corrections) for m in ms), len(replies))
    v["interrupts_per_session"] = _ratio(sum(s.interrupts for s in sessions), len(ms))
    v["distinct_slash_commands"] = len(slash)
    v["subagent_calls"] = sum(n in ("Agent", "Task") for n in tool_names)
    v["skill_calls"] = sum(n == "Skill" for n in tool_names)
    v["hooks_used"] = float(any(s.hooks_ran for s in sessions))
    v["secrets_in_prompts"] = sum(m.secrets_in_prompts for m in ms)
    v["bypass_sessions"] = sum("bypassPermissions" in s.permission_modes for s in sessions)
    v["destructive_cmds"] = sum(len(m.destructive_cmds) for m in ms)
    v["manual_rejections"] = sum(s.manual_rejections for s in sessions)
    v["cost_total_usd"] = sum(costs)
    v["cost_median_usd"] = statistics.median(costs) if costs else 0
    v["sessions_with_cost"] = len(costs)
    v["output_tokens"] = sum(s.output_tokens for s in sessions)
    v["active_hours"] = sum(s.active_minutes() for s in sessions) / 60
    v["abandoned_share"] = _ratio(sum(m.is_abandoned for m in ms), len(ms))

    agg.examples["followup_openers"] = [
        (m.session, m.opener.prompt.text,
         "agent had to ask first" if m.opener.asked else f"then you wrote: “{m.opener.corrected.text}”")
        for m in ms if m.opener and m.opener.needed_followup
    ][:5]
    agg.examples["corrections"] = [(m.session, p.text) for m in ms for p in m.corrections][:5]
    agg.examples["unverified_edits"] = [(m.session, m.session.prompts[0].text) for m in edited if not m.verified_after_edit][:5]
    return agg

