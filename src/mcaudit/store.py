"""On-disk layout for E1 inputs and metric scores (shared by CPU, GPU and BLEURT runners).

data/interim/e1/texts.parquet         unique (reference, prediction, input) triples with a text_id
data/interim/e1/scores/<file>.parquet one file per metric config: text_id, score
data/interim/e1/scores/manifest.csv   config key -> file name, rows, created, runner
"""
from __future__ import annotations

import contextlib
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import time

import pandas as pd

from .paths import INTERIM, ROOT

E1_DIR = INTERIM / "e1"
SCORES_DIR = E1_DIR / "scores"
MANIFEST = SCORES_DIR / "manifest.csv"


def text_id(reference: str, prediction: str, src: str) -> str:
    return hashlib.sha1(json.dumps([reference, prediction, src], ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def score_file(key: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "-", key).strip("-")[:60]
    return f"{slug}-{hashlib.sha1(key.encode()).hexdigest()[:8]}.parquet"


def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


@contextlib.contextmanager
def _manifest_lock(timeout: float = 120.0):
    """Cross-process lock so parallel runners (GPU + BLEURT) never overwrite each other's manifest rows."""
    lock = SCORES_DIR / "manifest.lock"
    start = time.time()
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            if time.time() - start > timeout:
                raise TimeoutError(f"manifest lock held for >{timeout}s: delete {lock} if no runner is active")
            time.sleep(0.2)
    try:
        yield
    finally:
        os.close(fd)
        os.remove(lock)


def save_scores(key: str, ids: list[str], scores: list[float], runner: str) -> None:
    SCORES_DIR.mkdir(parents=True, exist_ok=True)
    name = score_file(key)
    pd.DataFrame({"text_id": ids, "score": scores}).to_parquet(SCORES_DIR / name, index=False)
    row = pd.DataFrame([{"key": key, "file": name, "rows": len(ids), "runner": runner,
                         "created": dt.datetime.now().isoformat(timespec="seconds"), "commit": git_commit()}])
    with _manifest_lock():
        if MANIFEST.exists():
            old = pd.read_csv(MANIFEST)
            row = pd.concat([old[old["key"] != key], row], ignore_index=True)
        row.to_csv(MANIFEST, index=False)


def done_keys() -> set[str]:
    if not MANIFEST.exists():
        return set()
    m = pd.read_csv(MANIFEST)
    return {k for k, f in zip(m["key"], m["file"]) if (SCORES_DIR / f).exists()}


def load_scores() -> dict[str, pd.Series]:
    """key -> Series(score, index=text_id) for every config scored so far."""
    if not MANIFEST.exists():
        return {}
    out = {}
    for key, f in zip(*pd.read_csv(MANIFEST)[["key", "file"]].to_numpy().T):
        p = SCORES_DIR / f
        if p.exists():
            s = pd.read_parquet(p)
            out[key] = pd.Series(s["score"].to_numpy(), index=s["text_id"].to_numpy())
    return out
