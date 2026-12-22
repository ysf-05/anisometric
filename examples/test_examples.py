"""Check the public examples against the same evidence as the Research page."""

import csv
import json
import unittest
from pathlib import Path

from compare_models import STUDY, comparison

HERE = Path(__file__).resolve().parent


class ExampleTests(unittest.TestCase):
    def test_published_comparisons(self):
        source = HERE.parent / "apps/anisometric/src/data/reviewed.json"
        review = json.loads(source.read_text(encoding="utf-8"))
        cases = [
            ("stage_b", "candidate", "O0", "E1a_mean", "mae_mean", review["gaps"]["all"]),
            ("tc/stage_b", "pipeline", "O0_Tc", "T_lgbm_D3", "MAE_K", review["tc"]),
        ]
        for folder, column, baseline, model, metric, expected in cases:
            with self.subTest(model=model):
                count, reference, selected = comparison(
                    STUDY / folder, column, baseline, model, metric
                )
                self.assertEqual(count, expected["n"])
                self.assertAlmostEqual(reference, expected["reference"])
                self.assertAlmostEqual(selected, expected["selected"])

    def test_discover_candidates(self):
        with (HERE / "candidates.csv").open(newline="", encoding="utf-8") as source:
            reader = csv.DictReader(source)
            self.assertEqual(reader.fieldnames, ["formula", "user_id"])
            rows = list(reader)
        self.assertEqual(len(rows), 6)
        for key in ("formula", "user_id"):
            self.assertEqual(len({row[key].strip() for row in rows}), len(rows))
            self.assertTrue(all(row[key].strip() for row in rows))
