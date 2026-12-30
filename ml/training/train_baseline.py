"""Reproducible baseline training script for NAGAR-X road-damage detection.

Expects a standard YOLO-format dataset directory:
  dataset/
    images/
      train/  (or flat images/ with split manifests)
    labels/
      train/  (*.txt lines: "<class_idx> <cx> <cy> <w> <h>" normalized [0, 1])

Class index mapping (0-based in YOLO txt -> 1-based in TorchVision):
  0 -> pothole (1)
  1 -> longitudinal_crack (2)
  2 -> transverse_crack (3)
  3 -> alligator_cracking (4)
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import cv2
import torch
from torch.utils.data import DataLoader, Dataset

# Allow running as `python ml/training/train_baseline.py`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from nagar_ai.config import CLASS_ID_TO_NAME, SUPPORTED_IMAGE_EXTS, seed_everything
from nagar_ai.model import build_detection_model


class YoloRoadDamageDataset(Dataset):
    """Loads images and YOLO-format bounding boxes for TorchVision detection."""

    def __init__(self, images_dir: Path, labels_dir: Path) -> None:
        self.image_paths = sorted(
            p for p in images_dir.iterdir() if p.suffix.lower() in SUPPORTED_IMAGE_EXTS
        )
        self.labels_dir = labels_dir

    def __len__(self) -> int:
        return len(self.image_paths)

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, Dict[str, torch.Tensor]]:
        img_path = self.image_paths[idx]
        bgr = cv2.imread(str(img_path))
        if bgr is None:
            raise FileNotFoundError(f"Unable to load image: {img_path}")
        rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]

        boxes: List[List[float]] = []
        labels: List[int] = []

        label_path = self.labels_dir / f"{img_path.stem}.txt"
        if label_path.exists():
            for line in label_path.read_text(encoding="utf-8").splitlines():
                parts = line.strip().split()
                if len(parts) != 5:
                    continue
                cls_0 = int(parts[0])
                cx, cy, bw, bh = [float(x) for x in parts[1:]]
                x1 = max(0.0, (cx - bw / 2.0) * w)
                y1 = max(0.0, (cy - bh / 2.0) * h)
                x2 = min(float(w), (cx + bw / 2.0) * w)
                y2 = min(float(h), (cy + bh / 2.0) * h)
                if x2 > x1 + 1.0 and y2 > y1 + 1.0:
                    boxes.append([x1, y1, x2, y2])
                    labels.append(cls_0 + 1)  # 0 is reserved for background

        if boxes:
            boxes_t = torch.tensor(boxes, dtype=torch.float32)
            labels_t = torch.tensor(labels, dtype=torch.int64)
        else:
            boxes_t = torch.zeros((0, 4), dtype=torch.float32)
            labels_t = torch.zeros((0,), dtype=torch.int64)

        image_t = torch.from_numpy(rgb).permute(2, 0, 1).float().div(255.0)
        target = {
            "boxes": boxes_t,
            "labels": labels_t,
            "image_id": torch.tensor([idx]),
        }
        return image_t, target


def collate_fn(batch):
    return tuple(zip(*batch))


def main() -> int:
    parser = argparse.ArgumentParser(description="Train NAGAR-X baseline detector")
    parser.add_argument("--images-dir", type=str, required=True)
    parser.add_argument("--labels-dir", type=str, required=True)
    parser.add_argument(
        "--arch",
        type=str,
        default="mobilenet_v3_fpn",
        choices=["mobilenet_v3_fpn", "resnet50_fpn_v2"],
    )
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--no-pretrained", action="store_true")
    parser.add_argument("--out-weights", type=str, default="ml/weights/baseline.pt")
    args = parser.parse_args()

    seed_everything(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    use_amp = device.type == "cuda"

    dataset = YoloRoadDamageDataset(Path(args.images_dir), Path(args.labels_dir))
    if len(dataset) == 0:
        raise ValueError(f"No images found in {args.images_dir}")

    loader = DataLoader(
        dataset,
        batch_size=args.batch_size,
        shuffle=True,
        collate_fn=collate_fn,
    )

    model = build_detection_model(
        arch=args.arch,
        num_classes=len(CLASS_ID_TO_NAME),
        pretrained_backbone=not args.no_pretrained,
    ).to(device)

    optimizer = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad],
        lr=args.lr,
        weight_decay=1e-4,
    )
    total_steps = max(1, len(loader) * args.epochs)
    warmup_steps = max(1, min(len(loader), int(0.1 * total_steps)))

    def lr_lambda(step: int) -> float:
        if step < warmup_steps:
            return float(step + 1) / float(warmup_steps)
        progress = (step - warmup_steps) / max(1, total_steps - warmup_steps)
        import math
        return max(0.05, 0.5 * (1.0 + math.cos(math.pi * progress)))

    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_lambda)
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    history = []
    for epoch in range(1, args.epochs + 1):
        model.train()
        running_loss = 0.0
        steps = 0
        for images, targets in loader:
            images = [img.to(device) for img in images]
            targets = [{k: v.to(device) for k, v in t.items()} for t in targets]

            optimizer.zero_grad()
            with torch.amp.autocast("cuda", enabled=use_amp):
                loss_dict = model(images, targets)
                losses = sum(loss for loss in loss_dict.values())

            scaler.scale(losses).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()

            running_loss += float(losses.item())
            steps += 1

        avg_loss = running_loss / max(steps, 1)
        curr_lr = optimizer.param_groups[0]["lr"]
        history.append({"epoch": epoch, "train_loss": round(avg_loss, 4), "lr": round(curr_lr, 6)})
        print(f"Epoch {epoch}/{args.epochs} — train_loss: {avg_loss:.4f} (lr={curr_lr:.6f})")

    out_path = Path(args.out_weights)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "arch": args.arch,
            "class_map": CLASS_ID_TO_NAME,
            "seed": args.seed,
            "epochs": args.epochs,
            "history": history,
            "model_state_dict": model.state_dict(),
        },
        out_path,
    )
    print(f"Saved checkpoint: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
