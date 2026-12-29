"""OpenCV bounding-box and label visualization utilities."""

from __future__ import annotations

from typing import Sequence

import cv2
import numpy as np

from .config import CLASS_COLORS_BGR
from .schema import Detection


def draw_detections(
    bgr_image: np.ndarray, detections: Sequence[Detection]
) -> np.ndarray:
    """Return a copy of bgr_image with bounding boxes and confidence labels."""
    canvas = bgr_image.copy()
    h, w = canvas.shape[:2]
    thickness = max(2, int(round(min(h, w) / 350)))
    font_scale = max(0.5, min(h, w) / 1100.0)

    for idx, det in enumerate(detections, start=1):
        x1, y1, x2, y2 = [int(round(v)) for v in det.bbox_xyxy]
        x1, y1 = max(0, x1), max(0, y1)
        x2, y2 = min(w - 1, x2), min(h - 1, y2)

        color = CLASS_COLORS_BGR.get(det.class_name, (0, 200, 0))
        cv2.rectangle(canvas, (x1, y1), (x2, y2), color, thickness)

        label = f"{idx}. {det.display_name} ({det.confidence * 100:.0f}%)"
        (tw, th), baseline = cv2.getTextSize(
            label, cv2.FONT_HERSHEY_SIMPLEX, font_scale, max(1, thickness - 1)
        )
        label_y = max(y1, th + baseline + 6)
        cv2.rectangle(
            canvas,
            (x1, label_y - th - baseline - 6),
            (min(w - 1, x1 + tw + 8), label_y),
            color,
            -1,
        )
        cv2.putText(
            canvas,
            label,
            (x1 + 4, label_y - baseline - 3),
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            (255, 255, 255),
            max(1, thickness - 1),
            cv2.LINE_AA,
        )

    return canvas
