"""OpenCV image & video processing pipeline with GPS & timestamp association."""

from __future__ import annotations

import time
from datetime import timedelta
from pathlib import Path
from typing import Optional, Tuple

import cv2
import numpy as np

from .config import SUPPORTED_IMAGE_EXTS, SUPPORTED_VIDEO_EXTS
from .geo import (
    GpsTrack,
    compute_frame_utc,
    extract_exif_geo_and_time,
    format_iso_utc,
    resolve_capture_start_time,
)
from .model import RoadDamageDetector
from .schema import FrameResult, GeoLocation, MediaReport
from .visualizer import draw_detections


def detect_media_type(path: Path) -> str:
    ext = path.suffix.lower()
    if ext in SUPPORTED_IMAGE_EXTS:
        return "image"
    if ext in SUPPORTED_VIDEO_EXTS:
        return "video"
    raise ValueError(
        f"Unsupported media extension '{ext}'. "
        f"Supported images: {sorted(SUPPORTED_IMAGE_EXTS)}; "
        f"videos: {sorted(SUPPORTED_VIDEO_EXTS)}"
    )


def resize_if_needed(bgr_image: np.ndarray, max_dim: Optional[int]) -> np.ndarray:
    """Proportionally resize an image if its longest side exceeds max_dim."""
    if not max_dim:
        return bgr_image
    h, w = bgr_image.shape[:2]
    longest = max(h, w)
    if longest <= max_dim:
        return bgr_image
    scale = max_dim / float(longest)
    new_w, new_h = int(round(w * scale)), int(round(h * scale))
    return cv2.resize(bgr_image, (new_w, new_h), interpolation=cv2.INTER_AREA)


def process_image(
    image_path: Path,
    detector: RoadDamageDetector,
    max_dim: Optional[int] = 1024,
    output_vis_path: Optional[Path] = None,
    manual_location: Optional[GeoLocation] = None,
    captured_at_iso: Optional[str] = None,
    gps_track: Optional[GpsTrack] = None,
) -> Tuple[MediaReport, Optional[Path]]:
    """Run road-damage detection on a single image and associate GPS + timestamp."""
    bgr = cv2.imread(str(image_path))
    if bgr is None:
        raise FileNotFoundError(f"Could not read image: {image_path}")

    exif_geo, exif_dt = extract_exif_geo_and_time(image_path)
    capture_dt = resolve_capture_start_time(
        image_path, override_iso=captured_at_iso, exif_dt=exif_dt
    )
    captured_at_str = format_iso_utc(capture_dt)

    # Priority: explicit manual CLI override -> EXIF GPS -> GPS track interpolation -> None
    location: Optional[GeoLocation] = manual_location or exif_geo
    if location is None and gps_track is not None:
        location = gps_track.interpolate(capture_dt)

    bgr = resize_if_needed(bgr, max_dim)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h, w = rgb.shape[:2]

    t0 = time.perf_counter()
    detections = detector.predict_rgb(rgb, frame_index=0)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0

    saved_vis: Optional[Path] = None
    if output_vis_path is not None:
        output_vis_path.parent.mkdir(parents=True, exist_ok=True)
        annotated = draw_detections(bgr, detections)
        cv2.imwrite(str(output_vis_path), annotated)
        saved_vis = output_vis_path

    report = MediaReport(
        source_path=str(image_path),
        media_type="image",
        captured_at=captured_at_str,
        model_name=detector.model_name,
        model_version=detector.model_version,
        weights_loaded=detector.weights_loaded,
        device=str(detector.device),
        confidence_threshold=detector.confidence_threshold,
        inference_time_ms=elapsed_ms,
        frames_processed=1,
        frames=[
            FrameResult(
                frame_index=0,
                timestamp_sec=0.0,
                captured_at=captured_at_str,
                location=location,
                width=w,
                height=h,
                detections=detections,
            )
        ],
    )
    return report, saved_vis


def process_video(
    video_path: Path,
    detector: RoadDamageDetector,
    sample_fps: float = 2.0,
    max_frames: Optional[int] = None,
    max_dim: Optional[int] = 1024,
    output_vis_path: Optional[Path] = None,
    manual_location: Optional[GeoLocation] = None,
    captured_at_iso: Optional[str] = None,
    gps_track: Optional[GpsTrack] = None,
) -> Tuple[MediaReport, Optional[Path]]:
    """Run frame-sampled road-damage detection on a video with per-frame GPS interpolation."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise FileNotFoundError(f"Could not open video: {video_path}")

    start_dt = resolve_capture_start_time(video_path, override_iso=captured_at_iso)
    start_iso = format_iso_utc(start_dt)

    native_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    step = max(1, int(round(native_fps / max(sample_fps, 0.1))))

    writer: Optional[cv2.VideoWriter] = None
    saved_vis: Optional[Path] = None
    frame_results = []
    frame_idx = 0
    processed_count = 0
    total_infer_ms = 0.0

    try:
        while True:
            ok, bgr = cap.read()
            if not ok:
                break

            if frame_idx % step == 0:
                offset_sec = frame_idx / native_fps
                frame_dt = start_dt + timedelta(seconds=offset_sec)
                frame_iso = compute_frame_utc(start_dt, offset_sec)

                # For video: prefer GPS track interpolation per frame, else manual fallback
                frame_loc: Optional[GeoLocation] = None
                if gps_track is not None:
                    frame_loc = gps_track.interpolate(frame_dt)
                if frame_loc is None:
                    frame_loc = manual_location

                bgr_proc = resize_if_needed(bgr, max_dim)
                rgb = cv2.cvtColor(bgr_proc, cv2.COLOR_BGR2RGB)
                h, w = rgb.shape[:2]

                t0 = time.perf_counter()
                detections = detector.predict_rgb(rgb, frame_index=frame_idx)
                total_infer_ms += (time.perf_counter() - t0) * 1000.0

                frame_results.append(
                    FrameResult(
                        frame_index=frame_idx,
                        timestamp_sec=offset_sec,
                        captured_at=frame_iso,
                        location=frame_loc,
                        width=w,
                        height=h,
                        detections=detections,
                    )
                )
                processed_count += 1

                if output_vis_path is not None:
                    if writer is None:
                        output_vis_path.parent.mkdir(parents=True, exist_ok=True)
                        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                        writer = cv2.VideoWriter(
                            str(output_vis_path),
                            fourcc,
                            min(sample_fps, native_fps),
                            (w, h),
                        )
                        saved_vis = output_vis_path
                    annotated = draw_detections(bgr_proc, detections)
                    writer.write(annotated)

                if max_frames and processed_count >= max_frames:
                    break

            frame_idx += 1
    finally:
        cap.release()
        if writer is not None:
            writer.release()

    report = MediaReport(
        source_path=str(video_path),
        media_type="video",
        captured_at=start_iso,
        model_name=detector.model_name,
        model_version=detector.model_version,
        weights_loaded=detector.weights_loaded,
        device=str(detector.device),
        confidence_threshold=detector.confidence_threshold,
        inference_time_ms=total_infer_ms,
        frames_processed=processed_count,
        frames=frame_results,
    )
    return report, saved_vis
