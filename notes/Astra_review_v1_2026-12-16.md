# Astra review · v1 · 16 December 2026

**Internal ACL-style review. Major revision.** My confidence is high in the MOCHA audit and lower in the claimed benefit of changing the scoring rule. The paper asks a useful question for anyone building a test without fresh human judgments. The strongest result holds the answers fixed and changes which label survives. Lead with that comparison. A credible analysis paper can report that no single scoring rule wins.

See the [team tasks](../TODO.md), [proposed introduction](../docs/motivation-draft.tex) and [partial-order study](../docs/partial-order-research.md). This review covers the active manuscript at `2f2ba51`, the appendix, generated tables, analysis code, cached scores and selected primary sources. It does not certify every citation, license or model run.

## Revision checklist

Resolve the evidence gaps before spending money on generation. The [repair proposal](../docs/repair-pipeline.md) came after this review. The team has yet to decide whether to replace calibration in the main text.

### First, resolve the evidence gaps

- [ ] **Reconcile RoSE before leading with a ranking change.** For Llama 3.3 few-shot, the BLEU-4 correlation is 0.303 here versus 0.209 in [Eigler et al., Table 6](https://aclanthology.org/2026.acl-srw.125.pdf#page=10). Check the release, tokenizers and scoring code for all six settings. Separate the 12 lexical configurations from the original 28.
- [ ] **State exactly what a collision proves.** Identical answers defeat a strict ordering. Report affected references, tied pairs and minimum conflicting rows separately. Show the MOCHA keep-low versus keep-high result. Label the 50/50 copy direction as assumed.
- [ ] **Make the comparisons fair.** Use unweighted Strat-MC consistently in Tables 2 and J. Keep weighted results separate. Retain the protocol bootstrap and add a shared-source check. Report paired intervals and how often each metric wins.
- [ ] **Test the practical decision.** On held-out sources, measure how far the selected metric falls below the human-best metric. Compare pooling, Strat-MC and same-source pairwise accuracy across every setting. Report ties, losses and uncertainty. Keep the recommendation conditional if results are mixed.
- [ ] **Grade the original hypotheses first.** H1 remains unestablished under its planned test, H2 failed the all-six rule, and H3 missed its shared-subset threshold. Give dates, deviations and inconclusive cases. Separate exploratory results from these tests.

### Then sharpen the paper

- [ ] **Lead with the Figure 1 answer.** Explain who needs MC, what can be checked without human ratings, and how this audit extends prior grouping and local-comparison work. Say “three models with two prompts each.” Scope the title and abstract to synthetic metric validation.
- [ ] **Finish the blinded human check.** Report agreement, disagreements and language coverage. Near-duplicate equivalence alone cannot establish severity order. Add randomly sampled distinct pairs with context if claiming semantic validity.
- [ ] **Decide whether §7 earns main-text space.** Compare ranking recovery on common valid items as well as RMSE. Otherwise move calibration to the appendix, retaining H1 and undercoverage. It estimates human correlations on real outputs and cannot repair synthetic labels.
- [ ] **Run a clean submission check.** Reconcile the benchmark count, remove printed outlines and placeholders, generate numerical claims, check licenses and anonymize the archive. Verify that the conclusion fits the [ARR eight-page limit](https://aclrollingreview.org/cfp).

### Detailed paper edits

- [ ] Simulate a known ranking and compare recovery before relying on top-three overlap. Check whether the Czech scores are near the ceiling.
- [ ] Add the per-configuration RoSE scores and explain near-ties. Qualify the claim about narrower ranges when omitting metric families.
- [ ] Describe ICC without causal claims or p-values. Shorten the jitter test to one sentence and frame section 6 as recommendations.
- [ ] Keep the abstract within 200 words and eight numbers. Remove unsupported claims of confirmation and rank reversals.
- [ ] If section 7 stays, export rankings for all five judges with `scripts/run_x8_x9_api_ppi.py`. Report H1 and the coverage shortfall either way.
- [ ] Fix bibliography lookup in `paper/latexmkrc`, check numerical claims in Ethics and remove all draft markers.
- [ ] Check whether any edits from `paper-correctness-pass-2026-12-14` still need owner approval or merging.

## What the checks found

**1. A consequential RoSE discrepancy.** I reproduced the paper's pooled and within-reference scores from its cached tensors for all six settings. I then compared [the configuration-level output](../results/revision/rev2_rose_per_config.csv) with the same twelve lexical rows in [Eigler et al., Table 6](https://aclanthology.org/2026.acl-srw.125.pdf#page=10). Human correlations agree to rounding. In 67 of 72 synthetic cells the absolute difference exceeds 0.001. Llama 3.3 few-shot BLEU-4 differs by 0.094. This discrepancy survives matching the metric list. Its cause remains open.

The [RoSE scorer](../scripts/run_revision_diagnostics.py) implements its own BLEU and chrF, while [MOCHA](../src/mcaudit/metrics.py) uses the evaluation libraries. Pin the [release](https://github.com/eiglerl/meta-judge), compare hashes and per-item scores with the original scorers, and rebuild the cache before interpreting ranks. Separately, the original Table 1 reports RoSE Qwen zero-shot MC of 0.675 over its broad suite. Our 0.091 is specific to a smaller suite and scoring implementation. The change to 0.825 holds our local scores fixed. If unresolved, describe it as a local sensitivity result and take it out of the headline.

**2. A cleaner MOCHA contribution.** Independent ranks from cached scores reproduce all six pooled and row-drop values and pass [G1](../results/e1/summary.md). For Qwen zero-shot, [keep-low and keep-high](../results/revision/extra_rowdrop_variants.csv) each retain 7,182 rows with identical texts, yet MC is 0.611 versus 0.867. Neither choice establishes the correct labels. Row-drop also changes reference weights and [removes every row of 34 references](../results/revision/extra_rowdrop_coverage.csv).

For a repeated string at *m* distinct levels, there are *m(m−1)/2* indistinguishable pairs. Under a unique true level, at least *m−1* rows are mislabeled. These counts answer different questions. The MOCHA prompt allows meaning preservation at both initial levels, so a strict ranking can fail even if both instructions are satisfied. Show the [27 endpoint collisions](../results/e1/collision_pairs.csv) for Qwen zero-shot separately. RoSE instead targets recall of atomic facts. Document the task-specific rubrics in the appendix.

**3. Which metric would a practitioner choose?** I joined the [X6 winners](../results/revised_x/x6_decision_stability.csv) to their pooled human correlations. The gap is the highest human correlation in the suite minus that of the selected configuration. Smaller is better. These descriptive, in-sample results use the current caches. RoSE remains provisional.

| Model and prompt | MOCHA pooled | MOCHA stratified | RoSE pooled | RoSE stratified |
|---|---:|---:|---:|---:|
| Scout few-shot | 0 | 0 | 0.0105 | 0.0145 |
| Scout zero-shot | 0.0476 | 0.0033 | 0.0105 | 0.0145 |
| Llama 3.3 few-shot | 0 | 0 | 0.0145 | 0.0145 |
| Llama 3.3 zero-shot | 0 | 0 | 0.0034 | 0.1055 |
| Qwen few-shot | 0 | 0 | 0.0034 | 0.0034 |
| Qwen zero-shot | 0 | 0 | 0.1284 | 0.0105 |

Reproduce with `python scripts/review_metric_selection.py`. Qwen zero-shot and Llama 3.3 zero-shot move in opposite directions on RoSE. The apparent top stratified generator leads the runner-up by only 0.007 MC. For a new exploratory test, split by source, select the metric on synthetic training sources, then evaluate its gap on held-out human outputs. Fix the human target and tie rule in advance. Rotate folds, keep all prompts, and resample whole sources across methods. Distinguish choosing a metric by its synthetic correlation from choosing a generator by MC.

## Where methods and reporting diverge

| Location | Reviewer concern and remedy |
|---|---|
| §§3–5, Tables 2 and J | Czech and Table J use reliability weighting. For MOCHA Qwen zero-shot with pooled human scores, [X5](../results/revised_x/x5_matched_estimand.csv) gives 0.698 unweighted and 0.615 weighted. Use the existing unweighted X5 columns. Compute the missing Czech comparison. |
| §3.3 and Table K | All 1,436 MOCHA question, context and reference triples match across sides. [The bootstrap](../scripts/run_revision_diagnostics.py) pairs methods but draws the two sides independently as planned. Add a shared-source sensitivity check after aligning IDs. [RoSE family resampling](../scripts/run_revision_extra.py) fixes human correlations and excludes single-family draws. With only three families, present this as sensitivity. |
| §§4–5 | [Mixed injection](../scripts/run_revision_diagnostics.py) uses a coin flip. The observed duplicate groups reveal no copy direction. Score jitter cannot establish text similarity. File means confound length with dataset and language. Keep the ICC analysis descriptive because configurations recur. State that separate monotone maps *can* change pooled ranks. |
| [Protocol](../docs/protocol.md) and [Table A](../paper/tables/tabA-h123-audit.tex) | H1 substitutes SummEval for RoSE. The audit counts RMSE and coverage wins without implementing the specified paired test with Holm correction. H2 has one different, two equivalent and three inconclusive results. H3 fails the shared-subset test in all settings. Its code checks only positive bands, takes the absolute value after the median and omits the weighting clause. Report the original criteria and dated departures. |
| §7 | [X8](../scripts/run_x8_x9_api_ppi.py) drops invalid parses separately by judge and uses 28 MOCHA targets versus 24 in the full-pool proxy analysis. Report common-item sensitivity. [The simulator](../src/mcaudit/ppi_meta.py) already computes ranking agreement. Export it. At budget 100, [matched MOCHA results](../results/revised_x/x8_table17_api_ppi.csv) also contradict an unrestricted claim that untuned PPI always loses. |

## Novelty and citation edits

- [Eigler et al.](https://aclanthology.org/2026.acl-srw.125.pdf) already discuss overlapping damage levels, a tokenizer artifact and the human evidence needed to calculate MC. Credit these qualifications. Only the text checks and synthetic ranking can run without a human target. The new evidence concerns repeated texts and downstream decision sensitivity.
- [Gao et al.](https://aclanthology.org/2025.naacl-long.111/) already study item-level aggregation and find global Pearson competitive on their criteria. [Hu et al., §3.2](https://aclanthology.org/2025.acl-long.1327.pdf#page=4) evaluate same-source comparisons. [DiIanni and Deutsch](https://aclanthology.org/2025.emnlp-main.1273/) use within-segment differences. Credit the statistical precedent. Explain what changes when the ordering comes from requested damage.
- [DHP](https://aclanthology.org/2025.findings-naacl.451/) tests hierarchical discernment. [DEMETR](https://aclanthology.org/2022.emnlp-main.649/) manually checks edits. Describe each safeguard individually. The [comparison audit](../scripts/recompute_unified_tables.py) checks any repeated variant in DHP and any repeated target in Dual-Perspective Global, including possible same-rating repeats. Label these duplicate screens and report comparable denominators.
- [Gao, Sicilia and Shi](https://aclanthology.org/2026.emnlp-main.827/) study annotation savings for system comparisons. This paper targets metric–human Spearman correlations. [Dorner et al.](https://arxiv.org/abs/2410.13341) do not establish a coverage guarantee or a numerical ceiling for this particular clipped estimator.

**Writing and release.** Count six named benchmarks in §3.2 and identify SEAHORSE as historical H1 evidence. Shorten the abstract to the decision, the controlled label comparison, and the limits of generalization. All 45 cited keys in the original build resolve. Replace blanket verification claims with a record of checks, confirm redistribution rights for each data asset, and exclude named annotation sheets and keys from the anonymous package.
