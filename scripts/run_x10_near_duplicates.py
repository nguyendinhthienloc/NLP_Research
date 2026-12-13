"""Run X10: Near-duplicate rate audit at edit-ratio thresholds across all 48 baseline files
(MOCHA 6, CUS-QA 36, RoSE 6) + deterministic sample of 50 near-duplicate pairs for manual inspection.

Definition:
  For each reference r_i with 6 levels x_{i,0..5}, consider all 15 level pairs (a < b).
  Similarity s(a, b) = difflib.SequenceMatcher(None, x_{i,a}, x_{i,b}, autojunk=False).ratio() in [0, 1].
  Normalized edit distance d(a, b) = 1 - s(a, b).
  - Exact collision: x_{i,a} == x_{i,b} (s = 1.0, d = 0.0).
  - Strict near-duplicate at threshold tau (default tau = 0.90, i.e., edit distance <= 0.10):
      tau <= s(a, b) < 1.0 (and x_{i,a} != x_{i,b}).
  - Any-duplicate (exact OR near-duplicate) at threshold tau: s(a, b) >= tau.
  We report per-file rates at tau in {0.85, 0.90, 0.95}.

Run: uv run --project envs/eval-torch python -I scripts/run_x10_near_duplicates.py
Outputs:
  results/revised_x/x10_near_duplicates_by_file.csv
  results/revised_x/x10_near_duplicates_summary.csv
  results/revised_x/x10_manual_sample_50.csv
  results/revised_x/x10_manual_sample_50.md
"""
from __future__ import annotations

import json
import sys
import time
import zipfile
from difflib import SequenceMatcher
from itertools import combinations

import numpy as np
import pandas as pd

from mcaudit.paths import BASELINE_ZIP_DIR, RESULTS
from mcaudit.store import E1_DIR, git_commit

OUT_DIR = RESULTS / "revised_x"
SEED_X10 = 202612135
THRESHOLDS = (0.85, 0.90, 0.95)
PRIMARY_TAU = 0.90


def audit_dataframe(df: pd.DataFrame, dataset: str, file_label: str) -> tuple[dict, list[dict]]:
    """Compute exact & near-duplicate reference rates and collect strict near-dup pairs at PRIMARY_TAU."""
    counts = df.groupby("source_index")["level"].nunique()
    valid_idx = counts[counts == 6].index
    df = df[df["source_index"].isin(valid_idx)].drop_duplicates(subset=["source_index", "level"])
    df = df.sort_values(["source_index", "level"])

    n_refs = 0
    n_exact_ref = 0
    n_strict_near_ref = {t: 0 for t in THRESHOLDS}
    n_any_dup_ref = {t: 0 for t in THRESHOLDS}
    n_strict_near_only_ref = {t: 0 for t in THRESHOLDS}  # clean of exact collisions, but has near-dup!
    adj_sims: list[float] = []
    near_pairs_pool: list[dict] = []

    for src_idx, g in df.groupby("source_index", sort=True):
        texts = g["prediction"].astype(str).tolist()
        lvls = g["level"].astype(int).tolist()
        ref_txt = str(g["reference"].iloc[0]) if "reference" in g.columns else ""
        if len(texts) != 6:
            continue
        n_refs += 1
        has_exact = False
        has_strict = {t: False for t in THRESHOLDS}
        for i, j in combinations(range(6), 2):
            a, b = texts[i], texts[j]
            if a == b:
                has_exact = True
                sim = 1.0
            else:
                # Fast upper bound check before exact SequenceMatcher
                la, lb = len(a), len(b)
                if max(la, lb) == 0:
                    sim = 1.0
                else:
                    sm = SequenceMatcher(None, a, b, autojunk=False)
                    if j != i + 1 and (sm.real_quick_ratio() < THRESHOLDS[0] or sm.quick_ratio() < THRESHOLDS[0]):
                        sim = 0.0
                    else:
                        sim = sm.ratio()
                for t in THRESHOLDS:
                    if sim >= t:
                        has_strict[t] = True
                if sim >= PRIMARY_TAU:
                    near_pairs_pool.append(
                        {
                            "dataset": dataset,
                            "file": file_label,
                            "source_index": str(src_idx),
                            "level_a": int(lvls[i]),
                            "level_b": int(lvls[j]),
                            "adjacent": bool(abs(lvls[i] - lvls[j]) == 1),
                            "similarity": round(float(sim), 4),
                            "edit_dist_norm": round(float(1.0 - sim), 4),
                            "case_punct_only": bool(
                                "".join(ch for ch in a.lower() if ch.isalnum())
                                == "".join(ch for ch in b.lower() if ch.isalnum())
                            ),
                            "reference": ref_txt,
                            "text_a": a,
                            "text_b": b,
                        }
                    )
            if j == i + 1:
                adj_sims.append(sim)

        if has_exact:
            n_exact_ref += 1
        for t in THRESHOLDS:
            if has_strict[t]:
                n_strict_near_ref[t] += 1
            if has_exact or has_strict[t]:
                n_any_dup_ref[t] += 1
            if (not has_exact) and has_strict[t]:
                n_strict_near_only_ref[t] += 1

    row = {
        "dataset": dataset,
        "file": file_label,
        "n_refs": n_refs,
        "exact_coll_rate": n_exact_ref / max(n_refs, 1),
        "mean_adj_edit_dist": float(1.0 - np.mean(adj_sims)) if adj_sims else float("nan"),
        "n_strict_near_pairs_090": len(near_pairs_pool),
    }
    for t in THRESHOLDS:
        ts = f"{int(round(t * 100)):02d}"
        row[f"strict_near_rate_{ts}"] = n_strict_near_ref[t] / max(n_refs, 1)
        row[f"near_only_no_exact_rate_{ts}"] = n_strict_near_only_ref[t] / max(n_refs, 1)
        row[f"any_dup_rate_{ts}"] = n_any_dup_ref[t] / max(n_refs, 1)
    return row, near_pairs_pool


