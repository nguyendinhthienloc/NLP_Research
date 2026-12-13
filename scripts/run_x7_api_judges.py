"""Resumable API Judge Runner for X7 (GPT mini, Claude Sonnet, Gemini Flash) on matched 500-item subsets
of MOCHA, SummEval, and SEAHORSE VI (total ~4,500 calls across all 3 models x 3 benchmarks).

Uses pure `requests` (zero extra SDK installs), exact Appendix G prompt, deterministic decoding
(temperature=0, max_tokens=8), 1,200-char truncation matching local judges, resumable JSONL cache,
and token/cost accounting.

Usage:
  Set environment variables (only those you want to run):
    OPENAI_API_KEY=...
    ANTHROPIC_API_KEY=...
    GEMINI_API_KEY=...
  Run:
    uv run --project envs/eval-torch python -I scripts/run_x7_api_judges.py \
      --providers openai anthropic gemini \
      --openai-model gpt-4.1-mini-2025-04-14 \
      --anthropic-model claude-sonnet-4-20250514 \
      --gemini-model gemini-2.5-flash

Outputs:
  results/revised_x/x7_judges/judge_<tag>_<benchmark>.jsonl   (resumable cache)
  results/revised_x/x7_judges/judge_<tag>_<benchmark>.parquet (clean scores)
  results/revised_x/x7_judges/api_run_metadata.csv            (model IDs, parse rates, token counts)
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
import requests

from mcaudit.paths import RESULTS, ROOT

SUB_DIR = ROOT / "data" / "interim" / "x7_matched_500"
OUT_DIR = RESULTS / "revised_x" / "x7_judges"

SYSTEM_PROMPT = (
    "You are a strict NLP evaluation judge. Compare the Candidate text against the Reference text "
    "and rate how faithfully the Candidate preserves the Reference meaning on an integer scale from "
    "1 to 5 (1 = completely wrong or unrelated, 2 = major errors, 3 = partial meaning, 4 = minor "
    "errors, 5 = faithful). Output ONLY a single integer from 1 to 5 and nothing else."
)

SCORE_RE = re.compile(r"[1-5]")


def make_user_prompt(reference: str, candidate: str) -> str:
    ref = str(reference)[:1200]
    cand = str(candidate)[:1200]
    return f"Reference:\n{ref}\nCandidate:\n{cand}\nScore (1-5):"


def parse_score(text: str) -> int | None:
    m = SCORE_RE.search(text or "")
    return int(m.group(0)) if m else None


def call_openai(model: str, user_prompt: str, api_key: str) -> tuple[str, int, int]:
    r = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": model,
            "temperature": 0.0,
            "max_tokens": 8,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        },
        timeout=45,
    )
    r.raise_for_status()
    data = r.json()
    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    return text, int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))


def call_anthropic(model: str, user_prompt: str, api_key: str) -> tuple[str, int, int]:
    r = requests.post(
        "https://api.anthropic.com/v1/messages",
        headers={
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
        json={
            "model": model,
            "max_tokens": 8,
            "temperature": 0.0,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": user_prompt}],
        },
        timeout=45,
    )
    r.raise_for_status()
    data = r.json()
    text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
    usage = data.get("usage", {})
    return text, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))


def call_gemini(model: str, user_prompt: str, api_key: str) -> tuple[str, int, int]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    r = requests.post(
        url,
        headers={"Content-Type": "application/json"},
        json={
            "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.0, "maxOutputTokens": 8},
        },
        timeout=45,
    )
    r.raise_for_status()
    data = r.json()
    cands = data.get("candidates", [])
    text = ""
    if cands:
        parts = cands[0].get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts)
    usage = data.get("usageMetadata", {})
    return text, int(usage.get("promptTokenCount", 0)), int(usage.get("candidatesTokenCount", 0))


def call_with_retry(fn, model: str, user_prompt: str, api_key: str, max_retries: int = 5) -> tuple[str, int, int]:
    for attempt in range(max_retries):
        try:
            return fn(model, user_prompt, api_key)
        except Exception as exc:
            if attempt == max_retries - 1:
                raise
            wait = min(30.0, 1.5 * (2**attempt))
            print(f"    retry {attempt + 1}/{max_retries} after {wait:.1f}s ({exc})")
            time.sleep(wait)
    raise RuntimeError("unreachable")


def run_one(provider: str, tag: str, model: str, bench: str, api_key: str, sleep_s: float) -> dict:
    call_fn = {"openai": call_openai, "anthropic": call_anthropic, "gemini": call_gemini}[provider]
    df = pd.read_parquet(SUB_DIR / f"{bench}_500.parquet")
    cache_path = OUT_DIR / f"judge_{tag}_{bench}.jsonl"
    done: dict[str, dict] = {}
    if cache_path.exists():
        for line in cache_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                done[rec["item_id"]] = rec

    remaining = df[~df["item_id"].isin(done)]
    print(f"  [{tag} | {bench}] model={model} | cached={len(done)}/{len(df)} | to_call={len(remaining)}")
    with cache_path.open("a", encoding="utf-8") as fh:
        for idx, row in enumerate(remaining.itertuples(index=False), start=1):
            up = make_user_prompt(row.reference, row.candidate)
            raw_txt, tok_in, tok_out = call_with_retry(call_fn, model, up, api_key)
            sc = parse_score(raw_txt)
            rec = {
                "item_id": row.item_id,
                "judge_score": sc,
                "raw_output": raw_txt,
                "input_tokens": tok_in,
                "output_tokens": tok_out,
                "model_id": model,
            }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            done[row.item_id] = rec
            if idx % 50 == 0 or idx == len(remaining):
                print(f"    progress {len(done)}/{len(df)}")
            if sleep_s > 0:
                time.sleep(sleep_s)

    out_df = pd.DataFrame([done[iid] for iid in df["item_id"]])
    out_df.to_parquet(OUT_DIR / f"judge_{tag}_{bench}.parquet", index=False)
    n_valid = int(out_df["judge_score"].notna().sum())
    return {
        "provider": provider,
        "tag": tag,
        "model_id": model,
        "benchmark": bench,
        "n_items": len(out_df),
        "n_valid": n_valid,
        "parse_fail_pct": 100.0 * (len(out_df) - n_valid) / max(len(out_df), 1),
        "total_input_tokens": int(out_df["input_tokens"].sum()),
        "total_output_tokens": int(out_df["output_tokens"].sum()),
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--providers", nargs="+", default=["openai", "anthropic", "gemini"], choices=["openai", "anthropic", "gemini"])
    ap.add_argument("--benchmarks", nargs="+", default=["mocha", "summeval", "seahorse_vi"])
    ap.add_argument("--openai-model", default="gpt-4.1-mini-2025-04-14")
    ap.add_argument("--anthropic-model", default="claude-sonnet-4-20250514")
    ap.add_argument("--gemini-model", default="gemini-2.5-flash")
    ap.add_argument("--sleep", type=float, default=0.05)
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    specs = {
        "openai": ("gpt_mini", args.openai_model, os.environ.get("OPENAI_API_KEY", "")),
        "anthropic": ("claude_sonnet", args.anthropic_model, os.environ.get("ANTHROPIC_API_KEY", "")),
        "gemini": ("gemini_flash", args.gemini_model, os.environ.get("GEMINI_API_KEY", "")),
    }
    meta_rows = []
    for prov in args.providers:
        tag, model, key = specs[prov]
        if not key:
            print(f"[SKIP] {prov} ({model}): missing API key env var.")
            continue
        for bench in args.benchmarks:
            meta_rows.append(run_one(prov, tag, model, bench, key, args.sleep))

    if meta_rows:
        df_meta = pd.DataFrame(meta_rows)
        meta_path = OUT_DIR / "api_run_metadata.csv"
        if meta_path.exists():
            old = pd.read_csv(meta_path)
            df_meta = pd.concat([old, df_meta], ignore_index=True).drop_duplicates(subset=["tag", "benchmark"], keep="last")
        df_meta.to_csv(meta_path, index=False)
        print("\n=== API Judge Run Summary ===")
        print(df_meta.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
