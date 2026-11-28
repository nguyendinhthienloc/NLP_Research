# Protocol

Last updated: 2026-11-28 (audited after an external review; changes listed in the decision log of [plan.md](plan.md)). Companion to [plan.md](plan.md).

## Purpose and status

This protocol is the operational spec: anyone on the team should be able to run any experiment from it without asking. [plan.md](plan.md) says what, who and when; this file says exactly how.

- **Status:** draft. It freezes on Dec 16 (gate G2), when this file is committed as the pre-registration, before the Vietnamese full generation starts.
- **After the freeze:** any change goes into the Deviations log with a date and reason, and is reported in the paper's appendix.
- **Sources of the rules:** decisions from the Nov 28 planning session. Where that session left a gap, the rule holds a proposed default, tagged **[default]** and listed in the last section for the team to confirm or change before the freeze.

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
- **Family-level MC:** average r_syn and r_hum within each family, then take ρ over the 7 family pairs. With only 7 points, one adjacent rank swap changes it by 0.036, so family-level MC is **descriptive only** and never carries a hypothesis test.
- **Collision:** a reference has a collision if 2 or more of its 6 texts are byte-identical (primary). The secondary definition compares texts after Unicode NFC, lowercasing and whitespace collapse.
- **Clean reference:** a reference with no collision under the primary definition.
- **Fidelity:** the share of items whose rater-perceived level equals the requested level. Within-one fidelity (|perceived − requested| ≤ 1) is secondary.

## Hypotheses

Three hypotheses are confirmatory and carry the paper's claims; the rest are exploratory and reported as such. Each confirmatory rule is fixed before the data it tests exists, except H2, which is fixed before the Dec 2 talk.

| ID | Hypothesis | Type | Decision rule |
| --- | --- | --- | --- |
| H1 | LLM damage labels are often unfaithful: fidelity is below 80% for the noisiest English set (Qwen 3 zero-shot, 40 audited references) | Confirmatory | One-sided upper confidence bound of fidelity < 0.80, at the Holm-adjusted level **[default threshold]** |
| H2 | MC is insensitive to natural label noise: removing colliding references barely changes MOCHA MC (28-config MC) | Confirmatory | Three outcomes per set, see below. H2 holds if every set is *equivalent* **[default margin ±0.10]** |
| H3 | MC is sensitive to injected noise: duplicate-style corruption moves MC away from its clean value (revised Nov 28 after E1, before any E2 data) | Confirmatory | At p = 0.3, the 95% band of ΔMC (noisy − clean) across replicates excludes 0 and the median \|ΔMC\| exceeds 0.10. Direction is reported, not assumed |
| H4 | The baseline's MOCHA ranking of generators is not statistically supported | Exploratory | Count of generator pairs whose MC 95% CIs overlap |
| H5 | Pooled and stratified r_syn rank metrics differently | Exploratory | ρ(pooled, stratified) across the 28 configs, with CI |
| H6 | The pattern transfers to Vietnamese summarization | Exploratory | Sign and size of ΔMC with and without the fidelity filter, vs. English |
| H7 | Judges favour texts from their own model family (circularity) | Exploratory | r_syn of each judge on same-family vs. other-family generators |
| H8 | Surface metrics miss Vietnamese tone-mark damage | Exploratory | r_syn of each family restricted to items made with the tone-mark operator |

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
| MOCHA synthetic (baseline `mocha.zip`) | E1–E3, E5 | Validation split, all 6 sets, 1,436 references × 6 levels | Test split reported for duplicate rates only (it has no human scores) |
| MOCHA human (original release, `dev.json`) | r_hum | All 4,009 scored validation candidates | Our r_hum must match the released `mocha_validation_hf_corrs.json` within 0.01 per config |
| CUS-QA synthetic + human (baseline `cus_qa.zip`) | E3 | Czech only | sk, uk and the English translations go to the appendix only if time allows. Human-score availability to verify in week 1 |
| RoSE synthetic + human (baseline `rose.zip`, RoSE release) | E3 control | All references | Same r_hum check as MOCHA |
| SEAHORSE Vietnamese | r_hum for E4 | Rows with `gem_id` starting `xlsum_vietnamese`, joined to GEM XL-Sum references (100% join) | Drop `model=reference` rows. Drop rows missing Q4 or Q5. Deduplicate identical (article, system) pairs. Report all counts |
| XL-Sum Vietnamese references | E4 synthetic side | 500 references sampled uniformly from articles that have 2+ rated non-reference systems in SEAHORSE | Exclude references under 10 or over 80 syllables **[default]** |

