"""Align English Wyscout exports to the Portuguese column names used by the engine."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
COLUMNS_TEMPLATE = ROOT / "reference" / "wyscout-columns-pt.json"


def portuguese_column_template() -> list[str]:
    """Cabeçalho PT do preset de colunas do SADA (reference/wyscout-columns-pt.json)."""
    return list(json.loads(COLUMNS_TEMPLATE.read_text(encoding="utf-8"))["columns"])


def rename_english_wyscout_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Rename columns when the export uses English headers (same order as PT template)."""
    pt_cols = portuguese_column_template()
    en_cols = list(df.columns)
    if en_cols == pt_cols or (en_cols and en_cols[0] == "Jogador"):
        return df
    if len(en_cols) != len(pt_cols):
        raise ValueError(
            f"Wyscout column count mismatch: got {len(en_cols)}, expected {len(pt_cols)}"
        )
    if en_cols[0] in ("Player", "Jogador") and en_cols[0] != pt_cols[0]:
        rename = dict(zip(en_cols, pt_cols, strict=True))
        return df.rename(columns=rename)
    return df
