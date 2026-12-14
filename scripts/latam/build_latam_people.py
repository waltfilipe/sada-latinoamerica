"""Identidade das ligas LatAm: substitui os passos 1–2 da cadeia do Brasil.

No SADA Brasil, `persons.json`/`people.json` saem do grafo das Séries A/B/C
(build_cross_season_projection + build_people). Aqui todas as ligas são
"fora do grafo", então este script monta as pessoas direto das linhas, pelas
âncoras carimbadas:

- id SofaScore (`sofascore_id`, stamp_sofascore_ids.py) — âncora principal;
- tm_id do bloco `transfermarkt` — junta linhas sem id SofaScore ou com o
  mesmo atleta em duas ligas;
- linha duplicada no Wyscout (mesmo clube, âncoras compatíveis) junta;
- sem âncora: a linha vira pessoa própria (`row:{liga}/{temp}/{player_id}`).

Duas linhas só se juntam se o ano de nascimento for compatível (±1) e não
forem da mesma liga+temporada (mesma âncora 2× na liga = homônimo/colisão:
nenhuma das duas usa a âncora para juntar). `merge_people` e `row_athlete`
de `identity-overrides.json` continuam valendo nos passos seguintes.

Saída: data/cross-season/persons.json (liga → temporada → player_id →
person_key) e people.json (person_key → nome, nascimento, tm, âncoras
SofaScore, clubes, linhas). Depois: build_athlete_registry.py →
apply_athlete_ids.py.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from engine.json_util import dumps_json  # noqa: E402

DATA = ROOT / "data"
XS = DATA / "cross-season"
CATALOG = ROOT / "scripts" / "latam" / "competitions.json"


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def league_dirs() -> list[tuple[str, str, Path]]:
    catalog = load_json(CATALOG, {})
    out: list[tuple[str, str, Path]] = []
    for league in sorted(k for k in catalog if not k.startswith("_")):
        root = DATA / league
        if (root / "players.json").exists():
            season = str(load_json(root / "meta.json", {}).get("season") or catalog[league].get("season") or "2026")
            out.append((league, season, root))
        seasons = root / "seasons"
        if seasons.is_dir():
            for child in sorted(seasons.iterdir()):
                if (child / "players.json").exists():
                    out.append((league, child.name, child))
    return out


class UnionFind:
    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def find(self, x: str) -> str:
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def main() -> int:
    rows: dict[str, dict] = {}  # rk -> info
    for league, season, directory in league_dirs():
        payload = load_json(directory / "players.json", {})
        for row in payload.get("players", []):
            if not isinstance(row, dict) or not row.get("player_id"):
                continue
            tm = row.get("transfermarkt") or {}
            rk = f"{league}/{season}/{row['player_id']}"
            rows[rk] = {
                "league": league,
                "season": season,
                "player_id": row["player_id"],
                "name": row.get("name"),
                "full_name": row.get("full_name"),
                "birth_year": row.get("birth_year"),
                "club": row.get("club"),
                "minutes": row.get("minutes") or 0,
                "ss": str(row.get("sofascore_id") or "") or None,
                "tm": str(tm.get("id") or "") or None,
                "photo": tm.get("photo"),
                "profile_url": tm.get("profile_url"),
            }

    # âncora repetida na mesma liga+temporada = colisão: não junta por ela
    # — exceto a linha duplicada do próprio Wyscout (mesmo clube, no máximo um
    # id SofaScore e um tm entre elas, nascimento compatível): é o mesmo atleta
    dup: set[tuple[str, str, str]] = set()
    for kind in ("ss", "tm"):
        seen: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
        for r in rows.values():
            if r[kind]:
                seen[(r["league"], r["season"], r[kind])].append(r)
        for (lg, s, a), members in seen.items():
            if len(members) < 2:
                continue
            births = {int(m["birth_year"]) for m in members if m["birth_year"]}
            same_player = (
                len({m["club"] for m in members}) == 1
                and len({m["ss"] for m in members if m["ss"]}) <= 1
                and len({m["tm"] for m in members if m["tm"]}) <= 1
                and (not births or max(births) - min(births) <= 1)
            )
            if not same_player:
                dup.add((kind, f"{lg}/{s}", a))

    def usable(kind: str, r: dict) -> bool:
        return bool(r[kind]) and (kind, f"{r['league']}/{r['season']}", r[kind]) not in dup

    uf = UnionFind()
    collisions = 0
    for kind in ("ss", "tm"):
        by_anchor: dict[str, list[str]] = defaultdict(list)
        for rk, r in rows.items():
            uf.find(rk)
            if usable(kind, r):
                by_anchor[r[kind]].append(rk)
        for members in by_anchor.values():
            head = members[0]
            for other in members[1:]:
                a, b = rows[head]["birth_year"], rows[other]["birth_year"]
                if a and b and abs(int(a) - int(b)) > 1:
                    collisions += 1
                    continue
                uf.union(head, other)

    groups: dict[str, list[str]] = defaultdict(list)
    for rk in rows:
        groups[uf.find(rk)].append(rk)

    persons: dict[str, dict[str, dict[str, str]]] = {}
    people: dict[str, dict] = {}
    for members in groups.values():
        members.sort(key=lambda k: (rows[k]["season"], -rows[k]["minutes"]))
        recs = [rows[k] for k in members]
        ss_ids = Counter(r["ss"] for r in recs if usable("ss", r))
        tm_ids = Counter(r["tm"] for r in recs if usable("tm", r))
        if ss_ids:
            pkey = f"ss:{ss_ids.most_common(1)[0][0]}"
        elif tm_ids:
            pkey = f"tm:{tm_ids.most_common(1)[0][0]}"
        else:
            pkey = f"row:{members[0]}"
        # linha mais recente e com mais minutos manda no nome/nascimento
        head = max(recs, key=lambda r: (r["season"], r["minutes"]))
        tm_id = tm_ids.most_common(1)[0][0] if len(tm_ids) == 1 else None
        clubs: list[str] = []
        for r in recs:
            if r["club"] and r["club"] not in clubs:
                clubs.append(r["club"])
        photo = next((r["photo"] for r in recs if tm_id and r["tm"] == tm_id and r["photo"]), None)
        profile_url = next((r["profile_url"] for r in recs if tm_id and r["tm"] == tm_id and r["profile_url"]), None)
        people[pkey] = {
            "name": head["full_name"] or head["name"],
            "birth_year": head["birth_year"],
            "tm_id": tm_id,
            "tm_source": "latam-row" if tm_id else None,
            "photo": photo,
            "profile_url": profile_url,
            "clubs": clubs,
            "sofascore": {
                f"{r['league']}/{r['season']}": r["ss"] for r in recs if usable("ss", r)
            },
            "rows": [
                {"league": r["league"], "season": r["season"], "player_id": r["player_id"], "club": r["club"]}
                for r in recs
            ],
        }
        for r in recs:
            persons.setdefault(r["league"], {}).setdefault(r["season"], {})[r["player_id"]] = pkey

    XS.mkdir(parents=True, exist_ok=True)
    (XS / "persons.json").write_text(dumps_json(persons), encoding="utf-8")
    (XS / "people.json").write_text(dumps_json(dict(sorted(people.items()))), encoding="utf-8")

    multi = sum(1 for p in people.values() if len(p["rows"]) > 1)
    kinds = Counter(k.split(":", 1)[0] for k in people)
    print(
        f"people.json: {len(people)} pessoas de {len(rows)} linhas "
        f"(ss {kinds['ss']} · tm {kinds['tm']} · sem âncora {kinds['row']}); "
        f"{multi} com 2+ linhas; {len(dup)} âncoras repetidas na mesma liga; "
        f"{collisions} junções vetadas pelo nascimento"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