**Human score for SEAHORSE:** h = (Q4 + Q5) / 2 with Yes = 1 and No = 0, so h ∈ {0, 0.5, 1}. Q4 (attribution) and Q5 (main ideas) are also reported separately.

**Nested subsamples:**

- The Gemini-judge subsample is the first 200 of a seeded permutation of the 500 Vietnamese references.
- The E4 pilot is the first 50 of a different seeded permutation. Pilot outputs are discarded after the pilot.
- Gemini judges the SEAHORSE side too, on a seeded sample of 500 articles **[default]**. The Qwen judge scores all SEAHORSE summaries.

**E5 audit samples:**

- English: 40 references drawn at random from Qwen 3 zero-shot (the H1 test set) and 10 from Llama 3.3 few-shot as a contrast (MOCHA validation), regardless of collision status, so the audit estimates the natural fidelity rate. With 25 Qwen references, simulated power for H1 was only 32–72% when true fidelity is 70%; 40 references raise it to 52–92% (the range reflects how much fidelity varies between references).
- Vietnamese: 50 references from the E4 zero-shot sets, split 17 / 17 / 16 across the three generators **[default]**.

## Metrics, judges and text processing

English and Czech use the baseline's 28 configurations unchanged. Vietnamese adapts the same 7 families and adds PhoBERT and two LLM judges.

**English and Czech (E1–E3):**

- Use `METRICS_KWARGS` from the baseline's `src/metrics/hf_metrics.py`, with its pinned `evaluate` module hashes.
- BERTScore uses the library default backbone per language. Confirm in week 1 which model and layer that resolves to (expected: roberta-large for en, multilingual BERT for cs).
- COMET receives exactly the inputs the baseline code passes. Reimplement that logic faithfully; don't reinvent it.

**Vietnamese (E4) [default configs]:**

| Family | Configurations | Vietnamese adaptation |
| --- | --- | --- |
| BLEU | orders 1–4 | Syllable tokens: NFC, lowercase, split on whitespace and punctuation |
| chrF | char 4/6 × word 0/2 | None needed (character based) |
| ROUGE | 1, 2, 4, L | Custom syllable tokenizer; the default one deletes diacritics |
| METEOR | α × γ as baseline | Exact-match module only (no Vietnamese stemmer or synonyms) |
| BERTScore | mBERT default; XLM-R large; PhoBERT-base; PhoBERT-large | PhoBERT input is word-segmented first (VnCoreNLP) |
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

## E2: Controlled noise-injection curve

Owner B, weeks 1–2, CPU only. It answers H3 and explains E1 (which noise moves MC, and how). It reuses E1's cached scores, so no metric is rerun.

1. **Base data:** the clean references of each MOCHA set. The primary analysis uses Llama 3.3 few-shot, the cleanest set (82% clean) **[default]**; the other 5 sets are reported as replications.
2. **Noise rates:** p ∈ {0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6}, the share of references corrupted.
3. **Corruption types** (applied to the chosen references only):
    - **Duplicate-style (primary):** pick one adjacent level pair (ℓ, ℓ+1), with each pair's probability proportional to how often it collides naturally in that set. Then give the level-ℓ+1 item the level-ℓ text and its scores. This mimics the natural noise and is metric-agnostic.
    - **Label swap (contrast):** swap the labels of two randomly chosen items of the reference. Same texts, wrong order, so its effect can differ by metric.
    - **Reference copy (optional, added after E1; E1 suggests a small effect):** replace the level-0 text with the reference itself. Needs one extra scoring pass of each reference against itself (1,436 texts × 28 configs, minutes on the GPU). Mimics the 22% verbatim copies in Qwen 3 zero-shot.
4. **Replicates:** 200 per (type, p), each with its own derived seed.
5. **Per replicate:** recompute pooled r_syn for all 28 configs, then MC against the fixed r_hum. Also record the mean r_syn and ρ(noisy r_syn vector, clean r_syn vector).
6. **Report:** median and 2.5–97.5 percentile band of MC per p and type. Plot MC and mean r_syn against p on one figure (main paper figure).
7. **Outputs:** `results/e2/curve.csv` (set, type, p, replicate, MC, mean r_syn, rank agreement) and `paper/figures/e2_noise_curve.pdf`.

