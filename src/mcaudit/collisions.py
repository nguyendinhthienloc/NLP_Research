"""Collision detection (protocol: Definitions > Collision)."""
from __future__ import annotations

import itertools
import re
import unicodedata

import pandas as pd


def normalize(text: str) -> str:
    """Secondary definition: Unicode NFC, lowercase, collapsed whitespace."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip().lower()


def flag_collisions(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (set, source_index) with collision flags and the colliding level pairs.

    Primary = byte-identical texts at 2+ levels. Also flags which individual items share their
    text with another level of the same reference (used by the row-drop sensitivity variant).
    """
    out = []
    for (s, ref), g in df.groupby(["set", "source_index"], sort=False):
        texts = dict(zip(g["level"], g["prediction"]))
        norm = {lv: normalize(t) for lv, t in texts.items()}
        pairs = [f"{a}={b}" for a, b in itertools.combinations(sorted(texts), 2) if texts[a] == texts[b]]
        pairs_norm = [f"{a}={b}" for a, b in itertools.combinations(sorted(norm), 2) if norm[a] == norm[b]]
        dup_levels = sorted({int(x) for p in pairs for x in p.split("=")})
        out.append(
            {
                "set": s,
                "source_index": ref,
                "collision": bool(pairs),
                "collision_norm": bool(pairs_norm),
                "pairs": ";".join(pairs),
                "dup_levels": ";".join(map(str, dup_levels)),
                "level0_equals_reference": texts[0] == g["reference"].iloc[0],
            }
        )
    return pd.DataFrame(out)


def item_is_duplicated(df: pd.DataFrame) -> pd.Series:
    """Boolean per item: its text equals another level's text for the same reference."""
    counts = df.groupby(["set", "source_index", "prediction"])["level"].transform("size")
    return counts > 1
