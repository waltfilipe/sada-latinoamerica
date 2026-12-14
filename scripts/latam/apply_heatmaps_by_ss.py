"""Mapas de calor das ligas LatAm casados pelo id SofaScore carimbado.

O import do build (`import_heatmaps_from_br26`) casa o mapa pelo nome no CSV
defensivo — "L. Paredes" é ambíguo (Leandro × Luciano) e fica sem mapa, ou
pega o de um homônimo. Depois de `stamp_sofascore_ids.py`, cada linha tem o
`sofascore_id` provado; este passo usa só ele:

- linha com id e arquivo `sofascore/<liga>/<temp>/heatmaps/{id}.json` →
  recebe esse mapa (substitui o casado por nome, se for de outro id);
- linha sem id cujo mapa veio de um id carimbado em outra linha → perde o mapa.

Grava em players.json, family-*.json, profiles/ e data/heatmaps/{player_id}.json.
Rode após stamp_sofascore_ids.py (e de novo depois de cada build).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from engine.json_util import dumps_json  # noqa: E402

DATA = ROOT / "data"
HEATMAPS = DATA / "heatmaps"
CATALOG = ROOT / "scripts" / "latam" / "competitions.json"


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def block(data: dict, label: str) -> dict:
    points = data.get("points") or []
    return {
        "tournament_id": int(data["tournament_id"]) if str(data.get("tournament_id") or "").isdigit() else data.get("tournament_id"),
        "season_id": int(data["season_id"]) if str(data.get("season_id") or "").isdigit() else data.get("season_id"),
        "scope": data.get("scope") or "overall",
        "competition": label,
        "points": points,
        "point_count": int(data.get("point_count") or len(points)),
        "image_url": None,
    }


def main() -> int:
    catalog = load_json(CATALOG, {})
    for league in sorted(k for k in catalog if not k.startswith("_")):
        root = DATA / league
        players_path = root / "players.json"
        if not players_path.exists():
            continue
        season = str(load_json(root / "meta.json", {}).get("season") or catalog[league].get("season") or "2026")
        source = ROOT / "sofascore" / league / season / "heatmaps"
        label = catalog[league].get("label") or league
        # o mapa vive nas family-*.json (players.json fica enxuto, sem mapa)
        rows = [
            r
            for path in sorted(root.glob("family-*.json"))
            for r in load_json(path, {}).get("players", [])
            if isinstance(r, dict) and r.get("player_id")
        ]
        stamped = {str(r["sofascore_id"]) for r in rows if r.get("sofascore_id")}

        new: dict[str, dict | None] = {}  # player_id -> bloco (None = remove)
        added = replaced = removed = 0
        for row in rows:
            pid = row["player_id"]
            current = load_json(HEATMAPS / f"{pid}.json", {}) if row.get("heatmap") else {}
            current_ss = str(current.get("sofascore_player_id") or "")
            ss = str(row.get("sofascore_id") or "")
            if ss:
                if current_ss == ss:
                    continue
                data = load_json(source / f"{ss}.json", {})
                if data.get("points"):
                    data.update({"player_id": pid, "source": "latam-ss-id", "competition": label})
                    HEATMAPS.mkdir(parents=True, exist_ok=True)
                    (HEATMAPS / f"{pid}.json").write_text(dumps_json(data, indent=None), encoding="utf-8")
                    new[pid] = block(data, label)
                    replaced += bool(row.get("heatmap"))
                    added += not row.get("heatmap")
                elif row.get("heatmap"):
                    new[pid] = None  # mapa de outro id; o dele não existe
                    removed += 1
            elif row.get("heatmap") and current_ss and current_ss in stamped:
                new[pid] = None
                removed += 1

        def patch(row: dict) -> bool:
            pid = row.get("player_id")
            if pid not in new:
                return False
            if new[pid] is None:
                row.pop("heatmap", None)
            else:
                row["heatmap"] = new[pid]
            return True

        if new:
            for path in sorted(root.glob("family-*.json")):
                doc = load_json(path, {})
                if sum(patch(r) for r in doc.get("players", []) if isinstance(r, dict)):
                    path.write_text(dumps_json(doc), encoding="utf-8")
            for pid in new:
                path = root / "profiles" / f"{pid}.json"
                doc = load_json(path, None)
                if isinstance(doc, dict) and patch(doc):
                    path.write_text(dumps_json(doc), encoding="utf-8")
            for pid, blk in new.items():
                if blk is None:
                    (HEATMAPS / f"{pid}.json").unlink(missing_ok=True)

        total = sum(
            1
            for path in root.glob("family-*.json")
            for r in load_json(path, {}).get("players", [])
            if isinstance(r, dict) and r.get("heatmap")
        )
        print(f"{league}/{season}: +{added} mapas, {replaced} trocados (outro id), {removed} removidos → {total}/{len(rows)} com mapa")
    return 0


if __name__ == "__main__":
    sys.exit(main())
