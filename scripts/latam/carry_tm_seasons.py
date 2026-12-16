#!/usr/bin/env python3
"""Leva o Transfermarkt das fichas correntes para as temporadas passadas.

O snapshot de data/<liga>/seasons/<ano>/ é montado sem Transfermarkt (como no
sada-test). Aqui, cada linha sem `transfermarkt.id` recebe o bloco TM de outra
linha do MESMO athlete_id (qualquer liga/temporada), desde que todas as linhas
desse atleta concordem num único id TM. Depois rode backfill_tm_latam.py --ano
para os atletas que só existem na temporada passada.

  python scripts/latam/carry_tm_seasons.py --ano 2025
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def rows_of(doc):
    return doc.get("players", []) if isinstance(doc, dict) else doc


def tm_id(row: dict) -> str:
    return str((row.get("transfermarkt") or {}).get("id") or "")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano", default="2025")
    args = ap.parse_args()

    # athlete_id -> {tm_id: bloco}; família traz o bloco completo
    blocks: dict[str, dict[str, dict]] = defaultdict(dict)
    for path in DATA.glob("*/family-*.json"):
        for row in rows_of(load(path)):
            if row.get("athlete_id") and tm_id(row):
                blocks[row["athlete_id"]].setdefault(tm_id(row), row["transfermarkt"])
    for path in DATA.glob("*/seasons/*/family-*.json"):
        for row in rows_of(load(path)):
            if row.get("athlete_id") and tm_id(row):
                blocks[row["athlete_id"]].setdefault(tm_id(row), row["transfermarkt"])

    for season_dir in sorted(DATA.glob(f"*/seasons/{args.ano}")):
        league = season_dir.parent.parent.name
        got = total = 0
        conflicts = 0
        for path in [season_dir / "players.json", *sorted(season_dir.glob("family-*.json"))]:
            doc = load(path)
            dirty = False
            for row in rows_of(doc):
                if tm_id(row) or not row.get("athlete_id"):
                    continue
                options = blocks.get(row["athlete_id"]) or {}
                if len(options) != 1:
                    conflicts += len(options) > 1
                    continue
                block = dict(next(iter(options.values())))
                block["match_source"] = "athlete-id"
                row["transfermarkt"] = block
                dirty = True
            if dirty:
                path.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        players = rows_of(load(season_dir / "players.json"))
        total = len(players)
        got = sum(1 for r in players if tm_id(r))
        print(f"{league}/{args.ano}: {got}/{total} com Transfermarkt ({conflicts} com TM divergente, ignorados)")


if __name__ == "__main__":
    main()
