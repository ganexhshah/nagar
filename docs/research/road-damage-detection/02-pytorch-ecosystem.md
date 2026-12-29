# 02 — PyTorch Ecosystem, Reproducibility & ONNX Deployment

**Topic:** Training, augmentation, reproducibility, and cross-platform export stack  
**Date:** 2026-12-29

---

## 1. Why PyTorch for NAGAR-X?

[SYSTEM_ARCHITECTURE.md](../../SYSTEM_ARCHITECTURE.md) specifies a Python/PyTorch AI worker decoupled from the Spring Boot core API. PyTorch is the right choice because:
- Virtually all modern road-damage detectors and segmentation models (RT-DETR, RF-DETR, YOLO variants, SegFormer, Mask R-CNN, SAM 2) are authored PyTorch-first.
- Native support for mixed precision (`torch.amp`), distributed training, and modern graph-based **ONNX export** (`torch.onnx.export`).
- Clean separation between research/training (`ml/`) and production inference (`services/ai-worker/` or a future Rust `edge/agent/` via ONNX Runtime).

---

## 2. Core Python Vision Stack

| Library | Role in NAGAR-X |
|---|---|
| **PyTorch (`torch`)** | Core tensor engine, training loops, mixed precision, model serialization |
| **TorchVision (`torchvision`)** | Standard datasets, transforms, and reference models (Faster R-CNN, Mask R-CNN, DeepLabV3) |
| **OpenCV (`cv2`)** | Video frame decoding, color-space conversion (BGR → RGB), fast image preprocessing |
| **Albumentations** | High-speed, synchronized augmentations across images, bounding boxes, and segmentation masks |
| **ONNX Runtime (`onnxruntime`)** | Lightweight cross-platform inference engine (CPU / CUDA / TensorRT / future Rust `ort` bindings) |

---

## 3. Reproducibility Discipline

Per [AI_RESEARCH.md](../../AI_RESEARCH.md), every baseline experiment must be reproducible:
- Fix random seeds across Python (`random`, `PYTHONHASHSEED`), `numpy`, `torch`, and CUDA (`torch.cuda.manual_seed_all`), and configure `torch.backends.cudnn.deterministic = True` and `torch.backends.cudnn.benchmark = False`.
- Set `worker_init_fn` on PyTorch `DataLoader` workers so multi-worker augmentation is deterministic.
- Record **model version, git commit, dataset version, class map, input resolution, and confidence/NMS thresholds** in `model_versions` and `predictions.inference_metadata` (see [DATABASE_DESIGN.md](../../DATABASE_DESIGN.md)).

---

## 4. Exporting PyTorch Models to ONNX

PyTorch's modern exporter (`torch.onnx.export(..., dynamo=True)`) uses `torch.export` / Torch FX for graph capture.

### Key Caveats for Detection & Segmentation Models
1. **Eval mode:** Always call `model.eval()` before exporting so BatchNorm and Dropout behave deterministically.
2. **Dictionary outputs:** TorchVision detection/segmentation models return `list[dict]` (`boxes`, `labels`, `scores`); wrap the forward pass to return flat tensors for clean ONNX graphs.
3. **NMS & dynamic shapes:** Non-Maximum Suppression and variable detection counts require explicit opset checks and `dynamic_shapes` / `dynamic_axes` configuration. End-to-end transformer detectors (RT-DETR / RF-DETR) avoid NMS export headaches.
4. **Numerical verification:** After every ONNX export, compare PyTorch outputs vs. ONNX Runtime outputs on a fixed validation batch and verify tolerance before registering the artifact digest.

---

## 5. Sources

1. **PyTorch Official Documentation:** [https://pytorch.org/docs/stable/index.html](https://pytorch.org/docs/stable/index.html)
2. **TorchVision Models & Pre-trained Weights:** [https://pytorch.org/vision/stable/models.html](https://pytorch.org/vision/stable/models.html)
3. **PyTorch ONNX Export Documentation:** [https://pytorch.org/docs/stable/onnx.html](https://pytorch.org/docs/stable/onnx.html)
4. **PyTorch Reproducibility Notes:** [https://pytorch.org/docs/stable/notes/randomness.html](https://pytorch.org/docs/stable/notes/randomness.html)
5. **Albumentations Official Docs & Repository:** [https://albumentations.ai/](https://albumentations.ai/) | [https://github.com/albumentations-team/Albumentations](https://github.com/albumentations-team/Albumentations)
6. **ONNX Runtime Documentation:** [https://onnxruntime.ai/](https://onnxruntime.ai/)
