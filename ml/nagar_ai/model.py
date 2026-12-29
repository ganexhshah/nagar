"""PyTorch road-damage detection model wrapper (BSD-3-Clause TorchVision)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import List, Optional

import numpy as np
import torch
from torchvision.models.detection import (
    FasterRCNN_MobileNet_V3_Large_FPN_Weights,
    FasterRCNN_ResNet50_FPN_V2_Weights,
    fasterrcnn_mobilenet_v3_large_fpn,
    fasterrcnn_resnet50_fpn_v2,
)
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor

from .config import CLASS_DISPLAY_NAMES, CLASS_ID_TO_NAME
from .schema import Detection


def build_detection_model(
    arch: str = "mobilenet_v3_fpn",
    num_classes: int = len(CLASS_ID_TO_NAME),
    pretrained_backbone: bool = True,
) -> torch.nn.Module:
    """Build a TorchVision Faster R-CNN detector adapted to NAGAR-X classes."""
    if arch == "mobilenet_v3_fpn":
        weights = (
            FasterRCNN_MobileNet_V3_Large_FPN_Weights.DEFAULT
            if pretrained_backbone
            else None
        )
        model = fasterrcnn_mobilenet_v3_large_fpn(weights=weights)
    elif arch == "resnet50_fpn_v2":
        weights = (
            FasterRCNN_ResNet50_FPN_V2_Weights.DEFAULT
            if pretrained_backbone
            else None
        )
        model = fasterrcnn_resnet50_fpn_v2(weights=weights)
    else:
        raise ValueError(
            f"Unsupported architecture '{arch}'. Choose 'mobilenet_v3_fpn' or 'resnet50_fpn_v2'."
        )

    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, num_classes)
    return model


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


class RoadDamageDetector:
    """Inference wrapper for NAGAR-X PyTorch road-damage detection."""

    def __init__(
        self,
        arch: str = "mobilenet_v3_fpn",
        weights_path: Optional[str] = None,
        device: Optional[str] = None,
        confidence_threshold: float = 0.5,
        pretrained_backbone: bool = False,
    ) -> None:
        self.arch = arch
        self.confidence_threshold = confidence_threshold
        self.device = torch.device(
            device if device else ("cuda" if torch.cuda.is_available() else "cpu")
        )
        self.weights_loaded = False
        self.model_name = f"fasterrcnn_{arch}"
        self.model_version = "untrained-head-v0.1"

        self.model = build_detection_model(
            arch=arch,
            num_classes=len(CLASS_ID_TO_NAME),
            pretrained_backbone=pretrained_backbone and weights_path is None,
        )

        if weights_path:
            ckpt_path = Path(weights_path)
            if not ckpt_path.exists():
                raise FileNotFoundError(f"Checkpoint not found: {ckpt_path}")
            checkpoint = torch.load(ckpt_path, map_location=self.device, weights_only=True)
            state_dict = (
                checkpoint["model_state_dict"]
                if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint
                else checkpoint
            )
            self.model.load_state_dict(state_dict)
            self.weights_loaded = True
            digest = compute_file_sha256(ckpt_path)
            self.model_version = f"{ckpt_path.stem}-{digest}"

        self.model.to(self.device)
        self.model.eval()

    @torch.inference_mode()
    def predict_rgb(
        self, rgb_image: np.ndarray, frame_index: Optional[int] = None
    ) -> List[Detection]:
        """Run inference on a single HWC uint8 RGB numpy image."""
        if rgb_image.ndim != 3 or rgb_image.shape[2] != 3:
            raise ValueError(f"Expected HWC RGB image, got shape {rgb_image.shape}")

        tensor = (
            torch.from_numpy(rgb_image)
            .permute(2, 0, 1)
            .float()
            .div(255.0)
            .to(self.device)
        )
        outputs = self.model([tensor])[0]

        boxes = outputs["boxes"].detach().cpu().numpy()
        labels = outputs["labels"].detach().cpu().numpy()
        scores = outputs["scores"].detach().cpu().numpy()

        detections: List[Detection] = []
        for box, label_id, score in zip(boxes, labels, scores):
            if float(score) < self.confidence_threshold:
                continue
            class_name = CLASS_ID_TO_NAME.get(int(label_id), f"class_{int(label_id)}")
            if class_name == "background":
                continue
            detections.append(
                Detection(
                    class_name=class_name,
                    display_name=CLASS_DISPLAY_NAMES.get(class_name, class_name),
                    confidence=float(score),
                    bbox_xyxy=(
                        float(box[0]),
                        float(box[1]),
                        float(box[2]),
                        float(box[3]),
                    ),
                    frame_index=frame_index,
                )
            )

        detections.sort(key=lambda d: d.confidence, reverse=True)
        return detections
