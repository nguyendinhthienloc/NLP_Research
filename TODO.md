# Action Checklist for `revised.pdf`

Last updated: 2026-12-13  
Source manuscript: [`revised.pdf`](revised.pdf) · Project plan: [`docs/plan.md`](docs/plan.md) · Protocol: [`docs/protocol.md`](docs/protocol.md) · Results folder: [`results/revised_x/`](results/revised_x/)

This checklist tracks every model run, local CPU experiment, table/figure fill, and ARR reproducibility item marked `[TBD: ...]`, `[TODO: ...]`, or `?.???` in `revised.pdf`.

---

## Quick Status Map

| Tag | Task | Compute | Artifact(s) | Status |
| --- | --- | --- | --- | --- |
| **X1** | Noise injection replication ($R=200$, 95% band, all 6 generators, both directions, RW-MC under injection, random-subset null $R=1000$) | Local CPU | `results/revised_x/x1_noise_injection_r200.csv`, `x1_random_subset_null.csv` | **Done** |
| **X2** | Per-family $\Delta r_{\mathrm{syn}}$ & flipped metric pairs under injected noise ($R=200$) | Local CPU | `results/revised_x/x2_per_family_shifts.csv`, `x2_flipped_pairs.csv` | **Done** |
| **X3** | Reference-offset stress test ($s \in \{0, 0.25, 0.5, 1, 2\} \times \mathrm{SD}$, Proposition 1) | Local CPU | `results/revised_x/x3_offset_stress_test.csv` | **Done** |
| **X4** | Unified paired bootstrap 95% CIs for all 4 factorial ablation cells (Table 2) | Local CPU | `results/revised_x/x4_x11_ablation_and_rose_cis.csv` | **Done** |
| **X11** | Unified paired bootstrap 95% CIs on RoSE $\Delta\mathrm{MC}$ (all 6 generators, syn+hum & syn-only) | Local CPU | `results/revised_x/x4_x11_ablation_and_rose_cis.csv` | **Done** |
| **X5** | Matched-estimand validation (within-source human $r_{\mathrm{hum}}$ on MOCHA & RoSE `Salesforce/rose`, Table 20) | Local CPU | `results/revised_x/x5_matched_estimand.csv` | **Done** |
| **X6** | Decision-level stability (pairwise agreement, Kendall $\tau_b$, top-$k$ overlap, top-1/3 picks) | Local CPU | `results/revised_x/x6_decision_stability.csv` | **Done** |
| **X10** | Near-duplicate rates across all 48 baseline files ($\tau \in \{0.85, 0.90, 0.95\}$) + 50-pair sample | Local CPU + manual | `results/revised_x/x10_near_duplicates_*.csv`, `x10_manual_sample_50.{csv,md}` | **CPU Done** (50-pair human check pending) |
| **X12** | Audit of PPI rank computation, bias, strict in-fold refitting, and zero unlabeled leakage | Local CPU + code audit | `results/revised_x/x12_ppi_audit.csv` | **Done** |
| **TODO C** | 15 level-pair collision matrix per MOCHA generator | Scripted | `results/revised_x/todo_c_collision_pairs_matrix.{csv,tex}` | **Done** |
| **TODO F** | Full 28-configuration per-metric MOCHA results | Scripted | `results/revised_x/todo_f_28config_per_metric.csv` | **Done** |
| **TODO H** | Full 28-cell PPI table for $n \in \{20, 50, 100, 200\}$ (+ LaTeX for $n=50, 200$) | Scripted | `results/revised_x/todo_h_ppi_28cells.csv`, `todo_h_ppi_n50_n200.tex` | **Done** (extend after X8) |
| **B2** | Primary-source license verification for MOCHA & Eigler et al. (2026) | Verified | `results/revised_x/todo_b_baseline_prompts_and_b2_licenses.md` | **Done** |
| **TODO B** | Baseline generation prompts & decoding scripts copied from `eiglerl/meta-judge` | Verified | `results/revised_x/todo_b_baseline_prompts_and_b2_licenses.md` | **Done** |
| **Meta** | Local judge HF commit SHAs + `eval-torch` package versions | Verified | `results/revised_x/package_versions.csv` | **Done** (API cost & anon link pending) |
| **X7** | Matched 500-item judge runs (subsets & SummEval/SEAHORSE local done; MOCHA local T4 + 3 API judges ready to run) | Colab T4 + API (~4,500 calls) | `data/interim/x7_matched_500/`, `scripts/run_x7_*.py`, `x7_local_matched500_partial.csv` | **Subsets & Scripts Ready** (GPU/API runs pending) |
| **X8** | PPI / power-tuned PPI++ simulations with the 3 API judges (Table 17) | CPU (after X7) | `scripts/run_x8_x9_api_ppi.py` | **Script Ready** (blocked on X7 API runs) |
| **X9** | Judge reliability vs. PPI++ efficiency analysis across local + API cells | CPU (after X8) | `scripts/run_x8_x9_api_ppi.py` | **Script Ready** (blocked on X8) |

