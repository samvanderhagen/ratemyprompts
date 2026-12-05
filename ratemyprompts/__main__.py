"""CLI: python -m ratemyprompts report [--root DIR] [--out FILE] [--since YYYY-MM-DD]"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from .metrics import aggregate
from .parsers.claude_code import DEFAULT_ROOT, load_sessions
from .report import render
from .rubric import score_all


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ratemyprompts", description="Score your AI-agent usage habits from local logs.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    rp = sub.add_parser("report", help="build a Markdown report")
    rp.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="Claude Code projects dir (default: ~/.claude/projects)")
    rp.add_argument("--out", type=Path, default=Path("reports/report.md"), help="output file, or - for stdout")
    rp.add_argument("--since", help="only sessions starting on/after this date (YYYY-MM-DD)")
    args = ap.parse_args(argv)

    sessions = load_sessions(args.root)
    if args.since:
        cutoff = datetime.fromisoformat(args.since).replace(tzinfo=timezone.utc)
        sessions = [s for s in sessions if s.start and s.start >= cutoff]
    if not sessions:
        print(f"No sessions with human prompts found under {args.root}", file=sys.stderr)
        return 1

    agg = aggregate(sessions)
    md = render(agg, score_all(agg))
    if str(args.out) == "-":
        print(md)
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(md, encoding="utf-8")
        print(f"Wrote {args.out} ({len(sessions)} sessions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
