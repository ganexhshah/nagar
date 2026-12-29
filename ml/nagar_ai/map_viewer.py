"""Interactive OpenStreetMap (Leaflet) map generator for NAGAR-X GeoJSON observations.

Displays:
- Color-coded markers by road-damage class
- Explicit GPS uncertainty circles (radius = accuracy_meters)
- Popups with confidence, UTC timestamp, coordinates, accuracy, model version, and source
- Layer toggles by damage class and OpenStreetMap attribution
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>NAGAR-X — Road Damage Observation Map</title>
  <link
    rel="stylesheet"
    href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"
    crossorigin=""
  />
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
    #map { width: 100vw; height: 100vh; }
    .panel {
      position: absolute;
      top: 12px;
      right: 12px;
      z-index: 1000;
      background: rgba(17, 24, 39, 0.92);
      color: #f9fafb;
      padding: 14px 16px;
      border-radius: 10px;
      width: 280px;
      box-shadow: 0 8px 24px rgba(0,0,0,0.35);
      font-size: 13px;
      line-height: 1.45;
    }
    .panel h1 { font-size: 15px; margin-bottom: 4px; letter-spacing: 0.4px; }
    .panel .sub { color: #9ca3af; font-size: 12px; margin-bottom: 10px; }
    .legend-item { display: flex; align-items: center; gap: 8px; margin: 5px 0; cursor: pointer; }
    .swatch { width: 12px; height: 12px; border-radius: 50%; display: inline-block; flex-shrink: 0; }
    .stats { margin-top: 10px; padding-top: 8px; border-top: 1px solid #374151; color: #d1d5db; font-size: 12px; }
    .popup-table { border-collapse: collapse; font-size: 12px; margin-top: 4px; }
    .popup-table td { padding: 2px 6px 2px 0; vertical-align: top; }
    .popup-table td:first-child { font-weight: 600; color: #374151; white-space: nowrap; }
    .badge { display: inline-block; padding: 2px 6px; border-radius: 4px; color: #fff; font-weight: 600; font-size: 11px; }
  </style>
</head>
<body>
  <div id="map"></div>
  <div class="panel">
    <h1>NAGAR-X — Geo Observations</h1>
    <div class="sub">AI-assisted candidates (human review required). Dashed rings show GPS accuracy radius.</div>
    <div id="filters"></div>
    <div class="stats" id="stats"></div>
  </div>

  <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js" crossorigin=""></script>
  <script>
    const GEOJSON_DATA = __GEOJSON_PAYLOAD__;

    const CLASS_META = {
      pothole: { label: "Pothole", color: "#dc2626" },
      longitudinal_crack: { label: "Longitudinal Crack", color: "#ea580c" },
      transverse_crack: { label: "Transverse Crack", color: "#ca8a04" },
      alligator_cracking: { label: "Alligator Cracking", color: "#9333ea" }
    };

    // Default center: Kathmandu Valley, Nepal (auto-fits to features if present)
    const map = L.map("map").setView([27.7172, 85.3240], 13);

    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors | NAGAR-X'
    }).addTo(map);

    const layerGroups = {};
    const counts = {};
    const bounds = [];

    for (const [cls, meta] of Object.entries(CLASS_META)) {
      layerGroups[cls] = L.layerGroup().addTo(map);
      counts[cls] = 0;
    }

    for (const feat of (GEOJSON_DATA.features || [])) {
      const [lon, lat] = feat.geometry.coordinates;
      const p = feat.properties || {};
      const cls = p.class_name || "pothole";
      const meta = CLASS_META[cls] || { label: cls, color: "#2563eb" };
      if (!layerGroups[cls]) {
        layerGroups[cls] = L.layerGroup().addTo(map);
        counts[cls] = 0;
      }
      counts[cls] += 1;
      bounds.push([lat, lon]);

      // Draw explicit GPS uncertainty circle when accuracy_meters is known
      if (typeof p.accuracy_meters === "number" && p.accuracy_meters > 0) {
        L.circle([lat, lon], {
          radius: p.accuracy_meters,
          color: meta.color,
          weight: 1.5,
          dashArray: "4 4",
          fillColor: meta.color,
          fillOpacity: 0.12
        }).addTo(layerGroups[cls]);
      }

      const accText = (typeof p.accuracy_meters === "number")
        ? `&plusmn;${p.accuracy_meters} m (${p.location_quality || "unknown"})`
        : "Not reported";

      const popupHtml = `
        <div>
          <span class="badge" style="background:${meta.color}">${p.display_name || meta.label}</span>
          <table class="popup-table">
            <tr><td>Confidence</td><td>${p.confidence_pct ?? Math.round((p.confidence || 0) * 100)}%</td></tr>
            <tr><td>Captured (UTC)</td><td>${p.captured_at || "Unknown"}</td></tr>
            <tr><td>Coordinates</td><td>${lat.toFixed(6)}, ${lon.toFixed(6)} (${p.crs || "EPSG:4326"})</td></tr>
            <tr><td>GPS Accuracy</td><td>${accText}</td></tr>
            <tr><td>Location Method</td><td>${p.location_method || "unknown"}</td></tr>
            <tr><td>Source</td><td>${p.source_file || "-"} (frame ${p.frame_index ?? 0})</td></tr>
            <tr><td>Model</td><td>${p.model_name || "-"} (${p.model_version || "-"})</td></tr>
          </table>
        </div>
      `;

      L.circleMarker([lat, lon], {
        radius: 7,
        color: "#ffffff",
        weight: 2,
        fillColor: meta.color,
        fillOpacity: 0.92
      }).bindPopup(popupHtml).addTo(layerGroups[cls]);
    }

    if (bounds.length > 0) {
      map.fitBounds(bounds, { padding: [40, 40], maxZoom: 17 });
    }

    // Render class filter checkboxes
    const filtersEl = document.getElementById("filters");
    for (const [cls, meta] of Object.entries(CLASS_META)) {
      const label = document.createElement("label");
      label.className = "legend-item";
      label.innerHTML = `
        <input type="checkbox" checked data-cls="${cls}" />
        <span class="swatch" style="background:${meta.color}"></span>
        <span>${meta.label} (${counts[cls] || 0})</span>
      `;
      label.querySelector("input").addEventListener("change", (e) => {
        if (e.target.checked) {
          layerGroups[cls].addTo(map);
        } else {
          map.removeLayer(layerGroups[cls]);
        }
      });
      filtersEl.appendChild(label);
    }

    document.getElementById("stats").textContent =
      `Total geolocated detections: ${(GEOJSON_DATA.features || []).length} | CRS: EPSG:4326`;
  </script>
</body>
</html>
"""


def render_osm_map(geojson_data: Dict[str, Any], output_html_path: Path) -> Path:
    """Write a standalone OpenStreetMap + Leaflet HTML map for GeoJSON observations."""
    output_html_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(geojson_data)
    html = HTML_TEMPLATE.replace("__GEOJSON_PAYLOAD__", payload)
    output_html_path.write_text(html, encoding="utf-8")
    return output_html_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Render NAGAR-X GeoJSON observations onto an OpenStreetMap HTML map."
    )
    parser.add_argument("geojson", type=str, help="Path to GeoJSON FeatureCollection")
    parser.add_argument(
        "--out-html",
        type=str,
        default="ml/outputs/nagar_map.html",
        help="Output HTML file path (default: ml/outputs/nagar_map.html)",
    )
    args = parser.parse_args()

    data = json.loads(Path(args.geojson).read_text(encoding="utf-8"))
    out = render_osm_map(data, Path(args.out_html))
    print(f"OpenStreetMap viewer saved: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