---

## A. Model Inference Runs (Colab T4 GPU + Frontier APIs) — `X7`, `X8`, `X9`

- [x] **Record exact Hugging Face revisions for the two local judges**:
  - `Qwen/Qwen2.5-7B-Instruct`: `a09a35458c702b33eeacc393d103063234e8bc28`
  - `NousResearch/Meta-Llama-3.1-8B-Instruct`: `d10aef7999a2b5ba950ab3974312feeedbfe0b77`
- [x] **Create deterministic matched 500-item subsets** (seed `202612137`):
  - `data/interim/x7_matched_500/mocha_500.parquet` (`433` unique units)
  - `data/interim/x7_matched_500/summeval_500.parquet` (`100` unique articles)
  - `data/interim/x7_matched_500/seahorse_vi_500.parquet` (from the `1,500`-item local-judge pool)
- [x] **Compute matched-500 local judge cells for SummEval & SEAHORSE VI** (`results/revised_x/x7_local_matched500_partial.csv`):
  - SummEval: `Qwen2.5-7B` ($\rho=0.373$, modal `52.6%`), `Llama-3.1-8B` ($\rho=0.258$, modal `80.1%`)
  - SEAHORSE VI: `Qwen2.5-7B` ($\rho=0.364$, modal `39.0%`), `Llama-3.1-8B` ($\rho=0.266$, modal `73.5%`)
- [x] **Write ready-to-run L4/A100 open-weight judge suite (zero API calls)**:
  - Standalone script: `scripts/run_x7_open_judges_gpu.py`
  - 1-click Colab notebook: `notebooks/x7_open_judges_l4_a100.ipynb`
  - Auto-evaluator for Table 15 (`X7`), Table 17 (`X8`), and `X9`: `scripts/run_x8_x9_api_ppi.py`
- [ ] **Run 3-family open-weight judges + MOCHA 7B/8B on L4 / A100 (`X7`, \$0, no API calls)**:
  - **Baseline MOCHA completion:** `Qwen/Qwen2.5-7B-Instruct` & `NousResearch/Meta-Llama-3.1-8B-Instruct` (4-bit NF4, MOCHA 500).
  - **3 distinct open-weight families** (all ungated, pinned HF SHAs, 1,500 matched items each = 4,500 calls):
    - `Qwen/Qwen2.5-32B-Instruct` (`5ede1c97bb`, `bf16` on A100-80GB / 4-bit on L4 & A100-40GB)
    - `unsloth/gemma-2-27b-it-bnb-4bit` (`d90a1933b7`, fits L4 24GB & A100)
    - `mistralai/Mistral-Small-24B-Instruct-2501` (`8f4e4ef338`, L4 / A100-40GB) **or** `unsloth/Llama-3.3-70B-Instruct-bnb-4bit` (`644fb67263`, A100-80GB)
    - *(Optional: `llama31_8b_bf16` quantization ablation)*
  - Upload `data/interim/x7_matched_500/*.parquet` + `scripts/run_x7_open_judges_gpu.py` to Drive `NLP_MetaEval/` and run `notebooks/x7_open_judges_l4_a100.ipynb`, then copy `x7_judges/*.parquet` back into `results/revised_x/x7_judges/`.
- [ ] **Run `X8` & `X9` post-processing**:
  - `uv run --project envs/eval-torch python -I scripts/run_x8_x9_api_ppi.py` → fills Table 15 (`X7`), Table 17 (`X8`), and `X9` cross-cell efficiency table.

---

