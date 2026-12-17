# Author-side mock review: "When Noise Improves Evaluation: Rethinking Synthetic Meta-Evaluation in NLP"

Private author-side mock review. This is not an official ARR review and not an acceptance prediction.

## 1. Executive verdict

- **Paper and version:** `paper/build/main.pdf`, built 2026-12-13 17:06 UTC, 20 pages. The source is the working tree on branch `method-pivot-noise-aware-meta-eval` at `c1a6f1f`, plus uncommitted edits to `main.tex`, `07`, `08` and `12-appendix.tex`.
- **Review date:** 2026-12-13.
- **Target:** ACL 2027 Main, long paper, ARR January 2027 cycle. The deadline is Jan 4, 2027 AoE, 22 days from the review date.
- **Status:** **REVISE THEN SUBMIT.**
- **Compliance gate:** blocked by two visible draft markers (G04, G05). Both are cheap to fix.
- **Scientific recommendation:** borderline Findings in the current form. Findings is plausible after the P0 and P1 fixes, which use existing data. Main needs evidence that the problem generalises beyond one released protocol (W02) and a tighter contribution story (W05, W07).

**Thesis.** Meta-correlation (MC) is the agreement between a synthetic benchmark's metric ranking and a human one. MC rests on two untested assumptions:

- A1: the requested severity is realised in the text.
- A2: pooled correlation reflects within-reference sensitivity.

In released data, byte-identical "collisions" violate A1, and pooling versus stratification changes MC sharply, which shows the A2 problem. A PPI++-style estimator gives partial human grounding.

**Strongest reason to publish.** The paper is a careful, honest audit of a validation practice that is spreading. It includes:

- a reproduction gate;
- forward and reverse injections with placebos;
- a random-subset null;
- a matched-estimand human-side check;
- negative results reported openly (S01–S05).

**Biggest rejection risk.** A reviewer can say: "This audits one workshop paper's released QA data, the collisions vanish on other protocols, and the aggregation effect is already known (Gao et al., 2025)." Combined with heavy density and a title that contradicts the text, this risk is real.

**Top 3 actions:**

1. **Fix the causal story of the headline example (W01).** Add the composition-preserving row-drop estimate, which already exists in `results/e1/rsyn.csv`. Add an empirical-pattern injection. Re-label Figure 1(a) to match.
2. **Calibrate the claims and the title (W04, W06).** Remove the visible TODO/TBD markers. Change the title. Attach uncertainty to the "2 of 6 / 4 of 6" counts. Fix or remove the "pre-registered" wording.
3. **Show how much MC depends on the metric suite, and scope generality honestly (W03, W02).** The leave-one-family-out (LOFO) analysis uses cached numbers. For Main, add one new generation run or one more protocol with non-zero collisions.

## 2. Scope, inputs and policy provenance

**Inputs inspected:**

- the full PDF: main text pp. 1–9, references pp. 10–11, appendices A–J pp. 11–20, read visually and with `pdftotext -layout`;
- the section sources `paper/sections/*.tex`, read by grep for markers and comments;
- `paper/main.tex` macros;
- `results/e1/{rsyn,rhum}.csv`, `results/e2/intersection_mc.csv`, `results/phase2/ppi_unified_all.csv`, `results/revised_x/{x1_noise_injection_r200,x8_table17_api_ppi}.csv`;
- `docs/protocol.md` (status lines);
- `docs/RESEARCH-LOG.md` (tail).

**Not found:** a Responsible NLP checklist form, and any prior reviews.

**Mode.** One model ran sequential role passes (R1, R2, R3, then AC, then strategist). These are not independent human reviewers.

**Coverage:**

- main text and all appendices were read;
- the key numbers were recomputed from cached results (§7);
- no generation or scoring was re-run;
- novelty search was limited to about 8 web queries.

**Policy refresh (2026-12-13):**

- The ACL 2027 CFP is confirmed through the ACL portal and the 2027.aclweb.org listing: ARR deadline Jan 4, 2027 AoE; long papers 8 pages, short papers 4; a mandatory Limitations section; anonymity required; papers not accepted to Main are considered for Findings; Kyoto, Aug 17–22, 2027.
- The ARR sustainable-reviewing policy applies from October 2026, with an added January 2027 track restriction for some service contributors.
- **POLICY NOT REVERIFIED:** the live ARR review form fields, the January 2027 cycle sub-dates, and the live track list. The skill snapshot (2026-12-14) is used for the score scales.

No official review or acceptance prediction is given.

## 3. Paper summary and contribution map

**Task.** Meta-evaluation of NLG metrics using LLM-perturbed references at six requested severity levels. The baseline is Eigler et al. (2026, ACL SRW).

**Gap.** MC is trusted as evidence of benchmark validity, but nothing checks label validity (A1) or whether the estimand matches (A2).

**Setup:**

- 7 benchmarks: MOCHA is primary, CUS-QA replicates it, RoSE carries the aggregation analysis, SummEval and SEAHORSE VI carry calibration, and DHP and Dual-Perspective are audited for collisions only.
- 6 generators (Qwen3-30B, Llama 3.3 70B, Llama 4 Scout, each zero-shot and few-shot).
- 28 MOCHA metric configurations and 12 lexical configurations for CUS-QA and RoSE.
- Percentile bootstrap, B = 1,000.

**Results:**

1. **Collisions.** 17.8–59.7% of references in MOCHA and 14.3–76.1% in CUS-QA have at least one collision; RoSE has 0–1%. Filtering lowers MC for 2 of 6 MOCHA generators and raises it for 4. Only Qwen3-30B zs shows a shared-subset change whose interval excludes 0.
2. **Score-level injection.** On the clean subsets, forward adjacent collapse raises median MC on 5 of 6 generators; reverse collapse lowers it on all 6.
3. **Aggregation.** On RoSE, Qwen3-30B zs moves from 0.091 pooled to 0.825 stratified, and stratification lowers MC for 3 of 6 generators. The matched human side keeps all 3 decreases.
4. **Calibration.** The PPI++-style estimator lowers RMSE 8.3–14.6% on MOCHA with continuous proxies, by at most 4.5% on SummEval and SEAHORSE VI with 7–8B judges, and by 16.7–28.2% on MOCHA across five judge families.

**Contribution type:** metric meta-evaluation, empirical analysis, negative finding, plus an empirical evaluation of an estimator. It is not a method or resource paper.

**Track:**

- Primary: *Resources and Evaluation*.
- Secondary: *Generation* (NLG evaluation).
- The live track list was not re-verified.

**ACL relevance** is genuine. The paper asks whether NLP can validate metrics for low-resource languages without human labels. That is a language-technology question, not a generic ML one.

## 4. Independent mock reviews (R1–R3)

These are sequential role passes by the same model.

### R1: Contribution and positioning

**Summary.** A timely critique of synthetic meta-evaluation. A1 and A2 are a crisp framing.

