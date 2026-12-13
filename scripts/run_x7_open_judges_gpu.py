"""Open-Weight Multi-Family Judge Runner for X7 (Zero API Calls, L4 24GB / A100 40GB / A100 80GB).

Runs on the matched 500-item subsets of MOCHA, SummEval, and SEAHORSE VI:
  Baseline completion (MOCHA 500 only — SummEval & SEAHORSE VI already done):
    - qwen25_7b    : Qwen/Qwen2.5-7B-Instruct (4-bit NF4)
    - llama31_8b   : NousResearch/Meta-Llama-3.1-8B-Instruct (4-bit NF4)
  Optional quantization ablation (all 3 benchmarks, 1,500 items):
    - llama31_8b_bf16 : NousResearch/Meta-Llama-3.1-8B-Instruct (unquantized bf16)
  Strong 3-family open-weight judges (all 3 benchmarks, 1,500 items each = 4,500 calls total):
    - qwen25_32b   : Qwen/Qwen2.5-32B-Instruct (bf16 on A100-80GB, 4-bit NF4 on L4/A100-40GB)
    - gemma2_27b   : unsloth/gemma-2-27b-it-bnb-4bit (4-bit, fits L4 24GB & A100)
    - mistral_24b  : mistralai/Mistral-Small-24B-Instruct-2501 (bf16 on A100-80GB, 4-bit NF4 on L4/A100-40GB)
    - llama33_70b  : unsloth/Llama-3.3-70B-Instruct-bnb-4bit (4-bit ~40GB; A100-80GB only)

Usage (L4 24GB or A100 40GB — default 3 families: Qwen2.5-32B, Gemma-2-27B, Mistral-Small-24B + MOCHA 7B/8B):
  python scripts/run_x7_open_judges_gpu.py --sub-dir data/interim/x7_matched_500 --out-dir results/revised_x/x7_judges

Usage (A100 80GB — swap Mistral-24B for Llama-3.3-70B or run all 4):
  python scripts/run_x7_open_judges_gpu.py --models qwen25_7b llama31_8b qwen25_32b gemma2_27b llama33_70b
"""
from __future__ import annotations

import argparse
import gc
import re
import time
from pathlib import Path

import pandas as pd
import torch
from scipy.stats import spearmanr
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

SYSTEM_PROMPT = (
    "You are a strict NLP evaluation judge. Compare the Candidate text against the Reference text "
    "and rate how faithfully the Candidate preserves the Reference meaning on an integer scale from "
    "1 to 5 (1 = completely wrong or unrelated, 2 = major errors, 3 = partial meaning, 4 = minor "
    "errors, 5 = faithful). Output ONLY a single integer from 1 to 5 and nothing else."
)
SCORE_RE = re.compile(r"[1-5]")

REGISTRY = {
    "qwen25_7b": {
        "repo": "Qwen/Qwen2.5-7B-Instruct",
        "rev": "a09a35458c702b33eeacc393d103063234e8bc28",
        "prequant": False,
        "force_4bit": True,
        "default_benches": ["mocha"],
        "min_vram_gb": 8,
        "batch_l4": 8,
        "batch_a100": 16,
    },
    "llama31_8b": {
        "repo": "NousResearch/Meta-Llama-3.1-8B-Instruct",
        "rev": "d10aef7999a2b5ba950ab3974312feeedbfe0b77",
        "prequant": False,
        "force_4bit": True,
        "default_benches": ["mocha"],
        "min_vram_gb": 8,
        "batch_l4": 8,
        "batch_a100": 16,
    },
    "llama31_8b_bf16": {
        "repo": "NousResearch/Meta-Llama-3.1-8B-Instruct",
        "rev": "d10aef7999a2b5ba950ab3974312feeedbfe0b77",
        "prequant": False,
        "force_bf16": True,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 20,
        "batch_l4": 8,
        "batch_a100": 16,
    },
    "qwen25_32b": {
        "repo": "Qwen/Qwen2.5-32B-Instruct",
        "rev": "5ede1c97bbab6ce5cda5812790b4c0bdf99b18dd",
        "prequant": False,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 22,
        "bf16_vram_gb": 72,
        "batch_l4": 4,
        "batch_a100": 12,
    },
    "gemma2_27b": {
        "repo": "unsloth/gemma-2-27b-it-bnb-4bit",
        "rev": "d90a1933b762d68470a6b61274f80c44b733eda9",
        "prequant": True,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 20,
        "batch_l4": 4,
        "batch_a100": 12,
    },
    "mistral_24b": {
        "repo": "mistralai/Mistral-Small-24B-Instruct-2501",
        "rev": "8f4e4ef338fcc155464a42e15580e27a3bc91dd9",
        "prequant": False,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 18,
        "bf16_vram_gb": 60,
        "batch_l4": 4,
        "batch_a100": 12,
    },
    "llama33_70b": {
        "repo": "unsloth/Llama-3.3-70B-Instruct-bnb-4bit",
        "rev": "644fb67263c036423f7bdfa771cc43b3389eab45",
        "prequant": True,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 48,
        "batch_l4": 2,
        "batch_a100": 8,
    },
}


