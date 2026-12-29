# NAGAR-X — API Specification

**Version:** 0.1  
**Base path:** `/api/v1`  
**Status:** Initial REST contract proposal

## 1. API conventions

- JSON request and response bodies unless uploading media.
- UTC timestamps in ISO 8601 format.
- UUIDs for resource identifiers.
- Use pagination for collection endpoints.
- Return consistent error objects.
- Authenticate with short-lived access tokens or an approved device credential.
- Enforce authorization on every endpoint.
- Use idempotency keys for upload-session creation and retryable submissions.
- Do not expose private object-storage keys or raw internal paths.

## 2. Standard error shape

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "The request contains invalid fields.",
    "requestId": "7d2c4c6d-0000-4000-8000-000000000000",
    "details": [
      {
        "field": "latitude",
        "reason": "must be between -90 and 90"
      }
    ]
  }
}
```

## 3. Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/register` | Register a contributor, if enabled |
| POST | `/auth/login` | Authenticate a user |
| POST | `/auth/refresh` | Refresh an access token |
| POST | `/auth/logout` | Revoke a refresh session |

Production authentication design must include secure password hashing or a trusted identity provider, rate limiting, session revocation, and account recovery controls.

## 4. Upload and capture

### Create upload session
`POST /uploads`

Request:

```json
{
  "mediaType": "video",
  "fileName": "road-capture-001.mp4",
  "contentType": "video/mp4",
  "sizeBytes": 18400000,
  "sha256": "hex-encoded-sha256",
  "capturedAt": "2026-12-29T08:30:00Z",
  "location": {
    "latitude": 27.7001,
    "longitude": 85.3330,
    "accuracyMeters": 12.5
  },
  "deviceId": "2a1c4c6d-0000-4000-8000-000000000000"
}
```

Response:

```json
{
  "uploadId": "3b1c4c6d-0000-4000-8000-000000000000",
  "uploadUrl": "short-lived-upload-url",
  "expiresAt": "2026-12-29T08:45:00Z"
}
```

The example coordinates and identifiers are illustrative, not real observations.

### Complete upload
`POST /uploads/{uploadId}/complete`

The server verifies the upload, checksum, and metadata, then queues inference.

### Get upload status
`GET /uploads/{uploadId}`

Possible states: `created`, `uploading`, `uploaded`, `queued`, `processing`, `processed`, `failed`, `rejected`.

## 5. Observations and AI predictions

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/observations` | Search observations |
| GET | `/observations/{id}` | Read one observation |
| GET | `/observations/{id}/predictions` | View model predictions |
| POST | `/observations/{id}/review` | Confirm or reject candidate |

Review request:

```json
{
  "decision": "accept",
  "correctedClass": "pothole",
  "note": "Visible road-surface depression; reviewed against evidence."
}
```

Only reviewer roles may perform review actions.

## 6. Incidents

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/incidents` | Search/filter incidents |
| POST | `/incidents` | Create incident from reviewed observation or authorized manual report |
| GET | `/incidents/{id}` | Incident details |
| PATCH | `/incidents/{id}` | Update permitted editable fields |
| POST | `/incidents/{id}/assign` | Assign to authorized user/team |
| POST | `/incidents/{id}/transitions` | Change workflow status |
| POST | `/incidents/{id}/observations` | Link supporting/follow-up observation |
| GET | `/incidents/{id}/events` | Read audit history |
| POST | `/incidents/{id}/merge` | Merge after authorized review |

### Incident list query

`GET /incidents?status=verified&class=pothole&nearLat=27.7001&nearLon=85.3330&radiusMeters=500&page=0&size=25`

Validate coordinates, radius, sort fields, and page size. Apply organization-level access restrictions where relevant.

### Status transition

`POST /incidents/{id}/transitions`

```json
{
  "toStatus": "in_progress",
  "reason": "Maintenance team confirmed work has started."
}
```

The server validates whether the transition is allowed for the caller and current state. Example lifecycle:

`reported → verified → assigned → in_progress → repaired_pending_verification → resolved`

Alternative transitions such as `rejected` or `reopened` must be explicitly defined. A transition to `resolved` should require evidence or a recorded exception.

## 7. Duplicate candidates

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/observations/{id}/duplicate-candidates` | List suggested matches |
| POST | `/duplicate-candidates/{id}/decision` | Mark same incident or separate |

Decision request:

```json
{
  "decision": "same_incident",
  "reason": "Same visible defect and compatible capture locations."
}
```

The system must preserve an audit record and source identifiers after a merge.

## 8. Map and reporting

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/map/incidents` | Return filtered map features |
| GET | `/reports/summary` | Operational summary |
| POST | `/reports/exports` | Start an authorized export |
| GET | `/reports/exports/{id}` | Check export status/download |

Map responses should include only fields appropriate for the caller. Public map output must not expose personal data, private evidence links, or sensitive device metadata.

## 9. Health and model operations

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health/live` | Process liveness |
| GET | `/health/ready` | Dependency readiness |
| GET | `/admin/models` | List approved model versions |
| POST | `/internal/inference-results` | Receive signed/authorized worker results |

Internal inference endpoints must not be publicly accessible. Authenticate service-to-service calls and validate model/version identifiers.

## 10. Pagination

Example response:

```json
{
  "items": [],
  "page": 0,
  "size": 25,
  "totalItems": 0,
  "totalPages": 0
}
```

## 11. API security requirements

- TLS only in production.
- Role-based and organization-scoped authorization.
- Rate limits for authentication, uploads, and public endpoints.
- File scanning and strict media validation.
- Short-lived signed media URLs.
- Audit sensitive reads and all workflow mutations.
- Validate all input; never trust client-supplied roles, model results, or status.
- Protect against replay using idempotency keys and request validation.
- Do not include secrets or personal information in error messages or logs.

## 12. Versioning and compatibility

Breaking changes require a new API version or a documented migration plan. Publish an OpenAPI specification and generate client types where practical.
