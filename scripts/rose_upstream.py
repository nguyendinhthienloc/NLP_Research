"""Run the released meta-judge lexical pipeline on RoSE, offline on CPU.

Requires the upstream clone in build/rose-original and the E1 Evaluate cache.
Use the eval-torch environment. Only derived summaries belong in version control.
"""
import argparse
import contextlib
import hashlib
import json
import os
import subprocess
import sys
import types
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from check_rose_scores import ROOT, SETS, METRICS, OUT

UP = ROOT / "build/rose-original"
REV = "b320b0ba822d2ad4f3105d8c612a6ccc488e6fb5"
WORK = ROOT / "build/rose-cpu"
CACHE = ROOT / ".cache/huggingface"
FAMILIES = ("bleu", "chrf", "rouge")


def verify():
    def git(*args):
        return subprocess.check_output(["git", "-C", str(UP), *args], text=True).strip()

    if git("rev-parse", "HEAD") != REV or git("status", "--porcelain", "--", "src"):
        raise ValueError("Expected clean upstream sources at " + REV)
    for name in ("damaged_datasets/rose.zip", "correlations.zip"):
        local = ROOT / "data/raw/meta-judge" / Path(name).name
        blob = git("rev-parse", "HEAD:data/" + name)
        if git("hash-object", str(local)) != blob or git("hash-object", "data/" + name) != blob:
            raise ValueError("Archive mismatch: " + name)
        print(name, blob, hashlib.sha256(local.read_bytes()).hexdigest(), flush=True)
    WORK.mkdir(exist_ok=True)


def setup():
    os.environ.update(CUDA_VISIBLE_DEVICES="-1", HF_HOME=str(CACHE), HF_HUB_OFFLINE="1",
                      HF_EVALUATE_OFFLINE="1", HF_DATASETS_OFFLINE="1", TQDM_DISABLE="1",
                      OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1")
    sys.path.insert(0, str(UP / "src"))
    import torch  # On Windows, initialize torch DLLs before PyArrow loads its DLLs.
    if torch.cuda.is_available():
        raise RuntimeError("Expected CPU-only execution")
    # The upstream file eagerly imports neural packages even on the lexical path.
    # No callable stand-ins. An accidental neural evaluation must fail.
    for name, attrs in [("bleurt", ["score"]), ("bert_score", ["BERTScorer"]),
                        ("comet", ["download_model", "load_from_checkpoint"])]:
        mod = types.ModuleType(name)
        for attr in attrs:
            setattr(mod, attr, None)
        sys.modules[name] = mod
    from metrics import hf_metrics
    for family in FAMILIES:
        module = hf_metrics.cached_load(family)
        if hf_metrics.VERSION_HASH[family] not in type(module).__module__:
            raise ValueError(f"Incorrect cached Evaluate version for {family}")


def run(stem, smoke=False):
    from human_feedback_datasets.processed_dataset import ProcessedDataset
    from metrics.eval_dataset import eval_dataset
    from metrics.hf_metrics import all_kwargs
    from metrics.correlation import hf_metrics_corr

    path = WORK / (stem + ".jsonl")
    with zipfile.ZipFile(UP / "data/damaged_datasets/rose.zip") as z:
        path.write_bytes(z.read("rose/" + path.name))
    dataset = ProcessedDataset.load(path)
    if len(dataset) != 3000 or any(x.processed_human_score != x.extra["damage_level"]
                                    or x.original_human_score != x.processed_human_score for x in dataset):
        raise ValueError("Unexpected rows or labels")
    if smoke:
        dataset = dataset.head(12)
    with (WORK / (stem + ".log")).open("w") as log, contextlib.redirect_stdout(log):
        scores = eval_dataset(dataset, all_kwargs(only=list(FAMILIES)), batch_size=32)
        if len(scores) != 12 or any(len(v) != len(dataset) for v in scores.values()):
            raise ValueError("Incomplete metric grid")
        raw = hf_metrics_corr(dataset, scores)
    if not smoke:
        (WORK / (stem + ".json")).write_text(json.dumps(scores))
        (WORK / (stem + ".corr.json")).write_text(json.dumps(raw))
    print(stem, "BLEU-4 vs negative damage", -list(raw.values())[3]["spearman"], flush=True)


def summarize():
    import numpy as np
    import pandas as pd
    from scipy.stats import rankdata

    prior = pd.read_csv(OUT / "rose_scorer_check.csv").set_index(["setting", "metric"])
    config = pd.read_csv(OUT / "rev2_rose_per_config.csv")
    rows = []
    for stem in SETS:
        raw = json.loads((WORK / (stem + ".corr.json")).read_text())
        scores = json.loads((WORK / (stem + ".json")).read_text())
        expected = config[config["set"] == stem].config.tolist()
        if list(raw) != expected or list(scores) != expected or len(expected) != len(METRICS):
            raise ValueError("Check the configuration order against Table 6")
        for key, metric in zip(expected, METRICS):
            ref = prior.loc[stem, metric]
            value = -raw[key]["spearman"]  # Equation 2, paper uses negative damage
            rows.append(dict(setting=stem, metric=metric, published=ref.published,
                             upstream=value, library=ref.library,
                             difference=value - ref.published))
        # Exploratory falsification only. Can ANY word limit recover all four
        # ROUGE rows? Never use the selected limit to change a reported result.
        with (WORK / (stem + ".jsonl")).open(encoding="utf8") as f:
            data = [json.loads(line) for line in f]
        lengths = np.array([len(x["prediction"].split()) for x in data])
        labels = [-x["processed_human_score"] for x in data]
        matrix = np.column_stack([labels] + [scores[k] for k in expected[-4:]])
        target = np.array([r["published"] for r in rows[-4:]])
        errors = []
        for limit in np.unique(lengths):
            sample = matrix[lengths <= limit]
            if len(sample) < 2:
                continue
            with np.errstate(invalid="ignore"):
                rho = np.corrcoef(rankdata(sample, axis=0).T)[0, 1:]
            if np.isfinite(rho).all():
                errors.append(np.max(np.abs(target - rho)))
        print(stem, "minimum worst ROUGE error across length filters", min(errors))
    df = pd.DataFrame(rows)
    print("Absolute gap > .001:", (df.difference.abs() > .001).sum(),
          "of", len(df), "max gap vs library:", (df.upstream - df.library).abs().max())
    df.to_csv(OUT / "rose_upstream.csv", index=False, float_format="%.10f")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--smoke", action="store_true")
    mode.add_argument("--summarize", action="store_true", help="Use completed local CPU outputs")
    ap.add_argument("--workers", type=int, default=3)
    args = ap.parse_args()
    verify()
    if args.summarize:
        summarize()
    elif args.smoke:
        setup()
        run(SETS[2], True)
    else:
        with ProcessPoolExecutor(max_workers=args.workers, initializer=setup) as pool:
            list(pool.map(run, SETS[2:] + SETS[:2]))
        summarize()
