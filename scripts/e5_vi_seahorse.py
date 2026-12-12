"""E5: Vietnamese SEAHORSE Transfer Pipeline & Accent-Aware ROUGE Benchmark.

Mode 1 (default, self-contained CPU benchmark):
    Benchmarks default ASCII `[a-z0-9]+` ROUGE vs accent-preserving Vietnamese
    syllable ROUGE (`mcaudit.vi_metrics`) on:
      (a) Vietnamese tone-mark & diacritic minimal pairs (where tone flips completely
          change lexical meaning, e.g., ma/má/mà/mả/mã/mạ),
      (b) Vietnamese tone-placement orthographic variants (e.g., hoà vs hòa, thuý vs thúy),
      (c) Realistic Vietnamese news summary pairs (exact match, tone-corrupted, factual swap,
          and fluent paraphrase).
    Outputs: results/e5/vi_rouge_benchmark.csv, results/e5/summary.md

Mode 2 (`--seahorse-path <csv_or_parquet>`):
    Ingests a downloaded Vietnamese SEAHORSE (XL-Sum) human-rated dataset and evaluates
    default ASCII ROUGE vs accent-aware Vietnamese ROUGE correlations against human ratings.

Run: uv run --project envs/eval-torch python -I scripts/e5_vi_seahorse.py [--seahorse-path PATH]
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd

from mcaudit import stats, vi_metrics
from mcaudit.paths import RESULTS
from mcaudit.store import git_commit

# Curated Vietnamese diagnostic benchmark cases
VI_BENCHMARK_CASES: list[dict[str, str]] = [
    # --- Category 1: Tone-mark minimal pairs (different meanings -> true similarity should be LOW)
    {
        "category": "tone_minimal_pair",
        "case_id": "tone_ma_1",
        "reference": "con ma đi qua nhà",
        "prediction": "con má đi qua nhà",
        "note": "ma (ghost) vs má (mother/cheek) — 1 tone flip changes meaning",
    },
    {
        "category": "tone_minimal_pair",
        "case_id": "tone_ma_all6",
        "reference": "ma má mà mả mã mạ",
        "prediction": "mạ mã mả mà má ma",
        "note": "All 6 Vietnamese tones on 'ma' reversed; ASCII splits/strips accented vowels",
    },
    {
        "category": "tone_minimal_pair",
        "case_id": "tone_ma_collapse",
        "reference": "má mua mạ ở chợ",
        "prediction": "ma mua mả ở chợ",
        "note": "má->ma and mạ->mả: both tone flips completely alter semantics",
    },
    {
        "category": "tone_minimal_pair",
        "case_id": "tone_bo",
        "reference": "bố mua bò ở chợ mới",
        "prediction": "bỏ mua bó ở chợ mới",
        "note": "bố (father)->bỏ (abandon), bò (cow)->bó (bundle)",
    },
    {
        "category": "tone_minimal_pair",
        "case_id": "tone_diacritic_duong",
        "reference": "con đường dẫn tới trường đại học",
        "prediction": "con dương dẫn tới trưởng đại học",
        "note": "đường (road)->dương (goat/positive), trường (school)->trưởng (chief)",
    },
    {
        "category": "tone_minimal_pair",
        "case_id": "tone_ba_ban",
        "reference": "bà bán bánh ở bến xe",
        "prediction": "ba bạn bắn ở bên xe",
        "note": "bà/bán/bánh/bến -> ba/bạn/bắn/bên: total meaning distortion",
    },
    # --- Category 2: Tone-placement orthographic equivalence (same meaning -> true similarity = 1.0)
    {
        "category": "orthographic_equiv",
        "case_id": "ortho_hoa_thuy",
        "reference": "Hòa bình và thủy lợi ở thành phố lớn",
        "prediction": "Hoà bình và thuỷ lợi ở thành phố lớn",
        "note": "Old-style vs new-style tone placement (Hòa/Hoà, thủy/thuỷ) — semantically identical",
    },
    {
        "category": "orthographic_equiv",
        "case_id": "ortho_khoe_toan",
        "reference": "Sức khỏe cộng đồng và toán học ứng dụng",
        "prediction": "Sức khoẻ cộng đồng và toán học ứng dụng",
        "note": "khỏe vs khoẻ orthographic variant",
    },
    # --- Category 3: Realistic Vietnamese news summary pairs
    {
        "category": "news_summary_exact",
        "case_id": "news_1_exact",
        "reference": "Ngân hàng Nhà nước giữ nguyên lãi suất điều hành trong quý ba năm nay.",
        "prediction": "Ngân hàng Nhà nước giữ nguyên lãi suất điều hành trong quý ba năm nay.",
        "note": "Identical Vietnamese news summary",
    },
    {
        "category": "news_summary_corrupted",
        "case_id": "news_1_tone_corrupt",
        "reference": "Ngân hàng Nhà nước giữ nguyên lãi suất điều hành trong quý ba năm nay.",
        "prediction": "Ngân hạng Nhã nước giữ nguyên lại suất điệu hạnh trong quỷ bà năm nay.",
        "note": "Heavy tone corruption on news summary (ASCII ROUGE falsely rewards shared consonants)",
    },
    {
        "category": "news_summary_paraphrase",
        "case_id": "news_2_paraphrase",
        "reference": "Bão số ba đổ bộ vào ven biển miền Trung gây mưa lớn và ngập lụt cục bộ.",
        "prediction": "Cơn bão số ba đi vào khu vực ven biển miền Trung làm mưa to và gây ngập cục bộ.",
        "note": "Fluent paraphrase preserving core facts",
    },
    {
        "category": "news_summary_entity_swap",
        "case_id": "news_2_entity_swap",
        "reference": "Bão số ba đổ bộ vào ven biển miền Trung gây mưa lớn và ngập lụt cục bộ.",
        "prediction": "Bão số năm đổ bộ vào đồng bằng miền Bắc gây nắng nóng và hạn hán kéo dài.",
        "note": "Major factual contradiction / entity swap",
    },
]


def run_benchmark(out_dir: Path) -> pd.DataFrame:
    refs = [c["reference"] for c in VI_BENCHMARK_CASES]
    preds = [c["prediction"] for c in VI_BENCHMARK_CASES]
    rtypes = ("rouge1", "rouge2", "rougeL")

    vi_res = vi_metrics.rouge_vi_scores(refs, preds, rouge_types=rtypes)
    asc_res = vi_metrics.rouge_default_ascii_scores(refs, preds, rouge_types=rtypes)

    rows = []
    for i, c in enumerate(VI_BENCHMARK_CASES):
        vi_ref_toks = vi_metrics.vi_syllable_tokenize(c["reference"])
        asc_ref_toks = vi_metrics.ascii_default_tokenize(c["reference"])
        vi_pred_toks = vi_metrics.vi_syllable_tokenize(c["prediction"])
        asc_pred_toks = vi_metrics.ascii_default_tokenize(c["prediction"])
        rows.append(
            {
                "category": c["category"],
                "case_id": c["case_id"],
                "n_vi_ref_toks": len(vi_ref_toks),
                "n_ascii_ref_toks": len(asc_ref_toks),
                "n_vi_pred_toks": len(vi_pred_toks),
                "n_ascii_pred_toks": len(asc_pred_toks),
                "vi_rouge1": vi_res["rouge1"][i],
                "ascii_rouge1": asc_res["rouge1"][i],
                "delta_rouge1": vi_res["rouge1"][i] - asc_res["rouge1"][i],
                "vi_rouge2": vi_res["rouge2"][i],
                "ascii_rouge2": asc_res["rouge2"][i],
                "delta_rouge2": vi_res["rouge2"][i] - asc_res["rouge2"][i],
                "vi_rougeL": vi_res["rougeL"][i],
                "ascii_rougeL": asc_res["rougeL"][i],
                "delta_rougeL": vi_res["rougeL"][i] - asc_res["rougeL"][i],
                "note": c["note"],
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(out_dir / "vi_rouge_benchmark.csv", index=False)
    return df


def run_seahorse_eval(seahorse_path: Path, out_dir: Path) -> pd.DataFrame:
    """Evaluate default ASCII ROUGE vs accent-aware Vietnamese ROUGE on SEAHORSE XL-Sum."""
    if seahorse_path.suffix.lower() == ".parquet":
        df = pd.read_parquet(seahorse_path)
    elif seahorse_path.suffix.lower() in (".jsonl", ".json"):
        df = pd.read_json(seahorse_path, lines=seahorse_path.suffix.lower() == ".jsonl")
    else:
        df = pd.read_csv(seahorse_path)

    # Filter to Vietnamese if a language column exists
    for lang_col in ("lang", "language"):
        if lang_col in df.columns:
            vi_mask = df[lang_col].astype(str).str.lower().isin(["vi", "vietnamese"])
            if vi_mask.any():
                df = df[vi_mask].copy()
            break

    ref_col = next((c for c in ("reference", "gem_target", "target", "gold_summary") if c in df.columns), None)
    pred_col = next((c for c in ("prediction", "summary", "candidate", "model_summary") if c in df.columns), None)
    if ref_col is None or pred_col is None:
        raise ValueError(f"Could not find reference/prediction columns in {list(df.columns)}")

    refs = df[ref_col].fillna("").astype(str).tolist()
    preds = df[pred_col].fillna("").astype(str).tolist()
    rtypes = ("rouge1", "rouge2", "rouge4", "rougeL")

    vi_res = vi_metrics.rouge_vi_scores(refs, preds, rouge_types=rtypes)
    asc_res = vi_metrics.rouge_default_ascii_scores(refs, preds, rouge_types=rtypes)

    rating_cols = [
        c for c in ("comprehensible", "repetition", "grammar", "attribution", "main_ideas", "conciseness", "score")
        if c in df.columns
    ]
    rows = []
    for rcol in rating_cols:
        y = pd.to_numeric(df[rcol], errors="coerce").to_numpy(dtype=float)
        ok = ~np.isnan(y)
        if ok.sum() < 10:
            continue
        for rt in rtypes:
            s_vi = np.asarray(vi_res[rt], dtype=float)[ok]
            s_asc = np.asarray(asc_res[rt], dtype=float)[ok]
            r_vi = float(stats.spearman_cols(s_vi[:, None], y[ok])[0])
            r_asc = float(stats.spearman_cols(s_asc[:, None], y[ok])[0])
            rows.append(
                {
                    "n_items": int(ok.sum()),
                    "human_dimension": rcol,
                    "rouge_type": rt,
                    "spearman_vi_rouge": r_vi,
                    "spearman_ascii_rouge": r_asc,
                    "delta_vi_minus_ascii": r_vi - r_asc,
                }
            )

    res_df = pd.DataFrame(rows)
    res_df.to_csv(out_dir / "seahorse_vi_eval.csv", index=False)
    return res_df


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--seahorse-path",
        type=Path,
        default=None,
        help="Optional path to downloaded SEAHORSE Vietnamese CSV/Parquet/JSONL file",
    )
    args = ap.parse_args()

    out_dir = RESULTS / "e5"
    out_dir.mkdir(parents=True, exist_ok=True)

    df = run_benchmark(out_dir)

    f3 = lambda x: f"{x:.3f}"
    lines = [
        "# E5 Results: Vietnamese Accent-Aware ROUGE vs Default ASCII ROUGE Benchmark",
        "",
        f"Generated by `scripts/e5_vi_seahorse.py` at commit `{git_commit()}`.",
        "",
        "## Per-Case Comparison",
        "",
        "| Category | Case ID | VI-R1 | ASCII-R1 | ΔR1 | VI-R2 | ASCII-R2 | VI-RL | ASCII-RL | Toks (VI / ASCII) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for _, r in df.iterrows():
        lines.append(
            f"| {r['category']} | {r['case_id']} | {f3(r['vi_rouge1'])} | {f3(r['ascii_rouge1'])} | "
            f"{r['delta_rouge1']:+.3f} | {f3(r['vi_rouge2'])} | {f3(r['ascii_rouge2'])} | "
            f"{f3(r['vi_rougeL'])} | {f3(r['ascii_rougeL'])} | "
            f"{int(r['n_vi_ref_toks'])} / {int(r['n_ascii_ref_toks'])} |"
        )

    lines += [
        "",
        "## Category Means",
        "",
        "| Category | Mean VI-R1 | Mean ASCII-R1 | Mean Δ(VI − ASCII) R1 | Mean VI-RL | Mean ASCII-RL |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for cat, g in df.groupby("category", sort=False):
        lines.append(
            f"| {cat} | {f3(g['vi_rouge1'].mean())} | {f3(g['ascii_rouge1'].mean())} | "
            f"{g['delta_rouge1'].mean():+.3f} | {f3(g['vi_rougeL'].mean())} | {f3(g['ascii_rougeL'].mean())} |"
        )

    if args.seahorse_path is not None:
        sh_df = run_seahorse_eval(args.seahorse_path, out_dir)
        lines += [
            "",
            f"## SEAHORSE Vietnamese Human-Correlation Evaluation (`{args.seahorse_path.name}`)",
            "",
            "| Dimension | ROUGE | Spearman (VI) | Spearman (ASCII) | Δ(VI − ASCII) |",
            "| --- | --- | --- | --- | --- |",
        ]
        for _, r in sh_df.iterrows():
            lines.append(
                f"| {r['human_dimension']} | {r['rouge_type']} | {f3(r['spearman_vi_rouge'])} | "
                f"{f3(r['spearman_ascii_rouge'])} | {r['delta_vi_minus_ascii']:+.3f} |"
            )

    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
