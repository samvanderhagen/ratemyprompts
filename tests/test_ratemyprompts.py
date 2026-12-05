"""Run: python -m unittest discover -s tests"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

import make_fixtures  # noqa: E402
import tempfile  # noqa: E402
import csv  # noqa: E402
from ratemyprompts import calibration  # noqa: E402
from ratemyprompts.metrics import aggregate, opener_outcome, session_metrics  # noqa: E402
from ratemyprompts.recommend import recommend  # noqa: E402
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
        self.assertEqual(len(self.sessions), 7)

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


class TestClarity(Base):
    def test_short_specific_opener_needs_no_followup(self):
        o = opener_outcome(self.sessions["s06-terse"])
        self.assertFalse(o.needed_followup)  # the closing "Want me to…?" offer is not a clarifying question

    def test_vague_opener_corrected(self):
        o = opener_outcome(self.sessions["s02-vague"])
        self.assertIsNotNone(o.corrected)

    def test_agent_asked_before_acting(self):
        self.assertTrue(opener_outcome(self.sessions["s07-clarify"]).asked)

    def test_length_is_not_scored(self):
        agg = aggregate(list(self.sessions.values()))
        clarity = next(s for s in score_all(agg) if s.key == "clarity")
        self.assertTrue(any("not scored" in r for r in clarity.reasons))
        v = dict(agg.values)
        v["opener_words_median"] = 500  # padding every prompt must not change the score
        agg.values = v
        self.assertEqual(next(s for s in score_all(agg) if s.key == "clarity").score, clarity.score)


class TestRecommendations(Base):
    def test_recommendations_are_triggered_by_data(self):
        recs = recommend(aggregate(list(self.sessions.values())))
        titles = [r.title for r in recs]
        self.assertTrue(any("actionable" in t for t in titles))
        self.assertTrue(any("Rotate" in t for t in titles))  # the fake password fixture
        self.assertEqual(titles[0], next(r.title for r in recs if "Rotate" in r.title))  # highest priority first
        for r in recs:
            self.assertTrue(r.why and r.action)


class TestCalibration(Base):
    def test_sample_is_blind_and_calibrate_runs(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            n = calibration.sample(list(self.sessions.values()), out, n=10)
            self.assertGreaterEqual(n, 5)
            header = (out / "rate-me.csv").read_text().splitlines()[0]
            for hidden in ("words", "followup", "score", "target"):
                self.assertNotIn(hidden, header)
            rows = list(csv.DictReader((out / "rate-me.csv").read_text().splitlines()))
            key = {r["id"]: r for r in csv.DictReader((out / "key.csv").read_text().splitlines())}
            for r in rows:  # a rater who says "enough info" exactly when no follow-up happened
                r["rating"] = "0" if key[r["id"]]["needed_followup"] == "1" else "2"
            with (out / "rate-me.csv").open("w", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(rows[0]))
                w.writeheader(); w.writerows(rows)
            md = calibration.calibrate(out)
            self.assertIn("| NO follow-up needed (outcome) | +1.00 |", md)

    def test_stats(self):
        self.assertAlmostEqual(calibration.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(calibration.cohen_kappa([0, 1, 2, 2], [0, 1, 2, 2]), 1.0)


class TestReport(Base):
    def test_report_scores_and_redacts(self):
        agg = aggregate(list(self.sessions.values()))
        scores = {s.key: s for s in score_all(agg)}
        self.assertLessEqual(scores["safety"].score, 3)
        self.assertIsNone(scores["ownership"].score)
        md = render(agg, list(scores.values()), recommend(agg))
        self.assertIn("## Recommendations", md)
        self.assertNotIn("Top 3 habits", md)
        self.assertNotIn("fakepass123", md)

    def test_redact(self):
        out = redact("mail me at a.b@x.com, key sk-ant-abcdefghijklmnop, file /home/someone/x.py")
        self.assertNotIn("a.b@x.com", out)
        self.assertNotIn("sk-ant-", out)
        self.assertNotIn("/home/someone", out)


if __name__ == "__main__":
    unittest.main()
