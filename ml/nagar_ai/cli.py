"""NAGAR-X AI Detection CLI entry point."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional

from .config import seed_everything
from .model import RoadDamageDetector
from .pipeline import detect_media_type, process_image, process_video
from .schema import MediaReport


def format_cli_report(report: MediaReport) -> str:
    """Format detection results in the standard NAGAR-X CLI output layout."""
    source_name = Path(report.source_path).name
    label_key = "Image" if report.media_type == "image" else "Video"
    lines = [
        "NAGAR-X AI DETECTION",
        "",
        f"{label_key}: {source_name}",
        "",
        "Detected Objects:",
    ]

    all_detections = [
        det for frame in report.frames for det in frame.detections
    ]

    if not all_detections:
        lines.append("  None above confidence threshold.")
    else:
        for idx, det in enumerate(all_detections, start=1):
            frame_suffix = (
                f" [frame {det.frame_index}]"
                if report.media_type == "video" and det.frame_index is not None
                else ""
            )
            lines.append(f"  {idx}. {det.display_name}{frame_suffix}")
            lines.append(f"     Confidence: {det.confidence * 100:.0f}%")
            lines.append("")

    lines.append("Processing: Complete")
    lines.append(
        f"Model: {report.model_name} ({report.model_version}) | "
        f"Device: {report.device} | Time: {report.inference_time_ms:.1f} ms"
    )
    if not report.weights_loaded:
        lines.append(
            "Warning: Running with untrained road-damage head (no --weights supplied). "
            "Train on RDD2022/local data before evaluating accuracy."
        )
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="nagar-ai",
        description="NAGAR-X Road Damage Detection CLI (Prototype v0.1)",
    )
    parser.add_argument(
        "input",
        type=str,
        help="Path to road image (.jpg/.png) or video (.mp4/.avi/.mov)",
    )
    parser.add_argument(
        "--weights",
        type=str,
        default=None,
        help="Path to trained PyTorch checkpoint (.pt)",
    )
    parser.add_argument(
        "--arch",
        type=str,
        default="mobilenet_v3_fpn",
        choices=["mobilenet_v3_fpn", "resnet50_fpn_v2"],
        help="TorchVision Faster R-CNN backbone architecture",
    )
    parser.add_argument(
        "--conf",
        type=float,
        default=0.5,
        help="Confidence threshold in [0, 1] (default: 0.5)",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Device override: 'cuda' or 'cpu' (default: auto-detect)",
    )
    parser.add_argument(
        "--sample-fps",
        type=float,
        default=2.0,
        help="Frame sampling rate for video inputs (default: 2.0 FPS)",
    )
    parser.add_argument(
        "--max-frames",
        type=int,
        default=None,
        help="Optional cap on processed frames for video inputs",
    )
    parser.add_argument(
        "--max-dim",
        type=int,
        default=1024,
        help="Max image dimension for inference resize (default: 1024)",
    )
    parser.add_argument(
        "--out-vis",
        type=str,
        default=None,
        help="Optional path to save visualized image/video output",
    )
    parser.add_argument(
        "--out-json",
        type=str,
        default=None,
        help="Optional path to save structured JSON prediction report",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility (default: 42)",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    seed_everything(args.seed)

    input_path = Path(args.input)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    media_type = detect_media_type(input_path)
    detector = RoadDamageDetector(
        arch=args.arch,
        weights_path=args.weights,
        device=args.device,
        confidence_threshold=args.conf,
    )

    out_vis = Path(args.out_vis) if args.out_vis else None
    if media_type == "image":
        report, saved_vis = process_image(
            input_path, detector, max_dim=args.max_dim, output_vis_path=out_vis
        )
    else:
        report, saved_vis = process_video(
            input_path,
            detector,
            sample_fps=args.sample_fps,
            max_frames=args.max_frames,
            max_dim=args.max_dim,
            output_vis_path=out_vis,
        )

    print(format_cli_report(report))

    if saved_vis is not None:
        print(f"Visualization saved: {saved_vis}")

    if args.out_json:
        out_json = Path(args.out_json)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
        print(f"JSON report saved: {out_json}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
