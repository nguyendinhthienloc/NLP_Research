# Noise-Aware & Debiased Meta-Evaluation: Team Plan

Last updated: 2026-12-12. Exact definitions, procedures and the statistics plan are in [protocol.md](protocol.md).

## Summary

We will write an 8-page Rank A/A* **method paper (80% Statistical Method + 20% Practical Tools)** on **Noise-Aware & Debiased Meta-Evaluation** for automatic NLG evaluation metrics. In Sections 1–2 (Motivation & Preliminary Audit), E1 (Nov 28) establishes the core failure mode: **label noise can drive meta-correlation (MC), the standard check for synthetic metric-validation data, so a high MC alone cannot certify a synthetic test set**—the baseline's best MOCHA result (MC 0.872) falls to 0.541 once its noisy references are removed, and it stops being the best generator (see [E1 results](#e1-results-nov-28)). Rather than stopping at an empirical critique, we construct a two-tier statistical framework and practical toolkit that diagnose synthetic noise, stabilize zero-label meta-evaluation, and debias metric rankings with few-shot human judgments. The paper is complete by Jan 31, 2027 (course end) and goes to the next announced ARR cycle, targeting main track (ARR / ACL / EMNLP).

**Positioning: Rank A/A* method paper (80% Statistical Method + 20% Practical Tools), grounded in our E1 empirical audit.** We train no LLM and chase no leaderboard; instead, we contribute general statistical estimators and diagnostic tools for metric meta-evaluation:
- **Component A (Diagnostics & VI Patch):** Unified collision/drift detector (`src/mcaudit/diagnostics.py`) producing continuous reliability weights $w_i \in [0, 1]$ + accent-aware Vietnamese ROUGE tokenizer (`src/mcaudit/vi_metrics.py`).
- **Component B (Tier 1 — Zero Extra Human Labels):** Reliability-Weighted MC (`RW-MC`) & 7-Family MC (`Family-MC`) with paired cluster bootstrap CIs (`src/mcaudit/estimators.py`), benchmarked against DHP statistical discernment and Dual-Perspective local adjacent-pair accuracy.
- **Component C (Tier 2 — Few-Shot Human Debiasing):** Prediction-Powered Inference (PPI) / control-variate estimator (`src/mcaudit/ppi_meta.py`) on real human-rated system outputs (no distribution mismatch: proxy $f(x)$ and sampled human budget $n \in \{20, 50, 100, 200\}$ on the same system outputs).

We validate the framework across a **unified length- and language-aware error taxonomy**—short-text QA (MOCHA, CUS-QA), long-text summarization (RoSE, Vietnamese SEAHORSE XL-Sum), and at least one public Rank A/A* perturbation dataset (DHP Benchmark or Dual-Perspective)—eliminating any "workshop-only" scope trap.

