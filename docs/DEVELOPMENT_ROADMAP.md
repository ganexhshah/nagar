# NAGAR-X — Development Roadmap

**Version:** 0.1  
**Approach:** Evidence-driven, milestone-based development  
**Initial product:** Road-damage observation and incident workflow

## 1. Guiding rule

Build the smallest end-to-end system that can be tested on real roads. Do not build a distributed platform, custom hardware, or multiple AI classes before validating the core problem and data.

The schedule below is a planning estimate, not a guarantee. Duration depends on team size, available hardware, dataset access, and pilot permissions.

## 2. Phase 0 — Discovery and feasibility

**Goal:** Verify that the problem, users, data, and pilot path are real.

Tasks:
- Interview road users, mechanics, civil engineers, and potential municipal/road-maintenance stakeholders.
- Map current reporting and repair workflows in one target area.
- Identify the authority responsible for selected road segments.
- Review existing Nepal and international products, research, and datasets.
- Check dataset licences and local data-collection permissions.
- Define the first damage classes and annotation guide.
- Estimate device, connectivity, storage, and field-operation costs.

Deliverables:
- Problem discovery report.
- Stakeholder and workflow map.
- Competitor/prior-art review.
- Data and privacy plan.
- Pilot candidate area and permission checklist.

**Exit gate:** At least one credible pilot stakeholder or a clearly documented alternative evaluation plan; a feasible way to collect and label local data.

## 3. Phase 1 — AI baseline

**Goal:** Demonstrate repeatable road-damage detection on recorded media.

Tasks:
- Set up Python environment and experiment tracking.
- Review public road-damage datasets and licences.
- Create a dataset inventory and class mapping.
- Train or fine-tune a baseline detector.
- Create a geographically separated held-out test set.
- Evaluate precision, recall, per-class errors, and performance by condition.
- Review false positives and false negatives manually.

Deliverables:
- Reproducible training scripts/configuration.
- Dataset card.
- Baseline model.
- Evaluation report.
- Model limitations document.

**Exit gate:** A reproducible model evaluation with known limitations. Do not claim field readiness based on a public dataset alone.

## 4. Phase 2 — Local data collection and validation

**Goal:** Determine whether the model works on target Nepal road conditions.

Tasks:
- Obtain appropriate permissions and provide recording notices.
- Collect a limited set of images/video across selected routes and conditions.
- Avoid unnecessary recording of people and vehicle plates.
- Annotate data using a written protocol.
- Measure annotator agreement.
- Fine-tune and evaluate without contaminating the held-out test set.
- Report route-level and condition-level metrics.

Deliverables:
- Local dataset with controlled access.
- Annotation guide and quality report.
- Local validation report.
- Updated model card.

**Exit gate:** Evidence that the model is useful enough for a controlled prototype, with documented failure modes.

## 5. Phase 3 — Geolocation and incident intelligence

**Goal:** Turn detections into reviewable location-aware observations.

Tasks:
- Build a capture metadata format.
- Associate frame timestamps with GPS readings.
- Store GPS accuracy and location method.
- Build PostGIS spatial queries.
- Implement nearby duplicate suggestions using spatial, temporal, class, and visual signals.
- Keep merge decisions human-reviewed.
- Validate location error against surveyed reference points.

Deliverables:
- Geospatial observation pipeline.
- Map of candidate observations.
- Duplicate-candidate workflow.
- Location error report.

**Exit gate:** Reviewers can understand where a candidate was observed and how uncertain its location is.

## 6. Phase 4 — Core backend and reviewer dashboard

**Goal:** Implement a reliable incident workflow.

Tasks:
- Build Spring Boot modular monolith.
- Implement authentication, roles, devices, uploads, observations, incidents, and audit events.
- Integrate PostgreSQL/PostGIS and object storage.
- Build Next.js review dashboard.
- Add map/list filters, evidence review, duplicate decisions, assignments, and status transitions.
- Add automated integration and authorization tests.

Deliverables:
- Versioned REST API and OpenAPI document.
- Database migrations.
- Reviewer dashboard.
- Audit trail.
- Test report.

**Exit gate:** An observation can be reviewed and converted into a trackable incident with complete history.

## 7. Phase 5 — Capture application and offline support

**Goal:** Make field capture practical.

