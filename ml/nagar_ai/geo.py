"""Geolocation, EXIF/track parsing, temporal interpolation, and GeoJSON export.

Conventions aligned with DATABASE_DESIGN.md & TECHNICAL_REQUIREMENTS.md:
- Coordinate Reference System: WGS 84 (EPSG:4326)
- Strict validation: latitude in [-90, 90], longitude in [-180, 180]
- Missing location is represented as None (never substituted with 0.0, 0.0)
- Location uncertainty (accuracy_meters) is always preserved and exposed
"""

from __future__ import annotations

import csv
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import ExifTags, Image

from .schema import GeoLocation, MediaReport


def validate_coordinates(latitude: float, longitude: float) -> None:
    if not (-90.0 <= latitude <= 90.0):
        raise ValueError(f"Latitude must be in [-90, 90], got {latitude}")
    if not (-180.0 <= longitude <= 180.0):
        raise ValueError(f"Longitude must be in [-180, 180], got {longitude}")


def classify_location_quality(accuracy_meters: Optional[float]) -> str:
    if accuracy_meters is None:
        return "unknown"
    if accuracy_meters <= 5.0:
        return "high"
    if accuracy_meters <= 15.0:
        return "medium"
    return "low"


def parse_iso_utc(ts: str) -> datetime:
    cleaned = ts.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    dt = datetime.fromisoformat(cleaned)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def format_iso_utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _rational_to_float(val: Any) -> float:
    try:
        return float(val)
    except TypeError:
        return float(val[0]) / float(val[1])


def _dms_to_decimal(dms: Tuple[Any, Any, Any], ref: str) -> float:
    degrees = _rational_to_float(dms[0])
    minutes = _rational_to_float(dms[1])
    seconds = _rational_to_float(dms[2])
    decimal = degrees + (minutes / 60.0) + (seconds / 3600.0)
    if ref.upper() in ("S", "W"):
        decimal = -decimal
    return decimal


def extract_exif_geo_and_time(
    image_path: Path,
) -> Tuple[Optional[GeoLocation], Optional[datetime]]:
    """Extract WGS 84 GPS coordinates, horizontal accuracy, and capture timestamp from EXIF."""
    try:
        with Image.open(image_path) as img:
            exif_raw = img.getexif()
            if not exif_raw:
                return None, None

            tag_map = {ExifTags.TAGS.get(k, k): v for k, v in exif_raw.items()}

            captured_dt: Optional[datetime] = None
            dt_str = tag_map.get("DateTimeOriginal") or tag_map.get("DateTime")
            if isinstance(dt_str, str):
                try:
                    captured_dt = datetime.strptime(
                        dt_str.strip(), "%Y:%m:%d %H:%M:%S"
                    ).replace(tzinfo=timezone.utc)
                except ValueError:
                    captured_dt = None

            gps_ifd = None
            try:
                gps_ifd = exif_raw.get_ifd(ExifTags.IFD.GPSInfo)
            except Exception:
                gps_ifd = tag_map.get("GPSInfo")

            if not gps_ifd or not isinstance(gps_ifd, dict):
                return None, captured_dt

            gps = {ExifTags.GPSTAGS.get(k, k): v for k, v in gps_ifd.items()}
            lat_dms = gps.get("GPSLatitude")
            lat_ref = gps.get("GPSLatitudeRef")
            lon_dms = gps.get("GPSLongitude")
            lon_ref = gps.get("GPSLongitudeRef")

            if not (lat_dms and lat_ref and lon_dms and lon_ref):
                return None, captured_dt

            lat = _dms_to_decimal(lat_dms, str(lat_ref))
            lon = _dms_to_decimal(lon_dms, str(lon_ref))
            validate_coordinates(lat, lon)

            acc_val = gps.get("GPSHPositioningError")
            acc_m = _rational_to_float(acc_val) if acc_val is not None else None

            geo = GeoLocation(
                latitude=lat,
                longitude=lon,
                accuracy_meters=acc_m,
                location_method="exif_gps",
                quality_status=classify_location_quality(acc_m),
            )
            return geo, captured_dt
    except Exception:
        return None, None


@dataclass
class TrackPoint:
    timestamp: datetime
    latitude: float
    longitude: float
    accuracy_meters: Optional[float] = None


