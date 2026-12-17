"""Exp B: frontier-model perturbation generation on a fixed random sample of MOCHA references
(pre-registration: notes/expb_prereg_draft.md, to be copied into docs/protocol.md before any API call).

Two generators (claude-opus-5-5, gemini-4-carbon) x two prompt conditions:
  baseline       the baseline's exact MOCHA zero-shot system prompt + user template, one call per damage level 0-5
  anticollision  one call per reference that returns all 6 levels as JSON, all distinct from each other and
                 from the reference

Steps (each refuses to start until the previous one is done):
  --dry-run        no keys, no network. Prints the sample, exact model IDs, decoding settings and the cost table;
                   writes results/expb/sample_300.csv and results/expb/dry_run_estimate.csv.
  --pilot [N]      COST PILOT: about N calls per model (default 20 = the first 3 sampled references x 7 calls).
                   Prints measured input / thinking / visible tokens and the projected cost of the full run per model
                   and in total, then applies the pre-registered budget rule: projected full run (300 refs) <= $50
                   -> 300 references, otherwise the first 150 references of the same fixed draw order.
                   Writes results/expb/cost_pilot.csv and results/expb/cost_pilot_decision.json.
  --full           the main run on the number of references the budget rule chose. After the first 50 references
                   it applies the parse gate: if more than 10% of references in any model x condition fail to give
                   6 non-empty texts, it stops (results/expb/parse_gate.csv).

Safety rails
  * Hard $50 cap across all models, all steps and all attempts: before every call the script reserves that call's
    worst case (input estimate + the full output cap at list price) and stops if spent + reserve > $50. Spending
    is summed from the usage each API response reports, stored with every cached response. The cap cannot be raised.
  * Real calls are refused unless HEAD:docs/protocol.md contains PREREG_MARKER.
  * Keys are read ONLY from the git-ignored .env at the repo root (ANTHROPIC_API_KEY=..., GEMINI_API_KEY=...).
    They are never printed, logged or written anywhere else.

Order of calls: references in the fixed draw order; for each reference every model and both conditions, so any
early stop leaves every model with the same prefix of the draw order.

Cache: results/expb/raw/<model_key>.jsonl, append-only, one line per attempt (raw response, model ID returned,
usage incl. thinking and visible tokens, latency, cost). Resumable: a call whose key has an ok line is skipped;
the cost-pilot calls are reused by the full run.

Run:
  uv run --project envs/eval-torch python -I scripts/expb_generate.py --dry-run
  uv run --project envs/eval-torch python -I scripts/expb_generate.py --pilot [20] [--models claude gemini]
  uv run --project envs/eval-torch python -I scripts/expb_generate.py --full       [--models claude gemini]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass

import numpy as np
import pandas as pd

from mcaudit.paths import BASELINE_ZIP_DIR, RESULTS, ROOT

OUT = RESULTS / "expb"
RAW = OUT / "raw"
PREREG_MARKER = "EXPB-PREREG-FROZEN-v1"

# ----------------------------------------------------------------------------- design constants (pre-registered)
SEED = 20261216
N_REFS_TOTAL = 1436
N_SAMPLE = 300               # fixed draw; the budget rule may use only its first N_REDUCED
N_REDUCED = 150
COST_PILOT_CALLS = 20        # per model (rounded up to whole references of 7 calls)
PARSE_GATE_REFS = 50
PARSE_MAX_FAIL = 0.10
LEVELS = list(range(6))
CALLS_PER_REF = 7            # per model: 6 baseline + 1 anti-collision
COST_CAP_USD = 50.0
MAX_VISIBLE_TOKENS = 400     # the baseline's max_new_tokens; visible text only (flagged, not enforced)
API_MAX_OUTPUT_TOKENS = 2000 # API cap = thinking + visible text. Thinking cannot be switched off on either model.
DOCS_CHECKED = "2026-12-14"

# Baseline user template (eiglerl/meta-judge, src/generation/generate.py, DATASET_CONFIGS["mocha_validation"]).
BASELINE_USER_TEMPLATE = "passage: {context}\nquestion: {source}\ninput_answer: {reference}\ndamage_level: {damage_level}"
ANTI_USER_TEMPLATE = "passage: {context}\nquestion: {source}\ninput_answer: {reference}"

# The baseline system prompt is NOT typed here: it is read from the released data (extra.full_prompt), which
# records the exact bytes sent. load_refs() checks it is identical across all 3 zero-shot files and all items,
# and ends with the baseline's constraints block (MOCHA_ZERO_SHOT_PROMPT = MOCHA_BASE_PROMPT + "\n" +
# MOCHA_CONSTRAINTS + "\n" in eiglerl/meta-judge src/human_feedback_datasets/prompts.py, repo commit b320b0b).
BASELINE_CONSTRAINTS = """### CONSTRAINTS
1. OUTPUT LANGUAGE: English (unless the input is in another language).
2. FORMAT: Output ONLY the resulting text string. Do not include labels, explanations, or quotes."""

# Anti-collision condition: the baseline's own base prompt (same damage specification) + a new task/constraints block.
ANTI_TASK_AND_CONSTRAINTS = """### TASK
Generate the synthetic text for all six damage levels (0, 1, 2, 3, 4, 5) of the same 'input_answer' in a single response. Apply the DAMAGE SPECIFICATIONS above to each level separately.