def load_zip_jsonl(zip_name: str, member: str) -> pd.DataFrame:
    with zipfile.ZipFile(BASELINE_ZIP_DIR / zip_name) as z:
        recs = [json.loads(line) for line in z.read(member).decode("utf-8").splitlines() if line.strip()]
    df = pd.DataFrame(recs)
    if "source_index" not in df.columns:
        df["source_index"] = df["extra"].map(lambda e: e.get("source_index") if isinstance(e, dict) else None)
    if "level" not in df.columns:
        df["level"] = df["extra"].map(lambda e: e.get("damage_level") if isinstance(e, dict) else None)
    if df["level"].isna().any():
        df["level"] = df["original_human_score"].astype(int).clip(0, 5)
    if df["source_index"].isna().any():
        df["source_index"] = df["id"].astype(str).str.rsplit("_", n=1).str[0]
    return df


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    t0 = time.time()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    all_pairs: list[dict] = []

    # 1. MOCHA (6 files from E1 synthetic.parquet)
    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    for stem, g in syn.groupby("set", sort=True):
        r, pairs = audit_dataframe(g, "MOCHA", str(stem))
        rows.append(r)
        all_pairs.extend(pairs)
    print(f"  [X10] MOCHA done ({len(rows)} files)")

    # 2. CUS-QA (36 files from cus_qa.zip)
    with zipfile.ZipFile(BASELINE_ZIP_DIR / "cus_qa.zip") as z:
        cus_members = sorted(n for n in z.namelist() if n.endswith(".jsonl"))
    for m in cus_members:
        df = load_zip_jsonl("cus_qa.zip", m)
        r, pairs = audit_dataframe(df, "CUS-QA", m.rsplit("/", 1)[-1].replace(".jsonl", ""))
        rows.append(r)
        all_pairs.extend(pairs)
    print(f"  [X10] CUS-QA done ({len(cus_members)} files)")

    # 3. RoSE (6 files from rose.zip)
    with zipfile.ZipFile(BASELINE_ZIP_DIR / "rose.zip") as z:
        rose_members = sorted(n for n in z.namelist() if n.endswith(".jsonl"))
    for m in rose_members:
        df = load_zip_jsonl("rose.zip", m)
        r, pairs = audit_dataframe(df, "RoSE", m.rsplit("/", 1)[-1].replace(".jsonl", ""))
        rows.append(r)
        all_pairs.extend(pairs)
    print(f"  [X10] RoSE done ({len(rose_members)} files)")

    df_files = pd.DataFrame(rows)
    df_files.to_csv(OUT_DIR / "x10_near_duplicates_by_file.csv", index=False)

    # Benchmark-level summary
    sum_rows = []
    for ds, g in df_files.groupby("dataset", sort=False):
        sum_rows.append(
            {
                "dataset": ds,
                "n_files": len(g),
                "exact_min": g["exact_coll_rate"].min(),
                "exact_max": g["exact_coll_rate"].max(),
                "strict_near_090_min": g["strict_near_rate_90"].min(),
                "strict_near_090_max": g["strict_near_rate_90"].max(),
                "near_only_090_min": g["near_only_no_exact_rate_90"].min(),
                "near_only_090_max": g["near_only_no_exact_rate_90"].max(),
                "any_dup_090_min": g["any_dup_rate_90"].min(),
                "any_dup_090_max": g["any_dup_rate_90"].max(),
                "any_dup_085_min": g["any_dup_rate_85"].min(),
                "any_dup_085_max": g["any_dup_rate_85"].max(),
                "any_dup_095_min": g["any_dup_rate_95"].min(),
                "any_dup_095_max": g["any_dup_rate_95"].max(),
                "total_strict_near_pairs_090": int(g["n_strict_near_pairs_090"].sum()),
            }
        )
    df_sum = pd.DataFrame(sum_rows)
    df_sum.to_csv(OUT_DIR / "x10_near_duplicates_summary.csv", index=False)

    # Deterministic sample of 50 near-duplicate pairs (25 MOCHA + 20 CUS-QA + up to 5 RoSE, remainder from MOCHA/CUS-QA)
    rng = np.random.default_rng(SEED_X10)
    df_pairs = pd.DataFrame(all_pairs)
    sample_parts = []
    quotas = [("RoSE", 5), ("MOCHA", 25), ("CUS-QA", 20)]
    taken = 0
    for ds, q in quotas:
        sub = df_pairs[df_pairs["dataset"] == ds]
        k = min(q, len(sub))
        if k > 0:
            idx = rng.choice(len(sub), size=k, replace=False)
            sample_parts.append(sub.iloc[idx])
            taken += k
    if taken < 50:
        # Top up from MOCHA/CUS-QA remaining pairs
        used_keys = set(
            pd.concat(sample_parts)[["dataset", "file", "source_index", "level_a", "level_b"]].itertuples(index=False, name=None)
        )
        rem = df_pairs[
            ~df_pairs[["dataset", "file", "source_index", "level_a", "level_b"]].apply(tuple, axis=1).isin(used_keys)
        ]
        need = min(50 - taken, len(rem))
        if need > 0:
            idx = rng.choice(len(rem), size=need, replace=False)
            sample_parts.append(rem.iloc[idx])

    df_samp = pd.concat(sample_parts, ignore_index=True)
    df_samp.insert(0, "sample_id", np.arange(1, len(df_samp) + 1))
    df_samp["manual_label"] = ""  # To be filled during human review: equivalent / minor_surface / distinct_severity
    df_samp["notes"] = ""
    df_samp.to_csv(OUT_DIR / "x10_manual_sample_50.csv", index=False)

    # Also write readable Markdown sheet for fast human audit
    md = [
        "# X10 Manual Audit Sheet: 50 Sampled Strict Near-Duplicate Pairs (similarity >= 0.90, exact excluded)",
        "",
        f"Generated at commit `{git_commit()}`, seed `{SEED_X10}`.",
        f"Auto-flag `case_punct_only`: {int(df_samp['case_punct_only'].sum())} / {len(df_samp)} pairs differ ONLY in casing/punctuation/whitespace.",
        f"Adjacent levels (`|a-b|=1`): {int(df_samp['adjacent'].sum())} / {len(df_samp)} pairs.",
        "",
        "| # | Dataset | File | Ref | Levels | Sim | Case/Punct Only | Text A | Text B | Manual Label |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in df_samp.itertuples(index=False):
        clean_s = lambda s: str(s).replace("|", "\\|").replace("\n", " ")[:120]
        md.append(
            f"| {r.sample_id} | {r.dataset} | `{r.file}` | {clean_s(r.reference)} | L{r.level_a}/L{r.level_b} | "
            f"{r.similarity:.3f} | {r.case_punct_only} | {clean_s(r.text_a)} | {clean_s(r.text_b)} | |"
        )
    (OUT_DIR / "x10_manual_sample_50.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print("\n=== X10 Near-Duplicate Summary (similarity >= 0.90, edit dist <= 0.10) ===")
    print(df_sum[["dataset", "n_files", "exact_min", "exact_max", "strict_near_090_min", "strict_near_090_max", "near_only_090_min", "near_only_090_max", "any_dup_090_min", "any_dup_090_max", "total_strict_near_pairs_090"]].round(3).to_string(index=False))
    print(f"50-pair sample breakdown: {df_samp['dataset'].value_counts().to_dict()}, case_punct_only={int(df_samp['case_punct_only'].sum())}/50, adjacent={int(df_samp['adjacent'].sum())}/50")
    print(f"Completed X10 in {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
