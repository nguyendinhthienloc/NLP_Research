# C3 · Repair by correction

**Pilot status** — The local checker failed simple controls. Keep its decisions out of the benchmark. The [pilot results](#what-happened-when-we-ran-the-checker) explain why.

**Can a verifier fix a hidden error using only the passage?** We give the verifier one answer at a time. It sees the passage and question. It never sees the other answer, the reference, the intended edit, the generator or the damage level.

Python proposes an edit from saved answers. A local language model checks each version in isolation. Independent readers can then test the verifier on the same cases. Dashed boxes show the evaluation still needed.

```mermaid
flowchart TD
    A["Question, passage and generated answers"] --> B{"Same answer at two levels?"}
    B -->|No| C["Leave unchanged<br/>Sample for hidden errors later"]
    B -->|Yes| D["Keep one copy<br/>Edit a short phrase in the other"]
    D -->|No suitable edit| U["Record as unresolved"]
    D -->|Edit available| E["Hide the labels<br/>Start a fresh chat for each version"]
    E --> F["Check the original alone"]
    E --> G["Check the edited answer alone"]
    F --> H{"Original kept and edit reversed<br/>with passage evidence?"}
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
| Verify | A local LLM can keep, correct or abstain. Python checks the sentence number and whether the correction restores the original. | Compare with the private reader forms. Measure unsupported corrections and false alarms on unchanged answers. |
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

## Run the automated pilot

The [runner](../scripts/c3_auto.py) uses MOCHA validation and the E1 and X7 caches. It repeats the exclusions from the manual pilot and keeps the same 22 questions for human comparison. X7 scores apply only to their original answers. The new [verifier](../scripts/c3_verify.py) scores each distinct prompt afresh.

From the project root, use Python with the evaluation environment. The first command needs no model download. Full inference needs PyTorch and Transformers. The pilot uses the pinned [Qwen2.5-1.5B-Instruct snapshot](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/tree/989aa7980e4cf806f80c7fef2b1adb7bc71aa306). If it is absent, download the weights once using the setup block below.

```powershell
$python = 'envs/eval-torch/.venv/Scripts/python.exe'
& $python -B scripts/c3_auto.py --prepare-only
& $python -B scripts/c3_auto.py --device auto --batch-size 4
& $python -B scripts/c3_auto.py --replay
& $python -B scripts/c3_auto.py --device auto --batch-size 4 --check-examples
& $python -B -m unittest discover -s scripts -p 'test_*.py'
```

<details>
<summary>One-time model setup for a new machine</summary>

The model uses about 3.1 GB of disk space. In the evaluation environment with huggingface-hub installed, run the following from the project root.

```powershell
$rev = '989aa7980e4cf806f80c7fef2b1adb7bc71aa306'
envs/eval-torch/.venv/Scripts/huggingface-cli.exe download Qwen/Qwen2.5-1.5B-Instruct --revision $rev --local-dir ".cache/c3/$rev" --include config.json generation_config.json tokenizer_config.json tokenizer.json model.safetensors
```

The runner verifies the weights by SHA-256 and uses local files only. Pass `--device cpu` for a slower CPU run or reduce the batch size if GPU memory is limited.
</details>

### What counts as a pass?

The verifier selects a numbered passage sentence and either keeps or corrects the answer. It can also abstain. A pair passes the automated check only if the original stays unchanged and the other correction restores it exactly, ignoring case and whitespace. Both decisions must cite an existing sentence. A sentence number can be valid even when its contents do not support the answer. A good paraphrase can also fail exact matching. Treat passes as candidates for review.

- **Comparison.** Use the same repeated pairs for both methods. C3 searches up to six levels for a short substitution. The baseline takes the entire next-level answer from the same model's other prompt. Both use the same verifier. This comparison leaves the search budgets unequal.
- **Origin.** Compare the proposed text with the donor verbatim, then with the other cached answers for that source. The coverage table separates these groups from text new to the source. Its `all` row includes all three groups. Only after screening do we check whether both answers have finite scores for every E1 metric configuration, matching question, reference and prediction exactly.
- **Counting.** Include skipped attempts, invalid outputs and uncertainty. Report all six settings separately. Repeated sources and identical prompts can contribute more than once. The screen favors short edits that are easy to reverse. It cannot establish semantic validity or a gain in metric selection.
- **Controls.** Four constructed questions each have one supported and one incorrect answer. The verifier must cite the correct sentence and keep or fix the answer. These checks diagnose obvious failures separately from MOCHA.
- **Privacy.** Keep the cache, answers, decisions, human response files and keys local. Only aggregate counts and constructed checks belong in `results/revision/`. Private runs and the model manifest live in `build/c3-auto/`. Repeating the same command reuses completed batches when inputs and settings match.

## What did the editor actually change?

On MOCHA validation, 33 of 35 C3 proposals reproduced the donor verbatim. Only two produced text absent from the source's saved answers. These 35 attempts cover 29 distinct pairs on 22 sources. The intact retry produced 130 proposals. Both methods proposed something on 17 of the same attempts and returned identical answers on seven of them.

The pilot mostly tests whether we can **select a useful contrast from saved answers**. A future editor should be evaluated separately on cases where no suitable answer already exists. The verifier sees one answer per prompt, and the same model checks both versions. It shares a model family with the Qwen generator.

## What happened when we ran the checker?

The pinned Qwen2.5-1.5B-Instruct checker failed the [constructed controls](../results/revision/c3_controls.csv). It passed one of eight checks and kept none of the four correct answers. Adding three fictional demonstrations in a [separate diagnostic](../results/revision/c3_controls_examples.csv) yielded three passes and kept one correct answer. Both prompts are unreliable on these examples. Only the first was run on MOCHA.

| Method | Attempts | No proposal | Invalid response on either version | Changed the original among remaining pairs | Passed |
|---|---:|---:|---:|---:|---:|
| C3 | 212 | 177 | 21 | 14 | 0 |
| Intact retry | 212 | 82 | 105 | 25 | 0 |

The [six-setting results](../results/revision/c3_auto.csv) show a verifier failure. They cannot tell us which method produces better pairs. Across 70 C3 answer checks, 37 responses requested a correction without supplying a change. The [score audit](../results/revision/c3_score_coverage.csv) found all 28 metric scores for both answers on 33 C3 proposals and all 130 retries. Both new texts would need fresh scores if independently validated.

The initial parser rejected sentence numbers returned as quoted JSON keys. It accepted no complete pair and passed zero controls. We replayed the same outputs allowing an exact key such as `"2"` as well as the integer `2`. The table reports that replay. Use `--replay` to recompute from local batches without loading a model and `--check-examples` for the demonstration diagnostic alone.

**Next test.** First ask whether a passage supports one answer, allowing uncertainty. Request a correction only after a clear contradiction. Test on fresh supported answers, paraphrases, contradictions and ambiguous cases before screening more MOCHA data. Keep the reader forms blind.

## Compare against the 22-question reader test

Run `python -B scripts/repair_by_correction.py` with the E1 and X7 caches. Use `python -B scripts/test_repair_pilot.py` to check the generated files. The [form builder](../scripts/repair_by_correction.py) runs locally without model calls. Keep everything in `build/repair-correction/` private. Each reader should open only their assigned HTML file. Keep the automatic results hidden from readers until they finish.

After both readers finish, run `python -B scripts/c3_auto.py --human first.json second.json`. This joins the two files to the saved automatic decisions by item ID. It reports matching decisions, invalid model responses through the valid-answer denominator, and which pairs passed each check. The readers see different versions, so this comparison does not measure agreement between readers on the same answer.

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