## B. Local CPU Experiments & Audits — `X1`–`X6`, `X10`–`X12`

- [x] **`X1` — Noise Injection Replication ($R=200$, 95% band, all 6 generators, both directions + RW-MC + random-subset null)** (`scripts/run_x1_x2_x3.py`):
  - Forward adjacent collapse ($\ell \to \ell+1$, $p=0.6$) raises median MC on 5/6 generators (up to `+0.192 [+0.153, +0.251]` on Scout fs, `+0.131` on Scout zs, `+0.060` on Llama 3.3 fs; Scout fs even passes H3 at $p=0.3$ with `+0.109 [+0.065, +0.152]`).
  - Reverse adjacent collapse ($\ell+1 \to \ell$, $p=0.6$) *lowers* MC on all 6/6 generators (`−0.045` to `−0.115`, all 95% bands excluding 0), explaining bidirectional real-collision effects.
  - `RW-MC` ($\alpha=2$) neutralizes the shift under injection in both directions (all 95% bands include 0).
  - Random-subset null ($R=1,000$) confirms Qwen3-30B zs's filtered (`−0.331`, $p=0.001$) and intersection (`−0.364`, $p=0.010$) drops cannot arise from random subsampling.
- [x] **`X2` — Per-Family $\Delta r_{\mathrm{syn}}$ & Flipped Metric Pairs under Injected Noise** (`scripts/run_x1_x2_x3.py`):
  - On Llama 3.3 70B fs ($p=0.6$), every family's $r_{\mathrm{syn}}$ drops unevenly: BLEU `−0.0316`, BERTScore `−0.0191`, BLEURT `−0.0169`, METEOR `−0.0129`, ROUGE `−0.0125`, chrF `−0.0117`, COMET `−0.0079` — sinking BLEU and flipping `13.3` pairs toward $r_{\mathrm{hum}}$ vs. `2.2` away (net `+11.1`).
- [x] **`X3` — Reference-Offset Stress Test (Proposition 1)** (`scripts/run_x1_x2_x3.py`):
  - Pure zero-mean Gaussian reference offsets ($s=2.0\times\mathrm{SD}$) inflate pooled MC wildly (Scout fs `0.302 → 0.824`, Scout zs `0.211 → 0.752`, Llama 3.3 fs `0.678 → 0.826`) while `Strat-MC` has `0.000` drift.
- [x] **`X4` & `X11` — Unified Paired Bootstrap 95% CIs ($B=1,000$)** (`scripts/run_x4_x5_x6_x11_x12.py`):
  - MOCHA Qwen3-30B zs `Strat-MC`: `0.698 [0.588, 0.831]`.
  - RoSE Qwen3-30B zs (paired syn+hum): `MC_all` & `RW-MC` `0.091 [-0.042, 0.287]`, `Strat-MC` & `Strat-RW-MC` `0.825 [0.580, 0.888]`, $\Delta = +0.734 [+0.462, +0.832]$.
  - **2 of 3 RoSE decreases exceed resampling noise**: Llama 3.3 fs `−0.203 [−0.378, −0.063]` and Scout fs `−0.147 [−0.238, −0.014]` exclude 0; Llama 3.3 zs `−0.098 [−0.350, +0.315]` includes 0.
- [x] **`X5` — Matched-Estimand Validation (Table 20)** (`scripts/run_x4_x5_x6_x11_x12.py`):
  - Exact RoSE human reproduction from `Salesforce/rose` (`cnndm.test.acus.aggregated.jsonl`, 500 docs × 12 systems = 6,000 outputs; pooled Spearman match `1.0000` across 12 lexical configs).
  - Within-source human cells: MOCHA Qwen3-30B zs `0.797` (pooled syn) / `0.650` (strat-RW); RoSE Qwen3-30B zs `0.077` / `0.804`; RoSE Llama 3.3 fs `0.769` / `0.552`. **All 3 RoSE decreases persist** under matched within-source human $r_{\mathrm{hum}}$.
- [x] **`X6` — Decision-Level Stability** (`scripts/run_x4_x5_x6_x11_x12.py`):
  - Practitioners pick different metrics: e.g., on RoSE Qwen3-30B zs, `pooled` picks `ROUGE-2` (`0/3` top-3 human overlap, `53.0%` pairwise agreement) while `strat` picks `chrF(6,0)` (`3/3` top-3 human overlap, `83.3%` pairwise agreement); on MOCHA Qwen3-30B zs, filtering disagrees with pooled on `20.4%` of pairs and doubles top-3 human overlap (`0.333 → 0.667`).
