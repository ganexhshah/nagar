"""Convert official RDD2022 Pascal VOC XML annotations into NAGAR-X YOLO format.

Follows docs/AI_RESEARCH.md and docs/research/datasets/01-rdd2022.md:
- Maps D40 -> 0 (pothole), D00 -> 1 (longitudinal_crack),
  D10 -> 2 (transverse_crack), D20 -> 3 (alligator_cracking).
- Excludes China_Drone (aerial top-down) by default to keep dashcam/road-level
  viewpoint consistent for Nepal vehicle/smartphone capture.
- Splits deterministically by sorted filename blocks (proxy for capture session/route)
  rather than random frame shuffling, minimizing adjacent-frame leakage.
"""

from __future__ import annotations

import argparse
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Tuple

# RDD2022 official code -> 0-based YOLO class ID matching ml/training/train_baseline.py
RDD_CODE_TO_YOLO_ID: Dict[str, int] = {
    "D40": 0,  # pothole
    "D00": 1,  # longitudinal_crack
    "D10": 2,  # transverse_crack
    "D20": 3,  # alligator_cracking
}

DEFAULT_COUNTRIES = ["India", "Japan", "China_MotorBike"]


def parse_voc_xml(xml_path: Path) -> Tuple[int, int, List[str]]:
    tree = ET.parse(xml_path)
    root = tree.getroot()
    size = root.find("size")
    if size is None:
        return 0, 0, []
    w = int(float(size.findtext("width", "0")))
    h = int(float(size.findtext("height", "0")))
    if w <= 0 or h <= 0:
        return 0, 0, []

    yolo_lines: List[str] = []
    for obj in root.findall("object"):
        name = (obj.findtext("name") or "").strip()
        if name not in RDD_CODE_TO_YOLO_ID:
            continue
        bnd = obj.find("bndbox")
        if bnd is None:
            continue
        xmin = max(0.0, float(bnd.findtext("xmin", "0")))
        ymin = max(0.0, float(bnd.findtext("ymin", "0")))
        xmax = min(float(w), float(bnd.findtext("xmax", "0")))
        ymax = min(float(h), float(bnd.findtext("ymax", "0")))
        if xmax <= xmin + 1.0 or ymax <= ymin + 1.0:
            continue
        cx = ((xmin + xmax) / 2.0) / w
        cy = ((ymin + ymax) / 2.0) / h
        bw = (xmax - xmin) / w
        bh = (ymax - ymin) / h
        cls_id = RDD_CODE_TO_YOLO_ID[name]
        yolo_lines.append(f"{cls_id} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
    return w, h, yolo_lines


def find_country_train_dirs(rdd_root: Path, country: str) -> Tuple[Path, Path]:
    """Locate images/ and annotations/xmls/ inside an extracted RDD2022 country folder."""
    candidates = [
        rdd_root / country / "train",
        rdd_root / "RDD2022" / country / "train",
        rdd_root / f"RDD2022_{country}" / country / "train",
    ]
    for base in candidates:
        img_dir = base / "images"
        xml_dir = base / "annotations" / "xmls"
        if img_dir.exists() and xml_dir.exists():
            return img_dir, xml_dir
    raise FileNotFoundError(
        f"Could not find RDD2022 train/images and train/annotations/xmls for '{country}' under {rdd_root}"
    )


def prepare_rdd2022(
    rdd_root: Path,
    out_dir: Path,
    countries: List[str],
    val_ratio: float = 0.15,
    test_ratio: float = 0.10,
    max_per_country: int = 0,
    include_negatives: bool = True,
) -> Dict[str, object]:
    for split in ("train", "val", "test"):
        (out_dir / "images" / split).mkdir(parents=True, exist_ok=True)
        (out_dir / "labels" / split).mkdir(parents=True, exist_ok=True)

    stats: Dict[str, Dict[str, int]] = {}
    class_counts = {0: 0, 1: 0, 2: 0, 3: 0}

    for country in countries:
        img_dir, xml_dir = find_country_train_dirs(rdd_root, country)
        # Sort by filename so contiguous capture sequences stay grouped in the same split
        images = sorted(
            p for p in img_dir.iterdir() if p.suffix.lower() in {".jpg", ".jpeg", ".png"}
        )
        if max_per_country > 0:
            images = images[:max_per_country]

        n = len(images)
        n_test = int(round(n * test_ratio))
        n_val = int(round(n * val_ratio))
        n_train = max(0, n - n_val - n_test)

        c_stats = {"train": 0, "val": 0, "test": 0, "skipped_empty": 0}
        for idx, img_path in enumerate(images):
            if idx < n_train:
                split = "train"
            elif idx < n_train + n_val:
                split = "val"
            else:
                split = "test"

            xml_path = xml_dir / f"{img_path.stem}.xml"
            yolo_lines: List[str] = []
            if xml_path.exists():
                _, _, yolo_lines = parse_voc_xml(xml_path)

            if not yolo_lines and not include_negatives:
                c_stats["skipped_empty"] += 1
                continue

            for line in yolo_lines:
                cid = int(line.split()[0])
                class_counts[cid] = class_counts.get(cid, 0) + 1

            dst_img = out_dir / "images" / split / f"{country}_{img_path.name}"
            dst_lbl = out_dir / "labels" / split / f"{country}_{img_path.stem}.txt"
            if not dst_img.exists():
                shutil.copy2(img_path, dst_img)
            dst_lbl.write_text("\n".join(yolo_lines) + ("\n" if yolo_lines else ""), encoding="utf-8")
            c_stats[split] += 1

        stats[country] = c_stats

    summary = {
        "source_root": str(rdd_root),
        "countries": countries,
        "split_method": "contiguous_filename_block_per_country",
        "class_map": {
            "0": "pothole (D40)",
            "1": "longitudinal_crack (D00)",
            "2": "transverse_crack (D10)",
            "3": "alligator_cracking (D20)",
        },
        "class_instance_counts": class_counts,
        "per_country": stats,
    }
    (out_dir / "dataset_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepare RDD2022 into NAGAR-X YOLO format")
    parser.add_argument("--rdd-root", type=str, required=True, help="Extracted RDD2022 root folder")
    parser.add_argument("--out-dir", type=str, required=True, help="Output YOLO dataset folder")
    parser.add_argument(
        "--countries",
        nargs="+",
        default=DEFAULT_COUNTRIES,
        help="RDD2022 country folders to include (default: India Japan China_MotorBike)",
    )
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.10)
    parser.add_argument(
        "--max-per-country",
        type=int,
        default=0,
        help="Optional cap per country for fast Colab experiments (0 = all images)",
    )
    parser.add_argument("--drop-negatives", action="store_true")
    args = parser.parse_args()

    summary = prepare_rdd2022(
        rdd_root=Path(args.rdd_root),
        out_dir=Path(args.out_dir),
        countries=args.countries,
        val_ratio=args.val_ratio,
        test_ratio=args.test_ratio,
        max_per_country=args.max_per_country,
        include_negatives=not args.drop_negatives,
    )
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
