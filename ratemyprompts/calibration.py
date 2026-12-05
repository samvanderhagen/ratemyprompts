"""Blind calibration: do our clarity signals agree with a human's judgment?

`sample` writes two files:
  rate-me.csv  what reviewers see: the opening prompt and project name. No scores,
               no metrics, nothing about what happened next.
  key.csv      the hidden side: length, specificity and the follow-up outcome.

Reviewers answer one question per row: did the agent have enough information to act?
`calibrate` joins the two and reports which signals track the ratings.
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

from .metrics import opener_outcome, specific, words
from .parsers.claude_code import Session
from .redact import redact

QUESTION = (
    "Reading only this prompt and the project name, did the agent have enough information to act? "
    "2 = yes, it could start right away; 1 = partly, it would have to guess or ask about something; "
    "0 = no, it couldn't know what was wanted."
)
RATING_COLS = ("rating", "rating_2")


def sample(sessions: list[Session], out_dir: Path, n: int = 30, seed: int = 7) -> int:
    rows = []
    for s in sessions:
        o = opener_outcome(s)
        if o:
            rows.append((s, o))
    random.Random(seed).shuffle(rows)
    rows = rows[:n]
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "rate-me.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "project", "prompt", *RATING_COLS, "notes"])
        for i, (s, o) in enumerate(rows, 1):
            project = Path(s.cwd).name if s.cwd else s.project.rsplit("-", 1)[-1]
            w.writerow([i, project, redact(o.prompt.text, 2000), "", "", ""])
    with (out_dir / "key.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "session", "words", "has_target", "has_constraint", "agent_asked", "corrected", "needed_followup"])
        for i, (s, o) in enumerate(rows, 1):
            t, c = specific(o.prompt.text)
            w.writerow([i, s.session_id, words(o.prompt.text), int(t), int(c),
                        int(o.asked), int(o.corrected is not None), int(o.needed_followup)])
    (out_dir / "QUESTION.txt").write_text(
        QUESTION + "\n\nFill the `rating` column in rate-me.csv. A second reviewer fills `rating_2` "
        "without looking at `rating`. Don't open key.csv until everyone is done.\n", encoding="utf-8")
    return len(rows)


def _ranks(xs: list[float]) -> list[float]:
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    ranks = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def spearman(xs: list[float], ys: list[float]) -> float | None:
    if len(xs) < 3:
        return None
    rx, ry = _ranks(xs), _ranks(ys)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = sum((a - mx) ** 2 for a in rx) ** 0.5
    vy = sum((b - my) ** 2 for b in ry) ** 0.5
    return cov / (vx * vy) if vx and vy else None


def cohen_kappa(a: list[int], b: list[int]) -> float | None:
    if not a:
        return None
    cats = sorted(set(a) | set(b))
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(c) / n) * (b.count(c) / n) for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else None


def calibrate(out_dir: Path) -> str:
    with (out_dir / "rate-me.csv").open(encoding="utf-8") as fh:
        rated = {r["id"]: r for r in csv.DictReader(fh)}
    with (out_dir / "key.csv").open(encoding="utf-8") as fh:
        key = {r["id"]: r for r in csv.DictReader(fh)}
    rows = [(rated[i], key[i]) for i in rated if i in key and rated[i]["rating"].strip() in ("0", "1", "2")]
    if len(rows) < 5:
        return f"Only {len(rows)} rated rows; rate at least 5 (ideally 30) before calibrating."

    rating = [int(r["rating"]) for r, _ in rows]
    signals = {
        "length (words)": [int(k["words"]) for _, k in rows],
        "names a target": [int(k["has_target"]) for _, k in rows],
        "states a constraint/criterion": [int(k["has_constraint"]) for _, k in rows],
        "specificity (target + constraint)": [int(k["has_target"]) + int(k["has_constraint"]) for _, k in rows],
        "NO follow-up needed (outcome)": [1 - int(k["needed_followup"]) for _, k in rows],
    }
    lines = [f"# Calibration ({len(rows)} rated openers)", "", "Spearman correlation with the blind rating "
             "(+1 = moves together, 0 = unrelated):", "", "| Signal | ρ |", "|---|---|"]
    for name, xs in signals.items():
        r = spearman(xs, rating)
        lines.append(f"| {name} | {'n/a' if r is None else f'{r:+.2f}'} |")

    lines += ["", "Follow-up rate by rating:", "", "| Rating | n | needed follow-up |", "|---|---|---|"]
    for g in (0, 1, 2):
        ks = [k for r, k in rows if int(r["rating"]) == g]
        rate = sum(int(k["needed_followup"]) for k in ks) / len(ks) if ks else 0
        lines.append(f"| {g} | {len(ks)} | {rate * 100:.0f}% |")

    pairs = [(int(r["rating"]), int(r["rating_2"])) for r, _ in rows if r.get("rating_2", "").strip() in ("0", "1", "2")]
    if len(pairs) >= 5:
        k = cohen_kappa([a for a, _ in pairs], [b for _, b in pairs])
        lines += ["", f"Agreement between reviewers on {len(pairs)} rows: Cohen's κ = "
                  f"{'n/a' if k is None else f'{k:.2f}'} (above 0.6 is good)."]

    lines += ["", "How to read this: keep a signal in the score only if it tracks the blind rating. "
              "If length correlates and specificity doesn't, the rubric is rewarding padding. Fix it."]
    return "\n".join(lines)
