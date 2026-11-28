import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image

from sceneset.common import ROOT


def cli(*args):
    output = subprocess.check_output(
        [sys.executable, "-m", "sceneset", *map(str, args)], cwd=ROOT, text=True
    )
    return json.loads(output)


class InspectionEntryPoints(unittest.TestCase):
    def test_new_images_to_review_queue_to_estimate(self):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / f"view{i}.png" for i in range(3)]
            for i, path in enumerate(paths):
                Image.new("L", (128, 320), 100 + i).save(path)
            prediction = cli("score", paths[0])
            self.assertTrue(0 <= prediction["rank_score"] <= 1)
            self.assertTrue(0 <= prediction["tile_row"] < prediction["grid_rows"])
            queue = cli("queue", "--budget", 2, "--seed", 271, *paths)
            self.assertEqual(queue["eligible_views"], 3)
            self.assertEqual(
                [r["inclusion_probability"] for r in queue["selected"]], [1, 0.5]
            )
            for row in queue["selected"]:
                row["positive"] = int(row["reason"] == "audit")
            manifest = Path(tmp) / "labeled.json"
            manifest.write_text(json.dumps([queue]))
            self.assertAlmostEqual(cli("estimate", manifest)["estimated_share"], 2 / 3)