class GpsTrack:
    """Time-ordered GPS track supporting CSV and GPX logs with linear interpolation."""

    def __init__(self, points: List[TrackPoint], source_format: str) -> None:
        self.points = sorted(points, key=lambda p: p.timestamp)
        self.source_format = source_format

    @classmethod
    def from_file(cls, track_path: Path) -> "GpsTrack":
        ext = track_path.suffix.lower()
        if ext == ".csv":
            return cls._load_csv(track_path)
        if ext == ".gpx":
            return cls._load_gpx(track_path)
        raise ValueError(f"Unsupported GPS track format '{ext}'. Use .csv or .gpx.")

    @classmethod
    def _load_csv(cls, path: Path) -> "GpsTrack":
        points: List[TrackPoint] = []
        with path.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                ts_raw = row.get("timestamp") or row.get("captured_at") or row.get("time")
                if not ts_raw:
                    continue
                lat = float(row["latitude"])
                lon = float(row["longitude"])
                validate_coordinates(lat, lon)
                acc_raw = (
                    row.get("accuracy_meters")
                    or row.get("gps_accuracy_m")
                    or row.get("accuracy")
                )
                acc = float(acc_raw) if acc_raw not in (None, "") else None
                points.append(
                    TrackPoint(
                        timestamp=parse_iso_utc(ts_raw),
                        latitude=lat,
                        longitude=lon,
                        accuracy_meters=acc,
                    )
                )
        return cls(points, source_format="csv_interpolated")

    @classmethod
    def _load_gpx(cls, path: Path) -> "GpsTrack":
        tree = ET.parse(path)
        root = tree.getroot()
        points: List[TrackPoint] = []
        for elem in root.iter():
            if elem.tag.endswith("trkpt"):
                lat = float(elem.attrib["lat"])
                lon = float(elem.attrib["lon"])
                validate_coordinates(lat, lon)
                ts_dt: Optional[datetime] = None
                hdop: Optional[float] = None
                for child in elem:
                    if child.tag.endswith("time") and child.text:
                        ts_dt = parse_iso_utc(child.text)
                    elif child.tag.endswith("hdop") and child.text:
                        hdop = float(child.text)
                if ts_dt is not None:
                    # Approximate horizontal accuracy from HDOP (~5m base UERE) if present
                    acc = round(hdop * 5.0, 2) if hdop is not None else None
                    points.append(
                        TrackPoint(
                            timestamp=ts_dt,
                            latitude=lat,
                            longitude=lon,
                            accuracy_meters=acc,
                        )
                    )
        return cls(points, source_format="gpx_interpolated")

    def interpolate(
        self, target_time: datetime, max_gap_seconds: float = 30.0
    ) -> Optional[GeoLocation]:
        """Interpolate WGS 84 position at target_time; returns None if outside max_gap."""
        if not self.points:
            return None

        if target_time <= self.points[0].timestamp:
            gap = (self.points[0].timestamp - target_time).total_seconds()
            if gap > max_gap_seconds:
                return None
            p = self.points[0]
            return GeoLocation(
                latitude=p.latitude,
                longitude=p.longitude,
                accuracy_meters=p.accuracy_meters,
                location_method=self.source_format,
                quality_status=classify_location_quality(p.accuracy_meters),
            )

        if target_time >= self.points[-1].timestamp:
            gap = (target_time - self.points[-1].timestamp).total_seconds()
            if gap > max_gap_seconds:
                return None
            p = self.points[-1]
            return GeoLocation(
                latitude=p.latitude,
                longitude=p.longitude,
                accuracy_meters=p.accuracy_meters,
                location_method=self.source_format,
                quality_status=classify_location_quality(p.accuracy_meters),
            )

        for p1, p2 in zip(self.points, self.points[1:]):
            if p1.timestamp <= target_time <= p2.timestamp:
                span = (p2.timestamp - p1.timestamp).total_seconds()
                if span > max_gap_seconds:
                    return None
                alpha = (
                    (target_time - p1.timestamp).total_seconds() / span
                    if span > 0
                    else 0.0
                )
                lat = p1.latitude + alpha * (p2.latitude - p1.latitude)
                lon = p1.longitude + alpha * (p2.longitude - p1.longitude)
                acc_candidates = [
                    a for a in (p1.accuracy_meters, p2.accuracy_meters) if a is not None
                ]
                acc = max(acc_candidates) if acc_candidates else None
                return GeoLocation(
                    latitude=lat,
                    longitude=lon,
                    accuracy_meters=acc,
                    location_method=self.source_format,
                    quality_status=classify_location_quality(acc),
                )
        return None


def resolve_capture_start_time(
    media_path: Path,
    override_iso: Optional[str] = None,
    exif_dt: Optional[datetime] = None,
) -> datetime:
    if override_iso:
        return parse_iso_utc(override_iso)
    if exif_dt is not None:
        return exif_dt
    return datetime.fromtimestamp(media_path.stat().st_mtime, tz=timezone.utc)


def compute_frame_utc(start_time: datetime, offset_sec: float) -> str:
    return format_iso_utc(start_time + timedelta(seconds=offset_sec))


def reports_to_geojson(reports: List[MediaReport]) -> Dict[str, Any]:
    """Convert one or more NAGAR-X MediaReports into an RFC 7946 GeoJSON FeatureCollection."""
    features: List[Dict[str, Any]] = []
    obs_counter = 0

    for report in reports:
        source_name = Path(report.source_path).name
        for frame in report.frames:
            if frame.location is None:
                continue
            for det in frame.detections:
                obs_counter += 1
                features.append(
                    {
                        "type": "Feature",
                        "geometry": {
                            "type": "Point",
                            "coordinates": [
                                round(frame.location.longitude, 7),
                                round(frame.location.latitude, 7),
                            ],
                        },
                        "properties": {
                            "observation_index": obs_counter,
                            "class_name": det.class_name,
                            "display_name": det.display_name,
                            "confidence": round(float(det.confidence), 4),
                            "confidence_pct": round(float(det.confidence) * 100.0, 1),
                            "bbox_xyxy": [round(float(v), 2) for v in det.bbox_xyxy],
                            "captured_at": frame.captured_at,
                            "frame_index": frame.frame_index,
                            "source_file": source_name,
                            "media_type": report.media_type,
                            "crs": frame.location.crs,
                            "accuracy_meters": frame.location.accuracy_meters,
                            "location_method": frame.location.location_method,
                            "location_quality": frame.location.quality_status,
                            "model_name": report.model_name,
                            "model_version": report.model_version,
                            "weights_loaded": report.weights_loaded,
                        },
                    }
                )

    return {
        "type": "FeatureCollection",
        "metadata": {
            "generator": "NAGAR-X AI Prototype v0.1",
            "crs": "EPSG:4326",
            "feature_count": len(features),
        },
        "features": features,
    }
