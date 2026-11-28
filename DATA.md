# Data and attribution

Kolektor Group d.o.o. provided and annotated the photographs of electrical commutator surfaces. The University of Ljubljana Visual Cognitive Systems Laboratory distributes the fine-annotation release of KolektorSDD. The authors selected defective components and photographed their surfaces under controlled conditions. A view can be clear even when another view of the same item contains a defect. [Dataset and license information](https://www2.vicos.si/resources/kolektorsdd/)

Domen Tabernik, Samo Šela, Jure Skvarč and Danijel Skočaj. “Segmentation-Based Deep-Learning Approach for Surface-Defect Detection.” *Journal of Intelligent Manufacturing*. [Paper](https://doi.org/10.1007/s10845-019-01476-x)

The source dataset uses [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The resized thumbnails, annotated crops, fitted weights, and data-derived reports in `reports/` are shared under the same terms. The authors request direct contact for commercial use. Surface Atlas is an independent educational analysis.

| Input | SHA-256 |
| --- | --- |
| [Fine masks and images](https://data.vicos.si/datasets/KSDD/KolektorSDD.zip) | `65dc621693418585de9c4467d1340ea7958a6181816f0dc2883a1e8b61f9d4dc` |
| [Author-provided splits](https://data.vicos.si/datasets/KSDD/KolektorSDD-training-splits.zip) | `8ec637bf01be6d97254d9885abea9e5f32eda0387ebc356be24ab6bc0c3b0db2` |

The build verifies both archives before ingestion. It decodes photographs in memory, validates paired mask dimensions, and retains the original view IDs for traceability. All grayscale mask values greater than zero count as marked. The catalog preserves the full source. Evaluation retains the lexicographically first key for each distinct photograph digest. Its folds follow the published assignment for the retained keys.

Thumbnails are resized and tiled. The failure gallery crops the originals, outlines manual masks in gold, and overlays the highest-scoring model tile in teal. The blur experiment applies a synthetic image transform to the original camera captures. The portfolio contains no company or internship data.
