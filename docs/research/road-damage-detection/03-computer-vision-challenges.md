# 03 — Computer Vision Challenges & Nepal Road Realities

**Topic:** Public datasets, real-world visual confounders, and domain adaptation for Nepal  
**Date:** 2026-12-29

---

## 1. Public Benchmark Dataset: RDD2022

The primary public benchmark for multi-national road-damage detection is **RDD2022** (*Crowd Sensing-based Road Damage Detection Challenge*, IEEE Big Data 2022):
- **Scale:** 47,420 road images and 55,000+ annotated damage instances across 6 countries (Japan, India, Czech Republic, Norway, USA, China).
- **Classes:**
  - `D00`: Longitudinal crack
  - `D10`: Transverse crack
  - `D20`: Alligator crack
  - `D40`: Pothole
- **License:** **CC BY-SA 4.0** (Attribution-ShareAlike — requires attribution and share-alike if redistributing derivative datasets; verify license terms before redistributing any combined dataset).
- **Relevance to Nepal:** The India subset shares closer road textures, traffic density, and smartphone viewpoints than European/US subsets, making RDD2022 a strong **pretraining/baseline** dataset—but **not** a substitute for local Nepal validation.

---

## 2. Core Visual Confounders in Road Damage CV

Deploying road-damage vision models in Nepal (from Kathmandu urban streets to mountain highways) exposes four major failure modes:

### A. Wet Roads & Monsoon Puddles
- **Specular glare:** Wet asphalt reflects sunlight and sky brightness, washing out surface texture.
- **Water-filled potholes (False Negatives):** Standing water fills depressions, replacing jagged pothole edges with a smooth reflective surface.
- **Shallow puddles (False Positives):** Dark sky/tree reflections mimic the dark interior and boundary of a pothole.

### B. Harsh Shadows (Overhead Wires, Buildings, Trees)
- Dense overhead utility wires, urban canyons, and roadside foliage cast sharp high-contrast shadows.
- CNNs and detectors sensitive to local intensity gradients frequently misclassify sharp shadow edges as cracks or dark shadow patches as potholes.
- Conversely, real damage inside deep shadows suffers from low contrast and is missed.

### C. Manhole Covers & Utility Trench Patches
- Uncoordinated utility cuts (water, telecom, sewer) leave rectangular patches, sunken edges, metallic grates, and circular manhole covers.
- Circular manholes and sunken grates strongly trigger pothole false positives because their shape and edge contrast closely resemble localized depressions.

### D. Infrastructural Heterogeneity & Traffic Chaos
- **Mixed surfaces:** Rapid transitions between aged asphalt, gravel, dust, brick/stone paving, and earthen shoulders break models trained on uniform highways.
- **Occlusion & motion blur:** Dense mixed traffic (motorbikes, pedestrians, microbuses, stray animals) occludes the road plane; unpaved bumps induce camera shake and rolling-shutter blur.

---

## 3. Engineering Mitigations for NAGAR-X

| Mitigation | How NAGAR-X Should Apply It |
|---|---|
| **Hard-Negative Mining** | Explicitly include and tag manhole covers, utility patches, shadows, puddles, lane markings, and gravel as hard negatives in local training/validation sets. |
| **Targeted Augmentation** | Use Albumentations for brightness/contrast shifts, synthetic rain/glare, random shadow polygons, and motion blur—validated against real wet/low-light held-out frames. |
| **Route-Level Splits** | Never split adjacent video frames randomly across train/val/test; always split by **route, capture session, or geographic area** to prevent data leakage. |
| **Temporal Consistency (Multi-Frame)** | In video inference, track candidate detections across consecutive frames: reflections and moving shadows shift rapidly, while physical potholes stay anchored to the road surface. |
| **Hardware & Capture Hygiene** | Test stable dashboard/windshield mounts and **Circular Polarizing (CPL) filters** to reduce windshield and wet-road glare during local data collection. |
| **Future Multi-Modal Fusion (Phase 6+)** | Pair camera detections with smartphone/edge **IMU (accelerometer/gyroscope)** spikes to help separate real potholes from flat shadows or smooth manholes. |
| **Human-in-the-Loop Review** | Keep raw AI predictions advisory; reviewer corrections feed directly into hard-negative retraining sets. |

---

## 4. Sources

1. **RDD2022 Paper:** Arya, D., Maeda, H., Ghosh, S. K., Toshniwal, D., Sekimoto, Y., et al. (2022). *RDD2022: A multi-national image dataset for automatic Road Damage Detection*. arXiv:2209.08538 — [https://arxiv.org/abs/2209.08538](https://arxiv.org/abs/2209.08538)
2. **RDD2022 Repository / Seki Lab:** [https://github.com/sekilab/RoadDamageDetector](https://github.com/sekilab/RoadDamageDetector)
3. **RDD2022 Dataset License (CC BY-SA 4.0):** [https://creativecommons.org/licenses/by-sa/4.0/](https://creativecommons.org/licenses/by-sa/4.0/)
4. **Smartphone Vision + IMU & Developing-Country Road Monitoring Literature:** See IEEE/MDPI road-condition monitoring surveys on low-cost dashcam/smartphone pavement distress detection under monsoon, shadow, and occlusion conditions (e.g., Arya et al., 2021/2022; Maeda et al., *Computer-Aided Civil and Infrastructure Engineering*, 2018).
