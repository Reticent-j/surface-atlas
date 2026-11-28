# 1 · Inspection catalog

**Decision.** Define one traceable inspection view and determine which photographs can safely enter a model evaluation. The source archive has 399 images of 50 component IDs. Of those images, 52 carry a nonempty fine mask. The audit found only 383 distinct JPEG byte streams.

| Finding | Evidence | Treatment |
| --- | --- | --- |
| Source IDs `kos01` and `kos26` share eight photographs | All eight hashes match across published folds. Their marked P5 masks cover 1,143 and 1,706 pixels. | Retain `kos01` in analysis. Both annotations stay in the source catalog. |
| Source IDs `kos27` and `kos34` share eight photographs | The marked P0 masks cover 4,087 and 2,988 pixels on identical image bytes. | Retain `kos27` under the same first-key rule. |
| `kos21` has seven views | P7 is absent. | Use seven as its maximum review budget. |
| Marked pixels occupy 168,045 of 251,079,500 source pixels | A background-only pixel classifier would exceed 99.9% accuracy. | Use view average precision, localization hits, and component capture downstream. |

**Design.** The database records folds once per component and keys every view by component and position. A second identifier hashes the original image payload. The loader checks archive hashes, exact mask pairing, dimensions, valid positions, referential integrity, and SQLite integrity before replacing the local catalog. A nonzero mask value indicates a marked pixel, including annotations with intensity 85.

**Handoff.** The `inventory` view exposes the full source. The `analysis_view` view retains the first image key for each digest. The final cohort has 48 retained component IDs, 383 views, and 50 marked views. Byte-level hashing can establish exact duplication. Near-duplicate imagery would require an additional similarity audit. [SQL schema](schema.sql) · [Audit queries](audit.sql) · [Published audit](../../reports/catalog.json)

## Run

```sh
python -m sceneset fetch
python -m sceneset atlas
python -m sqlite3 build/scenes.sqlite "SELECT * FROM position_profile;"
```
