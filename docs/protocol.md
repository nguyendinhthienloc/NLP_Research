# Protocol

Last updated: 2026-12-12 (updated for the **Noise-Aware & Debiased Meta-Evaluation** method-paper pivot; pre-freeze changes recorded in the decision log of [plan.md](plan.md)). Companion to [plan.md](plan.md).

## Purpose and status

This protocol is the operational spec for our Rank A/A* method paper (**80% Statistical Method + 20% Practical Tools: Noise-Aware & Debiased Meta-Evaluation**): anyone on the team should be able to run any experiment from it without asking. [plan.md](plan.md) says what, who and when; this file says exactly how.

- **Status:** draft. It freezes on Dec 16 (gate G2), when this file is committed as the pre-registration, before the Vietnamese full generation starts.
- **After the freeze:** any change goes into the Deviations log with a date and reason, and is reported in the paper's appendix.
- **Sources of the rules:** decisions from the Nov 28 planning session and the Dec 12 method-paper pivot. Where a gap remains, the rule holds a proposed default, tagged **[default]** and listed in the last section for the team to confirm or change before the freeze.

## Definitions and notation

All correlations are Spearman's ρ with average ranks for ties. Every quantity below is computed separately for each synthetic set.

- **Reference** r: one gold text. MOCHA: one unique (reference, question, context) triple from `dev.json`, in the baseline's `source_index` order. RoSE: one reference summary. Vietnamese: one XL-Sum reference summary.
- **Damage level** ℓ ∈ {0, …, 5}: 0 paraphrase, 1 surface noise, 2 omission, 3 minor entity error, 4 major swap or negation, 5 fluent but wrong.
- **Item** x = (r, ℓ, text): the LLM rewrite of r at requested level ℓ. Each reference has exactly 6 items.
- **Synthetic set** S: one generator × one prompting mode (zero- or few-shot) × one split. N references give 6N items.
- **Metric configuration** k ∈ {1, …, K} (K = 28 for the baseline set), belonging to **family** f(k) (7 families × 4 configs).
- **Human score** h(y): the benchmark's human judgment of a system output y (MOCHA: the 1–5 correctness score; SEAHORSE: see Data).

