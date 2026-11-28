"""E1 steps 1-2: load MOCHA validation (synthetic + human), check structure, flag collisions,
and write the unique texts that every metric runner scores.

Run: uv run --project envs/eval-torch python -I scripts/e1_prepare.py
"""
from __future__ import annotations

import sys

import pandas as pd
import yaml

from mcaudit import collisions, mocha
from mcaudit.paths import CONFIGS, RESULTS
from mcaudit.store import E1_DIR, text_id


def main() -> int:
    cfg = yaml.safe_load((CONFIGS / "e1.yaml").read_text(encoding="utf-8"))
    out = RESULTS / "e1"
    out.mkdir(parents=True, exist_ok=True)
    E1_DIR.mkdir(parents=True, exist_ok=True)

    syn = mocha.load_synthetic(cfg["split"])          # asserts 6 levels per reference
    hum = mocha.load_human_dev()
    print(f"synthetic rows {len(syn):,} ({syn['set'].nunique()} sets), human candidates {len(hum):,}, "
          f"human units {hum['unit'].nunique():,}")

    # Step 2: collisions, checked against the verified rates
    col = collisions.flag_collisions(syn)
    col.to_csv(out / "collisions.csv", index=False)
    rates = (col.groupby("set")
                .agg(n_refs=("source_index", "size"), collision_rate=("collision", "mean"),
                     collision_rate_norm=("collision_norm", "mean"),
                     level0_equals_reference=("level0_equals_reference", "mean"))
                .reset_index())
    rates["expected"] = rates["set"].map(cfg["expected_collision_rate"])
    rates["label"] = rates["set"].map(mocha.SET_LABEL)
    rates.to_csv(out / "collision_rates.csv", index=False)
    print(rates.round(4).to_string(index=False))
    bad = rates[(rates["collision_rate"].round(3) - rates["expected"]).abs() > 0.0005]
    if not bad.empty:
        print("STOP: collision rates differ from the verified table (protocol E1 step 2)")
        return 1

    pair_counts = (col.assign(pair=col["pairs"].str.split(";")).explode("pair")
                      .query("pair != ''").groupby(["set", "pair"]).size().rename("refs").reset_index())
    pair_counts.to_csv(out / "collision_pairs.csv", index=False)

    syn["duplicated_item"] = collisions.item_is_duplicated(syn)
    syn = syn.merge(col[["set", "source_index", "collision"]], on=["set", "source_index"])
    for df in (syn, hum):
        df["text_id"] = [text_id(r, p, s) for r, p, s in zip(df["reference"], df["prediction"], df["input"])]
    syn.to_parquet(E1_DIR / "synthetic.parquet", index=False)
    hum.to_parquet(E1_DIR / "human.parquet", index=False)

    texts = (pd.concat([syn, hum])[["text_id", "reference", "prediction", "input"]]
               .drop_duplicates("text_id").reset_index(drop=True))
    texts.to_parquet(E1_DIR / "texts.parquet", index=False)
    print(f"unique texts to score: {len(texts):,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
