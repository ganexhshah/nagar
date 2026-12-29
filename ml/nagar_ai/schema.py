"""Typed prediction and report schemas aligned with DATABASE_DESIGN.md."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Tuple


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
    detections: List[Detection] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "frame_index": self.frame_index,
            "timestamp_sec": round(float(self.timestamp_sec), 3),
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
    frames: List[FrameResult] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_path": self.source_path,
            "media_type": self.media_type,
            "model_name": self.model_name,
            "model_version": self.model_version,
            "weights_loaded": self.weights_loaded,
            "device": self.device,
            "confidence_threshold": self.confidence_threshold,
            "inference_time_ms": round(float(self.inference_time_ms), 2),
            "frames_processed": self.frames_processed,
            "frames": [f.to_dict() for f in self.frames],
        }
