# C3 · Repair by correction

**Can a reader fix a hidden error using only the passage?** We test this by giving two readers different versions of the same answer. Neither sees the other version, the reference answer or the requested damage level.

The pilot uses human readers. The proposed pipeline gives each version to an independent LLM in a separate session. Dashed boxes show the evaluation steps still to come.

```mermaid
flowchart TD
    A["Question, passage and generated answers"] --> B{"Same answer at two levels?"}
    B -->|No| C["Leave unchanged<br/>Sample for hidden errors later"]
    B -->|Yes| D["Keep one copy<br/>Edit a short phrase in the other"]
    D -->|No suitable edit| U["Record as unresolved"]
    D -->|Edit available| E["Hide labels and separate versions<br/>Readers now · independent LLM planned"]
    E --> F["Check the original alone"]
    E --> G["Check the edited answer alone"]
    F --> H{"Original kept and edit reversed<br/>with quotes from the passage?"}
    G --> H
    H -->|No or unclear| U
    H -->|Yes| I["Keep a candidate pair for independent review"]
    I --> J{"Evidence supports the correction<br/>and readers confirm the order?"}
    J -->|No or unclear| U
    J -->|Yes| K["Use the pair to compare metrics"]
    K --> L["Check the chosen metric against fresh human ratings"]
    U --> M["Count all attempts, including failures"]
    K --> M
    classDef future fill:#fff4dc,stroke:#a06816,color:#563708,stroke-dasharray: 5 3
    class C,J,K,L future
```

| Stage | Working today | Still to build or test |
|---|---|---|
| Find and edit | Python finds exact repeats and borrows a word or phrase from a saved answer. | Detect equivalent paraphrases and generate a targeted factual edit when the cache has no candidate. |
| Verify | Two private forms collect independent corrections. Python checks that each quote appears in the passage and compares the corrected text with the original. | Run an independent LLM on each version in isolation. Measure how often it accepts a bad edit or changes a correct answer. |
| Evaluate | The pilot records proposals and skipped attempts. | Have independent readers check a sample, then test whether the repaired benchmark helps choose better metrics. |

**Why both versions matter.** If a reader keeps “retrieve the disc” because it means the same thing as “retrieve the frisbee,” changing the word failed to create a useful comparison. If the reader changes the original too, the original may already be wrong. Both cases need review.

The [earlier 36-pair exercise and practice demo](../notes/repair-pilots.md) use different examples and are separate from this test.

## How the method fits the paper

**Can a benchmark builder turn a failed comparison into a test that helps choose a metric?** The key evidence is whether an independent reader can undo the intended factual edit without access to the original answer. A difference in wording alone is cheap to produce.

| Part of the paper | Question | Evidence |
|---|---|---|
| 1. Diagnose | Which requested distinctions are impossible? | The same question and identical answer receive different labels. |
| 2. Explain | How can the benchmark still look good? | Keep the texts fixed and vary which label survives. Use aggregation as a sensitivity check. |
| 3. Repair | Can a reader independently recover the intended difference, and does the repaired test help select a metric? | Blind correction, independent pair judgments and evaluation against fresh human ratings. All three still need evidence. |

The current calibration section addresses estimating correlations on a different pool of real answers. If repair works, move calibration and its negative results to the appendix. If it fails, report the failure as a boundary of the audit. Keep the Colab judge results as evidence about how often a judge ties answers that people distinguish.

## Run the 22-question development test

Run `python -B scripts/repair_by_correction.py` with the E1 and X7 caches. Use `python -B scripts/test_repair_pilot.py` to check the generated files. The [prototype](../scripts/repair_by_correction.py) runs locally without model calls. Keep everything in `build/repair-correction/` private. Each reader should open only their assigned HTML file.

1. **Propose a contrast.** For a repeated answer, borrow a substitution from another answer by the same model for the same question under its other prompt. First try one word supported by both the passage and reference. If that fails, try changing up to three words, keeping some surrounding text fixed and requiring partial overlap with the passage or reference. Record the donor and original labels for audit. The resulting candidate has no verified severity label.
2. **Check each version separately.** Give one person `editor-1.html` and the other `editor-2.html`. For each question one sees the unchanged answer, the other the edited answer. Roles vary and the order is shuffled. They see neither the reference nor the edit. Each can keep, correct or flag uncertainty. Keeping or correcting requires an exact source quote.
3. **Check the correction.** Download both files and run `python -B scripts/repair_by_correction.py --score first.json second.json`. The automatic check requires the original to be kept and the edited answer to be corrected back to the original, ignoring case and whitespace. This conservative rule can miss valid paraphrases. A literal quote alone cannot establish entailment. An independent reviewer must inspect the evidence and judge the direction before treating a pair as valid.
4. **Keep failures visible.** Report how many sources and comparisons were attempted, skipped, reviewed and confirmed. A confirmed pair supports only a local comparison. Never join the pairs into a six-level scale or choose edits with a metric under test.

**Feasibility so far.** On 104 MOCHA validation sources outside the earlier exercises, the strict rule proposed three edits on a single passage. The short-span fallback added 32 proposals. Of 212 repeated adjacent comparisons, 177 remained unresolved. Selecting one per distinct question and passage yielded 22 cases for review. The [six-setting counts](../results/revision/repair_correction_counts.csv) measure proposal coverage. These hand-designed rules were developed on this split. No editor responses have been collected.

## What would earn section 7?

Freeze the method before using new sources. Compare dropping failures, random retry, verification alone, editing alone and editing with blind correction under the same total budget, including verification time. Include meaning-preserving rewrites and already distinct answers to measure false alarms. Use separate people for final pair judgments. For all arms, report verified comparisons per 100 attempts, ties, abstentions, costs and paired uncertainty by source.

For the decisive test, let each benchmark choose a metric from the same fixed list. On separate human-rated outputs, measure how far that choice falls below the best available metric. Claim a benefit to metric choice only if this gap improves against cheap alternatives. A gain in verified pairs alone supports a narrower benchmark-quality claim.

**Novelty boundary.** [Alberti et al.](https://aclanthology.org/P19-1620/) already filter generated QA data by round-trip consistency, and [Thorne and Vlachos](https://aclanthology.org/2021.acl-long.256/) study evidence-based factual correction. The proposed research question is whether recovering a hidden edit while preserving an unchanged control predicts the usefulness of a synthetic comparison for metric selection. Priority remains unverified.

## Related work on comparison design

[Eigler et al.](https://aclanthology.org/2026.acl-srw.125/) request graded rewrites. [Hu et al., §4.3](https://aclanthology.org/2025.acl-long.1327.pdf#page=6) construct quality sequences through successive error insertion. [Deutsch et al.](https://aclanthology.org/2023.emnlp-main.798/) show why ties matter. Our proposed question is whether a pipeline can tell when rewriting a failed comparison restores a human-visible difference and when the proposed contrast should be dropped. Priority remains unverified.
