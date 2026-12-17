# Does rewriting a duplicate restore a useful test?

## Offline pilot · MOCHA validation

**Start here.** Run `python -B scripts/repair_pilot.py` with the E1 and X7 caches, then `python -B scripts/test_repair_pilot.py`. The [pilot](../scripts/repair_pilot.py) needs pandas, SciPy, NumPy and a Parquet reader. It does not call any model. The original X7 sample comes from `data/interim/x7_matched_500/mocha_500.parquet`.

1. The pilot checks five Colab judges against human scores for their original answers. It keeps any question or passage seen in that sample, the demo or the X10 sample out of this comparison.
2. For each repeated pair, keep the first answer and try the next level from the same model's other prompt. Compare this with replacing both answers from that prompt. If the answers still match, record the failed attempt. Neither approach establishes which answer is better.
3. Open `build/repair-pilot/reader-1.html` and `reader-2.html` separately, one per reader. Review independently. Each reader sees the same 36 pairs in shuffled order with randomized sides. Read the passage, compare accuracy and completeness, and choose A, B, equal quality or cannot tell. Download the JSON before closing. Keep the entire folder private, especially `private-key.json`. Anyone with the source data and seed can reconstruct the key.
4. Run `python -B scripts/repair_pilot.py --score first.json second.json` with the two downloaded files. The script reverses the shuffles and reports exact agreement, confirmed directions, reversals, ties, unclear cases and disagreements. Keep `votes.csv` local. Separate this exercise from X10 and the protocol's external human evaluation.

**Interpretation.** Each arm has two pairs per generator and prompt setting. The replacement arms sample different sources from cases where both methods produce distinct options. The third arm contains already distinct original pairs. This small, balanced exercise checks the review procedure. It cannot estimate population success or the effect of a targeted rewrite. See the [numerical follow-up](../notes/Astra_review_v2_2026-12-17.md) for counts. Before a larger study, agree on the rubric, consent, cost and independent evaluation sample.

The script saves aggregate [judge comparisons](../results/revision/repair_judges.csv) and [candidate counts](../results/revision/repair_availability.csv) in the repository. Only the private build directory contains cards, keys and individual votes.

## Practice demo with feedback

Run `python -B scripts/build_repair_demo.py` from the repository root with the E1 cache. Open `build/repair-demo/index.html` locally. It works offline. Keep this file private because it embeds benchmark text. The Python builder and HTML template contain no benchmark excerpts.

The team is considering [targeted repair](plan.md#decision-log) for section 7. The demo below only finds alternative pairs in saved answers.

## What you can try

1. Read the question, passage and reference. Pick the better answer, equal quality, or cannot tell.
2. Reveal the requested order and whether the pair is original or a proposed replacement.
3. Download the practice judgments as JSON before refreshing. The deck includes feedback, so use it for design discussions only. Keep it separate from X10.

## What the code does

It checks neighboring levels within each source, model and prompt. If both answers are identical, the pipeline looks for a different pair at the same two levels in the other prompt setting of that model. When that fails, it tries the other models in a fixed order. It replaces **both** answers together and records their origin. It never consults the metrics being evaluated. The first different pair is a candidate for review. If all candidates fail, the pair stays unresolved.

The unit is one comparison. Independently replacing neighboring pairs can assign different answers to a shared level. Do not concatenate them into a repaired six-level benchmark.

## Feasibility on existing outputs

The script writes counts to `build/repair-demo/counts.csv` locally. They cover 43,080 adjacent comparisons over six settings. Of 4,427 identical pairs, 2,761 had a different pair available from the same model under another prompt, 1,654 required a different model, and 12 stayed unresolved. Counts span repeated sources. They measure availability of different strings only.

## Where a paper could contribute

[Eigler et al.](https://aclanthology.org/2026.acl-srw.125/) request graded rewrites. [Hu et al., §4.3](https://aclanthology.org/2025.acl-long.1327.pdf#page=6) construct quality sequences through successive error insertion. [Deutsch et al.](https://aclanthology.org/2023.emnlp-main.798/) show why ties matter. Our proposed question is whether a pipeline can tell when rewriting a failed comparison restores a human-visible difference and when the proposed contrast should be dropped. Priority remains unverified.

**Next experiment.** Compare the original, a cosmetic rewrite that preserves meaning, a different-wording retry, and a targeted edit. For each targeted edit require a source quote, the particular fact being changed and an explanation of the expected error. A separate reviewer sees the passage and randomized answers without those hints and tries to identify the error. If the question cannot support the requested difference, let the pipeline abstain.

- Use unseen sources, randomize answer order and hide model, condition and expected direction. Collect independent human judgments without immediate feedback. Separate equally good answers from incomparable or unclear pairs.
- Start with same-model retries. Analyze other-model substitutions separately to expose style effects. Match the generation budget and report unresolved cases. Include already distinct pairs to estimate hidden failures.
- Count independently confirmed contrasts per 100 original attempts, including failures. Report accuracy among accepted pairs, coverage, cost, and whether selected metrics better match held-out human judgments. Compare against dropping duplicates and random retries. Never select replacements with the metric being tested.
- A useful negative result would be a large decrease in visible duplicates alongside little improvement in human-confirmed comparisons. The existing demo cannot establish either semantic improvement or ACL novelty.
