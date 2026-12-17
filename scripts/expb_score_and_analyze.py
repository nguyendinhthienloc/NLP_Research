"""Exp B analysis: collisions (HB1), anti-collision effect (HB2), near-duplicates, length bins and MC variants on the
300-reference MOCHA sample, for the frontier generators and the 6 existing generators restricted to the same refs.

Definitions (notes/expb_prereg_draft.md):
  collision        reference has >=1 byte-identical pair among its 6 level texts (mcaudit.collisions, primary rule)
  HB1 (per model)  baseline-prompt collision rate, Wilson 95% CI lower bound >= 0.10
  HB2 (per model)  anti-collision prompt vs baseline prompt, same refs: exact two-sided McNemar p < 0.05 and fewer
                   colliding refs under the anti-collision prompt
  near-duplicate   >=1 pair with difflib ratio >= 0.90 (any-dup, includes exact) / 0.90 <= ratio < 1 (strict); as X10
  length bins      reference word count 1-3 / 4-6 / 7-10 / 11+ (as scripts/run_revision_diagnostics.py)
  MC variants      MC_all (pooled r_syn), row-drop (items that duplicate another level dropped), Strat-MC (mean
                   per-reference Spearman) over the 28 metric configs; paired bootstrap 95% CIs (one resample of
                   the shared references and one of the human units per replicate, used for every set)

Modes
  (default)            existing 6 generators on the first --n-refs sampled refs (300 or 150)
                       -> results/expb/existing_generators_<n>*.csv
  --power              HB1 / HB2 power at n = 150 and 300 -> results/expb/power.csv
  --with-generated     also the frontier sets parsed from results/expb/raw/*.jsonl, on the references the budget
                       rule chose (results/expb/cost_pilot_decision.json) -> results/expb/expb_*.csv
  --score              score frontier texts not yet scored with the 28 configs (GPU needed for 12 of them);
                       scores go to data/interim/expb/scores/, never into the E1 store
  --score-selftest N   re-score N texts that the E1 store already has and report the max abs difference

Run: uv run --project envs/eval-torch python -I scripts/expb_score_and_analyze.py [--with-generated] [--score] [--B 1000]
"""
from __future__ import annotations

import sys

if "--score" in sys.argv or "--score-selftest" in sys.argv:
    import os
    from pathlib import Path

    # docs/protocol.md (Reproducibility): model caches live under the repo's .cache/ (the system drive is full)
    os.environ.setdefault("HF_HOME", str(Path(__file__).resolve().parents[1] / ".cache" / "huggingface"))
    import torch  # noqa: F401  Windows: torch must load before pyarrow/pandas (WinError 1114)

import argparse
import importlib.util
import itertools
import json
from difflib import SequenceMatcher

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from mcaudit import collisions, stats
from mcaudit.metrics import configs, family_of
from mcaudit.mocha import SET_LABEL, SETS
from mcaudit.paths import INTERIM, RESULTS, ROOT
from mcaudit.store import E1_DIR, git_commit, load_scores, score_file, text_id

OUT = RESULTS / "expb"
EXPB_SCORES = INTERIM / "expb" / "scores"
BOOT_SEED = 20261217          # sample seed + 1
B_DEFAULT = 1000
NEAR_TAU = 0.90
WORD_BINS = [(1, 3, "1-3"), (4, 6, "4-6"), (7, 10, "7-10"), (11, 10**6, "11+")]
HB1_LOWER = 0.10
HB2_ALPHA = 0.05
N_REDUCED = 150


def _load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod   # dataclasses resolve annotations through sys.modules
    spec.loader.exec_module(mod)
    return mod


GEN = _load_script("expb_generate")   # sample, prompts and the JSON parser are defined once, there


# ----------------------------------------------------------------------------- statistics
def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return float("nan"), float("nan")
    p = k / n
    den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return float(c - h), float(c + h)


