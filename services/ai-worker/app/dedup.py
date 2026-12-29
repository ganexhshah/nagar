"""Explainable multi-signal duplicate candidate scoring (no automatic merging)."""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6_371_000.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2.0) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2.0) ** 2
    return 2.0 * r * math.asin(math.sqrt(min(1.0, a)))


def _parse_ts(ts: Optional[str]) -> Optional[datetime]:
    if not ts:
        return None
    s = ts.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)


def rank_duplicate_candidates(
    observation: Dict[str, Any],
    existing_incidents: List[Dict[str, Any]],
    max_search_radius_m: float = 50.0,
) -> List[Dict[str, Any]]:
    """Return ranked duplicate candidates with explainable spatial, class, and temporal factors."""
    obs_lat = float(observation["latitude"])
    obs_lon = float(observation["longitude"])
    obs_acc = float(observation.get("accuracy_meters") or 10.0)
    obs_cls = str(observation["class_name"])
    obs_ts = _parse_ts(observation.get("captured_at"))

    ranked: List[Dict[str, Any]] = []
    for inc in existing_incidents:
        inc_lat = float(inc["latitude"])
        inc_lon = float(inc["longitude"])
        inc_acc = float(inc.get("accuracy_meters") or 10.0)
        dist_m = haversine_meters(obs_lat, obs_lon, inc_lat, inc_lon)

        effective_radius = max(max_search_radius_m, obs_acc + inc_acc)
        if dist_m > effective_radius:
            continue

        # Uncertainty-aware spatial score: 1.0 when within combined GPS error, decaying smoothly
        combined_acc = max(5.0, obs_acc + inc_acc)
        spatial_score = max(0.0, 1.0 - max(0.0, dist_m - combined_acc * 0.5) / effective_radius)

        same_class = str(inc["class_name"]) == obs_cls
        class_score = 1.0 if same_class else 0.25

        time_hours: Optional[float] = None
        time_score = 0.5
        inc_ts = _parse_ts(inc.get("created_at"))
        if obs_ts and inc_ts:
            time_hours = abs((obs_ts - inc_ts).total_seconds()) / 3600.0
            time_score = max(0.1, 1.0 - min(time_hours, 720.0) / 720.0)

        # Weighted ranking score (explicitly a ranking heuristic, not a calibrated probability)
        score = round(0.55 * spatial_score + 0.30 * class_score + 0.15 * time_score, 4)
        ranked.append(
            {
                "candidate_incident_id": inc["id"],
                "score": score,
                "requires_human_review": True,
                "factors": {
                    "distance_meters": round(dist_m, 2),
                    "combined_gps_uncertainty_m": round(combined_acc, 2),
                    "spatial_score": round(spatial_score, 3),
                    "same_class": same_class,
                    "time_delta_hours": round(time_hours, 2) if time_hours is not None else None,
                },
            }
        )

    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked
