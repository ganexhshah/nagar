# Research C: AI Experiment Plan — Answering the 5 Core Questions

**Status:** Experiment Protocol Ready (Pending Phase 1–2 Execution)  
**Date:** 2026-12-29  
**Aligned with:** [AI_RESEARCH.md](../../AI_RESEARCH.md), [TECHNICAL_REQUIREMENTS.md](../../TECHNICAL_REQUIREMENTS.md), [Road Damage Detection Research](../road-damage-detection/README.md), [Datasets Research](../datasets/README.md)

> **Integrity Rule:** Literature benchmarks below are cited strictly as *reference expectations*. Every experiment (`EXP-01` through `EXP-05`) must be executed and measured on NAGAR-X's own reproducible pipelines and held-out splits before claiming results.

---

## Summary of the 5 Core Questions

| ID | Question | What Literature Suggests | How NAGAR-X Will Measure It |
|---|---|---|---|
| **EXP-01** | Can AI detect potholes reliably? | **Yes, with caveats.** Global CRDDC 2022 ensembles reach ~0.76–0.77 F1, Japan ~0.71–0.79, while India single-model baselines start around **0.49–0.58 F1** before local fine-tuning. Good enough as a **human-reviewed candidate generator**, not autonomous dispatch. | Precision, Recall, F1, AP@50 for `pothole` on route-separated held-out test set + false positives per km. |
| **EXP-02** | Can it distinguish potholes from shadows? | **Not reliably out-of-the-box.** Harsh urban shadows, puddles, and manhole covers are the #1 source of false positives unless explicitly trained as hard negatives and filtered temporally. | Dedicated **Hard-Negative Stress Set** (shadows, puddles, manholes, utility patches) measuring False Positive Rate (FPR) before vs. after hard-negative mining & shadow augmentation. |
| **EXP-03** | Can it identify road cracks? | **Harder than potholes.** Thin hairline cracks suffer from low pixel area and bounding-box ambiguity (`D00`, `D10`, `D20`). Higher input resolution (`960–1024px`) or segmentation (`SegFormer` / `RF-DETR-Seg`) may be needed. | Per-class F1 & AP (`longitudinal_crack`, `transverse_crack`, `alligator_cracking`) at `640px` vs. `1024px`, plus small segmentation vs. detection pilot on crack frames. |
| **EXP-04** | Can it work with Nepali road conditions? | **Unproven until locally tested.** Models trained on foreign/RDD2022 data degrade on Nepal's mixed asphalt/gravel, monsoon glare, dense traffic occlusion, and utility cuts. | **Zero-shot transfer test** (RDD2022-only model evaluated on held-out Nepal routes) vs. **Local fine-tuned model** broken down by Day/Night and Dry/Wet conditions. |
| **EXP-05** | Can it run on a Raspberry Pi or Jetson? | **Yes, hardware-dependent.** Pi 5 CPU runs Nano CNNs at ~15–25 FPS (<1 FPS on heavy transformers); Pi 5 + Hailo-8L AI HAT+ hits ~50–60 FPS (INT8); Jetson Orin Nano (TensorRT FP16) hits 150–300+ FPS on Nano detectors and ~17 FPS on RT-DETR-X. | End-to-end latency (decode + preprocess + ONNX/TensorRT inference + postprocess), sustained FPS over 30 min, CPU/GPU temp, power draw (W), and thermal throttling. |

---

## Detailed Experiment Protocols

### EXP-01: Pothole Detection Reliability
- **Objective:** Establish whether a single Apache-2.0 detector (**RT-DETR** or **RF-DETR Nano/Small**, optionally compared with YOLOX) can reliably surface potholes for human review.
- **Data:** Official **RDD2022** (`D40` → `pothole`), excluding `China_D` (aerial drone), split strictly by country/session.
- **Metrics:** `Pothole` Precision, Recall, F1, AP@50, AP@50:95, and **False Positives per 100 negative frames**.
- **Decision Output:** Tuned confidence threshold curve showing the trade-off between reviewer workload (false alarms) and missed potholes.

### EXP-02: Pothole vs. Shadow (and Hard-Negative) Discrimination
- **Objective:** Measure and reduce confusion between true potholes and visual confounders: **harsh overhead-wire/tree shadows, wet puddles, circular manhole covers, and rectangular utility patches**.
- **Setup:**
  1. Curate a dedicated **Hard-Negative Evaluation Subset** (minimum 200+ frames with strong shadows, manholes, patches, and puddles containing *zero* potholes).
  2. Run the baseline model (EXP-01) and log False Positive Rate by confounder type.
  3. Retrain with (a) hard-negative frames included in training and (b) targeted Albumentations (`RandomShadow`, `RandomBrightnessContrast`, glare/blur).
  4. Test **multi-frame temporal filtering** on short video clips (require detection persistence across ≥2–3 consecutive frames).
- **Decision Output:** Quantified FPR reduction per confounder category (shadows vs. manholes vs. puddles) and whether single-frame vision is sufficient or temporal/IMU filtering is required.

