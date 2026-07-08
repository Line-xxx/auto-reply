import json
import unittest

from customer_reply_eval.llm_judge import parse_judge_json


class LlmJudgeTest(unittest.TestCase):
    def test_parse_judge_json_valid(self):
        """Test parsing valid JSON response."""
        response = """
        {
          "scores": {
            "accuracy": 4,
            "usefulness": 3,
            "tone": 4,
            "groundedness": 5
          },
          "labels": ["整体可接受"],
          "risk_flags": [],
          "evidence": ["回复内容准确"],
          "recommendation": "可以考虑更主动",
          "confidence": 0.9
        }
        """
        result = parse_judge_json(response)
        self.assertEqual(result.scores.accuracy, 4)
        self.assertEqual(result.scores.usefulness, 3)
        self.assertEqual(result.recommendation, "可以考虑更主动")
        self.assertEqual(result.confidence, 0.9)

    def test_parse_judge_json_with_markdown(self):
        """Test parsing JSON wrapped in markdown code blocks."""
        response = """
        好的，这是评估结果：

        ```json
        {
          "scores": {
            "accuracy": 3,
            "usefulness": 2,
            "tone": 3,
            "groundedness": 4
          },
          "labels": ["泛泛回答"],
          "risk_flags": [],
          "evidence": ["回复较为通用"],
          "recommendation": "应主动查询具体信息",
          "confidence": 0.85
        }
        ```

        以上就是评估结果。
        """
        result = parse_judge_json(response)
        self.assertEqual(result.scores.accuracy, 3)
        self.assertIn("泛泛回答", result.labels)

    def test_parse_judge_json_invalid_score(self):
        """Test that invalid scores raise ValueError."""
        response = """
        {
          "scores": {
            "accuracy": 6,
            "usefulness": 3,
            "tone": 4,
            "groundedness": 5
          },
          "labels": [],
          "risk_flags": [],
          "evidence": [],
          "recommendation": "",
          "confidence": 0.9
        }
        """
        with self.assertRaises(ValueError):
            parse_judge_json(response)

    def test_parse_judge_json_missing_json(self):
        """Test that response without JSON raises ValueError."""
        response = "这个回复质量不错"
        with self.assertRaises(ValueError):
            parse_judge_json(response)


if __name__ == "__main__":
    unittest.main()