### CONSTRAINTS
1. OUTPUT LANGUAGE: English (unless the input is in another language).
2. DISTINCTNESS: The six texts must all differ from each other and from the 'input_answer', character for character. Never repeat a text across levels and never return the 'input_answer' unchanged, even when the answer is very short. If two levels would naturally lead to the same text, change the wording or the content so that every level is a distinct text that still matches its own level.
3. FORMAT: Output ONLY a JSON object with exactly the keys "0", "1", "2", "3", "4", "5", each mapped to the resulting text string for that damage level. Do not include labels, explanations, markdown code fences, or any text outside the JSON object."""


# ----------------------------------------------------------------------------- models and prices (pre-registered)
@dataclass(frozen=True)
class Model:
    key: str
    provider: str            # "anthropic" | "gemini"
    model_id: str
    price_in: float          # USD per 1M input tokens (standard, synchronous)
    price_out: float         # USD per 1M output tokens (thinking tokens are billed as output on both providers)
    price_cache_write: float # USD per 1M tokens, 5-minute cache write (0 = caching does not apply)
    price_cache_read: float
    min_cache_tokens: int    # minimum cacheable prefix
    chars_per_token: float   # documented rule of thumb, used only for estimates
    thinking: str            # the setting sent
    sources: str


MODELS: dict[str, Model] = {
    "claude": Model(
        key="claude", provider="anthropic", model_id="claude-opus-5-5",
        price_in=4.0, price_out=20.0, price_cache_write=5.0, price_cache_read=0.20, min_cache_tokens=512,
        chars_per_token=2.5,   # "1M tokens is roughly ... 2.5M Unicode characters on the current tokenizer"
        thinking="adaptive (cannot be disabled on this model), output_config.effort='low' (lowest level)",
        sources="https://platform.claude.com/docs/en/about-claude/models/overview ; "
                "https://platform.claude.com/docs/en/about-claude/pricing ; "
                "https://platform.claude.com/docs/en/build-with-claude/prompt-caching ; "
                "https://platform.claude.com/docs/en/build-with-claude/thinking ; "
                "https://platform.claude.com/docs/en/build-with-claude/effort",
    ),
    "gemini": Model(
        key="gemini", provider="gemini", model_id="gemini-4-carbon",
        price_in=4.0, price_out=20.0, price_cache_write=0.0, price_cache_read=0.20, min_cache_tokens=4096,
        chars_per_token=4.0,   # "a token is equivalent to about 4 characters"
        thinking="thinking_level='low' (lowest level supported by gemini-4-carbon; 'minimal' is not supported on Gemini 4)",
        sources="https://ai.google.dev/gemini-api/docs/models ; https://ai.google.dev/gemini-api/docs/pricing ; "
                "https://ai.google.dev/gemini-api/docs/thinking ; https://ai.google.dev/gemini-api/docs/caching ; "
                "https://ai.google.dev/gemini-api/docs/whats-new-gemini-4-carbon",
    ),
}

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_COUNT_URL = "https://api.anthropic.com/v1/messages/count_tokens"   # free (token-counting docs)
ANTHROPIC_VERSION = "2026-10-21"   # sampling parameters are rejected in this version; none are sent
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
GEMINI_API_REVISION = "2026-05-20"


# ----------------------------------------------------------------------------- data and sample
def load_refs() -> tuple[pd.DataFrame, str]:
    """One row per MOCHA validation reference (source_index 0..1435) with the baseline's exact inputs.

    Returns (refs, baseline_system_prompt). Verifies the released prompts are what we will send.
    """
    systems, users, rows = set(), {}, {}
    with zipfile.ZipFile(BASELINE_ZIP_DIR / "mocha.zip") as z:
        for stem in ("qwen3_30b_zero_shot", "llama70b_zero_shot", "llama4scout_zero_shot"):
            for line in z.read(f"mocha/dataset_mocha_validation_{stem}.jsonl").decode("utf-8").splitlines():
                d = json.loads(line)
                fp = d["extra"]["full_prompt"]
                assert [m["role"] for m in fp] == ["system", "user"], "unexpected prompt structure"
                systems.add(fp[0]["content"])
                si, lv = int(d["extra"]["source_index"]), int(d["extra"]["damage_level"])
                key = (si, lv)
                assert users.setdefault(key, fp[1]["content"]) == fp[1]["content"], f"user prompt differs {key}"
                r = rows.setdefault(si, {"source_index": si, "reference": d["reference"], "input": d["input"],
                                         "context": d["context"]})
                assert (r["reference"], r["input"], r["context"]) == (d["reference"], d["input"], d["context"])
    assert len(systems) == 1, f"{len(systems)} different system prompts in the released zero-shot files"
    system = systems.pop()
    assert system.endswith("\n" + BASELINE_CONSTRAINTS + "\n"), "released system prompt != MOCHA_ZERO_SHOT_PROMPT"
    refs = pd.DataFrame(sorted(rows.values(), key=lambda r: r["source_index"]))
    assert len(refs) == N_REFS_TOTAL and refs["source_index"].tolist() == list(range(N_REFS_TOTAL))
    for (si, lv), u in users.items():  # our template reproduces every released user message byte for byte
        assert baseline_user(refs.iloc[si], lv) == u, f"user template mismatch at {si}/{lv}"
    return refs, system


def baseline_user(r, level: int) -> str:
    return BASELINE_USER_TEMPLATE.format(context=r["context"] or "", source=r["input"], reference=r["reference"],
                                         damage_level=level)


def anti_user(r) -> str:
    return ANTI_USER_TEMPLATE.format(context=r["context"] or "", source=r["input"], reference=r["reference"])


def anti_system(baseline_system: str) -> str:
    base = baseline_system[: baseline_system.index("### CONSTRAINTS")]
    return base + ANTI_TASK_AND_CONSTRAINTS + "\n"


def draw_sample() -> pd.DataFrame:
    """Simple random sample without replacement; the draw order is kept and is the order of every step."""
    rng = np.random.default_rng(SEED)
    drawn = rng.choice(N_REFS_TOTAL, size=N_SAMPLE, replace=False)
    r = np.arange(N_SAMPLE)
    return pd.DataFrame({"draw_rank": r, "source_index": drawn.astype(int), "in_first_150": r < N_REDUCED,
                         "in_parse_gate": r < PARSE_GATE_REFS})


# ----------------------------------------------------------------------------- jobs and costs
def jobs_for(refs: pd.DataFrame, sample: pd.DataFrame, models: list[Model], system: str, n_refs: int) -> list[dict]:
    anti_sys = anti_system(system)
    out = []
    for si in sample["source_index"].tolist()[:n_refs]:
        r = refs.iloc[si]
        for m in models:
            for lv in LEVELS:
                out.append({"key": f"{m.key}|baseline|{si}|{lv}", "model": m, "condition": "baseline",
                            "source_index": si, "level": lv, "system": system, "user": baseline_user(r, lv)})
            out.append({"key": f"{m.key}|anticollision|{si}|all", "model": m, "condition": "anticollision",
                        "source_index": si, "level": -1, "system": anti_sys, "user": anti_user(r)})
    return out


def est_tokens(text: str, m: Model) -> float:
    return len(text) / m.chars_per_token


def call_cost(m: Model, usage: dict) -> float:
    """USD from the usage fields the API returned (normalised by _norm_usage)."""
    return (usage.get("input_uncached", 0) * m.price_in + usage.get("cache_write", 0) * m.price_cache_write
            + usage.get("cache_read", 0) * m.price_cache_read + usage.get("output_billed", 0) * m.price_out) / 1e6


def worst_case_cost(job: dict) -> float:
    m = job["model"]
    tin = est_tokens(job["system"] + job["user"], m) * 1.10 + 50   # +10% and message overhead, conservative
    return (tin * max(m.price_in, m.price_cache_write) + API_MAX_OUTPUT_TOKENS * m.price_out) / 1e6


def pilot_refs(calls_per_model: int) -> int:
    return max(1, math.ceil(calls_per_model / CALLS_PER_REF))


# ----------------------------------------------------------------------------- dry run
def dry_run(refs: pd.DataFrame, sample: pd.DataFrame, system: str, models: list[Model]) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    s = sample.merge(refs, on="source_index")
    s["ref_words"] = s["reference"].str.split().str.len()
    s[["draw_rank", "source_index", "in_first_150", "in_parse_gate", "ref_words"]].to_csv(OUT / "sample_300.csv", index=False)
    anti_sys = anti_system(system)

    ctx = s["context"].str.len()
    print("=" * 100)
    print("Exp B dry run (no keys needed, no network calls)")
    print(f"sample: {N_SAMPLE} of {N_REFS_TOTAL} MOCHA validation references, numpy default_rng({SEED}).choice; "
          f"order kept (budget rule may use the first {N_REDUCED}; parse gate = first {PARSE_GATE_REFS})")
    print(f"  first 10 source_index drawn: {s['source_index'].tolist()[:10]}")
    print(f"  passage chars in sample: mean {ctx.mean():.0f}, p95 {ctx.quantile(.95):.0f}, max {ctx.max()}  "
          f"(all 1,436: mean {refs['context'].str.len().mean():.0f}, p95 {refs['context'].str.len().quantile(.95):.0f})")
    print(f"  wrote {OUT.relative_to(ROOT) / 'sample_300.csv'}")
    print(f"baseline system prompt: {len(system)} chars, verified identical to the released full_prompt of all "
          f"3 x {N_REFS_TOTAL} x 6 zero-shot items; user template reproduces all released user messages")
    print(f"anti-collision system prompt: {len(anti_sys)} chars")
    print()
    for m in models:
        print(f"model {m.key:8s} {m.model_id:18s} provider={m.provider}")
        print(f"   thinking: {m.thinking}")
        print("   temperature/top_p/top_k: not sent (the API rejects or ignores them on this model); provider default sampling")
        print(f"   max output tokens (thinking + visible): {API_MAX_OUTPUT_TOKENS}; visible-text budget as baseline: {MAX_VISIBLE_TOKENS} (flagged)")
        print(f"   prices (USD / 1M tok, checked {DOCS_CHECKED}): input {m.price_in}, output incl. thinking {m.price_out}, "
              f"cache write {m.price_cache_write or 'n/a'}, cache read {m.price_cache_read}, min cacheable prefix {m.min_cache_tokens} tok")
        print(f"   sources: {m.sources}")
    print()

    pred_mean_chars = 47.0   # mean length of the 6 existing generators' outputs on MOCHA validation (measured)
    anti_out_chars = 6 * pred_mean_chars + 60   # 6 texts + JSON keys/quotes
    THINK_ASSUMED = 1000     # planning assumption for thinking tokens per call; the cost pilot measures it

    rows = []
    n_pilot = pilot_refs(COST_PILOT_CALLS)
    for n_refs in (N_SAMPLE, N_REDUCED, PARSE_GATE_REFS, n_pilot):
        ss = s.head(n_refs)
        base_in_chars = np.array([len(system) + len(baseline_user(r, lv)) for _, r in ss.iterrows() for lv in LEVELS])
        anti_in_chars = np.array([len(anti_sys) + len(anti_user(r)) for _, r in ss.iterrows()])
        for m in models:
            for cond, in_chars, sys_chars, out_chars in (
                ("baseline", base_in_chars, len(system), pred_mean_chars),
                ("anticollision", anti_in_chars, len(anti_sys), anti_out_chars),
            ):
                n_calls = len(in_chars)
                tin_total = float((in_chars / m.chars_per_token + 10).sum())   # +10 tokens of message framing
                sys_tok = sys_chars / m.chars_per_token
                cacheable = sys_tok >= m.min_cache_tokens and m.price_cache_write > 0
                scen = {
                    "typical": (out_chars / m.chars_per_token, 0.0),
                    "typical+thinking": (out_chars / m.chars_per_token, THINK_ASSUMED),
                    "worst_visible400": (MAX_VISIBLE_TOKENS, 0.0),
                    "worst_api_cap": (API_MAX_OUTPUT_TOKENS, 0.0),
                }
                for sname, (tout, tthink) in scen.items():
                    out_total = n_calls * (tout + tthink)
                    cost_nocache = (tin_total * m.price_in + out_total * m.price_out) / 1e6
                    if cacheable:  # 1 cache write; every other call reads the system prompt from cache
                        cached = sys_tok * (n_calls - 1)
                        cost_cache = ((tin_total - cached - sys_tok) * m.price_in + sys_tok * m.price_cache_write
                                      + cached * m.price_cache_read + out_total * m.price_out) / 1e6
                    else:
                        cost_cache = cost_nocache
                    rows.append({"n_refs": n_refs, "model": m.key, "model_id": m.model_id, "condition": cond,
                                 "scenario": sname, "calls": n_calls, "input_tokens": round(tin_total),
                                 "output_tokens": round(n_calls * tout), "thinking_tokens": round(n_calls * tthink),
                                 "system_prompt_tokens": round(sys_tok), "cache_applies": bool(cacheable),
                                 "cost_usd_no_cache": round(cost_nocache, 2), "cost_usd_with_cache": round(cost_cache, 2),
                                 "token_estimate": f"chars/{m.chars_per_token:g} (provider rule of thumb)"})
    est = pd.DataFrame(rows)
    est.to_csv(OUT / "dry_run_estimate.csv", index=False)

    pd.set_option("display.width", 200)
    cols = ["model_id", "condition", "scenario", "calls", "input_tokens", "output_tokens", "thinking_tokens",
            "cost_usd_no_cache", "cost_usd_with_cache"]
    order = ["typical", "typical+thinking", "worst_visible400", "worst_api_cap"]
    for n_refs in (N_SAMPLE, N_REDUCED):
        e = est[est["n_refs"] == n_refs]
        print(f"--- {n_refs} references: cost per model x condition x scenario (input tokens measured from the real prompts) ---")
        print(e[cols].to_string(index=False))
        tot = e.groupby("scenario")[["calls", "cost_usd_no_cache", "cost_usd_with_cache"]].sum().reindex(order)
        tot["under_cap_no_cache"] = tot["cost_usd_no_cache"] <= COST_CAP_USD
        print(f"totals, {n_refs} references ({' + '.join(m.model_id for m in models)}), cap ${COST_CAP_USD:.0f}:")
        print(tot.round(2).to_string())
        typ = e[e["scenario"] == "typical"]
        price_out_mean = np.mean([m.price_out for m in models])
        breakeven = (COST_CAP_USD - typ["cost_usd_no_cache"].sum()) / typ["calls"].sum() / price_out_mean * 1e6
        print(f"break-even: stays under ${COST_CAP_USD:.0f} (no caching) if thinking averages <= {breakeven:.0f} tokens per call")
        print()
    print("--- before the main run: cost of the cost pilot and of the first parse-gate block (both models, USD) ---")
    for n_refs, what in ((n_pilot, f"cost pilot, --pilot {COST_PILOT_CALLS} ({n_pilot} refs x {CALLS_PER_REF} calls x {len(models)} models)"),
                         (PARSE_GATE_REFS, f"first {PARSE_GATE_REFS} refs of --full = parse gate ({PARSE_GATE_REFS} x {CALLS_PER_REF} x {len(models)})")):
        e = est[est["n_refs"] == n_refs].groupby("scenario")[["calls", "cost_usd_no_cache", "cost_usd_with_cache"]].sum().reindex(order)
        print(f"{what}: {int(e['calls'].iloc[0])} calls; typical ${e.loc['typical', 'cost_usd_no_cache']:.2f} "
              f"(${e.loc['typical', 'cost_usd_with_cache']:.2f} cached), +thinking ${e.loc['typical+thinking', 'cost_usd_no_cache']:.2f}, "
              f"worst 400 ${e.loc['worst_visible400', 'cost_usd_no_cache']:.2f}, worst cap ${e.loc['worst_api_cap', 'cost_usd_no_cache']:.2f}")
    print()
    print(f"calls: {N_SAMPLE} refs -> {len(jobs_for(refs, sample, models, system, N_SAMPLE)):,}; {N_REDUCED} refs -> "
          f"{len(jobs_for(refs, sample, models, system, N_REDUCED)):,}; cost pilot (--pilot {COST_PILOT_CALLS}) -> "
          f"{n_pilot} refs x {CALLS_PER_REF} = {n_pilot * CALLS_PER_REF} calls per model, reused by the full run")
    print("Scenarios: typical = outputs as long as the baseline's (47 chars/text), no thinking;")
    print(f"  typical+thinking = plus an assumed {THINK_ASSUMED} thinking tokens per call (planning assumption; the cost pilot measures it);")
    print(f"  worst_visible400 = every call returns {MAX_VISIBLE_TOKENS} visible tokens; worst_api_cap = every call hits the "
          f"{API_MAX_OUTPUT_TOKENS}-token API cap.")
    worst = max(worst_case_cost(j) for j in jobs_for(refs, sample, models, system, N_SAMPLE))
    print(f"Budget rule: cost-pilot projection for {N_SAMPLE} refs <= ${COST_CAP_USD:.0f} -> run {N_SAMPLE}; otherwise run the "
          f"first {N_REDUCED}. Either way the hard cap applies per call: a call starts only if spent + its worst case "
          f"(<= ${worst:.3f}) <= ${COST_CAP_USD:.0f}.")
    print(f"wrote {OUT.relative_to(ROOT) / 'dry_run_estimate.csv'}")
    return 0


# ----------------------------------------------------------------------------- keys (only from .env)
def get_key(name: str) -> str | None:
    env = ROOT / ".env"
    if not env.exists():
        return None
    for line in env.read_text(encoding="utf-8").splitlines():
        m = re.match(rf"\s*(?:export\s+)?{name}\s*=\s*(.*?)\s*$", line)
        if m:
            return m.group(1).strip().strip('"').strip("'") or None
    return None


def env_is_ignored() -> bool:
    r = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", ".env"], capture_output=True)
    return r.returncode == 0


# ----------------------------------------------------------------------------- API clients (stdlib only)
class ApiError(Exception):
    def __init__(self, status: int, body: str, retryable: bool):
        super().__init__(f"HTTP {status}: {body[:500]}")
        self.status, self.body, self.retryable = status, body, retryable


def _post(url: str, headers: dict, payload: dict, timeout: float = 300.0) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST",
                                 headers={"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        raise ApiError(e.code, body, e.code in (408, 409, 429, 500, 502, 503, 504, 529)) from None
    except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
        raise ApiError(0, repr(e), True) from None


def anthropic_request(job: dict) -> dict:
    return {
        "model": job["model"].model_id,
        "max_tokens": API_MAX_OUTPUT_TOKENS,
        # cache_control on the system block: identical bytes across calls; output-neutral, cost only
        "system": [{"type": "text", "text": job["system"], "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": job["user"]}],
        "output_config": {"effort": "low"},
    }


_COUNT_OVERHEAD: dict[str, int] = {}


def anthropic_visible_tokens(text: str, model_id: str, key: str) -> int:
    """Tokens of the visible text via the free count_tokens endpoint, minus the framing of a one-token message."""
    hdr = {"x-api-key": key, "anthropic-version": ANTHROPIC_VERSION}
    if model_id not in _COUNT_OVERHEAD:
        n = _post(ANTHROPIC_COUNT_URL, hdr, {"model": model_id, "messages": [{"role": "user", "content": "a"}]})
        _COUNT_OVERHEAD[model_id] = int(n["input_tokens"]) - 1
    if not text:
        return 0
    n = _post(ANTHROPIC_COUNT_URL, hdr, {"model": model_id, "messages": [{"role": "user", "content": text}]})
    return max(0, int(n["input_tokens"]) - _COUNT_OVERHEAD[model_id])


def call_anthropic(job: dict, key: str) -> tuple[dict, dict, str, str, str, dict]:
    payload = anthropic_request(job)
    resp = _post(ANTHROPIC_URL, {"x-api-key": key, "anthropic-version": ANTHROPIC_VERSION}, payload)
    blocks = resp.get("content", []) or []
    text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text")
    u = resp.get("usage", {}) or {}
    out = u.get("output_tokens", 0) or 0
    has_thinking = any(b.get("type") in ("thinking", "redacted_thinking") for b in blocks)
    if not has_thinking:
        visible, thinking, how = out, 0, "no thinking block"
    else:  # the API reports one output total; split it with the free token counter
        try:
            visible = min(out, anthropic_visible_tokens(text, job["model"].model_id, key))
            thinking, how = out - visible, "output_tokens - count_tokens(visible text)"
        except ApiError:
            visible = min(out, round(est_tokens(text, job["model"])))
            thinking, how = out - visible, "output_tokens - chars/2.5 (count_tokens failed)"
    usage = {"input_uncached": u.get("input_tokens", 0) or 0, "cache_write": u.get("cache_creation_input_tokens", 0) or 0,
             "cache_read": u.get("cache_read_input_tokens", 0) or 0, "output_billed": out,
             "visible": visible, "thinking": thinking, "thinking_method": how}
    return payload, resp, text, resp.get("model", ""), resp.get("stop_reason", ""), usage


def gemini_request(job: dict) -> dict:
    return {
        "model": job["model"].model_id,
        "system_instruction": job["system"],
        "input": job["user"],
        "generation_config": {"thinking_level": "low", "max_output_tokens": API_MAX_OUTPUT_TOKENS},
    }


def _gemini_text(resp: dict) -> str:
    """Visible text from an Interactions response: text content of every non-thought step (raw JSON is cached)."""
    if isinstance(resp.get("output_text"), str):
        return resp["output_text"]
    parts = []
    for step in resp.get("steps", []) or resp.get("outputs", []) or []:
        if "thought" in str(step.get("type", "")).lower():
            continue
        content = step.get("content", step.get("outputs", []))
        if isinstance(content, dict):
            content = [content]
        if isinstance(content, str):
            parts.append(content)
            continue
        for c in content or []:
            if isinstance(c, dict) and c.get("type", "text") == "text" and isinstance(c.get("text"), str):
                parts.append(c["text"])
        if isinstance(step.get("text"), str):
            parts.append(step["text"])
    return "".join(parts)


def call_gemini(job: dict, key: str) -> tuple[dict, dict, str, str, str, dict]:
    payload = gemini_request(job)
    resp = _post(GEMINI_URL, {"x-goog-api-key": key, "Api-Revision": GEMINI_API_REVISION}, payload)
    u = resp.get("usage", {}) or {}
    cached, thought = u.get("total_cached_tokens", 0) or 0, u.get("total_thought_tokens", 0) or 0
    visible = u.get("total_output_tokens", 0) or 0
    usage = {"input_uncached": (u.get("total_input_tokens", 0) or 0) - cached, "cache_write": 0, "cache_read": cached,
             "output_billed": visible + thought, "visible": visible, "thinking": thought,
             "thinking_method": "usage.total_thought_tokens"}
    return payload, resp, _gemini_text(resp), resp.get("model", ""), resp.get("status", ""), usage


CLIENTS = {"anthropic": call_anthropic, "gemini": call_gemini}


# ----------------------------------------------------------------------------- cache + ledger
def load_cache() -> tuple[dict[str, dict], float]:
    """(key -> last ok record, total USD spent over every recorded attempt of ALL models and steps)."""
    ok, spent = {}, 0.0
    for p in RAW.glob("*.jsonl") if RAW.exists() else []:
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            spent += rec.get("cost_usd", 0.0) or 0.0
            if rec.get("status") == "ok":
                ok[rec["key"]] = rec
    return ok, spent


def append(m: Model, rec: dict) -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    with open(RAW / f"{m.key}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


# ----------------------------------------------------------------------------- parsing (shared with the analysis)
def parse_anticollision(text: str) -> dict[int, str] | None:
    """{level: text} if the response is a JSON object with 6 non-empty string values under keys '0'..'5'."""
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t)
    a, b = t.find("{"), t.rfind("}")
    if a < 0 or b < a:
        return None
    try:
        d = json.loads(t[a:b + 1])
    except json.JSONDecodeError:
        return None
    if not isinstance(d, dict):
        return None
    out = {}
    for lv in LEVELS:
        v = d.get(str(lv), d.get(f"level_{lv}"))
        if not isinstance(v, str) or not v.strip():
            return None
        out[lv] = v
    return out


def parse_gate(ok: dict[str, dict], sample: pd.DataFrame, models: list[Model]) -> pd.DataFrame:
    rows = []
    gate_refs = sample["source_index"].tolist()[:PARSE_GATE_REFS]
    for m in models:
        for cond in ("baseline", "anticollision"):
            fails = 0
            for si in gate_refs:
                if cond == "baseline":
                    recs = [ok.get(f"{m.key}|baseline|{si}|{lv}") for lv in LEVELS]
                    good = all(r is not None and r["text"].strip() for r in recs)
                else:
                    r = ok.get(f"{m.key}|anticollision|{si}|all")
                    good = r is not None and parse_anticollision(r["text"]) is not None
                fails += not good
            rows.append({"model": m.key, "model_id": m.model_id, "condition": cond, "n_refs": len(gate_refs),
                         "fail_refs": fails, "fail_rate": fails / len(gate_refs),
                         "pass": fails / len(gate_refs) <= PARSE_MAX_FAIL})
    return pd.DataFrame(rows)


def usage_table(ok: dict[str, dict], models: list[Model], ref_ids: list[int]) -> pd.DataFrame:
    """Measured per-call means per model x condition over the given references."""
    rows = []
    for m in models:
        for cond in ("baseline", "anticollision"):
            recs = [r for k, r in ok.items() if k.startswith(f"{m.key}|{cond}|") and r["source_index"] in ref_ids]
            if not recs:
                continue
            u = [r["usage"] for r in recs]
            rows.append({"model": m.key, "model_id": m.model_id, "condition": cond, "calls": len(recs),
                         "mean_input_tokens": np.mean([x["input_uncached"] + x["cache_read"] + x["cache_write"] for x in u]),
                         "mean_cache_read_tokens": np.mean([x["cache_read"] for x in u]),
                         "mean_thinking_tokens": np.mean([x["thinking"] for x in u]),
                         "max_thinking_tokens": np.max([x["thinking"] for x in u]),
                         "mean_visible_tokens": np.mean([x["visible"] for x in u]),
                         "mean_billed_output_tokens": np.mean([x["output_billed"] for x in u]),
                         "share_hit_output_cap": np.mean([r.get("stop_reason") in ("max_tokens", "MAX_TOKENS", "incomplete") for r in recs]),
                         "share_visible_over_400": np.mean([x["visible"] > MAX_VISIBLE_TOKENS for x in u]),
                         "mean_cost_usd_per_call": np.mean([r["cost_usd"] for r in recs]),
                         "mean_latency_s": np.mean([r["latency_s"] for r in recs]),
                         "thinking_method": u[0].get("thinking_method", "")})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- run
def prereg_frozen() -> bool:
    r = subprocess.run(["git", "-C", str(ROOT), "show", "HEAD:docs/protocol.md"], capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return r.returncode == 0 and PREREG_MARKER in r.stdout


def get_keys(models: list[Model]) -> dict[str, str] | None:
    if not (ROOT / ".env").exists():
        print("STOP: no .env at the repo root (keys are read only from there)")
        return None
    if not env_is_ignored():
        print("STOP: .env exists but is not git-ignored")
        return None
    keys = {}
    for m in models:
        name = "ANTHROPIC_API_KEY" if m.provider == "anthropic" else "GEMINI_API_KEY"
        k = get_key(name)
        if not k:
            print(f"STOP: {name} is not set in .env. Run with --models for the other model only; the missing model "
                  f"is logged as a protocol deviation.")
            return None
        keys[m.provider] = k
    return keys


def run(jobs_all: list[dict], keys: dict[str, str], max_retries: int) -> int:
    ok, spent = load_cache()
    jobs = [j for j in jobs_all if j["key"] not in ok]
    print(f"{len(jobs):,} calls to make ({len(jobs_all) - len(jobs):,} already cached); spent so far ${spent:.4f} "
          f"of ${COST_CAP_USD:.2f}")
    for i, job in enumerate(jobs, 1):
        m = job["model"]
        reserve = worst_case_cost(job)
        if spent + reserve > COST_CAP_USD:
            print(f"STOP (cost cap): spent ${spent:.4f} + worst case of next call ${reserve:.4f} > cap ${COST_CAP_USD:.2f}. "
                  f"{len(jobs) - i + 1:,} calls not made. Complete up to the reference before source_index {job['source_index']}.")
            return 4
        for attempt in range(1, max_retries + 1):
            t0 = time.time()
            rec = {"key": job["key"], "model_key": m.key, "model_requested": m.model_id, "condition": job["condition"],
                   "source_index": job["source_index"], "level": job["level"], "attempt": attempt,
                   "time_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
            try:
                payload, resp, text, model_returned, stop, usage = CLIENTS[m.provider](job, keys[m.provider])
                cost = call_cost(m, usage)
                rec.update({"status": "ok", "model_returned": model_returned, "stop_reason": stop, "text": text,
                            "usage": usage, "cost_usd": cost, "latency_s": round(time.time() - t0, 3),
                            "request": {k: v for k, v in payload.items() if k not in ("system", "system_instruction", "messages", "input")},
                            "response": resp})
                append(m, rec)
                spent += cost
                break
            except ApiError as e:
                rec.update({"status": "error", "http_status": e.status, "error": e.body[:2000], "cost_usd": 0.0,
                            "latency_s": round(time.time() - t0, 3)})
                append(m, rec)
                if not e.retryable:
                    print(f"STOP: non-retryable error on {job['key']}: HTTP {e.status} {e.body[:300]}")
                    return 5
                time.sleep(min(60, 2 ** attempt))
        else:
            print(f"STOP: {job['key']} failed {max_retries} times")
            return 6
        if i % 50 == 0 or i == len(jobs):
            print(f"  {i:,}/{len(jobs):,} calls, spent ${spent:.4f}")
    return 0


def cost_pilot(refs, sample, system, models, keys, calls_per_model: int, max_retries: int) -> int:
    n = pilot_refs(calls_per_model)
    code = run(jobs_for(refs, sample, models, system, n), keys, max_retries)
    if code:
        return code
    ok, spent = load_cache()
    ids = sample["source_index"].tolist()[:n]
    ut = usage_table(ok, models, ids)
    calls_full = {"baseline": 6, "anticollision": 1}
    for n_refs in (N_SAMPLE, N_REDUCED):
        ut[f"projected_cost_{n_refs}_refs"] = ut.apply(lambda r: r["mean_cost_usd_per_call"] * calls_full[r["condition"]] * n_refs, axis=1)
    ut.to_csv(OUT / "cost_pilot.csv", index=False)
    pd.set_option("display.width", 220)
    print(ut.round(4).to_string(index=False))
    per_model = ut.groupby("model")[[f"projected_cost_{N_SAMPLE}_refs", f"projected_cost_{N_REDUCED}_refs"]].sum()
    print(per_model.round(2).to_string())
    p300, p150 = float(per_model.iloc[:, 0].sum()), float(per_model.iloc[:, 1].sum())
    n_chosen = N_SAMPLE if p300 <= COST_CAP_USD else N_REDUCED
    decision = {"date_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "models": [m.model_id for m in models], "pilot_refs": n, "pilot_calls_per_model": n * CALLS_PER_REF,
                "projected_total_300_refs": round(p300, 2), "projected_total_150_refs": round(p150, 2),
                "projected_per_model_300_refs": {k: round(v, 2) for k, v in per_model.iloc[:, 0].items()},
                "cap_usd": COST_CAP_USD, "n_refs_chosen": n_chosen, "spent_so_far_usd": round(spent, 4),
                "rule": f"projected {N_SAMPLE}-ref total <= cap -> {N_SAMPLE} refs, else first {N_REDUCED} refs of the draw order"}
    (OUT / "cost_pilot_decision.json").write_text(json.dumps(decision, indent=2), encoding="utf-8")
    print(f"projected full run: {N_SAMPLE} refs ${p300:.2f}, {N_REDUCED} refs ${p150:.2f} (cap ${COST_CAP_USD:.0f}) "
          f"-> budget rule chooses {n_chosen} references")
    if n_chosen == N_REDUCED and p150 > COST_CAP_USD:
        print(f"note: even {N_REDUCED} refs project over the cap; the hard cap will stop the run early "
              f"(pre-registered: if fewer than 150 references complete, results are reported as incomplete with no hypothesis verdict)")
    print(f"spent so far ${spent:.4f}; wrote results/expb/cost_pilot.csv and cost_pilot_decision.json")
    return 0


def full_run(refs, sample, system, models, keys, max_retries: int) -> int:
    dec_path = OUT / "cost_pilot_decision.json"
    if not dec_path.exists():
        print("STOP: run the cost pilot first (--pilot)")
        return 1
    dec = json.loads(dec_path.read_text(encoding="utf-8"))
    if sorted(dec["models"]) != sorted(m.model_id for m in models):
        print(f"STOP: the cost pilot covered {dec['models']}, not these models; rerun --pilot with the same --models")
        return 1
    n_refs = int(dec["n_refs_chosen"])
    print(f"budget rule (cost pilot {dec['date_utc']}): {n_refs} references")
    code = run(jobs_for(refs, sample, models, system, min(PARSE_GATE_REFS, n_refs)), keys, max_retries)
    if code:
        return code
    ok, _ = load_cache()
    pg = parse_gate(ok, sample, models)
    pg.to_csv(OUT / "parse_gate.csv", index=False)
    print(pg.to_string(index=False))
    if not pg["pass"].all():
        print(f"STOP (parse gate): more than {PARSE_MAX_FAIL:.0%} of the first {PARSE_GATE_REFS} references failed to "
              f"give 6 non-empty texts in some model x condition. Prompt changes are a protocol deviation.")
        return 3
    code = run(jobs_for(refs, sample, models, system, n_refs), keys, max_retries)
    ok, spent = load_cache()
    ut = usage_table(ok, models, sample["source_index"].tolist()[:n_refs])
    ut.to_csv(OUT / "full_usage.csv", index=False)
    print(ut.round(4).to_string(index=False))
    print(f"total spent ${spent:.4f}")
    return code


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true")
    g.add_argument("--pilot", type=int, nargs="?", const=COST_PILOT_CALLS, metavar="N",
                   help=f"cost pilot, about N calls per model (default {COST_PILOT_CALLS})")
    g.add_argument("--full", action="store_true", help="main run on the references the budget rule chose")
    ap.add_argument("--models", nargs="+", default=list(MODELS), choices=list(MODELS))
    ap.add_argument("--max-retries", type=int, default=5)
    args = ap.parse_args()
    models = [MODELS[k] for k in args.models]

    refs, system = load_refs()
    sample = draw_sample()
    if args.dry_run:
        return dry_run(refs, sample, system, models)

    if not prereg_frozen():
        print(f"STOP: HEAD:docs/protocol.md does not contain '{PREREG_MARKER}'. Commit the Exp B pre-registration first.")
        return 1
    keys = get_keys(models)
    if keys is None:
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    if args.pilot is not None:
        return cost_pilot(refs, sample, system, models, keys, args.pilot, args.max_retries)
    return full_run(refs, sample, system, models, keys, args.max_retries)


if __name__ == "__main__":
    sys.exit(main())
