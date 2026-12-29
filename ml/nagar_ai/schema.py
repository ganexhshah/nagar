"""Typed prediction, geolocation, and report schemas aligned with DATABASE_DESIGN.md."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class GeoLocation:
    latitude: float
    longitude: float
    accuracy_meters: Optional[float] = None
    crs: str = "EPSG:4326"
    location_method: str = "unknown"  # exif_gps | cli_manual | csv_interpolated | gpx_interpolated
    quality_status: str = "unknown"   # high | medium | low | unknown

    def to_dict(self) -> Dict[str, Any]:
        return {
            "latitude": round(float(self.latitude), 7),
            "longitude": round(float(self.longitude), 7),
            "accuracy_meters": (
                round(float(self.accuracy_meters), 2)
                if self.accuracy_meters is not None
                else None
            ),
            "crs": self.crs,
            "location_method": self.location_method,
            "quality_status": self.quality_status,
        }


@dataclass
class Detection:
    class_name: str
    display_name: str
    confidence: float
    bbox_xyxy: Tuple[float, float, float, float]
    frame_index: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "class_name": self.class_name,
            "display_name": self.display_name,
            "confidence": round(float(self.confidence), 4),
            "bbox_xyxy": [round(float(v), 2) for v in self.bbox_xyxy],
            "frame_index": self.frame_index,
        }


@dataclass
class FrameResult:
    frame_index: int
    timestamp_sec: float
    width: int
    height: int
    captured_at: Optional[str] = None
    location: Optional[GeoLocation] = None
    detections: List[Detection] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "frame_index": self.frame_index,
            "timestamp_sec": round(float(self.timestamp_sec), 3),
            "captured_at": self.captured_at,
            "location": self.location.to_dict() if self.location is not None else None,
            "width": self.width,
            "height": self.height,
            "detections": [d.to_dict() for d in self.detections],
        }


@dataclass
class MediaReport:
    source_path: str
    media_type: str  # "image" | "video"
    model_name: str
    model_version: str
    weights_loaded: bool
    device: str
    confidence_threshold: float
    inference_time_ms: float
    frames_processed: int
    captured_at: Optional[str] = None
    frames: List[FrameResult] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_path": self.source_path,
            "media_type": self.media_type,
            "captured_at": self.captured_at,
            "model_name": self.model_name,
            "model_version": self.model_version,
            "weights_loaded": self.weights_loaded,
            "device": self.device,
            "confidence_threshold": self.confidence_threshold,
            "inference_time_ms": round(float(self.inference_time_ms), 2),
            "frames_processed": self.frames_processed,
            "frames": [f.to_dict() for f in self.frames],
        }