def mcnemar_exact(x: np.ndarray, y: np.ndarray) -> dict:
    """Paired binary x (baseline) vs y (anti-collision). b = x only, c = y only. Exact two-sided binomial test."""
    b, c = int((x & ~y).sum()), int((~x & y).sum())
    p = 1.0 if b + c == 0 else float(binomtest(b, b + c, 0.5).pvalue)
    return {"n_pairs": int(len(x)), "b_baseline_only": b, "c_anti_only": c, "p_mcnemar_exact": p}


# ----------------------------------------------------------------------------- per-reference descriptors
def near_dup_flags(texts: list[str]) -> tuple[bool, bool]:
    """(any-dup: some pair ratio >= tau incl. exact, strict: some pair tau <= ratio < 1). Same maths as X10."""
    anyd = strict = False
    for a, b in itertools.combinations(texts, 2):
        if a == b:
            anyd = True
            continue
        if max(len(a), len(b)) == 0:
            anyd = True
            continue
        sm = SequenceMatcher(None, a, b, autojunk=False)
        if sm.real_quick_ratio() < NEAR_TAU or sm.quick_ratio() < NEAR_TAU:
            continue
        if sm.ratio() >= NEAR_TAU:
            anyd = strict = True
    return anyd, strict


def describe_refs(df: pd.DataFrame) -> pd.DataFrame:
    """One row per (set, source_index): collision flags, near-dup flags, reference word count."""
    col = collisions.flag_collisions(df)
    nd = []
    for (s, si), g in df.sort_values("level").groupby(["set", "source_index"], sort=False):
        texts = g["prediction"].tolist()
        anyd, strict = near_dup_flags(texts)
        nd.append({"set": s, "source_index": si, "neardup_any_090": anyd, "neardup_strict_090": strict,
                   "any_equals_reference": any(t == g["reference"].iloc[0] for t in texts),
                   "ref_words": len(g["reference"].iloc[0].split())})
    return col.merge(pd.DataFrame(nd), on=["set", "source_index"])


# ----------------------------------------------------------------------------- data
def sample_refs() -> list[int]:
    s = GEN.draw_sample()
    f = OUT / "sample_300.csv"
    if f.exists():  # written by the dry run; must be the same draw
        assert pd.read_csv(f)["source_index"].tolist() == s["source_index"].tolist(), "sample_300.csv != draw"
    return s["source_index"].tolist()


def load_existing(refs: list[int]) -> pd.DataFrame:
    syn = pd.read_parquet(E1_DIR / "synthetic.parquet")
    syn = syn[syn["source_index"].isin(refs)].copy()
    assert syn.groupby("set")["source_index"].nunique().eq(len(refs)).all()
    return syn[["set", "source_index", "level", "reference", "prediction", "input", "context", "text_id"]]


