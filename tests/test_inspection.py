import json
from itertools import combinations, groupby
from math import isclose
import unittest

import numpy as np
from PIL import Image
from sklearn.metrics import average_precision_score

from sceneset.common import REPORTS
from sceneset.experiment import paired_effect
from sceneset.review.policy import estimate, evaluate, select_audit
from sceneset.vision import fit, score
from sceneset.vision.features import NAMES, image_features, target_tiles


def load(name):
    return json.loads((REPORTS / name).read_text())


class FeatureTests(unittest.TestCase):
    def test_blank_frame_and_binary_mask(self):
        image = Image.new("L", (500, 1250), 110)
        features = image_features(image)
        self.assertEqual(features.shape, (640, len(NAMES)))
        self.assertTrue(np.isfinite(features).all())
        self.assertTrue(np.allclose(features[:, :6], 0))
        mask = Image.new("L", (128, 320), 0)
        mask.paste(85, (0, 0, 8, 8))
        self.assertEqual(np.flatnonzero(target_tiles(mask)).tolist(), [0])

    def test_model_inference_single_and_batch_agree(self):
        rng = np.random.default_rng(42)
        x = rng.normal(size=(4, 10, len(NAMES)))
        model = fit(x, x[:, :, 0] > 0)
        batch, peaks = score(x, model)
        for i, features in enumerate(x):
            value, peak = score(features, model)
            self.assertAlmostEqual(float(value), batch[i])
            self.assertEqual(peak, peaks[i])


class DesignTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {
                "component_id": "x",
                "position": i,
                "score": 4 - i,
                "positive": int(i == 2),
            }
            for i in range(4)
        ]

    def test_expectation_matches_enumeration(self):
        result = evaluate(self.rows, "score", 2)
        random_capture = [
            any(r["positive"] for r in sample) for sample in combinations(self.rows, 2)
        ]
        self.assertAlmostEqual(result["uniform_expected"], np.mean(random_capture))
        samples = []
        fixed = dict(self.rows[0], reason="rank", inclusion_probability=1)
        for r in self.rows[1:]:
            audit = dict(r, reason="audit", inclusion_probability=1 / 3)
            samples.append(
                estimate([{"eligible_views": 4, "selected": [fixed, audit]}])[
                    "estimated_share"
                ]
            )
        self.assertAlmostEqual(np.mean(samples), 0.25)
        self.assertAlmostEqual(np.std(samples), result["ht_share_sd"])
        self.assertAlmostEqual(result["audit_expected"], 1 / 3)

    def test_budget_caps_ties_and_seed(self):
        rows = [dict(row, score=1) for row in reversed(self.rows)]
        selected = select_audit(rows, 8, 2026)
        self.assertEqual([r["position"] for r in selected], [0, 1, 2, 3])
        self.assertTrue(all(r["inclusion_probability"] == 1 for r in selected))
        self.assertEqual(select_audit(rows, 2, 7), select_audit(rows, 2, 7))
        self.assertEqual(evaluate(rows, "score", 8)["ht_share_sd"], 0)
        with self.assertRaises(ValueError):
            select_audit(rows, 0, 1)
        with self.assertRaises(ValueError):
            estimate(
                [{"eligible_views": 4, "selected": [dict(selected[0], reason="audit")]}]
            )

    def test_paired_counterfactuals(self):
        effect = paired_effect([-1, 0, 0, 1])
        self.assertEqual(
            (effect["difference"], effect["lost"], effect["gained"]), (0, 1, 1)
        )
        self.assertEqual(paired_effect([0, 0])["exact_mcnemar_p"], 1)


class PublishedEvidenceTests(unittest.TestCase):
    def test_source_accounting_and_grouped_holdouts(self):
        catalog = load("catalog.json")
        self.assertEqual(sum(c["views"] for c in catalog["components"]), 399)
        self.assertEqual(len(catalog["duplicates"]), 16)
        self.assertTrue(
            all(d["copies"] == 2 and d["folds"] == 2 for d in catalog["duplicates"])
        )
        rows = load("predictions.json")
        self.assertEqual(len({r["image_key"] for r in rows}), 383)
        self.assertEqual(sum(r["positive"] for r in rows), 50)
        self.assertFalse(
            {d["other"] for d in catalog["duplicates"]} & {r["image_key"] for r in rows}
        )
        for _, g in groupby(rows, key=lambda r: r["component_id"]):
            self.assertEqual(len({r["fold"] for r in g}), 1)

    def test_regenerated_metrics_and_decisions(self):
        rows = load("predictions.json")
        ap = average_precision_score(
            [r["positive"] for r in rows], [r["score"] for r in rows]
        )
        self.assertAlmostEqual(ap, load("vision.json")["pooled"]["average_precision"])
        self.assertGreater(ap, 0.80)
        conditions = {r["image_key"]: r for r in load("conditions.json")}
        for r in rows:
            r.update(conditions[r["image_key"]])
        for field, curve in load("policy.json").items():
            for k, result in enumerate(curve, 1):
                fresh = evaluate(rows, field, k)
                for key in result:
                    self.assertTrue(isclose(result[key], fresh[key], abs_tol=1e-12))
            self.assertEqual(curve[-1]["reviewed"], len(rows))
            self.assertEqual(curve[-1]["found"], 48)
        self.assertEqual(load("policy.json")["score"][1]["found"], 46)
        self.assertEqual(
            estimate(load("audit-sample.json")), load("audit-estimate.json")
        )

    def test_experiment_matches_scores(self):
        rows = load("experiment.json")
        for key in ("blur2", "blur5"):
            observed = [r[key] - r["score"] for r in rows["paired_items"]]
            self.assertEqual(paired_effect(observed), rows["effects"][key])


if __name__ == "__main__":
    unittest.main()
