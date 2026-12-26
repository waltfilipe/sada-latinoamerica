#!/usr/bin/env python3
"""Jogo a jogo do Transfermarkt onde o SofaScore não tem estatística por atleta.

Rode DEPOIS de apply_match_ratings.py (ele reescreve data/match-ratings das ligas processadas):
  python scripts/latam/tm_match_logs.py --ano 2024 --alvo ecu-segunda:EC2L --alvo par-primera:PR1A

Só entram jogos das competições do alvo no ano pedido:
  - atleta com sofascore_id na linha: os jogos vão para data/match-ratings/{ss}.json, marcados
    com src="tm" (sem nota/função); a data que o SofaScore já tem (±1 dia) não é repetida;
  - sem sofascore_id: data/match-logs/{tm}.json, com os mesmos campos de build_match_logs.py.
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import build_match_logs as tm  # noqa: E402

RATINGS = ROOT / "data" / "match-ratings"
CACHE = tm.RAW_DIR


def write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def performance(tm_id: str) -> list[dict] | None:
    cached = CACHE / f"{tm_id}.json"
    if cached.is_file():
        return tm.load_json(cached, [])
    perf = tm.fetch_performance(tm_id)
    if perf is not None:
        write(cached, perf)
    return perf


def as_sofascore(game: dict, league: str, year: str) -> dict:
    """Formato de data/match-ratings (placar mandante-visitante, reserva em sub/bench)."""
    sc = game.get("sc")
    if sc and game["v"] == "a":
        sc = "-".join(reversed(sc.split("-")))
    out = {"d": game["d"], "lg": league, "season": year, "rd": game.get("rd"), "opp": game.get("opp"),
           "v": game["v"], "sc": sc, "src": "tm"}
    if game["st"] == "in squad":
        out["bench"] = 1
    else:
        out.update({"min": game.get("min"), "sub": None if game.get("xi") else 1, "in": game.get("in"), "out": game.get("out")})
        out.update({key: game.get(key) or None for key in ("g", "a", "yc", "rc", "yrc")})
    return {key: value for key, value in out.items() if value is not None}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ano", required=True)
    ap.add_argument("--alvo", action="append", required=True, help="liga:COD[,COD]")
    ap.add_argument("--so-sem-ss", action="store_true", help="só atletas sem sofascore_id")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()

    clubs = tm.load_json(tm.CLUBS_FILE, {})
    names = tm.load_json(tm.COMPS_FILE, {})
    for alvo in args.alvo:
        league, codes = alvo.split(":")
        comps = set(codes.split(","))
        rows = json.loads((ROOT / "data" / league / "seasons" / args.ano / "players.json").read_text(encoding="utf-8"))["players"]
        rows = [r for r in rows if (r.get("transfermarkt") or {}).get("id")
                and not (args.so_sem_ss and r.get("sofascore_id"))]
        ids = sorted({str(r["transfermarkt"]["id"]) for r in rows})
        with ThreadPoolExecutor(args.workers) as pool:
            perf = dict(zip(ids, pool.map(performance, ids)))
        games: dict[str, list[dict]] = {}
        for tid, raw in perf.items():
            found = [g for g in map(tm.compact_game, raw or []) if g and g["d"][:4] == args.ano
                     and g["cid"] in comps and g["st"] in ("played", "in squad")]
            games[tid] = sorted(found, key=lambda g: g["d"])
        missing = sorted({g["oid"] for gs in games.values() for g in gs if g.get("oid")} - clubs.keys())
        for i in range(0, len(missing), 25):
            data = tm.api_get("/clubs?" + "&".join(f"ids[]={c}" for c in missing[i:i + 25]))
            clubs.update({str(c.get("id")): (c.get("baseDetails") or {}).get("shortName") or c.get("name") or "" for c in data or []})
        for code in comps - names.keys():
            info = tm.api_get(f"/competition/{code}") or {}
            names[code] = info.get("shortName") or info.get("name") or code

        via_ss = via_tm = added = 0
        for row in rows:
            tid = str(row["transfermarkt"]["id"])
            found = [{**g, "opp": clubs.get(g.get("oid") or "")} for g in games[tid]]
            if not found:
                continue
            ss = str(row.get("sofascore_id") or "")
            if ss:
                path = RATINGS / f"{ss}.json"
                blob = tm.load_json(path, {"ss_id": ss, "games": []})
                keep = [g for g in blob["games"] if not (g.get("src") == "tm" and g.get("lg") == league and g.get("season") == args.ano)]
                days = [date.fromisoformat(g["d"]) for g in keep if g.get("lg") == league and g.get("d")]
                new = [as_sofascore(g, league, args.ano) for g in found
                       if all(abs((date.fromisoformat(g["d"]) - d).days) > 1 for d in days)]
                blob["games"] = sorted(keep + new, key=lambda g: (g.get("d") or "", g.get("ev") or 0))
                write(path, blob)
                via_ss += 1
                added += len(new)
            else:
                path = tm.LOGS_DIR / f"{tid}.json"
                blob = tm.load_json(path, {"tm_id": tid, "fetched_at": 0, "games": []})
                keep = [g for g in blob["games"] if not (g.get("cid") in comps and g["d"][:4] == args.ano)]
                new = [{k: v for k, v in {**g, "comp": names.get(g["cid"]), "season": None, "oid": None}.items() if v not in (None, 0)} for g in found]
                blob["games"] = sorted(keep + new, key=lambda g: g["d"])
                write(path, blob)
                via_tm += 1
                added += len(new)
        print(f"[{league} {args.ano}] {len(ids)} com TM · {sum(v is None for v in perf.values())} falhas · "
              f"{via_ss} pelo id SofaScore · {via_tm} pelo id TM · {added} jogos")
    write(tm.CLUBS_FILE, clubs)
    write(tm.COMPS_FILE, names)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