**Strengths:**

- S01: the decomposition of what MC does not measure (§3.1).
- S05: honesty about selection (the Figure 1 caption) and about negative results.

**Weaknesses:**

- W02: generality rests on one baseline's released data, and collisions concentrate in short-text QA.
- W08: the aggregation finding overlaps Gao et al. (2025) and Deutsch et al. (2022), and Proposition 1 is elementary.
- W05: Stage II (PPI) reads as a second paper.
- W04: the title says noise *improves evaluation* while the text says "the score improves, not the evaluation".

**Questions:** Q03, Q07.

**Provisional scores:** Excitement 2.5, Overall 2.5, Confidence 3.

### R2: Technical and statistical validity

**Summary.** The controls are well designed: forward and reverse injection, placebos, a random-subset null, matched estimands, and a reproduction gate within 0.0006. Some causal attributions and uncertainty statements outrun the evidence.

**Strengths:** S02, S03, S04.

**Weaknesses:**

- W01: hard filtering confounds label noise with reference composition, and injection does not reproduce the flagship Qwen3-30B zs drop.
- W03: MC depends strongly on which metric families are in the suite, and bootstrap intervals hold the configurations fixed.
- W05: PPI coverage is below nominal in 23 of 28 cells, the Spearman adaptation is not analysed, and the summarization gains sit within Monte Carlo noise.
- W11: bootstrap conventions are mixed (90% vs 95%, human side fixed vs resampled).

**Questions:** Q01, Q02, Q04, Q05, Q06.

**Provisional scores:** Soundness 3 (adjacent 2.5), Reproducibility 3, Confidence 3.

### R3: Communication and responsible research

**Summary.** The paper is thorough but very dense: sentences carry 3–6 numbers each, and there are about 11 estimator names. Internal codes (X3, X5, X7–X10, X12, H3, G1, e1/e2) and two visible TODO/TBD markers leak into the PDF. Limitations, Ethics and AI disclosure are specific and good.

**Strengths:** S05, S06.

**Weaknesses:**

- W07: density, the acronym zoo and internal codes.
- W06: "pre-registered H3" cannot be verified, and the outcomes of H1 and H2 are not reported.
- W10: §8 is a weak main-text section.
- G04, G05: visible markers.

**Provisional scores:** Overall 2.5–3, Confidence 3.

## 5. Claim–evidence matrix

| ID | Claim and scope | Evidence | Status | Verdict | Issue / fix |
|---|---|---|---|---|---|
| C1a | Collisions affect 14.3–76.1% of references in MOCHA and CUS-QA files; RoSE 0–1%; DHP 0–1%; Dual-Perspective 0% | Tab. 1, 7, 8; App. C | REPORTED (Tab. 7 counts consistent: 844/1436 = 58.8%) | Supported | — |
| C1b | Filtering lowers MC for 2 of 6 generators and raises it for 4 of 6 | Tab. 1 | VERIFIED (point estimates) | Partially supported: only 1 of 6 shared-subset changes excludes 0; no paired CI for 5 of 6 filtered-minus-all changes | W04: add paired Δ CIs and report "1 of 6 distinguishable" |
| C1c | Qwen3-30B zs 0.872 is "noise-induced inflation" (Fig. 1a) | Tab. 1; App. C row-drop 0.632; injection +0.001 | VERIFIED values; attribution INFERRED | Partially supported: injection does not reproduce it, and filtering changes composition | W01 |
| C1d | Forward adjacent collapse raises median MC on 5 of 6 generators (up to +0.192); reverse lowers it on all 6 | §4.4; App. D; `x1_noise_injection_r200.csv` | VERIFIED: +0.192, +0.131, +0.060, +0.029, +0.021, +0.001; reverse −0.045 to −0.116 | Supported for score-level injection on clean subsets | Limitation stated (score-level, not text-level) |
| C1e | Mechanism: uneven per-family r_syn shifts flip metric pairs toward r_hum | §4.5; Fig. 2b; App. D | REPORTED | Supported for one generator (Llama 3.3 fs) plus net-flip counts for two others | Phrase it as "a mechanism consistent with", not "the" mechanism |
| C2a | On RoSE, aggregation alone moves Qwen3-30B zs from 0.091 to 0.825; 3 of 6 decrease; 2 of 3 decreases exceed noise | Tab. 2; §5.3–5.4 | VERIFIED arithmetic | Supported as estimand sensitivity. Not shown to be robust to the 12-configuration, 3-family suite | W03 |
| C2b | The decreases persist under a within-source human side | Tab. 22 | REPORTED | Supported | Promote one sentence to the main text (already present) |
| C2c | Proposition 1 (stratified r_syn is invariant to per-reference monotone maps) | §5.2; App. E.3 | VERIFIED (proof correct, elementary) | Supported | W08: shorten it, call it a "property" |
| C3a | Power tuning lowers RMSE 8.3–14.6% on MOCHA | Tab. 4, 17, 19 | VERIFIED from `ppi_unified_all.csv`: 8.3–14.6% | Supported | — |
| C3b | At most 4.5% on SummEval and SEAHORSE VI; 3 losses in 20 cells | §7.4 | VERIFIED: max 4.4%; losses −5.7%, −3.7%, −0.2% | Supported, but the paper itself says these gains are within Monte Carlo noise (\|z\| < 1.1) | W04/W05: say "no reliable gain" |
| C3c | 16.7–28.2% on MOCHA across 5 judge families | Tab. 20 | REPORTED (rounded-table arithmetic is consistent) | Supported for n = 100 | — |
| C3d | "Judge–human alignment governs efficiency" (ρ = 0.961, 15 cells) | §7.4; App. H | REPORTED | Over-stated: 15 cells = 3 benchmarks × 5 judges, so the benchmark is a confounder; within-benchmark n = 5 | W05: say "tracks"; report the within-benchmark values (already in text) as primary |
| C3e | Intervals approximately valid | App. H | REPORTED: coverage 90.2–97.0%, below 95% in 23 of 28 cells | Not supported as nominal coverage | W05 |
| C4 | The Audit Card (Tab. 5) is a usable checklist | §6, §8.2 | — | Descriptive; correctly disclaimed | Merge with the §6 list (page budget) |
| C5 | Vietnamese tokenization inflates ROUGE-1 by +0.197 while raising ρ 0.280 → 0.310 | §8.1; Tab. 18, 21 | REPORTED; no CIs | Weak (single comparison, no uncertainty) | W10: move to an appendix |

## 6. Novelty and related-work audit

**Search log (2026-12-13).** Public technical terms only:

- "synthetic perturbations meta-evaluation NLG metrics severity";
- "LLM as judge won't beat twice the data";
- "stratified prediction-powered inference";
- "PPI++ published";
- "prediction-powered inference correlation LLM judge NLG";
- "DEMETR";
- ACL 2027 CFP;
- ARR cycle and review form.

Coverage is abstracts and landing pages only, so the novelty verdict is **provisional**.

