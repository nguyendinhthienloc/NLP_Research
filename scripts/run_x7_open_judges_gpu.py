"""Open-Weight 5-Family Judge Runner for X7 (Zero Paid API Calls, Colab L4 24GB / A100 40GB / A100 80GB).

Existing small baselines (complete MOCHA 500 only; SummEval & SEAHORSE VI already done):
  - qwen25_7b    : Qwen/Qwen2.5-7B-Instruct (4-bit NF4)
  - llama31_8b   : NousResearch/Meta-Llama-3.1-8B-Instruct (4-bit NF4)

3 brand-new stronger open-weight families (all verified gated=False, pinned HF SHAs, 1,500 items each):
  - gpt_oss_20b  : openai/gpt-oss-20b (OpenAI open-weight, 21B MoE / 3.6B active, mxfp4, ~14 GB)
  - gpt_oss_120b : openai/gpt-oss-120b (OpenAI open-weight, 117B MoE / 5.1B active, mxfp4, ~65 GB; A100-80GB)
  - gemma4_26b   : google/gemma-4-26B-A4B-it (Google Gemma 4 MoE, 4B active, 4-bit NF4 ~16 GB or bf16 on 80GB)
  - gemma4_31b   : google/gemma-4-31B-it (Google Gemma 4 dense 31B, 4-bit NF4 ~19 GB or bf16 on 80GB)
  - gemma2_27b   : unsloth/gemma-2-27b-it-bnb-4bit (Google Gemma 2 dense 27B fallback, prequant 4-bit)
  - mistral_24b  : mistralai/Mistral-Small-24B-Instruct-2501 (Mistral 24B dense, 4-bit NF4 ~14 GB or bf16 on 80GB)

Optional extras:
  - llama31_8b_bf16 : NousResearch/Meta-Llama-3.1-8B-Instruct (unquantized bf16 quant ablation)
  - qwen25_32b      : Qwen/Qwen2.5-32B-Instruct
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
        "arch_loader": "causal",
        "prequant": False,
        "force_4bit": True,
        "max_new_tokens": 8,
        "default_benches": ["mocha"],
        "min_vram_gb": 8,
        "batch_l4": 8,
        "batch_a100": 16,
    },
    "llama31_8b": {
        "repo": "NousResearch/Meta-Llama-3.1-8B-Instruct",
        "rev": "d10aef7999a2b5ba950ab3974312feeedbfe0b77",
        "arch_loader": "causal",
        "prequant": False,
        "force_4bit": True,
        "max_new_tokens": 8,
        "default_benches": ["mocha"],
        "min_vram_gb": 8,
        "batch_l4": 8,
        "batch_a100": 16,
    },
    "llama31_8b_bf16": {
        "repo": "NousResearch/Meta-Llama-3.1-8B-Instruct",
        "rev": "d10aef7999a2b5ba950ab3974312feeedbfe0b77",
        "arch_loader": "causal",
        "prequant": False,
        "force_bf16": True,
        "max_new_tokens": 8,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 20,
        "batch_l4": 8,
        "batch_a100": 16,
    },
    "gpt_oss_20b": {
        "repo": "openai/gpt-oss-20b",
        "rev": "6cee5e81ee83917806bbde320786a8fb61efebee",
        "arch_loader": "causal",
        "prequant": True,
        "is_reasoning": True,
        "max_new_tokens": 128,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 16,
        "batch_l4": 8,
        "batch_a100": 16,
    },
    "gpt_oss_120b": {
        "repo": "openai/gpt-oss-120b",
        "rev": "b5c939de8f754692c1647ca79fbf85e8c1e70f8a",
        "arch_loader": "causal",
        "prequant": True,
        "is_reasoning": True,
        "max_new_tokens": 128,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 70,
        "batch_l4": 2,
        "batch_a100": 8,
    },
    "gemma4_26b": {
        "repo": "google/gemma-4-26B-A4B-it",
        "rev": "4d7ae4984b44a9c4d1de0a7a42c39cbbf2c55a30",
        "arch_loader": "img2txt",
        "prequant": False,
        "max_new_tokens": 16,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 18,
        "bf16_vram_gb": 68,
        "batch_l4": 4,
        "batch_a100": 12,
    },
    "gemma4_31b": {
        "repo": "google/gemma-4-31B-it",
        "rev": "842da3794e766b6476f683a27a078177605f31ce",
        "arch_loader": "img2txt",
        "prequant": False,
        "max_new_tokens": 16,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 22,
        "bf16_vram_gb": 72,
        "batch_l4": 4,
        "batch_a100": 8,
    },
    "gemma2_27b": {
        "repo": "unsloth/gemma-2-27b-it-bnb-4bit",
        "rev": "d90a1933b762d68470a6b61274f80c44b733eda9",
        "arch_loader": "causal",
        "prequant": True,
        "max_new_tokens": 8,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 20,
        "batch_l4": 4,
        "batch_a100": 12,
    },
    "mistral_24b": {
        "repo": "mistralai/Mistral-Small-24B-Instruct-2501",
        "rev": "8f4e4ef338fcc155464a42e15580e27a3bc91dd9",
        "arch_loader": "causal",
        "prequant": False,
        "max_new_tokens": 8,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 18,
        "bf16_vram_gb": 60,
        "batch_l4": 4,
        "batch_a100": 12,
    },
    "qwen25_32b": {
        "repo": "Qwen/Qwen2.5-32B-Instruct",
        "rev": "5ede1c97bbab6ce5cda5812790b4c0bdf99b18dd",
        "arch_loader": "causal",
        "prequant": False,
        "max_new_tokens": 8,
        "default_benches": ["mocha", "summeval", "seahorse_vi"],
        "min_vram_gb": 22,
        "bf16_vram_gb": 72,
        "batch_l4": 4,
        "batch_a100": 12,
    },
}


def extract_score(raw: str, is_reasoning: bool = False) -> int | None:
    txt = (raw or "").strip()
    if not txt:
        return None
    if is_reasoning:
        # Handle Harmony / channel markers (e.g., <|channel|>final<|message|>4) or </think>
        for marker in ("<|channel|>final<|message|>", "assistantfinal", "</think>"):
            if marker in txt:
                txt = txt.split(marker)[-1].strip()
        # Take the LAST standalone 1-5 digit if reasoning preceded final answer
        matches = SCORE_RE.findall(txt)
        return int(matches[-1]) if matches else None
    m = SCORE_RE.search(txt)
    return int(m.group(0)) if m else None


def format_prompt(tok, reference: str, candidate: str, spec: dict) -> str:
    user_msg = f"Reference:\n{str(reference)[:1200]}\nCandidate:\n{str(candidate)[:1200]}\nScore (1-5):"
    msgs_sys = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_msg}]
    kwargs = {"tokenize": False, "add_generation_prompt": True}
    if spec.get("is_reasoning"):
        kwargs["reasoning_effort"] = "low"
    try:
        return tok.apply_chat_template(msgs_sys, **kwargs)
    except TypeError:
        kwargs.pop("reasoning_effort", None)
        try:
            return tok.apply_chat_template(msgs_sys, **kwargs)
        except Exception:
            msgs_user = [{"role": "user", "content": f"{SYSTEM_PROMPT}\n\n{user_msg}"}]
            return tok.apply_chat_template(msgs_user, **kwargs)
    except Exception:
        kwargs.pop("reasoning_effort", None)
        msgs_user = [{"role": "user", "content": f"{SYSTEM_PROMPT}\n\n{user_msg}"}]
        return tok.apply_chat_template(msgs_user, **kwargs)


def load_model_and_tok(spec: dict, vram_gb: float):
    repo = spec["repo"]
    tok = AutoTokenizer.from_pretrained(repo, padding_side="left")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    if spec.get("arch_loader") == "img2txt":
        from transformers import AutoModelForImageTextToText
        loader_cls = AutoModelForImageTextToText
    else:
        loader_cls = AutoModelForCausalLM

    if spec["prequant"]:
        precision = "prequant_native"
        model = loader_cls.from_pretrained(repo, device_map="auto", torch_dtype="auto")
    elif spec.get("force_bf16") or (not spec.get("force_4bit") and vram_gb >= spec.get("bf16_vram_gb", 999)):
        precision = "bf16"
        model = loader_cls.from_pretrained(repo, device_map="auto", torch_dtype=torch.bfloat16)
    else:
        precision = "4bit_nf4"
        compute_dtype = torch.bfloat16 if (torch.cuda.is_bf16_supported() and not spec.get("force_4bit")) else torch.float16
        bnb = BitsAndBytesConfig(
            load_in_4bit=True,
            bnb_4bit_quant_type="nf4",
            bnb_4bit_compute_dtype=compute_dtype,
            bnb_4bit_use_double_quant=True,
        )
        model = loader_cls.from_pretrained(repo, quantization_config=bnb, device_map="auto")
    model.eval()
    return model, tok, precision


def run_model(tag: str, spec: dict, benches: list[str], sub_dir: Path, out_dir: Path, vram_gb: float, batch_override: int | None, overwrite: bool) -> list[dict]:
    todo_benches = [b for b in benches if overwrite or not (out_dir / f"judge_{tag}_{b}.parquet").exists()]
    if not todo_benches:
        print(f"[SKIP] {tag}: all requested benchmarks already exist in {out_dir}", flush=True)
        return []
    if vram_gb < spec["min_vram_gb"]:
        print(f"[SKIP] {tag}: requires >= {spec['min_vram_gb']} GB VRAM (detected {vram_gb:.1f} GB)", flush=True)
        return []

    t_load = time.time()
    print(f"\n=== Loading {tag}: {spec['repo']} (VRAM={vram_gb:.1f} GB) ===", flush=True)
    model, tok, precision = load_model_and_tok(spec, vram_gb)
    load_s = time.time() - t_load
    bs = batch_override or (spec["batch_a100"] if vram_gb >= 38 else spec["batch_l4"])
    print(f"    loaded in {load_s:.1f}s | precision={precision} | batch_size={bs}", flush=True)

    meta_rows = []
    for bench in todo_benches:
        df = pd.read_parquet(sub_dir / f"{bench}_500.parquet")
        prompts = [format_prompt(tok, r.reference, r.candidate, spec) for r in df.itertuples(index=False)]
        t0 = time.time()
        scores, raws = [], []
        for i in range(0, len(prompts), bs):
            batch = prompts[i : i + bs]
            enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=1536).to(model.device)
            with torch.no_grad():
                gen = model.generate(
                    **enc,
                    do_sample=False,
                    max_new_tokens=spec["max_new_tokens"],
                    pad_token_id=tok.pad_token_id,
                )
            new_toks = gen[:, enc["input_ids"].shape[1] :]
            for txt in tok.batch_decode(new_toks, skip_special_tokens=True):
                scores.append(extract_score(txt, is_reasoning=bool(spec.get("is_reasoning"))))
                raws.append(txt.strip())
            if ((i // bs) + 1) % 10 == 0 or i + bs >= len(prompts):
                print(f"  [{tag} | {bench}] {min(i + bs, len(prompts))}/{len(prompts)} ({time.time() - t0:.1f}s)", flush=True)

        elapsed = time.time() - t0
        out_df = pd.DataFrame(
            {
                "item_id": df["item_id"],
                "judge_score": scores,
                "raw_output": raws,
                "model_id": spec["repo"],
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
        print(f"  -> Saved {out_path.name} | valid={valid.sum()}/{len(df)} | rho={rho:.3f} | modal={modal:.1f}% | {elapsed:.1f}s", flush=True)
        meta_rows.append(
            {
                "tag": tag,
                "model_id": spec["repo"],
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
        default=["qwen25_7b", "llama31_8b", "gpt_oss_20b", "gemma4_26b", "mistral_24b"],
        choices=list(REGISTRY.keys()),
    )
    ap.add_argument("--benchmarks", nargs="+", default=None)
    ap.add_argument("--sub-dir", default="/content/x7_matched_500")
    ap.add_argument("--out-dir", default="/content/x7_judges")
    ap.add_argument("--batch-size", type=int, default=None)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    sub_dir = Path(args.sub_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    vram_gb = (torch.cuda.get_device_properties(0).total_memory / (1024**3)) if torch.cuda.is_available() else 0.0
    print(f"GPU: {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NONE'} ({vram_gb:.1f} GB VRAM)", flush=True)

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
        print("\n=== GPU Judge Run Summary ===", flush=True)
        print(df_m[["tag", "precision", "benchmark", "n_valid", "rho_human", "modal_share_pct", "elapsed_sec"]].round(3).to_string(index=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
