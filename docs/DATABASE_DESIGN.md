# NAGAR-X — Database Design

**Version:** 0.1  
**Database:** PostgreSQL with PostGIS extension  
**Design status:** Initial logical model; migrations must be reviewed before implementation

## 1. Design principles

- PostgreSQL is the source of truth for users, observations, incidents, and workflow history.
- Store large media files in object storage; store references and metadata in PostgreSQL.
- Preserve the distinction between raw observations, AI predictions, reviewed observations, and incidents.
- Use PostGIS for spatial indexing and queries.
- Store timestamps in UTC (`timestamptz`).
- Use UUID identifiers for externally referenced records.
- Keep an immutable audit history for important workflow changes.
- Avoid storing unnecessary personal or biometric data.

## 2. Core entities

### `users`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | User identifier |
| email | text unique nullable | Login identifier, if used |
| phone | text nullable | Store normalized value; protect as personal data |
| display_name | text | Display name |
| status | text | active, suspended, pending |
| created_at | timestamptz | UTC |
| updated_at | timestamptz | UTC |

### `roles` and `user_roles`
Roles: contributor, reviewer, operations, administrator, auditor. Enforce authorization in the API, not only in the UI.

### `devices`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | Registered capture device |
| owner_user_id | uuid FK | Nullable for organization-owned device |
| device_type | text | phone, vehicle_unit, test_client |
| device_label | text | Human-readable label |
| app_version | text | Client software version |
| status | text | active, revoked, maintenance |
| last_seen_at | timestamptz | Nullable |
| created_at | timestamptz | UTC |

Do not store device secrets in this table in plaintext.

### `capture_sessions`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | Capture session |
| device_id | uuid FK | Source device |
| started_at | timestamptz | UTC |
| ended_at | timestamptz nullable | UTC |
| route_label | text nullable | Optional non-sensitive label |
| consent_version | text | Notice / consent version where applicable |
| created_at | timestamptz | UTC |

### `media_assets`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | Evidence asset |
| capture_session_id | uuid FK nullable | Session |
| storage_key | text unique | Private object-storage key |
| media_type | text | image, video, redacted_image |
| sha256 | text | Integrity checksum |
| captured_at | timestamptz nullable | Source capture time |
| uploaded_at | timestamptz | Server time |
| latitude | double precision nullable | WGS84 |
| longitude | double precision nullable | WGS84 |
| location | geography(Point, 4326) nullable | Spatial point |
| gps_accuracy_m | real nullable | Reported accuracy |
| privacy_status | text | pending, processed, restricted, rejected |
| retention_until | timestamptz nullable | Policy-based expiry |

### `model_versions`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | Model release |
| model_name | text | Detector name |
| version | text | Immutable version |
| artifact_digest | text | Model checksum |
| class_map | jsonb | Class mapping |
| training_dataset_ref | text | Dataset version reference |
| released_at | timestamptz | UTC |

### `predictions`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | Prediction |
| media_asset_id | uuid FK | Source asset |
| model_version_id | uuid FK | Model used |
| frame_index | integer nullable | Video frame index |
| class_name | text | Predicted class |
| confidence | real | Model score |
| bbox | jsonb | Normalized or pixel box; document convention |
| inference_metadata | jsonb | Input size, thresholds, runtime |
| created_at | timestamptz | UTC |

### `observations`
An observation represents a candidate physical condition derived from one or more predictions or a manual submission.

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | Observation |
| media_asset_id | uuid FK | Supporting evidence |
| prediction_id | uuid FK nullable | AI prediction, if any |
| class_name | text | Reviewed or proposed class |
| observed_at | timestamptz | UTC |
| location | geography(Point, 4326) nullable | Estimated location |
| location_accuracy_m | real nullable | Uncertainty |
| review_state | text | pending, accepted, rejected |
| reviewer_user_id | uuid FK nullable | Reviewer |
| review_note | text nullable | Reason |
| created_at | timestamptz | UTC |

