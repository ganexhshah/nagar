# NAGAR-X ML Prototype (`ml/`)

First AI coding milestone for **NAGAR-X**: PyTorch road-damage detection pipeline for images and videos, visualization overlays, baseline training, and evaluation.

## Structure

```text
ml/
├── requirements.txt             # PyTorch (CUDA 12.6), TorchVision, OpenCV, NumPy
├── nagar_ai/
│   ├── config.py                # Canonical classes, RDD2022 map, seed_everything()
│   ├── schema.py                # Prediction & MediaReport schemas
│   ├── model.py                 # PyTorch Faster R-CNN (MobileNetV3-FPN / ResNet50-FPN-v2)
│   ├── pipeline.py              # Image & frame-sampled video inference pipeline
│   ├── visualizer.py            # OpenCV bounding-box & confidence overlay renderer
│   └── cli.py                   # CLI runner
├── training/
│   └── train_baseline.py        # Reproducible PyTorch trainer for YOLO-format datasets
└── evaluation/
    └── evaluate.py              # Precision, Recall, F1, mAP@50, hard-negative FP/image
```

## Setup (Windows PowerShell)

```powershell
py -3.15 -m venv ml\.venv
ml\.venv\Scripts\pip.exe install -r ml\requirements.txt
```

## Usage

### 1. Run detection on an image or video
```powershell
ml\.venv\Scripts\python.exe -m nagar_ai.cli path\to\road_001.jpg `
  --weights ml\weights\baseline.pt `
  --out-vis ml\outputs\road_001_vis.jpg `
  --out-json ml\outputs\road_001.json
```
*(Run from `d:\nagar\ml` or set `PYTHONPATH=d:\nagar\ml`.)*

### 2. Train baseline model on YOLO-format road-damage data (e.g., RDD2022)
```powershell
ml\.venv\Scripts\python.exe ml\training\train_baseline.py `
  --images-dir ml\datasets\processed\images\train `
  --labels-dir ml\datasets\processed\labels\train `
  --epochs 10 `
  --out-weights ml\weights\baseline.pt
```

### 3. Evaluate predictions against ground truth
```powershell
ml\.venv\Scripts\python.exe ml\evaluation\evaluate.py `
  --ground-truth path\to\gt.json `
  --predictions path\to\preds.json `
  --iou 0.5 --conf 0.5
```