**Reading the result:** E2 is now the mechanism test for E1. Compare the two corruption types: if duplicate-style noise moves MC (H3) while label swaps of the same rate don't, the effect comes from *identical texts* rather than from wrong ordering. A third type, **reference copy**, is lower priority: E1's `mc_nocopy` variant already shows that dropping the 687 verbatim copies in Qwen 3 zero-shot leaves MC almost unchanged (0.853 vs 0.872), so copies are not the main driver. Report the direction of ΔMC for every set, not only the striking one.

## E3: Protocol on three benchmarks

Owner B with A for scoring, weeks 1–2. It answers H4 and H5 and shows how far the audit reaches beyond MOCHA.

1. **Benchmarks:** MOCHA (from E1), CUS-QA Czech, RoSE. For CUS-QA and RoSE, repeat E1 steps 1–5: load, collisions, r_hum check, scoring, sanity gate against the paper's own tables.
2. **Per synthetic set, compute:**
    - pooled MC with its 95% bootstrap CI;
    - family-level MC (7 points) with its CI;
    - stratified r_syn for every config, then MC computed from stratified r_syn;
    - all three again on clean references only.
3. **H4:** for each benchmark, list every pair of synthetic sets and whether their MC CIs overlap. Count how many of the baseline's "best generator" calls survive.
4. **H5:** ρ between pooled and stratified r_syn across the 28 configs, with CI. Name the configs whose rank moves the most.
5. **Outputs:** `results/e3/protocol.csv` (benchmark, set, variant, MC, CI) and one summary table for the paper.

**Time box:** if CUS-QA's human scores are missing or the sanity gate fails there, drop it by Dec 16 and keep MOCHA + RoSE.

## E4: Vietnamese transfer

Owner C with A for compute. The rubric and pilot run in week 2, generation in week 3, scoring Dec 24–Jan 6. It answers H6–H8.

**Scale and operators.** Keep the 0–5 definitions, written in Vietnamese with one example each. The Vietnamese operators slot into existing levels **[default mapping]**:

| Level | Baseline meaning | Vietnamese operator added |
| --- | --- | --- |
| 1 | Surface noise | Syllable-boundary or spacing error that keeps the meaning recoverable |
| 3 | Minor entity error | Pronoun or kinship-term swap (e.g. anh ↔ em); tone-mark change on a peripheral word |
| 4 | Major swap or negation | Tone-mark change that flips a key word's meaning (ma / má / mà / mả / mã / mạ) |

The prompt asks the model to tag each output with the operator it used, so H8 can filter by tag.

**Procedure:**

1. **Prompts:** zero-shot (definitions only) and few-shot (definitions + 2 worked examples written by C, not taken from the 500 sampled references). One call per reference returns all 6 levels as JSON.
2. **Generators:**
    - `Qwen3-30B-A3B-Instruct-2507` (4-bit AWQ, vLLM offline batching, Colab Pro L4).
    - A Vietnamese 7–8B model, SeaLLM or Vistral, chosen in the pilot by parse rate and fluency. It runs on a free Colab T4 with Hugging Face `transformers` and 4-bit weights, not vLLM: the T4 lacks FlashAttention-2 and vLLM's quantized paths are unreliable there.
    - Gemini 3.5 Flash-Lite, pinned by exact model name. The 2.5 models are rerouted by Google on Dec 1, 2026, so never call a 2.5 name. Free-tier quotas are per Google Cloud project; check each member's live limits in AI Studio before the run.
    - Decoding: temperature 0 where the API allows it, max 1,024 new tokens, model revisions pinned.
3. **Pilot (50 references, week 2):** go if at least 90% of outputs parse into 6 non-empty texts **[default]**. Also measure the Vietnamese collision rate and the share of items whose text equals the reference; these decide whether the fidelity filter in step 6 removes anything. C and D read 10 references per generator and flag misunderstood levels. One prompt revision is allowed; then the prompts freeze at G2.
4. **Full run (week 3):** 500 references × 3 generators × 2 modes = 18k texts. A failed parse is retried once at temperature 0.3 **[default]**; if it fails again, the reference is dropped from that set and counted.
5. **Scoring:**
    - All Vietnamese metric configs on all 18k texts and on the SEAHORSE summaries.
    - Qwen judge on all of them.
    - Gemini judge on the 200-reference subsample (7.2k texts, about 720 calls) and on the 500-article SEAHORSE sample (about 200 calls), spread over several days.
