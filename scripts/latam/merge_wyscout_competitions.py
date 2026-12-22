#!/usr/bin/env python3
"""Soma duas exportações Wyscout do mesmo ano (ex.: Copa de la Liga + LPF 2024).

O loader fica com uma linha por atleta+clube; quando o ano da liga vem em
competições separadas, as linhas precisam ser somadas antes:

- totais (minutos, gols, cartões…): soma;
- colunas /90 e ajustadas à posse: média ponderada pelos minutos;
- colunas %: média ponderada pelo volume da própria ação (duelos, passes…);
- comprimento de passe: ponderado pelos passes;
- posição, clube do período e bio: da competição com mais minutos.

As exportações têm de ser do mesmo dia: o atleta casa por nome + clube atual +
idade + altura + naturalidade (ou clube do período). Chave repetida não é somada.

  python scripts/latam/merge_wyscout_competitions.py --out wyscout/2024/arg-primera-pt1.xlsx \\
      --comp wyscout/2024/fonte-arg-copa-liga-pt*.xlsx --comp wyscout/2024/fonte-arg-lpf-pt*.xlsx
"""
from __future__ import annotations

import argparse
import glob

import pandas as pd

MIN = "Minutos jogados:"
PERIOD = "Equipa dentro de um período de tempo seleccionado"
KEY = ["Jogador", "Equipa", "Idade", "Altura", "Naturalidade"]
BIO_FIXA = ["Jogador", "Altura", "Peso", "Naturalidade", "Pé", "Contrato termina"]
TOTAIS = [
    "Partidas jogadas", MIN, "Golos", "Golos esperados", "Assistências", "Assistências esperadas",
    "Cartões amarelos", "Cartões vermelhos", "Golos sem ser por penálti", "Golos de cabeça", "Remate",
    "Golos sofridos", "Remates sofridos", "Jogos sem sofrer golos", "Golos sofridos esperados ",
    "Golos expectáveis defendidos", "Penaltis marcados",
]
# peso das colunas que não seguem a regra "a % usa a coluna /90 imediatamente anterior"
PESO = {
    "Remates à baliza, %": "Remates/90",
    "Golos marcados, %": "Remates/90",
    "Comprimento médio de passes, m": "Passes/90",
    "Comprimento médio de passes longos, m": "Passes longos/90",
    "Defesas, %": "Remates sofridos/90",
    "Conversão de penaltis, %": "Penaltis marcados",
}
BIO = {"Jogador", "Equipa", PERIOD, "Posição", "Idade", "Valor de mercado", "Contrato termina", "Naturalidade",
       "País de nacionalidade", "Pé", "Altura", "Peso", "Emprestado"}


def load(pattern: str) -> pd.DataFrame:
    df = pd.concat([pd.read_excel(p) for p in sorted(glob.glob(pattern))], ignore_index=True)
    # pt1/pt2 se sobrepõem no corte de 500 linhas
    return df.drop_duplicates(KEY + [PERIOD, MIN]).reset_index(drop=True)


def chave(df: pd.DataFrame, cols: list[str]) -> pd.Series:
    def texto(v) -> str:
        if pd.isna(v):
            return ""
        return str(int(v)) if isinstance(v, (int, float)) else str(v).strip()  # 35 e 35.0 são iguais

    return df[cols].apply(lambda r: "|".join(map(texto, r)), axis=1)


def merge_rows(a: pd.Series, b: pd.Series, columns: list[str]) -> pd.Series:
    if (b[MIN] or 0) > (a[MIN] or 0):
        a, b = b, a
    out = a.copy()
    ma, mb = float(a[MIN] or 0), float(b[MIN] or 0)
    for i, col in enumerate(columns):
        if col in BIO:
            if pd.isna(out[col]):
                out[col] = b[col]
            continue
        va, vb = (0.0 if pd.isna(r[col]) else float(r[col]) for r in (a, b))
        if col in TOTAIS:
            out[col] = va + vb
            continue
        wa, wb = ma, mb
        ref = PESO.get(col) or (columns[i - 1] if col.endswith("%") else None)
        if ref:
            na, nb = (0.0 if pd.isna(r[ref]) else float(r[ref]) for r in (a, b))
            wa, wb = (na, nb) if ref in TOTAIS else (na * ma, nb * mb)
        out[col] = round((va * wa + vb * wb) / (wa + wb), 3) if wa + wb else va
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--comp", action="append", required=True, help="glob das partes de uma competição (2×)")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    if len(args.comp) != 2:
        raise SystemExit("Passe --comp duas vezes.")
    x, y = (load(p) for p in args.comp)
    columns = list(x.columns)
    if columns != list(y.columns):
        raise SystemExit("As exportações têm colunas diferentes.")
    pares: dict[int, int] = {}
    # clube atual; depois clube do período (o "Equipa" às vezes difere entre exportações);
    # por fim os mesmos dois sem a idade, aceitando 1 ano de diferença
    por_clube = ["Jogador", PERIOD, "Idade", "Altura", "Naturalidade"]
    sem_idade = [[c for c in cols if c != "Idade"] for cols in (KEY, por_clube)]
    # último: mesmo clube atual e do período (altura às vezes muda 1–2 cm entre exportações)
    for cols in (KEY, por_clube, *sem_idade, ["Jogador", "Equipa", PERIOD, "Naturalidade"], BIO_FIXA):
        rx, ry = x.drop(index=list(pares)), y.drop(index=list(pares.values()))
        if cols is BIO_FIXA:  # quem trocou de clube entre as competições: só com a bio preenchida
            rx, ry = (d[(d["Altura"] > 0) & (d["Peso"] > 0) & d["Contrato termina"].notna()] for d in (rx, ry))
        kx, ky = chave(rx, cols), chave(ry, cols)
        repetidas = set(kx[kx.duplicated()]) | set(ky[ky.duplicated()])
        pos_y = {k: j for j, k in ky.items() if k not in repetidas}
        for i, k in kx.items():
            if k in pos_y and k not in repetidas:
                idades = pd.to_numeric(pd.Series([x.at[i, "Idade"], y.at[pos_y[k], "Idade"]]), errors="coerce")
                if not abs(idades[0] - idades[1]) > 1:
                    pares[i] = pos_y[k]
    usados = set(pares.values())
    rows = [merge_rows(x.loc[i], y.loc[pares[i]], columns) if i in pares else x.loc[i] for i in x.index]
    rows += [y.loc[j] for j in y.index if j not in usados]
    out = pd.DataFrame(rows, columns=columns).sort_values(MIN, ascending=False)
    out.to_excel(args.out, index=False, sheet_name="Search results")
    print(f"{len(x)} + {len(y)} linhas -> {len(out)} atletas ({len(usados)} nas duas); "
          f"minutos {x[MIN].sum() + y[MIN].sum():.0f} -> {out[MIN].sum():.0f}")


if __name__ == "__main__":
    main()
