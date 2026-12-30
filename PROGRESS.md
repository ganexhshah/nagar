# NAGAR-X — Work Plan & Progress Log

This is the living tracker for what has been done, what is in progress, and what we will do next on **NAGAR-X**. Every milestone, change, or task completed will be updated here.

---

## Current Status

- **Active Phase:** Phase 4–6 Full-Stack System Foundation Built (Ready for RDD2022 Training & Local Integration)
- **Repository:** `https://github.com/ganexhshah/nagar.git` (`main`)
- **Last Updated:** 2026-12-29

---

## Master Action Plan

### 1. Repository & Project Foundation
- [x] Initialize Git repository on `main` and push initial docs to GitHub
- [x] Create living work plan & progress log (`PROGRESS.md`)
- [x] Create persistent project knowledge base (`brain.md`)
- [x] Create sources, licenses & attributions ledger (`ATTRIBUTION.md`)
- [x] Populate `README.md` with project overview, architecture summary, and doc links
- [x] Add `.gitignore`, `.env.example`, and base repository folder structure (`apps/`, `services/`, `edge/`, `ml/`, `infra/`)

### 2. Phase 0 — Discovery & Feasibility
- [ ] Define initial target area and pilot scope statement
- [ ] Draft stakeholder interview questions and workflow map
- [ ] Compile competitor / prior-art review
- [x] Research AI technology for Road Damage Detection (`docs/research/road-damage-detection/`: YOLO & alternatives, PyTorch/ONNX, CV challenges in Nepal, Image Segmentation)
- [x] Create dataset & licence register (`docs/research/datasets/`: RDD2022, Roboflow Universe, Kaggle)
- [x] Design AI experiment plan for 5 core feasibility questions (`docs/research/ai-experiments/README.md`: potholes, shadows, cracks, Nepal conditions, Pi/Jetson)
- [ ] Draft Annotation Guide v1 (`pothole`, `longitudinal_crack`, `transverse_crack`, hard negatives)
- [ ] Draft local data collection & privacy protocol

### 3. Phase 1 — AI Baseline (`ml/` & `services/ai-worker/`)
- [x] Set up reproducible Python / PyTorch environment (`ml/.venv`, `ml/requirements.txt`, `.gitignore`)
- [x] Build first AI prototype (`ml/nagar_ai/`: PyTorch TorchVision detector, OpenCV image/video pipeline, visualizer, CLI, `ml/training/train_baseline.py`, `ml/evaluation/evaluate.py`) and verify end-to-end smoke test
- [x] Add Google Colab GPU workflow notebook (`ml/notebooks/NAGAR_X_Colab_Pipeline.ipynb`) with Drive persistence so training/inference runs on cloud GPUs instead of the local laptop GPU
- [x] Inspect public road-damage datasets (RDD2022) and standardize class mapping
- [x] Train baseline detector on RDD2022 India (`EXP-01 Run 0`, 1,500 images, contiguous splits) on Colab T4 GPU and record held-out validation metrics (Macro F1 `0.1447`, `mAP@0.50: 0.1099`, `alligator_cracking` F1 `0.4583`, Hard-Negative FP `0.0370/img`)
- [ ] Run tuned RDD2022 training (`EXP-01 Run 1`: `lr=1e-4` + warmup + cosine decay + grad clipping + CUDA AMP + full India/Japan/China_M) and generate Model Card v0.1

### 4. Phase 2 — Local Nepal Data & Validation
- [ ] Collect permissioned pilot images/video across varied local road, lighting, and weather conditions
- [ ] Annotate local dataset using Annotation Guide v1 and measure inter-annotator agreement
- [ ] Fine-tune and evaluate model on held-out local routes
- [ ] Publish local validation report and updated model card

### 5. Phase 3 — Geolocation & Incident Intelligence
- [x] Integrate GPS (EXIF, manual CLI, CSV/GPX track interpolation), UTC timestamps, WGS 84 (`EPSG:4326`) validation, and location accuracy (`ml/nagar_ai/geo.py`)
- [x] Export RFC 7946 GeoJSON and render interactive OpenStreetMap + Leaflet viewer with GPS uncertainty circles (`ml/nagar_ai/map_viewer.py`)
- [x] Implement PostgreSQL + PostGIS schema migrations (`services/core-api/src/main/resources/db/migration/V1__init_schema.sql`)
- [x] Build spatial candidate search (`ST_DWithin` in Core API) and explainable duplicate-candidate scoring (`services/ai-worker/app/dedup.py`)
- [ ] Validate geolocation error against surveyed reference points

