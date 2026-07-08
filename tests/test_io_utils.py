import json
import tempfile
import unittest
from pathlib import Path

from customer_reply_eval.io_utils import join_cases, load_auto_replies, load_human_refs


class IoUtilsTest(unittest.TestCase):
    def test_load_and_join_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            auto_path = root / "auto.json"
            ref_path = root / "ref.json"
            auto_path.write_text(
                json.dumps([{"id": "case_01", "user_question": "Q", "auto_reply": "A"}], ensure_ascii=False),
                encoding="utf-8",
            )
            ref_path.write_text(
                json.dumps([{"id": "case_01", "human_reference": "H", "annotator_notes": "N"}], ensure_ascii=False),
                encoding="utf-8",
            )

            cases = join_cases(load_auto_replies(auto_path), load_human_refs(ref_path))

        self.assertEqual(len(cases), 1)
        self.assertEqual(cases[0].id, "case_01")
        self.assertEqual(cases[0].human_reference, "H")

    def test_join_rejects_missing_reference(self):
        with self.assertRaises(ValueError):
            join_cases(
                auto_replies=[{"id": "case_01", "user_question": "Q", "auto_reply": "A"}],
                human_refs=[],
            )


if __name__ == "__main__":
    unittest.main()
