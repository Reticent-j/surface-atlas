"""Build the offline review workbench and a standalone decision figure."""

from collections import defaultdict
from io import BytesIO
import json
import random
from zipfile import ZipFile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from PIL import Image
from sklearn.metrics import precision_recall_curve

from ..atlas import PHOTOS, mask_key
from ..vision.features import GRID
from ..common import RAW, REPORTS, write_json
from .policy import estimate, evaluate, select_audit


def fixture():
    rows = json.loads((REPORTS / "predictions.json").read_text())
    conditions = {
        r["image_key"]: r for r in json.loads((REPORTS / "conditions.json").read_text())
    }
    for row in rows:
        row.update(conditions[row["image_key"]])
    return rows


def make_sheet(rows, items):
    width, height = 88, 216
    canvas = Image.new("RGB", (width * 8, height * len(items)), "#ebeae3")
    index = {item: i for i, item in enumerate(items)}
    with ZipFile(RAW / PHOTOS) as archive:
        for row in rows:
            with Image.open(BytesIO(archive.read(row["image_key"]))) as image:
                thumb = image.convert("RGB").resize(
                    (width, height), Image.Resampling.LANCZOS
                )
            canvas.paste(
                thumb, (width * row["position"], height * index[row["component_id"]])
            )
    canvas.save(REPORTS / "views.jpg", quality=83, optimize=True)


def decision_figure(rows, curves):
    fig, axes = plt.subplots(1, 2, figsize=(10.6, 4.2), layout="constrained")
    colors = ["#006f68", "#bf552a", "#6c7785"]
    truth = [r["positive"] for r in rows]
    for field, name, color in zip(
        ("score", "line_baseline"), ("Patch model", "Line filter"), colors
    ):
        precision, recall, _ = precision_recall_curve(truth, [r[field] for r in rows])
        axes[0].step(recall, precision, where="post", label=name, lw=2, color=color)
    axes[0].axhline(
        sum(truth) / len(rows), color=colors[2], ls=":", label="Marked-view share"
    )
    axes[0].set(
        xlabel="Recall across views", ylabel="Precision", ylim=(0, 1.04), xlim=(0, 1)
    )
    axes[0].set_title(
        "Can a reviewer find a marked view?", loc="left", fontweight="bold"
    )
    for field, name, color in zip(
        ("found", "audit_expected", "uniform_expected"),
        ("Ranked", "Ranked + audit", "Uniform"),
        colors,
    ):
        axes[1].plot(
            range(1, 9),
            [v[field] / v["components"] for v in curves["score"]],
            marker="o",
            ms=4,
            color=color,
            lw=2,
            label=name,
        )
    axes[1].set(
        xlabel="Views reviewed per component",
        ylabel="Share of components captured",
        xticks=range(1, 9),
        ylim=(0, 1.04),
    )
    axes[1].set_title("What does one more view buy?", loc="left", fontweight="bold")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.16)
    axes[0].legend(framealpha=1, edgecolor="none", loc="lower left", fontsize=8)
    axes[1].legend(framealpha=1, edgecolor="none", loc="lower right", fontsize=8)
    fig.savefig(REPORTS / "decision-curves.png", dpi=165)
    plt.close(fig)


def error_gallery(rows):
    grouped = defaultdict(list)
    for r in rows:
        grouped[r["component_id"]].append(r)
    examples = []
    for group in grouped.values():
        ranked = sorted(group, key=lambda r: (-r["score"], r["position"]))
        if not any(r["positive"] for r in ranked[:2]):
            marked = next((r for r in ranked if r["positive"]), None)
            if marked:
                examples.extend([(ranked[0], 1), (marked, ranked.index(marked) + 1)])
    if not examples:
        return
    fig, axes = plt.subplots(
        1, len(examples), figsize=(3 * len(examples), 3.4), layout="constrained"
    )
    with ZipFile(RAW / PHOTOS) as archive:
        for ax, (r, rank) in zip(np.atleast_1d(axes), examples):
            with Image.open(BytesIO(archive.read(r["image_key"]))) as source:
                image = np.asarray(source.convert("L"))
            h, w = image.shape
            y, x = divmod(r["peak_tile"], GRID[1])
            tw, th = w / GRID[1], h / GRID[0]
            cx, cy = (x + 0.5) * tw, (y + 0.5) * th
            ax.imshow(image, cmap="gray", vmin=0, vmax=255)
            ax.add_patch(
                Rectangle(
                    (x * tw, y * th), tw, th, fill=False, color="#08a99b", linewidth=2
                )
            )
            if r["positive"]:
                with Image.open(
                    BytesIO(archive.read(mask_key(r["image_key"])))
                ) as source:
                    mask = np.asarray(source.convert("L")) > 0
                ax.contour(mask, levels=[0.5], colors=["#ffa227"], linewidths=1.2)
                yy, xx = np.nonzero(mask)
                cx, cy = xx.mean(), yy.mean()
            cx, cy = np.clip(cx, 150, w - 150), np.clip(cy, 150, h - 150)
            ax.set(xlim=(cx - 150, cx + 150), ylim=(cy + 150, cy - 150))
            ax.axis("off")
            ax.set_title(
                f"{r['component_id']} / P{r['position']} · rank {rank}", fontsize=11
            )
    fig.suptitle(
        "When two reviews miss the defect", x=0.01, ha="left", fontweight="bold"
    )
    fig.savefig(REPORTS / "missed-surfaces.png", dpi=145)
    plt.close(fig)


def run():
    rows = fixture()
    curves = {
        field: [evaluate(rows, field, k) for k in range(1, 9)]
        for field in ("score", "blur2", "blur5")
    }
    write_json(REPORTS / "policy.json", curves)
    items = sorted({r["component_id"] for r in rows})
    rng = random.Random(847)
    sample = []
    for item in items:
        group = [r for r in rows if r["component_id"] == item]
        picks = select_audit(group, 2, rng.getrandbits(64))
        sample.append(
            {
                "component_id": item,
                "eligible_views": len(group),
                "selected": [
                    {
                        k: r[k]
                        for k in (
                            "position",
                            "positive",
                            "reason",
                            "inclusion_probability",
                        )
                    }
                    for r in picks
                ],
            }
        )
    write_json(REPORTS / "audit-sample.json", sample)
    write_json(REPORTS / "audit-estimate.json", estimate(sample))
    make_sheet(rows, items)
    decision_figure(rows, curves)
    error_gallery(rows)
    by_item = defaultdict(list)
    for r in rows:
        by_item[r["component_id"]].append(
            {k: r[k] for k in ("position", "positive", "score", "blur2", "blur5")}
        )
    payload = {"items": by_item, "curves": curves}
    (REPORTS / "dashboard-data.js").write_text(
        "const inspection = "
        + json.dumps(payload, separators=(",", ":"), allow_nan=False)
        + ";\n",
        encoding="utf-8",
    )
    print(
        f"Review: {curves['score'][0]['found']}/{len(items)} items captured with one ranked view"
    )
