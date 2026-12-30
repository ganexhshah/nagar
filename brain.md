# NAGAR-X — Project Brain

This file is the persistent working memory for **NAGAR-X**. It captures the core project identity, non-negotiable rules, architecture, data model, conventions, and open decisions so every work session stays aligned with the specification.

---

## 1. What NAGAR-X Is

- **Name:** NAGAR-X
- **Tagline:** *See Problems. Understand Them. Resolve Them.*
- **First target:** Road-surface damage in **Nepal** (starting with visible potholes and road cracks).
- **Core value:** Not just a detector or complaint form — an end-to-end workflow:
  `observation → evidence → human verification → duplicate grouping → prioritization → maintenance tracking → follow-up repair verification`.
- **Expansion gate:** Do **not** expand to drainage, waste, streetlights, or water until the road-damage workflow is field-tested and proven useful.

---

## 2. Non-Negotiable Principles

1. **Human accountability:** AI predictions are strictly advisory. Never auto-create official incidents, auto-merge duplicates destructively, or auto-dispatch crews in the prototype.
2. **Evidence & provenance first:** Keep raw `media_assets`, `predictions` (with `model_version`), reviewed `observations`, confirmed `incidents`, and append-only `incident_events` strictly separate. Never overwrite predictions or delete workflow history.
3. **Uncertainty is explicit:** Always store and display GPS accuracy (`accuracyMeters` / `location_accuracy_m`) and model confidence. Never claim centimetre-level defect coordinates from a moving camera without validation.
4. **Privacy by design:** Avoid audio recording; restrict raw media; redact faces and licence plates before any public display; strip unnecessary EXIF from public derivatives; never log PII, secrets, or raw media.
5. **Offline tolerance & idempotency:** Capture must work under intermittent connectivity; uploads and jobs must be idempotent and safely retryable.
6. **Local validation & honesty:** Public datasets (e.g., RDD) are baseline-only. Split datasets by route/session/geography (never randomly by adjacent video frames). Report metrics by condition (day/night, dry/wet). Never fabricate numbers or claim government partnerships without formal agreement.
7. **Start simple:** Modular monolith + separate AI worker + PostgreSQL/PostGIS + S3/MinIO + durable DB/simple job queue. No premature Kafka, Redis-as-source-of-truth, Kubernetes, or custom Rust edge hardware until validated.

---

## 3. Target Architecture & Tech Stack

| Layer | Choice | Path (planned) |
|---|---|---|
| Mobile Capture | Flutter (phone first, offline queue) | `apps/mobile/` |
| Reviewer Dashboard | Next.js (map/list, review queue, merge UI) | `apps/dashboard/` |
| Core API | Java 21+ / Spring Boot modular monolith (`/api/v1`) | `services/core-api/` |
| AI Inference Worker | Python / PyTorch (ONNX export later) | `services/ai-worker/` |
| ML Research | Datasets, training, eval, model cards | `ml/` |
| Edge Agent (Phase 6+) | Rust (only after software & model validation) | `edge/agent/` |
| Database | PostgreSQL + PostGIS (`geography(Point, 4326)`, GiST indexes) | `infra/` |
| Object Storage | S3-compatible (MinIO locally) | `infra/docker/` |

---

## 4. Core Domain Model & Workflow

- **Roles:** `contributor`, `reviewer`, `operations`, `administrator`, `auditor` (RBAC enforced server-side).
- **Initial AI classes:** `pothole`, `longitudinal_crack`, `transverse_crack` (and `alligator_cracking` only if annotator agreement is consistent). Track hard negatives: shadows, patches, manhole covers, puddles, lane markings, gravel, construction cuts, stains/debris.
- **Core tables:** `users`, `roles`, `user_roles`, `devices`, `capture_sessions`, `media_assets`, `model_versions`, `predictions`, `observations`, `incidents`, `incident_observations`, `incident_events`, `duplicate_candidates`, `organizations`, `organization_members`.
- **Incident lifecycle:**
  `reported → verified → assigned → in_progress → repaired_pending_verification → resolved` (plus explicit `rejected` / `reopened`). Closure requires supporting evidence or a recorded exception.
- **API conventions (`/api/v1`):** JSON, UTC ISO 8601 timestamps, UUIDs, pagination (`items`, `page`, `size`, `totalItems`, `totalPages`), consistent `{ error: { code, message, requestId, details } }` envelope, idempotency keys on uploads, short-lived signed upload/download URLs.

---

## 5. Key Research Findings & Open Decisions

