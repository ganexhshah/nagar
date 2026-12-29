# Research B: Available Road-Damage Datasets & Licence Register

**Status:** Completed (Initial Dataset Investigation v0.1)  
**Date:** 2026-12-29  
**Aligned with:** [AI_RESEARCH.md](../../AI_RESEARCH.md), [ATTRIBUTION.md](../../../ATTRIBUTION.md)

---

## Purpose

Before training any baseline model, NAGAR-X must verify **dataset quality, camera viewpoint, class alignment, split integrity, and legal licensing**. This research package investigates the three primary public dataset sources:

1. [01 — RDD2022 (Road Damage Dataset 2022)](01-rdd2022.md)
2. [02 — Roboflow Universe Road-Damage Datasets](02-roboflow-universe.md)
3. [03 — Kaggle Road-Damage & Pothole Datasets](03-kaggle-datasets.md)

---

## Dataset & Licence Register (v0.1)

| Source / Dataset | Size & Scope | Annotation Type | License | Recommended Role in NAGAR-X |
|---|---|---|---|---|
| **RDD2022** (Seki Lab / CRDDC 2022) | 47,420 images, 55,007 training labels across 6 countries (incl. **9,665 India images**) | Bounding boxes (`D00`, `D10`, `D20`, `D40`) | **CC BY-SA 4.0** | **Primary Phase 1 baseline & pretraining dataset.** Verify ShareAlike terms if redistributing derivative datasets. |
| **Roboflow Universe** (community road/pothole datasets) | Varies (hundreds to thousands of images per project) | Bounding boxes / polygons (YOLO, COCO, VOC exports) | Usually **CC BY 4.0** *(must verify per project + upstream provenance)* | **Secondary / exploratory only.** Never trust pre-augmented splits; inspect for duplicates, scraped images, and label noise. |
| **Kaggle** (RDD2022 mirrors + small pothole sets, e.g., Atulya Kumar) | Varies (hundreds of images for classification sets; full mirrors of RDD2022) | Classification (`normal`/`pothole`) or bounding boxes | Varies (**CC0**, **CC BY-SA 4.0**, or unverified) | **Use official upstream sources (Figshare/GitHub) over Kaggle mirrors** when possible; small CC0 sets are useful only for quick smoke tests. |

---

## Mandatory Dataset Vetting Checklist (Before Importing Any Dataset)

Before adding any public dataset to `ml/datasets/`:
1. **Verify upstream provenance & license:** Confirm the uploader actually owns or has rights to redistribute the images (avoid unverified web scrapes).
2. **Inspect viewpoint:** Separate **forward-facing vehicle/smartphone dashcam** views from **top-down drone/handheld** views (e.g., `RDD2022 China_D` is drone imagery and should not be mixed blindly with dashcam evaluation).
3. **Eliminate leakage:** Reject pre-augmented splits. Deduplicate near-identical frames and split strictly by **route / session / geography**.
4. **Standardize class map:** Map all labels to NAGAR-X canonical classes (`pothole`, `longitudinal_crack`, `transverse_crack`, optional `alligator_cracking`).
5. **Log attribution:** Record authors, official URL, version, and license in [ATTRIBUTION.md](../../../ATTRIBUTION.md).

---

## Recommended Phase 1 Data Strategy

1. **Start with official RDD2022** (from Figshare / Seki Lab GitHub) as the reproducible Phase 1 baseline.
2. **Prioritize the India + Japan + China_M subsets** when analyzing domain transfer to Nepal's road-level vehicle/smartphone viewpoints (keep `China_D` drone images separated).
3. **Do not claim Nepal readiness** from any public dataset—use Phase 1 solely to validate the training/evaluation/ONNX pipeline before Phase 2 local Nepal data collection.
