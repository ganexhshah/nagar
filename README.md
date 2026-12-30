# NAGAR-X

**See Problems. Understand Them. Resolve Them.**

NAGAR-X is an AI-assisted infrastructure observation and incident-management system beginning with **road-surface damage in Nepal** (potholes and visible cracks). It covers the full workflow:

`Capture (GPS + Time) → AI Detection → Human Review → Duplicate Grouping → Maintenance Tracking → Repair Verification`

---

## Repository Architecture

| Component | Technology | Path | Status |
|---|---|---|---|
| **AI Research & Prototype** | Python 3.15, PyTorch, TorchVision, OpenCV, Leaflet/OSM | [ml/](ml/README.md) | Smoke-tested (image/video CLI, GPS/EXIF/GPX/CSV, GeoJSON, OSM map, trainer, evaluator) |
| **AI Intelligence Worker** | Python, FastAPI, PyTorch | [services/ai-worker/](services/ai-worker/) | HTTP inference (`/infer/image`) + uncertainty-aware duplicate scoring (`/duplicates/score`) |
| **Core Backend API** | Java 25, Spring Boot, Flyway | [services/core-api/](services/core-api/) | `/api/v1` REST API (incidents, transitions, audit events, idempotent uploads, PostGIS `ST_DWithin`) |
| **Geographic Database** | PostgreSQL 16 + PostGIS 3.4 | [V1__init_schema.sql](services/core-api/src/main/resources/db/migration/V1__init_schema.sql) | Full logical schema + GiST spatial indexes |
| **Operations Dashboard** | Next.js 15, React 19, TypeScript | [apps/dashboard/](apps/dashboard/) | Reviewer queue, status/class filters, transition actions, OSM links |
| **Mobile Capture App** | Flutter (Material 3) | [apps/mobile/](apps/mobile/) | Privacy notice, GPS accuracy metadata, offline idempotent upload queue |
| **Edge Processing Engine** | Rust | [edge/agent/](edge/agent/) | WGS 84 validation, local disk-backed offline spool, unit tests (Phase 6+ foundation) |
| **Local Stack** | Docker Compose (PostGIS + SeaweedFS S3 + Services) | [infra/docker/docker-compose.yml](infra/docker/docker-compose.yml) | Verified live (`docker compose up -d --build`, all 5 containers healthy) |

---

## Documentation & Project Brain

- [Project Brain](brain.md) — Core identity, non-negotiable principles, tech stack, and working agreements
- [Progress & Work Plan](PROGRESS.md) — Living task checklist and update log
- [Sources & Attributions](ATTRIBUTION.md) — Datasets, research papers, models, and open-source licenses
- **Specifications (`docs/`):**
  - [PROJECT_VISION.md](docs/PROJECT_VISION.md) · [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) · [DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md)
  - [API_SPECIFICATION.md](docs/API_SPECIFICATION.md) · [AI_RESEARCH.md](docs/AI_RESEARCH.md) · [TECHNICAL_REQUIREMENTS.md](docs/TECHNICAL_REQUIREMENTS.md) · [DEVELOPMENT_ROADMAP.md](docs/DEVELOPMENT_ROADMAP.md)
- **Research (`docs/research/`):**
  - [A. Road Damage Detection](docs/research/road-damage-detection/README.md)
  - [B. Available Datasets & Licence Register](docs/research/datasets/README.md)
  - [C. AI Experiment Plan (`EXP-01`..`EXP-05`)](docs/research/ai-experiments/README.md)

---

## Quick Start

### 0. Run AI Training & Inference on Google Colab (Zero Local GPU Load)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/ganexhshah/nagar/blob/main/ml/notebooks/NAGAR_X_Colab_Pipeline.ipynb)

Open [NAGAR_X_Colab_Pipeline.ipynb](ml/notebooks/NAGAR_X_Colab_Pipeline.ipynb) in Google Colab (`Runtime → Change runtime type → T4 GPU`) to run PyTorch training, inference, OpenStreetMap export, and evaluation on cloud GPUs and save checkpoints directly to Google Drive.

### 1. Run the AI Prototype CLI (Image/Video + GPS + OpenStreetMap)
```powershell
$env:PYTHONPATH = "d:\nagar\ml"
ml\.venv\Scripts\python.exe -m nagar_ai.cli path\to\road_001.jpg `
  --lat 27.7001 --lon 85.3330 --gps-accuracy-m 8.5 `
  --out-vis ml\outputs\vis.jpg `
  --out-geojson ml\outputs\obs.geojson `
  --out-map ml\outputs\map.html
```

### 2. Run the Full Containerized Stack (Docker)
```powershell
cd infra\docker
copy .env.example .env
docker compose up --build
```
- Core API: `http://localhost:8080/api/v1/health/live`
- AI Worker: `http://localhost:8000/health/live`
- Operations Dashboard: `http://localhost:3000`
- SeaweedFS S3 API: `http://localhost:9000` (Master UI: `http://localhost:9333`)
