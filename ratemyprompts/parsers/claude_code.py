"""Parse Claude Code session transcripts (~/.claude/projects/<project>/<session>.jsonl).

The format is undocumented and changes between versions, so every field access is
defensive: unknown record types are ignored, missing fields fall back to defaults.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

DEFAULT_ROOT = Path.home() / ".claude" / "projects"

# Text the harness injects into user turns. A prompt that is only these is not human.
_INJECTED_BLOCK = re.compile(
    r"<(system-reminder|task-notification|local-command-stdout|local-command-stderr|"
    r"local-command-caveat|ide_opened_file|ide_selection|side-sessions-event|"
    r"ci-monitor-event|wake|relay|project_claude_message)\b.*?(</\1>|$)",
    re.S,
)
_INJECTED_PREFIXES = (
    "This session is being continued",
    "Caveat:",
    "[Request interrupted",
    "[Image:",
)
_SLASH_CMD = re.compile(r"<command-name>\s*/?([\w:.-]+)\s*</command-name>")
_INTERRUPT = "[Request interrupted by user"


@dataclass
class ToolCall:
    name: str
    ts: datetime | None
    command: str = ""  # Bash command, if any
    path: str = ""  # file path for Edit/Write/Read, if any


@dataclass
class HumanPrompt:
    text: str
    ts: datetime | None
    after_assistant: bool  # an assistant reply came before it in the session
    slash_command: str | None = None
    # What the agent did in response, up to the next human prompt.
    reply_text: str = ""  # last text the agent wrote in that turn
    reply_tools: list[str] = field(default_factory=list)


@dataclass
class Session:
    session_id: str
    project: str
    path: Path
    cwd: str | None = None
    prompts: list[HumanPrompt] = field(default_factory=list)
    tools: list[ToolCall] = field(default_factory=list)
    timestamps: list[datetime] = field(default_factory=list)
    interrupts: int = 0
    compactions: int = 0
    permission_modes: set[str] = field(default_factory=set)
    manual_approvals: int = 0
    manual_rejections: int = 0
    tool_denials: int = 0
    output_tokens: int = 0
    input_tokens: int = 0  # includes cache reads/writes
    cost_usd: float | None = None
    models: set[str] = field(default_factory=set)
    hooks_ran: bool = False

    @property
    def start(self) -> datetime | None:
        return min(self.timestamps) if self.timestamps else None

    def active_minutes(self, gap_minutes: float = 30) -> float:
        """Time spent, ignoring idle gaps longer than `gap_minutes`."""
        ts = sorted(self.timestamps)
        total = 0.0
        for a, b in zip(ts, ts[1:]):
            d = (b - a).total_seconds() / 60
            if d <= gap_minutes:
                total += d
        return total


def _ts(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"
        )
    return ""


def _has_tool_result(content) -> bool:
    return isinstance(content, list) and any(
        isinstance(b, dict) and b.get("type") == "tool_result" for b in content
    )


def clean_prompt(text: str) -> str:
    """Remove harness-injected blocks, keeping what the person wrote."""
    return _INJECTED_BLOCK.sub("", text).strip()


def is_human_prompt(rec: dict) -> bool:
    """True if this `user` record is something a person typed."""
    if rec.get("type") != "user" or rec.get("isMeta") or rec.get("isCompactSummary"):
        return False
    if rec.get("isSidechain"):
        return False
    origin = rec.get("origin")
    if isinstance(origin, dict) and origin.get("kind") not in (None, "human"):
        return False
    if rec.get("turnOrigin") not in (None, "human"):
        return False
    if rec.get("promptSource") == "system":
        return False
    content = (rec.get("message") or {}).get("content")
    if _has_tool_result(content):
        return False
    raw = _text_of(content)
    if _SLASH_CMD.search(raw):
        return True
    text = clean_prompt(raw)
    return bool(text) and not text.startswith(_INJECTED_PREFIXES)


def parse_session(path: Path) -> Session:
    s = Session(session_id=path.stem, project=path.parent.name, path=path)
    seen_msg_ids: set[str] = set()
    last_was_assistant = False

    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict):
                continue
            rtype = rec.get("type")
            ts = _ts(rec.get("timestamp"))
            if ts and rtype in ("user", "assistant"):
                s.timestamps.append(ts)
            if s.cwd is None and isinstance(rec.get("cwd"), str):
                s.cwd = rec["cwd"]

            if rtype == "permission-mode" and rec.get("permissionMode"):
                s.permission_modes.add(rec["permissionMode"])
            elif rtype == "cost-state" and isinstance(rec.get("totalCostUSD"), (int, float)):
                s.cost_usd = float(rec["totalCostUSD"])  # cumulative; keep the latest
            elif rtype == "system":
                if rec.get("subtype") == "compact_boundary":
                    s.compactions += 1
                elif rec.get("subtype") == "stop_hook_summary" and rec.get("hookCount"):
                    s.hooks_ran = True
            elif rtype == "assistant":
                _read_assistant(s, rec, ts, seen_msg_ids)
                last_was_assistant = True
            elif rtype == "user":
                if rec.get("permissionMode"):
                    s.permission_modes.add(rec["permissionMode"])
                pd = rec.get("permissionDecision")
                if isinstance(pd, dict) and str(pd.get("source", "")).startswith("user"):
                    if pd.get("decision") == "accept":
                        s.manual_approvals += 1
                    else:
                        s.manual_rejections += 1
                if rec.get("toolDenialKind") and rec["toolDenialKind"] != "interrupted":
                    s.tool_denials += 1

                raw = _text_of((rec.get("message") or {}).get("content"))
                if raw.lstrip().startswith(_INTERRUPT) or rec.get("toolDenialKind") == "interrupted":
                    s.interrupts += 1
                    continue
                if is_human_prompt(rec):
                    m = _SLASH_CMD.search(raw)
                    s.prompts.append(
                        HumanPrompt(
                            text=clean_prompt(raw),
                            ts=ts,
                            after_assistant=last_was_assistant,
                            slash_command=m.group(1) if m else None,
                        )
                    )
                    last_was_assistant = False
    return s


def _read_assistant(s: Session, rec: dict, ts, seen: set[str]) -> None:
    msg = rec.get("message") or {}
    if msg.get("model") and not str(msg["model"]).startswith("<"):
        s.models.add(msg["model"])
    # One API message is split across several records that repeat the same usage.
    mid = msg.get("id")
    usage = msg.get("usage") or {}
    if mid and mid not in seen and usage:
        seen.add(mid)
        s.output_tokens += int(usage.get("output_tokens") or 0)
        s.input_tokens += sum(
            int(usage.get(k) or 0)
            for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
        )
    turn = s.prompts[-1] if s.prompts else None
    for block in msg.get("content") or []:
        if turn and isinstance(block, dict) and block.get("type") == "text" and block.get("text", "").strip():
            turn.reply_text = block["text"].strip()
        if isinstance(block, dict) and block.get("type") == "tool_use":
            if turn:
                turn.reply_tools.append(str(block.get("name", "")))
            inp = block.get("input") or {}
            s.tools.append(
                ToolCall(
                    name=str(block.get("name", "")),
                    ts=ts,
                    command=str(inp.get("command", "")) if isinstance(inp, dict) else "",
                    path=str(inp.get("file_path", "")) if isinstance(inp, dict) else "",
                )
            )


def find_sessions(root: Path = DEFAULT_ROOT) -> list[Path]:
    """Top-level session files only; subagent transcripts are not the person's turns."""
    if not root.exists():
        return []
    return sorted(p for p in root.glob("*/*.jsonl") if p.is_file())


def load_sessions(root: Path = DEFAULT_ROOT) -> list[Session]:
    sessions = [parse_session(p) for p in find_sessions(root)]
    return [s for s in sessions if s.prompts]