### 6. Phase 4 — Core Backend & Reviewer Dashboard
- [x] Scaffold `services/core-api/` (Java 25 / Spring Boot modular monolith + Dockerfile)
- [x] Implement core `/api/v1` endpoints: health, idempotent uploads, incidents (`ST_DWithin` spatial search), transitions, audit events, GeoJSON map endpoint
- [x] Set up local dev stack in `infra/docker/` (PostgreSQL + PostGIS, MinIO, Core API, AI Worker, Dashboard)
- [x] Scaffold `apps/dashboard/` (Next.js 15 operations & reviewer dashboard; verified `npm run build`)
- [ ] Add authentication/RBAC JWT guards and automated integration tests

### 7. Phase 5 — Capture Client & Offline Support
- [x] Scaffold `apps/mobile/` (Flutter Material 3 capture app with privacy notice, GPS accuracy metadata, and offline idempotent upload queue; verified `flutter analyze` with 0 errors)
- [x] Build **Hands-Free Live Ride Mode** (`apps/mobile/lib/screens/live_ride_screen.dart`, `live_ride_service.dart`, Android `CAMERA`/`GPS` manifest): live rear camera preview (no audio), interval auto-capture (2s/3s/5s), optional skip-when-stopped (`< 2 km/h`), live GPS + accuracy + speed HUD, auto AI detection (`/infer/image`), auto incident reporting (`/api/v1/incidents`), and disk-backed offline queue fallback

### 8. Phase 6–8 — Edge Prototype, Field Pilot & Expansion
- [x] Build initial `edge/agent/` Rust foundation (WGS 84 validation, disk-backed offline spool, unit tests, Dockerfile)
- [ ] Benchmark ONNX / edge inference and evaluate hardware (only after software & data validation)
- [ ] Run controlled field pilot with partner and publish measured pilot report
- [ ] Evaluate expansion to additional infrastructure categories only after road-pilot exit gate

---

## Update Log

### 2026-12-29
- Initialized Git repository on `main` in `d:\nagar`.
- Pushed initial baseline documentation (`README.md` and 7 files in `docs/`) to `https://github.com/ganexhshah/nagar.git` (commit `5d2902a`).
- Reviewed all v0.1 project documentation (`PROJECT_VISION.md`, `SYSTEM_ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_SPECIFICATION.md`, `AI_RESEARCH.md`, `TECHNICAL_REQUIREMENTS.md`, `DEVELOPMENT_ROADMAP.md`).
- Created `PROGRESS.md` as the single living plan and progress tracker.
- Created `brain.md` as the persistent project brain (principles, architecture, domain rules, open decisions, and working agreements).
- Completed initial AI technology research for Road Damage Detection with sources across 5 files in `docs/research/road-damage-detection/` (YOLO & Apache-2.0 alternatives, PyTorch/Albumentations/ONNX stack, Nepal CV confounders & RDD2022, and Image Segmentation).
- Created `ATTRIBUTION.md` to credit all datasets, research papers, models, and open-source libraries with authors, official links, and license obligations, and added this rule to `brain.md`.
- Completed Research B (Available Datasets & Licence Register) in `docs/research/datasets/` covering RDD2022 (country breakdown & CC BY-SA 4.0), Roboflow Universe (CC BY 4.0 & leakage/provenance traps), and Kaggle datasets; updated `ATTRIBUTION.md` and `brain.md`.
- Created Research C (`docs/research/ai-experiments/README.md`) defining experiments `EXP-01` through `EXP-05` (pothole reliability, shadow/hard-negative discrimination, crack detection vs. segmentation, Nepal generalization, and Raspberry Pi 5 / Jetson Orin Nano benchmarks) with literature baselines and sources.
- Built and smoke-tested the first NAGAR-X AI prototype in `ml/` (Python 3.15.3 venv, PyTorch 2.16.0, TorchVision 0.29.2, OpenCV 5.1.0): BSD-3-Clause Faster R-CNN detector (`mobilenet_v3_fpn` / `resnet50_fpn_v2`), image & frame-sampled video pipeline, OpenCV visualizer, CLI (`nagar_ai.cli`), YOLO-format baseline trainer (`train_baseline.py`), and evaluator (`evaluate.py`).
- Added Geographical Intelligence to `ml/nagar_ai/`: EXIF GPS/timestamp extraction, CSV/GPX track linear temporal interpolation, WGS 84 (`EPSG:4326`) coordinate validation & missing-location safety, `accuracy_meters` tracking, RFC 7946 GeoJSON export (`geo.py`), and an interactive OpenStreetMap + Leaflet map viewer with uncertainty circles (`map_viewer.py`); credited OpenStreetMap & Leaflet in `ATTRIBUTION.md`.
- Built the complete multi-service system foundation: PostgreSQL/PostGIS Flyway migration (`V1__init_schema.sql`), Docker Compose stack (`infra/docker/docker-compose.yml`), Java 25 Spring Boot Core API (`services/core-api/`), Python FastAPI AI Worker (`services/ai-worker/`), Next.js 15 Operations Dashboard (`apps/dashboard/`, verified `npm run build`), Flutter Mobile Capture App (`apps/mobile/`, verified `flutter analyze` 0 errors), Rust Edge Agent (`edge/agent/`), and populated root `README.md`.

