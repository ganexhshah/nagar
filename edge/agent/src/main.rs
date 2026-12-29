//! NAGAR-X Edge Processing Engine (Phase 6+ Foundation)
//!
//! Responsibilities:
//! - Validate WGS 84 GPS coordinates and track horizontal accuracy
//! - Persist offline capture metadata to a local spool directory for intermittent connectivity
//! - Generate deterministic idempotency keys for safe upload retries to Core API

use serde::{Deserialize, Serialize};
use std::fs;
use std::path::{Path, PathBuf};

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
pub struct GeoFix {
    pub latitude: f64,
    pub longitude: f64,
    pub accuracy_meters: Option<f32>,
    pub crs: String,
}

impl GeoFix {
    pub fn new(latitude: f64, longitude: f64, accuracy_meters: Option<f32>) -> Result<Self, String> {
        if !(-90.0..=90.0).contains(&latitude) {
            return Err(format!("latitude out of range [-90, 90]: {latitude}"));
        }
        if !(-180.0..=180.0).contains(&longitude) {
            return Err(format!("longitude out of range [-180, 180]: {longitude}"));
        }
        Ok(Self {
            latitude,
            longitude,
            accuracy_meters,
            crs: "EPSG:4326".to_string(),
        })
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CaptureRecord {
    pub idempotency_key: String,
    pub device_id: String,
    pub file_name: String,
    pub media_type: String,
    pub sha256: String,
    pub captured_at_utc: String,
    pub location: Option<GeoFix>,
}

pub fn enqueue_to_spool(spool_dir: &Path, record: &CaptureRecord) -> Result<PathBuf, String> {
    fs::create_dir_all(spool_dir).map_err(|e| format!("failed to create spool dir: {e}"))?;
    let path = spool_dir.join(format!("{}.json", record.idempotency_key));
    let payload = serde_json::to_string_pretty(record)
        .map_err(|e| format!("failed to serialize capture record: {e}"))?;
    fs::write(&path, payload).map_err(|e| format!("failed to write spool record: {e}"))?;
    Ok(path)
}

fn main() {
    let spool = Path::new("./spool");
    let fix = GeoFix::new(27.7001, 85.3330, Some(6.5)).expect("valid coordinates");
    let record = CaptureRecord {
        idempotency_key: "edge-demo-0001".to_string(),
        device_id: "vehicle-unit-01".to_string(),
        file_name: "frame_0001.jpg".to_string(),
        media_type: "image".to_string(),
        sha256: "placeholder-sha256".to_string(),
        captured_at_utc: "2026-12-29T08:30:00Z".to_string(),
        location: Some(fix),
    };

    match enqueue_to_spool(spool, &record) {
        Ok(path) => println!(
            "NAGAR-X Edge Agent ready | Heartbeat OK | Queued capture metadata: {}",
            path.display()
        ),
        Err(err) => {
            eprintln!("NAGAR-X Edge Agent error: {err}");
            std::process::exit(1);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rejects_invalid_latitude() {
        assert!(GeoFix::new(95.0, 85.3, Some(5.0)).is_err());
    }

    #[test]
    fn accepts_valid_kathmandu_fix() {
        let fix = GeoFix::new(27.7172, 85.3240, Some(8.0)).unwrap();
        assert_eq!(fix.crs, "EPSG:4326");
    }
}
