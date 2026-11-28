# Surface Atlas

Four consecutive data science projects in industrial quality inspection. An electrical component can have eight photographed surfaces and a defect visible on just one. If an inspector can open two views, which two should they see?

**Reviewing the two highest-ranked views found a marked surface on 46 of 48 held-out component image sets.** That used 96 of 383 unique views. Uniform sampling at the same budget would find a defect on 12.46 components in expectation. Every source component was selected for a known defect, so this measures review retrieval on the benchmark. A production defect rate requires a representative sample of production items. [Source and attribution](DATA.md)

![Held-out precision and recall alongside capture at each review budget](reports/decision-curves.png)

| Project | Decision | Result |
| --- | --- | --- |
| [1 · Inspection catalog](sceneset/atlas/README.md) | Which images can enter evaluation together? | Exact-image hashes exposed 16 duplicated photographs across published folds. The SQL catalog preserves the originals and supplies a deduplicated evaluation view. |
| [2 · Surface defect localization](sceneset/vision/README.md) | Where should the reviewer look? | A CPU patch classifier reached 0.847 average precision. Its highest-scoring tile overlapped a labeled defect tile on 45 of 50 marked views. |
| [3 · Camera blur experiment](sceneset/experiment/README.md) | How does blur change first-view capture? | A five-pixel Gaussian blur reduced capture from 40 to 34 of 48 items. The same held-out model scored each original and transformed view. |
| [4 · Review allocation and audit](sceneset/review/README.md) | How should a team spend a fixed review budget? | Two ranked views captured 46 items. Reserving the second slot for a random audit gives an expected 41.14 captures and supports estimation of the marked-view share. |

## Explore the work

Open `reports/index.html` locally to use the dashboard offline. Pick a component, vary the budget from one to eight views, and switch the imaging condition. The gold dots reveal human annotations after the ranking. The two components missed at a budget of two are visible in the failure gallery. [Inspection workbench](reports/index.html) · [Failure gallery](reports/missed-surfaces.png)

## Reproduce

Use Python 3.12 in a virtual environment. From the repository root, run

```sh
python -m pip install -r requirements.txt
python -m sceneset all
python -m unittest discover -s tests -v
```

The first build fetches two checksum-pinned public archives. Subsequent builds reuse them. The catalog lives in `build/scenes.sqlite`. Each numbered project documents its own command and upstream dependency. The bundled weights, evidence tables, and offline workbench are available immediately after cloning.

```sh
python -m sceneset score path/to/surface.jpg
python -m sceneset queue --budget 2 --seed 273 path/to/view0.jpg path/to/view1.jpg path/to/view2.jpg
python -m sceneset estimate reports/audit-sample.json
```

The scorer returns a ranking score and tile coordinates. The queue command takes views of **one** component and returns the selected views with inclusion probabilities. The estimator consumes labeled queues. GitHub Actions checks the committed evidence on pushes and pull requests. Its manual workflow rebuilds from the original archives. [Workflow](.github/workflows/verify.yml)

## Reading the results

A ranked queue assumes opening an annotated view reveals its defect. Human inspection time and detection errors are unmeasured. The item bootstrap intervals condition on the fitted cross-validation models. Generalization to a new line, material, or camera requires labeled measurements from that setting. The model is a review aid for an educational manufacturing benchmark.