def format_prompt(tok, reference: str, candidate: str) -> str:
    user_msg = f"Reference:\n{str(reference)[:1200]}\nCandidate:\n{str(candidate)[:1200]}\nScore (1-5):"
    msgs_sys = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_msg}]
    try:
        return tok.apply_chat_template(msgs_sys, tokenize=False, add_generation_prompt=True)
    except Exception:
        # Gemma-2 chat template does not support a separate system role; fold into user message
        msgs_user = [{"role": "user", "content": f"{SYSTEM_PROMPT}\n\n{user_msg}"}]
        return tok.apply_chat_template(msgs_user, tokenize=False, add_generation_prompt=True)


def load_model_and_tok(spec: dict, vram_gb: float):
    repo, rev = spec["repo"], spec["rev"]
    tok = AutoTokenizer.from_pretrained(repo, revision=rev, padding_side="left")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    if spec["prequant"]:
        precision = "prequant_4bit"
        model = AutoModelForCausalLM.from_pretrained(
            repo, revision=rev, device_map="auto", torch_dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16
        )
    elif spec.get("force_bf16") or (not spec.get("force_4bit") and vram_gb >= spec.get("bf16_vram_gb", 999)):
        precision = "bf16"
        model = AutoModelForCausalLM.from_pretrained(
            repo, revision=rev, device_map="auto", torch_dtype=torch.bfloat16
        )
    else:
        precision = "4bit_nf4"
        compute_dtype = torch.bfloat16 if (torch.cuda.is_bf16_supported() and not spec.get("force_4bit")) else torch.float16
        bnb = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=compute_dtype,
            bnb_4bit_use_double_quant=True,
        )
        model = AutoModelForCausalLM.from_pretrained(
            repo, revision=rev, quantization_config=bnb, device_map="auto"
        )
    model.eval()
    return model, tok, precision


