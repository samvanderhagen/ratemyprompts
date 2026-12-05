# Contributing

Thanks for helping. Ground rules:

- **Never commit real transcripts**, not even redacted ones. Tests use synthetic sessions
  from `tests/make_fixtures.py`; add new cases there.
- Standard library only. The zero-dependency install is a feature.
- Every new metric needs a test, a line in `docs/rubric.md`, and a tip that tells the
  user what to *do*.

## Run the tests

```bash
python -m unittest discover -s tests
```

## Add an adapter for another agent

Write `ratemyprompts/parsers/<agent>.py` that returns `Session` objects (see
`claude_code.py`). The parts that matter most: telling human prompts apart from injected
text, tool calls with their command/file path, and timestamps.

## Add correction phrases for your language

Extend `CORRECTION` in `ratemyprompts/metrics.py` and add a synthetic example to the fixtures.
