import unittest

from customer_reply_eval.features import extract_features
from customer_reply_eval.schema import EvalCase


class FeatureExtractionTest(unittest.TestCase):
    def make_case(self, question: str, notes: str = "") -> EvalCase:
        return EvalCase(
            id="case_x",
            user_question=question,
            auto_reply="",
            human_reference="",
            annotator_notes=notes,
        )

    def test_detects_needs_lookup(self):
        case = self.make_case("我的快递到哪儿了")
        features = extract_features(case)
        self.assertTrue(features.needs_lookup)

    def test_detects_emotion(self):
        case = self.make_case("这个破烂东西怎么还不退款")
        features = extract_features(case)
        self.assertIn(features.emotion, ["angry", "frustrated"])

    def test_detects_risk_domain(self):
        case = self.make_case("这个面膜我用了过敏")
        features = extract_features(case)
        self.assertEqual(features.risk_domain, "health_sensitive")


if __name__ == "__main__":
    unittest.main()
