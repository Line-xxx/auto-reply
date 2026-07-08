import unittest

from customer_reply_eval.schema import MetricScores


class MetricScoresTest(unittest.TestCase):
    def test_validate_accepts_zero_to_five(self):
        MetricScores(accuracy=5, usefulness=4, tone=3, groundedness=0).validate()

    def test_validate_rejects_out_of_range_score(self):
        with self.assertRaises(ValueError):
            MetricScores(accuracy=6, usefulness=4, tone=3, groundedness=2).validate()


if __name__ == "__main__":
    unittest.main()
