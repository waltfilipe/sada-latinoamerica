#!/usr/bin/env python3
"""Coleta SofaScore + build de uma liga do SADA LatAm, de ponta a ponta.

Rode na SUA máquina: o SofaScore bloqueia (Akamai, HTTP 403) acessos de
datacenter, então a coleta usa o seu Chrome via CDP, igual ao SADA Brasil.

  1. Abra o Chrome com depuração remota e entre em sofascore.com:
       chrome --remote-debugging-port=9222 --user-data-dir=%TEMP%/sada-cdp
  2. Coloque a exportação Wyscout em wyscout/2026/arg-primera-pt1.xlsx (+ pt2…)
  3. python -u scripts/latam/collect_league.py --league arg-primera

Etapas (cada uma pode ser pulada com --skip-<etapa>; todas são retomáveis):
  seasons    resolve as temporadas SofaScore do ano (Apertura + Clausura)
  defensive  stats defensivas/duelos por jogo → sofascore/<liga>/<ano>/defensive.csv
  heatmaps   mapa de calor da temporada por atleta → sofascore/<liga>/<ano>/heatmaps/
  build      scripts/build_site_data.py --league <liga> (Wyscout + SofaScore + Transfermarkt)
  stamp      scripts/stamp_sofascore_ids.py --only <liga> (id SofaScore nas linhas)
  photos     scripts/sync_sofascore_photos.py (fotos SofaScore em photos/)
             + scripts/latam/apply_heatmaps_by_ss.py (mapa de calor pelo id carimbado)
             + apply_discipline_to_site.py, apply_xprog.py, apply_pass_distance.py
  identity   scripts/latam/build_latam_people.py → build_athlete_registry.py →
             apply_athlete_ids.py (athlete_id + cartão canônico: nome + foto)

Os ids SofaScore/Transfermarkt de cada liga ficam em scripts/latam/competitions.json.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / "scripts"
CATALOG = SCRIPTS / "latam" / "competitions.json"
STEPS = ("seasons", "defensive", "heatmaps", "build", "stamp", "photos", "identity")


def log(msg: str) -> None:
    print(msg, flush=True)


def run(cmd: list[str], *, check: bool = True) -> int:
    log("\n$ " + " ".join(str(c) for c in cmd))
    code = subprocess.call([str(c) for c in cmd], cwd=ROOT)
    if check and code != 0:
        raise SystemExit(f"Falhou ({code}): {cmd[1] if len(cmd) > 1 else cmd[0]}")
    return code


def transport_args(args: argparse.Namespace) -> list[str]:
    out = ["--transport", args.transport]
    if args.transport == "cdp":
        out += ["--cdp-url", args.cdp_url]
    if args.cookies_file:
        out += ["--cookies-file", str(args.cookies_file)]
    return out


def resolve_seasons(entry: dict, year: str, args: argparse.Namespace) -> list[int]:
    """Temporadas SofaScore cujo nome/ano contém o ano pedido (pela mesma via do coletor)."""
    fixed = entry["sofascore"].get("season_ids")
    if fixed:
        return [int(s) for s in fixed]
    sys.path.insert(0, str(SCRIPTS))
    import fetch_defensive_league as fdl  # noqa: WPS433

    tid = int(entry["sofascore"]["unique_tournament_id"])
    path = f"unique-tournament/{tid}/seasons"
    if args.transport == "cdp":
        http = fdl.CdpSofascoreHttp(args.cdp_url, warmup_url=entry["sofascore"]["tournament_url"])
    elif args.transport == "cookies" and args.cookies_file:
        http = fdl.CookieCffiHttp(args.cookies_file)
    else:
        raise SystemExit(
            "Não consigo resolver a temporada com este transporte. Passe --season-id "
            "(número depois de #id: na URL da liga no sofascore.com) ou use --transport cdp."
        )
    try:
        data = http.get(path)
    finally:
        http.close()
    seasons = [s for s in data.get("seasons", []) if year in str(s.get("year", "")) or year in str(s.get("name", ""))]
    for s in seasons:
        log(f"  temporada SofaScore: {s.get('name')} · id {s.get('id')}")
    if not seasons:
        raise SystemExit(f"Nenhuma temporada {year} em {path}. Use --season-id.")
    return [int(s["id"]) for s in seasons]


def main() -> int:
    catalog = {k: v for k, v in json.loads(CATALOG.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--league", required=True, choices=sorted(catalog))
    ap.add_argument("--season-id", type=int, action="append", help="id(s) da temporada SofaScore (pula a resolução)")
    ap.add_argument("--transport", default="cdp", choices=("cdp", "playwright", "cookies", "curl"))
    ap.add_argument("--cdp-url", default="http://127.0.0.1:9222")
    ap.add_argument("--cookies-file", type=Path, default=None)
    ap.add_argument("--rate-limit", type=float, default=1.0, help="pausa entre chamadas (s); <1 s leva 403")
    ap.add_argument("--limit", type=int, default=None, help="só N jogos/atletas (teste)")
    ap.add_argument("--skip-transfermarkt", action="store_true")
    for step in STEPS:
        ap.add_argument(f"--skip-{step}", action="store_true")
    args = ap.parse_args()

    entry = catalog[args.league]
    year = str(entry.get("season") or "2026")
    out_dir = ROOT / "sofascore" / args.league / year
    out_dir.mkdir(parents=True, exist_ok=True)
    base_url = entry["sofascore"].get("tournament_url")
    if not base_url and not (args.skip_defensive and args.skip_heatmaps):
        raise SystemExit(
            f"{args.league}: torneio SofaScore ainda não cadastrado em scripts/latam/competitions.json "
            "(tournament_url / unique_tournament_id)."
        )
    py = sys.executable

    season_ids = args.season_id or ([] if args.skip_seasons else resolve_seasons(entry, year, args))
    defensive = out_dir / "defensive.csv"

    if not args.skip_defensive:
        if not season_ids:
            raise SystemExit("Sem temporada SofaScore: passe --season-id.")
        parts: list[Path] = []
        for sid in season_ids:
            part = out_dir / f"defensive-{sid}.csv"
            cmd = [py, "-u", SCRIPTS / "fetch_defensive_league.py", "--url", f"{base_url}#id:{sid}",
                   "--output", part, "--resume", "--rate-limit", str(args.rate_limit),
                   *transport_args(args)]
            if args.limit:
                cmd += ["--limit", str(args.limit)]
            run(cmd)
            parts.append(part)
        import pandas as pd  # noqa: WPS433

        frames = [pd.read_csv(p) for p in parts if p.is_file()]
        if frames:
            pd.concat(frames, ignore_index=True).to_csv(defensive, index=False)
            log(f"  {defensive.relative_to(ROOT)}: {sum(len(f) for f in frames)} linhas (jogador×jogo)")

    if not args.skip_heatmaps:
        for sid in season_ids:
            cmd = [py, "-u", SCRIPTS / "onlyheatmaps.py", "--url", f"{base_url}#id:{sid}",
                   "--csv", defensive, "--output-dir", out_dir / "heatmaps", "--resume",
                   "--rate-limit", str(args.rate_limit), "--warmup-url", base_url,
                   *transport_args(args)]
            if args.limit:
                cmd += ["--limit", str(args.limit)]
            run(cmd)

    if not args.skip_build:
        cmd = [py, SCRIPTS / "build_site_data.py", "--league", args.league]
        if args.skip_transfermarkt:
            cmd.append("--skip-transfermarkt")
        run(cmd)

    if not args.skip_stamp:
        run([py, SCRIPTS / "stamp_sofascore_ids.py", "--only", args.league])

    if not args.skip_photos:
        run([py, SCRIPTS / "sync_sofascore_photos.py"])

    if not args.skip_stamp:
        # o import do build casa mapa por nome; com o id carimbado, refaz pelo id
        run([py, SCRIPTS / "latam" / "apply_heatmaps_by_ss.py"])

    # blocos que o build não gera: disciplina (faltas/cartões), xProg e
    # distância média do passe (Raio-X do passe)
    run([py, SCRIPTS / "apply_discipline_to_site.py"])
    run([py, SCRIPTS / "apply_xprog.py"])
    run([py, SCRIPTS / "apply_pass_distance.py"])

    if not args.skip_identity:
        run([py, SCRIPTS / "latam" / "build_latam_people.py"])
        run([py, SCRIPTS / "build_athlete_registry.py"])
        run([py, SCRIPTS / "apply_athlete_ids.py"], check=False)

    log(f"\nPronto: data/{args.league}/ — confira com `npm run dev` e faça commit de data/, photos/ e public/heatmaps/.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
