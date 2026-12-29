# 03 — Kaggle Road-Damage & Pothole Datasets

**Platform:** [https://www.kaggle.com/datasets](https://www.kaggle.com/datasets)  
**Date:** 2026-12-29

---

## 1. Types of Road-Damage Datasets on Kaggle

Kaggle hosts two main categories of road-damage datasets:

1. **Community Mirrors of Academic Benchmarks (e.g., RDD2022 mirrors):**
   - Convenient for fast downloads in Kaggle Notebooks or Colab, often pre-converted from Pascal VOC XML to YOLO `.txt` format.
   - **Risk:** Mirrors may drop original metadata, alter splits, omit country folders, or mislabel the license. Always verify against the official upstream **Seki Lab / Figshare** release (`CC BY-SA 4.0`).
2. **Small Standalone Pothole Datasets (e.g., Atulya Kumar's *Pothole Detection Dataset*):**
   - Contains several hundred images organized into binary classification folders (`normal` vs. `potholes`) under **CC0: Public Domain**.
   - **Limitation:** Classification-only (no bounding boxes or crack classes) and small/heterogeneous web-sourced images—useful only for quick pipeline smoke tests or negative-example sanity checks, not for training NAGAR-X's multi-class object detector.

---

## 2. Licensing & Quality Vetting Rules for Kaggle

Before using any Kaggle dataset in NAGAR-X:
1. **Check the License field explicitly:** Reject datasets marked `Unknown` or `Other` without verifiable terms.
2. **Prefer official upstream releases:** Download **RDD2022** from the official Seki Lab / Figshare source rather than an unverified third-party Kaggle re-upload whenever possible.
3. **Check task format:** Confirm whether labels are image-level classification folders, bounding boxes (VOC/YOLO/COCO), or segmentation masks.
4. **Audit for web-scrape bias:** Many small Kaggle pothole sets contain close-up, dramatic, daytime-only web photos that do not reflect moving-vehicle dashcam perspectives on Nepali roads.
5. **Log attribution:** Record the Kaggle creator, dataset URL, and license in [ATTRIBUTION.md](../../../ATTRIBUTION.md).
