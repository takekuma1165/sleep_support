import json
import unittest
from copy import deepcopy
from types import SimpleNamespace
from sleep_ai import (
    ACTIONS, make_context, triage, ranked_candidates, generate_ai_plan,
    validate_plan, consultation_note
)

QUESTIONS = [{"id": i, "text": f"項目{i}"} for i in range(1, 21)]


class FakeClient:
    def __init__(self, data, status="completed"):
        self.request = None
        self.responses = self
        self.response = SimpleNamespace(output_text=json.dumps(data), status=status)

    def create(self, **kwargs):
        self.request = kwargs
        return self.response


class SleepAITest(unittest.TestCase):
    def setUp(self):
        answers = dict.fromkeys(range(1, 21), "0日")
        answers[5] = "5〜6日"
        answers[20] = "3〜4日"
        self.context = make_context(
            60, 6.5, 78, {"寝つき": 60}, "なかなか寝つけない", answers,
            dict.fromkeys(range(21, 27), "いいえ"), QUESTIONS
        )
        self.screen = ("1か月未満", "少しある", "いいえ", "いいえ")

    def test_candidate_plan(self):
        options = ranked_candidates(self.context)
        self.assertGreaterEqual(len(options), 3)
        self.assertIn("relax", options)
        self.assertTrue(set(options).issubset(ACTIONS))

    def test_urgent_before_other_answers(self):
        self.assertEqual(triage(self.context, None, None, "はい", None)[0], "urgent")
        self.assertEqual(triage(self.context, None, None, "いいえ", "はい")[0], "prompt")

    def test_warning_overrides_score(self):
        for warning in range(21, 27):
            c = deepcopy(self.context)
            c["セルフチェック点数_非診断"] = 100
            c["注意項目"] = [warning]
            self.assertEqual(triage(c, *self.screen)[0], "professional")
            mock = FakeClient({})
            with self.assertRaises(ValueError):
                generate_ai_plan(c, *self.screen, client=mock)
            self.assertIsNone(mock.request)

    def test_age_duration_impact(self):
        c = deepcopy(self.context)
        c["adult"] = False
        self.assertEqual(triage(c, *self.screen)[0], "professional")
        self.assertEqual(triage(self.context, "3か月以上", *self.screen[1:])[0], "professional")
        self.assertEqual(triage(self.context, self.screen[0], "生活に大きな支障がある", "いいえ", "いいえ")[0], "professional")
        self.assertEqual(triage(self.context, *self.screen)[0], "self_care")

    def test_unintentional_sleepiness_and_extremely_short_sleep(self):
        c = deepcopy(self.context)
        c["過去1週間の回答"]["13"]["頻度"] = "1〜2日"
        self.assertEqual(triage(c, *self.screen)[0], "professional")
        c = deepcopy(self.context)
        c["平均睡眠時間_時間"] = 1
        self.assertEqual(triage(c, *self.screen)[0], "professional")

    def test_privacy_and_valid_api_request(self):
        allowed = ranked_candidates(self.context)[:3]
        mock = FakeClient(dict(zip(("first", "second", "third"), allowed)))
        self.assertEqual(generate_ai_plan(self.context, *self.screen, client=mock), allowed)
        request = mock.request
        self.assertFalse(request["store"])
        payload = json.loads(request["input"])["self_check"]
        for forbidden_key in ("name", "age", "氏名", "年齢", "回答日", "生年月日", "履歴"):
            self.assertNotIn(forbidden_key, payload)

    def test_invalid_outputs(self):
        candidate = ranked_candidates(self.context)
        for payload in (
            {"first":"fake", "second":candidate[0], "third":candidate[1]},
            dict.fromkeys(("first", "second", "third"), candidate[0]),
            {"first":candidate[0], "second":candidate[1], "third":[]},
        ):
            with self.assertRaises(ValueError):
                validate_plan(payload, candidate)
        with self.assertRaises(ValueError):
            generate_ai_plan(self.context, *self.screen, client=FakeClient({}, "incomplete"))

    def test_consultation_note(self):
        note = consultation_note(self.context, *self.screen[:2])
        self.assertIn("医療診断ではありません", note)
        self.assertIn("なかなか寝つけない", note)
        self.assertIn("CBT-I", note)


if __name__ == "__main__":
    unittest.main()
