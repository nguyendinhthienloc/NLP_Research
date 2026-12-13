"""Concurrent, Resumable Judge Runner for Alliance Canada Aleph Inference Gateway on Vulcan
(https://inference.vulcan.alliancecan.ca/v1) — Zero Paid API Calls, 3 Distinct Open-Weight Families.

Follows every best practice in `Alliance llm-v1.zip` (skills/alliance-llm/SKILL.md):
  - Reads key from ALEPH_API_KEY / TYK_KEY env var, ./.env, or ~/.aleph_tyk.env (never prints key).
  - Supports 3 ready distinct families by default:
      * qwen38-27b    (Qwen/Qwen3.8-27B-FP8, dense 27B, thinking off)
      * gpt-oss-120b  (openai/gpt-oss-120b, 117B MoE / 5.1B active, reasoning_effort=low)
      * gemma-4-31b   (google/gemma-4-31B-it, dense 31B, FP8)
  - Sends a warm-up check first; handles 503 (model_scaled_to_zero / model_not_ready /
    insufficient_capacity) using Retry-After within a bounded deadline; backs off on 429;
    never retries 400/404.
  - Runs a bounded ThreadPoolExecutor (default 6 workers) with resumable per-item JSONL caching.
  - Logs `system_fingerprint`, `resources` (GPU/node), `usage`, latency, and parse rate per call.

Usage:
  1. Put `ALEPH_API_KEY=...` in a git-ignored `.env` (or export ALEPH_API_KEY in your shell).
  2. Test 1 call:
       uv run --project envs/eval-torch python -I scripts/run_x7_vulcan_judges.py --smoke-test
  3. Full run (3 models x 3 matched 500-item subsets = 4,500 calls, ~3-5 min):
       uv run --project envs/eval-torch python -I scripts/run_x7_vulcan_judges.py
  4. Generate Table 15 (X7), Table 17 (X8), and X9:
       uv run --project envs/eval-torch python -I scripts/run_x8_x9_api_ppi.py
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests
from scipy.stats import spearmanr

from mcaudit.paths import RESULTS, ROOT

BASE_URL = "https://inference.vulcan.alliancecan.ca/v1/chat/completions"
SUB_DIR = ROOT / "data" / "interim" / "x7_matched_500"
OUT_DIR = RESULTS / "revised_x" / "x7_judges"

SYSTEM_PROMPT = (
    "You are a strict NLP evaluation judge. Compare the Candidate text against the Reference text "
    "and rate how faithfully the Candidate preserves the Reference meaning on an integer scale from "
    "1 to 5 (1 = completely wrong or unrelated, 2 = major errors, 3 = partial meaning, 4 = minor "
    "errors, 5 = faithful). Output ONLY a single integer from 1 to 5 and nothing else."
)
SCORE_RE = re.compile(r"[1-5]")

MODEL_SPECS = {
    "qwen38-27b": {
        "tag": "vulcan_qwen38_27b",
        "extra_body": {"chat_template_kwargs": {"enable_thinking": False}},
        "max_tokens": 16,
    },
    "qwen35-122b": {
        "tag": "vulcan_qwen35_122b",
        "extra_body": {"chat_template_kwargs": {"enable_thinking": False}},
        "max_tokens": 16,
    },
    "qwen4-35b-a3b": {
        "tag": "vulcan_qwen4_35b",
        "extra_body": {"chat_template_kwargs": {"enable_thinking": False}},
        "max_tokens": 16,
    },
    "gpt-oss-120b": {
        "tag": "vulcan_gpt_oss_120b",
        # Reasoning model: allow enough tokens for minimal reasoning + final digit
        "extra_body": {"reasoning_effort": "low"},
        "max_tokens": 128,
    },
    "gpt-oss-20b": {
        "tag": "vulcan_gpt_oss_20b",
        "extra_body": {"reasoning_effort": "low"},
        "max_tokens": 128,
    },
    "gemma-4-31b": {
        "tag": "vulcan_gemma4_31b",
        "extra_body": {},
        "max_tokens": 16,
    },
    "gemma-4-26b-a4b": {
        "tag": "vulcan_gemma4_26b",
        "extra_body": {},
        "max_tokens": 16,
    },
    "aya-expanse-8b": {
        "tag": "vulcan_aya_expanse_8b",
        "extra_body": {},
        "max_tokens": 16,
    },
}


def load_aleph_key() -> tuple[str, str]:
    """Resolve API key from env, ./.env, or ~/.aleph_tyk.env. Returns (key, source_label)."""
    for env_name in ("ALEPH_API_KEY", "TYK_KEY"):
        val = os.environ.get(env_name, "").strip()
        if val:
            return val, f"env:{env_name}"

    for cand in (ROOT / ".env", Path.home() / ".aleph_tyk.env"):
        if cand.exists():
            for line in cand.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip().removeprefix("export ").strip()
                v = v.strip().strip('"').strip("'")
                if k in ("ALEPH_API_KEY", "TYK_KEY") and v:
                    return v, str(cand)
    return "", ""


def make_user_prompt(reference: str, candidate: str) -> str:
    return f"Reference:\n{str(reference)[:1200]}\nCandidate:\n{str(candidate)[:1200]}\nScore (1-5):"


def parse_score(text: str) -> int | None:
    if not text:
        return None
    # Prefer a standalone digit 1-5 on its own or at the end if the model emitted brief prose
    stripped = text.strip()
    if stripped in ("1", "2", "3", "4", "5"):
        return int(stripped)
    m = SCORE_RE.search(stripped)
    return int(m.group(0)) if m else None


def call_aleph(
    model: str,
    user_prompt: str,
    api_key: str,
    spec: dict,
    deadline_s: float = 300.0,
) -> dict:
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.0,
        "seed": 20261213,
        "max_tokens": spec["max_tokens"],
        **spec["extra_body"],
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    t_start = time.time()
    attempt = 0

    while True:
        attempt += 1
        remaining = deadline_s - (time.time() - t_start)
        if remaining <= 0:
            raise TimeoutError(f"Deadline ({deadline_s}s) exceeded for {model}")
        try:
            t0 = time.time()
            r = requests.post(BASE_URL, headers=headers, json=payload, timeout=min(120.0, max(10.0, remaining)))
            latency_ms = (time.time() - t0) * 1000.0
        except requests.RequestException as exc:
            wait = min(20.0, 2.0 * attempt)
            if time.time() - t_start + wait >= deadline_s:
                raise
            time.sleep(wait)
            continue

        if r.status_code == 200:
            data = r.json()
            msg = data["choices"][0]["message"]
            content = msg.get("content") or ""
            usage = data.get("usage") or {}
            return {
                "raw_output": content.strip(),
                "judge_score": parse_score(content),
                "input_tokens": int(usage.get("prompt_tokens", 0)),
                "output_tokens": int(usage.get("completion_tokens", 0)),
                "system_fingerprint": str(data.get("system_fingerprint", "")),
                "resources": json.dumps(data.get("resources", {}), ensure_ascii=False),
                "latency_ms": round(latency_ms, 1),
            }

        # Never retry 400/401/404
        if r.status_code in (400, 401, 403, 404):
            raise RuntimeError(f"HTTP {r.status_code} for {model}: {r.text[:300]}")

        # Retryable: 429 or 503 (scaled_to_zero / not_ready / insufficient_capacity) or 5xx
        retry_after = r.headers.get("Retry-After")
        if retry_after and retry_after.isdigit():
            wait = float(retry_after)
        elif r.status_code == 429:
            wait = min(30.0, 2.0 * (1.6 ** min(attempt, 6)))
        else:
            wait = min(30.0, 3.0 * attempt)
        if time.time() - t_start + wait >= deadline_s:
            raise RuntimeError(f"HTTP {r.status_code} exhausted deadline for {model}: {r.text[:250]}")
        time.sleep(wait)


def run_benchmark(model: str, bench: str, api_key: str, workers: int, deadline_s: float) -> dict:
    spec = MODEL_SPECS[model]
    tag = spec["tag"]
    df = pd.read_parquet(SUB_DIR / f"{bench}_500.parquet")
    cache_path = OUT_DIR / f"judge_{tag}_{bench}.jsonl"

    done: dict[str, dict] = {}
    if cache_path.exists():
        for line in cache_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = json.loads(line)
                done[rec["item_id"]] = rec

    remaining = df[~df["item_id"].isin(done)]
    print(f"  [{model} | {bench}] cached={len(done)}/{len(df)} | to_call={len(remaining)} | workers={workers}", flush=True)

    t_bench = time.time()
    if len(remaining) > 0:
        # Warm-up 1 call before launching pool
        first = remaining.iloc[0]
        w_res = call_aleph(model, make_user_prompt(first["reference"], first["candidate"]), api_key, spec, deadline_s=max(deadline_s, 600.0))
        rec0 = {"item_id": first["item_id"], "model_id": model, **w_res}
        with cache_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec0, ensure_ascii=False) + "\n")
        done[rec0["item_id"]] = rec0
        print(f"    warm-up OK: score={rec0['judge_score']} raw={rec0['raw_output']!r} latency={rec0['latency_ms']}ms fp={rec0['system_fingerprint']}", flush=True)

        rest = remaining.iloc[1:]
        if len(rest) > 0:
            lock = threading.Lock()
            completed_now = 1
            with cache_path.open("a", encoding="utf-8") as fh, ThreadPoolExecutor(max_workers=workers) as pool:
                futs = {
                    pool.submit(
                        call_aleph, model, make_user_prompt(row.reference, row.candidate), api_key, spec, deadline_s
                    ): row.item_id
                    for row in rest.itertuples(index=False)
                }
                for fut in as_completed(futs):
                    iid = futs[fut]
                    res = fut.result()
                    rec = {"item_id": iid, "model_id": model, **res}
                    with lock:
                        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        fh.flush()
                        done[iid] = rec
                        completed_now += 1
                        if completed_now % 50 == 0 or len(done) == len(df):
                            print(f"    [{model} | {bench}] {len(done)}/{len(df)} ({time.time() - t_bench:.1f}s)", flush=True)

    out_df = pd.DataFrame([done[iid] for iid in df["item_id"]])
    out_path = OUT_DIR / f"judge_{tag}_{bench}.parquet"
    out_df.to_parquet(out_path, index=False)

    valid = out_df["judge_score"].notna()
    s_val = out_df.loc[valid, "judge_score"].astype(int)
    h_val = df.loc[valid.to_numpy(), "h"].astype(float)
    rho = float(spearmanr(s_val, h_val)[0]) if len(s_val) >= 3 and s_val.nunique() > 1 else float("nan")
    modal = float(s_val.value_counts().iloc[0] / len(s_val) * 100.0) if len(s_val) else float("nan")
    elapsed = time.time() - t_bench
    print(f"  -> Saved {out_path.name} | valid={valid.sum()}/{len(df)} | rho={rho:.3f} | modal={modal:.1f}% | {elapsed:.1f}s", flush=True)

    return {
        "model_id": model,
        "tag": tag,
        "benchmark": bench,
        "n_items": len(df),
        "n_valid": int(valid.sum()),
        "parse_fail_pct": round(100.0 * (len(df) - int(valid.sum())) / max(len(df), 1), 2),
        "rho_human": round(rho, 4),
        "modal_share_pct": round(modal, 2),
        "total_input_tokens": int(out_df["input_tokens"].sum()),
        "total_output_tokens": int(out_df["output_tokens"].sum()),
        "median_latency_ms": round(float(out_df["latency_ms"].median()), 1),
        "system_fingerprint": str(out_df["system_fingerprint"].iloc[0]),
        "resources": str(out_df["resources"].iloc[0]),
        "elapsed_sec": round(elapsed, 1),
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--models",
        nargs="+",
        default=["qwen38-27b", "gpt-oss-120b", "gemma-4-31b"],
        choices=list(MODEL_SPECS.keys()),
    )
    ap.add_argument("--benchmarks", nargs="+", default=["mocha", "summeval", "seahorse_vi"])
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--deadline", type=float, default=300.0)
    ap.add_argument("--smoke-test", action="store_true", help="Run 1 test call per selected model and exit")
    args = ap.parse_args()

    api_key, key_src = load_aleph_key()
    if not api_key:
        print("[ERROR] No Aleph key found. Set ALEPH_API_KEY in env or in git-ignored .env (from Vulcan ~/.aleph_tyk.env).")
        return 1
    print(f"Loaded Aleph key from {key_src} (masked: {api_key[:4]}...{api_key[-4:]})", flush=True)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    if args.smoke_test:
        df0 = pd.read_parquet(SUB_DIR / "mocha_500.parquet").iloc[0]
        up = make_user_prompt(df0["reference"], df0["candidate"])
        for m in args.models:
            res = call_aleph(m, up, api_key, MODEL_SPECS[m], deadline_s=args.deadline)
            print(f"[SMOKE] {m:16s} -> score={res['judge_score']} raw={res['raw_output']!r} latency={res['latency_ms']}ms fp={res['system_fingerprint']} res={res['resources']}")
        return 0

    meta_rows = []
    for m in args.models:
        for b in args.benchmarks:
            meta_rows.append(run_benchmark(m, b, api_key, args.workers, args.deadline))

    df_meta = pd.DataFrame(meta_rows)
    mp = OUT_DIR / "vulcan_run_metadata.csv"
    if mp.exists():
        df_meta = pd.concat([pd.read_csv(mp), df_meta], ignore_index=True).drop_duplicates(subset=["model_id", "benchmark"], keep="last")
    df_meta.to_csv(mp, index=False)
    print("\n=== Vulcan Aleph Judge Run Summary ===")
    print(df_meta[["model_id", "benchmark", "n_valid", "rho_human", "modal_share_pct", "median_latency_ms", "elapsed_sec"]].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
