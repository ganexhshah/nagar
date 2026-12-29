"""Canonical configuration, class mappings, and reproducibility helpers."""

from __future__ import annotations

import os
import random
from typing import Dict, Tuple

import cv2
import numpy as np
import torch

# Index 0 is reserved for background in TorchVision detection models.
CLASS_ID_TO_NAME: Dict[int, str] = {
    0: "background",
    1: "pothole",
    2: "longitudinal_crack",
    3: "transverse_crack",
    4: "alligator_cracking",
}

CLASS_NAME_TO_ID: Dict[str, int] = {
    name: idx for idx, name in CLASS_ID_TO_NAME.items() if idx > 0
}

# Human-readable labels for CLI display and visualization overlays.
CLASS_DISPLAY_NAMES: Dict[str, str] = {
    "pothole": "Pothole",
    "longitudinal_crack": "Road Crack (Longitudinal)",
    "transverse_crack": "Road Crack (Transverse)",
    "alligator_cracking": "Road Crack (Alligator)",
}

# RDD2022 official class codes -> NAGAR-X canonical class names.
RDD2022_TO_NAGAR: Dict[str, str] = {
    "D00": "longitudinal_crack",
    "D10": "transverse_crack",
    "D20": "alligator_cracking",
    "D40": "pothole",
}

# BGR colors for OpenCV visualization overlays.
CLASS_COLORS_BGR: Dict[str, Tuple[int, int, int]] = {
    "pothole": (45, 55, 235),            # Red
    "longitudinal_crack": (0, 165, 255), # Orange
    "transverse_crack": (0, 215, 255),   # Yellow-gold
    "alligator_cracking": (200, 60, 200),# Purple
}

SUPPORTED_IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
SUPPORTED_VIDEO_EXTS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}


def seed_everything(seed: int = 42) -> None:
    """Fix seeds across Python, NumPy, PyTorch, and OpenCV for reproducibility."""
    random.seed(seed)
    os.environ["PYTHONHASHSEED"] = str(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed(seed)
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False
    cv2.setNumThreads(0)
