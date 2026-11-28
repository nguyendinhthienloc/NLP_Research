"""The baseline's 28 metric configurations and CPU scoring for BLEU, chrF, ROUGE and METEOR.

Config keys reproduce the baseline's naming (family + kwargs string, without the device),
so our results line up with its released correlation files. The configuration grid follows the
baseline's published settings; the implementation here is our own.
"""
from __future__ import annotations

import itertools
import re
from typing import Callable

GRID: dict[str, dict[str, list]] = {
    "bleu": {"max_order": [1, 2, 3, 4], "smooth": [True]},
    "chrf": {"char_order": [4, 6], "word_order": [0, 2], "beta": [2], "lowercase": [False],
             "whitespace": [False], "eps_smoothing": [False]},
    "rouge": {"rouge_type": ["rouge1", "rouge2", "rouge4", "rougeL"]},
    "meteor": {"alpha": [0.2, 0.9], "beta": [3], "gamma": [0.0, 0.5]},
    "bleurt": {"checkpoint": ["bleurt-tiny-128", "bleurt-base-512", "bleurt-large-512", "BLEURT-20-D12"]},
    "bertscore": {"lang": ["en", "cs"], "model_type": [None], "rescale_with_baseline": [False],
                  "num_layers": [None, 5]},
    "comet": {"model_name": ["Unbabel/wmt22-comet-da", "eamt22-cometinho-da", "Unbabel/wmt20-comet-da",
                             "Unbabel/wmt20-comet-qe-da"]},
}
FAMILIES = list(GRID)
CPU_FAMILIES = ["bleu", "chrf", "rouge", "meteor"]
GPU_FAMILIES = ["bertscore", "comet", "bleurt"]


def config_key(family: str, kwargs: dict) -> str:
    return f"{family}_" + ",".join(f"{k}={v}" for k, v in kwargs.items())


def normalize_key(key: str) -> str:
    """Drop ',device=...' so released keys (device=cuda) match ours."""
    return re.sub(r",device=[^,]+", "", key)


def configs(families: list[str] | None = None) -> list[tuple[str, dict, str]]:
    out = []
    for fam in families or FAMILIES:
        keys, values = zip(*GRID[fam].items())
        for combo in itertools.product(*values):
            kw = dict(zip(keys, combo))
            out.append((fam, kw, config_key(fam, kw)))
    return out


def family_of(key: str) -> str:
    return key.split("_", 1)[0]


# ----------------------------------------------------------------------------- CPU scoring
def _load_modules() -> dict:
    import evaluate  # imported lazily: GPU-only runs don't need it

    return {name: evaluate.load(name) for name in CPU_FAMILIES}


def cpu_scorers() -> dict[str, Callable[[list[str], list[str], dict], list[float]]]:
    """Return family -> fn(refs, preds, kwargs) -> scores, using the HF `evaluate` metric code.

    Per-item scores call each module's `_compute` directly: identical maths to `compute`,
    without its per-call Arrow bookkeeping. `check_against_compute` verifies the equivalence.
    The empty-input conventions (score 0) follow the baseline's wrappers.
    """
    m = _load_modules()

    def bleu(refs, preds, kw):
        return [m["bleu"]._compute(predictions=[p], references=[[r]], **kw)["bleu"]
                if (p and p.strip() and r) else 0.0 for r, p in zip(refs, preds)]

    def chrf(refs, preds, kw):
        return [m["chrf"]._compute(predictions=[p], references=[[r]], **kw)["score"] / 100.0
                if (p and r) else 0.0 for r, p in zip(refs, preds)]

    def rouge(refs, preds, kw):
        t = kw["rouge_type"]
        return list(m["rouge"]._compute(predictions=preds, references=refs, rouge_types=[t],
                                        use_aggregator=False, use_stemmer=False)[t])

    def meteor(refs, preds, kw):
        return [m["meteor"]._compute(predictions=[p], references=[r], **kw)["meteor"]
                for r, p in zip(refs, preds)]

    return {"bleu": bleu, "chrf": chrf, "rouge": rouge, "meteor": meteor, "_modules": m}


def check_against_compute(scorers: dict, refs: list[str], preds: list[str]) -> float:
    """Max |_compute - compute| over a sample, all CPU configs. Should be ~0."""
    m = scorers["_modules"]
    worst = 0.0
    for fam, kw, _ in configs(CPU_FAMILIES):
        fast = scorers[fam](refs, preds, kw)
        for r, p, f in zip(refs, preds, fast):
            if fam == "bleu":
                slow = m["bleu"].compute(predictions=[p], references=[r], **kw)["bleu"] if (p and p.strip() and r) else 0.0
            elif fam == "chrf":
                slow = m["chrf"].compute(predictions=[p], references=[[r]], **kw)["score"] / 100.0 if (p and r) else 0.0
            elif fam == "rouge":
                t = kw["rouge_type"]
                slow = m["rouge"].compute(predictions=[p], references=[r], rouge_types=[t],
                                          use_aggregator=False, use_stemmer=False)[t][0]
            else:
                slow = m["meteor"].compute(predictions=[p], references=[r], **kw)["meteor"]
            worst = max(worst, abs(f - slow))
    return worst