$$
\begin{aligned}
r_{\text{syn}}^{(k)} &= \rho\big(m_k(x),\,-\ell(x)\big) \text{ over all } x \in S && \text{(pooled, the baseline's definition)}\\
\tilde r_{\text{syn}}^{(k)} &= \frac{1}{|R'|}\sum_{r \in R'} \rho\big(m_k(x),\,-\ell(x)\big) \text{ over the 6 items of } r && \text{(stratified)}\\
r_{\text{hum}}^{(k)} &= \rho\big(m_k(y),\,h(y)\big) \text{ over all human-scored outputs } y\\
\mathrm{MC} &= \rho\big(\{r_{\text{syn}}^{(k)}\}_{k=1}^{K},\ \{r_{\text{hum}}^{(k)}\}_{k=1}^{K}\big)
\end{aligned}
$$

- **Stratified r_syn:** R′ = **all** references. When m_k gives the same score to all 6 items of a reference (common for BLEU-4 and ROUGE-4 on short answers), that reference contributes ρ = 0, not a dropped value. Dropping them would score sparse metrics only on the references where they work and inflate their stratified r_syn. The share of constant-score references per config is reported as its own result.
- **Collision:** a reference has a collision if 2 or more of its 6 texts are byte-identical (primary). The secondary definition compares texts after Unicode NFC, lowercasing and whitespace collapse.
- **Clean reference:** a reference with no collision under the primary definition.
- **Common Clean Intersection ($R_{\text{clean}}^{\cap}$):** the subset of MOCHA validation references that are clean across *all 6* generators simultaneously. Restricting comparisons to $R_{\text{clean}}^{\cap}$ eliminates generator-specific selection bias when comparing generators or injecting controlled noise.
- **Unified Length- & Language-Aware Error Taxonomy:** synthetic validation errors partition by text length and language:
    - *Short-text QA (MOCHA, CUS-QA):* dominated by byte-identical adjacent-level label collisions and verbatim reference copies.
    - *Long-text summarization (RoSE, SEAHORSE VI):* byte collisions are rare (< 2%); errors manifest as semantic drift, non-monotonic damage severity, Vietnamese tone/diacritic flips, pronoun/kinship-term swaps, broken multi-syllable words, and diacritic-stripping tokenizer bugs.

### Constructive Method Components (Components A–C)

- **Component A — Diagnostics & VI Patch (`src/mcaudit/diagnostics.py`, `src/mcaudit/vi_metrics.py`):**
    - *Continuous Reliability Weights $w_i \in [0, 1]$ (`diagnostics.py`):* for each reference $r_i$ (or item), assigns a continuous reliability score combining (i) collision rate among its 6 damage levels, (ii) verbatim-copy penalty for levels $\ell \ge 1$ matching the reference, and (iii) semantic-drift / monotonicity diagnostics for long-text summaries where byte collisions are rare **[default: geometric/multiplicative combination of sub-scores, frozen at G2]**. Binary filtering is the hard special case $w_i \in \{0, 1\}$.
    - *Accent-Aware Vietnamese ROUGE Tokenizer (`vi_metrics.py`):* applies Unicode NFC, canonical tone-placement normalization, and diacritic-preserving syllable tokenization, replacing `rouge_score`'s default `[a-z0-9]` regex that deletes Vietnamese diacritics.
- **Component B — Tier 1 Noise-Aware Estimators (Zero Extra Human Labels, `src/mcaudit/estimators.py`):**
    - *Reliability-Weighted MC (`RW-MC`):* computes weighted synthetic correlation $r_{\text{syn}, w}^{(k)}$ using reliability weights $w_i \in [0, 1]$ (weighted Spearman / weighted stratified rank correlation across references), then $\mathrm{RW\text{-}MC} = \rho(\{r_{\text{syn}, w}^{(k)}\}_{k=1}^{K}, \{r_{\text{hum}}^{(k)}\}_{k=1}^{K})$ with paired cluster bootstrap CIs.
    - *7-Family MC (`Family-MC`):* averages $r_{\text{syn}}^{(k)}$ (or $r_{\text{syn}, w}^{(k)}$) and $r_{\text{hum}}^{(k)}$ within each of the 7 metric families, then takes Spearman $\rho$ over the 7 family means with paired cluster bootstrap CIs. Because 7 points move by 0.036 per adjacent rank swap, `Family-MC` is reported as a **descriptive / rank-stability diagnostic** alongside 28-config MC and never carries a standalone hypothesis test.
    - *DHP Statistical Discernment:* proportion of damage-level pair comparisons where a metric statistically separates levels (paired significance / discernment rate per the DHP benchmark framework).
    - *Dual-Perspective Local Adjacent-Pair Accuracy:* within-reference pairwise ordering accuracy on adjacent damage levels $(\ell, \ell+1)$, measuring local sensitivity without cross-reference pooling confounders.
- **Component C — Tier 2 Few-Shot Human Debiasing (`src/mcaudit/ppi_meta.py`):**
    - Given a benchmark pool of **real human-rated system outputs** $Y$ (MOCHA, RoSE, SEAHORSE) with an automated proxy score $f(y)$ available for all $y \in Y$ (size $N$) and true human scores $h(y)$ observed on a randomly sampled labeled subset $Y_{\text{lab}} \subset Y$ of budget $n \in \{20, 50, 100, 200\}$ (**zero distribution mismatch**: $f(y)$ and $h(y)$ are evaluated on the exact same system outputs):
    - For each metric $m_k$, let $\hat{\theta}_{\text{proxy,all}}(m_k) = \rho(m_k(y), f(y))$ on the full unlabeled pool $Y$ (size $N$), and let $\hat{\theta}_{\text{hum},\mathcal{L}}(m_k)$ and $\hat{\theta}_{\text{proxy},\mathcal{L}}(m_k)$ be the human and proxy correlations estimated on the labeled subset $Y_{\text{lab}}$ (size $n$).
    - The Prediction-Powered Inference (PPI++) / cross-fitted control-variate estimator is:
      $$\hat{\theta}_{\text{PPI++}}(m_k) = \hat{\theta}_{\text{hum},\mathcal{L}}(m_k) + \hat{\lambda}_k\big(\hat{\theta}_{\text{proxy,all}}(m_k) - \hat{\theta}_{\text{proxy},\mathcal{L}}(m_k)\big)$$
      which is unbiased for $\theta_{\text{hum}}(m_k)$ for every $\lambda \in [0, 1]$ (setting $\lambda = 0$ recovers human-only; $\lambda = 1$ gives standard PPI; 5-fold cross-fitted variance-minimizing $\hat{\lambda}_k \in [0, 1]$ gives PPI++), yielding asymptotically valid 95% CIs and debiased metric meta-rankings $\mathrm{MC}_{\text{PPI++}}$.

## Hypotheses

Three hypotheses are confirmatory and carry the paper's main claims; the rest are exploratory and reported as such. H2 was fixed before the Dec 2 talk and evaluated in E1 (Nov 28); H1 and H3 are fixed prior to the Dec 16 pre-registration freeze.

| ID | Hypothesis | Type | Decision rule |
| --- | --- | --- | --- |
| H1 | **Component C (Tier 2 PPI Debiasing):** On real human-rated system outputs (MOCHA, RoSE, SEAHORSE), PPI++ at human budget $n = 50$ achieves strictly lower RMSE of metric-level human correlation $r_{\text{hum}}^{(k)}$ than the human-only estimator at $n = 50$, while maintaining empirical 95% CI coverage $\ge 0.90$ | Confirmatory | Paired bootstrap / Wilcoxon test on RMSE difference (PPI++ − human-only) $< 0$ at Holm-adjusted $\alpha$, AND empirical 95% CI coverage $\ge 0.90$ across 200 replicates **[default budget $n = 50$]** |
| H2 | **E1 Preliminary Audit (completed Nov 28):** MC is insensitive to natural label noise: removing colliding references barely changes MOCHA MC (28-config MC) | Confirmatory | Three outcomes per set, see below. H2 holds if every set is *equivalent* **[margin ±0.10]**. *(Evaluated Nov 28: not supported.)* |
| H3 | **Causal Noise Injection & Component B (`RW-MC`):** On the common clean intersection ($R_{\text{clean}}^{\cap}$), controlled noise injection moves naive MC away from its clean value, and `RW-MC` reduces $|\Delta\mathrm{MC}|$ relative to naive MC | Confirmatory | At $p = 0.3$ (adjacent collapse), the 95% band of naive $\Delta\mathrm{MC}$ (noisy − clean) excludes 0 with median $|\Delta\mathrm{MC}| > 0.10$, AND median $|\Delta\mathrm{MC}_{\text{RW}}|$ is strictly smaller than median $|\Delta\mathrm{MC}_{\text{naive}}|$ |
| H4 | Generator rankings on MOCHA are statistically unstable (wide overlapping CIs) and shift on $R_{\text{clean}}^{\cap}$ | Exploratory | Count of generator pairs whose MC 95% CIs overlap on all items vs. $R_{\text{clean}}^{\cap}$ |
| H5 | Tier 1 estimators (`RW-MC`, `Family-MC`, stratified $r_{\text{syn}}$) and Rank A/A* diagnostics (DHP statistical discernment, Dual-Perspective local adjacent-pair accuracy) expose ranking discrepancies across MOCHA, CUS-QA, RoSE, and a public Rank A/A* perturbation dataset | Exploratory | Point estimates and 95% CIs of rank agreement $\rho$ across estimators and datasets |
| H6 | Failure modes follow the unified length-/language-aware error taxonomy in Vietnamese summarization (SEAHORSE XL-Sum), where continuous reliability weights $w_i$ capture drift beyond byte collisions | Exploratory | Comparison of collision rates, drift weights $w_i$, and $\Delta\mathrm{MC}$ (`RW-MC` vs. naive MC) in VI vs. EN |
| H7 | Judges favour texts from their own model family (circularity) | Exploratory | $r_{\text{syn}}$ of each judge on same-family vs. other-family generators |
| H8 | Default `rouge_score` misses Vietnamese tone-mark damage, whereas our Component A accent-aware ROUGE tokenizer (`src/mcaudit/vi_metrics.py`) restores sensitivity | Exploratory | $r_{\text{syn}}$ and Dual-Perspective local accuracy of default vs. accent-aware ROUGE restricted to tone-mark operator items |

**H2 outcomes, decided per set from the 90% CI of ΔMC (filtered − all):**

| Outcome | Rule | What we may claim |
| --- | --- | --- |
| Equivalent | The whole CI lies inside ±0.10 | MC did not move beyond the margin for this set |
| Different | The CI excludes 0 **and** the point estimate lies outside ±0.10 | Label noise changed MC for this set |
| Inconclusive | Anything else (e.g. a wide CI that crosses the margin) | Nothing about direction; report the CI and the reduced n |

The headline follows the pattern across the 6 sets: all equivalent → "MC can't see label noise"; any different → "label noise changes MC, and nobody checks it"; mostly inconclusive → the claim rests on E2, where noise is controlled and n is not reduced. **An inconclusive set is never reported as "MC moved".** Filtering removes up to ~59% of references in the Qwen sets, so wide CIs there are expected.

**H2 status (E1, Nov 28, all 28 configs, B = 1000): not supported.** The H2 rule was committed before E1 ran. Outcomes: 1 *different* (Qwen 3 zero-shot, ΔMC −0.331, 90% CI [−0.398, −0.233]), 2 *equivalent* (both Llama 3.3 sets), 3 *inconclusive* (both Scout sets, Qwen 3 few-shot). The headline follows the pre-registered alternative. Per-set outcomes are in `results/e1/summary.md`. H3 was revised accordingly before E2 has any data.

## Data and sampling rules

All random choices use the global seed 20261202 **[default]**, with a fixed derived seed per experiment written in its config file.

| Dataset | Used for | Inclusion | Exclusion and checks |
| --- | --- | --- | --- |
| MOCHA synthetic (baseline `mocha.zip`) | E1–E3, E5(b) | Validation split, all 6 sets, 1,436 references × 6 levels; common clean intersection $R_{\text{clean}}^{\cap}$ for E2 | Test split reported for duplicate rates only (it has no human scores) |
| MOCHA human (original release, `dev.json`) | r_hum, E5(a) PPI | All 4,009 scored validation candidates | Our r_hum must match the released `mocha_validation_hf_corrs.json` within 0.01 per config (verified within 0.0002) |
| CUS-QA synthetic + human (baseline `cus_qa.zip`) | E3 | Czech only | sk, uk and the English translations go to the appendix only if time allows. Human-score availability verified before G2 |
| RoSE synthetic + human (baseline `rose.zip`, RoSE release) | E3, E5(a) PPI, E5(b) | All references (long-text summarization regime) | Same r_hum check as MOCHA |
| Public Rank A/A* perturbation dataset (DHP Benchmark or Dual-Perspective) | E3 | Full public release of selected dataset **[default: DHP Benchmark; confirm at G2]** | Verify schema, perturbation levels, and metric overlap before Dec 16 freeze |
| SEAHORSE Vietnamese | r_hum for E4, E5(a) PPI | Rows with `gem_id` starting `xlsum_vietnamese`, joined to GEM XL-Sum references (100% join) | Drop `model=reference` rows. Drop rows missing Q4 or Q5. Deduplicate identical (article, system) pairs. Report all counts |
| XL-Sum Vietnamese references | E4 synthetic side, E5(b) | 500 references sampled uniformly from articles that have 2+ rated non-reference systems in SEAHORSE | Exclude references under 10 or over 80 syllables **[default]** |

**Human score for SEAHORSE:** h = (Q4 + Q5) / 2 with Yes = 1 and No = 0, so h ∈ {0, 0.5, 1}. Q4 (attribution) and Q5 (main ideas) are also reported separately.

**Nested subsamples:**

- The Gemini-judge subsample is the first 200 of a seeded permutation of the 500 Vietnamese references.
- The E4 pilot is the first 50 of a different seeded permutation. Pilot outputs are discarded after the pilot.
- Gemini judges the SEAHORSE side too, on a seeded sample of 500 articles **[default]**. The Qwen judge scores all SEAHORSE summaries.

**E5 PPI validation & qualitative sampling rules (no author-run blind human rating):**

- **E5(a) PPI Few-Shot Human Budgets:** On each gold human benchmark (MOCHA `dev.json`, RoSE, SEAHORSE VI), sample human budgets $n \in \{20, 50, 100, 200\}$ by source reference/article cluster (200 seeded Monte Carlo replicates per budget). Both the proxy $f(y)$ and the human score $h(y)$ are evaluated on the exact same system outputs $y \in Y$ (zero distribution mismatch).
- **E5(b) Transparent Qualitative Error Analysis:** Stratified verbatim examples drawn across every category of the unified length- & language-aware error taxonomy (at least 5 traceable examples per category, published verbatim with source IDs in `results/e5/qualitative_examples.md`).
- **E5(c) Optional External Volunteers:** Project authors (Loc, Triet, Member 3, Member 4) **never** act as blind human raters. Independent non-author volunteers may be added only as an optional auxiliary check if recruited externally.

## Metrics, judges and text processing

English and Czech use the baseline's 28 configurations unchanged. Vietnamese adapts the same 7 families (using mBERT and XLM-R for BERTScore) and adds two open LLM judges.

**English and Czech (E1–E3):**

- Use `METRICS_KWARGS` from the baseline's `src/metrics/hf_metrics.py`, with its pinned `evaluate` module hashes.
- BERTScore uses the library default backbone per language. Confirm in week 1 which model and layer that resolves to (expected: roberta-large for en, multilingual BERT for cs).
- COMET receives exactly the inputs the baseline code passes. Reimplement that logic faithfully; don't reinvent it.

**Vietnamese (E4) [default configs]:**

| Family | Configurations | Vietnamese adaptation |
| --- | --- | --- |
| BLEU | orders 1–4 | Syllable tokens: NFC, lowercase, split on whitespace and punctuation |
| chrF | char 4/6 × word 0/2 | None needed (character based) |
| ROUGE | 1, 2, 4, L | Component A accent-aware Vietnamese ROUGE tokenizer (`src/mcaudit/vi_metrics.py`); benchmarked against default `rouge_score` (which deletes diacritics) |
| METEOR | α × γ as baseline | Exact-match module only (no Vietnamese stemmer or synonyms) |
| BERTScore | mBERT (`bert-base-multilingual-cased`, L9); XLM-R base (`xlm-roberta-base`, L12); XLM-R large (optional) | 512-token context, no manual word segmentation, ungated HF weights (replaces PhoBERT) |
| BLEURT | BLEURT-20, BLEURT-20-D12 | Multilingual checkpoints only |
| COMET | wmt22-da, wmt20-da, cometinho, wmt20-qe | QE gets the article truncated to 512 tokens as source |
| LLM judge | Qwen3-30B-A3B-Instruct-2507; Gemini 3.5 Flash-Lite (pinned) | See below |

**Text normalization (Vietnamese):** apply Unicode NFC and one tone-placement convention (e.g. "hòa" and "hoà" become one form) to references, synthetic texts and SEAHORSE summaries before any metric or collision check. Otherwise metrics see spurious damage that is only an encoding difference.

**LLM judge rules:**

- **Prompt:** reference-based. The judge sees the reference and one candidate and rates on a 1–5 rubric how well the candidate preserves the reference's meaning. The same prompt scores both the synthetic items and the SEAHORSE summaries. The final prompt text is frozen at G2.
- **Decoding:** temperature 0 (Qwen) and a JSON output of `{"id", "score"}`. Gemini 3.x removed some sampling parameters, so it uses its defaults with the lowest `thinking_level`; record the exact request settings.
- **Qwen setup:** use `Qwen3-30B-A3B-Instruct-2507`, the non-thinking release. The original hybrid Qwen3 checkpoint has thinking mode on by default, which multiplies output length and runtime. Run it through vLLM's offline batched API with a capped context length, not one HTTP call per item.
- **Batching:** Qwen scores one item per prompt, many prompts per vLLM batch. Gemini scores 10 per call, drawn so that no batch holds two items of the same reference, which avoids judging levels side by side **[default]**.
- **Parse failures:** retry once, then record as missing. Report the missing rate per judge and drop references with a missing item from that judge's r_syn.

## E1: MC recompute with and without collisions

Owner A, checked by B. Due Dec 1 for the slides, finalized in week 1. It answers H2 and supplies the metric scores that E2 and E3 reuse.

1. **Load** the 6 MOCHA validation sets. Assert 1,436 references × 6 levels per set, no empty texts, levels 0–5 each exactly once per reference.
2. **Collisions:** flag each reference under the primary and secondary definitions. The primary rates must equal the verified table (58.8, 59.7, 42.1, 41.2, 20.1, 17.8%); stop if they don't.
3. **r_hum:** recompute all 28 configs on the 4,009 MOCHA validation candidates and compare with the released file. A difference above 0.01 for any config means the metric setup is wrong; fix it before going on.
4. **Score** every unique text once (identical texts share a score), in this order: BLEU, chrF, ROUGE, METEOR (CPU) → BERTScore → COMET → BLEURT. Cache one file per (set, config).
5. **Gate G1:** the unfiltered pooled r_syn must match the paper's Table 6 within 0.05 for every config it reports. If it doesn't, no MC result is shown or claimed.
6. **Compute MC** three ways per set:
    - all items;
    - filtered: drop every reference with a collision (primary rule);
    - sensitivity: keep the references but drop every item whose text equals another level's text for the same reference.
7. **Uncertainty:** the paired bootstrap in the Statistical analysis plan gives 95% CIs for each MC and for ΔMC (filtered − all), plus the 90% CI used by H2.
8. **Outputs:** `results/e1/collisions.parquet`, `results/e1/scores/<set>/<config>.parquet`, `results/e1/mc.csv` (set, variant, MC, CI low, CI high, n refs).

**Fallback for Dec 2:** if GPU time runs out, report MC over the configs finished so far, label which families are included, and say the rest is in progress.

## E2: Common clean intersection & controlled noise-injection curve

Owner B, weeks 1–2, CPU only (plus one fast reference-vs-reference scoring pass for verbatim copy). It answers H3, eliminates generator-specific selection bias, establishes causality for E1, and stress-tests Component B (`RW-MC`). It reuses E1's cached metric scores.

1. **Base data:**
    - **Primary (Selection-Bias-Free):** the **Common Clean Intersection** ($R_{\text{clean}}^{\cap}$)—references that have zero collisions across *all 6* MOCHA generators simultaneously.
    - **Replications:** per-generator clean references (including Llama 3.3 few-shot, 82% clean) reported alongside $R_{\text{clean}}^{\cap}$.
2. **Noise rates:** p ∈ {0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6}, the share of references corrupted.
3. **Three corruption types** (applied to the chosen references only):
    - **Adjacent collapse (duplicate-style, primary):** pick one adjacent level pair (ℓ, ℓ+1), with each pair's probability proportional to how often it collides naturally in that set, and give level ℓ+1 the level-ℓ text and scores. Mimics the natural collision noise in E1.
    - **Random swap:** swap the labels of two randomly chosen items of the reference (same texts, wrong ordering).
    - **Verbatim copy:** replace the level-0 (or randomly chosen damaged level) text with the reference itself (uses one fast reference-vs-reference scoring pass across the 28 configs). Mimics the verbatim copies observed in Qwen 3 zero-shot.
4. **Replicates:** 200 per (type, p), each with its own derived seed.
5. **Per replicate:** compute (a) naive pooled MC, (b) Component B `RW-MC` (using `src/mcaudit/diagnostics.py` reliability weights $w_i \in [0, 1]$), (c) `Family-MC`, (d) DHP statistical discernment, (e) Dual-Perspective local adjacent-pair accuracy, and (f) mean $r_{\text{syn}}$ and rank agreement $\rho(\text{noisy } r_{\text{syn}}, \text{clean } r_{\text{syn}})$.
6. **Report:** median and 2.5–97.5 percentile band of naive MC vs. `RW-MC` (and DHP / Dual-Perspective) per $p$ and corruption type. Plot naive MC, `RW-MC`, and mean $r_{\text{syn}}$ against $p$ on one main-paper figure.
7. **Outputs:** `results/e2/curve.csv` (set, base_pool, type, p, replicate, naive_MC, RW_MC, family_MC, dhp_discernment, dual_local_acc, mean_rsyn, rank_agreement) and `paper/figures/e2_noise_curve.pdf`.

**Reading the result:** E2 is the causal mechanism test for E1 and the stress test for Component B. Running on $R_{\text{clean}}^{\cap}$ proves that generator differences and noise shifts are not population-shift artefacts. Comparing adjacent collapse, random swap, and verbatim copy isolates which noise mechanisms destabilize naive MC (E1's `mc_nocopy` already shows that dropping verbatim copies alone leaves Qwen 3 zero-shot at 0.853 vs. 0.872, pointing to adjacent collapse as the primary driver) and tests whether `RW-MC` suppresses $|\Delta\mathrm{MC}|$ across all 6 generators. Report the direction of $\Delta\mathrm{MC}$ for every set, not only the striking one.

## E3: Tier 1 estimators & multi-benchmark audit (incl. Rank A/A* perturbation dataset)

Owner B with A for scoring and D for Rank-A dataset curation, weeks 1–2. It answers H4 and H5, evaluates Component A (`diagnostics.py`) and Component B (`estimators.py`), and eliminates the "workshop-only" scope trap by auditing a public Rank A/A* perturbation dataset.

1. **Benchmarks:**
    - MOCHA validation (from E1, both all items and $R_{\text{clean}}^{\cap}$);
    - CUS-QA Czech (short-text QA transfer);
    - RoSE (long-text summarization regime—tests semantic drift & continuous weights $w_i$ where byte collisions are 0–1.4%);
    - **At least one public Rank A/A* perturbation dataset:** DHP Benchmark or Dual-Perspective dataset (exact dataset and version pinned at Gate G2, Dec 16).
    - For CUS-QA, RoSE, and the Rank A/A* dataset, repeat E1 sanity checks (schema, diagnostics, $r_{\text{hum}}$ verification).
2. **Per dataset / synthetic set, compute (`src/mcaudit/diagnostics.py`, `src/mcaudit/estimators.py`):**
    - continuous reliability weights $w_i \in [0, 1]$ and error-taxonomy breakdown;
    - naive pooled MC with 95% paired cluster bootstrap CI;
    - **Component B `RW-MC`** with 95% paired cluster bootstrap CI;
    - **Component B `Family-MC`** (7 family points, descriptive) with 95% CI;
    - stratified $r_{\text{syn}}$ and stratified MC;
    - **DHP statistical discernment** rate per metric;
    - **Dual-Perspective local adjacent-pair accuracy** per metric.
3. **H4:** for MOCHA (all items vs. $R_{\text{clean}}^{\cap}$), list every pair of synthetic sets and whether their MC / `RW-MC` 95% CIs overlap. Count how many of the baseline's "best generator" calls survive.
4. **H5:** rank agreement $\rho$ across naive MC, `RW-MC`, `Family-MC`, stratified MC, DHP discernment, and Dual-Perspective local accuracy, with 95% CIs. Identify the metric configs whose rank shifts the most.
5. **Outputs:** `results/e3/protocol.csv` (benchmark, set, estimator, score, ci_low, ci_high, n_refs), `results/e3/rank_a_audit.csv`, and one summary table for the paper.

**Time box:** if CUS-QA's human scores are missing or the sanity gate fails there, drop CUS-QA by Dec 16 and keep MOCHA + RoSE + the public Rank A/A* perturbation dataset.

## E4: Vietnamese transfer & accent-aware ROUGE patch

Owner C with A for compute. The rubric, accent-aware ROUGE patch (`src/mcaudit/vi_metrics.py`), and pilot run in week 2; generation in week 3; scoring Dec 24–Jan 6. It answers H6–H8.

**Scale and operators.** Keep the 0–5 definitions, written in Vietnamese with one example each. The Vietnamese operators slot into existing levels **[default mapping]**:

| Level | Baseline meaning | Vietnamese operator added |
| --- | --- | --- |
| 1 | Surface noise | Syllable-boundary or spacing error (broken multi-syllable word) that keeps the meaning recoverable |
| 3 | Minor entity error | Pronoun or kinship-term swap (e.g. anh ↔ em); tone-mark change on a peripheral word |
| 4 | Major swap or negation | Tone/diacritic flip that changes a key word's meaning (ma / má / mà / mả / mã / mạ) |

The prompt asks the model to tag each output with the operator it used, so H8 can filter by tag.

**Procedure:**

1. **Prompts:** zero-shot (definitions only) and few-shot (definitions + 2 worked examples written by C, not taken from the 500 sampled references). One call per reference returns all 6 levels as JSON.
2. **Generators:**
    - `Qwen3-30B-A3B-Instruct-2507` (4-bit AWQ, vLLM offline batching, Colab Pro L4).
    - A Vietnamese 7–8B model, SeaLLM or Vistral, chosen in the pilot by parse rate and fluency. It runs on a free Colab T4 with Hugging Face `transformers` and 4-bit weights, not vLLM: the T4 lacks FlashAttention-2 and vLLM's quantized paths are unreliable there.
    - Gemini 3.5 Flash-Lite, pinned by exact model name. The 2.5 models are rerouted by Google on Dec 1, 2026, so never call a 2.5 name. Free-tier quotas are per Google Cloud project; check each member's live limits in AI Studio before the run.
    - Decoding: temperature 0 where the API allows it, max 1,024 new tokens, model revisions pinned.
3. **Pilot (50 references, week 2):** go if at least 90% of outputs parse into 6 non-empty texts **[default]**. Measure collisions, verbatim copies, and semantic drift (`diagnostics.py`). C and D inspect 10 references per generator to verify operator adherence and flag misunderstood levels. One prompt revision is allowed; then the prompts freeze at G2.
4. **Full run (week 3):** 500 references × 3 generators × 2 modes = 18k texts. A failed parse is retried once at temperature 0.3 **[default]**; if it fails again, the reference is dropped from that set and counted.
5. **Scoring:**
    - All Vietnamese metric configs on all 18k texts and on the SEAHORSE summaries, including **both** default `rouge_score` and our Component A accent-aware ROUGE (`src/mcaudit/vi_metrics.py`) for the H8 ablation.
    - Qwen judge on all of them.
    - Gemini judge on the 200-reference subsample (7.2k texts, about 720 calls) and on the 500-article SEAHORSE sample (about 200 calls), spread over several days.
6. **Diagnostics & Tier 1 Estimation:**
    - Compute continuous reliability weights $w_i \in [0, 1]$ (`src/mcaudit/diagnostics.py`) covering collisions, verbatim copies (level 1–5 equal to reference after normalization), and semantic drift.
    - Compute naive MC, `RW-MC`, `Family-MC`, DHP statistical discernment, and Dual-Perspective local accuracy on all 500 references (all configs except Gemini) and on the 200-reference subsample (including Gemini).
    - Because long-text summaries rarely have byte collisions (< 5%), report the binary collision rate alongside continuous $w_i$ drift weights to validate the unified length- & language-aware error taxonomy (H6).
7. **H7:** a 3 × 2 table of $r_{\text{syn}}$ by generator × judge; compare same-family cells (Qwen–Qwen, Gemini–Gemini) with the rest.
8. **H8:** compare default `rouge_score` vs. accent-aware `vi_metrics.py` ROUGE ($r_{\text{syn}}$ and Dual-Perspective local accuracy) restricted to items tagged with the tone-mark operator.
9. **Outputs:** `data/processed/vi_synthetic/<generator>_<mode>.jsonl`, `results/e4/scores/`, `results/e4/mc.csv`, `results/e4/circularity.csv`, `results/e4/vi_rouge_ablation.csv`.

## E5: Tier 2 PPI few-shot human validation & transparent qualitative error analysis

Owners B (Part a) and D (Part b, with C for Vietnamese examples). Runs Dec 17 – Jan 6. It answers H1 and replaces author-run blind human rating.

**Strict anti-confirmation-bias policy:** **Project authors never act as blind human raters.** All quantitative human validation in E5 uses existing gold human benchmarks (MOCHA, RoSE, SEAHORSE); qualitative error analysis is fully transparent with verbatim published examples.

### Part (a): PPI Few-Shot Human Validation Curves (`src/mcaudit/ppi_meta.py`)

1. **Benchmarks (real human-rated system outputs, zero distribution mismatch):**
    - MOCHA validation (`dev.json`, 4,009 human-rated outputs);
    - RoSE (human-rated summaries);
    - SEAHORSE Vietnamese XL-Sum (human-rated summaries, $h = (\text{Q4} + \text{Q5})/2$).
2. **Proxy $f(y)$ and human score $h(y)$ on the exact same outputs $y \in Y$:** for every output $y \in Y$, compute an automated proxy score $f(y)$ (e.g., LLM judge or reference-based/reference-free proxy; pinned at G2). Because $f(y)$ and $h(y)$ are evaluated on the exact same system outputs $Y$, there is **no distribution mismatch** between the unlabeled pool $Y$ and the labeled subset $Y_{\text{lab}}$.
3. **Human budgets:** $n \in \{20, 50, 100, 200\}$ sampled by source reference/article cluster, with 200 seeded Monte Carlo replicates per $(benchmark, n)$.
4. **Estimators compared (for every metric $m_k$):**
    - *Human-only ($n$):* $\hat{\theta}_{\text{hum}, n}(m_k)$ using only the $n$ labeled outputs;
    - *Proxy-only ($N$):* $\hat{\theta}_{\text{syn}}(m_k)$ using only $f(y)$ on all $N$ outputs (zero human labels);
    - *Standard PPI ($\lambda = 1$):* $\hat{\theta}_{\text{syn}}(m_k) + \hat{\Delta}_n(m_k)$;
    - *Power-tuned PPI++ ($\hat{\lambda}^*$):* $\hat{\theta}_{\text{syn}}(m_k) + \hat{\lambda}^* \hat{\Delta}_n(m_k)$ with variance-minimizing $\hat{\lambda}^*$ estimated on $Y_{\text{lab}}$.
5. **Evaluation metrics (against full-dataset gold human correlation $r_{\text{hum}}^{(k)}$):**
    - RMSE and MAE of $\hat{r}_{\text{hum}}^{(k)}$ across metrics $k = 1, \dots, K$;
    - Empirical 95% CI coverage (target $\ge 0.90$, nominal 0.95) and average CI width;
    - Meta-ranking accuracy $\rho(\{\hat{r}_{\text{hum}}^{(k)}\}, \{r_{\text{hum, gold}}^{(k)}\})$ as a function of budget $n$.
6. **Outputs:** `results/e5/ppi_curves.csv` (benchmark, n, estimator, replicate, rmse, mae, coverage_95, ci_width_95, meta_rho) and `paper/figures/e5_ppi_curves.pdf`.

### Part (b): Transparent Qualitative Error Analysis

1. **Taxonomy coverage:** Curate at least 5 verbatim, ID-traceable examples for every failure mode in the unified length- & language-aware error taxonomy:
    - Short-text QA (MOCHA): adjacent-level collisions, verbatim reference copies, non-duplicate semantic distortion (e.g., level-0 "paraphrase" altering key entities);
    - Long-text summarization (RoSE, SEAHORSE VI): semantic drift / non-monotonic damage, Vietnamese tone/diacritic flips, pronoun/kinship-term swaps, broken multi-syllable words, and default `rouge_score` diacritic-stripping failures vs. `vi_metrics.py`.
2. **Full transparency:** Publish every example verbatim with its dataset, generator, `source_index` / `gem_id`, requested level, metric scores, and reliability weight $w_i$ in `results/e5/qualitative_examples.md` and `results/e5/qualitative_examples.json`. No private or unverified ratings are claimed.

### Part (c): Optional Independent External Volunteers (Strictly Non-Author)

- Only if independent volunteers outside the author team are recruited before Jan 6; never required for any confirmatory hypothesis (H1–H3). If recruited, document volunteer background, blinding, inter-rater Krippendorff's $\alpha$, and IRB/ethics exemption in the Responsible NLP checklist and report as an auxiliary check.

## Statistical analysis plan

We report confidence intervals for every number, and claims rest on the three confirmatory tests only. One paired bootstrap serves every MC comparison.

- **Correlation:** Spearman with average ranks (`scipy.stats.spearmanr`). Values are reported to 3 decimals with n.
- **Bootstrap:** B = 1,000 replicates **[default]** with percentile CIs. In each replicate:
    - resample synthetic references with replacement (all 6 items move together);
    - independently resample the human-side units (MOCHA: unique question–context groups; SEAHORSE: articles; RoSE and CUS-QA: their source documents);
    - use the same resample for all configs and for the all / filtered variants, so MC and ΔMC CIs account for the dependence between configs.
- **H1 (PPI Debiasing):** one-sided paired test (Wilcoxon signed-rank / paired bootstrap across the 200 Monte Carlo replicates at budget $n = 50$) testing $\mathrm{RMSE}(\text{PPI++}) < \mathrm{RMSE}(\text{human-only})$ at the Holm-adjusted level, combined with checking that empirical 95% CI coverage $\ge 0.90$ on each benchmark (MOCHA, RoSE, SEAHORSE).
- **H2 (E1 Natural Noise, completed Nov 28):** equivalence (two one-sided tests) with margin ±0.10 on the 28-config MC, i.e. the 90% CI of ΔMC lies inside the margin. Each set gets one of three outcomes (equivalent, different, inconclusive; see Hypotheses). H2 as a whole needs all 6 sets equivalent (intersection–union), so no further correction applies.
- **H3 (Causal Noise Injection & `RW-MC`):** on the common clean intersection ($R_{\text{clean}}^{\cap}$) at $p = 0.3$ (adjacent collapse), the 95% percentile band of naive $\Delta\mathrm{MC}$ (noisy − clean) across the 200 replicates excludes 0 with median $|\Delta\mathrm{MC}| > 0.10$, AND median $|\Delta\mathrm{MC}_{\text{RW}}|$ is strictly smaller than median $|\Delta\mathrm{MC}_{\text{naive}}|$.
- **Multiplicity:** Holm correction across confirmatory tests (H1–H3). Exploratory analyses (H4–H8) get 95% CIs only, no significance claims, and are labeled exploratory in the paper.
- **Missing data:** reported per experiment, never imputed. A reference with any missing item is dropped from that set's $r_{\text{syn}}$.
- **Optional external volunteers (if recruited in E5c):** report Krippendorff's $\alpha$ (ordinal); never used to override confirmatory tests.

## Gates

Each gate is a go/no-go check on the date shown. A failed gate triggers the listed response, not silent slippage.

| Gate | Date | Pass criteria | If it fails |
| --- | --- | --- | --- |
| G0 Team ready | 2026-11-30 | All 4 read the paper and Triet's review; walkthrough done; re-quiz passed | Presenters cover the gaps; reschedule the re-quiz before Dec 2 |
| G1 Reproduction | 2026-12-01 | E1 collision rates exact; r_hum within 0.01; unfiltered r_syn within 0.05 of Table 6 for the configs finished (CPU metrics + BERTScore is enough for Dec 2) | Show only collision rates and CPU-metric r_syn on Dec 2; finish COMET and BLEURT in week 1 |
| G2 Freeze | 2026-12-16 | VI pilot passed; `diagnostics.py`, `vi_metrics.py`, `estimators.py`, `ppi_meta.py` specs locked; public Rank A/A* perturbation dataset pinned; prompts and judge prompt final; this file committed as pre-registration; CUS-QA go/no-go | Shrink E4 to two generators, or drop CUS-QA (keep MOCHA + RoSE + Rank A/A* perturbation dataset) |
| G3 Data complete | 2027-01-06 | All E4 texts scored by metrics and judges; E5(a) PPI validation curves complete on MOCHA, RoSE, SEAHORSE; E5(b) verbatim qualitative error catalog compiled | Cut the Gemini subsample to 100 references; drop few-shot for the Vietnamese 7B. GPU jobs run as supervised batched sessions (Colab Pro stops when the browser closes); every job checkpoints to Drive so a disconnect loses minutes, not hours |
| G4 Results freeze | 2027-01-13 | All tables and figures generated by scripts; no new experiments after this; arXiv decision | Write with what exists; move the rest to future work |
| G5 Paper complete | 2027-01-31 | Full draft, checklist, AI disclosure, every number traced to a script | Course submission as is; ARR later |

## Reproducibility

Every number in the paper must trace back to a committed script, a config file and a pinned environment. Nobody types results by hand.

**Pins:**

- Python 3.11 with **three** small `uv` environments, each with its own lockfile, because their dependencies conflict:
    - `eval-torch`: `evaluate` (with the baseline's module hashes), sacrebleu (signatures recorded), bert-score, unbabel-comet, analysis code;
    - `eval-bleurt`: BLEURT and its TensorFlow stack;
    - `infer-vllm`: vLLM and the Qwen generator/judge.
- Scripts exchange data only through files (parquet/JSONL), never imports across environments.
- **Local GPU (Windows, RTX 5060):** `eval-torch` uses the CUDA 12.8 PyTorch build (required for sm_120). TensorFlow has no GPU on native Windows, so BLEURT runs through the PyTorch port of Google's checkpoints (`lucadiliello/*`, `scripts/e1_score_bleurt_torch.py`) inside `eval-torch`; the TensorFlow runner (`eval-bleurt`) remains for Colab/Linux. Gate G1 checks that the port reproduces the baseline's r_syn.
- **Caches:** set `UV_CACHE_DIR`, `HF_HOME` and `BLEURT_CACHE` to folders under `.cache/` in the repo (ignored by git) when the system drive is short of space.
- A Hugging Face revision hash for every model.
- The Gemini model string, with request dates logged per call.

**Repo layout** (extends the current one):

| Path | Holds | In git? |
| --- | --- | --- |
| `docs/` | This protocol, the plan, notes (Markdown) | Yes |
| `src/mcaudit/` | Core library: `diagnostics.py`, `vi_metrics.py`, `estimators.py`, `ppi_meta.py`, data/metric utilities | Yes |
| `configs/` | One YAML per experiment run: data, configs, seeds | Yes |
| `scripts/` | Data loading, scoring, analysis, figure and table generation | Yes |
| `data/raw/` | Downloads (baseline zips, MOCHA, SEAHORSE, XL-Sum, Rank A/A* perturbation dataset) | No |
| `data/processed/` | Our generated synthetic sets and processed benchmark tables | Yes, if small; otherwise release separately |
| `results/` | Per-experiment outputs listed above (incl. `results/e5/qualitative_examples.md`) | Yes (CSV/parquet/MD) |
| `paper/figures/`, `paper/tables/` | Generated only by scripts | Yes |

**Run metadata:** every output file records the git commit, the config file hash and the date.

**Licensing:**

- The baseline code has no license, so we reimplement and never commit or redistribute its code or data zips.
- Our generated data and labels are released under CC-BY-4.0 **[default]**.
- SEAHORSE is CC-BY-4.0 and is cited and attributed.

## Deviations log

Empty until the Dec 16 freeze. Every change to this protocol after the freeze gets a row here.

| Date | Section | Change | Reason | Agreed by |
| --- | --- | --- | --- | --- |
|  |  |  |  |  |

## Defaults to confirm before the freeze

The planning session did not decide these. Each holds a proposed default; tick it to accept, or change the rule above and note the change in the commit message. The first group shapes the paper's claims, so settle it at the Dec 2 debrief.

**Shape the claims (decide first):**

- [ ] H2 and H3 margin of ±0.10 on MC (H2 already evaluated Nov 28)
- [ ] H1 confirmatory PPI human budget $n = 50$ and empirical 95% CI coverage threshold $\ge 0.90$
- [ ] E2 primary base pool = Common Clean Intersection ($R_{\text{clean}}^{\cap}$) across all 6 MOCHA generators, with per-generator clean sets as replications
- [ ] Exact reliability weight formula $w_i \in [0, 1]$ in `src/mcaudit/diagnostics.py` (collision + verbatim copy + semantic drift)
- [ ] Public Rank A/A* perturbation dataset choice for E3: DHP Benchmark vs. Dual-Perspective (or both)
- [ ] PPI proxy $f(y)$ choice for E5(a) on MOCHA, RoSE, and SEAHORSE

**Vietnamese design:**

- [ ] The operator-to-level mapping (syllable errors at 1, pronoun/kinship swaps at 3, meaning-flipping tone marks at 4)
- [ ] The Vietnamese metric configs table (incl. `src/mcaudit/vi_metrics.py` accent-aware ROUGE, mBERT & XLM-R BERTScore, COMET-QE with a 512-token article)
- [ ] Reference length 10–80 syllables
- [ ] One tone-placement convention for normalization (pick which: old "hòa" or new "hoà" style)
- [ ] Pilot pass rule: at least 90% of outputs parse; one retry at temperature 0.3
- [ ] The Vietnamese 7B model is chosen in the pilot (SeaLLM vs. Vistral)

**Judges:**

- [ ] Gemini batches never mix two items of the same reference
- [ ] Gemini judges a 500-article SEAHORSE sample; Qwen judges all of SEAHORSE
- [ ] Gemini model = 3.5 Flash-Lite on the free tier; switch to paid (a few dollars) only if quotas stall the run

**E5 validation & qualitative analysis (no author-run blind human rating):**

- [ ] PPI human budgets $n \in \{20, 50, 100, 200\}$, 200 seeded Monte Carlo replicates per budget
- [ ] At least 5 verbatim, ID-traceable qualitative examples per taxonomy category published in `results/e5/qualitative_examples.md`
- [ ] Confirm policy: zero author-run blind human ratings; external volunteers optional and strictly non-author only

**Housekeeping:**

- [ ] Global seed 20261202; bootstrap B = 1,000
- [ ] Stratified r_syn scores constant-score references as 0 (share reported per config)
- [ ] Release our `mcaudit` library, synthetic data, and qualitative error artifacts under CC-BY-4.0 / MIT
