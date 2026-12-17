"""Move E1 GPU work to and from Colab without a git remote.

  make:    python -I scripts/e1_bundle.py make
           -> build/e1_gpu_bundle.zip (code + texts.parquet + already-finished score files)
  import:  python -I scripts/e1_bundle.py import path/to/e1_gpu_scores.zip
           -> merges the returned score files and manifest rows into data/interim/e1/scores/
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import pandas as pd

from mcaudit.paths import ROOT
from mcaudit.store import E1_DIR, MANIFEST, SCORES_DIR

BUNDLE = ROOT / "build" / "e1_gpu_bundle.zip"
CODE = ["pyproject.toml", "scripts/e1_score_gpu.py", "scripts/e1_score_bleurt.py", "notebooks/e1_colab.md"]


def make() -> None:
    BUNDLE.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(BUNDLE, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in CODE:
            z.write(ROOT / rel, rel)
        for p in (ROOT / "src" / "mcaudit").glob("*.py"):
            z.write(p, p.relative_to(ROOT).as_posix())
        z.write(E1_DIR / "texts.parquet", "data/interim/e1/texts.parquet")
        if MANIFEST.exists():
            z.write(MANIFEST, MANIFEST.relative_to(ROOT).as_posix())
            for f in pd.read_csv(MANIFEST)["file"]:
                if (SCORES_DIR / f).exists():
                    z.write(SCORES_DIR / f, (SCORES_DIR / f).relative_to(ROOT).as_posix())
    print(f"wrote {BUNDLE} ({BUNDLE.stat().st_size / 1e6:.1f} MB)")


def import_(path: Path) -> None:
    local_ids = set(pd.read_parquet(E1_DIR / "texts.parquet")["text_id"])
    prefix = "data/interim/e1/scores/"
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.startswith(prefix)]
        incoming = pd.read_csv(z.open(prefix + "manifest.csv"))
        SCORES_DIR.mkdir(parents=True, exist_ok=True)
        for n in names:
            if n.endswith(".parquet"):
                rel = n[len(prefix):]
                if "/" in rel or ".." in rel:
                    raise ValueError(f"unexpected path in zip: {n}")
                df = pd.read_parquet(z.open(n))
                if set(df["text_id"]) != local_ids:
                    raise ValueError(f"{rel}: text ids do not match the local texts.parquet; not importing")
                df.to_parquet(SCORES_DIR / rel, index=False)
    local = pd.read_csv(MANIFEST) if MANIFEST.exists() else incoming.iloc[0:0]
    merged = pd.concat([local[~local["key"].isin(incoming["key"])], incoming], ignore_index=True)
    merged.to_csv(MANIFEST, index=False)
    print(f"imported {len(incoming)} configs; manifest now has {len(merged)}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["make"]:
        make()
    elif sys.argv[1:2] == ["import"] and len(sys.argv) == 3:
        import_(Path(sys.argv[2]))
    else:
        sys.exit(__doc__)
