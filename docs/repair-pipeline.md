# Does rewriting a duplicate restore a useful test?

**Prototype · MOCHA validation · exploratory**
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
