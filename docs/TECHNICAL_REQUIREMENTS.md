# NAGAR-X — Technical Requirements

**Version:** 0.1  
**Scope:** Road-damage prototype

## 1. Purpose

This document defines initial functional and non-functional requirements for the first NAGAR-X prototype. Requirements marked **TBD** must be resolved through research, benchmarking, or pilot feedback.

## 2. Functional requirements

### Capture and ingestion
- **FR-001:** The system shall accept road images and short video clips from an authenticated client.
- **FR-002:** The client should record capture time and GPS coordinates when permission and hardware are available.
- **FR-003:** The system shall store reported GPS accuracy and distinguish missing location from zero-valued coordinates.
- **FR-004:** The client shall retain pending uploads and retry after connectivity returns.
- **FR-005:** Upload retries shall not create duplicate evidence records.
- **FR-006:** The system shall validate file type, size, and basic media integrity.

### AI detection
- **FR-007:** The AI worker shall identify configured road-damage classes.
- **FR-008:** Each prediction shall include class, confidence, bounding box, source frame, model identifier, and model version.
- **FR-009:** The system shall preserve the distinction between an AI prediction, a reviewed observation, and a confirmed incident.
- **FR-010:** The system shall allow a reviewer to correct a class or reject a false detection.

### Geospatial and duplicate handling
- **FR-011:** The system shall store geographic coordinates using a geospatially appropriate data type.
- **FR-012:** The system shall show location accuracy or uncertainty to reviewers.
- **FR-013:** The system shall suggest nearby potentially duplicate incidents.
- **FR-014:** Duplicate suggestions shall include explainable matching factors.
- **FR-015:** A human reviewer shall approve merges in the initial release.

### Incident workflow
- **FR-016:** Authorized reviewers shall confirm, reject, or request more evidence.
- **FR-017:** Authorized operations users shall assign incidents and update status.
- **FR-018:** Every status change shall record actor, timestamp, and previous/new state.
- **FR-019:** The system shall support comments and attachments.
- **FR-020:** Closure shall require a reason and supporting evidence or an explicitly recorded exception.
- **FR-021:** The system shall support a follow-up observation linked to an existing incident.

### Dashboard and reporting
- **FR-022:** Reviewers shall view incidents on a map and in a sortable list.
- **FR-023:** Users shall filter by status, class, time range, and geographic area.
- **FR-024:** Authorized users shall export incident data for pilot evaluation.
- **FR-025:** Public views, if introduced, shall use privacy-filtered evidence and exclude sensitive fields.

## 3. Non-functional requirements

### Performance
- **NFR-001:** API response-time objectives shall be established after baseline load testing.
- **NFR-002:** Inference throughput and latency shall be benchmarked on the actual target hardware.
- **NFR-003:** Large media uploads shall support bounded size and resumable/retry behaviour where practical.

### Reliability
- **NFR-004:** Failed inference jobs shall be retryable and eventually visible as failed.
- **NFR-005:** Job processing and upload endpoints shall be idempotent.
- **NFR-006:** Database backups and restore procedures shall be tested before a field pilot.
- **NFR-007:** The capture client shall tolerate temporary network loss.

### Security
- **NFR-008:** All production network communication shall use TLS.
- **NFR-009:** Access shall follow least privilege and role-based authorization.
- **NFR-010:** Secrets shall be stored outside source control.
- **NFR-011:** Evidence access and sensitive administrative actions shall be audited.
- **NFR-012:** Uploaded media shall be treated as untrusted input and processed in a constrained environment.

### Privacy
- **NFR-013:** Collect only data needed for the stated road-monitoring purpose.
- **NFR-014:** Avoid audio capture unless a separately justified feature requires it.
- **NFR-015:** Provide notice and obtain appropriate permission for recording and data use.
- **NFR-016:** Face and licence-plate redaction shall be evaluated before public sharing.
- **NFR-017:** Define retention, deletion, access, and incident-response procedures before deployment.

### Maintainability
- **NFR-018:** APIs shall be versioned and documented.
- **NFR-019:** AI models and datasets shall have versioned metadata.
- **NFR-020:** Core workflows shall have automated tests.
- **NFR-021:** Services shall expose health and readiness checks.

## 4. Initial AI evaluation requirements

Report at minimum:
- precision, recall, F1 score;
- average precision / mAP where appropriate;
- confusion matrix by class;
- performance by day/night, dry/wet, camera type, and road context;
- false positives per kilometre or per recording hour;
- inference latency and resource use;
- performance on a held-out geographic test set.

Do not report only overall accuracy. Class imbalance can make accuracy misleading.

## 5. Initial prototype acceptance criteria

The prototype is acceptable for a controlled demonstration when:
1. A test recording can be ingested reproducibly.
2. The selected model produces saved predictions with version metadata.
3. Predictions can be associated with capture GPS metadata and its accuracy.
4. A reviewer can confirm or reject a candidate.
5. Nearby duplicate candidates can be displayed without automatic destructive merging.
6. A confirmed incident can move through documented status transitions.
7. A follow-up image can be attached to an incident.
8. An evaluation report can be generated from a held-out test set.
9. Privacy and access controls are demonstrated on sample data.

Numerical accuracy thresholds must be agreed after collecting a representative validation dataset; they should not be invented before baseline evaluation.

## 6. Proposed roles

| Role | Permissions |
|---|---|
| Contributor | Submit and view own submissions as permitted |
| Reviewer | Review predictions, confirm/reject, suggest merges |
| Operations user | Assign and update incidents |
| Administrator | Manage users, devices, configuration |
| Auditor / evaluator | Read approved records and audit history |

## 7. Constraints and assumptions

- Early development may use public datasets for baseline experiments, but local validation is mandatory.
- GPS location is approximate and must not be presented as the exact defect coordinate without a validated method.
- AI output is advisory.
- Official authority workflows require partnership and authorization.
- Hardware selection depends on measured inference performance, power, thermal behaviour, and budget.
