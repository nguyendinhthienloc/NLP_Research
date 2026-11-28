# Paper review and research gaps: Reliability of NLP Metrics Using Synthetic Data

Nov 27, 2026 · @Triet

**Summary.** The baseline validates NLG metrics without new human labels. An LLM rewrites real texts at damage levels 0-5, and the paper checks whether metrics rank the same on this synthetic data as on human-judged benchmarks. Our audit of the authors' released data shows the damage labels are noisy: on English QA (MOCHA), **20-60% of items have two damage levels with identical text**. Yet the noisiest generator gets the best score. **Proposed paper:** audit and repair synthetic metric validation, with Vietnamese as the main low-resource test case. Realistic target: ACL/EMNLP Findings, with a fair shot at EACL, NAACL or AACL main track.

## 1. The baseline paper

**"LLM as a Meta-Judge: Synthetic Data for NLP Evaluation Metric Validation"**, Eigler, Libovický and Hurych (Charles University, valeo.ai), ACL 2026 Student Research Workshop. Your reading list calls it "Evaluating the Reliability of NLP Metrics Using Synthetic Data"; use the official title in the pitch. [Paper](https://aclanthology.org/2026.acl-srw.125/) · [PDF](https://aclanthology.org/2026.acl-srw.125.pdf) · [Code and data](https://github.com/eiglerl/meta-judge)

**Problem.** Checking whether a metric is trustworthy needs human judgments, which are expensive and exist mostly for English. Can LLM-made synthetic data replace them?

**Method.**

1. Prompt an LLM to rewrite a reference at damage level 0-5: 0 paraphrase, 1 surface noise, 2 omission, 3 minor entity error, 4 major swap or negation, 5 fluent but wrong. The level is the pseudo-label.
2. For each metric, r\_syn = Spearman(metric score, −level).
3. On an existing human benchmark, r\_hum = Spearman(metric score, human score).
4. **Meta-correlation (MC)** = Spearman between r\_syn and r\_hum across 28 metric configurations. High MC means the synthetic data ranks metrics like humans do.

Generators: Llama 4 Scout, Llama 3.3 70B, Qwen 3 30B, zero- and few-shot. Metrics: BLEU, chrF, ROUGE, METEOR, BERTScore, COMET, BLEURT (no MetricX, xCOMET or LLM judges).

| Task          | Benchmarks          | Languages                               |
| ------------- | ------------------- | --------------------------------------- |
| QA            | CUS-QA, MOCHA       | cs, sk, uk (+ English translations), en |
| Summarization | RoSE (CNN/DM)       | en                                      |
| MT            | WMT21 DA, WMT24 ESA | en-ha, xh-zu, cs-uk, en-cs, en-is       |

**Results.** QA works well: MC up to 0.956 on Czech CUS-QA, stable across 5 prompt wordings (SD below 0.06). Summarization and MT are unstable: RoSE 0.04-0.83 depending on the generator, WMT21 xh-zu as low as 0.03. No generator or prompting mode wins everywhere. chrF is consistently strong and BLEU weak.

**Stated limitations.** Depends on the LLM's skill in the target language; damage types must be designed per task; a human benchmark is still needed to compute MC.

## 2. What our audit found

### 2.1 The damage labels are noisy, and the score does not notice

We checked the authors' released synthetic data for items where **two different damage levels contain byte-identical text**. Same text with different labels is certain label noise, so these numbers are a lower bound.

| Synthetic set (MOCHA test, English QA) | Items with identical text at 2+ levels | Most common collision | MOCHA meta-correlation in paper |
| -------------------------------------- | -------------------------------------- | --------------------- | ------------------------------- |
| Qwen 3 30B, zero-shot                  | 60.2%                                  | level 1 = 2 (31.7%)   | 0.872 (best)                    |
| Qwen 3 30B, few-shot                   | 58.7%                                  | level 1 = 2 (29.9%)   | 0.726                           |
| Llama 4 Scout, zero-shot               | 46.7%                                  | level 1 = 2 (33.6%)   | 0.211                           |
| Llama 4 Scout, few-shot                | 43.9%                                  | level 1 = 2 (29.6%)   | 0.302                           |
| Llama 3.3 70B, zero-shot               | 24.6%                                  | level 1 = 2 (16.5%)   | 0.486                           |
| Llama 3.3 70B, few-shot                | 20.2%                                  | level 1 = 2 (13.4%)   | 0.678                           |

The validation split gives the same picture (17.8-59.7%). RoSE summaries have almost none (0-1%), so the problem hits short outputs, where the paper reports its best results.

Example (Qwen 3, zero-shot). Reference: "Because the neighbor damaged their property." Levels 0 and 1 are both "Because the neighbor caused damage to their car." Levels 2 and 3 are both "Because the neighbor damaged their car." The level-0 "paraphrase" already changes the meaning (property to car).

**Why it matters:** the noisiest generator has the best meta-correlation. Either MC does not depend on label quality, or it is too coarse to detect it. Both are publishable, and the test is cheap: remove or relabel the noisy items and recompute. Scripts and results: pilot-audit/README.md.

### 2.2 The statistics are weaker than they look

MC is a Spearman over 28 configurations, but they come from 7 metric families whose variants score almost the same. The effective sample is closer to 7 points, where Spearman needs about 0.79 to reach p < 0.05. The paper reports no confidence intervals, and much of the agreement likely comes from easy contrasts (BLEU bad, COMET good).

### 2.3 What the paper never tests

- Whether the LLM produces the damage it was asked for (no human check of the levels).
- Which error types each metric catches; MC only compares rankings.
- Modern metrics and LLM judges (MetricX, xCOMET, GEMBA-style prompts).
- Any Asian language, including Vietnamese.
- Reproducibility: the code repo has one commit, no license file, and hardcoded cluster paths. The released data zips do make an English re-analysis possible today.

## 3. Related work and competition

Perturbation-based testing of metrics and judges is active but English-centric. We found **no paper that audits synthetic damage labels, and none that applies synthetic metric validation to Vietnamese** (targeted search, 2026-11-28).

| Work                                                                                                                                                  | What it does                                                       | Languages           | Overlap / risk                                                   |
| ----------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ | ------------------- | ---------------------------------------------------------------- |
| [DHP Benchmark](https://arxiv.org/html/2408.13704v2)                                                                                                   | Hierarchical perturbations; do LLM judges notice them              | en (+ de, zh MT)    | Judges only, no link to human rankings. Low                      |
| [Dual-Perspective Meta-Evaluation](https://arxiv.org/pdf/2502.12052)                                                                                   | o1 injects controlled errors to build judge benchmarks             | en                  | English only. Low                                                |
| [BabelJudge](https://arxiv.org/html/2606.22329) (2026)                                                                                                 | Degradation-based judge reliability tests                          | en, hi, ar, sw      | 10 references per language, no human data. Low                   |
| [Sage](https://arxiv.org/pdf/2512.16041) (Dec 2025)                                                                                                    | Judges LLM judges by consistency and transitivity, no human labels | en                  | No damage levels or metrics. Low                                 |
| [BASSE](https://arxiv.org/pdf/2503.17039)                                                                                                              | Metrics and LLM judges vs human ratings                            | eu, es              | A template for our human-side analysis. Low                      |
| [Fairness or Fluency?](https://arxiv.org/html/2601.13649v1) (Jan 2026)                                                                                 | Language bias of pairwise LLM judges                               | 15 languages, no vi | Low                                                              |
| [ViJudge](https://github.com/ViJudge/ViJudge-Benchmarking-LLM-as-a-Judge-for-Vietnamese-through-Human-Preference-and-Bias-Analysis) (GitHub, no paper) | Vietnamese LLM judges vs about 1,500 human-rated responses         | vi                  | Same language, different question. Medium; possible data partner |
| Baseline authors (Charles University)                                                                                                                 | May extend their own method                                        | cs focus            | Medium; move fast, post on arXiv early                           |

**Vietnamese human-judgment data:**

- [SEAHORSE](https://github.com/google-research-datasets/seahorse) (CC-BY-4.0): we downloaded it and counted **13,599 rated Vietnamese summaries** (9,312 train, 1,393 validation, 2,894 test) from 6 sources. Ratings are Yes/No on 6 questions; outputs come from 2022-era models.
- [VLSP 2025 medical en-vi MT](https://preview.aclanthology.org/ingest-luhme/2025.vlsp-1.44.pdf): doctors scored outputs 0-100; segment-level data must be requested.
- No large public en-vi MT set: WMT25 has no Vietnamese pair ([ranking](https://arxiv.org/html/2508.14909v2)), and the [Alconost MQM set](https://huggingface.co/datasets/alconost/mqm-translation-gold) has no en-vi.

## 4. Proposed paper

**Working title:** "How Much Can We Trust Synthetic Metric Validation? Auditing LLM-Generated Quality Degradation, with Vietnamese as a Low-Resource Test Case."

### Research questions

1. **Fidelity:** how often do LLMs produce the damage level they are asked for, by generator, task and language?
2. **Sensitivity:** does meta-correlation change when noisy pseudo-labels are removed or fixed? If not, what does it actually measure?
3. **Transfer:** does synthetic validation work for Vietnamese, including Vietnamese-specific errors (tone marks, pronouns, word segmentation)?
4. **Modern evaluators:** does it rank today's metrics and LLM judges correctly, not just BLEU vs COMET?

### Method

1. **Re-analyse the baseline (English, Czech):** measure label fidelity on the released data (duplicates, an NLI/entity verifier, a human sample), then recompute MC on filtered data with bootstrap confidence intervals and family-level analysis.
2. **Build the Vietnamese setting:** port the 0-5 scales and add Vietnamese error operators, for example a wrong tone mark that changes meaning (ma / má / mà / mả / mã / mạ), a pronoun or kinship-term swap, a broken multi-syllable word.
3. **Generate** with 3-4 LLMs, including a Vietnamese-tuned one (SeaLLM or Vistral), zero- and few-shot, pinned versions.
4. **Score** with the baseline's metrics plus PhoBERT-based BERTScore, MetricX-24, xCOMET and 3-4 LLM judges.
5. **Human audit:** 3 native annotators order a sample (about 300 references x 6 levels), with Krippendorff's alpha.
6. **Compare** synthetic and human rankings on Vietnamese benchmarks, with and without the fidelity filter.

### Data

- **Summarization:** SEAHORSE Vietnamese (13,599 rated summaries). Add a small set of modern-LLM summaries rated in-house, since SEAHORSE outputs are 2022-era.
- **QA:** about 500 system answers on a Vietnamese reading-comprehension set (for example UIT-ViQuAD), rated by 3 annotators. QA is where the baseline is strongest and where we found the most label noise.
- **MT (optional):** VLSP 2025 medical en-vi scores if the organizers share them.
- **English control:** MOCHA and RoSE with the baseline's released synthetic data.

### Contributions to promise

1. The first audit of label fidelity in LLM-generated metric-validation data, with evidence that current meta-correlation can hide it.
2. A fidelity filter and a statistical protocol (CIs, family-level analysis) that make synthetic validation trustworthy.
3. The first synthetic metric-validation study for Vietnamese, with Vietnamese-specific error operators.
4. Released data: synthetic test suites, human audit labels, Vietnamese QA ratings.

### Realistic potential

| Version of the paper                                                                                                 | Likely outcome                                                                                   |
| -------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| Same method, Vietnamese only                                                                                         | Workshop (Eval4NLP, GEM, VLSP) or a weak Findings submission; reviewers will call it incremental |
| Audit + protocol, English only                                                                                       | Findings of ACL/EMNLP; short-paper main track possible                                           |
| **Audit + protocol + Vietnamese (recommended)**                                                                | **Findings of ACL/EMNLP is realistic; EACL, NAACL or AACL main track is a fair shot**      |
| Add a finding that changes how people validate metrics (e.g. MC is insensitive to labels across tasks and languages) | Main track at ACL/EMNLP becomes possible                                                         |

Check the current CORE ranking for the specific venue your program counts as A or B.

## 5. Reproducibility protocol

Reproducibility is part of the contribution, since the baseline is hard to rerun.

1. **Pre-register** hypotheses, metrics and statistical tests (a short OSF or GitHub note) before running the Vietnamese experiments.
2. **Pin everything:** model names with Hugging Face revision hashes, vLLM version, greedy decoding, sacrebleu signatures, one uv lockfile, configs that run on a single 48 GB GPU.
3. **Report label fidelity** for every synthetic set: duplicate rate, verifier agreement, human audit with Krippendorff's alpha.
4. **Report uncertainty:** bootstrap CIs over items and metric families; MC with and without the weak metric families.
5. **Release** prompts, generated data, human labels with a datasheet, and analysis notebooks under a clear license.
6. **Licensing:** the baseline code has no license. Ask the authors before reusing it, or reimplement (the method is short).

## 6. Plan, risks and open questions

**Plan (about 10-12 weeks to a submittable draft):**

1. **Week 1 (pitch demo):** remove the duplicate items from MOCHA and recompute r\_syn and MC for the cheap metrics (BLEU, chrF, ROUGE). If the numbers move, that is the headline; if not, the headline is that MC ignores label quality.
2. Weeks 2-3: fidelity verifier and English re-analysis with CIs; load SEAHORSE-vi; ask VLSP organizers for data and the baseline authors for a code license.
3. Weeks 4-5: Vietnamese damage prompts and operators; pilot on 50 references; set up metrics and LLM judges.
4. Weeks 6-8: full generation and scoring; human audit and Vietnamese QA ratings.
5. Weeks 9-10: analysis (fidelity, MC with and without filter, error types).
6. Weeks 11-12: write-up; post on arXiv and submit to the next ARR cycle (check dates on the ARR site).

**Risks and fallbacks:**

- *MC barely changes after filtering.* Still a finding: MC is too coarse, and we propose a finer check (agreement among strong metrics only).
- *SEAHORSE is too easy to rank* (old models). Add modern-LLM summaries rated in-house.
- *No VLSP data.* Drop MT; QA plus summarization is enough.
- *Being scooped.* Post the English audit on arXiv early; it stands alone.

**Open questions for the team:**

- [ ] GPU or API budget?
- [ ] How many native annotators for 2-3 weeks?
- [ ] Who contacts VLSP and the baseline authors?
- [ ] Target venue and ARR cycle?

## 7. Alternatives considered

| Topic                                                                   | Why not the main pitch                                         | Use in the proposed paper                      |
| ----------------------------------------------------------------------- | -------------------------------------------------------------- | ---------------------------------------------- |
| Error-type fingerprints: which metric catches which error               | DHP and the dual-perspective work cover much of it for English | Analysis section on Vietnamese-specific errors |
| Generator x judge circularity: does a Qwen-made set favour Qwen judges? | Needs 4+ judge families and a larger GPU/API budget            | Small ablation if budget allows                |
| Vietnamese port without the audit                                       | Incremental; workshop-level                                    | Superseded by the proposed paper               |

## Sources

- [LLM as a Meta-Judge (ACL 2026 SRW)](https://aclanthology.org/2026.acl-srw.125/) · [PDF](https://aclanthology.org/2026.acl-srw.125.pdf) · [arXiv](https://arxiv.org/abs/2603.09403) · [code and data](https://github.com/eiglerl/meta-judge)
- [DHP Benchmark](https://arxiv.org/html/2408.13704v2)
- [Dual-Perspective NLG Meta-Evaluation](https://arxiv.org/pdf/2502.12052)
- [BabelJudge](https://arxiv.org/html/2606.22329)
- [Sage: Are We on the Right Way to Assessing LLM-as-a-Judge?](https://arxiv.org/pdf/2512.16041)
- [BASSE: Summarization Metrics for Spanish and Basque](https://arxiv.org/pdf/2503.17039)
- [Fairness or Fluency?](https://arxiv.org/html/2601.13649v1)
- [Déjà Vu: Multilingual LLM Evaluation through the Lens of MT Evaluation](https://www.alphaxiv.org/abs/2504.11829)
- [ViJudge repository](https://github.com/ViJudge/ViJudge-Benchmarking-LLM-as-a-Judge-for-Vietnamese-through-Human-Preference-and-Bias-Analysis)
- [SEAHORSE paper](https://arxiv.org/pdf/2305.13194) · [data](https://github.com/google-research-datasets/seahorse)
- [VLSP 2025 medical MT](https://preview.aclanthology.org/ingest-luhme/2025.vlsp-1.44.pdf)
- [WMT25 preliminary ranking](https://arxiv.org/html/2508.14909v2)
- [Alconost MQM gold](https://huggingface.co/datasets/alconost/mqm-translation-gold)
- Pilot audit scripts and results: pilot-audit/README.md

Related-work search was targeted, not a full survey (2026-11-27/28). Re-check arXiv before submission.