### `incidents`
A confirmed, trackable issue. Multiple observations can support one incident.

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | Incident |
| incident_code | text unique | Human-friendly reference |
| class_name | text | pothole, crack, etc. |
| title | text | Short description |
| description | text nullable | Reviewer description |
| location | geography(Point, 4326) | Best available incident location |
| location_accuracy_m | real nullable | Estimated uncertainty |
| severity | text nullable | Only when rubric is defined |
| status | text | reported, verified, assigned, in_progress, repaired_pending_verification, resolved, rejected |
| priority_score | real nullable | Documented prioritization output |
| created_by_user_id | uuid FK nullable | Creator |
| assigned_to | uuid FK nullable | Authorized assignee |
| created_at | timestamptz | UTC |
| updated_at | timestamptz | UTC |
| resolved_at | timestamptz nullable | UTC |

### `incident_observations`
Many-to-many relation between incidents and observations.

| Column | Type | Notes |
|---|---|---|
| incident_id | uuid FK | Incident |
| observation_id | uuid FK | Observation |
| relationship | text | initial, supporting, follow_up |
| linked_at | timestamptz | UTC |
| linked_by_user_id | uuid FK nullable | Actor |

Composite primary key: `(incident_id, observation_id)`.

### `incident_events`
Append-only workflow history.

| Column | Type | Notes |
|---|---|---|
| id | uuid PK | Event |
| incident_id | uuid FK | Incident |
| actor_user_id | uuid FK nullable | User or system actor |
| event_type | text | status_changed, assigned, note_added, merged, etc. |
| old_value | jsonb nullable | Previous state |
| new_value | jsonb nullable | New state |
| reason | text nullable | Explanation |
| created_at | timestamptz | UTC |

### `duplicate_candidates`
| Column | Type | Notes |
|---|---|---|
| id | uuid PK | Candidate pair |
| observation_id | uuid FK | New observation |
| candidate_incident_id | uuid FK | Possible existing incident |
| score | real | Ranking score, not probability unless calibrated |
| factors | jsonb | Distance, time, class, visual similarity |
| review_state | text | pending, merged, separate, dismissed |
| reviewed_by | uuid FK nullable | Reviewer |
| created_at | timestamptz | UTC |

### `organizations` and `organization_members`
Represent pilot partners or maintenance organizations. Do not assume a municipality is a customer or partner until an agreement exists.

## 3. Relationships

```text
users ----< user_roles >---- roles
users ----< devices
devices ----< capture_sessions
capture_sessions ----< media_assets
media_assets ----< predictions >---- model_versions
media_assets ----< observations
predictions ---- observations (optional)
observations ----< incident_observations >---- incidents
incidents ----< incident_events
observations ----< duplicate_candidates >---- incidents
```

## 4. Spatial indexing

Enable PostGIS and create a GiST index on spatial columns.

Example migration fragment:

```sql
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE INDEX idx_media_assets_location
ON media_assets USING GIST (location);

CREATE INDEX idx_observations_location
ON observations USING GIST (location);

CREATE INDEX idx_incidents_location
ON incidents USING GIST (location);
```

Use `ST_DWithin` for candidate searches, with distance thresholds informed by GPS uncertainty and field evaluation.

## 5. Data integrity rules

- Validate latitude in [-90, 90] and longitude in [-180, 180].
- Store coordinate reference system explicitly through PostGIS geography/geometry metadata.
- Store model confidence in [0, 1] if the model output is normalized to that range.
- Never overwrite prediction records when a model is retrained; create a new model version.
- Never delete workflow history to make a status change disappear.
- Merging incidents must preserve source IDs and event history.
- Use transactions for incident creation, observation linking, and status changes.
- Apply retention policies to media separately from incident metadata.

## 6. Privacy and retention

Define retention durations with the pilot partner and applicable legal review. Separate:
- original restricted media;
- redacted review media;
- public derivatives;
- structured incident metadata.

Support deletion or restriction workflows where legally required. Backups must have a documented expiry policy too.

## 7. Open design decisions

- Whether severity is an enum, rubric version, or structured assessment.
- Whether incidents need a separate road-segment entity.
- Whether multiple organizations can share one incident.
- Whether device identity uses certificates, rotating tokens, or another secure mechanism.
- Whether location should use `geography(Point, 4326)` or projected geometry for particular spatial operations.
