"""CLI: python -m ratemyprompts report [--root DIR] [--out FILE] [--since YYYY-MM-DD]"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import calibration
from .metrics import aggregate
from .parsers.claude_code import DEFAULT_ROOT, load_sessions
from .recommend import recommend
from .report import render
from .rubric import score_all


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ratemyprompts", description="Score your AI-agent usage habits from local logs.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    rp = sub.add_parser("report", help="build a Markdown report")
    rp.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="Claude Code projects dir (default: ~/.claude/projects)")
    rp.add_argument("--out", type=Path, default=Path("reports/report.md"), help="output file, or - for stdout")
    rp.add_argument("--since", help="only sessions starting on/after this date (YYYY-MM-DD)")
    sp = sub.add_parser("sample", help="export opening prompts for blind rating (no scores shown)")
    sp.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    sp.add_argument("--out", type=Path, default=Path("calibration"))
    sp.add_argument("-n", type=int, default=30)
    sp.add_argument("--seed", type=int, default=7)
    sp.add_argument("--since", help="only sessions starting on/after this date (YYYY-MM-DD)")
    cp = sub.add_parser("calibrate", help="compare blind ratings with the hidden metrics")
    cp.add_argument("--dir", type=Path, default=Path("calibration"))
    args = ap.parse_args(argv)

    if args.cmd == "calibrate":
        print(calibration.calibrate(args.dir))
        return 0

    sessions = load_sessions(args.root)
    if getattr(args, "since", None):
        cutoff = datetime.fromisoformat(args.since).replace(tzinfo=timezone.utc)
        sessions = [s for s in sessions if s.start and s.start >= cutoff]
    if not sessions:
        print(f"No sessions with human prompts found under {args.root}", file=sys.stderr)
        return 1

    if args.cmd == "sample":
        n = calibration.sample(sessions, args.out, args.n, args.seed)
        print(f"Wrote {n} openers to {args.out}/rate-me.csv; instructions in {args.out}/QUESTION.txt")
        return 0

    agg = aggregate(sessions)
    md = render(agg, score_all(agg), recommend(agg))
    if str(args.out) == "-":
        print(md)
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(md, encoding="utf-8")
        print(f"Wrote {args.out} ({len(sessions)} sessions)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
