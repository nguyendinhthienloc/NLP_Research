# Can repeated answers change which metric wins?

**Research recommendation · 16 December 2026 · exploratory, pending human review**

Build a **decision audit** first. A rule that merges duplicate answers and skips ambiguous pairs is too incremental to carry an ACL methods paper on its own. A stronger paper would test when label uncertainty changes the metric people choose, show how to find the decisive comparisons, and measure whether a small amount of human review improves that decision.

The [prototype](../scripts/audit_partial_orders.py) is a deterministic algorithm. It has no learned parameters and requires no model calls. It takes generated answers, requested levels and existing metric scores. It reports which conclusions survive alternative label choices. A trained model for semantic equivalence would be an optional, separately evaluated component. The audit cannot infer the correct severity of an answer from duplicate strings.

## Closest work and what remains open

This is a targeted literature search across ACL Anthology, arXiv, proceedings and primary papers on synthetic metric validation, partial rankings, abstention, weak supervision and voting. It does not establish priority.

| Research line | What reviewers can already point to | What to contribute |
|---|---|---|
| Synthetic validation | [Eigler et al.](https://aclanthology.org/2026.acl-srw.125/) compare synthetic and human-derived metric rankings. [DHP](https://aclanthology.org/2025.findings-naacl.451/) tests hierarchical discernment. [Gharsallah et al.](https://arxiv.org/abs/2609.15561) use graded factual degradation. | Measure which requested contrasts survive generation and when losing them matters for downstream metric choice. |
| Local comparisons | [Hu et al., §3.2](https://aclanthology.org/2025.acl-long.1327.pdf#page=4) compare same-source outputs. [Deutsch et al.](https://aclanthology.org/2023.emnlp-main.798/) explicitly evaluate ties. [Deviyani and Diaz](https://aclanthology.org/2025.findings-naacl.276/) study context-specific metric accuracy. | Distinguish an impossible strict contrast, an unknown preference, a human tie and a metric tie. Compare against same-source accuracy with identical pair weights. |
| Partial orders | [Cheng et al.](https://en.cs.uni-paderborn.de/fileadmin-eim/informatik/fg/is/Publications/cheng_764.pdf) evaluate abstention through correctness and completeness. [Rising](https://arxiv.org/abs/2107.03459) connects intervals to compatible rankings. [RESCUE](https://arxiv.org/abs/2311.09136) applies partial ordering to response generation. | A duplicate's observed levels form a discrete set. Keeping that set can exclude orders allowed by a simple interval representation. Measure the practical difference. |
| Robust winners | [Xia and Conitzer](https://arxiv.org/abs/1401.3876) study possible and necessary winners. [Lu and Boutilier](https://www.ijcai.org/Abstract/11/058) develop minimax regret and targeted preference queries. [Carterette et al.](https://ciir.cs.umass.edu/pubfiles/ir-475.pdf) select judgments to rank retrieval systems efficiently. | Derive the bounds for this particular scoring rule, then test whether decisive questions save actual human effort over random review. |
| Evaluation with uncertain labels | [Polo et al.](https://proceedings.neurips.cc/paper_files/paper/2024/hash/f4c6bec746b0aeca8c2cd15096f1ad1f-Abstract-Conference.html) bound performance under weak supervision. [Fernández-Barrios et al., preprint](https://arxiv.org/abs/2611.01712) certify F1 comparisons under missing labels. [Gordienko et al.](https://arxiv.org/abs/2605.23628) quantify leaderboard robustness to benchmark-specific training. | Explicitly separate uncertainty about which duplicate label to retain from errors in the severity ordering of distinct language outputs. Test both against blinded readers. |

I found no direct match for this complete application. The mathematical ingredients have strong precedents. The most defensible novelty claim is empirical and specific to synthetic NLG meta-evaluation.

## What the prototype computes

**Unit.** Work separately within a fixed source, model and prompt. Pooling across sources or prompts would mix different questions. Group identical answers and retain their observed requested levels. Keep near-duplicates separate. A change from “before” to “after” can reverse meaning.

**Example.** In [MOCHA source 531](../results/e1/examples.md), the level sets are {0,1,2}, {3,4} and {5}. Every choice of one observed level per answer gives the same ordering. This example loses distinct comparisons but creates no ambiguity about relative order. In a constructed case with A at {0,3}, B at {1} and C at {2}, B precedes C. A could come first or last. The partial order also allows B–A–C, which no observed choice can produce.

**Two assumptions to test.**

1. **Observed choices.** Keep one of each answer's observed levels and enumerate distinct resulting orders. This is a sensitivity analysis over deduplication policies. The correct severity might be absent from the set.
2. **Interval order.** Require A before B only if max(levels of A) < min(levels of B). Enumerate every strict order respecting those constraints. The rule is transitive. Overlap means unresolved. These intervals describe requests and have no statistical coverage interpretation.

**Scoring.** For each candidate order, score each metric on all unordered pairs of distinct answers. Give 1 for agreement, 0 for reversal and 0.5 for equal metric scores. Average within reference, then equally across references with at least two distinct answers. An unresolved pair receives each permitted orientation in turn. A known human tie needs its own evaluation rule. References with a single answer contribute no contrast and are counted separately.

**Decision.** Let $s_{ik}(o)$ denote the score for metric $k$ under order $o$ on reference $i$. For each rival $j$, compute

$$
L_{kj}=\frac{1}{N}\sum_i\min_{o\in O_i}\left[s_{ik}(o)-s_{ij}(o)\right].
$$

Both metrics face the **same** order. The minimum separates across sources because choices are independent across references and the score is additive. If every $L_{kj}\ge 0$, metric $k$ is at least tied for best under every permitted completion. Otherwise report the largest possible loss $R_k=\max_j(-L_{kj})$, including the zero self-comparison. Choosing the smallest $R_k$ minimizes worst-case loss. Report abstention when the loss exceeds a tolerance set before evaluation. This calculation does not bound pooled Spearman or MC, whose ranks couple sources.

**Stress test.** Permit any strict quality order on up to $b$ additional references. For each rival, order free answers by its scores, breaking its ties against the incumbent. This gives the worst possible pairwise margin because it hurts the incumbent on every pair where the metrics differ. Sort the per-reference margin losses largest first. The smallest prefix that makes any rival strictly better gives the minimum number of extra unrestricted references. This adapts [margin-of-victory reasoning](https://econcs.seas.harvard.edu/sites/g/files/omnuum6346/files/econcs/files/xia_ec12.pdf). A whole reference can change many pair directions. This is an adversarial scenario, not a count of observed mistakes.

## MOCHA feasibility check

Run `python -B scripts/audit_partial_orders.py` with the E1 cache. [Saved results](../results/revision/partial_order_mocha_pilot.csv) cover all 28 configurations on 1,436 validation references per setting. Both G1 checks passed. The pilot uses no human judgments for selection. It reuses a development set already analyzed extensively by the team.

| Model | Prompt | References with duplicates | References with multiple orders | Best under every interval completion, ties allowed | Extra free references to defeat minimax choice |
|---|---|---:|---:|---|---:|
| Scout | Few-shot | 592 | 59 | None | 0 |
| Scout | Zero-shot | 605 | 40 | None | 0 |
| Llama 3.3 | Few-shot | 255 | 20 | BLEURT-large | 32 |
| Llama 3.3 | Zero-shot | 288 | 17 | BLEURT-large | 1 |
| Qwen 3 | Few-shot | 858 | 127 | BLEURT-large | 17 |
| Qwen 3 | Zero-shot | 844 | 142 | BLEURT-large | 7 |

Three results should shape the project.

- Qwen zero-shot has 844 affected references, yet only 174 of 15,219 distinct-answer pairs lack a fixed direction. Seven references collapse to one answer. Report lost pairs as well as ambiguity among retained pairs.
- The two order sets gave the same robust winners and minimax choices throughout. In both Scout settings no metric always wins, but the worst loss for the minimax choice is below 0.002 on a 0–1 accuracy scale. A top-rank change can be practically small.
- The raw all-pairs winner and minimax choice differ only on Scout few-shot. Deduplication also changes pair weights. An ablation must isolate that effect. This pilot provides no evidence of improved human alignment.

## How to evaluate the next version

1. **Keep the test independent.** Treat MOCHA validation as development. Lock hypotheses, decision tolerance, splits, tie handling, exclusions and analysis before inspecting a fresh human-rated split. Keep every occurrence of a source in one split across prompts and models. Verify release and scorer parity first. The [RoSE discrepancy](../notes/Astra_review_v1_2026-12-16.md) remains unresolved. Use a second perturbation protocol or task to test transfer.
2. **Collect two kinds of evidence.** For synthetic pairs, show independent readers the source, question, reference and randomized outputs with model, level and score hidden. Ask which answer better satisfies a task-specific rubric. Allow equally good, incomparable and insufficient evidence. Separately use held-out ratings of real outputs to assess the quality of selected metrics. The existing X10 near-duplicate sample answers only the equivalence question.
3. **Avoid evaluating only hard examples.** Draw a probability sample of distinct pairs from both collision-free and affected references, including fixed and unresolved comparisons. Oversample uncertain and high-impact cases for diagnosis, record inclusion probabilities, and weight prevalence estimates accordingly. Use independent double annotation, report agreement and disagreement by stratum, and keep an untouched evaluation sample outside the query budget. Pilot variance at the source level before choosing sample size.
4. **Compare fairly.** Include pooled MC for context. For selecting a metric use pooled synthetic correlation, Strat-MC, row-drop, keep-low/high, median level, raw pairwise, equal-weight distinct pairs, fixed-pairs-only, both completion sets and minimax selection. Include a source-matched pairwise baseline from [the existing code](../src/mcaudit/estimators.py). Repeat with equal metric-family representation. Compare abstaining methods at matched coverage.
5. **Measure usefulness.** Primary outcome is the held-out human correlation gap between the best metric in the fixed suite and the selected metric. Report paired differences against baselines with source-cluster bootstrap intervals, redoing selection in each resample. Also report judged accuracy and coverage of fixed pairs, unsupported strict preferences, tie rate, reversals, annotation time, and gap versus budget. Keep human targets fixed across methods. Report each generator and prompt, including inconclusive cases.
6. **Test targeted review.** Choose an incumbent and its worst rival. Ask about unresolved comparisons where the metrics disagree and either answer would most reduce worst-case loss. Also sample supposedly fixed comparisons to catch shared semantic errors. Compare with random, uncertainty-only and duplicate-count sampling at equal cost. A human contradiction should trigger review of the order constraints. Simply deleting every incompatible completion could leave an empty set. Preserve raw data and log overrides.

**Decision for the paper.** Promote this to a method contribution only if it improves independently evaluated decisions or reaches comparable quality with less annotation, including on a second setting. If the main result remains that high collision prevalence can coexist with stable decisions, write the analysis paper around that distinction. A semantic model is worth adding only if blinded evidence shows that errors among distinct answers dominate and the model improves on cheap baselines.