**Baseline:** [LLM as a Meta-Judge](https://aclanthology.org/2026.acl-srw.125/) (Eigler, Libovický, Hurych; ACL 2026 SRW) · [code and data](https://github.com/eiglerl/meta-judge). Triet's full review ([baseline review](../notes/baseline-review.md)) is the source for related work, expanded with DHP, Dual-Perspective, and PPI meta-evaluation literature.

## Verified facts

Triet's duplicate rates reproduce exactly (independent script, Nov 28). **But the paper's MOCHA MC was computed on the validation split, not test**, so the pitch uses the validation numbers below.

| Generator (MOCHA validation) | Items with identical text at 2+ levels | Paper MOCHA MC |
| --- | --- | --- |
| Qwen 3 30B, zero-shot | 58.8% | 0.872 (best) |
| Qwen 3 30B, few-shot | 59.7% | 0.726 |
| Llama 4 Scout, zero-shot | 42.1% | 0.211 |
| Llama 4 Scout, few-shot | 41.2% | 0.302 |
| Llama 3.3 70B, zero-shot | 20.1% | 0.486 |
| Llama 3.3 70B, few-shot | 17.8% | 0.678 |

- **Collision rate does not track MC across generators.** Llama 3.3 is cleanest but Scout has the lowest MC, so a generator's noise level does not predict its MC. *Within* a generator, removing the noise can change MC a lot (E1 below).
- **Filtering moves r_syn unevenly.** Dropping colliding references shifts r_syn by up to ~0.06, in different directions per metric (Qwen zero-shot chrF 0.402 → 0.343; Qwen few-shot BLEU-1 0.219 → 0.282). MC can therefore move.
- **r_syn is pooled:** one Spearman over all items, mixing reference difficulty with damage sensitivity. This is our third gap.
- **Most common collision:** level 1 = level 2 (~30% of items). Level 0 equals the reference itself in 15.7% of Qwen zero-shot items (test).
- **RoSE summaries:** 0–1.4% collisions, so the problem concentrates in short QA outputs.

**Released data:**

- The repo has 1 commit, no license and no releases. Data is zipped in `data/damaged_datasets/`.
- Per-item metric scores are **not** released, so we recompute r_syn ourselves. r_hum **is** released (`mocha_validation_hf_corrs.json`, 28 configs).
- `source_index` = position in the deduplicated (reference, question, context) list of MOCHA `dev.json`; it aligns 1,436/1,436. Our chrF and BLEU-1 reproduce the paper's Table 6 within 0.003.
- The 28 configs are 7 families × 4 (`METRICS_KWARGS` in `src/metrics/hf_metrics.py`): BLEU orders 1–4; chrF char 4/6 × word 0/2; ROUGE-1/2/4/L; METEOR α 0.2/0.9 × γ 0/0.5; BLEURT tiny-128, base-512, large-512, BLEURT-20-D12; BERTScore default backbone, all layers or layer 5; COMET wmt22-da, cometinho, wmt20-da, wmt20-qe.
- **SEAHORSE Vietnamese:** 13,599 rows. The XL-Sum subset (2,497 articles) joins to GEM references at 100%. About 2,000 articles have 2+ rated systems.

## E1 results (Nov 28)

All 28 configurations on MOCHA validation, bootstrap B = 1000. Full tables: [results/e1/summary.md](../results/e1/summary.md); findings: [results/e1/README.md](../results/e1/README.md).

**Reproduction is exact.** Our r_hum matches the authors' released values within 0.0002 and our r_syn matches the paper's Table 6 within 0.0005 for every configuration, so our unfiltered MC equals the paper's. This includes BLEURT run through its PyTorch port.

| Generator | MC, all items [95% CI] | MC, collided references removed [95% CI] | ΔMC [90% CI] | H2 outcome |
| --- | --- | --- | --- | --- |
| Qwen 3 30B, zero-shot | 0.872 [0.735, 0.913] | 0.541 [0.433, 0.634] | −0.331 [−0.398, −0.233] | different |
| Qwen 3 30B, few-shot | 0.731 [0.635, 0.817] | 0.807 [0.683, 0.879] | +0.076 [−0.044, +0.160] | inconclusive |
| Llama 3.3 70B, few-shot | 0.678 [0.540, 0.800] | 0.730 [0.594, 0.833] | +0.051 [+0.004, +0.091] | equivalent |
| Llama 3.3 70B, zero-shot | 0.486 [0.389, 0.584] | 0.499 [0.345, 0.586] | +0.013 [−0.067, +0.031] | equivalent |
| Llama 4 Scout, zero-shot | 0.211 [0.061, 0.317] | 0.270 [0.078, 0.421] | +0.060 [−0.055, +0.149] | inconclusive |
| Llama 4 Scout, few-shot | 0.302 [0.192, 0.475] | 0.257 [0.155, 0.463] | −0.044 [−0.137, +0.068] | inconclusive |

What it shows:

- **The paper's best result rests partly on noisy items.** Qwen 3 zero-shot falls from 0.872 to 0.541. Keeping every reference and dropping only the duplicated texts gives 0.632, so this is not only a change in which references remain.
- **The generator ranking changes.** After filtering, Qwen 3 few-shot (0.807) and Llama 3.3 few-shot (0.730) both beat Qwen 3 zero-shot.
- **Not a copy artefact.** Dropping the 687 level texts that copy the reference verbatim leaves Qwen 3 zero-shot at 0.853; the adjacent-level duplicates drive the drop.
- **MC is imprecise.** 95% CIs on MC are 0.18–0.28 wide, and the paper reports none.
- **H2 is not supported** (1 different, 2 equivalent, 3 inconclusive), so the headline follows the pre-registered alternative. E2 now has to explain *why* the noisiest set moves and the others don't.
- **Side finding:** the paper's Table 6 swaps the BERTScore "Limited (L5)" / "Not Limited" labels; our runs confirm the released data is labelled correctly.

## Research questions and contributions

The headline: **synthetic metric validation fails in predictable length- and language-specific ways that can inflate naive meta-correlation (MC); we introduce a two-tier noise-aware and PPI-debiased meta-evaluation framework that stabilizes zero-label estimation and achieves unbiased, low-variance metric rankings with few-shot human budgets.** E1 (Nov 28) serves as Section 1–2 Motivation & Preliminary Audit.

**Research questions:**

1. **Error Taxonomy & Diagnostics:** How do synthetic-validation failure modes vary across text length and language—label collisions and verbatim copies in short-text QA (MOCHA) vs. semantic drift, tone/diacritic flips, kinship swaps, and diacritic-stripping tokenizer bugs in long-text summarization (RoSE, SEAHORSE VI)?
2. **Causality & Noise Sensitivity:** Controlling for selection bias via the **common clean intersection** across all 6 MOCHA generators, how does controlled 0–60% noise injection (adjacent collapse, random swap, verbatim copy) move naive MC, `RW-MC`, DHP statistical discernment, and Dual-Perspective local adjacent-pair accuracy?
3. **Noise-Aware & Debiased Estimation (Method):** How effectively do **Tier 1** (`RW-MC` + `Family-MC` with paired cluster bootstrap CIs, zero extra human labels) and **Tier 2** (PPI / control-variate debiasing on real human-rated system outputs with $n \in \{20, 50, 100, 200\}$) recover true human metric rankings with valid uncertainty quantification?
4. **Generalization & Vietnamese Transfer:** Do our diagnostics, estimators, and accent-aware Vietnamese ROUGE patch generalize to public Rank A/A* perturbation datasets (DHP Benchmark or Dual-Perspective) and low-resource Vietnamese summarization (SEAHORSE XL-Sum)?

**Official Contributions:**

1. **Motivation, Causal Audit & Unified Length-/Language-Aware Error Taxonomy:** E1 preliminary audit (MC 0.872 → 0.541) + common clean intersection across all 6 MOCHA generators + 0–60% controlled noise injection (adjacent collapse, random swap, verbatim copy), unifying short-text QA collision failures with long-text summarization drift, Vietnamese tone/diacritic/kinship errors, and tokenizer bugs.
2. **Component A — Diagnostics & VI Patch (`src/mcaudit/diagnostics.py`, `src/mcaudit/vi_metrics.py`):** A unified collision/drift detector outputting continuous reliability weights $w_i \in [0, 1]$, paired with an accent-aware Vietnamese ROUGE tokenizer that fixes `rouge_score`'s diacritic-deletion bug.
3. **Component B — Tier 1 Noise-Aware Estimators (Zero Extra Human Labels, `src/mcaudit/estimators.py`):** Reliability-Weighted MC (`RW-MC`) and 7-Family MC (`Family-MC`) with paired cluster bootstrap CIs, benchmarked against DHP statistical discernment and Dual-Perspective local adjacent-pair accuracy across MOCHA, CUS-QA, RoSE, and at least one public Rank A/A* perturbation dataset (DHP Benchmark or Dual-Perspective).
4. **Component C — Tier 2 Few-Shot Human Debiasing (`src/mcaudit/ppi_meta.py`):** Prediction-Powered Inference (PPI) / control-variate meta-evaluation on real human-rated system outputs (same distribution for proxy $f(x)$ and sampled human budget $n \in \{20, 50, 100, 200\}$), validated via few-shot human curves on MOCHA, RoSE, and SEAHORSE.
5. **Open-Source Toolkit & Transparent Qualitative Artifacts:** Reproducible `mcaudit` library, Vietnamese synthetic benchmarks, generator × judge circularity ablation, and verbatim published qualitative error examples under a clear license.

## Experiments

Five experiments, in dependency order. English/Czech/Rank-A perturbation experiments reuse released data; only Vietnamese needs new generation. Full procedures: [protocol.md](protocol.md).

1. **E1 — Motivation & Preliminary Audit (completed Nov 28; Sections 1–2).** All 28 configs on MOCHA validation, 6 synthetic sets. Exact reproduction verified (`r_hum` within 0.0002, `r_syn` within 0.0005 of Table 6). Reports MC with and without colliding items and paired bootstrap CIs.
    - **Filter rule:** primary = drop the whole 6-level group of any reference with a collision, which keeps levels balanced. Sensitivity = drop only the duplicated rows (`mc_rowdrop`) and drop verbatim copies (`mc_nocopy`).
    - **Sanity gate (G1):** passed Nov 28.
2. **E2 — Common Clean Intersection & Controlled Noise Injection (Causality + Tier 1 Stress Test).**
    - **Common Clean Intersection:** restrict to references that are clean across *all 6* MOCHA generators simultaneously to eliminate generator-specific selection bias (per-generator clean sets reported alongside as replications).
    - **0–60% Controlled Noise Injection:** inject three corruption types—**adjacent collapse** (duplicate-style), **random swap**, and **verbatim copy**—and evaluate naive MC, `RW-MC`, `Family-MC`, DHP statistical discernment, and Dual-Perspective local adjacent-pair accuracy.
    - CPU only; reuses E1's cached scores (plus one fast reference-vs-reference pass for verbatim copy).
3. **E3 — Tier 1 Estimators & Multi-Benchmark Audit (incl. Rank A/A* Perturbation Dataset).** Run `src/mcaudit/diagnostics.py` (continuous reliability weights $w_i \in [0, 1]$) and `src/mcaudit/estimators.py` (`RW-MC`, `Family-MC`, stratified vs. pooled $r_{\text{syn}}$, paired cluster bootstrap CIs, DHP statistical discernment, and Dual-Perspective local adjacent-pair accuracy) across MOCHA, CUS-QA (Czech), RoSE (long-text summarization), **and at least one public Rank A/A* perturbation dataset (DHP Benchmark or Dual-Perspective)**. WMT goes to the appendix only if time allows.
4. **E4 — Vietnamese Transfer & Accent-Aware Patch.** 500 XL-Sum references × 6 levels × 3 generators × 2 prompting modes = 18k texts. `r_hum` from SEAHORSE. Generator and judge are crossed for the circularity ablation.
    - Port the 0–5 scale and add Vietnamese operators: a meaning-changing tone/diacritic flip (ma / má / mà / mả / mã / mạ), a pronoun or kinship-term swap, and a broken multi-syllable word.
    - Benchmark our accent-aware Vietnamese ROUGE tokenizer (`src/mcaudit/vi_metrics.py`) against default `rouge_score`.
    - Pilot on 50 references before the full run.
    - Report naive MC, `RW-MC` (using continuous $w_i \in [0, 1]$), `Family-MC`, DHP statistical discernment, and Dual-Perspective local accuracy.
5. **E5 — Tier 2 PPI Few-Shot Human Validation & Transparent Qualitative Error Analysis.** *(Replaces author-run blind human rating—project authors never act as blind raters, eliminating confirmation bias.)*
    - **(a) PPI Few-Shot Human Validation Curves (`src/mcaudit/ppi_meta.py`):** Run the PPI / control-variate estimator on real human-rated system outputs in MOCHA, RoSE, and SEAHORSE with sampled human budgets $n \in \{20, 50, 100, 200\}$ (proxy $f(x)$ and human scores $h(x)$ on the exact same system outputs—zero distribution mismatch). Report RMSE/MAE, 95% CI coverage/width, and meta-ranking accuracy vs. human-only and proxy-only baselines.
    - **(b) Transparent Qualitative Error Analysis:** Publish verbatim, ID-traceable examples illustrating every category of the unified length- and language-aware error taxonomy (short-text collisions, verbatim copies, long-text semantic drift, Vietnamese tone/diacritic flips, kinship swaps, and tokenizer failures) in the repo.
    - **(c) Optional Independent Non-Author Volunteers:** Strictly external volunteers only if recruited; never authors, and never required for confirmatory claims.

**Analytical foundation (Triet, weeks 1–2):** Derive the variance-reduction and bias-correction properties of `RW-MC` (how uneven shifts from collisions/copies reorder closely spaced configs in $r_{\text{syn}}$ and how continuous weights $w_i$ bound the perturbation) and PPI / control-variate estimation ($\mathrm{Var}(\hat{\theta}_{\text{PPI}}) = (1 - \rho_{f,h}^2)\mathrm{Var}(\hat{\theta}_{\text{hum}, n}) + O(N^{-1})$), verified empirically by E2 and E5.

**Pre-registration:** [protocol.md](protocol.md) is committed as the pre-registration at the Dec 16 freeze, before E4's full generation.

## Data, models and compute

Everything fits on 1 Colab Pro account, several free Colab accounts and free-tier Gemini keys, if the work is split as below.

| Component | Choice | Runs on |
| --- | --- | --- |
| English/Czech data | Baseline's released synthetic sets for MOCHA (validation), CUS-QA and RoSE; MOCHA human scores from the original release | CPU |
| Vietnamese human data | SEAHORSE XL-Sum subset (2,497 articles), excluding `model=reference` rows. h = mean of Q4 (attribution) and Q5 (main ideas); each question also reported separately | CPU |
| VI generator 1 | `Qwen3-30B-A3B-Instruct-2507` (non-thinking), 4-bit AWQ, vLLM offline batching | Colab Pro L4 |
| VI generator 2 | A Vietnamese-tuned 7–8B model (SeaLLM or Vistral), `transformers` 4-bit (not vLLM on a T4) | Free Colab T4 |
| VI generator 3 | Gemini 3.5 Flash-Lite, pinned by name, all 6 levels in one call per reference: ~1,000 calls | Gemini free tier |
| Metrics | Baseline's 7 families adapted for Vietnamese (incl. mBERT & XLM-R BERTScore; PhoBERT dropped due to 256-token cap, manual word segmentation, and HF gated repo). No MetricX or xCOMET: they are MT metrics | Colab T4 / CPU |
| LLM judges | Qwen3-30B-A3B-Instruct-2507 on all texts; Gemini 3.5 Flash-Lite on a 200-reference subsample (~720 calls) plus a 500-article SEAHORSE sample (~200 calls) | L4 / Gemini |

- **Budget:** $0 by default. The free path covers everything; pay only if a free quota stalls a run.
- **Colab Pro:** ~100 compute units/month. An L4 burns about 1.7 units/hour (≈58 L4-hours a month; check the rate shown in your own Colab). Colab Pro **stops running when the browser closes**: there are no unattended overnight jobs. Run supervised batched sessions with Drive checkpoints. Colab Pro+ (~$50, background execution) is optional, not planned.
- **Gemini:** Google reroutes the 2.5 models on Dec 1, 2026, so pin a 3.x name and never call a 2.5 name. Free-tier quotas are per Google Cloud project and reportedly ~20 requests/day for 3.x Flash but ~500 for 3.5 Flash-Lite, hence Flash-Lite. Check live limits in AI Studio; each member's own project has its own quota. Paid fallback: a few dollars.
- **Qwen speed trap:** the original hybrid Qwen3 checkpoint thinks by default and runs many times slower. Use the Instruct-2507 release and batch in vLLM; then judging ~24k items takes hours, not days.
- **Chat assistant subscriptions** (Claude, Codex) are for coding help only, never the data pipeline (they are not APIs).
- **Pin everything:** HF revision hashes, the vLLM version, greedy decoding, the sacrebleu signatures, the `evaluate` hashes from the baseline. Use three locked environments (`eval-torch`, `eval-bleurt`, `infer-vllm`), because COMET, BLEURT and vLLM need conflicting libraries.

**Writing tooling:** one git repo holds `paper/` (ACL template) and `slides/` (Beamer, Metropolis theme), both built locally with `latexmk` (LuaLaTeX, for Vietnamese text). Supporting documents are Markdown in `docs/`.

## Timeline

| Dates | Work | Owner |
| --- | --- | --- |
| Nov 28 – Nov 30 | Everyone reads the baseline paper and Triet's review; walkthrough; re-quiz | All |
| Nov 28 – Dec 1 | E1 MC recompute (CPU metrics → BERTScore → COMET → BLEURT), slides | A, B |
| **Dec 2** | Proposal talk | All |
| Dec 3 – Dec 16 | Implement Component A (`diagnostics.py`, `vi_metrics.py`), Component B (`estimators.py`: `RW-MC`, `Family-MC`, DHP, Dual-Perspective), Component C (`ppi_meta.py`); run E2 (common clean intersection + 0–60% noise curve) and E3 (MOCHA, CUS-QA, RoSE + Rank A/A* perturbation dataset) | B (A scoring) |
| Dec 3 – Dec 16 | VI rubric, operators, prompts, accent-aware ROUGE patch, 50-reference pilot | C |
| Dec 10 – Dec 16 | Curate public Rank A/A* perturbation dataset (DHP Benchmark or Dual-Perspective); finalize PPI validation harness and qualitative error taxonomy | D, B |
| **Dec 16** | Freeze: protocol committed as pre-registration (Gate G2) | C, all |
| Dec 17 – Dec 23 | E4 Vietnamese generation | A, C |
| Dec 17 – Dec 30 | E5(a) PPI few-shot human validation curves on MOCHA & RoSE; E5(b) English qualitative error analysis | B, D |
| Dec 17 – Dec 30 | Draft Intro and Related Work (incl. DHP, Dual-Perspective, PPI) | D |
| Dec 24 – Jan 6 | VI metric scoring and LLM judges (supervised batched Colab sessions with Drive checkpoints) | A |
| Dec 31 – Jan 6 | E5(a) PPI validation curves on SEAHORSE VI; E5(b) Vietnamese qualitative error analysis | B, C, D |
| by Jan 6 | Draft Method (Components A–C) and English/Rank-A results | B |
| Jan 7 – Jan 13 | Analysis; results freeze (Gate G4); arXiv decision | B, C |
| Jan 14 – Jan 27 | Writing: remaining sections, revision of the early drafts | All |
| Jan 28 – Jan 31 | Buffer; **paper complete Jan 31** (Gate G5) | All |

## Roles

Each workstream has one owner who also drafts its paper section. Agents may polish the prose; D makes the final pass on claim strength.

| Workstream | Owner | Owns | Paper section |
| --- | --- | --- | --- |
| A — Pipeline and compute | Loc | E1 recompute, all metric runs, vLLM setup, Colab budget, `vi_metrics.py` integration, reproducibility pins | Setup, reproducibility appendix |
| B — Statistical methods & English/Rank-A eval | Triet | `diagnostics.py`, `estimators.py` (`RW-MC`, `Family-MC`, DHP, Dual-Perspective), `ppi_meta.py` (PPI curves), E2 common clean intersection & noise curves, E3 multi-benchmark audit; outreach to baseline authors | Method (Components A–C), English & Rank-A results |
| C — Vietnamese pipeline | Member 3 (to assign) | VI rubric and operators, prompts, `vi_metrics.py` accent-aware ROUGE patch, 50-reference pilot, E4 generation, VI qualitative error examples | Vietnamese setup and results |
| D — Qualitative analysis, Rank-A context & writing | Member 4 (to assign) | Unified error taxonomy & verbatim qualitative error catalog (E5b), optional external non-author volunteer coordination (if recruited), related work (DHP, Dual-Perspective, PPI), Responsible NLP checklist, final claim pass | Intro, related work, limitations, ethics |

- [ ] Assign members 3 and 4 to C and D before Dec 2.
- [ ] Pair each newer member with an experienced one for their first week: A with C, B with D.

## Risks and triggers

The biggest risk to a Rank A/A* outcome is that reviewers see this as a critique of one student-workshop paper or question the validity of self-run annotations. We counter both structurally: (1) pivoting to a **method paper** (Components A–C) audited on a public Rank A/A* perturbation dataset (DHP Benchmark or Dual-Perspective), and (2) **eliminating author-run blind human rating** in favor of PPI validation on gold human benchmarks + transparent verbatim qualitative error analysis.

| Risk | Signal | Response |
| --- | --- | --- |
| "Low impact: the baseline is an SRW paper" | Reviewers ask who uses this method | Method-paper framing (80% statistical method + 20% tools) + audit at least one public Rank A/A* perturbation dataset (DHP Benchmark or Dual-Perspective) and benchmark against DHP discernment and Dual-Perspective local accuracy |
| "Just deduplicate it" | Duplicates look like a trivial artifact | Show that long-text summarization fails via semantic drift/tone/kinship/tokenizer bugs (not byte collisions); continuous reliability weights $w_i \in [0, 1]$ (Component A), PPI debiasing on real human outputs (Component C), and verbatim qualitative examples (E5b) address non-duplicate errors |
| Confirmation bias from author raters | Reviewers reject author-scored "blind" labels | Eliminated by design: no author-run blind rating. E5 uses gold human benchmarks (MOCHA, RoSE, SEAHORSE) for PPI curves and publishes verbatim qualitative examples; optional external volunteers only if strictly non-author |
| Recompute doesn't match the paper | Unfiltered r_syn off Table 6 by more than ~0.05 | Stop. Debug the configs and backbones before making any claim (passed G1 Nov 28: within 0.0005) |
| The E1 effect is one generator's quirk | Only Qwen zero-shot shows a large ΔMC | E2 injects controlled noise (adjacent collapse, random swap, verbatim copy) on the common clean intersection; E3 repeats across CUS-QA, RoSE, and Rank A/A* perturbation data; report all sets |
| Reviewers read it as population shift, not noise | Filtering removes ~59% of Qwen references | Report the **common clean intersection** across all 6 generators (zero selection bias), the row-drop variant, and E2 where the population is fixed |
| Qwen3-30B doesn't fit on L4 | OOM in vLLM (4-bit uses ~19–22 GB of 24) | Cap the context length; fall back to Qwen3-14B, or use Gemini for that generator |
| Qwen runs far too slowly | Long outputs with thinking text | Use the Instruct-2507 (non-thinking) release and vLLM offline batching |
| Gemini 2.5 reroute (Dec 1, 2026) | Calls to a 2.5 name silently hit another model | Pin 3.5 Flash-Lite by name now; log the model string per call |
| Gemini free-tier limits tighten | 429 errors, daily caps | Spread calls over members' own projects; shrink the judge subsample to 100 references; pay a few dollars if needed |
| Colab disconnects mid-run | Session ends when the browser closes or idles | Supervised sessions only; checkpoint every few hundred items to Drive; resume from the last checkpoint |
| H2 comes out inconclusive | Wide CIs after filtering removes up to ~59% of references | Report as inconclusive (never as "MC moved"); E2 on the common clean intersection carries the causal claim |
| VI binary collision filter removes almost nothing | Pilot shows < 5% of references have byte collisions | Expected for long-text summarization under our unified error taxonomy; rely on continuous reliability weights $w_i \in [0, 1]$ (semantic drift + verbatim copy), PPI validation on SEAHORSE (E5a), and verbatim VI qualitative analysis (E5b) |
| SEAHORSE is too easy to rank | 2022-era mT5 systems are all clearly separated | Report it as a limitation and evaluate PPI across all three human benchmarks (MOCHA, RoSE, SEAHORSE) |
| Scooped by the baseline authors | A new arXiv paper from them | arXiv preprint by mid-January; decide at the results freeze |
| Holiday slippage | Dec 24–30 output near zero | Plan only short supervised GPU sessions that week, each resumable from Drive checkpoints |

**Technical gotchas:**

- `rouge_score`'s default tokenizer keeps only `[a-z0-9]`, so it **deletes Vietnamese diacritics**. Our Component A accent-aware tokenizer (`src/mcaudit/vi_metrics.py`) fixes this for ROUGE/BLEU; use word segmentation (VnCoreNLP) for PhoBERT.
- Exclude SEAHORSE `model=reference` rows from r_hum, because reference-based metrics score a reference perfectly against itself.
- MOCHA test human scores are absent (`test_no_labels.json`). Use validation only.
- The baseline code has no license. Reimplement for release; Triet asks the authors.

## Dec 2 pitch

The talk ([slides/slides.tex](../slides/slides.tex)) runs 10 minutes: problem → crack → evidence → plan. It ends by asking whether Findings counts for our program.

1. Why validating a metric needs human judgments, and why those are scarce outside English.
2. The baseline's trick: LLM-damaged texts at levels 0–5, r_syn, r_hum, MC.
3. The crack: 18–60% of MOCHA items have identical text at different levels.
4. The paradox: the noisiest generator gets the best MC (0.872).
5. Evidence: E1, MC with vs. without the noisy items, with CIs (exact reproduction first).
6. What it means: the best result rests on noisy items; MC is statistically fragile; r_syn is pooled.
7. Four gaps, four contributions. An empirical meta-evaluation paper, not benchmark racing.
8. Vietnamese as the low-resource test case.
9. Timeline, roles, target venue, and the question "does Findings count?"

**Checklist:**

- [ ] All 4 read the baseline paper and Triet's review (by Nov 30)
- [ ] Triet's 1-hour walkthrough, then a re-quiz on MC, r_syn and the duplicate effect (Nov 30)
- [ ] Triet emails the baseline authors about the code license (by Dec 1)
- [ ] E1: CPU configs → BERTScore → COMET → BLEURT; if GPU runs out, show the configs that are done, labeled by family (by Dec 1)
- [ ] Fill the `\tbd{}` cells on the evidence slide
- [ ] Replace the name placeholders on the title slide
- [ ] Assign members 3 and 4 to workstreams C and D
- [ ] Rehearse once with a timer (Dec 1)

## Decision log

All decisions were made on Nov 28 in a planning session. Reopen one only with a reason written here.

| Decision | Choice | Rejected alternative |
| --- | --- | --- |
| Research type | Empirical meta-evaluation; protocol as a recommendation | Method paper |
| Scope | EN/CS audit + VI summarization | Full plan incl. VI QA ratings and MT |
| Headline (revised Nov 28 after E1) | Label noise can drive MC; MC alone cannot certify a synthetic set | "MC can't see label noise" (contradicted by E1 for Qwen zero-shot) |
| Paper | Long, 8 pages; main track target, Findings realistic | Short paper |
| Deadline | Complete by Jan 31; next announced ARR cycle | ARR Jan 4, 2027 (too early) |
| Dec 2 evidence | Full 28-config MC recompute, CPU metrics first | Cheap metrics only |
| Filter rule | Drop the whole reference group; row-drop as sensitivity | Relabel with a verifier |
| Extra gaps | Pooled r_syn; noise-injection curve | — |
| Analytical argument | Optional half page, Triet, tested by E2 | — |
| Audit reach | MOCHA + CUS-QA + RoSE | All 4 incl. WMT |
| Human audit | 50 EN + 50 VI refs × 6, 2 raters, blind rubric | Ordering task; verifier only |
| VI human score | SEAHORSE Q4 + Q5 mean, XL-Sum only | All 6 questions; + WikiLingua |
| VI generators | Qwen3-30B, VI 7B, Gemini × zero/few-shot | Baseline's 3 incl. 70B |
| Judges | Qwen3-30B (all), Gemini (subsample), crossed with generators | MetricX/xCOMET |
| Writing | Owners draft, agents polish, AI use disclosed | Agents draft |
| Tooling | LaTeX + latexmk locally; Markdown docs in `docs/`; one git repo | Hosted editors, Claude Docs |
| Pre-registration | `docs/protocol.md` committed at the Dec 16 freeze | Full OSF |

**Audit changes (Nov 28, after an external review; each checked before adoption):**

| Change | Reason | Replaces |
| --- | --- | --- |
| English audit 40 Qwen + 10 Llama | H1 power 32–72% at 25 refs vs 52–92% at 40 (own simulation) | 25 + 25 |
| Stratified r_syn: constant-score references count as 0 | Dropping them inflates sparse metrics (BLEU-4, ROUGE-4) | Exclude and count |
| H2 has three outcomes; family-level MC descriptive only | A wide CI is not evidence that MC moved; 7-point MC moves 0.036 per swap | Pass/fail; fallback headline on any fail |
| VI fidelity filter adds "level equals reference"; < 5% removed → H6 not testable | Summaries rarely collide, so collisions alone may filter nothing | Collisions only |
| Qwen3-30B-A3B-Instruct-2507, vLLM offline batching | Hybrid Qwen3 thinks by default and is many times slower | Qwen3-30B-A3B |
| Gemini 3.5 Flash-Lite pinned | 2.5 rerouted Dec 1, 2026; free 3.x Flash ~20 requests/day | Unpinned Gemini |
| Vietnamese 7B via `transformers` on T4 | vLLM is unreliable on T4 | vLLM |
| Supervised GPU sessions + Drive checkpoints | Colab Pro stops when the browser closes | "Unattended holiday runs" |
| L4 ≈ 1.7 units/hour (≈58 h/month) | Corrected figure | ~5 units/hour (~20 h) |
| Three locked environments | COMET, BLEURT and vLLM conflict | One lockfile |
| Second rater = Triet; drafting starts Dec 17 | A runs GPU jobs in the labeling weeks; a 2-week writing window is too tight | Unnamed rater; writing from Jan 14 |
| Budget $0 by default | Free path covers everything; paid Gemini is a few dollars if needed | Undecided |
| E1 neural metrics on the local RTX 5060; BLEURT via its PyTorch port | Faster than Colab with no data shuttling; TensorFlow has no GPU on native Windows; gate G1 checks the port | Colab bundle (kept as fallback) |

**Strategic pivot (2026-12-12, pre-freeze):**

| Date | Decision | Choice | Rejected alternative |
| --- | --- | --- | --- |
| 2026-12-12 | Positioning & Paper Type | **Rank A/A* Method Paper (80% Statistical Method + 20% Practical Tools): Noise-Aware & Debiased Meta-Evaluation**; E1 kept as Section 1–2 Motivation & Preliminary Audit | Empirical audit paper only ("not a new method") |
| 2026-12-12 | Official Contributions | Elevate 3 constructive components: **Component A** (`src/mcaudit/diagnostics.py` continuous reliability weights $w_i \in [0, 1]$ + `src/mcaudit/vi_metrics.py` accent-aware VI ROUGE), **Component B** (`src/mcaudit/estimators.py`: Tier 1 `RW-MC` & `Family-MC` with paired cluster bootstrap CIs, benchmarked vs. DHP discernment & Dual-Perspective local accuracy), **Component C** (`src/mcaudit/ppi_meta.py`: Tier 2 PPI / control-variate estimator on real human-rated system outputs, $n \in \{20, 50, 100, 200\}$) | Protocol recommendations without formal estimators or debiased inference |
| 2026-12-12 | Causal & External Rigor | Add **Common Clean Intersection** across all 6 MOCHA generators + 0–60% controlled noise injection (adjacent collapse, random swap, verbatim copy); audit at least one public Rank A/A* perturbation dataset (DHP Benchmark or Dual-Perspective); adopt unified length- & language-aware error taxonomy | Per-generator filtering only; auditing only ACL SRW baseline datasets |
| 2026-12-12 | E5 Human Validation | **Remove all author-run blind human rating** (eliminates confirmation bias). Replace E5 with (a) PPI few-shot human validation curves on gold human benchmarks (MOCHA, RoSE, SEAHORSE), (b) transparent verbatim qualitative error analysis in the repo, and (c) optional strictly external non-author volunteers only if recruited | Authors (D, Triet, etc.) acting as "blind human raters" |
| 2026-12-14 | Pre-Submission Tightening & Target | Target **ACL 2027 ARR (Jan 4, 2027)** aiming for Main (Findings floor); retitle to *"Agreement Is Not Validity: Label Collisions and Aggregation Distort Synthetic Meta-Evaluation"*; tighten to one A1+A2 story (move Vietnamese ROUGE to Appendix I, shrink PPI++ to ~0.6 page, demote circular `RW-MC` to Appendix, promote composition-preserving row-drop + LOFO + reference-length law + Exp A/D); replace `"pre-registered"` with `"pre-specified in our protocol"` + transparent H1–H3 Appendix audit; plan Exp B (Gemini + 1 open model, baseline + anti-collision prompt on 300 MOCHA refs) & 2-annotator X10 check (Triet + Loc) this week | Keeping 4 loosely connected sections, `"When Noise Improves Evaluation"` title, and `"pre-registered"` wording |
| 2026-12-14 | Confidence intervals (Loc's comments) | **Drop CIs** (anh Cao Hoang Loc: samples are already large); which CIs go is still to be agreed. Open, same day: need for Exp B (API), more tasks beyond QA/summarization, dropping the Vietnamese dataset, motivation rewrite (`TODO.md` §0) | Keep all CIs |
| 2026-12-14 | Vietnamese in course deliverables (after team meeting) | **Report and slides keep the Vietnamese parts** (SEAHORSE VI tokenizer study, slide 4b), because they count for the course grade. The paper is decided separately (`TODO.md` §0) | Drop Vietnamese everywhere |
| 2026-12-14 | Vietnamese in the ARR paper (after team meeting) | **Removed from the paper**: §8 case study, Appendix case study, SEAHORSE VI rows in all calibration tables, Fig. 4(b) now SummEval. Pre-specified H1 row (Table A) keeps its SEAHORSE VI cells, with a note | Keep §8 as a case study |
| 2026-12-14 | Say in the report and slides that the paper drops VI | **Report (Setup) and slide 4b (+ script) now state that the team ran SEAHORSE VI itself and that the ARR paper leaves it out**; the report gives both calibration counts (paper macros `\nv...`) | Leave the difference unstated |
| 2026-12-14 | Name of the main problem (team) | **Synthetic data evaluation**: whether LLM-generated evaluation data is valid evidence for validating metrics and LLM judges. LLM-as-a-judge is context, not the main problem. Renamed in slides (subtitle, problem slide, search keywords), script, report title, paper intro, README and the Drive sheet (file and main tab). Paper title then changed (same day) to *"Agreement Is Not Validity: Label Collisions and Aggregation Mislead Synthetic Data Evaluation"*. |
| 2026-12-17 | Proposed scope change, pending team review | Evaluate blind verification and targeted repair as a possible replacement for main-text PPI++. Require human-confirmed gains over simple retries at comparable cost and check held-out metric selection. Otherwise retain the audit framing. Preserve all calibration results and H1–H3. No protocol change. | Adding a fourth contribution would dilute the label-validity question. |


**Phase 1 CPU Checkpoint & Phase 2 GPU/API Handoff (2026-12-12):**

- **Completed in Phase 1 (CPU, \$0, all committed on `method-pivot-noise-aware-meta-eval`):**
  - E2 Common Clean Intersection (`134/1,436` refs: Qwen-zs `0.872 -> 0.508`, $\Delta = -0.364$) + 0–60% Controlled Noise Injection (`adjacent_collapse` inflates median MC `0.730 -> 0.786`).
  - E3 MOCHA $\alpha$ sensitivity ablation ($\alpha \in \{0.5, 1, 2, 3, 5\}$: flat across $\alpha \ge 1$) + CUS-QA Czech (`Stratified RW-MC 0.895–0.944`) + RoSE (`Stratified RW-MC` rescues Qwen-zs `0.091 -> 0.825` and Qwen-fs `0.476 -> 0.937`).
  - Public Rank A/A* boundary audit: DHP Benchmark (`0–1%` coll, `4%` `eq_ref` on QA) & Dual-Perspective (`0%` coll; verified `Global` JSONs are synthetic balanced ratings, so original human `mteb/summeval` $N=1,600$ is used for PPI++).
  - Real SEAHORSE VI (`N=4,887`, `2,144` articles): Accent-Aware ROUGE fixes `+0.197` ASCII R1 inflation and raises `r_hum` on R1 (`+0.030`) & RL (`+0.021`), with honest R2/R4 sparsity trade-off documented; 100% zero-leakage PPI++ (`char_f1_4` weak proxy $\rho=0.313$) confirms power-tuning safety (never degrades vs `human_only`).
- **Ready for Phase 2 (GPU / Colab L4 / Gemini API):**
  1. Score **1–2 LLM-as-a-Judge proxies** (Qwen3-30B-A3B-Instruct-2507 and/or Gemini Flash-Lite) on real human outputs of **MOCHA, SummEval, RoSE, and SEAHORSE VI** and re-run Tier 2 `PPI++` budget curves with `proxy_only` + `Family-MC (N=7)`.
  2. Run **Vietnamese synthetic generation** (500 XL-Sum refs $\times$ 6 levels $\times$ 3 generators) + **mBERT / XLM-R BERTScore** + **generator $\times$ judge circularity matrix**.
  3. Freeze `docs/protocol.md` (Dec 16 gate G2) and populate final tables/figures into `paper/sections/*.tex`.


**Phase 2 Colab T4 Completion, Dual Review Fixes & Submission-Ready Build (2026-12-13):**

- **Completed in Phase 2 (Colab T4, \$0, all committed on `method-pivot-noise-aware-meta-eval`):**
  - Executed `notebooks/phase2_t4_llm_judge_and_phobert.ipynb` on Colab T4: scored `Qwen/Qwen2.5-7B-Instruct` and `NousResearch/Meta-Llama-3.1-8B-Instruct` (4-bit NF4) on `mteb/summeval` (`N=1,600`) and real SEAHORSE VI (`N=1,500`), plus ungated 512-token `bert-base-multilingual-cased` (L9) and `xlm-roberta-base` (L12) on SEAHORSE VI (`N=4,887`).
  - Completed internal dual adversarial review + external 4-point review, fixing all `src/mcaudit/` bugs (5-fold cross-fitting in `ppi_meta.py`, unified `w_exp = exp(-2 * n_dup)` & `Stratified-RW-MC` bootstrap in `estimators.py`, syllable-boundary regex in `vi_metrics.py`, constant-column `NaN` guards) and recomputing all tables via `scripts/recompute_unified_tables.py`.
  - Updated title to **"When Noise Improves Evaluation: Rethinking Synthetic Metric Validation in NLP"** across `paper/main.tex` and `slides/slides.tex`.
  - Compiled submission-ready `paper/build/main.pdf` (11 pages: exact 8-page main body + Limitations/Ethics/References/Appendices A–B, zero warnings/overfulls) and `slides/build/slides.pdf` (20 pages).
  - Organized all Drive artifacts (Literature Review sheet, `main.pdf`, `slides.pdf`, `guide-beginner.md`, Colab notebook, `phase2_colab_raw/`, `results_tables/`) into a single Google Drive folder [`NLP_MetaEval`](https://drive.google.com/drive/folders/1FZddIohJf_7Rpi1NxTMeIKSRpYa7rL-l).
- **Optional Future Strengthening (post-review):**
  1. Add 1–2 larger/frontier LLM judges (e.g., `Gemma-2-9B-It`, `Mistral-7B`, or `Gemini Flash`) to Table 3 on SummEval and SEAHORSE VI.
  2. Complete full Vietnamese synthetic perturbation generation + generator $\times$ judge circularity matrix if desired for camera-ready / follow-up.

**Revised Paper Action Checklist (2026-12-13, [`revised.pdf`](../revised.pdf)):**

- See [`TODO.md`](../TODO.md) for the complete, execution-ordered checklist covering all pending items in `revised.pdf`:
  - **Model runs (`X7`–`X9`):** matched 500-item judge scoring (local 4-bit Qwen2.5-7B / Llama-3.1-8B on MOCHA + 3 frontier API judges — GPT mini, Claude Sonnet, Gemini Flash — across MOCHA, SummEval, SEAHORSE VI) and API-proxy PPI++ simulations.
  - **Local CPU experiments & audits (`X1`–`X6`, `X10`–`X12`):** $R=200$ / 95% band noise-injection replication + RW-MC + random-subset null, per-family injected shifts, reference-offset stress test, unified bootstrap CIs for Table 2 / RoSE, matched-estimand within-source human check (Table 20), decision-level top-$k$/pairwise stability, near-duplicate audit + 50-pair manual check, and PPI rank/leakage audit.
  - **Existing-data tables (`TODO C`, `F`, `H`) & ARR metadata (`B2`, `TODO A/B`, package versions, compute budget).**
