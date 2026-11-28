# 4 · Review allocation and audit

**Decision.** Spend a fixed number of view reviews per component. The retrieval objective is to see at least one marked surface. The monitoring objective is to estimate the fraction of eligible views that are marked. A queue optimized for retrieval oversamples suspicious views.

| Slots per item | Views opened | Ranked captures | Ranked + audit, expected | Uniform, expected |
| --- | ---: | ---: | ---: | ---: |
| 1 | 48 | 40 | 6.27 | 6.27 |
| 2 | 96 | 46 | 41.14 | 12.46 |
| 3 | 144 | 48 | 46.33 | 18.59 |

At two slots, the second ranked review adds six captures to the first slot's 40. A third slot adds two more at the cost of 48 more view reviews. For an inspection team reporting a population metric, one random slot gives every view a known, positive chance of selection. The dashboard evaluates budgets through a full census, with the seven-view component capped at its actual inventory. [Workbench](../../reports/index.html) · [Budget curves](../../reports/policy.json)

## Sampling design

For an item with *n* views, *m* marked views and *k* available slots, uniform sampling without replacement captures the item with probability **1 − C(n−m,k) / C(n,k)**. Ranked review takes the top *k* scores. The audit policy takes the top *k−1* with certainty, then samples one of the remaining *R = n−k+1* views uniformly. Ties are broken by position. Expected outcomes can be calculated exactly on the labeled benchmark.

For each reviewed view, divide its binary label by its inclusion probability, sum across components, then divide by the full eligible view count. This Horvitz–Thompson estimator is design-unbiased for marked-view share when randomized draws follow the recorded probabilities and every selected view receives a correct label.

At two slots, the unweighted marked share in the mixed review queue is **43.15% in expectation**. The actual eligible share is **50 / 383 = 13.05%**. Under independent draws across components the weighted estimator has a design standard deviation of **2.02 percentage points**. The sample shipped with the repository gives **12.27%**. Its sampling error is observable here because the benchmark labels every view. The exact design variance uses those full labels and is a retrospective benchmark quantity.

## Use it

After Projects 1–3, run `python -m sceneset review` and open `reports/index.html`. The report works offline. Change the viewing condition, review budget, or component to inspect which source views enter the ranked queue.

For a new component, pass its image paths to `python -m sceneset queue --budget 2 --seed 273 view0.jpg view1.jpg view2.jpg`. The command assigns tie-break positions in sorted path order and emits a JSON queue with a reason and inclusion probability for every selected view. Use independently generated seeds across components and retain the original queue. Add a binary `positive` label to each selected view, place all completed queues in a JSON array, and run `python -m sceneset estimate labeled-queues.json`. The included sample exercises this workflow. [Audit sample](../../reports/audit-sample.json) · [Estimator output](../../reports/audit-estimate.json)

**Scope.** All source items were already known defective. This supports review-budget analysis within those items. Factory yield, inspector labor savings, and the false-reject rate on clean components require representative production sampling and human review measurements.
