"""Check the public examples against the same evidence as the Research page."""

import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

from compare_models import STUDY, comparison

HERE = Path(__file__).resolve().parent


class ExampleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = HERE.parent / "apps/anisometric/src/data/reviewed.json"
        cls.review = json.loads(source.read_text(encoding="utf-8"))

    def test_default_output(self):
        output = subprocess.check_output(
            [sys.executable, "-X", "utf8", HERE / "compare_models.py"], encoding="utf-8"
        )
        self.assertEqual(
            output,
            "Mean absolute error on held-out chemical systems\n"
            "Band gap (1,674 compositions)  0.460 → 0.368 eV\n"
            "Critical temperature (3,033 compositions)  12.09 → 10.76 K\n",
        )

    def test_json_output(self):
        output = subprocess.check_output([sys.executable, HERE / "compare_models.py", "--json"])
        records = json.loads(output)
        cases = [
            ("Band gap", "eV", self.review["gaps"]["all"]),
            ("Critical temperature", "K", self.review["tc"]),
        ]
        self.assertIsInstance(records, list)
        for record, (task, units, expected) in zip(records, cases, strict=True):
            with self.subTest(task=task):
                self.assertEqual(record["task"], task)
                self.assertEqual(record["units"], units)
                self.assertEqual(record["compositions"], expected["n"])
                self.assertAlmostEqual(record["reference_mae"], expected["reference"], places=12)
                self.assertAlmostEqual(record["selected_mae"], expected["selected"], places=12)

    def test_published_comparisons(self):
        cases = [
            ("stage_b", "candidate", "O0", "E1a_mean", "mae_mean", self.review["gaps"]["all"]),
            ("tc/stage_b", "pipeline", "O0_Tc", "T_lgbm_D3", "MAE_K", self.review["tc"]),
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
