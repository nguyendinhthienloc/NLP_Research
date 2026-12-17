"""Offline sensitivity check. Never overwrites the paper's RoSE cache.

python scripts/check_rose_scores.py --extract-table  # PyMuPDF
envs/eval-torch/.venv/Scripts/python.exe scripts/check_rose_scores.py
"""
import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "build/rose-table6.json"
OUT = ROOT / "results/revision"
MODELS = ("llama4scout", "llama70b", "qwen3_30b")
SETS = [f"dataset_rose_cnndm_test_{m}_{p}_shot" for m in MODELS for p in ("few", "zero")]
METRICS = ([f"Order {i}" for i in range(1, 5)] +
           [f"c: {c}, w: {w}" for c in (4, 6) for w in (0, 2)] +
           ["ROUGE-1", "ROUGE-2", "ROUGE-4", "ROUGE-L"])


def extract():
    import fitz

    with fitz.open(ROOT / "references/eigler2026-llm-as-a-meta-judge.pdf") as doc:
        lines = doc[9].get_text().split("METEOR")[0].splitlines()
    rows = {}
    for metric in METRICS:
        start = lines.index(metric) + 1
        values = lines[start:start + 14]
        if len(values) != 14 or not all(re.fullmatch(r"\.\d{3}", v) for v in values):
            raise ValueError(f"Recheck Table 6 layout at {metric}")
        rows[metric] = list(map(float, values[7:]))
    TABLE.parent.mkdir(exist_ok=True)
    TABLE.write_text(json.dumps(rows), encoding="utf-8")


def score(stem):
    import numpy as np
    import pandas as pd
    from rouge_score.rouge_scorer import RougeScorer
    from sacrebleu.metrics import CHRF
    from mcaudit import stats
    from run_revision_diagnostics import score_12_lexical

    # Use the same cached Evaluate modules as E1, with no downloads.
    cache = ROOT / ".cache/huggingface/modules/evaluate_modules/metrics/evaluate-metric--bleu"
    sys.path.insert(0, str(cache / "9e0985c1200e367cce45605ce0ecb5ede079894e0f24f54613fca08eeb8aff76"))
    from nmt_bleu import compute_bleu
    from tokenizer_13a import Tokenizer13a

    table = json.loads(TABLE.read_text(encoding="utf-8"))
    saved = pd.read_csv(OUT / "rev2_rose_per_config.csv")
    saved = saved[saved["set"] == stem].set_index("config")
    with zipfile.ZipFile(ROOT / "data/raw/meta-judge/rose.zip") as z:
        with z.open(f"rose/{stem}.jsonl") as f:
            items = [json.loads(line) for line in f]
    items.sort(key=lambda r: (r["extra"]["source_index"], r["extra"]["damage_level"]))
    ids = [(x["extra"]["source_index"], x["extra"]["damage_level"]) for x in items]
    sources = sorted(set(i for i, _ in ids))
    if len(sources) != 500 or ids != [(i, j) for i in sources for j in range(6)]:
        raise ValueError(f"Incomplete or duplicated rows for {stem}")
    refs, preds = zip(*[(x["reference"], x["prediction"]) for x in items])
    levels = np.array([j for _, j in ids]).reshape(-1, 6)
    local = score_12_lexical(list(refs), list(preds))
    keys = list(local)
    if len(keys) != 12 or keys != saved.index.tolist():
        raise ValueError("Check metric order against Table 6")
    human = saved.r_hum.to_numpy()
    published = np.array([table[m] for m in METRICS])
    if np.max(abs(human - published[:, 0])) > .00051:
        raise ValueError("Table 6 row alignment failed")
    tokenizer = Tokenizer13a()
    chrf = [CHRF(char_order=c, word_order=w) for c in (4, 6) for w in (0, 2)]
    types = ["rouge1", "rouge2", "rouge4", "rougeL"]
    rouge = RougeScorer(types, use_stemmer=False)
    library = []
    for r, p in zip(refs, preds):
        rt, pt = tokenizer(r), tokenizer(p)
        bleu = [compute_bleu([[rt]], [pt], max_order=k, smooth=True)[0] if rt and pt else 0.
                for k in range(1, 5)]
        cf = [c.sentence_score(p, [r]).score / 100 if p and r else 0. for c in chrf]
        rs = rouge.score(r, p)
        library.append(bleu + cf + [rs[t].fmeasure for t in types])
    results = pd.DataFrame(dict(setting=stem, metric=METRICS, human=human,
                                published=published[:, SETS.index(stem) + 1]))
    for mode, values in [("local", np.column_stack(list(local.values()))),
                         ("library", np.array(library))]:
        matrix = values.reshape(-1, 6, 12)
        results[mode] = stats.r_syn_pooled(matrix, levels)
        results[mode + "_strat"] = stats.r_syn_stratified(matrix, levels)[0]
    for key, col in [("local", "r_syn_pooled"), ("local_strat", "r_syn_strat")]:
        np.testing.assert_allclose(results[key], saved[col], atol=1e-10, rtol=0)
    return results


def main():
    from concurrent.futures import ProcessPoolExecutor
    import pandas as pd
    from mcaudit.stats import meta_correlation

    print("rose.zip sha256", hashlib.sha256((ROOT / "data/raw/meta-judge/rose.zip").read_bytes()).hexdigest())
    with ProcessPoolExecutor(max_workers=3) as pool:
        df = pd.concat(pool.map(score, SETS), ignore_index=True)
    for mode in ("local", "library"):
        err = (df[mode] - df.published).abs()
        print(mode, "cells > .001", (err > .001).sum(), "max", err.max())
    for name, group in df.groupby("setting"):
        print(name, {key: round(meta_correlation(group[key].values, group.human.values), 4)
                     for key in ("local", "local_strat", "library", "library_strat")})
    df.to_csv(OUT / "rose_scorer_check.csv", index=False, float_format="%.10f")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extract-table", action="store_true")
    if parser.parse_args().extract_table:
        extract()
    else:
        main()