### Resolved / Key Technical Findings (2026-12-29)
- **Detector licensing:** Ultralytics YOLO (v8/v11) is **AGPL-3.0** (copyleft for closed-source/edge without Enterprise License). Benchmark permissive **Apache 2.0** detectors (**RF-DETR Nano–Large**, **RT-DETR**, or **YOLOX**) as primary production-safe candidates.
- **Public baseline dataset:** **RDD2022** (47,420 images, 55,007 training labels across 6 countries including **9,665 India** and **2,477 China_M** road-level images; **CC BY-SA 4.0**) matches our exact classes (`D00`, `D10`, `D20`, `D40`). Keep `China_D` (drone) isolated from dashcam evaluation. Treat Roboflow Universe (mostly CC BY 4.0) and Kaggle mirrors cautiously—verify upstream provenance and never trust pre-augmented splits. Local Nepal collection and route-level splits remain mandatory.
- **PyTorch + ONNX stack:** Use PyTorch + Albumentations (OpenCV) + deterministic seeding, and verify ONNX export (`onnxruntime`) early.
- **Detection vs. Segmentation:** Start Phase 1 with object detection; evaluate **SegFormer** / **RF-DETR-Seg** only if bounding boxes fail on crack geometry, and consider **SAM 2** offline as a labeling accelerator.
- **Benchmark expectations & Edge hardware:** CRDDC 2022 single-model India baselines start ~0.49–0.58 F1 (vs. ~0.71–0.79 Japan), reinforcing why local Nepal fine-tuning and human review are essential. For edge inference: Raspberry Pi 5 CPU handles Nano CNNs (~15–25 FPS) but not heavy transformers (<1 FPS); Pi 5 + Hailo-8L AI HAT+ hits ~50–60 FPS (INT8); Jetson Orin Nano (TensorRT FP16) hits 150–300+ FPS on Nano detectors and ~17 FPS on heavy RT-DETR-X. Note that 2–5 FPS sampled inference is often sufficient at 30–50 km/h.
- **Full-stack system status:** All 6 layers are now scaffolded and wired: PostgreSQL/PostGIS (`V1__init_schema.sql` + `infra/docker/docker-compose.yml`), Java 21 Spring Boot Core API (`services/core-api/`), Python FastAPI AI Worker (`services/ai-worker/`), Next.js 15 Operations Dashboard (`apps/dashboard/`, `npm run build` verified), Flutter Mobile Capture App (`apps/mobile/`, `flutter analyze` 0 errors), and Rust Edge Agent (`edge/agent/`). Local host has Node.js, Flutter, Docker, and Python 3.15; Java 21 and Rust build inside Docker.
- **Cloud GPU workflow (Google Colab — MANDATORY for training):** User's local laptop GPU is **broken/faulty**. **NEVER** run model training or CUDA/GPU workloads locally. Run 100% of model training, benchmarking, and ONNX export on Google Colab via `ml/notebooks/NAGAR_X_Colab_Pipeline.ipynb` (with Google Drive persistence). Local Docker/Python must use CPU-only wheels only.

### Open Decisions to Resolve

- Safe, repeatable phone/vehicle camera mounting method.
- Achievable GPS accuracy on target Nepal pilot routes.
- Whether bounding-box detection is sufficient for cracks or segmentation is needed.
- Severity rubric definition (must be reviewed with road-maintenance expertise).
- Data-retention periods for original video vs. redacted review media vs. metadata.
- Pilot partner/authority identification and permissions.
- Device authentication mechanism (certificates vs. rotating tokens) and whether a `road_segment` entity is needed.

---

## 6. Reference Documents

- [PROJECT_VISION.md](docs/PROJECT_VISION.md) — Scope, users, principles, success measures, risks
- [SYSTEM_ARCHITECTURE.md](docs/SYSTEM_ARCHITECTURE.md) — Logical architecture, components, security, decisions
- [DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md) — PostgreSQL + PostGIS schema, indexes, integrity rules
- [API_SPECIFICATION.md](docs/API_SPECIFICATION.md) — `/api/v1` REST contract and security requirements
- [AI_RESEARCH.md](docs/AI_RESEARCH.md) — Classes, datasets, splits, annotation, metrics, geolocation & dedup research
- [TECHNICAL_REQUIREMENTS.md](docs/TECHNICAL_REQUIREMENTS.md) — FR-001..025, NFR-001..021, acceptance criteria
- [DEVELOPMENT_ROADMAP.md](docs/DEVELOPMENT_ROADMAP.md) — Phases 0–8, repo structure, first 14 days
- [Road Damage Detection Research](docs/research/road-damage-detection/README.md) — YOLO & Apache-2.0 alternatives, PyTorch/ONNX, Nepal CV challenges, Image Segmentation (with sources)
- [Available Datasets & Licence Register](docs/research/datasets/README.md) — RDD2022, Roboflow Universe, Kaggle vetting & licensing
- [AI Experiment Plan (EXP-01..05)](docs/research/ai-experiments/README.md) — Protocols & reference benchmarks for potholes, shadows, cracks, Nepal roads, and Pi/Jetson
- [PROGRESS.md](PROGRESS.md) — Living action plan and update log
- [ATTRIBUTION.md](ATTRIBUTION.md) — Sources, licenses, and contributor/author attributions

---

## 7. Working Agreements

- Always update `PROGRESS.md` when tasks are completed or plans change.
- Update `brain.md` whenever an architecture decision, open question, or core convention is resolved or updated.
- Always credit every dataset, paper, model, and open-source tool we reference or use in `ATTRIBUTION.md` with its authors, official source, and license.
- Keep `README.md` clean and accurate as the public entry point.
