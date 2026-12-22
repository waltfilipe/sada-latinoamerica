#!/usr/bin/env python3
"""Temporadas passadas do SADA LatAm (mesmo esquema do sada-test).

Para cada liga com planilha em ``wyscout/<ano>/<liga>-pt*.xlsx``:

1. ``--stage``: junta as coletas SofaScore do ``sofascore-download``
   (``nacionais/<chave>/<ano>/``) em ``sofascore/<liga>/<ano>/``. Ligas com dois
   torneios no ano (Apertura + Clausura/Finalización) têm os CSVs concatenados e
   os pontos do mapa de calor somados por atleta.
2. monta ``data/<liga>/seasons/<ano>/`` (players.json, family-*.json, meta.json)
   com ``build_league`` — sem Transfermarkt, GPS nem pasta profiles/, igual ao
   ``build_historical_seasons.py`` do sada-test.

Uso:
  python scripts/latam/build_latam_seasons.py --ano 2025 --stage --ligas col-primera uru-primera
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from build_site_data import build_league  # noqa: E402
from engine.leagues import _xlsx_parts, sofascore_dir  # noqa: E402

COLETA = Path("C:/Users/Walt/Desktop/sofascore-download/nacionais")

# liga do site -> chaves do coletar.py (competicoes.json) que formam o ano
FONTES: dict[str, list[str]] = {
    "arg-primera": ["arg-apertura", "arg-primera"],
    "arg-nacional": ["arg-nacional"],
    "col-primera": ["col-primera", "col-finalizacao"],
    "col-segunda": ["col-segunda"],
    "uru-primera": ["uru-primera"],
    "uru-segunda": ["uru-segunda"],
    "ecu-primera": ["ecu-primera"],
    "ecu-segunda": ["ecu-segunda"],
    "chi-primera": ["chi-primera"],
    "chi-ascenso": ["chi-ascenso"],
    "par-primera": ["pry-apertura", "pry-clausura"],
    "par-segunda": ["pry-intermedia"],
    "ven-primera": ["ven-primera"],
    "bol-primera": ["bol-primera"],
    "per-primera": ["per-primera"],
}
# anos em que o torneio do SofaScore era outro ou não tem estatística por jogador
FONTES_ANO: dict[tuple[str, str], list[str]] = {
    ("arg-primera", "2024"): ["arg-copa-liga", "arg-primera"],  # Copa de la Liga + Liga Profesional
    ("par-primera", "2024"): ["pry-clausura"],  # Apertura 2024 sem defensivos no SofaScore
}


def stage(liga: str, ano: str) -> bool:
    fontes = [COLETA / chave / ano for chave in FONTES_ANO.get((liga, ano), FONTES[liga])]
    faltando = [f for f in fontes if not (f / "defensive.done.json").is_file()]
    if faltando:
        print(f"  {liga}: coleta incompleta em {', '.join(str(f) for f in faltando)}")
        return False
    dest = sofascore_dir(liga, ano)
    (dest / "heatmaps").mkdir(parents=True, exist_ok=True)
    frames = [pd.read_csv(f / "defensive.csv", dtype=str) for f in fontes]
    df = pd.concat(frames, ignore_index=True).drop_duplicates(["event_id", "player_id"])
    df.to_csv(dest / "defensive.csv", index=False)
    heat: dict[str, dict] = {}
    for f in fontes:
        for arq in sorted((f / "heatmaps").glob("*.json")):
            data = json.loads(arq.read_text(encoding="utf-8"))
            if "points" not in data:  # índices/estado do onlyheatmaps
                continue
            if arq.stem in heat:
                heat[arq.stem]["point_count"] = len(heat[arq.stem]["points"]) + len(data["points"])
                heat[arq.stem]["points"].extend(data.get("points") or [])
            else:
                heat[arq.stem] = data
    for stem, data in heat.items():
        (dest / "heatmaps" / f"{stem}.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"  {liga}: {len(df)} linhas, {df['event_id'].nunique()} jogos, {len(heat)} heatmaps -> {dest}")
    return True


def build(liga: str, ano: str) -> None:
    xlsx = [p for p in _xlsx_parts(liga, ano) if p.is_file()]
    if not xlsx:
        print(f"  {liga}: sem planilha Wyscout em wyscout/{ano}")
        return
    ss = sofascore_dir(liga, ano)
    tem_ss = (ss / "defensive.csv").is_file()
    build_league(
        liga,
        out_dir=ROOT / "data" / liga / "seasons" / ano,
        xlsx_override=xlsx,
        season_label=ano,
        skip_heatmaps=not (ss / "heatmaps").is_dir(),
        skip_physical_run=True,
        skip_transfermarkt=True,
        skip_sofascore=not tem_ss,
        skip_profiles_dir=True,
        prefer_period_club=True,
        defensive_csv_override=ss / "defensive.csv" if tem_ss else None,
        heatmaps_source_dir=ss / "heatmaps" if tem_ss else None,
    )


def heatmaps_by_ss(liga: str, ano: str) -> None:
    """Depois do carimbo: mapa de calor pelo id SofaScore (como apply_heatmaps_by_ss.py)."""
    import subprocess  # noqa: F401
    from engine.json_util import dumps_json

    season_dir = ROOT / "data" / liga / "seasons" / ano
    source = sofascore_dir(liga, ano) / "heatmaps"
    if not source.is_dir():
        return
    files = sorted(season_dir.glob("family-*.json"))
    docs = {f: json.loads(f.read_text(encoding="utf-8")) for f in files}
    rows = [r for d in docs.values() for r in d.get("players", []) if isinstance(r, dict)]
    stamped = {str(r["sofascore_id"]) for r in rows if r.get("sofascore_id")}
    com = sem = 0
    for f, doc in docs.items():
        for row in doc.get("players", []):
            ss = str(row.get("sofascore_id") or "")
            atual = row.get("heatmap") or {}
            if ss:
                data = json.loads((source / f"{ss}.json").read_text(encoding="utf-8")) if (source / f"{ss}.json").is_file() else {}
                if data.get("points"):
                    row["heatmap"] = {
                        "tournament_id": data.get("tournament_id"),
                        "season_id": data.get("season_id"),
                        "scope": data.get("scope") or "overall",
                        "competition": atual.get("competition") or liga,
                        "points": data["points"],
                        "point_count": len(data["points"]),
                        "image_url": None,
                    }
                else:
                    row.pop("heatmap", None)
            elif atual and str(atual.get("sofascore_player_id") or "") in stamped:
                row.pop("heatmap", None)
            com += bool(row.get("heatmap"))
            sem += not row.get("heatmap")
        f.write_text(dumps_json(doc), encoding="utf-8")
    print(f"  {liga} {ano}: mapa de calor pelo id -> {com} com, {sem} sem")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano", default="2025")
    ap.add_argument("--ligas", nargs="+", default=list(FONTES))
    ap.add_argument("--stage", action="store_true", help="copia/junta as coletas do sofascore-download antes")
    ap.add_argument("--pos", action="store_true", help="só o pós-build: carimbo SofaScore + mapa pelo id + identidade")
    args = ap.parse_args()
    if args.pos:
        import subprocess
        py = sys.executable
        prontas = [l for l in args.ligas if (ROOT / "data" / l / "seasons" / args.ano / "meta.json").is_file()]
        for liga in prontas:
            subprocess.run([py, str(SCRIPTS / "stamp_sofascore_ids.py"), "--only", liga], check=True)
            heatmaps_by_ss(liga, args.ano)
        for script in ("latam/build_latam_people.py", "build_athlete_registry.py", "apply_athlete_ids.py"):
            subprocess.run([py, str(SCRIPTS / script)], check=script != "apply_athlete_ids.py")
        return
    for liga in args.ligas:
        print(f"\n##### {liga} {args.ano}")
        if args.stage and not stage(liga, args.ano):
            continue
        build(liga, args.ano)


if __name__ == "__main__":
    main()
