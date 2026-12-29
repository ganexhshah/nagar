# 02 — Roboflow Universe Road-Damage Datasets

**Platform:** [https://universe.roboflow.com/](https://universe.roboflow.com/)  
**Date:** 2026-12-29

---

## 1. What Roboflow Universe Offers

Roboflow Universe hosts hundreds of community-uploaded pothole and road-damage datasets (including well-known public pothole collections such as variants based on Atikur Rahman Chitholian's pothole dataset, RDD-derived re-uploads, and custom dashcam projects). It supports instant export in **YOLO, COCO JSON, and Pascal VOC XML** formats.

---

## 2. Licensing & Provenance Risks

- **Typical License:** Many public Universe projects are published under **CC BY 4.0** (free for commercial and non-commercial use with attribution, license link, and indication of changes).
- **Hidden Provenance Trap:** Because Universe is community-uploaded, some projects bundle images scraped from Google Images, YouTube dashcams, or other datasets without carrying over the original upstream license.
- **NAGAR-X Rule:** Never use a Roboflow Universe dataset in production or published benchmarks unless its original image provenance and license are clearly verified on the project page.

---

## 3. Data Quality & Leakage Traps

Community Roboflow exports frequently introduce three technical issues that inflate validation scores while hurting real-world Nepal performance:

1. **Augmentation Leakage:** Many public versions on Universe were exported with 3×–5× augmentations (rotations, flips, brightness, mosaic) applied *before* or inconsistently with splitting, causing near-identical copies of the same image to appear in both train and validation sets.
2. **Sequential Video Frame Leakage:** Dashcam frames extracted at high FPS often land in both train and val/test splits when split randomly (e.g., 70/15/15).
3. **Inconsistent Labeling:** Bounding boxes vary wildly between tight pothole craters and loose boxes covering whole road patches; shadows, wet patches, and manholes are often inconsistently labeled.

---

## 4. How NAGAR-X Should Use Roboflow Universe

- **Use for:** Quick prototyping, inspecting annotation conventions, or sourcing cleanly licensed **raw (unaugmented)** supplementary pothole images after manual visual inspection.
- **Always download raw/unaugmented versions** when available, run deduplication (e.g., perceptual hashing), and perform our own group-based splits locally in `ml/`.
- **Credit every used project** (creator name, project URL, version, and license) in [ATTRIBUTION.md](../../../ATTRIBUTION.md).
