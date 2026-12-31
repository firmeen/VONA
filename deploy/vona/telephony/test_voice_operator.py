"""Run on the operator host. No network, credential reads or browser launch."""
import json
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from analysis_voice import price_scenarios, session_counts
from voice_checks import answer_indicators

# Substitute both operator JSON documents before importing the CLI.
with patch.object(Path, "read_text", return_value=json.dumps(
        dict(org=3, workflow=5, config=2, email="", password=""))):
    import voice_operator as op


class OperatorTests(unittest.TestCase):
    def test_evaluation(self):
        import evaluation
        self.assertEqual(evaluation.order(0), ("baseline","rhythm"))
        self.assertEqual(evaluation.order(1), ("rhythm","baseline"))
        self.assertEqual(evaluation.order(2), evaluation.order(0))
        self.assertIsNone(evaluation.score([5]*7,[True,False,True,True]))
        self.assertIsNone(evaluation.score([5]*6,[True]*4))
        self.assertIsNone(evaluation.score([6]*7,[True]*4))
        self.assertEqual(evaluation.score([1,2,3,4,5,4,3],[True]*4),2.65)
        self.assertEqual(evaluation.validate_cases(),173)

    def test_pricing(self):
        u = Counter(promptTokenCount=100, responseTokenCount=40, in_text=50,
                    in_audio=50, out_audio=40, thoughtsTokenCount=10, totalTokenCount=150)
        x, y, low, high = price_scenarios(u, 34)
        self.assertEqual((x, y, low), (0, 0, high))
        self.assertAlmostEqual(low, 712.5 * 34 / 1e6)
        del u["in_audio"]
        x, y, low, high = price_scenarios(u, 34)
        self.assertEqual((x, y), (50, 0))
        self.assertLess(low, high)
        for key in ("cachedContentTokenCount", "toolUsePromptTokenCount", "totalTokenCount"):
            self.assertIsNone(price_scenarios(u + Counter({key: 1}), 34))

    def test_repeated_usage(self):
        row = {"tokens": {"promptTokenCount": 6, "responseTokenCount": 4,
                          "totalTokenCount": 10}, "turn_index": 0}
        self.assertIsNone(session_counts({"usage": [row, row]}))
        self.assertIsNone(session_counts({"usage": [dict(row, possible_duplicate=True)]}))
        self.assertIsNone(session_counts({"usage": []}))
        separate = session_counts({"usage": [row, dict(row, turn_index=1)]})
        self.assertEqual(separate["totalTokenCount"], 20)

    def test_indicators(self):
        self.assertTrue(answer_indicators("time", "บ่ายสองโมงค่ะ")["expected_phrase"])
        self.assertTrue(answer_indicators("rate", "3,600 บาท")["expected_phrase"])
        self.assertFalse(answer_indicators("change", "3,600 บาท")["expected_phrase"])
        self.assertTrue(answer_indicators("change", "ห้าพันสี่ร้อย")["expected_phrase"])

    def test_listen(self):
        state = dict(policy={"live":True},saved=True, discovered=True, busy=False, stopped=False,
                     limit=5, attempts=4, armed=None)
        def fake_api(path, data):
            return {"login": dict(user=dict(organization_id=3), token=""),
                    "status": state, "arm-direct": dict(armed="direct"),
                    "launch": dict(ticket="stub")}[path.split("/")[-1]]
        with patch.object(op, "api", fake_api), patch.object(
                op.webbrowser, "open", return_value=True) as launch:
            op.main("listen")
            launch.assert_called_once_with("http://localhost:8000/voice-lab#stub")
            for flag, value in [("attempts", 5), ("busy", True), ("armed", "sip"),
                                ("saved", False), ("discovered", False), ("stopped", True)]:
                with patch.dict(state, {flag: value}), self.assertRaises(SystemExit):
                    op.main("listen")
            with patch.dict(state, {"policy": {}}):
                for action in ("listen","discover","arm-sip","test-live"):
                    with self.assertRaises(SystemExit):
                        op.main(action)
            self.assertEqual(launch.call_count, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