| Nearest work | Venue / ID | Verified depth | Delta of this paper |
|---|---|---|---|
| Eigler et al., *LLM as a meta-judge* | ACL 2026 SRW (aclanthology `2026.acl-srw.125`; arXiv 2603.09403) | Existence and abstract | This paper audits that protocol's released data. It is the direct baseline. |
| Hu et al. 2025, Dual-Perspective | ACL 2025 (cited) | Abstract (arXiv 2502.12052) | Collision audit only (0.0%); adapted as a baseline estimator |
| Gao et al. 2025, correlation measures in NLG meta-evaluation | NAACL 2025 (cited) | Citation only | Grouping and aggregation sensitivity is known. The delta is the synthetic within-reference estimand plus the matched human side. State this sharply (W08). |
| Dorner, Nastl & Hardt, *Limits to scalable evaluation at the frontier: LLM as judge won't beat twice the data* | ICLR 2025 (arXiv 2410.13341) | Abstract and landing page | **Not cited.** Its bound and empirical message match §7's finding that judge–human alignment tracks the gain, and that gains are small with weak judges. Cite it and position against it. |
| Fisch et al., *Stratified PPI for hybrid LM evaluation* | NeurIPS 2024 (arXiv 2406.04291) | Abstract | **Not cited.** It is directly relevant to Stage II and to stratifying by reference or benchmark. Cite it. Consider StratPPI as a baseline. |
| Karpinska et al., DEMETR | EMNLP 2022 (`2022.emnlp-main.649`) | Abstract | **Not cited.** It is a human-verified perturbation diagnostic, the contrast case to unverified LLM perturbations: label validity by construction plus human check. One sentence in §2. |

**Other checks:**

- The PPI++ venue is cited as *Annals of Applied Statistics* 20(3), 2026. The search found only arXiv 2311.01453. Status: **UNVERIFIED**. Check it, or cite arXiv.
- No "first" claims were found. The paper already concedes that aggregation sensitivity is not new and that it "claims no new framework". That is good calibration.
- All three suggested citations predate the Oct 4, 2026 approximate concurrent-work cutoff, so omitting them is a fair critique, not a concurrent-work exemption.

## 7. Technical, experimental and statistical audit

### 7.1 Numerical cross-checks

All were executed locally on cached results with `python -I`. Statuses are VERIFIED unless stated.

- **Table 1.** The MC_all CI widths are 0.183–0.289, which matches "0.18–0.29". Filtered-minus-all directions are 2 down and 4 up. RW-MC is within 0.029 of MC_filt.
- **Table 2.** All 18 ΔMC values equal Strat-RW-MC − MC_all within ±0.001 rounding. The "lower for 3 RoSE / 2 CUS-QA / 1 MOCHA" counts are correct.
- **Tables 12–13** agree with each other and with Table 2.
- **E.2, "top generator" under Strat-RW-MC at α = 1:** Llama 3.3 fs 0.768 against Qwen3-30B fs 0.767. A "top generator" decided by 0.001 should be called a tie.
- **PPI, from `ppi_unified_all.csv`:**
  - MOCHA power-tuned vs human-only RMSE reduction: BLEURT 12.1, 13.9, 13.8, 14.6% and COMET 10.5, 8.3, 10.8, 8.4% for n = 20, 50, 100, 200. This matches "8.3–14.6%".
  - SummEval and SEAHORSE maximum is 4.4%, with losses −5.7% (SummEval Llama, n = 20), −3.7% and −0.2% (SEAHORSE Llama, n = 20 and 50). This matches the text.
  - Power-tuned beats standard PPI in 28 of 28 cells. Standard PPI loses to human-only in 16 of 16 judge cells.
  - Coverage is below 95% in 23 of 28 cells.
- **Gemma-2-27B on SEAHORSE VI, n = 100.** The coverage is 96.35% (`x8_table17_api_ppi.csv`). Table 20 prints 96.3, while §7.4 and the Table 20 caption print 96.4. (T05)
- **Reverse collapse on Llama 3.3 fs, p = 0.6:** Δ = −0.1155. Figure 2 prints 0.614, while the text range ends at −0.115 and the minimum over generators is −0.1155. (T06)

### 7.2 New diagnostics from cached data

Neither diagnostic is in the paper.

**(a) Composition-preserving decomposition (W01).** Source: `results/e1/rsyn.csv` plus `rhum.csv`, Spearman over 28 configurations, point estimates.

- *Row-drop* means that duplicated perturbation rows are removed and all references are kept. This reproduces the paper's App. C value of 0.632 for Qwen3-30B zs. The definition itself is INFERRED from the column name and should be confirmed.
- *No-copy* drops verbatim reference copies only.

| Generator | MC_all | Row-drop (all references kept) | MC_filt (clean references only) | No-copy | Strat-MC |
|---|---|---|---|---|---|
| Qwen3-30B zs | 0.872 | 0.632 | 0.541 | 0.853 | 0.698 |
| Qwen3-30B fs | 0.731 | 0.782 | 0.807 | 0.731 | 0.783 |
| Llama 3.3 fs | 0.678 | 0.704 | 0.730 | 0.678 | 0.747 |
| Llama 3.3 zs | 0.486 | 0.513 | 0.499 | 0.486 | 0.581 |
| Scout fs | 0.302 | 0.240 | 0.257 | 0.302 | 0.588 |
| Scout zs | 0.211 | 0.194 | 0.270 | 0.218 | 0.499 |

How to read it:

- Holding references fixed, removing duplicate rows lowers MC for Qwen3-30B zs by 0.240. That supports collision inflation for the flagship case better than filtering does.
- Filtering and row-drop disagree in sign for Scout zs: +0.059 against −0.017. The composition change is a real confounder of MC_filt.
- Under row-drop, 3 of 6 generators decrease and 3 increase.

**(b) Metric-suite sensitivity (W03).** Leave-one-family-out MC on MOCHA, point estimates:

| Generator | MC_all | LOFO range | Most influential family | Leave-one-config range |
|---|---|---|---|---|
| Qwen3-30B zs | 0.872 | 0.811–0.910 | COMET | 0.857–0.905 |
| Qwen3-30B fs | 0.731 | 0.577–0.825 | BLEU | 0.700–0.781 |
| Llama 3.3 fs | 0.678 | 0.515–0.753 | COMET | 0.641–0.742 |
| Llama 3.3 zs | 0.486 | 0.197–0.719 | COMET (removing it gives 0.197) | 0.427–0.540 |
| Scout fs | 0.302 | 0.157–0.708 | BLEU (removing it gives 0.708) | 0.221–0.388 |
| Scout zs | 0.211 | 0.070–0.637 | BLEU | 0.120–0.303 |

Without the BLEU family, the generator order becomes Qwen3-30B zs 0.884 > Llama 3.3 fs 0.740 > Llama 3.3 zs 0.719 > Scout fs 0.708 > Scout zs 0.637 > Qwen3-30B fs 0.577. Qwen3-30B fs moves from rank 2 to rank 6.