### 2026-12-30
- Created `ml/notebooks/NAGAR_X_Colab_Pipeline.ipynb` and added one-click **Open in Colab** links in `README.md` and `ml/README.md` so all PyTorch training, inference, geo-mapping, and evaluation can run on Google Colab cloud GPUs with Google Drive checkpoint persistence.
- Verified end-to-end execution of `NAGAR_X_Colab_Pipeline.ipynb` on Google Colab **Tesla T4 GPU (15 GB VRAM)** (`PyTorch 2.14.1+cu130`, `CUDA: True`): cloned `ganexhshah/nagar`, trained `mobilenet_v3_fpn` (3 epochs, `train_loss: 2.5009 → 0.8371`, saved to `MyDrive/nagar-x/weights/nagar_mobilenet_v3_fpn.pt`), ran CUDA inference + GPS/GeoJSON/OpenStreetMap export (`482.8 ms`), and ran `evaluate.py` cleanly.
- Added `ml/training/prepare_rdd2022.py` (official Pascal VOC XML `D40`/`D00`/`D10`/`D20` → YOLO converter with contiguous block splits), `ml/training/export_onnx.py`, and upgraded `NAGAR_X_Colab_Pipeline.ipynb` to stream `RDD2022_India` from official Figshare via `remotezip` on Colab T4 GPU.
- Switched local S3 object storage in `infra/docker/docker-compose.yml` from MinIO to Apache-2.0 **SeaweedFS**, switched `services/ai-worker/Dockerfile` to CPU-only PyTorch wheels (zero local GPU load), booted all 5 containers (`docker compose up -d --build`), and passed all 7 live integration checks: PostGIS 3.4 `READY`, Spring Boot Core API incident creation (`NGX-81114119`), `reported → verified` transition, PostGIS `ST_DWithin` spatial query, append-only audit events, FastAPI AI Worker `READY` (`cpu`), and Next.js Dashboard HTTP `200`.
- Completed **EXP-01 Run 0** on Google Colab **Tesla T4 GPU** with real **RDD2022 India** (1,125 train / 225 val / 150 test via Figshare `remotezip`): recorded honest held-out validation metrics (Macro P=`0.1609`, R=`0.1369`, F1=`0.1447`, `mAP@0.50=0.1099`, `alligator_cracking` F1=`0.4583`, Hard-Negative FP=`0.0370/img`), diagnosed LR drift (`5e-4` without warmup/decay), and upgraded `train_baseline.py` (`lr=1e-4`, linear warmup, cosine decay, grad clipping, CUDA AMP) + `export_onnx.py` (`dynamo=False` + `onnxscript`).
- Built **Hands-Free Live Ride Mode** in `apps/mobile/` (Android project generated with `CAMERA`, `ACCESS_FINE_LOCATION`, `WAKE_LOCK`): full-screen edge-to-edge live rear camera preview (`enableAudio: false`), live bounding-box & corner-line detection overlay (`CustomPainter`), automatic timed road-frame capture while riding, skip-when-stopped (`< 2 km/h`) throttle, live GPS accuracy & speed HUD, automatic streaming to AI Worker (`/infer/image`) + candidate incident logging (`/api/v1/incidents`), automatic post-ride **Ride Summary Report** screen on Stop Ride (`ride_summary_screen.dart`), and disk-backed offline queue; installed and live-tested on Android 13 (`CPH2285`) with real RDD2022 India weights loaded in `nagarx-ai-worker`.
- Upgraded mobile app (`apps/mobile/`) with on-device spatio-temporal deduplication (peak confidence + sightings count), indoor Wi-Fi/Cell + LocationManager GPS fallback, minimal dashcam UI + Settings/Detail bottom sheets, and full-screen pinch-to-zoom road photo viewer (`InteractiveViewer`).
- Redesigned Operations Console (`apps/dashboard/`) with **Ant Design (`antd` + `@ant-design/icons`)**: clean neutral layout, KPI `Statistic` row, searchable/filterable `Table`, right-side `IncidentDrawer` with workflow transitions & live append-only `Timeline`, and `ScanPhotoModal` wired directly to `services/ai-worker` (CORS enabled).