def load_generated(refs: list[int]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Long frame for the frontier sets (one set per model x condition) + a completeness table.

    A reference enters a set only if all 6 texts are present and non-empty (the pilot's parse criterion).
    """
    refs_df, _ = GEN.load_refs()
    meta = refs_df.set_index("source_index")
    ok: dict[str, dict] = {}
    for p in sorted(GEN.RAW.glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("status") == "ok":
                    ok[r["key"]] = r
    rows, comp = [], []
    model_keys = sorted({k.split("|")[0] for k in ok})
    for mk in model_keys:
        for cond in ("baseline", "anticollision"):
            set_name = f"{mk}_{cond}"
            n_attempted = n_ok = 0
            for si in refs:
                if cond == "baseline":
                    recs = [ok.get(f"{mk}|baseline|{si}|{lv}") for lv in GEN.LEVELS]
                    attempted = any(r is not None for r in recs)
                    texts = {lv: r["text"] for lv, r in enumerate(recs) if r is not None}
                else:
                    r = ok.get(f"{mk}|anticollision|{si}|all")
                    attempted = r is not None
                    texts = (GEN.parse_anticollision(r["text"]) or {}) if r else {}
                n_attempted += attempted
                if len(texts) == 6 and all(t.strip() for t in texts.values()):
                    n_ok += 1
                    m = meta.loc[si]
                    for lv, t in texts.items():
                        rows.append({"set": set_name, "source_index": si, "level": lv, "reference": m["reference"],
                                     "prediction": t, "input": m["input"], "context": m["context"]})
            if n_attempted:
                comp.append({"set": set_name, "model_key": mk, "condition": cond, "refs_attempted": n_attempted,
                             "refs_complete": n_ok, "refs_failed": n_attempted - n_ok})
    df = pd.DataFrame(rows)
    if not df.empty:
        df["text_id"] = [text_id(r, p, s) for r, p, s in zip(df["reference"], df["prediction"], df["input"])]
    return df, pd.DataFrame(comp)


def all_scores() -> dict[str, pd.Series]:
    """E1 store + Exp B store, per config key."""
    sc = load_scores()
    man = EXPB_SCORES / "manifest.csv"
    if man.exists():
        for key, f in pd.read_csv(man)[["key", "file"]].itertuples(index=False):
            s = pd.read_parquet(EXPB_SCORES / f)
            extra = pd.Series(s["score"].to_numpy(), index=s["text_id"].to_numpy())
            sc[key] = pd.concat([sc.get(key, pd.Series(dtype=float)), extra[~extra.index.isin(sc.get(key, pd.Series(dtype=float)).index)]])
    return sc


# ----------------------------------------------------------------------------- scoring of new texts
def _score_texts(texts: pd.DataFrame, families: list[str]) -> dict[str, list[float]]:
    from mcaudit.metrics import cpu_scorers

    refs, preds, srcs = texts["reference"].tolist(), texts["prediction"].tolist(), texts["input"].tolist()
    out = {}
    cpu = [f for f in families if f in ("bleu", "chrf", "rouge", "meteor")]
    if cpu:
        sc = cpu_scorers()
        for fam, kw, key in configs(cpu):
            out[key] = [float(x) for x in sc[fam](refs, preds, kw)]
    if "bertscore" in families or "comet" in families:
        g = _load_script("e1_score_gpu")
        for fam, kw, key in configs([f for f in ("bertscore", "comet") if f in families]):
            s, _ = g.bertscore(refs, preds, kw, 64) if fam == "bertscore" else g.comet(refs, preds, srcs, kw, 64)
            out[key] = [float(x) for x in s]
    if "bleurt" in families:
        bl = _load_script("e1_score_bleurt_torch")
        for _, kw, key in configs(["bleurt"]):
            out[key] = [float(x) for x in bl.score(kw["checkpoint"], refs, preds, 128)]
    return out


def score_missing(df: pd.DataFrame) -> None:
    sc = all_scores()
    keys = [k for _, _, k in configs()]
    texts = df.drop_duplicates("text_id")[["text_id", "reference", "prediction", "input"]]
    missing = texts[~texts["text_id"].isin(set.intersection(*(set(sc.get(k, pd.Series(dtype=float)).index) for k in keys)))]
    print(f"texts to score: {len(missing):,} of {len(texts):,}")
    if missing.empty:
        return
    new = _score_texts(missing, ["bleu", "chrf", "rouge", "meteor", "bertscore", "comet", "bleurt"])
    EXPB_SCORES.mkdir(parents=True, exist_ok=True)
    man = EXPB_SCORES / "manifest.csv"
    mrows = pd.read_csv(man) if man.exists() else pd.DataFrame(columns=["key", "file", "rows", "commit"])
    for key, vals in new.items():
        f = EXPB_SCORES / score_file(key)
        part = pd.DataFrame({"text_id": missing["text_id"].to_numpy(), "score": vals})
        if f.exists():
            part = pd.concat([pd.read_parquet(f), part]).drop_duplicates("text_id", keep="last")
        part.to_parquet(f, index=False)
        mrows = pd.concat([mrows[mrows["key"] != key],
                           pd.DataFrame([{"key": key, "file": f.name, "rows": len(part), "commit": git_commit()}])])
    mrows.to_csv(man, index=False)


def score_selftest(n: int) -> int:
    texts = pd.read_parquet(E1_DIR / "texts.parquet").sample(n, random_state=20261216)
    sc = load_scores()
    new = _score_texts(texts, ["bleu", "chrf", "rouge", "meteor", "bertscore", "comet", "bleurt"])
    rows = [{"key": k, "max_abs_diff": float(np.max(np.abs(np.array(v) - sc[k].reindex(texts["text_id"]).to_numpy())))}
            for k, v in new.items()]
    r = pd.DataFrame(rows)
    print(r.to_string(index=False))
    print(f"max abs diff over {n} texts x {len(r)} configs: {r['max_abs_diff'].max():.2e}")
    return 0


# ----------------------------------------------------------------------------- MC
def build_arrays(df: pd.DataFrame, sets: list[str], refs: list[int], sc: dict, keys: list[str]) -> dict:
    out = {}
    for s in sets:
        d = df[(df["set"] == s) & df["source_index"].isin(refs)].sort_values(["source_index", "level"])
        n = d["source_index"].nunique()
        assert n == len(refs)
        S = np.column_stack([sc[k].reindex(d["text_id"]).to_numpy() for k in keys]).reshape(n, 6, len(keys))
        assert not np.isnan(S).any(), f"{s}: texts without scores (run --score)"
        dup = collisions.item_is_duplicated(d).to_numpy().reshape(n, 6)
        out[s] = {"S": S, "L": d["level"].to_numpy().reshape(n, 6), "dup": dup}
    return out


def mc_point(a: dict, r_hum: np.ndarray) -> dict:
    strat, _ = stats.r_syn_stratified(a["S"], a["L"])
    return {"mc_all": stats.meta_correlation(stats.r_syn_pooled(a["S"], a["L"]), r_hum),
            "mc_rowdrop": stats.meta_correlation(stats.r_syn_pooled(a["S"], a["L"], ~a["dup"]), r_hum),
            "mc_strat": stats.meta_correlation(strat, r_hum)}


def mc_bootstrap(arrays: dict, H: np.ndarray, h: np.ndarray, unit: np.ndarray, B: int) -> dict[str, dict]:
    """Paired: per replicate, ONE resample of the shared references (all sets) and ONE of the human units."""
    rng = np.random.default_rng(BOOT_SEED)
    order, starts, lengths = stats._unit_index(unit)
    n_units = len(starts)
    n = next(iter(arrays.values()))["S"].shape[0]
    out = {s: {v: np.empty(B) for v in ("mc_all", "mc_rowdrop", "mc_strat")} for s in arrays}
    for b in range(B):
        rows = stats._rows_for_units(order, starts, lengths, rng.integers(0, n_units, n_units))
        r_hum = stats.spearman_cols(H[rows], h[rows])
        idx = rng.integers(0, n, n)
        for s, a in arrays.items():
            for v, x in mc_point({"S": a["S"][idx], "L": a["L"][idx], "dup": a["dup"][idx]}, r_hum).items():
                out[s][v][b] = x
    return out


# ----------------------------------------------------------------------------- main analysis
def set_label(s: str) -> str:
    if s in SET_LABEL:
        return SET_LABEL[s]
    mk, cond = s.rsplit("_", 1)
    m = GEN.MODELS.get(mk)
    return f"{m.model_id if m else mk}, {'baseline zero-shot prompt' if cond == 'baseline' else 'anti-collision prompt'}"


def analyse(df: pd.DataFrame, sets: list[str], B: int) -> tuple[pd.DataFrame, pd.DataFrame, dict, list[int], dict]:
    desc = describe_refs(df[df["set"].isin(sets)])
    per_set, bins = [], []
    for s in sets:
        d = desc[desc["set"] == s]
        k, n = int(d["collision"].sum()), len(d)
        lo, hi = wilson(k, n)
        per_set.append({"set": s, "label": set_label(s), "n_refs": n, "colliding_refs": k, "collision_rate": k / n,
                        "collision_wilson_lo": lo, "collision_wilson_hi": hi,
                        "collision_rate_norm": d["collision_norm"].mean(),
                        "level0_equals_reference": d["level0_equals_reference"].mean(),
                        "any_level_equals_reference": d["any_equals_reference"].mean(),
                        "neardup_any_090": d["neardup_any_090"].mean(), "neardup_strict_090": d["neardup_strict_090"].mean()})
        for lo_w, hi_w, name in WORD_BINS:
            m = d[(d["ref_words"] >= lo_w) & (d["ref_words"] <= hi_w)]
            bins.append({"set": s, "label": set_label(s), "word_bin": name, "n_refs": len(m),
                         "collision_rate": m["collision"].mean() if len(m) else float("nan")})

    # MC on the references that every included set has
    common = sorted(set.intersection(*(set(desc.loc[desc["set"] == s, "source_index"]) for s in sets)))
    sc = all_scores()
    keys = [k for _, _, k in configs()]
    assert all(k in sc for k in keys), "E1 store lacks some of the 28 configs"
    hum = pd.read_parquet(E1_DIR / "human.parquet")
    H = np.column_stack([sc[k].reindex(hum["text_id"]).to_numpy() for k in keys])
    h = hum["score"].to_numpy()
    r_hum = stats.spearman_cols(H, h)
    arrays = build_arrays(df, sets, common, sc, keys)
    print(f"bootstrap B={B} over {len(common)} shared references x {len(sets)} sets ...")
    boot = mc_bootstrap(arrays, H, h, hum["unit"].to_numpy(), B)
    for row in per_set:
        s = row["set"]
        row["mc_n_refs"] = len(common)
        for v, x in mc_point(arrays[s], r_hum).items():
            lo, hi = stats.percentile_ci(boot[s][v], 0.95)
            row.update({v: x, f"{v}_lo": lo, f"{v}_hi": hi})
        row.update({"n_configs": len(keys), "B": B, "boot_seed": BOOT_SEED})
    return pd.DataFrame(per_set), pd.DataFrame(bins), boot, common, {"desc": desc, "arrays": arrays, "r_hum": r_hum}


def existing_report(B: int, n_refs: int) -> int:
    refs = sample_refs()[:n_refs]
    df = load_existing(refs)
    sets = [s for s, _ in SETS]
    per_set, bins, boot, common, _ = analyse(df, sets, B)

    # full-set reference values (all 1,436 refs) from the earlier, verified runs
    full_col = pd.read_csv(RESULTS / "e1" / "collision_rates.csv").set_index("set")
    full_mc = pd.read_csv(RESULTS / "e1" / "mc.csv").set_index("set")
    x10 = pd.read_csv(RESULTS / "revised_x" / "x10_near_duplicates_by_file.csv").query("dataset == 'MOCHA'").set_index("file")
    per_set["full1436_collision_rate"] = per_set["set"].map(full_col["collision_rate"])
    per_set["full1436_neardup_any_090"] = per_set["set"].map(x10["any_dup_rate_90"])
    per_set["full1436_neardup_strict_090"] = per_set["set"].map(x10["strict_near_rate_90"])
    per_set["full1436_mc_all"] = per_set["set"].map(full_mc["mc_all"])
    per_set["full1436_mc_rowdrop"] = per_set["set"].map(full_mc["mc_rowdrop"])
    per_set["full1436_mc_strat"] = per_set["set"].map(full_mc["mc_stratified"])
    per_set["commit"] = git_commit()
    OUT.mkdir(parents=True, exist_ok=True)
    per_set.to_csv(OUT / f"existing_generators_{n_refs}.csv", index=False)
    bins.to_csv(OUT / f"existing_generators_{n_refs}_length_bins.csv", index=False)

    pd.set_option("display.width", 220)
    show = per_set[["label", "n_refs", "collision_rate", "collision_wilson_lo", "collision_wilson_hi", "full1436_collision_rate",
                    "neardup_any_090", "full1436_neardup_any_090", "mc_all", "mc_all_lo", "mc_all_hi", "full1436_mc_all",
                    "mc_rowdrop", "mc_strat"]]
    print(show.round(3).to_string(index=False))
    print()
    print(bins.pivot(index="label", columns="word_bin", values="collision_rate")[["1-3", "4-6", "7-10", "11+"]].round(3).to_string())
    print(bins.groupby("word_bin")["n_refs"].first().to_string())
    # function check of the HB2 test on existing data (zero- vs few-shot of the same generator); not a hypothesis
    desc = describe_refs(df)
    for fam in ("llama4scout", "llama70b", "qwen3_30b"):
        z = desc[desc["set"] == f"{fam}_zero_shot"].sort_values("source_index")["collision"].to_numpy()
        f = desc[desc["set"] == f"{fam}_few_shot"].sort_values("source_index")["collision"].to_numpy()
        print(f"McNemar function check {fam}: zero-shot vs few-shot {mcnemar_exact(z, f)}")
    print(f"wrote {OUT.relative_to(ROOT) / f'existing_generators_{n_refs}.csv'} and *_length_bins.csv")
    return 0


def chosen_n_refs() -> int:
    dec = OUT / "cost_pilot_decision.json"
    if not dec.exists():
        raise SystemExit("no results/expb/cost_pilot_decision.json: the budget rule has not been applied")
    return int(json.loads(dec.read_text(encoding="utf-8"))["n_refs_chosen"])


def completed_prefix(order: list[int]) -> int:
    """Length of the leading run of references (draw order) for which every model has all 7 calls with status ok."""
    ok = set()
    for p in sorted(GEN.RAW.glob("*.jsonl")):
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                if r.get("status") == "ok":
                    ok.add(r["key"])
    models = sorted({k.split("|")[0] for k in ok})
    k = 0
    for si in order:
        need = [f"{m}|baseline|{si}|{lv}" for m in models for lv in GEN.LEVELS] + [f"{m}|anticollision|{si}|all" for m in models]
        if not all(x in ok for x in need):
            break
        k += 1
    return k


def analysis_refs() -> tuple[list[int], str]:
    """Pre-registered analysis set: the n the budget rule chose; if the hard $50 stop fired before n, the first 150
    when at least 150 are complete, otherwise the completed prefix flagged 'incomplete' (no hypothesis verdict)."""
    order, n = sample_refs(), chosen_n_refs()
    k = completed_prefix(order[:n])
    if k >= n:
        return order[:n], "complete"
    if k >= N_REDUCED:
        print(f"hard stop fired after {k} of {n} references: analysing the first {N_REDUCED} (pre-registered fallback)")
        return order[:N_REDUCED], "complete"
    print(f"INCOMPLETE: only {k} references completed (< {N_REDUCED}); results are descriptive, no hypothesis verdict")
    return order[:k], "incomplete"


def generated_report(B: int) -> int:
    refs, status = analysis_refs()
    gen, comp = load_generated(refs)
    if gen.empty:
        print("no generated texts in results/expb/raw/")
        return 1
    print(comp.to_string(index=False))
    df = pd.concat([load_existing(refs), gen], ignore_index=True)
    new_sets = sorted(gen["set"].unique())
    old_sets = [s for s, _ in SETS]
    per_set, bins, boot, common, ctx = analyse(df, old_sets + new_sets, B)
    per_set = per_set.merge(comp[["set", "refs_attempted", "refs_failed"]], on="set", how="left")

    hyp = []
    desc = ctx["desc"]
    for mk in sorted({s.rsplit("_", 1)[0] for s in new_sets}):
        b = per_set[per_set["set"] == f"{mk}_baseline"]
        if not b.empty:
            r = b.iloc[0]
            hyp.append({"hypothesis": "HB1", "model": mk, "n_refs": r["n_refs"], "estimate": r["collision_rate"],
                        "wilson_lo": r["collision_wilson_lo"], "wilson_hi": r["collision_wilson_hi"],
                        "criterion": f"wilson_lo >= {HB1_LOWER}", "supported": bool(r["collision_wilson_lo"] >= HB1_LOWER)})
        db, da = desc[desc["set"] == f"{mk}_baseline"], desc[desc["set"] == f"{mk}_anticollision"]
        if not db.empty and not da.empty:
            both = sorted(set(db["source_index"]) & set(da["source_index"]))
            x = db.set_index("source_index").loc[both, "collision"].to_numpy(bool)
            y = da.set_index("source_index").loc[both, "collision"].to_numpy(bool)
            t = mcnemar_exact(x, y)
            hyp.append({"hypothesis": "HB2", "model": mk, "n_refs": len(both), "estimate": y.mean() - x.mean(),
                        **t, "criterion": f"p < {HB2_ALPHA} and c < b",
                        "supported": bool(t["p_mcnemar_exact"] < HB2_ALPHA and t["c_anti_only"] < t["b_baseline_only"])})
            # pre-registered sensitivity: anti-collision refs that failed to parse count as colliding
            attempted = [si for si in refs if si in set(db["source_index"])]
            x2 = db.set_index("source_index").loc[attempted, "collision"].to_numpy(bool)
            ya = da.set_index("source_index")["collision"]
            y2 = np.array([bool(ya.get(si, True)) for si in attempted])
            t2 = mcnemar_exact(x2, y2)
            hyp.append({"hypothesis": "HB2_sensitivity_failed_as_colliding", "model": mk, "n_refs": len(attempted),
                        "estimate": y2.mean() - x2.mean(), **t2, "criterion": f"p < {HB2_ALPHA} and c < b",
                        "supported": bool(t2["p_mcnemar_exact"] < HB2_ALPHA and t2["c_anti_only"] < t2["b_baseline_only"])})
    hyp = pd.DataFrame(hyp)
    if not hyp.empty:  # pre-registered: if the hard stop left < 150 references, no hypothesis verdict
        hyp["outcome"] = np.where(status == "incomplete", "incomplete: no verdict",
                                  np.where(hyp["supported"], "supported", "not supported"))

    deltas = []
    pts = per_set.set_index("set")
    for ns in new_sets:
        for os_ in old_sets:
            for v in ("mc_all", "mc_rowdrop", "mc_strat"):
                d = boot[ns][v] - boot[os_][v]
                lo, hi = stats.percentile_ci(d, 0.95)
                deltas.append({"new_set": ns, "existing_set": os_, "variant": v, "n_refs": len(common),
                               "delta": pts.loc[ns, v] - pts.loc[os_, v], "delta_lo": lo, "delta_hi": hi})
    deltas = pd.DataFrame(deltas)

    per_set["commit"] = git_commit()
    per_set.to_csv(OUT / "expb_sets.csv", index=False)
    bins.to_csv(OUT / "expb_length_bins.csv", index=False)
    hyp.to_csv(OUT / "expb_hypotheses.csv", index=False)
    deltas.to_csv(OUT / "expb_mc_deltas.csv", index=False)
    gen.drop(columns=["context"]).to_csv(OUT / "expb_texts.csv", index=False)
    pd.set_option("display.width", 220)
    print(per_set[["label", "n_refs", "collision_rate", "collision_wilson_lo", "collision_wilson_hi", "neardup_any_090",
                   "mc_all", "mc_rowdrop", "mc_strat"]].round(3).to_string(index=False))
    print(hyp.round(4).to_string(index=False))
    print(f"wrote results/expb/expb_sets.csv, expb_length_bins.csv, expb_hypotheses.csv, expb_mc_deltas.csv, expb_texts.csv")
    return 0


# ----------------------------------------------------------------------------- power (pre-registration note)
def hb1_power(n: int, p_true: float) -> tuple[int, float]:
    """(smallest colliding-ref count k with Wilson lower bound >= HB1_LOWER, P(X >= k) for X ~ Bin(n, p_true))."""
    from scipy.stats import binom

    k_min = next(k for k in range(n + 1) if wilson(k, n)[0] >= HB1_LOWER)
    return k_min, float(binom.sf(k_min - 1, n, p_true))


def hb2_power(n: int, p10: float, p01: float) -> float:
    """Exact power of HB2 (two-sided exact McNemar p < alpha and b > c).

    p10 = P(ref collides under baseline only), p01 = P(collides under anti-collision only); refs independent.
    """
    from scipy.stats import binom

    pd_ = p10 + p01
    if pd_ == 0:
        return 0.0
    q = p10 / pd_
    power = 0.0
    for d in range(1, n + 1):
        b_min = _mcnemar_b_min(d)
        if b_min is not None:
            power += binom.pmf(d, n, pd_) * binom.sf(b_min - 1, d, q)
    return float(power)


_B_MIN: dict[int, int | None] = {}


def _mcnemar_b_min(d: int) -> int | None:
    """Smallest b > d/2 with exact two-sided p < alpha among d discordant pairs (p falls as b rises)."""
    if d not in _B_MIN:
        _B_MIN[d] = next((b for b in range(d // 2 + 1, d + 1) if b > d - b and binomtest(b, d, 0.5).pvalue < HB2_ALPHA), None)
    return _B_MIN[d]


def power_report() -> int:
    rows = []
    for n in (N_REDUCED, 300):
        for p in (0.12, 0.15, 0.20, 0.25, 0.30):
            k, pw = hb1_power(n, p)
            rows.append({"test": "HB1", "n_refs": n, "scenario": f"true collision rate {p:.2f}", "k_min": k,
                         "min_observed_rate": k / n, "power": pw})
        for p_base, p_anti in ((0.10, 0.02), (0.15, 0.05), (0.20, 0.05), (0.20, 0.10), (0.30, 0.15)):
            p01 = 0.02  # some refs collide only under the anti-collision prompt
            p10 = p_base - p_anti + p01
            rows.append({"test": "HB2", "n_refs": n, "scenario": f"baseline {p_base:.2f} -> anti {p_anti:.2f} (p10={p10:.2f}, p01={p01:.2f})",
                         "k_min": float("nan"), "min_observed_rate": float("nan"), "power": hb2_power(n, p10, p01)})
        # plausible values: the existing generators' collision rates on the 300 sampled refs (lowest and highest);
        # for HB2 the anti-collision prompt is assumed to halve the rate, with 2% of refs colliding only under it
        ex = pd.read_csv(OUT / "existing_generators_300.csv")
        for tag, p in (("lowest", ex["collision_rate"].min()), ("highest", ex["collision_rate"].max())):
            k, pw = hb1_power(n, p)
            rows.append({"test": "HB1", "n_refs": n, "scenario": f"plausible: {tag} existing-generator rate {p:.3f}",
                         "k_min": k, "min_observed_rate": k / n, "power": pw})
            rows.append({"test": "HB2", "n_refs": n, "scenario": f"plausible: {tag} existing-generator rate {p:.3f} -> half",
                         "k_min": float("nan"), "min_observed_rate": float("nan"), "power": hb2_power(n, p / 2 + 0.02, 0.02)})
        d_min = next(d for d in range(1, n) if binomtest(d, d, 0.5).pvalue < HB2_ALPHA)
        rows.append({"test": "HB2", "n_refs": n, "scenario": "minimum discordant refs (all in favour of anti-collision)",
                     "k_min": d_min, "min_observed_rate": d_min / n, "power": float("nan")})
    r = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    r.to_csv(OUT / "power.csv", index=False)
    pd.set_option("display.width", 200)
    print(r.round(4).to_string(index=False))
    print("wrote results/expb/power.csv")
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-generated", action="store_true")
    ap.add_argument("--score", action="store_true", help="score frontier texts that have no scores yet")
    ap.add_argument("--score-selftest", type=int, default=0, metavar="N")
    ap.add_argument("--B", type=int, default=B_DEFAULT)
    ap.add_argument("--n-refs", type=int, default=300, choices=[300, 150], help="existing-generator report only")
    ap.add_argument("--power", action="store_true")
    args = ap.parse_args()
    if args.score_selftest:
        return score_selftest(args.score_selftest)
    if args.power:
        return power_report()
    if args.score:
        gen, _ = load_generated(analysis_refs()[0])
        score_missing(gen)
    return generated_report(args.B) if args.with_generated else existing_report(args.B, args.n_refs)


if __name__ == "__main__":
    sys.exit(main())
