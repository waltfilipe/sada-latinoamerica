"""
Completa o Transfermarkt das ligas LatAm pelo elenco do clube, liga a liga.

Por que existe: o primeiro enriquecimento resolveu clubes por busca global e
num diretório vazio — "Club Atlético Güemes" caiu no Güemes II (elenco vazio),
"Racing" do Uruguai no Racing Santander, "Nacional" no SC Internacional, e o
Chile ficou sem nenhum código de competição. Os atletas desses clubes ficaram
sem TM mesmo com perfil existente (ex.: S. Sala, Güemes → santiago-sala/841188).

Agora cada liga procura clubes só no diretório das próprias competições TM
(`transfermarkt.codes` em scripts/latam/competitions.json), sem times B/reservas,
e casa o atleta no elenco por nome (curto ou completo), ano de nascimento e
altura. Só preenche linhas sem `transfermarkt.id`; nunca troca um TM existente.

Uso (no PC, com acesso ao Transfermarkt):
    python scripts/latam/backfill_tm_latam.py --dry-run          # todas as ligas, só relatório
    python scripts/latam/backfill_tm_latam.py --league arg-nacional
    python scripts/latam/backfill_tm_latam.py                    # grava todas
Depois: build_latam_people.py → build_athlete_registry.py → apply_athlete_ids.py.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from engine.transfermarkt import (  # noqa: E402
    DEFAULT_SEASON,
    _scrape_profile,
    build_club_directory,
    league_tm_codes,
    load_club_cache,
    _name_similarity,
    match_player_in_squad,
    resolve_club_squad,
    save_club_cache,
)

DATA_DIR = ROOT / "data"
CATALOG = json.loads((ROOT / "scripts" / "latam" / "competitions.json").read_text(encoding="utf-8"))


def _rows(payload):
    return payload["players"] if isinstance(payload, dict) else payload


def _dump(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def _birth_year(row: dict) -> int | None:
    bd = row.get("birth_date")
    if bd and str(bd)[:4].isdigit():
        return int(str(bd)[:4])
    return row.get("birth_year")


def _has_tm(row: dict) -> bool:
    return bool((row.get("transfermarkt") or {}).get("id"))


def _match(row: dict, squad: list[dict]) -> dict | None:
    """Casa pelo nome curto do Wyscout e, se houver, pelo nome completo SofaScore."""
    base = {"birth_year": _birth_year(row), "height": row.get("height")}
    best = None
    for name in dict.fromkeys(n for n in (row.get("name"), row.get("full_name")) if n):
        # 85: inicial diferente só passa se o nome de passaporte confirmar
        hit = match_player_in_squad({**base, "name": name}, squad, min_score=85.0)
        if not hit:
            continue
        # apelido de uma palavra ("José") só vale contra o nome de uso do TM,
        # nunca só pelo passaporte (qualquer José do elenco serviria)
        if len(name.split()) == 1 and _name_similarity(name, hit["name"]) < 85:
            continue
        if best is None or hit["match_score"] > best["match_score"]:
            best = hit
    return best


def _merge_block(old: dict | None, profile: dict) -> dict:
    old = old or {}
    block = dict(profile)
    # a foto SofaScore já escolhida pelo cartão canônico continua valendo
    if old.get("photo"):
        block["photo"] = old["photo"]
    return block


ANO: str | None = None  # --ano: temporada passada em data/<liga>/seasons/<ano>


def league_dir_of(league: str) -> Path:
    return DATA_DIR / league / "seasons" / ANO if ANO else DATA_DIR / league


def write_league(league: str, resolved: dict[str, dict]) -> None:
    league_dir = league_dir_of(league)
    for path in [league_dir / "players.json", *sorted(league_dir.glob("family-*.json"))]:
        payload = json.loads(path.read_text(encoding="utf-8"))
        touched = False
        for row in _rows(payload):
            if row.get("player_id") in resolved and not _has_tm(row):
                row["transfermarkt"] = _merge_block(row.get("transfermarkt"), resolved[row["player_id"]])
                touched = True
        if touched:
            _dump(path, payload)
    for player_id, profile in resolved.items():
        path = league_dir / "profiles" / f"{player_id}.json"
        if not path.exists():
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        if not _has_tm(payload):
            payload["transfermarkt"] = _merge_block(payload.get("transfermarkt"), profile)
            _dump(path, payload)


def run_league(league: str, args, club_cache: dict) -> tuple[int, int]:
    codes = league_tm_codes(league)
    if not codes:
        print(f"\n=== {league}: sem código TM em competitions.json — pulando")
        return 0, 0
    season = (CATALOG.get(league, {}).get("transfermarkt") or {}).get("season_id") or DEFAULT_SEASON
    if ANO:  # calendário sul-americano: ano N = temporada TM N-1
        season = int(ANO) - 1
    payload = json.loads((league_dir_of(league) / "players.json").read_text(encoding="utf-8"))
    missing = [r for r in _rows(payload) if not _has_tm(r)]
    directory = build_club_directory(club_cache, season=season, delay=args.delay, league=league)
    save_club_cache(club_cache)
    print(f"\n=== {league} ({', '.join(codes)}, temporada TM {season}): "
          f"{len(directory)} clubes no diretório · {len(missing)} atletas sem TM")
    if not directory:
        print("    [!] diretório vazio — confira o código TM da liga em competitions.json")
        return 0, len(missing)

    by_club: dict[str, list[dict]] = defaultdict(list)
    for row in missing:
        by_club[row["club"]].append(row)

    # 1) propostas por elenco
    proposals: list[tuple[dict, dict]] = []
    for club, roster in sorted(by_club.items(), key=lambda kv: -len(kv[1])):
        squad = resolve_club_squad(club, club_cache, season=season, delay=args.delay, league=league)
        save_club_cache(club_cache)
        if not squad:
            print(f"  [!] {club}: clube não encontrado no diretório da liga ({len(roster)} atletas)")
            continue
        hits = 0
        for row in roster:
            hit = _match(row, squad)
            if not hit:
                if args.verbose:
                    print(f"      · {row['name']:<26} sem correspondência")
                continue
            hits += 1
            proposals.append((row, hit))
        print(f"  [{club}] {hits}/{len(roster)} casados (elenco TM: {len(squad)})")

    # 2) um tm por atleta: tm já usado por outra linha da liga fica de fora, e
    #    duas linhas disputando o mesmo tm só passam com 4+ pontos de folga
    taken = {str(r["transfermarkt"]["id"]) for r in _rows(payload) if _has_tm(r)}
    by_tm: dict[str, list[tuple[dict, dict]]] = defaultdict(list)
    for row, hit in proposals:
        by_tm[str(hit["id"])].append((row, hit))
    accepted: list[tuple[dict, dict]] = []
    for tm_id, claims in by_tm.items():
        claims.sort(key=lambda c: -c[1]["match_score"])
        names = " / ".join(f"{r['name']} ({h['match_score']})" for r, h in claims)
        if tm_id in taken:
            print(f"      ✗ {claims[0][1]['name']}: tm {tm_id} já está em outra linha — {names}")
            continue
        if len(claims) > 1 and claims[0][1]["match_score"] - claims[1][1]["match_score"] < 4:
            print(f"      ✗ {claims[0][1]['name']}: disputado por {names}")
            continue
        accepted.append(claims[0])

    # 3) perfis
    resolved: dict[str, dict] = {}
    for row, hit in accepted:
        if args.verbose or args.dry_run:
            print(f"      ✓ {row['name']:<26} → {hit['name']}  ({hit['match_score']})")
        if args.dry_run:
            resolved[row["player_id"]] = {}
            continue
        try:
            profile = _scrape_profile(hit["path"])
        except Exception as error:  # noqa: BLE001
            print(f"      falha no perfil de {row['name']}: {error}")
            continue
        profile["matched_name"] = hit["name"]
        profile["match_score"] = hit["match_score"]
        profile["match_source"] = "latam-squad"
        resolved[row["player_id"]] = profile
    print(f"  → {len(resolved)} atletas com TM novo")

    if resolved and not args.dry_run:
        write_league(league, resolved)
    return len(resolved), len(missing)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--league", action="append", help="liga do catálogo (repetível); padrão: todas")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--delay", type=float, default=0.8)
    ap.add_argument("--ano", help="temporada passada (data/<liga>/seasons/<ano>), elencos TM daquele ano")
    args = ap.parse_args()
    global ANO, load_club_cache, save_club_cache
    if args.ano:
        ANO = args.ano
        cache_file = ROOT / "sofascore_cache" / f"tm-clubs-{ANO}.json"
        cache_file.parent.mkdir(exist_ok=True)

        def load_club_cache():  # noqa: F811 — cache separado: diretório/elencos do ano
            return json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.is_file() else {}

        def save_club_cache(cache):  # noqa: F811
            cache_file.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")

    leagues = args.league or [k for k in CATALOG if not k.startswith("_") and (league_dir_of(k) / "players.json").exists()]
    club_cache = load_club_cache()
    total = 0
    for league in leagues:
        found, _missing = run_league(league, args, club_cache)
        total += found
    save_club_cache(club_cache)
    if args.dry_run:
        print("\n(dry-run: nada gravado)")
    else:
        print(f"\n{total} atletas ganharam Transfermarkt. Agora rode:")
        print("  python scripts/latam/build_latam_people.py")
        print("  python scripts/build_athlete_registry.py")
        print("  python scripts/apply_athlete_ids.py")


if __name__ == "__main__":
    main()
