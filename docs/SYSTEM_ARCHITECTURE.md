# NAGAR-X — System Architecture

**Version:** 0.1  
**Architecture status:** Initial prototype architecture; subject to validation

## 1. Architecture goals

- Separate capture, AI inference, incident management, and user interfaces.
- Support both phone-based capture and a future vehicle-mounted edge unit.
- Work with intermittent mobile connectivity.
- Preserve evidence provenance and model-version information.
- Make uncertain detections and locations explicit.
- Start as a modular monolith plus an independent AI worker; avoid premature microservices.

## 2. High-level logical architecture

```text
[Phone / Vehicle Camera]
          |
          v
[Capture Client]
  - image/video
  - timestamp
  - GPS + accuracy
  - device metadata
          |
          v
[Local Queue / Upload]
  - retry
  - resumable upload
  - consent / privacy checks
          |
          v
[Media Ingestion API] ------> [Object Storage]
          |
          v
[AI Inference Worker]
  - frame sampling
  - detection
  - confidence
  - model version
          |
          v
[Observation Service]
  - candidate observation
  - geolocation estimate
  - provenance
          |
          v
[Incident Intelligence]
  - spatial candidate search
  - visual/time similarity
  - duplicate suggestions
  - human review
          |
          v
[Incident Management API]
  - status / assignment
  - audit history
  - repair evidence
          |
     +----+------------------+
     |                       |
     v                       v
[Flutter Client]      [Next.js Dashboard]
                             |
                             v
                    [Authority / Pilot Users]
```

## 3. Recommended deployment shape

### Prototype
Use a small number of deployable components:
1. **Capture client:** Flutter app or a command-line/video ingestion tool for early experiments.
2. **Core API:** Java 21+ with Spring Boot, modular monolith.
3. **AI worker:** Python with PyTorch and an inference interface.
4. **Database:** PostgreSQL with PostGIS.
5. **Object storage:** S3-compatible storage such as MinIO for local development.
6. **Web dashboard:** Next.js for reviewer and operations workflows.

Redis, Kafka, Kubernetes, and a separate Rust edge runtime are not required for the first end-to-end prototype.

### Later field device
Introduce a Rust edge agent when there is a tested need for reliable local capture, buffering, sensor integration, or constrained-device processing. Consider an NVIDIA Jetson or Raspberry Pi only after benchmarking the selected model against the hardware budget and required frame rate.

## 4. Component responsibilities

### 4.1 Capture client
- Capture still images or video with user awareness.
- Collect GPS coordinates, timestamp, and reported GPS accuracy.
- Allow a user to review and submit a capture.
- Store pending uploads locally when offline.
- Retry uploads safely using idempotency keys.
- Avoid recording continuously by default.
- Provide a clear indicator while recording.

### 4.2 Ingestion API
- Authenticate the submitting user or registered device.
- Validate file type, size, and metadata.
- Create an upload record and evidence identifier.
- Store original media in restricted object storage.
- Queue inference work.
- Record checksums and upload provenance.

### 4.3 AI inference worker
- Decode media safely.
- Sample frames using a documented strategy.
- Run the selected model.
- Return bounding boxes, class labels, confidence scores, and frame references.
- Record model name, version, input dimensions, and inference configuration.
- Never create an official incident directly from a raw model prediction.

### 4.4 Geolocation
A camera frame's GPS position is not necessarily the exact position of a pothole. The first version should associate detections with the capture location and a stated uncertainty radius. Later work may estimate camera orientation, vehicle motion, camera calibration, and the defect's position relative to the vehicle.

Store:
- latitude and longitude;
- coordinate reference system (WGS 84 / EPSG:4326);
- GPS accuracy in metres, if provided;
- capture timestamp;
- location method;
- location confidence / quality status.

### 4.5 Incident intelligence
- Find nearby open incidents using PostGIS.
- Compare class, time, location uncertainty, and visual evidence.
- Return duplicate candidates with reasons and scores.
- Require human confirmation for merges in the prototype.
- Preserve merged incident identifiers and audit history.

Do not use a single arbitrary distance threshold as the sole duplicate rule.

### 4.6 Core API
Owns users, devices, observations, incidents, assignments, status transitions, comments, and audit events. It should enforce role-based permissions and validation.

### 4.7 Dashboard
- Map and list views.
- Filters by class, status, date, confidence, and area.
- Evidence viewer with privacy safeguards.
- Review queue.
- Duplicate candidate comparison.
- Incident status and assignment workflow.
- Export for pilot reporting.

## 5. Data flow

1. Client requests an upload session.
2. API returns a short-lived upload authorization or accepts a bounded upload.
3. Client uploads media and metadata.
4. API records evidence and queues an inference job.
5. AI worker processes the media and writes predictions.
6. Observation logic associates predictions with capture metadata.
7. Duplicate engine returns candidate matches.
8. Reviewer confirms, rejects, or merges.
9. Confirmed incident enters the operational workflow.
10. Authorized user updates status and attaches evidence.
11. Closure is recorded with actor, time, and supporting evidence.

## 6. Event and queue strategy

For the prototype, use a simple durable job queue or database-backed job table. Ensure retries, dead-letter handling, and idempotency.

Adopt Kafka only when measured event volume, multiple independent consumers, replay requirements, or throughput justify it. Redis may be used for caching or short-lived coordination, but it must not be the source of truth for incidents.

## 7. Security and privacy architecture

- TLS for all network traffic.
- Encryption at rest for database backups and object storage.
- Role-based access control.
- Short-lived upload/download links.
- Restricted original-media access.
- Configurable retention and deletion process.
- Audit logs for access to evidence and changes to incidents.
- Strip unnecessary EXIF metadata from public derivatives.
- Detect and blur faces and licence plates before public display where feasible.
- Keep unredacted evidence access limited to authorized reviewers with a documented purpose.
- Do not use captured media for unrelated model training without an appropriate legal basis and clear notice/consent.

## 8. Reliability and observability

Track:
- upload success and retry counts;
- inference queue age;
- inference latency and failures;
- model version distribution;
- API latency and error rates;
- duplicate suggestion and reviewer override rates;
- storage use;
- device heartbeat and software version.

Use structured logs with correlation IDs. Avoid logging personal data, access tokens, or raw image content.

## 9. Architecture decisions

| Decision | Initial choice | Reason |
|---|---|---|
| Backend shape | Spring Boot modular monolith | Easier to build and operate initially |
| AI deployment | Separate Python worker | ML ecosystem and independent scaling |
| Database | PostgreSQL + PostGIS | Relational integrity and geospatial queries |
| Media | S3-compatible object storage | Large files should not live in database rows |
| Messaging | Durable job queue first | Avoid premature Kafka operations |
| Edge | Phone capture first; Rust later | Validate use case before hardware complexity |
| Frontend | Flutter capture + Next.js review | Separate field capture and operations workflows |

## 10. Key unresolved design questions

- Which phone or vehicle camera mounting method is safe and repeatable?
- What GPS accuracy is achievable on target roads?
- Which damage classes can be labelled consistently?
- Should inference run on-device, on a nearby edge computer, or in the cloud?
- What is the data-retention period for original video?
- Which authority or organization can participate in a pilot?
