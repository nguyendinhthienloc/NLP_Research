# Revision tasks after Review v2 (2026-12-14)

**Archived instructions.** These tasks followed the [second Opus review](Opus_review_v2_2026-12-14.md). Use the [team checklist](../TODO.md) for current work.

**Rules for every task:**

- Work on cached data only; no GPU and no paid API calls (Task C writes a script but never runs it with a key).
- Seeds are fixed; outputs are CSVs produced by scripts (no hand-typed numbers, per `AGENTS.md`).
- Append one `docs/RESEARCH-LOG.md` entry per task.
- Do not edit `paper/` (only Task G does, after A, B and E finish).
- Commit nothing; the human reviews first.

| Task | Needs | Touches | Can run in parallel with |
|---|---|---|---|
| A. New checks on cached data | — | `scripts/run_revision_extra.py`, `results/revision/extra_*` | B, C, D, E, F |
| B. Known-truth simulation | — | `scripts/sim_known_truth.py`, `results/revision/sim_*` | all |
| C. Exp B preparation | human approval of the protocol text | `scripts/expb_*.py`, `notes/expb_prereg_draft.md` | all |
| D. Literature: who uses MC-style validation | web | `notes/lit_mc_practice.md` | all |
| E. Section 7 ranking-recovery target | — | `scripts/ppi_ranking_recovery.py`, `results/revision/ppi_rank_*` | all |
| F. Housekeeping prep | — | `scripts/build_anon_archive.py`, `notes/housekeeping_report.md` | all |
| G. Paper text rewrite | A, B and E finished; owners' decisions | `paper/` | none |

---

## A. New checks on cached data

**Goal:** turn the review's numbers into script outputs, and add the missing sensitivity checks.

1. **Length vs. collisions without pseudo-replication:**
   - Spearman correlation on the 42 QA files only (expect ρ ≈ −0.20, p ≈ 0.21).
   - The same correlation within CUS-QA.
   - R² of generator vs. length group across the QA files (expect ≈ 0.83 vs. 0.12).
   - A model with generator and dataset effects, giving the length coefficient with a CI.
   - Input: `rev3_length_vs_collisions_48files.csv`.
2. **Keep-one row-drop variants:** for each collision group, keep one row, labelled with (a) the lowest level and (b) the highest level. Compute MC with paired 95% CIs (same unified bootstrap, seed 20261205) next to the current all-rows-dropped version.
3. **Two-level bootstrap for the headline Δs** (refs + human units + families, seed 202612142):
   - MOCHA Qwen3-30B zs row-drop Δ (−0.240);
   - RoSE Qwen3-30B zs Strat-MC Δ (+0.734);
   - RoSE Llama 3.3 fs Δ (−0.203);
   - RoSE Scout fs Δ (−0.147).
   - Also run a leave-one-family-out jackknife for the same four.
4. **Mixed-direction injection:** print the medians and 95% bands from `rev4_expA_empirical_injection.csv` in a table ready for the paper.
5. **ICC with honest inference:** recompute ρ(ICC, r_syn gap) with a cluster bootstrap over generators and families, replacing the naive p-values. Add a table of ICC means per dataset, showing that RoSE ICC is lower but its |ΔMC| is larger.

**Done when:** `results/revision/extra_*.csv` exist, the script runs end to end in under 10 minutes on CPU, and a short `results/revision/extra_summary.md` lists each number and its source file.

## B. Known-truth simulation for Strat-MC

**Goal:** show which estimator recovers a known truth. This replaces the "top-3 human overlap" argument (review F3).

- **Data:** 28 synthetic "metrics" with known within-reference sensitivity β_k. Their true ranking is the ranking of β_k.
- **Noise:** add reference offsets whose size differs by metric family (the heterogeneity in offset size is what the test is about), plus item noise.
- **Vary:** offset strength (0–3 SD), how much the offsets differ across families, N_ref (134, 500, 1,436), and levels per reference (6).
- **Measure:** Spearman correlation between each estimator's r_syn vector and the true β ranking, for pooled and stratified. Optionally add collisions (forward, reverse, mixed) at 0–60%.
- **Run size:** R = 200 per cell, seed fixed in the header.

**Done when:** there is a CSV plus one figure (recovery vs. offset strength, one line per estimator), and a 5-sentence summary of when stratification wins and when it doesn't. Report it honestly even if pooled wins somewhere.

## C. Exp B preparation (frontier generators)

**Goal:** be ready to run the moment the human approves the pre-registration and sets the keys.

