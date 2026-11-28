# Synthetic Metric Validation Audit: Team Plan

Last updated: 2026-11-28. Exact definitions, procedures and the statistics plan are in [protocol.md](protocol.md).

## Summary

We will write an 8-page long paper showing that **label noise can drive meta-correlation (MC), the standard check for synthetic metric-validation data, so a high MC alone cannot certify a synthetic test set**, and propose a protocol that can. E1 (Nov 28) supports this: the baseline's best MOCHA result (MC 0.872) falls to 0.541 once its noisy references are removed, and it stops being the best generator (see [E1 results](#e1-results-nov-28)). The paper is complete by Jan 31, 2027 (course end) and goes to the next announced ARR cycle. We aim for main track; Findings is the realistic outcome.

**Positioning: empirical meta-evaluation research, not a new method and not benchmark racing.** We train no model and chase no leaderboard. The contribution is measurements that change how the field validates metrics (the label audit, the noise-injection experiment, the Vietnamese transfer), plus the protocol those findings motivate. Vietnamese is the transfer test case that shows the problem and the fix hold outside English. Reviewers will judge us on one question: does this change how people validate metrics?

**Baseline:** [LLM as a Meta-Judge](https://aclanthology.org/2026.acl-srw.125/) (Eigler, Libovický, Hurych; ACL 2026 SRW) · [code and data](https://github.com/eiglerl/meta-judge). Triet's full review ([baseline review](../notes/baseline-review.md)) is the source for related work.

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

The headline: **label noise can drive MC: the baseline's best MOCHA result rests partly on items with provably wrong labels, so MC alone cannot certify a synthetic test set.** (Revised Nov 28 after E1; the earlier version predicted MC would barely move.)

**Research questions:**

1. **Fidelity:** how often do LLMs produce the damage level they were asked for, by generator, task and language?
2. **Sensitivity:** how does MC respond to label noise, both natural (duplicates) and injected at a controlled 0–60% rate?
3. **Protocol:** do bootstrap CIs, family-level MC and stratified r_syn change the conclusions the baseline drew?
4. **Transfer:** do the problem and the fix hold for Vietnamese summarization, including Vietnamese-specific errors and modern LLM judges?

**Contributions we promise:**

1. The first audit of label fidelity in LLM-generated metric-validation data: duplicates plus a blind 50-reference human audit.
2. A noise-injection curve showing which kinds of label noise move MC, in which direction and by how much (the mechanism behind E1).
3. A protocol: bootstrap CIs over references, family-level MC (7 points, not 28), and stratified vs. pooled r_syn.
4. The first synthetic metric-validation study for Vietnamese, with Vietnamese error operators and a generator × judge circularity ablation.
5. Released prompts, synthetic sets, human audit labels and analysis code under a clear license.

## Experiments

Five experiments, in dependency order. The English ones reuse the baseline's released synthetic data. Only Vietnamese needs new generation. Full procedures: [protocol.md](protocol.md).

1. **E1 — MC recompute (Dec 2 demo).** All 28 configs on MOCHA validation, 6 synthetic sets. r_hum is recomputed and checked against the released file (within 0.01). Report MC with and without colliding items, with bootstrap CIs. For Dec 2, CPU metrics + BERTScore are enough; COMET and BLEURT follow in week 1.
    - **Filter rule:** primary = drop the whole 6-level group of any reference with a collision, which keeps levels balanced. Sensitivity = drop only the duplicated rows.
    - **Sanity gate:** our unfiltered r_syn must match Table 6 within ~0.05 before any claim.
2. **E2 — Noise-injection curve (core).** Start from the cleanest items. Corrupt 0, 10, …, 60% and plot MC (with CIs) against the noise rate.
    - Two corruption types: duplicate-style (copy an adjacent level's text), which mimics the natural noise, and a label swap as contrast.
    - CPU only; it reuses E1's metric scores.
3. **E3 — Protocol and reach.** Bootstrap CIs over references, family-level MC (7 points) and stratified vs. pooled r_syn, on MOCHA, CUS-QA (Czech) and RoSE (the low-duplicate control). WMT goes to the appendix only if time allows.
4. **E4 — Vietnamese transfer.** 500 XL-Sum references × 6 levels × 3 generators × 2 prompting modes = 18k texts. r_hum from SEAHORSE. Generator and judge are crossed for the circularity ablation.
    - Port the 0–5 scale and add Vietnamese operators: a meaning-changing tone mark (ma / má / mà / mả / mã / mạ), a pronoun or kinship-term swap, a broken multi-syllable word.
    - Pilot on 50 references before the full run.
    - Report MC with and without the fidelity filter.
5. **E5 — Human fidelity audit.** 50 EN references (MOCHA: 40 Qwen zero-shot for the H1 test, 10 Llama 3.3 few-shot as contrast) + 50 VI references × 6 levels, 2 raters each (D and Triet).
    - **Blind rubric labeling:** the rater sees the reference and one damaged text, without the requested level, and assigns a level 0–5.
    - Output: a requested × perceived confusion matrix and Krippendorff's α.

**Optional upgrade: analytical argument (Triet, weeks 1–2), reframed after E1.** The original argument (noise shrinks every r_syn equally, so MC is untouched) is contradicted by E1. Reframe it as: when configs sit close together in r_syn, small *uneven* shifts from noise reorder them, so MC is unstable; and items that copy the reference favour surface metrics differently from neural ones. E2 tests which of these drives the effect. Keep it only if E2 supports it.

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
| Metrics | Baseline's 7 families adapted for Vietnamese, plus BERTScore with PhoBERT. No MetricX or xCOMET: they are MT metrics | Colab Pro + free T4s |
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
| Dec 3 – Dec 16 | E2 noise curve, E3 protocol on MOCHA, CUS-QA, RoSE | B (A scoring) |
| Dec 3 – Dec 16 | VI rubric, operators, prompts, 50-reference pilot | C |
| Dec 10 – Dec 16 | Annotation guidelines and calibration | D |
| **Dec 16** | Freeze: protocol committed as pre-registration | C, all |
| Dec 17 – Dec 23 | E4 Vietnamese generation | A, C |
| Dec 17 – Dec 30 | E5 English audit labeling | D + Triet |
| Dec 17 – Dec 30 | Draft Intro and Related Work | D |
| Dec 24 – Jan 6 | VI metric scoring and LLM judges (supervised batched Colab sessions with Drive checkpoints) | A |
| Dec 31 – Jan 6 | E5 Vietnamese audit labeling | D + Triet |
| by Jan 6 | Draft Method and English results | B |
| Jan 7 – Jan 13 | Analysis; results freeze; arXiv decision | B, C |
| Jan 14 – Jan 27 | Writing: remaining sections, revision of the early drafts | All |
| Jan 28 – Jan 31 | Buffer; **paper complete Jan 31** | All |

## Roles

Each workstream has one owner who also drafts its paper section. Agents may polish the prose; D makes the final pass on claim strength.

| Workstream | Owner | Owns | Paper section |
| --- | --- | --- | --- |
| A — Pipeline and compute | Loc | E1 recompute, all metric runs, the vLLM setup, the Colab budget, reproducibility pins | Setup, reproducibility appendix |
| B — English stats | Triet | E1 checks against Table 6, E2 noise curve, E3 CIs, family-level and stratified r_syn; outreach to the baseline authors | Method, English results |
| C — Vietnamese pipeline | Member 3 (to assign) | VI rubric and operators, prompts, the 50-reference pilot, E4 generation, Vietnamese tokenization | Vietnamese setup and results |
| D — Annotation and writing | Member 4 (to assign) | Annotation guidelines, the 2 raters, Krippendorff's α, related work, the Responsible NLP checklist, final claim pass | Intro, related work, limitations, ethics |

- [ ] Assign members 3 and 4 to C and D before Dec 2.
- [ ] Pair each newer member with an experienced one for their first week: A with C, B with D.

## Risks and triggers

The biggest risk to a Rank A outcome is that reviewers see this as a critique of one student-workshop paper. We counter it by framing the claim around degradation-based validation in general.

| Risk | Signal | Response |
| --- | --- | --- |
| "Low impact: the baseline is an SRW paper" | Advisor or early readers ask who uses this method | Frame the claim around degradation-based validation in general. Apply the audit to one more perturbation dataset (e.g. BabelJudge or DHP data) |
| "Just deduplicate it" | Duplicates look like a trivial artifact | E5 must show non-duplicate fidelity errors, like the level-0 "paraphrase" that turns "property" into "car" |
| Recompute doesn't match the paper | Unfiltered r_syn off Table 6 by more than ~0.05 | Stop. Debug the configs and backbones before making any claim |
| The E1 effect is one generator's quirk | Only Qwen zero-shot shows a large ΔMC | E2 injects controlled noise into every set; E3 repeats E1 on CUS-QA and RoSE; report all sets, not just the striking one |
| Reviewers read it as population shift, not noise | Filtering removes ~59% of Qwen references | Report the row-drop variant (same references, only duplicated texts dropped) and E2, where the population is fixed |
| Qwen3-30B doesn't fit on L4 | OOM in vLLM (4-bit uses ~19–22 GB of 24) | Cap the context length; fall back to Qwen3-14B, or use Gemini for that generator |
| Qwen runs far too slowly | Long outputs with thinking text | Use the Instruct-2507 (non-thinking) release and vLLM offline batching |
| Gemini 2.5 reroute (Dec 1, 2026) | Calls to a 2.5 name silently hit another model | Pin 3.5 Flash-Lite by name now; log the model string per call |
| Gemini free-tier limits tighten | 429 errors, daily caps | Spread calls over members' own projects; shrink the judge subsample to 100 references; pay a few dollars if needed |
| Colab disconnects mid-run | Session ends when the browser closes or idles | Supervised sessions only; checkpoint every few hundred items to Drive; resume from the last checkpoint |
| H2 comes out inconclusive | Wide CIs after filtering removes up to ~59% of references | Report as inconclusive (never as "MC moved"); E2 carries the claim |
| VI fidelity filter removes almost nothing | Pilot shows < 5% of references flagged | Report H6 as not testable by filtering; rely on E5's Vietnamese audit |
| SEAHORSE is too easy to rank | 2022-era mT5 systems are all clearly separated | Report it as a limitation. Optionally add ~100 modern-LLM summaries rated in-house |
| Scooped by the baseline authors | A new arXiv paper from them | arXiv preprint by mid-January; decide at the results freeze |
| Holiday slippage | Dec 24–30 output near zero | Plan only short supervised GPU sessions that week, each resumable from Drive checkpoints |

**Technical gotchas:**

- `rouge_score`'s default tokenizer keeps only `[a-z0-9]`, so it **deletes Vietnamese diacritics**. Use a syllable-level tokenizer for ROUGE/BLEU and word segmentation (VnCoreNLP) for PhoBERT.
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
