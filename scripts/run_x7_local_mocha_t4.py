"""Colab T4 4-bit NF4 Local Judge Runner for MOCHA 500-item matched subset (X7).

Matches Appendix G settings exactly:
  - Qwen/Qwen2.5-7B-Instruct (rev a09a35458c702b33eeacc393d103063234e8bc28)
  - NousResearch/Meta-Llama-3.1-8B-Instruct (rev d10aef7999a2b5ba950ab3974312feeedbfe0b77)
  - 4-bit NF4, float16 compute, double quantization, greedy decoding, max_new_tokens=8,
    batch_size=8, 1,200-char truncation, exact 1-5 prompt.

Run on Colab T4 (16 GB):
  pip install -q transformers accelerate bitsandbytes pandas pyarrow
  python scripts/run_x7_local_mocha_t4.py --input data/interim/x7_matched_500/mocha_500.parquet --out-dir results/revised_x/x7_judges
"""
from __future__ import annotations

import argparse
import gc
import re
import time
from pathlib import Path

import pandas as pd
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

SYSTEM_PROMPT = (
    "You are a strict NLP evaluation judge. Compare the Candidate text against the Reference text "
    "and rate how faithfully the Candidate preserves the Reference meaning on an integer scale from "
    "1 to 5 (1 = completely wrong or unrelated, 2 = major errors, 3 = partial meaning, 4 = minor "
    "errors, 5 = faithful). Output ONLY a single integer from 1 to 5 and nothing else."
)
SCORE_RE = re.compile(r"[1-5]")

MODELS = [
    ("qwen25_7b", "Qwen/Qwen2.5-7B-Instruct", "a09a35458c702b33eeacc393d103063234e8bc28"),
    ("llama31_8b", "NousResearch/Meta-Llama-3.1-8B-Instruct", "d10aef7999a2b5ba950ab3974312feeedbfe0b77"),
]


def score_model(tag: str, model_id: str, revision: str, df: pd.DataFrame, out_dir: Path, batch_size: int = 8) -> None:
    t0 = time.time()
    print(f"=== Loading {model_id} @ {revision[:10]} (4-bit NF4) ===")
    bnb = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_use_double_quant=True,
    )
    tok = AutoTokenizer.from_pretrained(model_id, revision=revision, padding_side="left")
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(
        model_id, revision=revision, quantization_config=bnb, device_map="auto"
    )
    model.eval()

    prompts = []
    for row in df.itertuples(index=False):
        user_msg = f"Reference:\n{str(row.reference)[:1200]}\nCandidate:\n{str(row.candidate)[:1200]}\nScore (1-5):"
        msgs = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_msg}]
        prompts.append(tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True))

    scores, raws = [], []
    for i in range(0, len(prompts), batch_size):
        batch = prompts[i : i + batch_size]
        enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=1536).to(model.device)
        with torch.no_grad():
            gen = model.generate(
                **enc,
                do_sample=False,
                max_new_tokens=8,
                pad_token_id=tok.pad_token_id,
            )
        new_toks = gen[:, enc["input_ids"].shape[1] :]
        decoded = tok.batch_decode(new_toks, skip_special_tokens=True)
        for txt in decoded:
            m = SCORE_RE.search(txt)
            scores.append(int(m.group(0)) if m else None)
            raws.append(txt.strip())
        if (i // batch_size + 1) % 10 == 0 or i + batch_size >= len(prompts):
            print(f"  [{tag}] {min(i + batch_size, len(prompts))}/{len(prompts)} ({time.time() - t0:.1f}s)")

    out = pd.DataFrame(
        {"item_id": df["item_id"], "judge_score": scores, "raw_output": raws, "model_id": model_id, "revision": revision}
    )
    out_path = out_dir / f"judge_{tag}_mocha.parquet"
    out.to_parquet(out_path, index=False)
    print(f"Saved {out_path} | valid={out['judge_score'].notna().sum()}/{len(out)} | elapsed={time.time() - t0:.1f}s")

    del model, tok
    gc.collect()
    torch.cuda.empty_cache()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/interim/x7_matched_500/mocha_500.parquet")
    ap.add_argument("--out-dir", default="results/revised_x/x7_judges")
    ap.add_argument("--batch-size", type=int, default=8)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_parquet(args.input)
    for tag, mid, rev in MODELS:
        score_model(tag, mid, rev, df, out_dir, batch_size=args.batch_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
