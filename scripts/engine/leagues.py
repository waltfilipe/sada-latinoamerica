"""Configuração das ligas do SADA LatAm para o pipeline de dados.

Convenção de arquivos por liga (id = LeagueId do site, ex.: ``arg-primera``):

- Wyscout: ``wyscout/<ano>/<id>-pt1.xlsx`` (+ ``-pt2``, ``-pt3``… quando a
  exportação passa do limite de 500 linhas). Aba ``Search results``.
- SofaScore (``scripts/latam/collect_league.py``):
  ``sofascore/<id>/<ano>/defensive.csv`` e ``sofascore/<id>/<ano>/heatmaps/{ss_id}.json``.

Os ids SofaScore/Transfermarkt de cada liga ficam em ``scripts/latam/competitions.json``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict


class LeagueConfig(TypedDict):
    id: str
    label: str
    season: str
    xlsx: list[Path]
    defensive_csv: Path
    heatmaps: bool
    heatmaps_dir: Path | None
    physical_run: bool
    run_csv: Path | None


ROOT = Path(__file__).resolve().parents[2]
CATALOG_PATH = ROOT / "scripts" / "latam" / "competitions.json"


def _xlsx_parts(prefix: str, season: str) -> list[Path]:
    folder = ROOT / "wyscout" / season
    parts = sorted(
        folder.glob(f"{prefix}-pt*.xlsx"),
        key=lambda p: int("".join(ch for ch in p.stem.rsplit("-pt", 1)[-1] if ch.isdigit()) or 0),
    )
    # Sem arquivo ainda: devolve o pt1 esperado para a mensagem de erro do loader.
    return parts or [folder / f"{prefix}-pt1.xlsx"]


def sofascore_dir(league_id: str, season: str) -> Path:
    return ROOT / "sofascore" / league_id / season


def _league(league_id: str, entry: dict) -> LeagueConfig:
    season = str(entry.get("season") or "2026")
    ss = sofascore_dir(league_id, season)
    return {
        "id": league_id,
        "label": str(entry.get("label") or league_id),
        "season": season,
        "xlsx": _xlsx_parts(str(entry.get("wyscout_prefix") or league_id), season),
        "defensive_csv": ss / "defensive.csv",
        "heatmaps": True,
        "heatmaps_dir": ss / "heatmaps",
        "physical_run": False,
        "run_csv": None,
    }


def load_catalog() -> dict[str, dict]:
    raw = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    return {key: value for key, value in raw.items() if not key.startswith("_")}


LEAGUES: dict[str, LeagueConfig] = {
    league_id: _league(league_id, entry) for league_id, entry in load_catalog().items()
}
