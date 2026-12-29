-- NAGAR-X Initial Database Schema (PostgreSQL + PostGIS)
-- Aligned with docs/DATABASE_DESIGN.md (v0.1)

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS postgis;

-- 1. Users & Role-Based Access Control
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT UNIQUE,
    phone TEXT,
    display_name TEXT NOT NULL,
    password_hash TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended', 'pending')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT UNIQUE NOT NULL CHECK (name IN ('contributor', 'reviewer', 'operations', 'administrator', 'auditor'))
);

CREATE TABLE user_roles (
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id UUID NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, role_id)
);

-- Seed canonical roles
INSERT INTO roles (name) VALUES
    ('contributor'),
    ('reviewer'),
    ('operations'),
    ('administrator'),
    ('auditor')
ON CONFLICT (name) DO NOTHING;

-- 2. Organizations (Pilot Partners / Maintenance Teams)
CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    org_type TEXT NOT NULL DEFAULT 'pilot_partner',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE organization_members (
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    member_role TEXT NOT NULL DEFAULT 'member',
    PRIMARY KEY (organization_id, user_id)
);

-- 3. Capture Devices & Sessions
CREATE TABLE devices (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    device_type TEXT NOT NULL CHECK (device_type IN ('phone', 'vehicle_unit', 'test_client')),
    device_label TEXT NOT NULL,
    app_version TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'revoked', 'maintenance')),
    last_seen_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE capture_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    device_id UUID NOT NULL REFERENCES devices(id) ON DELETE RESTRICT,
    started_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ended_at TIMESTAMPTZ,
    route_label TEXT,
    consent_version TEXT NOT NULL DEFAULT 'v0.1',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Media Assets (references private object-storage keys; never raw binaries)
CREATE TABLE media_assets (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    capture_session_id UUID REFERENCES capture_sessions(id) ON DELETE SET NULL,
    idempotency_key TEXT UNIQUE,
    storage_key TEXT UNIQUE NOT NULL,
    media_type TEXT NOT NULL CHECK (media_type IN ('image', 'video', 'redacted_image')),
    content_type TEXT,
    size_bytes BIGINT CHECK (size_bytes IS NULL OR size_bytes >= 0),
    sha256 TEXT NOT NULL,
    captured_at TIMESTAMPTZ,
    uploaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    latitude DOUBLE PRECISION CHECK (latitude IS NULL OR (latitude >= -90 AND latitude <= 90)),
    longitude DOUBLE PRECISION CHECK (longitude IS NULL OR (longitude >= -180 AND longitude <= 180)),
    location GEOGRAPHY(Point, 4326),
    gps_accuracy_m REAL CHECK (gps_accuracy_m IS NULL OR gps_accuracy_m >= 0),
    upload_status TEXT NOT NULL DEFAULT 'created' CHECK (
        upload_status IN ('created', 'uploading', 'uploaded', 'queued', 'processing', 'processed', 'failed', 'rejected')
    ),
    privacy_status TEXT NOT NULL DEFAULT 'pending' CHECK (
        privacy_status IN ('pending', 'processed', 'restricted', 'rejected')
    ),
    retention_until TIMESTAMPTZ
);

CREATE INDEX idx_media_assets_location ON media_assets USING GIST (location);
CREATE INDEX idx_media_assets_upload_status ON media_assets (upload_status);

-- 5. Model Versions & Immutable AI Predictions
CREATE TABLE model_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    model_name TEXT NOT NULL,
    version TEXT NOT NULL,
    artifact_digest TEXT NOT NULL,
    class_map JSONB NOT NULL,
    training_dataset_ref TEXT,
    released_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (model_name, version)
);

CREATE TABLE predictions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    media_asset_id UUID NOT NULL REFERENCES media_assets(id) ON DELETE RESTRICT,
    model_version_id UUID NOT NULL REFERENCES model_versions(id) ON DELETE RESTRICT,
    frame_index INTEGER,
    class_name TEXT NOT NULL,
    confidence REAL NOT NULL CHECK (confidence >= 0.0 AND confidence <= 1.0),
    bbox JSONB NOT NULL,
    inference_metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_predictions_media_asset ON predictions (media_asset_id);

-- 6. Observations (Human-Reviewable Candidates)
CREATE TABLE observations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    media_asset_id UUID NOT NULL REFERENCES media_assets(id) ON DELETE RESTRICT,
    prediction_id UUID REFERENCES predictions(id) ON DELETE SET NULL,
    class_name TEXT NOT NULL,
    observed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    latitude DOUBLE PRECISION CHECK (latitude IS NULL OR (latitude >= -90 AND latitude <= 90)),
    longitude DOUBLE PRECISION CHECK (longitude IS NULL OR (longitude >= -180 AND longitude <= 180)),
    location GEOGRAPHY(Point, 4326),
    location_accuracy_m REAL CHECK (location_accuracy_m IS NULL OR location_accuracy_m >= 0),
    review_state TEXT NOT NULL DEFAULT 'pending' CHECK (review_state IN ('pending', 'accepted', 'rejected')),
    reviewer_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    review_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_observations_location ON observations USING GIST (location);
CREATE INDEX idx_observations_review_state ON observations (review_state);

-- 7. Incidents, Links, Append-Only Audit Events & Duplicate Candidates
CREATE TABLE incidents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_code TEXT UNIQUE NOT NULL,
    class_name TEXT NOT NULL,
    title TEXT NOT NULL,
    description TEXT,
    latitude DOUBLE PRECISION NOT NULL CHECK (latitude >= -90 AND latitude <= 90),
    longitude DOUBLE PRECISION NOT NULL CHECK (longitude >= -180 AND longitude <= 180),
    location GEOGRAPHY(Point, 4326) NOT NULL,
    location_accuracy_m REAL CHECK (location_accuracy_m IS NULL OR location_accuracy_m >= 0),
    severity TEXT,
    status TEXT NOT NULL DEFAULT 'reported' CHECK (
        status IN (
            'reported', 'verified', 'assigned', 'in_progress',
            'repaired_pending_verification', 'resolved', 'rejected', 'reopened'
        )
    ),
    priority_score REAL,
    created_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    assigned_to UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ
);

CREATE INDEX idx_incidents_location ON incidents USING GIST (location);
CREATE INDEX idx_incidents_status_class ON incidents (status, class_name);

CREATE TABLE incident_observations (
    incident_id UUID NOT NULL REFERENCES incidents(id) ON DELETE RESTRICT,
    observation_id UUID NOT NULL REFERENCES observations(id) ON DELETE RESTRICT,
    relationship TEXT NOT NULL CHECK (relationship IN ('initial', 'supporting', 'follow_up')),
    linked_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    linked_by_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    PRIMARY KEY (incident_id, observation_id)
);

CREATE TABLE incident_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    incident_id UUID NOT NULL REFERENCES incidents(id) ON DELETE RESTRICT,
    actor_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    event_type TEXT NOT NULL,
    old_value JSONB,
    new_value JSONB,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_incident_events_incident ON incident_events (incident_id, created_at);

CREATE TABLE duplicate_candidates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    observation_id UUID NOT NULL REFERENCES observations(id) ON DELETE CASCADE,
    candidate_incident_id UUID NOT NULL REFERENCES incidents(id) ON DELETE CASCADE,
    score REAL NOT NULL,
    factors JSONB NOT NULL,
    review_state TEXT NOT NULL DEFAULT 'pending' CHECK (review_state IN ('pending', 'merged', 'separate', 'dismissed')),
    reviewed_by UUID REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_duplicate_candidates_obs ON duplicate_candidates (observation_id);
