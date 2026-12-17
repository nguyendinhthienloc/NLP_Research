# Astra review · v2 · 17 December 2026

**Numerical follow-up to [v1](Astra_review_v1_2026-12-16.md).** The saved MOCHA judge correlations and local RoSE calculations reproduce. The external RoSE comparison remains unresolved. These checks give no evidence of fabrication. They cover specific results, not every claim or the provenance of every run.

## Follow-up · original code on CPU

The [upstream rerun](../results/revision/rose_upstream.csv) used the [authors' code at b320b0b](https://github.com/eiglerl/meta-judge/tree/b320b0ba822d2ad4f3105d8c612a6ccc488e6fb5/src/metrics), matching Git blobs for both archives and all three pinned Evaluate module hashes. The [runner](../scripts/rose_upstream.py) calls their dataset loader, lexical scorers, batch evaluator and correlation function. It disables CUDA and substitutes empty imports for three unused neural packages. It negates the raw damage correlation to follow Equation 2. The authors' 28-configuration meta-correlation requires additional metrics and was outside this check.

Across all six settings, the 72 upstream correlations agree with the saved library rerun within 0.00000000005. **66 still differ from Table 6 by more than 0.001.** Llama 3.3 few-shot BLEU-4 is 0.276 versus 0.209 published. No prediction word-count limit reproduced all four ROUGE values even within a single setting. The exact paper-time inputs and invocation remain unknown. Use the RoSE comparison to show sensitivity to aggregation on the release. Avoid an exact replication claim or a universal winner. This issue does not affect the separate MOCHA comparisons below.

To rerun, use the E1 Evaluate cache, the existing comparison CSV and a clean upstream checkout under `build/rose-original` at the linked revision. From the project root, run `envs/eval-torch/.venv/Scripts/python.exe -B scripts/rose_upstream.py`. Use `--smoke` to check dependencies or `--summarize` to reuse completed CPU outputs.

## Why the MOCHA numbers differ

For Qwen3-30B zero-shot, the [row analysis](../results/revision/extra_rowdrop_variants.csv), [reference analysis](../results/e1/mc.csv) and [intersection analysis](../results/e2/intersection_mc.csv) answer different questions.

| What is retained | MC |
|---|---:|
| All answers | 0.872 |
| Only rows whose text does not repeat within that source and setting | 0.632 |
| Only whole sources with no repeats in this setting | 0.541 |
| Only whole sources with no repeats in any of the six settings | 0.508 |

Likewise, [X5](../results/revised_x/x5_matched_estimand.csv) gives 0.698 for unweighted and 0.615 for reliability-weighted stratification with the same pooled human target. Label these methods separately. The issue is easy to miss if captions just say “filtered” or “stratified.”

## Earlier scorer comparison

The [offline check](../scripts/check_rose_scores.py) rebuilt 12 configurations across six settings from the 18,000 released CNNDM test rows. All 72 pooled and 72 within-reference correlations matched the [saved calculations](../results/revision/rev2_rose_per_config.csv) within 1e-10. All three damage-label fields agreed. The released human correlations matched [Eigler et al., Table 6](https://aclanthology.org/2026.acl-srw.125.pdf#page=10) to rounding.

The synthetic columns still differ from Table 6 by more than 0.001 in 67 of 72 cells. Replacing the local lexical scorers with cached Evaluate BLEU, SacreBLEU chrF and rouge-score leaves 66 such differences. For Llama 3.3 few-shot BLEU-4, the [three values](../results/revision/rose_scorer_check.csv) are 0.303 local, 0.276 library and 0.209 published. The alternate libraries are a sensitivity check. Exact upstream scoring and file parity are unverified.

| Generator | Local pooled → stratified | Library pooled → stratified |
|---|---:|---:|
| Llama 4 Scout few-shot | 0.937 → 0.790 | 0.916 → 0.902 |
| Llama 4 Scout zero-shot | 0.888 → 0.930 | 0.930 → 0.930 |
| Llama 3.3 few-shot | 0.762 → 0.559 | 0.832 → 0.755 |
| Llama 3.3 zero-shot | 0.580 → 0.483 | 0.706 → 0.664 |
| Qwen3-30B few-shot | 0.476 → 0.937 | 0.643 → 0.937 |
| Qwen3-30B zero-shot | 0.091 → 0.825 | 0.245 → 0.860 |

**Recommendation for §5 and the abstract.** The Qwen zero-shot increase persists under both scorers. The leading pooled setting changes from Scout few-shot to Scout zero-shot. Keep the direction as a local sensitivity result, specify the suite and avoid a general winner claim. The original confidence intervals do not apply to the new library run. Obtain the exact upstream generation files, exclusions, scorer versions and per-item scores before claiming replication. The local correlations archive contains no matching generated RoSE CNNDM test files.

To reproduce, use Python with PyMuPDF for the first command and the project environment with the cached E1 BLEU module for the second.

```powershell
python -B scripts/check_rose_scores.py --extract-table
envs/eval-torch/.venv/Scripts/python.exe -B scripts/check_rose_scores.py
```

## How useful are the Colab judges for repair?

All five [X7](../results/revised_x/x7_table15_matched500.csv) human correlations and valid counts reproduce after joining by item ID. Among 500 answers for 433 questions, 70 pairs share a question. Human scores tie on 18. The remaining 52 comparisons give this descriptive check. Some pairs share an answer.

| Judge | Correct direction | Judge tie | Reversed | Missing |
|---|---:|---:|---:|---:|
| Qwen2.5-7B | 32 | 15 | 5 | 0 |
| Llama-3.1-8B | 30 | 15 | 6 | 1 |
| Gemma-2-27B | 30 | 19 | 3 | 0 |
| Mistral-Small-24B | 36 | 14 | 2 | 0 |
| GPT-OSS-20B | 29 | 18 | 5 | 0 |

Even the judge with the most correct directions tied 14 times. Keep a human check and an abstention option. These are real answers, so this test cannot certify newly proposed synthetic pairs.

The [pilot](repair-pilots.md) retained 202 development sources after exclusions. Of 536 repeated adjacent pairs, 337 had a different answer available for the next level and 348 had a distinct pair available. In 212 cases, both options existed and differed. These are overlapping counts of available candidates. No reader results exist yet. A useful next test is whether readers can consistently see the intended difference and identify the factual error.