def run_model(tag: str, spec: dict, benches: list[str], sub_dir: Path, out_dir: Path, vram_gb: float, batch_override: int | None, overwrite: bool) -> list[dict]:
    todo_benches = [b for b in benches if overwrite or not (out_dir / f"judge_{tag}_{b}.parquet").exists()]
    if not todo_benches:
        print(f"[SKIP] {tag}: all requested benchmarks already exist in {out_dir}")
        return []
    if vram_gb < spec["min_vram_gb"]:
        print(f"[SKIP] {tag}: requires >= {spec['min_vram_gb']} GB VRAM (detected {vram_gb:.1f} GB)")
        return []

    t_load = time.time()
    print(f"\n=== Loading {tag}: {spec['repo']} @ {spec['rev'][:10]} (VRAM={vram_gb:.1f} GB) ===")
    model, tok, precision = load_model_and_tok(spec, vram_gb)
    load_s = time.time() - t_load
    bs = batch_override or (spec["batch_a100"] if vram_gb >= 38 else spec["batch_l4"])
    print(f"    loaded in {load_s:.1f}s | precision={precision} | batch_size={bs}")

    meta_rows = []
    for bench in todo_benches:
        df = pd.read_parquet(sub_dir / f"{bench}_500.parquet")
        prompts = [format_prompt(tok, r.reference, r.candidate) for r in df.itertuples(index=False)]
        t0 = time.time()
        scores, raws = [], []
        for i in range(0, len(prompts), bs):
            batch = prompts[i : i + bs]
            enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=1536).to(model.device)
            with torch.no_grad():
                gen = model.generate(
                    **enc,
                    do_sample=False,
                    max_new_tokens=8,
                    pad_token_id=tok.pad_token_id,
                )
            new_toks = gen[:, enc["input_ids"].shape[1] :]
            for txt in tok.batch_decode(new_toks, skip_special_tokens=True):
                m = SCORE_RE.search(txt)
                scores.append(int(m.group(0)) if m else None)
                raws.append(txt.strip())
            if ((i // bs) + 1) % 10 == 0 or i + bs >= len(prompts):
                print(f"  [{tag} | {bench}] {min(i + bs, len(prompts))}/{len(prompts)} ({time.time() - t0:.1f}s)")

        elapsed = time.time() - t0
        out_df = pd.DataFrame(
            {
                "item_id": df["item_id"],
                "judge_score": scores,
                "raw_output": raws,
                "model_id": spec["repo"],
                "revision": spec["rev"],
                "precision": precision,
            }
        )
        out_path = out_dir / f"judge_{tag}_{bench}.parquet"
        out_df.to_parquet(out_path, index=False)

        valid = out_df["judge_score"].notna()
        s_val = out_df.loc[valid, "judge_score"].astype(int)
        h_val = df.loc[valid.to_numpy(), "h"].astype(float)
        rho = float(spearmanr(s_val, h_val)[0]) if len(s_val) >= 3 and s_val.nunique() > 1 else float("nan")
        modal = float(s_val.value_counts().iloc[0] / len(s_val) * 100.0) if len(s_val) else float("nan")
        print(f"  -> Saved {out_path.name} | valid={valid.sum()}/{len(df)} | rho={rho:.3f} | modal={modal:.1f}% | {elapsed:.1f}s")
        meta_rows.append(
            {
                "tag": tag,
                "model_id": spec["repo"],
                "revision": spec["rev"],
                "precision": precision,
                "benchmark": bench,
                "n_items": len(df),
                "n_valid": int(valid.sum()),
                "rho_human": rho,
                "modal_share_pct": modal,
                "elapsed_sec": round(elapsed, 1),
                "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
            }
        )

    del model, tok
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    return meta_rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--models",
        nargs="+",
        default=["qwen25_7b", "llama31_8b", "qwen25_32b", "gemma2_27b", "mistral_24b"],
        choices=list(REGISTRY.keys()),
        help="Model tags to run (add llama33_70b on A100-80GB, or llama31_8b_bf16 for quant ablation)",
    )
    ap.add_argument("--benchmarks", nargs="+", default=None, help="Override default benchmarks per model")
    ap.add_argument("--sub-dir", default="data/interim/x7_matched_500")
    ap.add_argument("--out-dir", default="results/revised_x/x7_judges")
    ap.add_argument("--batch-size", type=int, default=None)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    sub_dir = Path(args.sub_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    vram_gb = (torch.cuda.get_device_properties(0).total_memory / (1024**3)) if torch.cuda.is_available() else 0.0
    print(f"GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NONE'} ({vram_gb:.1f} GB VRAM)")

    all_meta = []
    for tag in args.models:
        spec = REGISTRY[tag]
        benches = args.benchmarks if args.benchmarks else spec["default_benches"]
        all_meta.extend(run_model(tag, spec, benches, sub_dir, out_dir, vram_gb, args.batch_size, args.overwrite))

    if all_meta:
        df_m = pd.DataFrame(all_meta)
        mp = out_dir / "gpu_run_metadata.csv"
        if mp.exists():
            df_m = pd.concat([pd.read_csv(mp), df_m], ignore_index=True).drop_duplicates(subset=["tag", "benchmark"], keep="last")
        df_m.to_csv(mp, index=False)
        print("\n=== GPU Judge Run Summary ===")
        print(df_m[["tag", "precision", "benchmark", "n_valid", "rho_human", "modal_share_pct", "elapsed_sec"]].round(3).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
