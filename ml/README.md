# NAGAR-X ML Prototype (`ml/`)

First AI coding milestone for **NAGAR-X**: PyTorch road-damage detection pipeline for images and videos, visualization overlays, baseline training, and evaluation.

## Structure

```text
ml/
├── requirements.txt             # PyTorch (CUDA 12.6), TorchVision, OpenCV, NumPy
├── nagar_ai/
│   ├── config.py                # Canonical classes, RDD2022 map, seed_everything()
│   ├── schema.py                # Prediction, GeoLocation & MediaReport schemas
│   ├── geo.py                   # EXIF GPS/time, CSV/GPX interpolation, GeoJSON export
│   ├── map_viewer.py            # Interactive OpenStreetMap + Leaflet map renderer
│   ├── model.py                 # PyTorch Faster R-CNN (MobileNetV3-FPN / ResNet50-FPN-v2)
│   ├── pipeline.py              # Image & frame-sampled video inference + GPS association
│   ├── visualizer.py            # OpenCV bounding-box & confidence overlay renderer
│   └── cli.py                   # CLI runner (detection + GeoJSON + OSM map)
├── training/
│   └── train_baseline.py        # Reproducible PyTorch trainer for YOLO-format datasets
└── evaluation/
    └── evaluate.py              # Precision, Recall, F1, mAP@50, hard-negative FP/image
```

## Run on Google Colab (Recommended — Saves Local GPU)

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ganexhshah/nagar/blob/main/ml/notebooks/NAGAR_X_Colab_Pipeline.ipynb)

Use [notebooks/NAGAR_X_Colab_Pipeline.ipynb](notebooks/NAGAR_X_Colab_Pipeline.ipynb) to train and evaluate models on a Google Colab T4/L4/A100 GPU with Google Drive checkpoint persistence, keeping local laptop GPU usage minimal.

## Setup (Windows PowerShell)

```powershell
py -3.15 -m venv ml\.venv
ml\.venv\Scripts\pip.exe install -r ml\requirements.txt
```

## Usage

### 1. Run detection on an image or video (with GPS & OpenStreetMap export)
```powershell
ml\.venv\Scripts\python.exe -m nagar_ai.cli path\to\road_001.jpg `
  --weights ml\weights\baseline.pt `
  --lat 27.7001 --lon 85.3330 --gps-accuracy-m 8.5 `
  --captured-at 2026-12-29T08:30:00Z `
  --out-vis ml\outputs\road_001_vis.jpg `
  --out-json ml\outputs\road_001.json `
  --out-geojson ml\outputs\road_001.geojson `
  --out-map ml\outputs\nagar_map.html
```
For video clips, pass `--gps-track path\to\route.csv` (or `.gpx`) to interpolate each sampled frame's coordinates by timestamp.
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
