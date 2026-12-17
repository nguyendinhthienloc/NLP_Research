# Team plan

**Paper** · [Agreement Is Not Validity: Label Collisions and Aggregation Mislead Synthetic Data Evaluation](../paper/main.tex)

## Current work

The paper asks when synthetic tests give misleading evidence about evaluation metrics. It examines identical answers with different labels and the effect of pooling scores across sources. The Vietnamese case study stays in the course report and slides.

- Follow the [team checklist](../TODO.md) for the January 4, 2027 submission target. See the [paper review](../notes/Astra_review_v1_2026-12-16.md) and [numerical follow-up](../notes/Astra_review_v2_2026-12-17.md).
- Prioritize [repair by correction](repair-pipeline.md) as the proposed third contribution. Keep calibration in the current draft until the evidence supports replacing it. The [paid experiment](../notes/expb_prereg_draft.md) remains on hold.
- Use the [protocol](protocol.md) for the planned tests and the [research log](RESEARCH-LOG.md) for what was run, what changed and how it was checked.

## Earlier work

- [Baseline paper](https://aclanthology.org/2026.acl-srw.125/), [released code and data](https://github.com/eiglerl/meta-judge) and [Triet's original review](https://github.com/nguyendinhthienloc/NLP_Research/blob/572f6db62882b2eb3f65cfad26d336c10704b93a/notes/baseline-review.md)
- [E1 reproduction](../results/e1/summary.md) and [revision results](../results/revised_x/HANDOFF_SUMMARY_X1_TO_X12.md)
- [Original plan, roles, schedule and December checkpoints](https://github.com/nguyendinhthienloc/NLP_Research/blob/572f6db62882b2eb3f65cfad26d336c10704b93a/docs/plan.md)

## Decision log

### November 28 planning session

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

### December decisions and proposals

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
| 2026-12-17 | Offline development pilot | Test the Colab judges on the original MOCHA answers. Prepare a separate blind comparison of cached substitutions. Preserve failed attempts in the counts. No paid runs, approved paper pivot or change to the frozen tests. | Reusing a judge score for a changed answer would invalidate the comparison. |
| 2026-12-17 | Prioritize repair by correction for development | Test whether a blind reader can reverse a proposed factual edit while another retains the original. Keep RoSE as a sensitivity analysis and require independent metric-selection evidence before promoting repair to section 7. No change to the frozen protocol. | Seeing both versions makes a difference easy to copy. Fewer duplicates alone cannot establish better tests. |
| 2026-12-17 | Automated C3 development check | Run a local verifier on one answer at a time. Compare short edits and intact alternate-prompt retries on the same failed comparisons. Keep abstentions, check the verifier on constructed examples and reserve the 22-question forms for independent human comparison. | Using an automatic pass as the quality label would let the verifier grade its own work. This exploratory check leaves the frozen protocol and paid-run hold unchanged. |
