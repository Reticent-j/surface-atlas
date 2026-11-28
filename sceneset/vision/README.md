# 2 · Surface defect localization

**Decision.** Rank the photographed surfaces of a component, then point an inspector toward the most suspicious region. A dark elongated feature can indicate a fissure. Texture and part boundaries can also generate high responses.

## Model

1. Resize each grayscale image to 128 × 320. Estimate local contrast against a Gaussian-smoothed background.
2. Average dark-line responses along five slopes at two lengths. Pool peak and mean response plus local texture into seven features for each of 640 tiles.
3. Mark a tile positive if its area-averaged reference mask covers at least 1%. Fit an L2-regularized logistic regression on training tiles with training-only standardization.
4. Score an image by the mean of its three highest tile scores. Return the peak tile on a 40-row by 16-column grid. The aggregate supports ranking. It has no image-level probability calibration.

Each retained component belongs to exactly one published holdout fold. The scaler and coefficients are fitted on the other two folds. Evaluation uses one out-of-fold prediction per distinct photograph. The exported inference model is separately refitted on all 383 views. Test images and masks supply evaluation outcomes only within their respective folds.

| Fold | Views | Marked | Model AP | Single long-line filter AP |
| --- | ---: | ---: | ---: | ---: |
| 0 | 135 | 18 | 0.909 | 0.859 |
| 1 | 136 | 18 | 0.838 | 0.819 |
| 2 | 112 | 14 | 0.823 | 0.815 |
| Pooled | 383 | 50 | **0.847** | **0.822** |

Pooled AUROC was 0.956. On 45 of the 50 marked photographs, the model's highest-scoring tile met the mask-coverage criterion. The paired AP gain was 0.025. Its 95% component-bootstrap percentile interval spanned −0.034 to +0.087 across 2,000 resamples with fixed out-of-fold predictions. These results leave uncertainty about the learned model's advantage over the simpler filter. [Metrics](../../reports/vision.json) · [Held-out predictions](../../reports/predictions.json)

## Two missed inspections

At a budget of two, the model missed components `kos01` and `kos12`. Both marked P5 views ranked third. The false-alarm crops at rank one illustrate how local texture and an object boundary can receive a high score. Gold contours trace manual annotations. Teal boxes mark model peaks. Crops are centered on the model peak for unmarked views and on the annotation for marked views.

![Two missed items with their highest-ranked unmarked view and third-ranked marked view](../../reports/missed-surfaces.png)

## Run

After Project 1, run `python -m sceneset vision`. For a new grayscale or RGB photograph of a comparable surface, run `python -m sceneset score path/to/surface.jpg`. Coordinates are zero-based. Multiplying the tile column and row by the original width/16 and height/40 gives its upper-left location. [Features](features.py) · [Portable model](../../reports/model.json)
