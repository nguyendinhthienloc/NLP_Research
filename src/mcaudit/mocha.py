"""Loaders for the baseline's MOCHA synthetic sets and the original MOCHA human judgments.

Files are read straight from the downloaded archives (no extraction), so nothing from the
downloads is ever placed next to code or imported.
"""
from __future__ import annotations

import json
import tarfile
import zipfile

import pandas as pd

from .paths import BASELINE_ZIP_DIR, MOCHA_TAR

# (file stem, short label used in tables and on slides)
SETS: list[tuple[str, str]] = [
    ("llama4scout_few_shot", "Llama 4 Scout, few-shot"),
    ("llama4scout_zero_shot", "Llama 4 Scout, zero-shot"),
    ("llama70b_few_shot", "Llama 3.3 70B, few-shot"),
    ("llama70b_zero_shot", "Llama 3.3 70B, zero-shot"),
    ("qwen3_30b_few_shot", "Qwen 3 30B, few-shot"),
    ("qwen3_30b_zero_shot", "Qwen 3 30B, zero-shot"),
]
SET_LABEL = dict(SETS)


def load_synthetic(split: str = "validation") -> pd.DataFrame:
    """All 6 synthetic sets for one MOCHA split, one row per (set, reference, level)."""
    rows = []
    with zipfile.ZipFile(BASELINE_ZIP_DIR / "mocha.zip") as z:
        for stem, _ in SETS:
            name = f"mocha/dataset_mocha_{split}_{stem}.jsonl"
            for line in z.read(name).decode("utf-8").splitlines():
                d = json.loads(line)
                rows.append(
                    {
                        "set": stem,
                        "source_index": int(d["extra"]["source_index"]),
                        "level": int(d["extra"]["damage_level"]),
                        "reference": d["reference"],
                        "prediction": d["prediction"] or "",
                        "input": d["input"],
                        "context": d["context"],
                    }
                )
    df = pd.DataFrame(rows)
    _check_synthetic(df)
    return df


def _check_synthetic(df: pd.DataFrame) -> None:
    """Protocol E1 step 1: 6 levels per reference, each exactly once, no missing sets."""
    for stem, _ in SETS:
        s = df[df["set"] == stem]
        assert len(s) > 0, f"missing set {stem}"
        per_ref = s.groupby("source_index")["level"].apply(lambda x: sorted(x.tolist()))
        bad = per_ref[per_ref.apply(lambda v: v != [0, 1, 2, 3, 4, 5])]
        assert bad.empty, f"{stem}: {len(bad)} references without exactly levels 0-5"


def load_human_dev() -> pd.DataFrame:
    """MOCHA validation (dev.json) candidates with human scores, one row per candidate."""
    with tarfile.open(MOCHA_TAR) as t:
        member = next(m for m in t.getmembers() if m.name.endswith("mocha/dev.json"))
        raw = json.load(t.extractfile(member))
    rows = []
    for constituent, items in raw.items():
        for cand_id, it in items.items():
            rows.append(
                {
                    "constituent": constituent,
                    "cand_id": cand_id,
                    "reference": it["reference"],
                    "prediction": it["candidate"],
                    "input": it["question"],
                    "context": it["context"],
                    "score": float(it["score"]),
                }
            )
    df = pd.DataFrame(rows)
    # Human-side resampling unit for the bootstrap: one unique (reference, question, context).
    key = df["reference"] + "\x1f" + df["input"] + "\x1f" + df["context"]
    df["unit"] = pd.factorize(key)[0]
    return df
