#!/usr/bin/env python3
"""Gera lib/latamMap.ts (mapa da América Latina por país) a partir do Natural Earth.

Fonte: ne_50m_admin_0_countries.geojson
  https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson

Uso:
  python scripts/build_latam_map.py --geojson ne_50m_admin_0_countries.geojson

Projeção equiretangular simples (mesma ideia do brazilMap.ts), simplificação
Douglas-Peucker e descarte de ilhas minúsculas. O Brasil entra no desenho (contexto
geográfico) mas não tem ligas no SADA LatAm.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "lib" / "latamMap.ts"

# ISO A3 → (nome PT, sigla de exibição, região)
COUNTRIES: dict[str, tuple[str, str]] = {
    "MEX": ("México", "América do Norte"),
    "GTM": ("Guatemala", "América Central"),
    "BLZ": ("Belize", "América Central"),
    "SLV": ("El Salvador", "América Central"),
    "HND": ("Honduras", "América Central"),
    "NIC": ("Nicarágua", "América Central"),
    "CRI": ("Costa Rica", "América Central"),
    "PAN": ("Panamá", "América Central"),
    "CUB": ("Cuba", "Caribe"),
    "JAM": ("Jamaica", "Caribe"),
    "HTI": ("Haiti", "Caribe"),
    "DOM": ("República Dominicana", "Caribe"),
    "PRI": ("Porto Rico", "Caribe"),
    "TTO": ("Trinidad e Tobago", "Caribe"),
    "BHS": ("Bahamas", "Caribe"),
    "COL": ("Colômbia", "América do Sul"),
    "VEN": ("Venezuela", "América do Sul"),
    "GUY": ("Guiana", "América do Sul"),
    "SUR": ("Suriname", "América do Sul"),
    "ECU": ("Equador", "América do Sul"),
    "PER": ("Peru", "América do Sul"),
    "BOL": ("Bolívia", "América do Sul"),
    "BRA": ("Brasil", "América do Sul"),
    "PRY": ("Paraguai", "América do Sul"),
    "CHL": ("Chile", "América do Sul"),
    "ARG": ("Argentina", "América do Sul"),
    "URY": ("Uruguai", "América do Sul"),
}

LON_MIN, LON_MAX = -118.5, -33.5
LAT_MAX, LAT_MIN = 33.0, -56.2
SCALE = 6.2  # px por grau
TOLERANCE = 0.06  # graus (Douglas-Peucker)
MIN_RING_AREA = 0.06  # graus² — ilhas menores somem (exceto se for o único anel)


def project(lon: float, lat: float) -> tuple[float, float]:
    return ((lon - LON_MIN) * SCALE, (LAT_MAX - lat) * SCALE)


def ring_area(ring: list[list[float]]) -> float:
    s = 0.0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2


def _perp(p, a, b) -> float:
    (x, y), (x1, y1), (x2, y2) = p, a, b
    dx, dy = x2 - x1, y2 - y1
    if dx == 0 and dy == 0:
        return math.hypot(x - x1, y - y1)
    return abs(dy * x - dx * y + x2 * y1 - y2 * x1) / math.hypot(dx, dy)


def simplify(points: list, tol: float) -> list:
    if len(points) < 3:
        return points
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        i, j = stack.pop()
        dmax, idx = 0.0, -1
        for k in range(i + 1, j):
            d = _perp(points[k], points[i], points[j])
            if d > dmax:
                dmax, idx = d, k
        if dmax > tol and idx > 0:
            keep[idx] = True
            stack.append((i, idx))
            stack.append((idx, j))
    return [p for p, k in zip(points, keep) if k]


def polygons(geom: dict) -> list[list[list[list[float]]]]:
    if geom["type"] == "Polygon":
        return [geom["coordinates"]]
    if geom["type"] == "MultiPolygon":
        return geom["coordinates"]
    return []


def in_frame(ring) -> bool:
    return any(LON_MIN <= x <= LON_MAX and LAT_MIN <= y <= LAT_MAX for x, y in ring)


def country_path(geom: dict) -> tuple[str, tuple[float, float]]:
    rings = [poly[0] for poly in polygons(geom) if in_frame(poly[0])]
    if not rings:
        return "", (0, 0)
    biggest = max(rings, key=ring_area)
    parts: list[str] = []
    for ring in rings:
        if ring is not biggest and ring_area(ring) < MIN_RING_AREA:
            continue
        pts = simplify(ring, TOLERANCE)
        if len(pts) < 4:
            pts = ring
        xy = [project(x, y) for x, y in pts]
        parts.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in xy) + "Z")
    # centro = centroide do maior anel (pino no mapa)
    a = cx = cy = 0.0
    for (x1, y1), (x2, y2) in zip(biggest, biggest[1:] + biggest[:1]):
        f = x1 * y2 - x2 * y1
        a += f
        cx += (x1 + x2) * f
        cy += (y1 + y2) * f
    if a:
        cx, cy = cx / (3 * a), cy / (3 * a)
    else:
        cx, cy = biggest[0]
    return "".join(parts), project(cx, cy)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--geojson", required=True, type=Path)
    args = ap.parse_args()
    data = json.loads(args.geojson.read_text(encoding="utf-8"))
    by_iso = {}
    for feat in data["features"]:
        p = feat["properties"]
        iso = p.get("ISO_A3") if p.get("ISO_A3") not in (None, "-99") else p.get("ADM0_A3")
        by_iso[iso] = feat

    rows = []
    centers = {}
    for iso, (name, region) in COUNTRIES.items():
        feat = by_iso.get(iso)
        if not feat:
            print(f"sem geometria: {iso}")
            continue
        d, (cx, cy) = country_path(feat["geometry"])
        if not d:
            continue
        rows.append({"iso": iso, "name": name, "region": region, "d": d})
        centers[iso] = [round(cx, 1), round(cy, 1)]

    width = round((LON_MAX - LON_MIN) * SCALE)
    height = round((LAT_MAX - LAT_MIN) * SCALE)
    out = [
        "// Gerado por scripts/build_latam_map.py (Natural Earth 1:50m) — projeção equiretangular simplificada.",
        "// Não edite à mão: rode o script de novo.",
        f'export const LATAM_VIEWBOX = "0 0 {width} {height}";',
        "",
        'export type LatamRegion = "América do Norte" | "América Central" | "Caribe" | "América do Sul";',
        "",
        "export const LATAM_COUNTRIES_GEO: { iso: string; name: string; region: LatamRegion; d: string }[] = "
        + json.dumps(rows, ensure_ascii=False, indent=1)
        + ";",
        "",
        "/** Centro (pino) de cada país no viewBox. */",
        "export const COUNTRY_CENTER: Record<string, [number, number]> = "
        + json.dumps(centers, ensure_ascii=False)
        + ";",
        "",
    ]
    OUT.write_text("\n".join(out), encoding="utf-8")
    print(f"{OUT} · {len(rows)} países · viewBox {width}x{height} · {OUT.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
