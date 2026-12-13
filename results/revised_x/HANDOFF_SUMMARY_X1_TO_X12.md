# Complete Verified Results Handoff (`X1`–`X12`, `TODO C/F/H`, `B2`, `TODO B`)

Prepared: 2026-12-13 · All numbers generated directly by deterministic scripts in `scripts/` and archived in `results/revised_x/`.

---

## 1. `X7` — Table 15: 5-Family Matched 500-Item Judge Reliability (Zero Paid API Calls)

All 5 open-weight families scored the exact same deterministic matched 500-item subsets (`data/interim/x7_matched_500/`, seed `202612137`) on Colab A100-SXM4-40GB (40 GB VRAM; total session spend: `10.61` Colab compute units, `$0` API cost).

| Judge (Family) | Precision | MOCHA $\rho$ (valid) | SummEval $\rho$ (valid) | SEAHORSE VI $\rho$ (valid) | Modal share (M / S / V) | Parse fail % (M / S / V) |
| --- | --- | ---: | ---: | ---: | --- | --- |
| `Qwen/Qwen2.5-7B-Instruct` (Qwen) | 4-bit NF4 | **0.772** (500) | 0.373 (500) | 0.364 (500) | 36.4% / 52.6% / 39.0% | 0.0 / 0.0 / 0.0 |
| `NousResearch/Meta-Llama-3.1-8B-Instruct` (Llama) | 4-bit NF4 | 0.628 (498) | 0.258 (497) | 0.266 (487) | 39.8% / 80.1% / 73.5% | 0.4 / 0.6 / 2.6 |
| `openai/gpt-oss-20b` (OpenAI) | native MXFP4 | 0.724 (499) | 0.378 (476) | 0.354 (430) | 59.9% / 35.5% / 47.9% | 0.2 / 4.8 / 14.0 |
| `unsloth/gemma-2-27b-it-bnb-4bit` (Google) | prequant 4-bit | 0.759 (500) | **0.477** (500) | **0.460** (500) | 39.2% / 50.4% / 41.2% | 0.0 / 0.0 / 0.0 |
| `mistralai/Mistral-Small-24B-Instruct-2501` (Mistral) | 4-bit NF4 | 0.757 (500) | 0.391 (500) | 0.405 (500) | 31.8% / 45.4% / 35.2% | 0.0 / 0.0 / 0.0 |

Source: `results/revised_x/x7_table15_matched500.csv`, `results/revised_x/x7_judges/gpu_run_metadata.csv`.

---

## 2. `X8` & `X9` — Table 17 & Judge Reliability vs. PPI++ Efficiency

### Table 17 (`n = 20` and `n = 100`, $R=200$ replicates; full $n \in \{20, 50, 100, 200\}$ in `x8_table17_api_ppi.csv`)

| Benchmark | Judge | $n=20$ Proxy / Hum / PPI / **Power** (Cov%) | $n=100$ Proxy / Hum / PPI / **Power** (Cov%) | $\bar{\lambda}$ ($n{=}100$) | RMSE Red. ($n{=}100$) |
| --- | --- | --- | --- | ---: | ---: |
| MOCHA | Qwen2.5-7B | 0.092 / 0.183 / 0.134 / **0.133** (89.6) | 0.092 / 0.069 / 0.051 / **0.050** (94.5) | 0.74 | **−28.2%** |
| MOCHA | Llama-3.1-8B | 0.119 / 0.172 / 0.166 / **0.146** (90.0) | 0.119 / 0.072 / 0.070 / **0.060** (92.2) | 0.50 | **−16.7%** |
| MOCHA | gpt-oss-20b | 0.074 / 0.181 / 0.147 / **0.140** (91.0) | 0.074 / 0.068 / 0.057 / **0.053** (95.2) | 0.64 | **−21.7%** |
| MOCHA | Gemma-2-27B | 0.047 / 0.183 / 0.143 / **0.139** (88.5) | 0.047 / 0.069 / 0.056 / **0.052** (93.6) | 0.69 | **−24.6%** |
| MOCHA | Mistral-Small-24B | 0.054 / 0.183 / 0.136 / **0.135** (89.0) | 0.054 / 0.069 / 0.053 / **0.051** (94.2) | 0.72 | **−26.6%** |
| SummEval | Qwen2.5-7B | 0.185 / 0.206 / 0.212 / **0.192** (90.4) | 0.185 / 0.076 / 0.087 / **0.073** (94.2) | 0.36 | −3.0% |
| SummEval | Llama-3.1-8B | 0.024 / 0.209 / 0.248 / 0.212 (90.0) | 0.024 / 0.073 / 0.094 / **0.072** (93.2) | 0.26 | −0.5% |
| SummEval | gpt-oss-20b | 0.149 / 0.186 / 0.207 / **0.180** (92.2) | 0.149 / 0.076 / 0.084 / **0.072** (93.1) | 0.42 | **−4.6%** |
| SummEval | Gemma-2-27B | 0.098 / 0.206 / 0.200 / **0.190** (89.5) | 0.098 / 0.076 / 0.083 / **0.072** (92.0) | 0.52 | −4.4% |
| SummEval | Mistral-Small-24B | 0.111 / 0.206 / 0.223 / **0.196** (89.4) | 0.111 / 0.076 / 0.087 / **0.073** (93.6) | 0.37 | −3.9% |
| SEAHORSE VI | Qwen2.5-7B | 0.251 / 0.191 / 0.208 / **0.189** (91.8) | 0.251 / 0.069 / 0.079 / **0.067** (96.6) | 0.35 | −3.3% |
| SEAHORSE VI | Llama-3.1-8B | 0.039 / 0.181 / 0.232 / 0.189 (92.4) | 0.039 / 0.077 / 0.101 / **0.076** (94.0) | 0.20 | −0.3% |
| SEAHORSE VI | gpt-oss-20b | 0.250 / 0.192 / 0.213 / **0.190** (90.9) | 0.250 / 0.067 / 0.082 / **0.066** (96.6) | 0.33 | −0.9% |
| SEAHORSE VI | Gemma-2-27B | 0.276 / 0.191 / 0.189 / **0.181** (92.8) | 0.276 / 0.069 / 0.069 / **0.063** (96.4) | 0.51 | **−8.4%** |
| SEAHORSE VI | Mistral-Small-24B | 0.212 / 0.191 / 0.208 / **0.188** (91.9) | 0.212 / 0.069 / 0.077 / **0.066** (96.7) | 0.33 | −4.3% |

