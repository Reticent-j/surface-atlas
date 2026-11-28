# 3 · Camera blur experiment

**Decision.** Quantify how a controlled loss of image sharpness changes the chance that the first reviewed view reveals a marked defect.

Each retained item supplies all of its views in three conditions. The control uses the original capture. Two interventions apply a Gaussian blur at native resolution with radius two or five pixels. The experiment holds the component, view inventory, annotation, budget, and fold-specific model fixed. After transforming every view, it reranks views within each component. This design observes both potential review outcomes for each item under the specified digital interventions.

| Condition | Items captured at one review | Lost vs original | Gained vs original | Paired change |
| --- | ---: | ---: | ---: | ---: |
| Original | 40 / 48 | — | — | — |
| Two-pixel blur | 40 / 48 | 0 | 0 | 0.0 pp |
| Five-pixel blur | 34 / 48 | 6 | 0 | −12.5 pp |

The five-pixel condition lost six previously captured items. A paired percentile bootstrap over 10,000 resamples of component IDs gave a 95% interval of −22.9 to −4.2 percentage points. The exact two-sided McNemar test on the six discordant pairs gave an unadjusted p-value of 0.03125. Both blur contrasts are exploratory. The two-pixel condition produced zero discordant outcomes, so the empirical bootstrap has zero spread for that contrast. New-item uncertainty remains.

**Interpretation.** The intervention establishes the effect of this image transform on this fixed review pipeline. A physical camera can also change noise, exposure, and focus nonuniformly. Production calibration would need comparable captures from the target line. Focus acceptance limits cannot be inferred from these two synthetic blur levels alone.

## Run

After Project 2, run `python -m sceneset experiment`. Each image uses the fold model that excluded its component. The per-image scores feed the budget analysis in Project 4. [Paired outcomes](../../reports/experiment.json) · [Image condition scores](../../reports/conditions.json)
