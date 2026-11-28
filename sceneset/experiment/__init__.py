"""Measure paired effects of controlled blur on the same component images."""

from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.stats import binomtest

from ..atlas import PHOTOS
from ..common import RAW, BUILD, REPORTS, write_json
from ..vision import score
from ..vision.features import image_features


def capture(rows, field, k):
    selected = sorted(rows, key=lambda r: (-r[field], r["position"]))[:k]
    return int(any(r["positive"] for r in selected))


def paired_effect(deltas):
    deltas = np.array(deltas, dtype=float)
    rng = np.random.default_rng(2801)
    means = rng.choice(deltas, size=(10000, len(deltas)), replace=True).mean(axis=1)
    lost, gained = int((deltas < 0).sum()), int((deltas > 0).sum())
    p = binomtest(lost, lost + gained, 0.5).pvalue if lost + gained else 1.0
    return {
        "difference": float(deltas.mean()),
        "interval": np.quantile(means, [0.025, 0.975]).tolist(),
        "lost": lost,
        "gained": gained,
        "exact_mcnemar_p": float(p),
    }


def run():
    rows = json.loads((REPORTS / "predictions.json").read_text())
    models = json.loads((BUILD / "fold_models.json").read_text())
    with ZipFile(RAW / PHOTOS) as archive:
        for r in rows:
            with Image.open(BytesIO(archive.read(r["image_key"]))) as image:
                for radius in (2, 5):
                    features = image_features(image, blur=radius)
                    value, _ = score(features, models[str(r["fold"])])
                    r[f"blur{radius}"] = float(value)
    items = sorted({r["component_id"] for r in rows})
    result = []
    for item in items:
        views = [r for r in rows if r["component_id"] == item]
        result.append(
            {
                "component_id": item,
                **{key: capture(views, key, 1) for key in ("score", "blur2", "blur5")},
            }
        )
    effects = {
        key: paired_effect([r[key] - r["score"] for r in result])
        for key in ("blur2", "blur5")
    }
    write_json(
        REPORTS / "experiment.json", {"effects": effects, "paired_items": result}
    )
    write_json(
        REPORTS / "conditions.json",
        [{k: r[k] for k in ("image_key", "blur2", "blur5")} for r in rows],
    )
    print(
        f"Experiment: paired blur interventions on {len(items)} unique component image sets"
    )
