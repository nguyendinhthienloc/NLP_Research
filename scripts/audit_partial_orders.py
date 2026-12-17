"""Exploratory MOCHA validation audit. Run from the repo with E1 caches present.

Print CSV to stdout. No fitting, sampling or human-based metric selection.
Orders describe choices among requested levels, not true semantic quality.
"""
import csv
import sys
from functools import lru_cache
from itertools import combinations, permutations, product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata

ROOT = Path(__file__).resolve().parents[1]
E1 = ROOT / "data/interim/e1"
RESULTS = ROOT / "results/e1"


@lru_cache(None)
def orders(groups):
    """Each group lists positions of one answer. Return pair signs for two uncertainty sets."""
    nodes = range(len(groups))
    pairs = list(combinations(nodes, 2))
    fixed = [(a, b) for a, b in pairs if max(groups[a]) < min(groups[b])]
    picks = {tuple(sorted(nodes, key=levels.__getitem__)) for levels in product(*groups)}
    extensions = {p for p in permutations(nodes) if all(p.index(a) < p.index(b) for a, b in fixed)}
    assert picks <= extensions

    def signs(possibilities):
        return np.array([[1 if p.index(a) < p.index(b) else -1 for a, b in pairs]
                         for p in sorted(possibilities)], dtype=np.int64)

    return np.array(pairs).T, len(fixed), signs(picks), signs(extensions)


def check_g1(scores, targets, expected, tolerance):
    x, y = rankdata(scores, axis=0), rankdata(targets)
    actual = np.corrcoef(x.T, y)[:-1, -1]
    if not np.allclose(actual, expected, rtol=0, atol=tolerance):
        raise ValueError("G1 reproduction failed")


def summarize(group, scores, keys):
    # Integer units of 1/60: equal reference weights and half credit for a metric tie.
    k = len(keys)
    total = dict.fromkeys(("collided", "single", "ambiguous", "extra_orders",
                           "unique_pairs", "forced_pairs", "no_forced"), 0)
    lower = {mode: np.zeros((k, k), dtype=np.int64) for mode in ("pick", "extend")}
    losses = []
    raw = np.zeros(k, dtype=np.int64)
    n = len(group) // 6
    if n != 1436 or not np.array_equal(group.level.to_numpy(), np.tile(np.arange(6), n)):
        raise ValueError("Unexpected MOCHA level grid")
    if not (group.groupby("source_index").size() == 6).all() or not np.isfinite(scores).all():
        raise ValueError("Invalid scores or sources")
    i, j = np.triu_indices(6, 1)
    for texts, x in zip(group.prediction.to_numpy().reshape(n, 6), scores.reshape(n, 6, k)):
        cells = {}
        for idx, text in enumerate(texts):
            cells.setdefault(text, []).append(idx)
        groups = tuple(tuple(g) for g in cells.values())
        total["collided"] += len(groups) < 6
        if any(not np.all(x[list(g)] == x[g[0]]) for g in groups):
            raise ValueError("Metric not constant for identical text")
        raw += (1 + np.sign(x[i] - x[j])).sum(axis=0).astype(np.int64)
        if len(groups) == 1:
            total["single"] += 1
            total["no_forced"] += 1
            continue
        (a, b), fixed, picks, extensions = orders(groups)
        total["unique_pairs"] += len(a)
        total["forced_pairs"] += fixed
        total["no_forced"] += fixed == 0
        total["ambiguous"] += len(picks) > 1
        total["extra_orders"] += len(extensions) > len(picks)
        unique = x[[g[0] for g in groups]]
        diff = np.sign(unique[a] - unique[b]).astype(np.int64)
        for mode, directions in (("pick", picks), ("extend", extensions)):
            # Drop the common 1/2 constant. Evaluate both metrics on the SAME ordering.
            points = (directions @ diff) * (30 // len(a))
            local = (points[:, :, None] - points[:, None, :]).min(axis=0)
            lower[mode] += local
        # Stress test for the wider extension set. Freeing this reference allows
        # any strict order. Sort by challenger, breaking its ties against incumbent.
        # This realizes the pairwise worst sign on every pair where they disagree.
        free = -np.abs(diff[:, :, None] - diff[:, None, :]).sum(axis=0) * (30 // len(a))
        assert (free <= local).all()
        losses.append(local - free)

    out = {"refs": n, **total, "raw_winner": "|".join(keys[raw == raw.max()])}
    for mode, bounds in lower.items():
        assert (bounds + bounds.T <= 0).all()
        regret = -bounds.min(axis=1)
        out[mode + "_weak_winner"] = "|".join(keys[regret == 0]) or "NONE"
        out[mode + "_minimax"] = "|".join(keys[regret == regret.min()])
        out[mode + "_max_loss"] = round(regret.min() / (60 * (n - total["single"])), 7)
        out[mode + "_reversible"] = int(np.triu((bounds < 0) & (bounds.T < 0), 1).sum())
    assert (lower["extend"] <= lower["pick"]).all()
    # Minimum number of additional reference orders that must be unrestricted
    # for some rival to strictly outperform the minimax choice (first on ties).
    chosen = int(regret.argmin())
    margin = lower["extend"][chosen]
    impact = np.sort(np.stack(losses)[:, chosen, :], axis=0)[::-1]
    cumulative = np.vstack([np.zeros_like(margin), impact.cumsum(axis=0)])
    counts, rivals = np.nonzero(cumulative > margin)
    out["free_refs_to_beat"] = int(counts[0]) if counts.size else "NEVER"
    out["first_rival"] = keys[rivals[0]] if counts.size else "NONE"
    return out


def main():
    human = pd.read_parquet(E1 / "human.parquet")
    syn = pd.read_parquet(E1 / "synthetic.parquet")
    rh = pd.read_csv(RESULTS / "rhum.csv").set_index("key")
    gate = pd.read_csv(RESULTS / "gate_rsyn.csv").set_index(["set", "key"])
    manifest = pd.read_csv(E1 / "scores/manifest.csv").set_index("key")
    keys = rh.index.to_numpy()
    if len(keys) != 28 or set(syn["set"]) != set(gate.index.get_level_values("set")):
        raise ValueError("Unexpected metric suite or settings")
    cache = pd.concat([pd.read_parquet(E1 / "scores" / manifest.loc[key, "file"])
                       .set_index("text_id").score for key in keys], axis=1)
    check_g1(cache.loc[human.text_id].to_numpy(), human.score, rh.r_hum_released, 0.01)
    rows = []
    for setting, group in syn.groupby("set"):
        group = group.sort_values(["source_index", "level"])
        scores = cache.loc[group.text_id].to_numpy()
        check_g1(scores, -group.level, gate.loc[setting].loc[keys].paper, 0.05)
        rows.append({"set": setting, **summarize(group, scores, keys)})
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
