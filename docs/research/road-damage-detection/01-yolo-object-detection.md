# 01 — YOLO Object Detection & Real-Time Alternatives

**Topic:** Real-time object detection for road-surface damage (potholes & cracks)  
**Date:** 2026-12-29

---

## 1. Why Object Detection First for NAGAR-X?

For a first road-damage prototype, object detection provides the best balance between annotation cost, inference speed, and operational utility:
- **Annotation speed:** Drawing bounding boxes around potholes and cracks is significantly faster and yields higher inter-annotator agreement than pixel-level polygon tracing.
- **Schema fit:** Aligns directly with `predictions.bbox` in [DATABASE_DESIGN.md](../../DATABASE_DESIGN.md).
- **Throughput:** Real-time detectors can process sampled frames from phone video or vehicle dashcams on modest GPUs or future edge hardware.

---

## 2. YOLO for Road Damage Detection

The YOLO (*You Only Look Once*) family—especially modern anchor-free single-stage variants such as **YOLOv8** and **YOLO11**—is the most widely used baseline in road-damage detection research (including top solutions in the IEEE Big Data CRDDC / RDD2022 challenge).

### Practical Adaptations for Potholes & Cracks
Because road cracks are thin, elongated, low-contrast, and scale-variant compared to standard COCO objects:
1. **Model sizing:** Use Nano/Small variants (`n`/`s`) for edge/mobile throughput and Medium/Large (`m`/`l`) as server-side accuracy references.
2. **Higher input resolution:** Standard `640×640` often blurs hairline cracks; testing `960×960` or `1024×1024` (or tiled inference for wide frames) can improve recall on thin cracks at the cost of latency.
3. **Class imbalance & thresholds:** Tune confidence and Non-Maximum Suppression (NMS) IoU thresholds on a validation set rather than using defaults, especially when overlapping cracks occur.

### ONNX & Edge Deployment
Trained PyTorch weights (`.pt`) can be exported to **ONNX** (`.onnx`) and executed via **ONNX Runtime**, **TensorRT** (NVIDIA Jetson), or **OpenVINO** (Intel/CPU), with optional FP16/INT8 quantization once accuracy drop is measured on a held-out test set.

---

## 3. Critical Legal Consideration: Ultralytics AGPL-3.0 vs. Permissive Alternatives

> **Important for NAGAR-X:** Licensing must be checked *before* building production or edge deployments on Ultralytics YOLO.

- **Ultralytics YOLO (v8 / v11):** Licensed under **GNU AGPL-3.0**. Using Ultralytics code or weights in a closed-source commercial product, municipal SaaS service, or embedded edge device triggers AGPL copyleft obligations (requiring open-sourcing the full application) unless an **Ultralytics Enterprise License** is purchased.
- **Permissive (Apache 2.0) Real-Time Alternatives:**

| Model Family | Primary License | NMS Required? | Notes for NAGAR-X |
|---|---|---|---|
| **Ultralytics YOLO** (v8 / v11) | **AGPL-3.0** (Enterprise license for closed-source/edge) | Yes | Huge ecosystem, fast iteration; safe for open-source AGPL research, risky for proprietary/edge deployment without a commercial license. |
| **RF-DETR** (Nano – Large) | **Apache 2.0** *(XL/2XL use Roboflow PML)* | No (end-to-end) | Real-time detection transformer by Roboflow; strong speed-accuracy Pareto curve and no hand-tuned NMS. |
| **RT-DETR** | **Apache 2.0** | No (end-to-end) | Baidu's Real-Time Detection Transformer; widely available in PyTorch & Hugging Face; strong server and edge baseline. |
| **YOLOX** | **Apache 2.0** | Yes | Proven anchor-free CNN detector by Megvii; older than modern transformers, but completely safe for commercial/edge use. |

---

## 4. Recommendation for NAGAR-X

1. **Do not lock into AGPL-3.0 by default.** Establish our primary reproducible baseline using an **Apache 2.0** detector (**RT-DETR** or **RF-DETR Nano/Small**, or **YOLOX** if a pure CNN baseline is needed for low-power edge hardware).
2. If Ultralytics YOLO is evaluated in Phase 1 research, keep it isolated as a benchmark comparison and verify license obligations before any pilot deployment.
3. Always evaluate **both** a compact model (edge candidate) and a larger model (accuracy reference) on the same route-separated validation/test split.

---

## 5. Sources

1. **Ultralytics Licensing & Enterprise Terms:** [Ultralytics License Documentation](https://www.ultralytics.com/license)
2. **RDD2022 / CRDDC Benchmark Paper:** Arya, D., Maeda, H., Ghosh, S. K., Toshniwal, D., Sekimoto, Y., et al. (2022). *RDD2022: A multi-national image dataset for automatic Road Damage Detection*. arXiv:2209.08538 — [https://arxiv.org/abs/2209.08538](https://arxiv.org/abs/2209.08538)
3. **Seki Lab RoadDamageDetector (University of Tokyo):** [https://github.com/sekilab/RoadDamageDetector](https://github.com/sekilab/RoadDamageDetector)
4. **RF-DETR (Roboflow, Apache 2.0 for Nano–Large):** [https://github.com/roboflow/rf-detr](https://github.com/roboflow/rf-detr)
5. **RT-DETR (Real-Time Detection Transformer, Apache 2.0):** Zhao, Y., et al. (2023/2024). *DETRs Beat YOLOs on Real-time Object Detection* — [https://arxiv.org/abs/2304.08069](https://arxiv.org/abs/2304.08069)
6. **YOLOX (Megvii, Apache 2.0):** Ge, Z., et al. (2021). *YOLOX: Exceeding YOLO Series in 2021* — [https://arxiv.org/abs/2107.08430](https://arxiv.org/abs/2107.08430)
