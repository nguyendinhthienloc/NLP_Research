"""Repository paths. All scripts resolve files relative to the repo root."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
RESULTS = ROOT / "results"
CONFIGS = ROOT / "configs"

BASELINE_ZIP_DIR = RAW / "meta-judge"
MOCHA_TAR = RAW / "mocha" / "mocha.tar.gz"
