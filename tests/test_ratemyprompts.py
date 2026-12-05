"""Run: python -m unittest discover -s tests"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import make_fixtures  # noqa: E402
from ratemyprompts.metrics import aggregate, session_metrics  # noqa: E402
from ratemyprompts.parsers.claude_code import is_human_prompt, load_sessions  # noqa: E402
from ratemyprompts.redact import redact  # noqa: E402
from ratemyprompts.report import render  # noqa: E402
from ratemyprompts.rubric import score_all  # noqa: E402

FIXTURES = make_fixtures.OUT


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        make_fixtures.main()
        cls.sessions = {s.session_id: s for s in load_sessions(FIXTURES)}


class TestParser(Base):
    def test_loads_all_sessions(self):
        self.assertEqual(len(self.sessions), 5)

    def test_ignores_reminders_and_tool_results(self):
        self.assertEqual(len(self.sessions["s01-good"].prompts), 2)

    def test_detects_interrupt_and_slash(self):
        self.assertEqual(self.sessions["s02-vague"].interrupts, 1)
        self.assertEqual(self.sessions["s04-secret"].prompts[0].slash_command, "init")

    def test_tokens_deduped_and_cost(self):
        s = self.sessions["s01-good"]
        self.assertEqual(s.output_tokens, 800)
        self.assertAlmostEqual(s.cost_usd, 0.84)

    def test_peer_message_is_not_human(self):
        rec = {"type": "user", "origin": {"kind": "peer"}, "message": {"content": "hi"}}
        self.assertFalse(is_human_prompt(rec))


class TestMetrics(Base):
    def test_verification(self):
        self.assertTrue(session_metrics(self.sessions["s01-good"]).verified_after_edit)
        self.assertFalse(session_metrics(self.sessions["s02-vague"]).verified_after_edit)
        self.assertTrue(session_metrics(self.sessions["s05-long"]).verified_after_edit)

    def test_corrections_en_and_pt(self):
        self.assertEqual(len(session_metrics(self.sessions["s02-vague"]).corrections), 2)

    def test_abandoned_and_secret(self):
        self.assertTrue(session_metrics(self.sessions["s03-abandoned"]).is_abandoned)
        self.assertEqual(session_metrics(self.sessions["s04-secret"]).secrets_in_prompts, 1)

    def test_plan_mode(self):
        self.assertTrue(session_metrics(self.sessions["s01-good"]).used_plan_mode)


class TestReport(Base):
    def test_report_scores_and_redacts(self):
        agg = aggregate(list(self.sessions.values()))
        scores = {s.key: s for s in score_all(agg)}
        self.assertLessEqual(scores["safety"].score, 3)
        self.assertIsNone(scores["ownership"].score)
        md = render(agg, list(scores.values()))
        self.assertIn("Top 3 habits", md)
        self.assertNotIn("fakepass123", md)

    def test_redact(self):
        out = redact("mail me at a.b@x.com, key sk-ant-abcdefghijklmnop, file /home/someone/x.py")
        self.assertNotIn("a.b@x.com", out)
        self.assertNotIn("sk-ant-", out)
        self.assertNotIn("/home/someone", out)


if __name__ == "__main__":
    unittest.main()
