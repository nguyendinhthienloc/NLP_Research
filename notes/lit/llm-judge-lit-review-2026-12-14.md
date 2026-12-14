# Literature review, round 2 (2026-12-14)

Follows Loc's comments of Dec 14 (more related work for the Introduction; fixes for LLM-as-a-judge; tasks beyond QA and summarization) and Hoang Loc's three links (suggested Introduction, ACL skills, AutoMetrics).

- **Sheet:** "Papers: Synthetic data evaluation (literature review)" on Drive (renamed from "Papers: LLM-as-a-judge" on 2026-12-14), tab `Synthetic data evaluation`, rows #34–#74 (41 papers). The provenance note is row 13 of the "How this list was made" tab.
- **Repo copy of the rows:** [`new_rows_2026-12-14.tsv`](new_rows_2026-12-14.tsv).
- **Checks:** every title, venue and DOI was checked against Crossref, ACL Anthology BibTeX, the arXiv API or OpenReview. One-liners come from the abstracts.
- **Rejected:** arXiv 2606.19544 ("Reliability without Validity"), withdrawn by arXiv admin for quality.
- **Review status:** written by Claude. **Not checked by a human.**

## 1. For the Introduction

The draft's argument, the papers that carry each step, and their sheet row numbers:

| Step of the argument | Cite |
| --- | --- |
| LLM judges are now everywhere | Yang et al. 2026, EMNLP (#46): in 2025, more NLG papers use LLM judges than human evaluation. |
| Agreement with humans ≠ validity | Xiao et al. 2023 (#36), measurement theory. Chehbouni et al. 2025, NeurIPS position paper (#45). |
| A high correlation can hide bad behaviour | Ni'mah et al. 2023 (#37). Ernst et al. 2023 (#38): metrics miss drastic corruptions. Xu et al. 2025, "Progress Illusion" (#42). Pauli et al. 2025 (#43): the meta-evaluation data itself misleads. Perrella et al. 2024 (#39): sentinel metrics. |
| The correlation and grouping choice changes conclusions (A2) | Deutsch et al. 2022 (#35), Gao et al. 2025 (#41), Elangovan et al. 2025, ICLR (#40). |
| Label errors change benchmark results (A1) | Northcutt et al. 2021 (#34). |
| Synthetic data can be invalid | Gill et al. 2025, "What Has Been Lost with Synthetic Evaluation?" (#44). |
| Synthetic or perturbation meta-evaluation | Sai et al. 2021 (#15), Hu et al. 2025 (#20), Eigler et al. 2026 (#21), plus BUMP (#50), Deviyani & Diaz 2025 (#52), AutoMetrics (#53). |

**Nearest neighbours a reviewer may name.**
- Deviyani & Diaz 2025 (#52): perturbation-based metric meta-evaluation with no human labels.
- Gao et al. 2026, EMNLP (#69): prediction-powered evaluation and meta-evaluation of metrics. This is the closest work to our §7.
- AutoMetrics (#53).

Cite all three in the paper.

## 2. Fixes for LLM-as-a-judge (Loc's comment 6)

| Family of fixes | Papers |
| --- | --- |
| Order and position calibration | Wang et al. 2024 (#5), PORTIA (#59), CalibraEval (#65), position-bias study (#66) |
| Several judges instead of one | ChatEval debate (#57), PoLL juries (#58) |
| Calibrating to a few human labels | AutoCalibrate (#60), AutoMetrics (#53) |
| Selective trust and abstention | Trust or Escalate (#64) |
| Training better judges | Prometheus 2 (#3), JudgeLM (#4), Self-Taught Evaluators (#63) |
| Prompt-only debiasing | Self-debiasing (#68). A comparison of 9 strategies (#67). |
| Statistical correction with a few human labels | PPI (#71), PPI++ (#72), Prediction-Powered Ranking (#61), AutoEval Done Right (#62), Fisch et al. (already cited), Gao et al. 2026 (#69), BayesJudge (#70) |

**What fits our paper.** Only the last family is something we test (§7). The other families fix the judge itself. Our paper is about whether the benchmark used to validate a judge or metric can be trusted, so they belong in Related Work as context, not as new experiments.

## 3. Tasks beyond QA and summarization (Loc's comments 3–4)

Released perturbation or challenge sets exist for other tasks:
- Machine translation: ACES (#48, #49) and DEMETR (#16).
- MT, speech recognition and ranking: Deviyani & Diaz (#52).
- Several NLG tasks: DHP (#19, already audited by us) and Perturbation CheckLists (#15).
- Five application tasks: AutoMetrics (#53).
- Reward-model pairs: RewardBench (#56).

**The catch.** Our audit needs both LLM-generated severity levels and human scores for the same references, and of these only Eigler et al. has the generated levels. The cheapest extension is therefore Eigler et al.'s own MT data, which the baseline paper covers (it reports MT, QA and summarization). Check whether those sets were released.

## 4. Hoang Loc's suggested Introduction: check against our results

**Matches our numbers:**
- 14.3–76.1% of references collide.
- 0.872 → 0.541 for filtering (this is $\MCfilt$).
- Forward collapse raises median MC on 5 of 6 generators, by up to +0.192; reverse collapse lowers all 6.
- RoSE 0.091 → 0.825.
- 16.7–28.2% RMSE reduction (matched MOCHA).
- PPI++ citation: Annals of Applied Statistics 2026, DOI 10.1214/26-AOAS2215. This matches `custom.bib`, so the PPI++ TODO is closed.

**Needs changing before it goes in:**
1. **"Deteriorating label integrity can improve MC" is the headline, but it rests on injections with an assumed direction**, which the paper calls exploratory. Injecting the real collision patterns moves MC only by −0.060 to +0.015 (`\pxMixMin`–`\pxMixMax`). Say "can", tie it to the forward-collapse injection, and do not make it the first finding.
2. **"We attribute this phenomenon to unequal noise sensitivity across metric families"** is stronger than §4, which says only "consistent with". The C2 label "Mechanistic characterization" has the same problem: the TODO says to call the ICC result descriptive, not a mechanism.
3. **0.872 → 0.541 uses reference filtering**, which §6 says selects longer references. Our headline is row-drop (0.632), and keeping the highest-level copy of each shared text removes even that drop. Use row-drop, or give both numbers.
4. **"Reliability weighting" as a mitigation:** RW-MC was demoted to the appendix as circular.
5. **The 16.7–28.2% PPI++ result uses the RMSE target.** Under the ranking-recovery target, PPI++ adds little over human-only (research log, Dec 14). The §7 decision is still open.
6. The text uses CIs implicitly ("reliably"). This is consistent with the decision to keep the significance marks without printing intervals.

## 5. AutoMetrics (Ryan et al., ICLR 2026), the "similar paper"

**What it does.** It builds metrics from a 48-metric bank plus generated LLM-judge criteria and fits them by regression to fewer than 100 human labels. It reports Kendall τ with humans (criterion validity). For construct validity it uses Sensitivity and Stability: an LLM generates worse-quality versions of outputs, and hand-written transformations make same-quality versions.

**Overlap with us.** Its Sensitivity score assumes that every LLM-degraded output really is worse. That is our assumption A1, and we show that it fails, as collisions, for some generators.

**Difference.** It builds new metrics. We audit the validation evidence itself.

**Use.** One sentence in Related Work. It also shows that A1-type assumptions now appear in A* venues.

## 6. ACL skills (added to `.claude/skills/`)

These are the 12 `acl-*` skills from brycewang-stanford/Awesome-Journal-Skills (MIT); see `.claude/skills/ACL-SKILLS-SOURCE.md`. One point matters now: `acl-experiments` lists confidence intervals as the ACL review standard for metric-correlation claims. Weigh that against the decision not to print CIs.
