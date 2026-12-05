<div align="center">

<img src="docs/assets/social-preview.png" alt="RateMyPrompts: a score card grading 8 AI-coding habits from 1 to 5" width="820">

# RateMyPrompts

**Your AI gets benchmarked every week. Now it's your turn.**

`ratemyprompts` reads your own Claude Code session logs and scores *you* on 8 habits that
separate people who ship with AI from people who argue with it, with evidence from your
own prompts and one concrete fix for each.

[![tests](https://github.com/samvanderhagen/ratemyprompts/actions/workflows/tests.yml/badge.svg)](https://github.com/samvanderhagen/ratemyprompts/actions/workflows/tests.yml)
![python](https://img.shields.io/badge/python-3.10%2B-blue)
![dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)
![runs](https://img.shields.io/badge/runs-100%25%20locally-brightgreen)
![license](https://img.shields.io/badge/license-MIT-lightgrey)

[Quickstart](#quickstart) · [Sample report](docs/sample-report.md) · [Rubric](docs/rubric.md) · [Roadmap](#roadmap)

</div>

---

```text
$ python -m ratemyprompts report
Wrote reports/report.md (52 sessions)
```

| Dimension | Score |
|---|---|
| Prompt clarity | ●●○○○ 2 |
| Context management | ●●○○○ 2 |
| Task decomposition | ●●●○○ 3 |
| Verification | ●●●●○ 4 |
| Steering | ●●●●○ 4 |
| Tool fluency | ●●●○○ 3 |
| Safety habits | ●●●○○ 3 |
| Efficiency | ●●●●● 5 |

> **Top habit to change — Prompt clarity (2/5).** Open each session with goal + where the
> code is + constraints + what "done" looks like. A 3-line opener saves 5 correction turns later.
>
> *Evidence:* “fix the cart” → followed by “no, I meant the discount, not tax”

*(Generated from the [synthetic sample sessions](tests/make_fixtures.py). Full output: [docs/sample-report.md](docs/sample-report.md).)*

## Why

Everyone compares models. Almost nobody measures the other half of the loop: the person.
The same agent gives a 10-minute fix to one developer and a 2-hour argument to another.
The difference is habits: how you open a task, whether you point at the code, whether you
make the agent prove its work, how you correct it.

Those habits are sitting in your logs. Claude Code saves every session to
`~/.claude/projects/`. `ratemyprompts` turns them into a report you can act on.

## Quickstart

No install, no dependencies, no API key. Python 3.10+.

```bash
git clone https://github.com/samvanderhagen/ratemyprompts && cd ratemyprompts
python -m ratemyprompts report
```

Open `reports/report.md`. Options:

```bash
python -m ratemyprompts report --since 2026-11-01      # only recent sessions
python -m ratemyprompts report --out -                 # print to the terminal
python -m ratemyprompts report --root /path/to/projects  # logs copied from another machine
```

## What it measures

| Habit | What the logs show |
|---|---|
| **Prompt clarity** | Opening-prompt length, share of one-liners, whether openers state a goal, constraints or a file |
| **Context management** | File/path references, CLAUDE.md coverage, sessions that sprawl past 20 prompts or get compacted |
| **Task decomposition** | Plan mode on sessions that change code, prompts per session |
| **Verification** | After the *last* code edit, did anything run tests/build/lint or check the app in a browser? Did *you* ask for it? |
| **Steering** | How often your replies are corrections ("no, I meant…", "na verdade…"), interruptions |
| **Tool fluency** | Slash commands, plan mode, subagents, skills, hooks: which you use and which you don't |
| **Safety habits** | Secrets pasted into prompts, permission-bypass sessions, destructive commands |
| **Efficiency** | Cost, active time, abandoned sessions |
| **Ownership** | *Planned:* a practical mode with an "explain this change" check |

Exact definitions and thresholds: [docs/rubric.md](docs/rubric.md). Prompt detection works
for English and Portuguese and is easy to extend.

## Privacy

- **Nothing leaves your machine.** No network calls, no telemetry. Read the code: it's ~700 lines of standard-library Python.
- Excerpts in the report are **redacted** (API keys, tokens, emails, phone numbers, home paths).
- `reports/` and any real `*.jsonl` are **gitignored**. The repo ships only synthetic test sessions.
- Still, the report quotes your prompts. Read it before you share it.

## Share your score

Paste this in your README or post (just the number, no data):

```markdown
![ratemyprompts](https://img.shields.io/badge/ratemyprompts-3.2%2F5-blue)
```

## Roadmap

- [x] v0.1: Claude Code log parser, deterministic metrics, Markdown report, redaction
- [ ] v0.2: optional LLM-as-judge for clarity, decomposition and correction quality, calibrated against hand-scored sessions
- [ ] v0.3: trends over time ("your verification went from 14% to 60% this month")
- [ ] Adapters for Codex CLI, Gemini CLI, Aider and Cursor exports
- [ ] Practical mode: fixed tasks, so you can compare yourself over time on the same work
- [ ] HTML report with charts

## Contributing

The most useful contributions right now:

1. **Adapters** for other agents' logs (see `ratemyprompts/parsers/claude_code.py` for the shape).
2. **Correction phrases** in your language (`CORRECTION` in `ratemyprompts/metrics.py`).
3. **Calibration**: hand-score a few of your own sessions against [the rubric](docs/rubric.md) and open an issue with how far off the metrics were (scores only, never transcripts).

Run the tests with `python -m unittest discover -s tests`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Limits

These are heuristics on logs, not a psychometric test. The logs show the chat, not your
editor, so checks you did yourself don't count. Scores are for coaching yourself, not for
judging other people.

## License

MIT