- [x] **`X10` — Near-Duplicate Rate Audit across All 48 Baseline Files** (`scripts/run_x10_near_duplicates.py`):
  - At similarity $\ge 0.90$ (edit distance $\le 0.10$), strict near-duplicates lift total dup/near-dup reference rates to `29.8–71.3%` on MOCHA (`2,525` pairs), `29.4–84.8%` on CUS-QA (`6,576` pairs), and `0.8–10.8%` on RoSE (`100` pairs).
  - Deterministic 50-pair audit sheet generated at `results/revised_x/x10_manual_sample_50.{csv,md}` (`25` MOCHA, `20` CUS-QA, `5` RoSE; `27/50` adjacent, `3/50` casing/punctuation-only).
- [ ] **`X10` Manual Check**: Human author completes the `manual_label` column in `results/revised_x/x10_manual_sample_50.csv` (50 pairs).
- [x] **`X12` — PPI Rank Computation & Leakage Audit** (`scripts/run_x4_x5_x6_x11_x12.py`):
  - Bitwise zero unlabeled-label leakage assertion **PASSED**.
  - Strict in-fold rank refitting vs. current weight-only cross-fitting changes RMSE by $\le 0.0022$ at $n=20$ ($\le 0.0001$ at $n \ge 50$) and coverage by $\le 0.67$ pp.
  - Per-configuration empirical bias measured: $\max_k |\text{bias}_k| \le 0.017$ for $n \ge 50$ (`0.023–0.051` at $n=20$, matching `human_only`).

---

## C. Already-Computed Tables — `TODO C`, `TODO F`, `TODO H`

- [x] **`TODO C` — 15 Level-Pair Collision Matrix** (`results/revised_x/todo_c_collision_pairs_matrix.{csv,tex}`).
- [x] **`TODO F` — Full 28-Configuration Per-Metric MOCHA Table** (`results/revised_x/todo_f_28config_per_metric.csv`).
- [x] **`TODO H` — Full 28-Cell PPI Table ($n \in \{20, 50, 100, 200\}$)** (`results/revised_x/todo_h_ppi_28cells.csv`, `todo_h_ppi_n50_n200.tex`).

---

## D. Provenance, Reproducibility & Final Paper Sync

- [x] **`B2` — Data Licenses & Terms**: Verified directly on GitHub (`anthonywchen/MOCHA` and `eiglerl/meta-judge` both have no `LICENSE` file and no license clause in `README.md`; recorded in `results/revised_x/todo_b_baseline_prompts_and_b2_licenses.md`).
- [x] **`TODO B` — Baseline Generation Prompts & Decoding Settings**: Fetched primary source `generate.py`, `submit_generate.sh`, and `prompts.py` from `eiglerl/meta-judge` into `results/revised_x/todo_b_baseline_prompts_and_b2_licenses.md`.
- [x] **Package Versions**: Exported exact `eval-torch` environment versions to `results/revised_x/package_versions.csv`.
- [ ] **Compute Budget (GPU hours + API cost)**: Finalize once local MOCHA T4 run and 3 API judge runs complete.
- [ ] **`TODO A` — Anonymous Code & Data Release Link**: Prepare anonymized repository / supplementary zip and insert link.
- [x] **Sync all completed CPU/audit results into revised LaTeX (`paper/`)**: Replaced `paper/` with `paper_Tloc` sources, wrote `scripts/sync_revised_x_to_paper.py`, populated Figures 2 & 3/4 and all `X1`–`X6`, `X10` (CPU), `X11`–`X12`, `TODO B/C/F/H`, `B2`, package versions, and local judge SHAs, and compiled cleanly via `latexmk` (21 pages, exact 8-page main body, zero `Overfull \hbox`).
- [ ] **Final Sweep (after `X7`–`X9` & `X10` manual check)**: Fill remaining `X7`–`X9` judge/PPI cells, `X10` 50-pair human check result, compute budget, and `TODO A` anonymous link, verify zero remaining `\tbd`/`\todo`/`\tbdv`, and rebuild via `latexmk`.