6. **MC:**
    - All configs except Gemini, on all 500 references.
    - Every config including Gemini, on the 200-reference subsample.
    - Both with and without the fidelity filter. The filter removes a reference if (a) two of its levels collide, as in E1, or (b) any level 1–5 text is identical to the reference after normalization (damage was requested but none was made) **[default]**. Summaries are longer than MOCHA answers, so collisions alone may remove almost nothing; if the pilot shows that (a) and (b) together remove under 5% of references, report H6 as "filter has nothing to act on" rather than as evidence of transfer, and lean on E5's Vietnamese audit.
7. **H7:** a 3 × 2 table of r_syn by generator × judge; compare same-family cells (Qwen–Qwen, Gemini–Gemini) with the rest.
8. **H8:** r_syn per family restricted to items tagged with the tone-mark operator.
9. **Outputs:** `data/processed/vi_synthetic/<generator>_<mode>.jsonl`, `results/e4/scores/`, `results/e4/mc.csv`, `results/e4/circularity.csv`.

## E5: Blind human fidelity audit

Owner D. Guidelines in week 2, English labeling Dec 17–30, Vietnamese Dec 31–Jan 6. It answers H1 and the "just deduplicate it" objection.

1. **Rubric:** the 0–5 level definitions in English and Vietnamese, with 2 examples per level taken from outside the audit sample.
2. **Items:** 50 English references × 6 = 300 items and 50 Vietnamese × 6 = 300 items. Each item is shown alone with its reference. Items are shuffled across the whole pool, so two items of the same reference are never adjacent **[default]**.
3. **Blinding:** item IDs are opaque hashes. The requested level, the generator and the collision status are hidden from raters.
4. **Raters:** D and Triet (B) label all 600 items. C does not rate, because C wrote the Vietnamese prompts and operators. A does not rate, because A runs every GPU job during the labeling weeks **[default]**. Expect about 14 hours per rater (660 items including calibration, at ~75 seconds each).
5. **Calibration:** both raters first label 10 extra references (60 items) together, discuss the disagreements, and then freeze the rubric. Calibration labels are discarded.
6. **Labeling tool:** a shared sheet or Label Studio with item ID, reference, candidate, perceived level (0–5), an "unsure" flag and a note.
7. **Analysis:**
    - Krippendorff's α (ordinal) between the two raters.
    - Fidelity (exact and within-one) per set, with a bootstrap CI over references.
    - A requested × perceived confusion matrix per language.
    - Fidelity on **clean references only**, which shows errors that deduplication cannot fix.
8. **H1 decision:** use the item-level majority of both raters, with ties broken toward the requested level, which is conservative.
9. **Disclosure:** the raters are authors and unpaid. State this in the Responsible NLP checklist and the paper.
10. **Outputs:** `data/annotation/e5_items.csv` (blinded), `data/annotation/e5_labels_<rater>.csv`, `results/e5/fidelity.csv`.

## Statistical analysis plan

We report confidence intervals for every number, and claims rest on the three confirmatory tests only. One paired bootstrap serves every MC comparison.

- **Correlation:** Spearman with average ranks (`scipy.stats.spearmanr`). Values are reported to 3 decimals with n.
- **Bootstrap:** B = 1,000 replicates **[default]** with percentile CIs. In each replicate:
    - resample synthetic references with replacement (all 6 items move together);
    - independently resample the human-side units (MOCHA: unique question–context groups; SEAHORSE: articles; RoSE and CUS-QA: their source documents);
    - use the same resample for all configs and for the all / filtered variants, so MC and ΔMC CIs account for the dependence between configs.