1. **`notes/expb_prereg_draft.md`:**
   - design: 300 fixed MOCHA references, seed stated; 2 frontier models from different companies, plus optionally 1 open model; 2 prompt conditions (the baseline's exact prompts with one call per level, and one anti-collision prompt that generates all 6 levels at once);
   - hypotheses with numeric decision rules;
   - planned analyses: collision rate, near-duplicate rate, collisions by length bin, MC_all, row-drop and Strat-MC with paired CIs against the 6 existing generators on the same 300 references;
   - stopping rule (pilot of 50 references; stop if more than 10% parse failures);
   - how each outcome will be written up.
2. **`scripts/expb_generate.py`:**
   - targets any OpenAI-compatible endpoint through `--base-url`: the Alliance Aleph gateway (reuse the key handling from `run_x7_vulcan_judges.py`), vLLM on Colab, or a paid API later;
   - reads keys from the environment or from the git-ignored `.env` and never prints them;
   - `--dry-run` prints the call count, token estimate and the exact model IDs;
   - resumable, logs raw responses, pins model versions.
   - Baseline prompts: `results/revised_x/todo_b_baseline_prompts_and_b2_licenses.md`.
3. **`scripts/expb_score_and_analyze.py`:** tested on the existing 6 generators restricted to the same 300 references, so it is proven before any new data exists.

**Done when:** the dry run works, the analysis script reproduces the existing generators' numbers on the 300-reference subset, and the pre-registration draft is ready for the team to approve before Dec 16.

## D. Literature: is MC-style validation a real practice?

**Goal:** answer the reviewer question "who relies on this?"

- Find papers (2023–2026) that validate a synthetic or perturbation benchmark by how well its metric ranking agrees with a human ranking, or that certify metrics for low-resource languages from synthetic data alone.
- For each paper, record: the claim, the validation statistic, the venue, and a verified link.

**Done when:** `notes/lit_mc_practice.md` lists every paper found with verified links, gives a one-paragraph verdict (practice is widespread, emerging, or rare), and suggests a sentence for the intro. Report "rare" honestly if that is what you find.

## E. Section 7 ranking-recovery target

**Goal:** check whether calibration helps recover the human *ranking* of metrics, not just their levels (review M6).

1. Check whether the per-draw, per-config estimates were saved (`results/phase2/`, `results/revised_x/x8_*`).
2. If they were, compute, per method (proxy-only, human-only, standard PPI, power-tuned) and per n, the Spearman correlation between the estimated and full-pool r_hum vectors (mean and spread over R).
3. If they were not, rerun only the estimator on the cached judge scores (CPU), with the same seeds.

**Done when:** there is a CSV plus a recommendation: keep Section 7 (it helps recover the ranking), or cut it to one paragraph.

## F. Housekeeping preparation

1. List every number typed into the prose of `paper/sections/*.tex`, mapped to its source CSV. Propose macros generated by a script (as for Figure 1). Do not edit `paper/`.
2. **`scripts/build_anon_archive.py`:** build an anonymous code and data zip that excludes `docs/`, `notes/`, `% Owner` comments, `08-multilingual.tex`, `x10_blind_package_for_Triet.zip`, and anything containing author names. Grep the result for names and emails.
3. Verify the PPI++ venue and every 2025–2026 bib entry against primary sources; list the problems.

**Done when:** `notes/housekeeping_report.md` and the archive script exist, and the grep comes out clean.

## G. Paper text rewrite (after A, B and E; owners decide the framing)

- Rewrite around "MC does not detect broken labels".
- Drop the length "law"; describe row-drop correctly; mark injection results as exploratory.
- Grade H1 honestly and give a date for each hypothesis.
- Use one estimator per comparison.
- Cut the abstract to ≤ 200 words.

Owners review every section before anything is committed.

---

## Human-only (agents cannot do these)

- Approve Task C's pre-registration and freeze `protocol.md` by **Dec 16**.
- Put the API keys in `.env` and launch the paid Exp B run.
- **X10 human check.** Fix the package first; see the X10 section below.
- Decide the framing and title; each section owner signs off.
- Anonymous hosting account, ARR checklist, registration.

## X10: what it is and what to fix before using it

**What it does:**

- The paper reports near-duplicate rates (for example 29.8–71.3% on MOCHA) from an edit-similarity threshold of 0.90.
- A near-duplicate is only a *label error* if the two texts really have the same severity. "Hitting the ball twice" vs. "once" is 97% similar, yet the two are legitimately different levels.
- X10 measures what share of the near-duplicate pairs are real label failures (equivalent or minor_surface) and what share are fine (distinct_severity).
- Without it, the near-duplicate numbers are unvalidated. With it, "collisions are a lower bound" becomes a measured fact.
- It is also the paper's only human evidence on the labels.

**Problems in the current package (`results/revised_x/x10_blind_package_for_Triet.zip`):**

1. **It is not blind.** The instructions use 5 of the 50 sampled pairs as worked examples, with their answers (George Attla #14, living room #6, prisoner door #17, Northumberland #9, ball twice/once #13). Replace them with pairs that are not in the sample.
2. **One annotator only.** κ needs two independent annotators, ideally not the people who wrote the claims. Send the same blind file to a second person.
3. **Too small for a precise number.** n = 50 gives a 95% CI of about ±14 points on any share. That is fine as a sanity check; use 100–150 pairs if you want a citable rate.
4. **It doesn't test the main assumption.** It checks near-duplicates only, not whether the distinct texts realize their requested severity (A1 in general). Say so in the paper.