On the human side, r_hum ranges from 0.015 (`wmt20-comet-qe-da`, a reference-free QE model) to 0.623 (BLEURT). Within-family spreads are tiny: chrF 0.527–0.543 and METEOR 0.516–0.542. Many human-side orderings are therefore near-ties, and MC's effective resolution is far below K = 28.

This supports the paper's thesis that MC is fragile. It also means the bootstrap CIs, which hold configurations fixed, understate the uncertainty of any MC-based generator ranking.

For RoSE (K = 12: four configurations each from BLEU, chrF and ROUGE), per-configuration r_hum and r_syn were not located in `results/`. Status: **UNVERIFIED** (Q06).

### 7.3 Inference audit

- **Sampling unit.** References are resampled, and configurations are fixed. Table 1 resamples the synthetic side only, while the unified run also resamples human source units (W11). The Qwen3-30B zs filtered-minus-all difference is quoted as a 90% interval from a separate run, while everything else is 95%.
- **Multiplicity and selection.** Figure 1 deliberately shows the extreme generator, and the caption discloses this (S05). The abstract's "2 of 6 / 4 of 6" counts are point-estimate counts; uncertainty is attached only in §4.3 (W04).
- **Causal claims.** Injection is score-level, on clean subsets, with forward, reverse, swap and copy controls: well identified for *score* effects. It does not test text-level collisions or real collision patterns (non-adjacent pairs make up 13–35% of colliding pairs; level 0 equals the reference in 319 Qwen3-30B zs references). That is why the zero injection effect for Qwen3-30B zs (+0.001) does not contradict the row-drop drop (−0.240) but leaves it unexplained (W01, Q01).
- **PPI adaptation.**
  - The influence function treats ranks as fixed, which is acknowledged.
  - Cross-fitting covers the weight only.
  - Intervals use Student-t with an FPC and ignore article clustering. The paper discloses this as a deviation from its own protocol.
  - Coverage of 90.2–97.0% with 23 of 28 cells below nominal means the intervals are anti-conservative, especially at n = 20 (88.5–92.8% on the 500-item subsets).
  - Treat this as an empirical estimator. Do not call its intervals "valid" (W05).
