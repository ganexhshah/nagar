# 04 — Image Segmentation for Road Cracks & Potholes

**Topic:** Pixel-level semantic & instance segmentation vs. bounding-box detection  
**Date:** 2026-12-29

---

## 1. When Are Bounding Boxes Not Enough?

Bounding boxes work well for localized **potholes**, where the defect occupies a compact region. However, for **road cracks** (longitudinal, transverse, and alligator cracking):
- A thin diagonal crack can span an entire frame, causing a bounding box to contain >95% intact background asphalt.
- Bounding boxes cannot accurately measure crack length, width, or affected surface area (which may be needed later for an engineering severity rubric).
- Overlapping or branching crack networks cause ambiguous box IoU and NMS suppression issues.

**Image segmentation** assigns pixel-level masks to road damage, solving geometry representation at the cost of higher annotation effort and inference compute.

---

## 2. Benchmark Crack Segmentation Datasets

| Dataset | Focus | Characteristics |
|---|---|---|
| **CRACK500** (Yang et al., 2019) | Pavement cracks (asphalt) | High-resolution images with pixel-level masks; includes shadows, oil stains, and complex pavement textures. |
| **DeepCrack** (Liu et al., 2019) | Multi-scale concrete & asphalt cracks | 537 images with pixel-accurate masks designed to test thin, continuous crack connectivity across scales. |

*(Always verify exact licence terms and camera viewpoint—top-down vs. forward-facing dashcam—before mixing into NAGAR-X training sets. Many crack segmentation datasets are top-down smartphone photos rather than oblique dashcam views.)*

---

## 3. Candidate Segmentation Architectures

| Architecture | Type | Strengths | Trade-offs |
|---|---|---|---|
| **U-Net** (and Attention U-Net variants) | CNN Semantic Segmentation | Classic encoder-decoder with skip connections; preserves fine spatial edges; simple to train in PyTorch. | Can lose global context on long discontinuous cracks and struggle with shadow confusion. |
| **DeepCrack** | Multi-scale CNN | Purpose-built hierarchical feature fusion for thin crack connectivity. | Narrower ecosystem than general-purpose vision backbones. |
| **SegFormer** (Xie et al., 2021) | Transformer Semantic Segmentation | Hierarchical Mix Vision Transformer (MiT) encoder + lightweight MLP decoder; strong global context; frequently outperforms CNNs (U-Net / DeepLabV3+) on CRACK500/DeepCrack. | Higher compute than Nano detectors on CPU-only edge devices; MiT-B0/B2 offer good speed/accuracy trade-offs. |
| **YOLO-seg** (e.g., YOLOv8-seg / YOLO11-seg) | Real-Time Instance Segmentation | Fast single-stage mask + box output; suitable for edge hardware. | Coarser prototype masks on hairline cracks; Ultralytics **AGPL-3.0** license applies. |
| **RF-DETR-Seg** | Real-Time Transformer Instance Segmentation | Apache 2.0 licensed instance segmentation alternative with strong speed/accuracy. | Newer ecosystem; requires benchmarking on thin-crack geometry. |
| **SAM 2** (Ravi et al., 2024) | Promptable Foundation Segmentation (Image & Video) | Powerful zero-shot/promptable masks and video tracking. | Zero-shot SAM 2 often confuses pavement aggregates/joints with cracks; too heavy for cheap edge inference, but **very useful for semi-automated annotation** or domain-adapted fine-tuning (SAM adapters). |

---

## 4. Handling Extreme Pixel Imbalance

In crack segmentation, crack pixels often represent **<1–3%** of the image. Standard Binary Cross-Entropy (BCE) alone collapses toward predicting all background. Proven loss combinations include:
- **Focal Loss + Dice Loss** (or **BCE + Dice / IoU / Tversky Loss**) to penalize missed thin crack pixels while keeping boundaries crisp.
- Track **mIoU**, **Crack-class IoU**, and **Pixel F1 / Dice** (never overall pixel accuracy, which is misleadingly >97% even for an all-background predictor).

---

## 5. Recommendation for NAGAR-X

1. **Phase 1–2 (Keep it simple):** Start with **object detection** for the first end-to-end prototype to validate local Nepal footage, geolocation, and reviewer workflows quickly.
2. **Use SAM 2 offline for annotation speed:** If we need polygon/mask labels later, use SAM 2 as a human-assisted labeling accelerator rather than a live edge detector.
3. **Evaluate SegFormer-B0/B2 (or RF-DETR-Seg) in a targeted experiment** only if Phase 1/2 error analysis shows that bounding boxes fail to represent cracks cleanly or if road-maintenance partners require area/width severity estimates.

---

## 6. Sources

1. **SegFormer Paper:** Xie, E., Wang, W., Yu, Z., Anandkumar, A., Alvarez, J. M., & Luo, P. (2021). *SegFormer: Simple and Efficient Design for Semantic Segmentation with Transformers*. arXiv:2105.15203 — [https://arxiv.org/abs/2105.15203](https://arxiv.org/abs/2105.15203)
2. **DeepCrack Paper & Dataset:** Liu, Y., Yao, J., Lu, X., Xie, R., & Li, L. (2019). *DeepCrack: A Deep Hierarchical Feature Learning Architecture for Crack Segmentation*. Neurocomputing — [https://github.com/yhlleo/DeepCrack](https://github.com/yhlleo/DeepCrack)
3. **CRACK500 Paper:** Yang, F., Zhang, L., Yu, S., Prokhorov, D., Mei, X., & Ling, H. (2019). *Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection*. IEEE Transactions on Intelligent Transportation Systems (T-ITS).
4. **U-Net Paper:** Ronneberger, O., Fischer, P., & Brox, T. (2015). *U-Net: Convolutional Networks for Biomedical Image Segmentation*. arXiv:1505.04597 — [https://arxiv.org/abs/1505.04597](https://arxiv.org/abs/1505.04597)
5. **SAM 2 Paper:** Ravi, N., et al. (2024). *SAM 2: Segment Anything in Images and Videos*. arXiv:2408.00714 — [https://arxiv.org/abs/2408.00714](https://arxiv.org/abs/2408.00714)
6. **RF-DETR (including segmentation variants, Apache 2.0):** [https://github.com/roboflow/rf-detr](https://github.com/roboflow/rf-detr)
