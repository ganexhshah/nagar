"""NAGAR-X AI Detection CLI entry point with GPS, timestamp, GeoJSON, and OSM map support."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional

from .config import seed_everything
from .geo import (
    GpsTrack,
    classify_location_quality,
    reports_to_geojson,
    validate_coordinates,
)
from .map_viewer import render_osm_map
from .model import RoadDamageDetector
from .pipeline import detect_media_type, process_image, process_video
from .schema import GeoLocation, MediaReport


def format_cli_report(report: MediaReport) -> str:
    """Format detection results in the standard NAGAR-X CLI output layout."""
    source_name = Path(report.source_path).name
    label_key = "Image" if report.media_type == "image" else "Video"
    lines = [
        "NAGAR-X AI DETECTION",
        "",
        f"{label_key}: {source_name}",
    ]

    if report.captured_at:
        lines.append(f"Captured (UTC): {report.captured_at}")

    # Show top-level location for single-image inputs when present
    if report.media_type == "image" and report.frames and report.frames[0].location:
        loc = report.frames[0].location
        acc_str = (
            f" (±{loc.accuracy_meters:.1f}m, {loc.quality_status})"
            if loc.accuracy_meters is not None
            else " (accuracy unknown)"
        )
        lines.append(
            f"Location: {loc.latitude:.6f}, {loc.longitude:.6f}{acc_str} [{loc.location_method}]"
        )

    lines.append("")
    lines.append("Detected Objects:")

    all_entries = [
        (frame, det) for frame in report.frames for det in frame.detections
    ]

    if not all_entries:
        lines.append("  None above confidence threshold.")
    else:
        for idx, (frame, det) in enumerate(all_entries, start=1):
            frame_suffix = (
                f" [frame {det.frame_index}]"
                if report.media_type == "video" and det.frame_index is not None
                else ""
            )
            lines.append(f"  {idx}. {det.display_name}{frame_suffix}")
            lines.append(f"     Confidence: {det.confidence * 100:.0f}%")
            if report.media_type == "video" and frame.location is not None:
                loc = frame.location
                acc_s = (
                    f" ±{loc.accuracy_meters:.1f}m"
                    if loc.accuracy_meters is not None
                    else ""
                )
                lines.append(
                    f"     Location: {loc.latitude:.6f}, {loc.longitude:.6f}{acc_s} @ {frame.captured_at}"
                )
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
        description="NAGAR-X Road Damage Detection CLI (Prototype v0.1 + Geo Intelligence)",
    )
    parser.add_argument(
        "input",
        type=str,
        help="Path to road image (.jpg/.png) or video (.mp4/.avi/.mov)",
    )
    parser.add_argument("--weights", type=str, default=None, help="Path to trained checkpoint (.pt)")
    parser.add_argument(
        "--arch",
        type=str,
        default="mobilenet_v3_fpn",
        choices=["mobilenet_v3_fpn", "resnet50_fpn_v2"],
        help="TorchVision Faster R-CNN backbone architecture",
    )
    parser.add_argument("--conf", type=float, default=0.5, help="Confidence threshold in [0, 1]")
    parser.add_argument("--device", type=str, default=None, help="'cuda' or 'cpu' (default: auto)")
    parser.add_argument("--sample-fps", type=float, default=2.0, help="Video sampling rate (FPS)")
    parser.add_argument("--max-frames", type=int, default=None, help="Optional video frame cap")
    parser.add_argument("--max-dim", type=int, default=1024, help="Max image side length for inference")

    # Geographical intelligence arguments
    parser.add_argument("--lat", type=float, default=None, help="Manual capture latitude (WGS 84)")
    parser.add_argument("--lon", type=float, default=None, help="Manual capture longitude (WGS 84)")
    parser.add_argument(
        "--gps-accuracy-m",
        type=float,
        default=None,
        help="Reported horizontal GPS accuracy in metres (e.g. 8.5)",
    )
    parser.add_argument(
        "--captured-at",
        type=str,
        default=None,
        help="Capture start timestamp in ISO 8601 UTC (e.g. 2026-12-29T08:30:00Z)",
    )
    parser.add_argument(
        "--gps-track",
        type=str,
        default=None,
        help="Optional CSV or GPX GPS track file for timestamp-interpolated video/image coordinates",
    )

    # Output arguments
    parser.add_argument("--out-vis", type=str, default=None, help="Save visualized image/video")
    parser.add_argument("--out-json", type=str, default=None, help="Save structured JSON report")
    parser.add_argument("--out-geojson", type=str, default=None, help="Save RFC 7946 GeoJSON")
    parser.add_argument("--out-map", type=str, default=None, help="Save OpenStreetMap Leaflet HTML")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    seed_everything(args.seed)

    input_path = Path(args.input)
    if not input_path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    if (args.lat is None) != (args.lon is None):
        raise ValueError("Both --lat and --lon must be provided together.")

    manual_location: Optional[GeoLocation] = None
    if args.lat is not None and args.lon is not None:
        validate_coordinates(args.lat, args.lon)
        manual_location = GeoLocation(
            latitude=args.lat,
            longitude=args.lon,
            accuracy_meters=args.gps_accuracy_m,
            location_method="cli_manual",
            quality_status=classify_location_quality(args.gps_accuracy_m),
        )

    gps_track = GpsTrack.from_file(Path(args.gps_track)) if args.gps_track else None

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
            input_path,
            detector,
            max_dim=args.max_dim,
            output_vis_path=out_vis,
            manual_location=manual_location,
            captured_at_iso=args.captured_at,
            gps_track=gps_track,
        )
    else:
        report, saved_vis = process_video(
            input_path,
            detector,
            sample_fps=args.sample_fps,
            max_frames=args.max_frames,
            max_dim=args.max_dim,
            output_vis_path=out_vis,
            manual_location=manual_location,
            captured_at_iso=args.captured_at,
            gps_track=gps_track,
        )

    print(format_cli_report(report))

    if saved_vis is not None:
        print(f"Visualization saved: {saved_vis}")

    if args.out_json:
        out_json = Path(args.out_json)
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
        print(f"JSON report saved: {out_json}")

    geojson_data = None
    if args.out_geojson or args.out_map:
        geojson_data = reports_to_geojson([report])

    if args.out_geojson and geojson_data is not None:
        out_gj = Path(args.out_geojson)
        out_gj.parent.mkdir(parents=True, exist_ok=True)
        out_gj.write_text(json.dumps(geojson_data, indent=2), encoding="utf-8")
        print(f"GeoJSON saved: {out_gj}")

    if args.out_map and geojson_data is not None:
        saved_map = render_osm_map(geojson_data, Path(args.out_map))
        print(f"OpenStreetMap viewer saved: {saved_map}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
