# Research A: Road Damage Detection — Executive Summary

**Status:** Completed (Initial Technical Investigation v0.1)  
**Date:** 2026-12-29  
**Aligned with:** [AI_RESEARCH.md](../../AI_RESEARCH.md), [SYSTEM_ARCHITECTURE.md](../../SYSTEM_ARCHITECTURE.md), [TECHNICAL_REQUIREMENTS.md](../../TECHNICAL_REQUIREMENTS.md)

---

## Purpose

Road damage detection is NAGAR-X's first core technical challenge. This research package investigates the four foundational areas required to design a reproducible, legally safe, and locally validatable AI pipeline for **Nepal road conditions**:

1. [01 — YOLO Object Detection & Real-Time Alternatives](01-yolo-object-detection.md)
2. [02 — PyTorch Ecosystem, Reproducibility & ONNX Deployment](02-pytorch-ecosystem.md)
3. [03 — Computer Vision Challenges & Nepal Road Realities](03-computer-vision-challenges.md)
4. [04 — Image Segmentation for Cracks & Potholes](04-image-segmentation.md)

---

## Key Findings for NAGAR-X

| Area | Key Finding | Implication for NAGAR-X |
|---|---|---|
| **Object Detection & Licensing** | Ultralytics YOLO (v8/v11) is strong and fast, but uses **AGPL-3.0** (copyleft applies to commercial/closed-source and edge deployments unless an Enterprise License is purchased). Permissive **Apache 2.0** alternatives exist: **RF-DETR (Nano–Large)**, **RT-DETR**, and **YOLOX**. | Decide license posture before production. Benchmark an Apache 2.0 detector (**RT-DETR** or **RF-DETR**) alongside any YOLO baseline so NAGAR-X is not locked into AGPL-3.0. |
| **Core Framework** | **PyTorch** + **Albumentations** (backed by OpenCV) + **ONNX Runtime** is the standard reproducible stack for training and cross-platform inference. | Use PyTorch in `services/ai-worker/` and `ml/`, enforce deterministic seeding, and export to **ONNX** early so future Rust/edge runtimes can run the same model. |
| **Public Baseline Data** | **RDD2022** (47,420 images, 55,000+ instances across 6 countries including India; **CC BY-SA 4.0**) matches our exact target classes (`D00` longitudinal, `D10` transverse, `D20` alligator, `D40` pothole). | Use RDD2022 strictly as a **baseline/pretraining** source; mandatory local Nepal collection & route-level held-out testing remain essential. Note **CC BY-SA 4.0** share-alike terms on derivative datasets. |
| **CV Confounders in Nepal** | Wet monsoon roads (glare + water-filled potholes), harsh urban shadows, circular manhole covers, utility trench patches, dust/gravel transitions, and traffic occlusion are the dominant sources of false positives and false negatives. | Explicitly collect and label hard negatives (manholes, patches, puddles, shadows), apply targeted augmentations, use multi-frame temporal consistency, and explore IMU/GPS fusion later. |
| **Detection vs. Segmentation** | Bounding boxes work well for localized potholes, but struggle to represent thin, branching crack geometry. **SegFormer**, **U-Net**, **DeepCrack**, and **YOLO-seg** solve pixel-level crack mapping; **SAM 2** is valuable as a semi-automated annotation tool. | Start Phase 1 with **object detection** (faster labeling, lower compute, matches `bbox` schema in `DATABASE_DESIGN.md`). Evaluate **SegFormer / YOLO-seg** only if bounding boxes prove inadequate for crack measurement or severity rubrics, and consider **SAM 2** to speed up local annotation. |

---

## Recommended Phase 1 Baseline Strategy

1. **Dataset baseline:** Register **RDD2022** (checking CC BY-SA 4.0 obligations) and map classes to NAGAR-X's canonical set (`pothole`, `longitudinal_crack`, `transverse_crack`, optional `alligator_cracking`).
2. **Model pair to benchmark (per [AI_RESEARCH.md](../../AI_RESEARCH.md)):**
   - **Edge-friendly candidate:** Apache-2.0 **RF-DETR-Nano/Small** or **RT-DETR** (or **YOLOX-s**); optionally compare against an Ultralytics YOLO variant strictly as a research reference if license compliance is respected.
   - **Accuracy reference:** Larger transformer/two-stage reference model (e.g., **RT-DETR-L** / **RF-DETR-Base** or **TorchVision Faster R-CNN / Mask R-CNN**).
3. **Training & export discipline:** PyTorch + Albumentations + fixed seeds + route/session-grouped splits + ONNX export verified with `onnxruntime`.
4. **Evaluation:** Report precision, recall, F1, mAP@50, mAP@50:95, confusion matrix, and false positives per km — broken down by day/night and dry/wet conditions.
