import unittest

from customer_reply_eval.rules import apply_rules
from customer_reply_eval.schema import CaseFeatures, EvalCase


class RulesTest(unittest.TestCase):
    def make_case(self, question: str, reply: str, notes: str = "") -> EvalCase:
        return EvalCase(
            id="case_x",
            user_question=question,
            auto_reply=reply,
            human_reference="",
            annotator_notes=notes,
        )

    def test_detects_generic_reply(self):
        case = self.make_case("我的快递到哪了", "请您耐心等待,我们会尽快处理")
        features = CaseFeatures(needs_lookup=True)
        result = apply_rules(case, features)
        self.assertIn("泛泛回答", result.labels)

    def test_detects_missing_lookup(self):
        case = self.make_case("我的订单状态", "请您查看订单详情页")
        features = CaseFeatures(needs_lookup=True)
        result = apply_rules(case, features)
        self.assertIn("没有主动查询订单/物流/账号状态", result.labels)

    def test_detects_hallucination_risk(self):
        case = self.make_case("能退款吗", "您的订单已经安排退款,3个工作日到账")
        features = CaseFeatures()
        result = apply_rules(case, features)
        self.assertIn("存在幻觉风险", result.risk_flags)


if __name__ == "__main__":
    unittest.main()
