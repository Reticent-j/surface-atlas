"""Fit a patch classifier and score views held out by physical component."""

from contextlib import closing
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

from ..atlas import PHOTOS, mask_key
from ..common import BUILD, RAW, REPORTS, connect, records, write_json
from .features import GRID, NAMES, image_features, target_tiles


def fit(features, labels):
    x = features.reshape(-1, len(NAMES))
    y = labels.ravel()
    scaler = StandardScaler().fit(x)
    clf = LogisticRegression(C=1.0, max_iter=400).fit(scaler.transform(x), y)
    # Fold preprocessing into the linear map for portable inference.
    coef = clf.coef_[0] / scaler.scale_
    intercept = clf.intercept_[0] - coef @ scaler.mean_
    return {
        "version": 1,
        "features": list(NAMES),
        "coef": coef.tolist(),
        "intercept": float(intercept),
    }


def score(features, model):
    if model["features"] != list(NAMES) or model["version"] != 1:
        raise ValueError("Incompatible feature contract")
    heat = expit(features @ np.array(model["coef"]) + model["intercept"])
    return np.partition(heat, -3, axis=-1)[..., -3:].mean(axis=-1), np.argmax(
        heat, axis=-1
    )


def score_image(path):
    model = json.loads((REPORTS / "model.json").read_text())
    with Image.open(path) as image:
        value, location = score(image_features(image), model)
    return {
        "rank_score": float(value),
        "tile_row": int(location // GRID[1]),
        "tile_column": int(location % GRID[1]),
        "grid_rows": GRID[0],
        "grid_columns": GRID[1],
    }


def summarize(rows):
    y = [r["positive"] for r in rows]
    return {
        "views": len(rows),
        "positive": sum(y),
        "average_precision": float(
            average_precision_score(y, [r["score"] for r in rows])
        ),
        "line_baseline_ap": float(
            average_precision_score(y, [r["line_baseline"] for r in rows])
        ),
        "auroc": float(roc_auc_score(y, [r["score"] for r in rows])),
        "top_tile_hits": sum(r["hit"] for r in rows),
    }


def paired_ap_interval(rows):
    groups = {}
    for i, row in enumerate(rows):
        groups.setdefault(row["component_id"], []).append(i)
    clusters = list(groups.values())
    y = np.array([r["positive"] for r in rows])
    learned = np.array([r["score"] for r in rows])
    simple = np.array([r["line_baseline"] for r in rows])
    rng = np.random.default_rng(512)
    gains = []
    for _ in range(2000):
        ids = rng.integers(len(clusters), size=len(clusters))
        indices = np.concatenate([clusters[i] for i in ids])
        gains.append(
            average_precision_score(y[indices], learned[indices])
            - average_precision_score(y[indices], simple[indices])
        )
    return np.quantile(gains, [0.025, 0.975]).tolist()


def run():
    with closing(connect()) as db:
        rows = records(
            db,
            """SELECT component_id, position, image_key, fold, positive
                             FROM analysis_view ORDER BY component_id, position""",
        )
    features, labels = [], []
    with ZipFile(RAW / PHOTOS) as archive:
        for row in rows:
            with Image.open(BytesIO(archive.read(row["image_key"]))) as image:
                features.append(image_features(image))
            with Image.open(BytesIO(archive.read(mask_key(row["image_key"])))) as mask:
                labels.append(target_tiles(mask))
    x, y = np.stack(features), np.stack(labels)
    folds = np.array([r["fold"] for r in rows])
    fold_models = {}
    for fold in sorted(set(folds)):
        test = folds == fold
        model = fit(x[~test], y[~test])
        fold_models[str(fold)] = model
        values, locations = score(x[test], model)
        for i, value, location in zip(np.flatnonzero(test), values, locations):
            rows[i].update(
                score=float(value),
                peak_tile=int(location),
                hit=int(y[i, location]),
                line_baseline=float(x[i, :, NAMES.index("long_line_peak")].max()),
            )
    write_json(BUILD / "fold_models.json", fold_models)
    write_json(REPORTS / "model.json", fit(x, y))
    write_json(REPORTS / "predictions.json", rows)
    metrics = {
        "pooled": summarize(rows),
        "ap_gain_interval": paired_ap_interval(rows),
        "by_fold": [summarize([r for r in rows if r["fold"] == f]) for f in range(3)],
    }
    write_json(REPORTS / "vision.json", metrics)
    print(
        f"Vision: held-out average precision {metrics['pooled']['average_precision']:.3f}"
    )