Tasks:
- Build Flutter capture flow.
- Request camera and location permissions with clear explanations.
- Capture images or short clips.
- Store pending uploads locally.
- Retry safely when connectivity returns.
- Show upload and processing status.
- Add a clear recording indicator and user controls.

Deliverables:
- Android test build.
- Offline/retry test report.
- Capture usability feedback.

**Exit gate:** A field user can capture and submit evidence reliably under realistic network conditions.

## 8. Phase 6 — Rust edge agent and physical prototype

**Goal:** Evaluate a dedicated vehicle-mounted device only after software and data assumptions are validated.

Tasks:
- Select hardware based on measured model/runtime benchmarks.
- Design a safe, stable camera mount.
- Add GPS and optional IMU integration.
- Implement Rust device agent for capture coordination, buffering, health, and upload.
- Evaluate ONNX Runtime or another suitable inference runtime.
- Measure power, thermal behaviour, frame rate, storage, and network use.
- Ensure device operation does not distract drivers or obstruct vehicle controls.

Deliverables:
- Benchmarked device prototype.
- Hardware bill of materials.
- Safety and installation checklist.
- Field reliability report.

**Exit gate:** The device performs consistently on a controlled route without creating unsafe driver interaction.

## 9. Phase 7 — Controlled field pilot

**Goal:** Test the complete workflow with real users and an agreed partner.

Tasks:
- Select a small, permissioned pilot area.
- Train contributors and reviewers.
- Define escalation and response expectations with the partner.
- Run repeated routes.
- Compare system observations with manual ground truth.
- Measure review time, false reports, location error, duplicate handling, and workflow completion.
- Collect user feedback and document failures.
- Do not publish authority response claims without partner confirmation.

Deliverables:
- Pilot report.
- Measured system performance.
- Operational lessons.
- Prioritized improvement backlog.

**Exit gate:** Evidence of practical usefulness and a clear decision to iterate, expand, or stop.

## 10. Phase 8 — Expansion decision

Only after the road pilot succeeds, consider:
- drainage blockage;
- damaged streetlights;
- waste accumulation;
- water leakage;
- other public infrastructure.

Each new category needs its own problem discovery, data protocol, model evaluation, responsible authority, and workflow. Do not assume one detector or one reporting process works for all categories.

## 11. Suggested initial repository structure

```text
nagar-x/
├── apps/
│   ├── mobile/                 # Flutter capture app
│   └── dashboard/              # Next.js reviewer dashboard
├── services/
│   ├── core-api/               # Java / Spring Boot
│   └── ai-worker/              # Python / PyTorch
├── edge/
│   └── agent/                  # Rust; introduced after validation
├── ml/
│   ├── datasets/
│   ├── experiments/
│   ├── training/
│   ├── evaluation/
│   └── model-cards/
├── infra/
│   ├── docker/
│   └── monitoring/
├── docs/
│   ├── PROJECT_VISION.md
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── TECHNICAL_REQUIREMENTS.md
│   ├── AI_RESEARCH.md
│   ├── DATABASE_DESIGN.md
│   ├── API_SPECIFICATION.md
│   └── DEVELOPMENT_ROADMAP.md
└── README.md
```

## 12. First 14 working days

| Day | Focus | Output |
|---|---|---|
| 1 | Confirm scope and target area | Scope statement |
| 2 | Stakeholder interview plan | Interview questions |
| 3 | Existing-solution review | Competitor matrix |
| 4 | Dataset research | Dataset/licence register |
| 5 | Annotation definitions | Label guide v1 |
| 6 | Local data and privacy plan | Collection protocol |
| 7 | Development environment | Reproducible setup |
| 8 | Dataset inspection | Class and quality summary |
| 9 | Baseline model selection | Model decision record |
| 10 | Baseline experiment | First training run |
| 11 | Validation | Metrics and error examples |
| 12 | Geolocation feasibility | GPS test plan |
| 13 | Prototype workflow sketch | End-to-end sequence |
| 14 | Review and decision gate | Phase 1 backlog |

## 13. Definition of done

A phase is complete only when:
- deliverables exist in the repository;
- setup steps are reproducible;
- tests or evaluation are recorded;
- known limitations are documented;
- privacy and safety implications are reviewed;
- the exit criteria are met.

A successful demo is not a substitute for a measured evaluation or a real pilot.