- **Alternative explanations.** For the RoSE 0.091 vs 0.825 swing: is it cross-reference offsets (the paper's reading) or a few degenerate outputs? The paper's stress test proves the mechanism is *possible* (by Proposition 1 it is guaranteed), not that it *operates*. A cheap check is a per-generator variance decomposition: the between-reference share of metric-score variance, correlated with the pooled-minus-stratified gap (P2, Exp. D).
- **Negative evidence reported:** H3 missed at p = 0.3 for Llama 3.3 fs; PPI losses; standard PPI losing everywhere; ΔMC_inter CIs including 0 for 5 of 6 generators. This is good (S05).
- **Unverified:** CUS-QA "at most 0.014" (filtered values for the Czech files are only in `cross_dataset_tier1.csv`, not shown in the paper); RoSE per-configuration data; Tables 14–16 and 22 beyond spot checks; the X10 near-duplicate sample.

## 8. Responsible NLP, reproducibility and submission compliance

| ID | Check | Status | Evidence | Resolution |
|---|---|---|---|---|
| G01 | 8 content pages | PASS | VERIFIED: Conclusion ends p. 8 l. 600; Limitations starts p. 8 | Any additions need cuts (§11) |
| G02 | Limitations after conclusion, no new results | PASS | pp. 8–9 | It references the existing Tab. 22 and App. H only, which is fine |
| G03 | Anonymity of the PDF | PASS | "Anonymous ACL submission"; empty PDF metadata; no names found | — |
| G03b | Anonymity of source and supplements | RISK | `sections/03,05,06,07`: `% Owner: B (Triet)`, `C (Khoa/Tuan)`; `results/revised_x/x10_blind_package_for_Triet.zip` | Strip LaTeX comments before any source upload. Exclude the file from the anonymous code archive. |
| G04 | No visible draft markers | **FAIL** | p. 12 l. 942 `[TODO: A: anonymous code and data release link]` (red); p. 13 l. 1012 `[TBD: X10 manual check …]` (blue) | Fill both or delete the sentences. Then grep for `\todo`, `\tbd`, `\tbdv`. |
| G05 | Code and data availability statement | FAIL / UNKNOWN | placeholder at G04 | Add an anonymous link (e.g., anonymous.4open.science) or a `.zip` supplement |
| G06 | Responsible NLP checklist | UNKNOWN | not in repo | See A–E mapping below |
| G07 | Unmodified template | PASS (low risk) | `acl.sty` in review mode; float parameters changed in `main.tex` (log 2026-12-13); margins and fonts untouched | Float parameters are usually tolerated. Keep fonts, margins and spacing untouched. |
| G08 | AI-assistance disclosure | PASS | Ethics section, p. 9–10 | Mirror it in checklist E |
| G09 | Sustainable reviewing, registration, author caps | UNKNOWN | — | Authors confirm a qualified service contributor (the January 2027 track restriction applies) |
| G10 | Dual submission and preprint | UNKNOWN | — | Authors confirm |
| G11 | Prompt injection or hidden text | PASS | none found in the extracted text | — |
| G12 | Bibliography integrity | PARTIAL | Eigler et al. 2026 existence VERIFIED; PPI++ AoAS venue UNVERIFIED; other 2026 entries not checked | Run `bib-verifier` on `paper/custom.bib` |

**Checklist mapping (A–E), proposed:**

- **A (limitations and risks):** Yes. Limitations section and Ethics "Risks".
- **B (artifacts):** Yes. Licenses (Ethics p. 9), intended use, languages and sizes (§3, App. A). For MOCHA and the baseline release with no license, the statement is already precise.
- **C (computation):** Yes.
  - Model revisions (App. G), GPU hours (App. A), seeds (App. D/E), package versions (App. A), and bootstrap/R settings are reported.
  - Hyperparameter search is N/A.
  - The descriptive-statistics answer should note that RMSE is a mean over R replicates and that coverage is averaged, not simultaneous.
- **D (human subjects):** N/A, with justification (reused ratings). If the X10 tally is done by co-authors, say so in D.
- **E (AI assistance):** Yes. Already disclosed.

**Reproducibility spine.** Strong on paper: reproduction gate, pinned revisions, seeds, scripts named per table. The current reproducibility score is capped only because no code is released yet.

## 9. Strengths and prioritized issue ledger

### Strengths

- **S01. Clear assumptions with dedicated diagnostics.** A1 and A2, plus the four things MC does not measure (§3.1), each paired with an MC-independent diagnostic.
- **S02. Reproduction gate.** r_hum within 0.0003 and r_syn within 0.0006 of the released baseline (§3.2, App. A).
- **S03. Well-controlled interventions.** Forward and reverse collapse, random-swap and level-0 placebos, a 1,000-draw random-subset null (App. D), and R = 200 bands.
- **S04. Matched-estimand check.** Table 22 pre-empts the most obvious A2 objection.
- **S05. Calibrated honesty.** Selection disclosed in Figure 1, "we claim no new framework", PPI losses reported, specific Limitations, a full AI disclosure.
- **S06. Low-cost, pinned judge suite.** Five open-weight judge families at $0 API cost, with revisions pinned.

### Weaknesses

**W01. The headline causal attribution is confounded. Severity: MAJOR. Affects C1b, C1c, Figure 1(a). Priority: P0.**

- *Evidence.*
  - Figure 1(a) labels Qwen3-30B zs 0.872 → 0.508 as "noise-induced inflation".
  - Filtering removes 844 references, so composition changes.
  - Injection on this generator gives +0.001 (§4.4).
  - Row-drop, which keeps all references, gives 0.632. It exists only in App. C as a "sensitivity check".
  - Filtering and row-drop disagree in sign for Scout zs (§7.2a).
- *Likely author defense:* "the random-subset null rules out subsampling." It rules out *random* composition changes, not *systematic* ones (collision-free references may be longer or harder).
- *Consequence:* Soundness. This is the paper's first and most visible claim.
- *Minimum fix:*
  - Add a row-drop column with paired bootstrap Δ CIs for all 6 generators to Table 1, using the existing e1 pipeline.
  - Re-caption Figure 1(a) as "collisions and MC" and show the row-drop bar.
  - Say "holding references fixed, removing duplicates lowers MC from 0.872 to 0.632".
- *Stronger option:* an empirical-pattern injection. Inject each generator's own pair distribution (Table 9, including level-0 = reference) into its clean subset and test whether this reproduces MC_all (§11, Exp. A).
- *Fallback:* call MC_filt an "observational subset comparison" and make no causal claim for Qwen3-30B zs.
- *Acceptance test:* paired Δ CIs are reported. If row-drop CIs include 0 for 5 of 6 generators, say so; the "direction is unreliable" thesis survives.
- *Effort:* about 0.5 day, cached data.

**W02. Generality rests on one released protocol. Severity: MAJOR for Main, MODERATE for Findings. Affects C1 and the title. Priority: P1 (text), P2 (experiment).**

- *Evidence.*
  - All synthetic sets with collisions come from Eigler et al. (2026, SRW).
  - RoSE, DHP and Dual-Perspective have 0–1% collisions (Table 8).
  - The paper says "collisions concentrate in short-text QA".
  - Only 3 generator families are covered.
- *Defense:* the paper says it makes no claim beyond the tested settings. That is honest, but it limits Excitement.
- *Minimum fix:* add a scope sentence to the abstract and introduction ("in the released data of one protocol; collision rates depend on task length and generator"), and reframe A2 as the general contribution, since it holds even at 0% collisions.
- *Stronger option (Main):* Exp. B, new generation with the baseline prompts and one or two new open-weight generators on a fixed MOCHA subset, reporting collision rates and MC. Or apply the A2 analysis to a second human-rated summarization benchmark.
- *Effort:* a few A100 hours.
- *If the result is null* (low collisions with stronger generators): report it. Collisions then become a generator-quality issue that the audit catches, which is still useful.

**W03. MC depends on the metric suite, and the intervals ignore this. Severity: MAJOR. Affects C1, C2a and all generator rankings. Priority: P1.**

- *Evidence:* §7.2b. Leave-one-family-out MC ranges up to 0.567 wide (Scout zs 0.070–0.637). Dropping BLEU reorders generators. RoSE MC rests on 12 configurations from 3 families. r_hum spans 0.015–0.623, driven by one QE configuration.
- *Consequence:* Soundness of any statement like "X is the top generator" or "MC moves from A to B".
- *Minimum fix:* one appendix table with LOFO ranges for MOCHA and RoSE, plus a main-text sentence: "MC also depends on the metric suite (leave-one-family-out ranges up to …)". This strengthens the thesis. Report the RoSE r_hum spread.
- *Stronger option:* a two-level bootstrap that resamples families or configurations as well as references, for the headline intervals.
- *Effort:* about 0.5 day.

**W04. Claim calibration: title, abstract and counts. Severity: MODERATE. Priority: P0 (cheap).**

- The title says noise "improves evaluation", but §1 and Figure 2 say it does not.
- The abstract gives "2 of 6 / 4 of 6" without saying only 1 of 6 is distinguishable from noise.
- The abstract gives "≤4.5% on SummEval and SEAHORSE VI", which App. J calls within Monte Carlo noise.
- §7.4 says "governs efficiency".
- *Fix:* the wording in §12. *Acceptance test:* every abstract number carries its uncertainty status.

**W05. Stage II is weakly connected and its inference is approximate. Severity: MODERATE (MAJOR if C3 is kept as a headline). Affects C3. Priority: P1.**

- *Evidence:*
  - The target is the per-configuration r_hum with a judge proxy, not MC or r_syn, so it does not ground synthetic meta-evaluation directly.
  - Coverage is below nominal in 23 of 28 cells.
  - Gains outside MOCHA are within Monte Carlo noise.
  - ρ = 0.961 pools benchmarks.
  - Dorner et al. (ICLR 2025) and Fisch et al. (NeurIPS 2024) are missing.
- *Minimum fix:*
  - Re-title C3 as "how far a few human labels help".
  - Say plainly: "intervals under-cover (90.2–97.0%); use them as approximate".
  - Lead with the within-benchmark correlations (n = 5 judges each).
  - Cite and contrast both papers.
  - Shorten §7 by moving Figure 3 to an appendix.
- *Stronger option:* use r_syn (the synthetic signal) as a PPI proxy for r_hum. This would tie Stage II to the paper's subject. It is optional.

**W06. "Pre-registered" wording and incomplete reporting of hypotheses. Severity: MODERATE (integrity and perception). Priority: P0.**

- *Evidence:*
  - App. D says "missing pre-registered H3".
  - `docs/protocol.md` is still a draft that "freezes on Dec 16".
  - H2 is "not supported" in the protocol (1 different, 2 equivalent, 3 inconclusive) but is not reported as such in the paper.
  - Reviewers cannot verify the registration.
- *Fix:*
  - Either give an anonymised, timestamped link and an appendix table of every pre-specified hypothesis with its outcome (H1–H3),
  - or replace "pre-registered" with "pre-specified in an internal protocol before the experiment" and still report H2's outcome.
- *Do not* call hypotheses evaluated before the Dec 16 freeze "pre-registered".

**W07. Readability. Severity: MODERATE. Priority: P1.**

- About 11 estimator names: MC_all, MC_filt, MC_inter, RW-MC, Strat-MC, Strat-RW-MC, Family-MC, Family-MC_RW, Family-MC_Strat, DHP_RW, Dual_RW.
- Internal codes in the PDF (X3, X5, X7, X8, X9, X10, X12, H3, G1, "e1 run", "e2 bootstrap") and file paths containing "todo".
- Up to 6 numbers per sentence, for example §7.4 and the abstract.
- *Fix:*
  - Keep MC_all, MC_filt, row-drop and Strat-MC in the main text.
  - Demote RW-MC: the paper itself says it tracks hard filtering by construction and lies within 0.03 of MC_filt.
  - Replace codes with descriptive names.
  - Cap sentences at 2–3 numbers.

**W08. The novelty of Finding II is under-differentiated. Severity: MODERATE. Priority: P2.**

- Gao et al. (2025) already show grouping sensitivity.
- Proposition 1 is an elementary invariance (correct, App. E.3).
- *Fix:* one sentence on the delta. The issue here is the *estimand* (within-reference damage sensitivity) that synthetic severity is meant to measure, checked against a matched human side. Rename it "Property 1" and keep the counterexample.

**W09. Label validity is only lower-bounded. Severity: MODERATE. Affects A1 and C1a. Priority: P1 (finish X10), P2 (human audit).**

- Byte collisions plus edit-similarity near-duplicates are a lower bound. Semantic validity is unmeasured, and the X10 tally is TBD.
- *Minimum fix:* complete the 50-pair tally with two annotators and report agreement. Otherwise delete the sentence.
- *Stronger option:* Exp. C, an ordinal-validity audit of adjacent-level pairs.

**W10. §8 is a weak main-text section. Severity: MINOR. Priority: P2.**

- One tokenizer comparison, no CIs, and mBERT is better on the matched subset.
- *Fix:* move §8.1 to App. I and keep one sentence in §6 step 1 ("language-aware preprocessing; App. I"). This frees about 15 lines.

**W11. Inconsistent bootstrap conventions. Severity: MINOR to MODERATE. Priority: P1.**

- Table 1 resamples the synthetic side only.
- The ablation block resamples both sides.
- One 90% interval appears among 95% intervals.
- The same MC_all has two CIs ([0.732, 0.917] vs [0.739, 0.916]).
- *Fix:* use one paired 95% scheme for all main-text Δ values, or state per table which sides are resampled.

### T: minor corrections

- **T01.** Generator naming varies: "Llama 3.3 fs" vs "Llama 3.3 70B fs", and "Scout" vs "Llama 4 Scout". Pick one form.
- **T02.** Table 1 caption cites file paths (`e2/intersection_mc.csv`). Move paths to the appendix or the artifact README.
- **T03.** §4.3: "Filtered-minus-all change is −0.331 (90% interval … from a separate bootstrap run)". Replace it with the 95% paired interval (W11).
- **T04.** Figure 1 caption: "MC falls from 0.872 to 0.508" conflicts with the abstract's 0.872 → 0.541. Use one subset in the headline, or label both.
- **T05.** Gemma-2-27B SEAHORSE VI coverage: 96.3 in Table 20 vs 96.4 in the text and caption. The source value is 96.35.
- **T06.** Reverse-collapse range: write "−0.045 to −0.116", or round the Figure 2 caption the same way.
- **T07.** E.2 "top generator" at α = 1 is a tie (0.768 vs 0.767). Say "tied".
- **T08.** §3.1 uses "MC_all" before defining it. Define it at first use.
- **T09.** The Table 16 caption phrase "fails 0.2/4.8/14.0%" should read "parse failures".

### Q: author questions

- **Q01.** Why does adjacent-collapse injection on Qwen3-30B zs give +0.001 when row-drop gives −0.240? Is the cause level-0 = reference copies (319 references) or non-adjacent pairs?
- **Q02.** Why is MC_inter identical for Scout fs and Scout zs (0.403) on the 134 shared references? Do the two generators produce identical text there?
- **Q03.** Is the protocol timestamped and shareable anonymously? What were the outcomes of H1 and H2?
- **Q04.** Why include `wmt20-comet-qe-da` (r_hum = 0.015) in a reference-based QA suite? How do the headline MCs change without it?
- **Q05.** Does Table 1 resample the human side?
- **Q06.** What are r_hum and r_syn per configuration on RoSE, and the LOFO MC?
- **Q07.** What share of colliding pairs are genuine generation failures, as opposed to correct outputs where two severity levels legitimately coincide (for example, a one-word answer)?

## 10. Simulated ARR review form and AC synthesis

**Paper summary.** The paper audits synthetic meta-evaluation, in which LLM-perturbed references at requested severities validate metrics via meta-correlation with human rankings. On the released MOCHA and CUS-QA data of one protocol, byte-identical perturbations with conflicting labels are common. Removing them or injecting them moves MC in either direction. Separately, pooled vs reference-stratified correlation changes MC strongly even without collisions. A PPI++-style estimator with few human labels reduces RMSE when the judge aligns with humans.

**Summary of strengths:** S01–S06.

**Summary of weaknesses:**

1. The flagship causal attribution is confounded by reference composition (W01).
2. Generality is limited to one protocol (W02).
3. MC's dependence on the metric suite is unquantified (W03).
4. Over-calibrated title and abstract (W04).
5. Stage II is loosely connected and has approximate coverage (W05).
6. Unverifiable "pre-registered" wording (W06).
7. Density and internal codes (W07).

**Comments, suggestions, typos:** §§11–12, T01–T09.

| Field | Current score | Rationale | Issue IDs / evidence | Uncertainty |
|---|---|---|---|---|
| Soundness | 3 | Main claims are supported by controls. Gaps in causal attribution, metric-suite uncertainty and PPI coverage. | W01, W03, W05, W11; S02–S04 | adjacent 2.5 if a reviewer weighs W01 heavily |
| Excitement | 2.5 | Important practice, careful audit. Narrow empirical base; aggregation partly known; diffuse contribution. | W02, W05, W08 | adjacent 3 for evaluation-methodology reviewers |
| Overall | 2.5 (borderline Findings) | Sound, honest critique, held back by scope and presentation | W02, W04, W07 | adjacent 3 |
| Confidence | 3 | Full read plus numeric spot checks; literature search shallow; review form not re-verified | §2, §6 | — |
| Reproducibility | 3 | Very detailed protocol, seeds and revisions; code not yet released (placeholder) | G05, S02 | 4 once an anonymous archive is attached |
| Datasets | 1 | No new dataset released (not claimed; not a weakness) | — | 2–3 if collision annotations are released |
| Software | 1 | Audit code not yet released | G05 | 3 if `mcaudit` is released |
| Limitations / impact | Adequate | Specific: lower bound, cached scores, single baseline, clustering deviation | p. 8–9 | — |
| Ethics flag | No | Public data, no human subjects, risks discussed | Ethics | — |
| Author identity | N/A (private author-side mock review) | — | — | — |
| Award | N/A | Overall < 4.5 | — | — |

**AC synthesis.**

- R2's Soundness 3 holds: the controls are real, and W01 can be fixed with existing data.
- R1's and R3's concerns (W02, W04, W07) drive Overall below Main.
- Unresolved disagreement: whether C3 strengthens or dilutes the paper. The AC view is that it dilutes it unless shortened and tied to the thesis.

**Current state:** Findings-borderline.

**Conditions for Findings:** G04, G05, W01, W04 and W06 fixed; W03 reported.

**Conditions for Main:** the above, plus W02 addressed with new evidence and the paper refocused on A1 and A2. *Heuristic only:* those fixes could plausibly move Soundness to 3.5 and Overall to 3–3.5. This is not a promise.

## 11. Optimal revision roadmap

| Priority | Issues | Fix | Files / sections | Effort / dependencies | Verification | Residual risk |
|---|---|---|---|---|---|---|
| P0 | G04, G05 | Fill or delete the TODO and TBD markers; add an anonymous code archive | `12-appendix.tex` l. 59, 140 | 1–2 h | `grep '\\todo\|\\tbd'` empty; PDF clean | — |
| P0 | W04 | New title; abstract rewrite (§12); "governs" → "tracks"; uncertainty on the counts | `main.tex`, `00`, `01`, `07`, `09` | 2 h | Abstract numbers match the tables | — |
| P0 | W06 | Remove "pre-registered" or link it; add an H1–H3 outcomes table | `12-appendix.tex` App. D; new small table | 2 h; needs a team decision | Every pre-specified H reported | Reviewer may still ask for the registry |
| P0 | W01 | Row-drop column with paired Δ CIs; recaption Figure 1(a) | `tab1`, `fig1`, §4.3, `scripts/e2_intersection_and_noise.py` | 0.5 day, cached | CIs printed; text matches the signs | If CIs include 0, scope the claim down |
| P1 | W03 | LOFO table for MOCHA and RoSE; RoSE r_hum spread; one main-text sentence | new App. F table; §4.3 or §5.3 | 0.5 day, cached | Ranges printed | RoSE headline may weaken; report it anyway |
| P1 | W11 | Harmonise the bootstrap; one paired 95% scheme | §3.3, Tab. 1, App. E.5 | 0.5 day | One convention stated | — |
| P1 | W05 | Re-scope §7; cite Dorner 2025, Fisch 2024, DEMETR; state under-coverage; move Figure 3 to an appendix | §2, §7, App. H | 0.5 day | Citations verified | — |
| P1 | W07 | Remove internal codes and "todo" paths; demote RW-MC and Family-MC to appendices | all sections | 1 day | grep `X[0-9]\|H3\|G1\|e[12] ` empty | — |
| P1 | W09 | Finish the X10 tally (2 annotators, κ) or delete it | App. C | 2–3 h human | Tally and agreement printed | — |
| P1 | W02 | Scope sentences (abstract, introduction, Limitations) | `00`, `01`, `10` | 1 h | — | Excitement stays limited without Exp. B |
| P2 | W01, Q01 | Exp. A: empirical-pattern injection | App. D, one Table 1 note | 0.5–1 day, cached scores | §11 protocol | Null result: composition explains it; say so |
| P2 | W02 | Exp. B: new generation with 1–2 generators | §4.2, Table 8 | about 1 day plus a few A100 hours | Collision rates and MC with CIs | Low collisions: reframe as a generator-quality audit |
| P2 | W08, C2a | Exp. D: variance decomposition for the aggregation mechanism | §5.1, appendix | 0.5 day, cached | Correlation of between-reference share with the gap | Weak correlation: keep "estimand" wording only |
| P2 | W10 | Move §8.1 to App. I | `08`, `12` | 1 h | — | — |
| P3 | W09 | Exp. C: human ordinal-validity audit | new appendix | 2 annotators × about 4 h | Semantic collision rate with CI | — |

**Minimum defensible plan (Findings):** all P0 and P1 rows. Everything uses existing data except about 3 hours of X10 human work, and it fits before Jan 4.

**Main-strengthening plan:** add Exp. A, Exp. B and Exp. D.

**Page budget.** The additions take about 25 lines: a Table 1 column, a LOFO sentence, scope sentences and citations. Pay for them with these cuts:

- §8.1 to an appendix: about −15 lines.
- Table 5 merged into the §6 numbered list: about −10.
- §6.3 Factorial ablation: it repeats Table 2's lower block; keep 2 lines, about −8.
- Figure 3 to an appendix: about −25.
- Proposition 1 shortened to one display line: about −4.

### Exp. A: empirical-pattern injection

- *Question:* do real collision patterns, injected at score level into clean references, reproduce MC_all − MC_filt and the row-drop gap?
- *Competing explanation:* compositional differences between colliding and clean references.
- *Design:*
  - Per generator, sample the collision pattern from that generator's Table 9 pair distribution (including level-0 = reference copies, which need metric(reference, reference) scores; these are cheap to compute) at its empirical rate.
  - Inject into the clean subset; R = 200; seed fixed in advance.
  - Outcome: the median ΔMC band.
  - Compare it with the row-drop Δ (same generator) and with the adjacent-only injection.
- *How to read the outcomes:*
  - Reproduces: a causal statement for real collision patterns.
  - Adjacent-only fails but the empirical pattern succeeds: non-adjacent pairs or level-0 copies drive inflation. That is a new finding.
  - Neither reproduces: MC_filt differences are compositional. Drop the "inflation" label for Qwen3-30B zs and keep the row-drop result.
- *Location:* App. D; one sentence in §4.4.

### Exp. B: generality via new generation

- *Question:* is the collision rate a property of the protocol, the generator or the task?
- *Design:*
  - Run the baseline release prompts (archived in `todo_b_…md`) with 1–2 new open-weight generators of different families and sizes.
  - Use a fixed random 300-reference MOCHA subset, and optionally 300 summarization references.
  - Report collision and near-duplicate rates and MC with paired CIs against the existing generators on the same 300 references.
- *Pilot:* 50 references. Stop if parse failures exceed 10%.
- *Outcomes:*
  - High collisions with new generators: the failure mode generalises.
  - Low collisions: the audit still serves as a gate, and the scope stays honest.
- *Location:* §4.2, one line in Table 8.

### Exp. D: aggregation mechanism

- *Question:* does the between-reference variance share of metric scores explain the pooled-vs-stratified gap across 6 generators × 2 datasets?
- *Design:* per configuration, compute the intra-class share of variance by reference; average it per generator; take the Spearman correlation with |Strat-MC − MC_all| (n = 12, descriptive).
- *Outcomes:* positive supports the A2 mechanism; null leaves "estimand sensitivity" as the only claim.

## 12. Concrete writing and structural fixes

**Title.** These options use verified facts only:

- *"High Agreement Is Not Validity: Label Collisions and Aggregation in Synthetic Meta-Evaluation"*
- *"When Noise Raises Agreement: Auditing Synthetic Meta-Evaluation of NLG Metrics"*

**Abstract.** About 185 words, verified numbers only. `[link]` is a placeholder.

> Synthetic meta-evaluation validates NLG metrics without new human labels: an LLM perturbs references to requested severity levels, and the benchmark is trusted when its metric ranking agrees with a human-based one (meta-correlation, MC). MC rests on two untested assumptions: that the requested severity is realized in the text, and that pooled correlation reflects within-reference sensitivity. In released data of one protocol, both fail. Byte-identical perturbations with conflicting labels (collisions) affect 14.3–76.1% of references in MOCHA and CUS-QA files. In controlled score-level injections on collision-free references, forward adjacent-level collapses raise median MC on 5 of 6 MOCHA generators (up to +0.192) while reverse collapses lower it on all 6: label noise can raise agreement without improving the benchmark. Independently, on RoSE with at most 1% collisions, reference-stratified correlation moves one generator's MC from 0.091 to 0.825 and lowers it for three others, and these decreases persist with a matched human side. With 100 human labels, a power-tuned PPI++-style estimator lowers RMSE by 16.7–28.2% on MOCHA across five open-weight judges, but gives no reliable gain on summarization with 7–8B judges. High agreement is not sufficient evidence of validity. Code: [link].

**Other passages:**

- **§1, contributions:**
  - Merge C1 and C2 into "C1: two failure modes, with controlled score-level interventions and a matched-estimand check".
  - C2 becomes the audit (collision rate, row-drop, stratified MC, LOFO).
  - C3 becomes "how far a few human labels help (Stage II)".
  - Drop "mechanistic" unless Exp. A or Exp. D is added.
- **Figure 1(a):** change the label "Noise-induced inflation / false reassurance" to "Collisions and MC". Add a row-drop bar (0.632, all 1,436 references). Caption: "Holding references fixed, removing duplicated perturbations lowers MC from 0.872 to 0.632; restricting to the 134 shared collision-free references gives 0.508."
- **§4.3, l. 275–278:** replace with "Dropping colliding references lowers MC_filt for 2 and raises it for 4 of 6 generators, but only one change (Qwen3-30B zs) is distinguishable from resampling noise; holding references fixed (row-drop) gives the same split, 3 lower and 3 higher."
- **§7.4, l. 559:** "judge–human alignment governs efficiency" becomes "judge–human alignment tracks efficiency (within-benchmark Spearman over 5 judges: 1.000, 0.900, 0.700)".
- **§7.4:** add "Intervals under-cover (90.2–97.0%, below 95% in 23 of 28 cells) and should be read as approximate."
- **App. D, l. 1036:** "missing pre-registered H3" becomes "missing the pre-specified H3 threshold". Add an H1–H3 outcomes table (W06).
- **Codes:**
  - "X3" becomes "offset stress test"; "X5" becomes "matched-estimand check"; "X7" becomes "five-family judge suite"; "G1" becomes "reproduction check".
  - "e1 run / e2 bootstrap" becomes "collision-audit bootstrap / subset bootstrap".
  - Rename result paths containing `todo_`.

**Keep:** the A1/A2 framing, the selection disclosure in the Figure 1 caption, the "What the protocol cannot do" paragraph, the Limitations section and the AI disclosure. These are the paper's credibility assets.

## 13. Final pre-submission checklist and stop/go decision

- [ ] G04: `grep -n '\\todo\|\\tbd' paper/sections/*.tex` returns nothing; the PDF has no red or blue markers.
- [ ] G05: anonymous archive linked; owner comments and the `…for_Triet.zip` file excluded; LaTeX comments stripped if the source is uploaded.
- [ ] W01: row-drop column with paired 95% CIs is in Table 1; Figure 1(a) is recaptioned.
- [ ] W03: LOFO table is in the appendix; RoSE r_hum spread is reported.
- [ ] W04: title, abstract and "tracks" wording are done.
- [ ] W06: the team decides between "pre-registered" and "pre-specified"; H1–H3 outcomes are reported.
- [ ] W05: Dorner et al. (2025) and Fisch et al. (2024) are cited and checked by `bib-verifier`; the PPI++ venue is verified.
- [ ] W07: no internal codes remain in the PDF.
- [ ] G06, G09, G10: checklist filled; service contributor and registration confirmed.
- [ ] 8-page check after the edits.

**Decision: hold submission** until the P0 rows are done. They are all feasible within days.

- Re-review after P0 and P1 are complete, ideally by Dec 28, to leave room for Exp. A.
- Protocol freeze is on Dec 16. Settle the W06 wording before then.
- Run Exp. B only if the team targets Main and A100 time is available.

## 14. Sources and verification log

**Official and policy sources (accessed 2026-12-13):**

- ACL 2027 First Call for Papers: https://www.aclweb.org/portal/content/acl-2027-first-call-papers and https://2027.aclweb.org/. ARR deadline Jan 4, 2027; 8/4 pages; Limitations; anonymity; Findings fallback.
- ARR sustainable reviewing update: https://www.aclweb.org/portal/node/14691 and https://aclrollingreview.org/blog/. Not opened in full.
- Review form fields and January 2027 sub-dates: **not re-verified**. The skill snapshot is used.

**Literature (abstract or landing page only):**

- Dorner, Nastl & Hardt, ICLR 2025: https://arxiv.org/abs/2410.13341
- Fisch et al., NeurIPS 2024: https://arxiv.org/abs/2406.04291
- Karpinska et al., EMNLP 2022: https://aclanthology.org/2022.emnlp-main.649
- Eigler et al., ACL SRW 2026: https://aclanthology.org/2026.acl-srw.125.pdf and arXiv 2603.09403
- Hu et al. 2025: arXiv 2502.12052
- PPI++: https://arxiv.org/abs/2311.01453. The journal venue was not found.

**Local commands actually executed:**

- `pdfinfo` and `pdftotext -layout` on `paper/build/main.pdf`: 20 pages.
- Visual read of pp. 1–20.
- `python -I` scratch scripts on `results/e1/{rsyn,rhum}.csv`: MC variants, LOFO and leave-one-config (§7.2).
- `results/phase2/ppi_unified_all.csv`: RMSE reductions.
- `results/revised_x/x1_noise_injection_r200.csv`: injection deltas at p = 0.6.
- `results/revised_x/x8_table17_api_ppi.csv`: Gemma coverage.
- `results/e2/intersection_mc.csv`: MC_inter.
- grep for markers, internal codes and names in the PDF text and `paper/sections`.

**Not executed:** no generation, scoring or bootstrap re-runs; RoSE and CUS-QA per-configuration data; Tables 14–16 and 22 beyond spot checks; the full bibliography check; a diff of the template against the official ACL style.

**Heuristics vs requirements.** Severity, priorities, R1–R3 roles and conditional scores are internal workflow aids, not ACL policy.