- **H1:** one-sided test. The upper confidence bound is the (1 − α_Holm) percentile of the cluster bootstrap over references, i.e. the 95th percentile when unadjusted (not the 97.5th of a two-sided interval). H1 passes if that bound is below 0.80.
- **H2:** equivalence (two one-sided tests) with margin ±0.10 on the 28-config MC, i.e. the 90% CI of ΔMC lies inside the margin. Each set gets one of three outcomes (equivalent, different, inconclusive; see Hypotheses). H2 as a whole needs all 6 sets equivalent (intersection–union), so no further correction applies.
- **H3:** for p ≤ 0.3, the replicate-median MC stays within ±0.10 of the p = 0 value. The slope of mean r_syn on p, by bootstrap, has a 95% CI below 0.
- **Multiplicity:** Holm correction across H1–H3. Exploratory analyses (H4–H8) get CIs only, no significance claims, and are labeled exploratory in the paper.
- **Missing data:** reported per experiment, never imputed. A reference with any missing item is dropped from that set's r_syn.
- **Agreement:** if Krippendorff's α < 0.4 **[default]**, report it, add an adjudication pass by a third member on the disagreements, and report both.

## Gates

Each gate is a go/no-go check on the date shown. A failed gate triggers the listed response, not silent slippage.

| Gate | Date | Pass criteria | If it fails |
| --- | --- | --- | --- |
| G0 Team ready | 2026-11-30 | All 4 read the paper and Triet's review; walkthrough done; re-quiz passed | Presenters cover the gaps; reschedule the re-quiz before Dec 2 |
| G1 Reproduction | 2026-12-01 | E1 collision rates exact; r_hum within 0.01; unfiltered r_syn within 0.05 of Table 6 for the configs finished (CPU metrics + BERTScore is enough for Dec 2) | Show only collision rates and CPU-metric r_syn on Dec 2; finish COMET and BLEURT in week 1 |
| G2 Freeze | 2026-12-16 | VI pilot passed; prompts, rubric and judge prompt final; this file committed as pre-registration; CUS-QA go/no-go | Shrink E4 to two generators, or drop CUS-QA |
| G3 Data complete | 2027-01-06 | All E4 texts scored by metrics and judges; E5 labels in; α computed | Cut the Gemini subsample to 100 references; drop few-shot for the Vietnamese 7B. GPU jobs run as supervised batched sessions (Colab Pro stops when the browser closes); every job checkpoints to Drive so a disconnect loses minutes, not hours |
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
| `configs/` | One YAML per experiment run: data, configs, seeds | Yes |
| `scripts/` | Data loading, scoring, analysis, figure and table generation | Yes |
| `data/raw/` | Downloads (baseline zips, MOCHA, SEAHORSE, XL-Sum) | No |
| `data/processed/` | Our generated synthetic sets and blinded annotation files | Yes, if small; otherwise release separately |
| `results/` | Per-experiment outputs listed above | Yes (CSV/parquet) |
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

- [ ] H2 and H3 equivalence margin of ±0.10 on MC
- [ ] H1 fidelity threshold of 0.80
- [ ] E2 primary set = Llama 3.3 few-shot (cleanest)
- [ ] H2's three-outcome rule (equivalent / different / inconclusive) and its headline mapping
- [ ] Fidelity filter in E4 = collisions + "level text equals the reference", no NLI or entity verifier; under 5% removed → H6 reported as not testable

**Vietnamese design:**

- [ ] The operator-to-level mapping (syllable errors at 1, pronoun swaps at 3, meaning-flipping tone marks at 4)
- [ ] The Vietnamese metric configs table (incl. PhoBERT-base and -large, COMET-QE with a 512-token article)
- [ ] Reference length 10–80 syllables
- [ ] One tone-placement convention for normalization (pick which: old "hòa" or new "hoà" style)
- [ ] Pilot pass rule: at least 90% of outputs parse; one retry at temperature 0.3
- [ ] The Vietnamese 7B model is chosen in the pilot (SeaLLM vs. Vistral)

**Judges:**

- [ ] Gemini batches never mix two items of the same reference
- [ ] Gemini judges a 500-article SEAHORSE sample; Qwen judges all of SEAHORSE
- [ ] Gemini model = 3.5 Flash-Lite on the free tier; switch to paid (a few dollars) only if quotas stall the run

**Annotation:**

- [ ] Raters = D and Triet; A and C do not rate
- [ ] English audit split 40 Qwen zero-shot + 10 Llama 3.3 few-shot
- [ ] Vietnamese audit split 17 / 17 / 16 across generators, zero-shot only
- [ ] Adjudication pass if Krippendorff's α < 0.4

**Housekeeping:**

- [ ] Global seed 20261202; bootstrap B = 1,000
- [ ] Stratified r_syn scores constant-score references as 0 (share reported per config)
- [ ] Release our data and labels under CC-BY-4.0