### `X9` Key Finding (§7.6)
Across all 15 benchmark × judge cells at $n=100$:
- $\rho(\text{judge--human }\rho,\ \text{RMSE reduction \%}) = \mathbf{0.961}$
- $\rho(\text{judge--human }\rho,\ \bar{\lambda}) = \mathbf{0.943}$
- $\rho(\text{normalized entropy},\ \text{RMSE reduction \%}) = 0.654$
- Within-benchmark $\rho(\text{judge }\rho,\ \text{RMSE reduction})$: **SEAHORSE VI `1.000`**, **MOCHA `0.900`**, **SummEval `0.700`**.

---

## 3. `X1`–`X6`, `X10`–`X12` Local CPU Findings (All CSVs in `results/revised_x/`)

- **`X1` (`x1_noise_injection_r200.csv`, `x1_random_subset_null.csv`):**
  - Forward adjacent collapse ($\ell \to \ell+1$, $p=0.6$, $R=200$, 95% band) raises median MC on **5/6 MOCHA generators** (Scout fs `+0.192 [+0.153, +0.251]`, Scout zs `+0.131`, Llama 3.3 fs `+0.060`, Qwen3 fs `+0.029`, Llama 3.3 zs `+0.021`; Scout fs meets H3 $\ge 0.10$ even at $p=0.3$: `+0.109 [+0.065, +0.152]`).
  - Reverse adjacent collapse ($\ell+1 \to \ell$, $p=0.6$) **lowers** median MC on **6/6 generators** (`−0.045` to `−0.115`, all 95% bands excluding 0), explaining bidirectional real-collision effects.
  - **`RW-MC` ($\alpha=2$) neutralizes shifts in both directions** (all 95% bands include 0; H3 clause 2 confirmed).
  - **Random-subset null ($R=1,000$):** Qwen3-30B zs filtered (`−0.331`, $p=0.001$) and intersection (`−0.364`, $p=0.010$) drops cannot arise from random subsampling.
- **`X2` (`x2_per_family_shifts.csv`, `x2_flipped_pairs.csv` — Fig. 2b):**
  - On Llama 3.3 70B fs ($p=0.6$), forward collapse drops families unevenly: **BLEU `−0.0316`**, BERTScore `−0.0191`, BLEURT `−0.0169`, METEOR `−0.0129`, ROUGE `−0.0125`, chrF `−0.0117`, **COMET `−0.0079`**, flipping `13.3` pairs toward $r_{\mathrm{hum}}$ vs. `2.2` away (net `+11.1`, led 200/200 replicates by BLEU vs. chrF/ROUGE/BERTScore).
- **`X3` (`x3_offset_stress_test.csv` — Fig. 4, Proposition 1):**
  - Pure zero-mean Gaussian reference offsets ($s = 2.0\times\mathrm{SD}$, $R=100$) inflate pooled MC hugely (`Scout fs` `0.302 → 0.824`, `Scout zs` `0.211 → 0.752`, `Llama 3.3 fs` `0.678 → 0.826`), while `Strat-MC` has **`0.000` drift**.
