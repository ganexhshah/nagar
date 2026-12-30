"""NAGAR-X Python AI Intelligence Worker (FastAPI + PyTorch)."""

from __future__ import annotations

import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Ensure ml/nagar_ai is importable when running locally or inside Docker
REPO_ROOT = Path(__file__).resolve().parents[3]
ML_DIR = REPO_ROOT / "ml"
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

from nagar_ai.geo import classify_location_quality, reports_to_geojson, validate_coordinates
from nagar_ai.model import RoadDamageDetector
from nagar_ai.pipeline import process_image
from nagar_ai.schema import GeoLocation

from .dedup import rank_duplicate_candidates

app = FastAPI(title="NAGAR-X AI Intelligence Worker", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

_detector: Optional[RoadDamageDetector] = None


def get_detector() -> RoadDamageDetector:
    global _detector
    if _detector is None:
        _detector = RoadDamageDetector(
            arch=os.getenv("NAGAR_MODEL_ARCH", "mobilenet_v3_fpn"),
            weights_path=os.getenv("NAGAR_WEIGHTS_PATH") or None,
            confidence_threshold=float(os.getenv("NAGAR_CONF_THRESHOLD", "0.5")),
        )
    return _detector


@app.get("/health/live")
def health_live() -> Dict[str, Any]:
    return {
        "status": "UP",
        "service": "nagarx-ai-worker",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health/ready")
def health_ready() -> Dict[str, Any]:
    det = get_detector()
    return {
        "status": "READY",
        "model_name": det.model_name,
        "model_version": det.model_version,
        "weights_loaded": det.weights_loaded,
        "device": str(det.device),
    }


@app.post("/infer/image")
async def infer_image(
    file: UploadFile = File(...),
    latitude: Optional[float] = Form(default=None),
    longitude: Optional[float] = Form(default=None),
    accuracy_meters: Optional[float] = Form(default=None),
    captured_at: Optional[str] = Form(default=None),
) -> Dict[str, Any]:
    if (latitude is None) != (longitude is None):
        raise HTTPException(status_code=400, detail="latitude and longitude must be provided together.")

    manual_loc: Optional[GeoLocation] = None
    if latitude is not None and longitude is not None:
        try:
            validate_coordinates(latitude, longitude)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        manual_loc = GeoLocation(
            latitude=latitude,
            longitude=longitude,
            accuracy_meters=accuracy_meters,
            location_method="api_upload",
            quality_status=classify_location_quality(accuracy_meters),
        )

    suffix = Path(file.filename or "upload.jpg").suffix or ".jpg"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        tmp_path = Path(tmp.name)

    try:
        report, _ = process_image(
            tmp_path,
            get_detector(),
            manual_location=manual_loc,
            captured_at_iso=captured_at,
        )
        return {
            "report": report.to_dict(),
            "geojson": reports_to_geojson([report]),
        }
    finally:
        tmp_path.unlink(missing_ok=True)


class DuplicateScoreRequest(BaseModel):
    observation: Dict[str, Any]
    existing_incidents: List[Dict[str, Any]]
    max_search_radius_m: float = 50.0


@app.post("/duplicates/score")
def score_duplicates(req: DuplicateScoreRequest) -> Dict[str, Any]:
    candidates = rank_duplicate_candidates(
        req.observation,
        req.existing_incidents,
        max_search_radius_m=req.max_search_radius_m,
    )
    return {"candidates": candidates, "count": len(candidates)}
