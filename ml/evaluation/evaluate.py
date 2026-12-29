"""NAGAR-X Detection Evaluation Script.

Computes per-class Precision, Recall, F1, AP@IoU, macro averages, and
False Positives per negative image (aligned with AI_RESEARCH.md).

Input JSON schema (both --ground-truth and --predictions):
{
  "road_001.jpg": [
    {"class_name": "pothole", "bbox_xyxy": [x1, y1, x2, y2], "confidence": 0.91}
  ],
  "shadow_only_002.jpg": []
}
(ground truth boxes do not require "confidence").
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple


def compute_iou(box_a: Sequence[float], box_b: Sequence[float]) -> float:
    ax1, ay1, ax2, ay2 = box_a
    bx1, by1, bx2, by2 = box_b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    inter_w = max(0.0, ix2 - ix1)
    inter_h = max(0.0, iy2 - iy1)
    inter = inter_w * inter_h
    if inter <= 0.0:
        return 0.0
    area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
    area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
    union = area_a + area_b - inter
    return inter / union if union > 0.0 else 0.0


def compute_ap(recalls: List[float], precisions: List[float]) -> float:
    """Compute area under the precision-recall curve (all-point interpolation)."""
    mrec = [0.0] + recalls + [1.0]
    mpre = [0.0] + precisions + [0.0]
    for i in range(len(mpre) - 2, -1, -1):
        mpre[i] = max(mpre[i], mpre[i + 1])
    ap = 0.0
    for i in range(1, len(mrec)):
        if mrec[i] != mrec[i - 1]:
            ap += (mrec[i] - mrec[i - 1]) * mpre[i]
    return ap


def evaluate_predictions(
    ground_truth: Dict[str, List[Dict[str, Any]]],
    predictions: Dict[str, List[Dict[str, Any]]],
    iou_threshold: float = 0.5,
    conf_threshold: float = 0.0,
) -> Dict[str, Any]:
    all_images = sorted(set(ground_truth.keys()) | set(predictions.keys()))
    classes = sorted(
        {
            item["class_name"]
            for items in list(ground_truth.values()) + list(predictions.values())
            for item in items
        }
    )

    per_class: Dict[str, Dict[str, Any]] = {}
    for cls in classes:
        gt_by_img: Dict[str, List[Tuple[List[float], bool]]] = defaultdict(list)
        total_gt = 0
        for img in all_images:
            for g in ground_truth.get(img, []):
                if g["class_name"] == cls:
                    gt_by_img[img].append((g["bbox_xyxy"], False))
                    total_gt += 1

        cls_preds: List[Tuple[str, float, List[float]]] = []
        for img in all_images:
            for p in predictions.get(img, []):
                if p["class_name"] == cls and float(p.get("confidence", 1.0)) >= conf_threshold:
                    cls_preds.append(
                        (img, float(p.get("confidence", 1.0)), p["bbox_xyxy"])
                    )
        cls_preds.sort(key=lambda x: x[1], reverse=True)

        tp_flags: List[int] = []
        fp_flags: List[int] = []

        for img, _conf, pbox in cls_preds:
            candidates = gt_by_img.get(img, [])
            best_iou = 0.0
            best_idx = -1
            for idx, (gbox, matched) in enumerate(candidates):
                if matched:
                    continue
                iou = compute_iou(pbox, gbox)
                if iou > best_iou:
                    best_iou = iou
                    best_idx = idx
            if best_iou >= iou_threshold and best_idx >= 0:
                gbox, _ = candidates[best_idx]
                candidates[best_idx] = (gbox, True)
                tp_flags.append(1)
                fp_flags.append(0)
            else:
                tp_flags.append(0)
                fp_flags.append(1)

        cum_tp = 0
        cum_fp = 0
        recalls: List[float] = []
        precisions: List[float] = []
        for t, f in zip(tp_flags, fp_flags):
            cum_tp += t
            cum_fp += f
            precisions.append(cum_tp / (cum_tp + cum_fp))
            recalls.append(cum_tp / total_gt if total_gt > 0 else 0.0)

        tp = sum(tp_flags)
        fp = sum(fp_flags)
        fn = total_gt - tp
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / total_gt if total_gt > 0 else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if (precision + recall) > 0
            else 0.0
        )
        ap = compute_ap(recalls, precisions) if total_gt > 0 else 0.0

        per_class[cls] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "support": total_gt,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            f"ap@{iou_threshold:.2f}": round(ap, 4),
        }

    # Hard-negative analysis: false positives on images with zero ground-truth objects
    neg_images = [img for img in all_images if len(ground_truth.get(img, [])) == 0]
    fp_on_neg = sum(
        1
        for img in neg_images
        for p in predictions.get(img, [])
        if float(p.get("confidence", 1.0)) >= conf_threshold
    )
    fp_per_neg_image = fp_on_neg / len(neg_images) if neg_images else 0.0

    macro_p = (
        sum(m["precision"] for m in per_class.values()) / len(per_class)
        if per_class
        else 0.0
    )
    macro_r = (
        sum(m["recall"] for m in per_class.values()) / len(per_class)
        if per_class
        else 0.0
    )
    macro_f1 = (
        sum(m["f1"] for m in per_class.values()) / len(per_class)
        if per_class
        else 0.0
    )
    map_val = (
        sum(m[f"ap@{iou_threshold:.2f}"] for m in per_class.values()) / len(per_class)
        if per_class
        else 0.0
    )

    return {
        "iou_threshold": iou_threshold,
        "confidence_threshold": conf_threshold,
        "total_images": len(all_images),
        "negative_images": len(neg_images),
        "false_positives_on_negative_images": fp_on_neg,
        "fp_per_negative_image": round(fp_per_neg_image, 4),
        "macro": {
            "precision": round(macro_p, 4),
            "recall": round(macro_r, 4),
            "f1": round(macro_f1, 4),
            f"mAP@{iou_threshold:.2f}": round(map_val, 4),
        },
        "per_class": per_class,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate NAGAR-X road-damage predictions")
    parser.add_argument("--ground-truth", type=str, required=True)
    parser.add_argument("--predictions", type=str, required=True)
    parser.add_argument("--iou", type=float, default=0.5)
    parser.add_argument("--conf", type=float, default=0.5)
    parser.add_argument("--out-json", type=str, default=None)
    args = parser.parse_args()

    gt = json.loads(Path(args.ground_truth).read_text(encoding="utf-8"))
    preds = json.loads(Path(args.predictions).read_text(encoding="utf-8"))
    report = evaluate_predictions(gt, preds, iou_threshold=args.iou, conf_threshold=args.conf)

    print("NAGAR-X EVALUATION REPORT")
    print(f"Images: {report['total_images']} (Negative/Hard-Negative: {report['negative_images']})")
    print(
        f"Macro — Precision: {report['macro']['precision']:.4f} | "
        f"Recall: {report['macro']['recall']:.4f} | "
        f"F1: {report['macro']['f1']:.4f} | "
        f"mAP@{args.iou:.2f}: {report['macro'][f'mAP@{args.iou:.2f}']:.4f}"
    )
    print(
        f"Hard-Negative FP: {report['false_positives_on_negative_images']} "
        f"({report['fp_per_negative_image']:.4f} FP/negative image)"
    )
    print("\nPer-class metrics:")
    for cls, m in report["per_class"].items():
        print(
            f"  - {cls:20s} | P={m['precision']:.4f} R={m['recall']:.4f} "
            f"F1={m['f1']:.4f} AP={m[f'ap@{args.iou:.2f}']:.4f} "
            f"(TP={m['tp']} FP={m['fp']} FN={m['fn']})"
        )

    if args.out_json:
        out = Path(args.out_json)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"\nSaved evaluation report: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