- **`X4` & `X11` (`x4_x11_ablation_and_rose_cis.csv` — Table 2):**
  - Missing Table 2 CIs ($B=1,000$ paired syn+hum bootstrap): MOCHA Qwen3-30B zs `Strat-MC` `0.698 [0.588, 0.831]`; RoSE Qwen3-30B zs `MC_all`/`RW-MC` `0.091 [-0.042, 0.287]`, `Strat-MC`/`Strat-RW-MC` `0.825 [0.580, 0.888]` ($\Delta = +0.734 [+0.462, +0.832]$).
  - **2 of 3 RoSE decreases exceed resampling noise:** `Llama 3.3 fs` `−0.203 [−0.378, −0.063]` and `Scout fs` `−0.147 [−0.238, −0.014]` exclude 0; `Llama 3.3 zs` `−0.098 [−0.350, +0.315]` includes 0.
- **`X5` (`x5_matched_estimand.csv` — Table 20):**
  - Within-source human cells (RoSE reproduced from `Salesforce/rose` `cnndm.test.acus.aggregated.jsonl`, 500 docs × 12 systems, exact ROUGE-1/2 match `diff = 0.00000`):
    - MOCHA Qwen3-30B zs: **`0.797`** (pooled syn) / **`0.650`** (strat-RW)
    - RoSE Qwen3-30B zs: **`0.077`** / **`0.804`**
    - RoSE Llama 3.3 fs: **`0.769`** / **`0.552`**
  - **All 3 RoSE decreases persist** under matched within-source human $r_{\mathrm{hum}}$.
- **`X6` (`x6_decision_stability.csv`):**
  - On RoSE Qwen3-30B zs, `pooled` picks `ROUGE-2` (`0/3` top-3 human overlap, `53.0%` pairwise agreement) while `strat` picks `chrF(6,0)` (`3/3` top-3 overlap, `83.3%` pairwise agreement). On MOCHA Qwen3-30B zs, filtering disagrees with pooled on `20.4%` of pairs and doubles top-3 human overlap (`0.333 → 0.667`).
- **`X10` (`x10_near_duplicates_summary.csv`, `x10_manual_sample_50.{csv,md}`):**
  - At similarity $\ge 0.90$ (edit distance $\le 0.10$), total exact + near-duplicate reference rates reach **`29.8–71.3%`** on MOCHA (`2,525` pairs), **`29.4–84.8%`** on CUS-QA (`6,576` pairs), and **`0.8–10.8%`** on RoSE (`100` pairs). 50-pair human audit sheet ready (`25` MOCHA, `20` CUS-QA, `5` RoSE; `27/50` adjacent, `3/50` case/punct-only).
- **`X12` (`x12_ppi_audit.csv`):**
  - Bitwise zero unlabeled-label leakage assertion **PASSED**. Strict in-fold rank refitting vs. weight-only cross-fitting changes RMSE by $\le 0.0022$ ($n=20$) / $\le 0.0001$ ($n \ge 50$) and coverage by $\le 0.67$ pp; empirical max $|\text{bias}| \le 0.017$ for $n \ge 50$ (`0.023–0.051` at $n=20$).

---

## 4. Tables & Provenance Ready for LaTeX

- **`TODO C`:** `results/revised_x/todo_c_collision_pairs_matrix.{csv,tex}`
- **`TODO F`:** `results/revised_x/todo_f_28config_per_metric.csv`
- **`TODO H`:** `results/revised_x/todo_h_ppi_28cells.csv`, `todo_h_ppi_n50_n200.tex`
- **`B2` & `TODO B`:** `results/revised_x/todo_b_baseline_prompts_and_b2_licenses.md` (neither `anthonywchen/MOCHA` nor `eiglerl/meta-judge` has a `LICENSE` file; exact generation prompts/decoding scripts archived).
- **Package Versions:** `results/revised_x/package_versions.csv` (plus Colab A100: `transformers 5.24.1`, `kernels 0.18.2`, `bitsandbytes`, `accelerate`).
- **Compute Budget:** Phase 2 Colab T4 (~1.5 GPU hrs) + Phase 3 Colab A100-40GB (`~1.0` GPU hr / `10.61` Colab compute units, `$0` API cost) + local RTX 5060 E1 scoring (~1.5 GPU hrs).
- **Only remaining human items:** (1) fill `manual_label` on 50 pairs in `results/revised_x/x10_manual_sample_50.csv`, (2) create anonymous repo link (`TODO A`), (3) paste these verified numbers into the revised LaTeX source.