### EXP-03: Road Crack Identification (Detection vs. Resolution vs. Segmentation)
- **Objective:** Determine whether bounding-box detection can reliably identify `longitudinal_crack`, `transverse_crack`, and `alligator_cracking` without excessive label noise.
- **Setup:**
  1. Train baseline detector at `640×640` vs. `1024×1024` on RDD2022 (`D00`, `D10`, `D20`, `D40`).
  2. Measure per-class confusion matrix (especially `longitudinal` vs. `transverse` vs. `alligator` vs. background road markings/tar seams).
  3. If crack F1 lags severely behind pothole F1, run a small comparison experiment with **SegFormer-B0/B2** or **RF-DETR-Seg** on a labeled crack subset.
- **Decision Output:** Confirm which crack classes stay in Prototype v1 (drop or merge `alligator_cracking` if annotator agreement or F1 is too weak) and decide whether segmentation is needed.

### EXP-04: Nepal Road Conditions Generalization
- **Objective:** Measure the real domain gap between public datasets and **actual Nepali roads** (Kathmandu Valley urban asphalt, dusty/gravel edges, monsoon wet surfaces, low-light dusk/night, heavy mixed traffic).
- **Setup:**
  1. Collect a permissioned local Nepal pilot set across **distinct routes** (at least 2–3 separate routes/sessions so train and test routes never overlap).
  2. **Run A (Zero-Shot):** Evaluate RDD2022-trained model directly on held-out Nepal test routes.
  3. **Run B (India-Weighted / Fine-Tuned):** Fine-tune on local Nepal training routes and re-evaluate on the untouched held-out Nepal test routes.
  4. Slice all metrics by **Day vs. Low-Light**, **Dry vs. Wet**, and **Asphalt vs. Mixed/Gravel**.
- **Decision Output:** Measured domain gap, minimum local dataset size needed to reach useful precision/recall, and explicit documented failure modes for the Model Card.

### EXP-05: Edge Hardware Benchmark (Raspberry Pi vs. NVIDIA Jetson)
- **Objective:** Determine whether inference should run on-device (vehicle edge box) or server-side, and which hardware meets NAGAR-X's budget, FPS, power, and thermal limits.
- **Reference Hardware Matrix (from literature benchmarks):**

| Target Hardware | Runtime | Light Detector (Nano/Small @ 640px) | Heavy Transformer (e.g., RT-DETR-X) | Est. Cost |
|---|---|---|---|---|
| **Raspberry Pi 5 (CPU only)** | ONNX Runtime / NCNN | ~15–25 FPS | < 1 FPS (~2,800 ms) | ~$60–$80 |
| **Raspberry Pi 5 + AI HAT+ (Hailo-8L)** | Hailo `.hef` (INT8) | ~50–60 FPS | Limited by NPU ops | ~$130–$200 |
| **NVIDIA Jetson Orin Nano (Super)** | TensorRT (FP16/INT8) | ~150–300+ FPS (model only) | ~17 FPS (~58 ms) | ~$249+ |

- **NAGAR-X Benchmark Protocol (Phase 6 Gate):**
  - Note: For a road-mapping vehicle moving at 30–50 km/h, **2–5 FPS sampled inference** is often sufficient to cover every few metres of road without redundant adjacent frames.
  - Export our exact Phase 1/2 model to **ONNX** (FP32 → FP16/INT8) and verify accuracy delta on the held-out test set before hardware benchmarking.
  - Measure **end-to-end FPS** (camera capture + decode + preprocess + inference + postprocess + local queue write), **30-minute thermal stability** (in warm cabin temperatures), and **wattage draw** on candidate hardware before purchasing fleet units.

---

## Experiment Execution Order

```text
EXP-01 (RDD2022 Pothole Baseline)
   │
   ├──▶ EXP-02 (Shadow & Hard-Negative Stress Test)
   ├──▶ EXP-03 (Crack Resolution & Detection-vs-Seg Test)
   │
   ▼
EXP-04 (Local Nepal Route Zero-Shot → Fine-Tune Validation)
   │
   ▼
EXP-05 (ONNX Quantization & Raspberry Pi / Jetson Hardware Benchmark)
```

---

## Sources

1. **CRDDC 2022 / RDD2022 Benchmark Results (Global, Japan, India F1):** Arya, D., Maeda, H., et al. (2022). *Crowdsensing-based Road Damage Detection Challenge (CRDDC'2022)*, IEEE Big Data Cup — [arXiv:2209.08538](https://arxiv.org/abs/2209.08538) · [sekilab/RoadDamageDetector](https://github.com/sekilab/RoadDamageDetector)
2. **Edge Hardware Benchmarks (Raspberry Pi 5 CPU / Hailo-8L vs. Jetson Orin Nano TensorRT):**
   - Ultralytics Edge Deployment & Raspberry Pi / Jetson Guides: [https://docs.ultralytics.com/guides/raspberry-pi/](https://docs.ultralytics.com/guides/raspberry-pi/) · [https://docs.ultralytics.com/guides/nvidia-jetson/](https://docs.ultralytics.com/guides/nvidia-jetson/)
   - NVIDIA TensorRT Documentation: [https://developer.nvidia.com/tensorrt](https://developer.nvidia.com/tensorrt)
   - ONNX Runtime Edge Execution Providers: [https://onnxruntime.ai/docs/execution-providers/](https://onnxruntime.ai/docs/execution-providers/)
