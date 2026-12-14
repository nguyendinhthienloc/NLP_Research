# Review v2: "Agreement Is Not Validity: Label Collisions and Aggregation Distort Synthetic Meta-Evaluation"

**What I reviewed:** commit `808a17d` (Dec 14, 01:39), `paper/build/main.pdf` (22 pages), every section, table and caption, `results/revision/*.csv`, `rev_meta.json`, `scripts/run_revision_diagnostics.py`, `src/mcaudit/collisions.py`, `docs/protocol.md` and the research-log tail.
Items marked **(checked)** were recomputed from your CSVs or read from your code. Nothing was re-run.

## Verdict

- **Better than the last version on honesty.** You now have unified CIs, an H1–H3 table, row-drop, LOFO, Exp A and Exp D. The numbers I spot-checked match the CSVs.
- **Worse on the core claims.** Your new diagnostics weaken both headlines, but the text still tells the old story:
  1. The "structural length law" is really just RoSE vs. QA. Inside QA it disappears. Which generator you use matters far more than length.
  2. "Noise raises MC" only holds in a designed injection (forward direction, p = 0.6). With the real collision patterns and no assumed direction, MC barely moves. In real data, collisions reliably move MC in **1 of 12** generator–dataset cells, and Exp A cannot reproduce even that one.
  3. You use agreement with humans (top-3 overlap) to argue that Strat-MC is better. Your title says that exact reasoning is invalid.
- **Expected score now: Overall about 2.5 (borderline Findings).** Main is unlikely without new generation data and a reframe.
- **Good news:** your data supports a simpler and stronger claim (see "Reframe").

---

## 🔴 Fatal-level problems

### F1. The "reference-length law" is not supported as written (checked)

- It is called 48 files, but there are only **8 distinct length values**. All 6 MOCHA files share the same references (3.79 words), all 6 RoSE files share 54.69 words, and CUS-QA has 6 language/version groups. So n is about 8, not 48, and "p = 0.0009" is wrong.
- Remove RoSE, the only long-text set and a different task: across the 42 QA files, **ρ = −0.20, p = 0.21**. Within CUS-QA alone, ρ = −0.18, p = 0.28. Neither is significant.
- Across the 42 QA files, **generator identity explains 83% of the variance** in collision rate. Length group explains 12%.
- Within MOCHA the length-bin trend is real, but the generator effect is bigger. On 1–3-word answers, Llama 3.3 fs collides 21.4% of the time and Qwen3-30B zs 70.1%. The sentence "an LLM cannot reliably manufacture six levels from a three-word answer" is false for Llama 3.3 fs on 79% of those answers.
- Within-generator ρ is only −0.13 to −0.28, and the 11+ word bin has n = 24.
- DHP's QA split (Answer Equivalence) has 1% collisions. It has only 100 sources, and I did not check its answer lengths. If its answers are short, it is a direct counterexample.

**Fix:** drop "law" and "structural" everywhere (abstract, intro, §4.1, Limitations, conclusion). Write instead: *"Collision rate depends mainly on the generator; shorter references add risk (within MOCHA, 46.7% → 17.4% across length bins)."* Remove the 48-file p-value, or fit a model with generator and dataset effects. Report DHP QA answer length.

### F2. The real-data evidence that "noise raises MC" is close to zero (checked)

What your own numbers say:

- **MOCHA:** 1 of 6 generators changes reliably (Qwen3-30B zs).
- **CUS-QA:** collisions reach 28–69%, yet MC moves by at most 0.014 for all 6 generators. These are point estimates with no CIs.
- So collisions reliably move MC in **1 of 12** generator–dataset cells.
- **Exp A** injects Qwen3-30B zs's own collision pattern into its clean references and gets **+0.001**. It does not reproduce the −0.240. So even the one positive case is not shown to be caused by collisions, and §4.3 admits this.
- **"5 of 6 rise" depends on two choices you made:** forward direction, and adjacent-only collapse at p = 0.6. With real patterns at real rates, forward injection raises MC reliably for only **2 of 6** (Scout fs +0.137, Qwen3-30B fs +0.032).
- **The honest default is "mixed".** Byte equality cannot tell you which level the shared text really belongs to, so assuming forward is a choice. With mixed-direction injection, **no generator rises by more than +0.015** (medians), and Scout zs falls by −0.060.
- **The pre-specified test failed.** H3 (p = 0.3, shared subset) passed 0 of 6.
- Even so, the abstract, intro and conclusion all lead with "raises median MC on 5 of 6". That is the strongest of several designs, and the pre-specified design failed. A reviewer who reads Tables A and D will say exactly this.

**Fix:** state the injection result as what it is: *"In designed injections, MC can rise or fall as labels get worse, depending on the error direction."* Label it exploratory. Put the mixed-direction result in the main text. Stop implying that real collisions inflated real MC values.

### F3. The paper uses the reasoning it says is invalid

- **The thesis:** agreement with human rankings is not evidence of validity.
- **But two arguments rest on agreement with humans:**
  - §5.3 argues Strat-MC is better because its top-3 metrics overlap more with the human top-3 (3/3 vs. 0/3) and its pairwise concordance is higher.
  - §4.2 says filtering "doubles top-3 human overlap". That is a change of one config out of three.
- **The same yardstick cuts the other way:** Strat-MC *lowers* human agreement for 3 of 6 RoSE generators.
- **"Distort" assumes a true value.** You never define a ground truth that is independent of MC. Without one, you can show that MC is *sensitive* to these choices, not that one version is *wrong*.

**Fix:**
- Justify Strat-MC by design: the benchmark varies severity within each reference, so the estimand should too.
- Add a **known-truth simulation**. Build synthetic scores with known metric sensitivities plus reference offsets, then show that Strat-MC recovers the known ranking and pooled MC does not. This takes about a day on cached code.
- Delete the top-3-overlap evidence, or label it "illustration only".
- Retitle without "Distort", for example: *"Agreement Is Not Validity: Synthetic Meta-Correlation Misses Broken Labels."*

---

## 🟠 Major problems

### M1. Row-drop is described wrongly (checked in code)

- **What the paper says:** "removing only duplicated perturbation rows while keeping all 1,436 references fixed"; "composition-preserving".
- **What the code does:** `item_is_duplicated` uses `counts > 1`, which removes **every row in a collision group**, including the one a reader expects you to keep. For Qwen3-30B zs that is 2,458 of 8,616 rows (28.5%).
- **Why it matters:** the dropped rows come mostly from short references and low levels (L1 = L2 is the most common colliding pair). Row-drop therefore also changes the level mix and the short-vs-long mix. It is a milder version of the composition problem that filtering has, not a way of "holding references fixed".

**Fix:**
- Describe it accurately: "drops all colliding rows; references stay but lose rows."
- Add keep-one variants (keep the lowest level label, and keep the highest) as a sensitivity check.
- Remove the word "composition-preserving" everywhere, including the Figure 1 caption.

### M2. The ICC "mechanism" is mostly built in, and its p-values are wrong (checked)

- **It is close to automatic.** More between-reference variance weakens a pooled correlation with −ℓ, and stratifying removes that variance. So ICC tracking the stratified-minus-pooled r_syn gap is nearly guaranteed. It confirms the arithmetic, not a mechanism.
- **The p-values are invalid.** "p < 10⁻²¹" treats 240 cells as independent. They come from 6 generators, and each family has 4 near-identical configs.
- **The test that matters fails.** Generator-level ICC does not predict |ΔMC| (ρ = −0.33, p = 0.30; RoSE alone ρ = −0.54).
- **The pattern across datasets runs backwards.** RoSE has *lower* ICC (0.17–0.29) than MOCHA (0.39–0.50) but much *bigger* pooled-vs-stratified swings.
- **"Differential offsets across families" came after the failure.** It is an explanation added once the test had failed.

**Fix:** call ICC descriptive and drop "confirms". Drop the p-values or use cluster-aware tests. Say clearly that the MC-level mechanism is not shown.

### M3. RoSE's 0.091 → 0.825 swing rests on tiny differences (checked)

- For Qwen3-30B zs, pooled family-mean r_syn values are BLEU 0.700, chrF 0.694 and ROUGE 0.692, which is a tie. Stratified values are 11 of 12 configs inside 0.798–0.822.
- The 0.734 MC swing therefore comes from reordering numbers that differ by 0.01–0.03. The bootstrap says the order is stable across references, but reviewers will say that a Spearman correlation over near-ties magnifies tiny gaps.
- This supports your point that MC is fragile. It does not show that 0.825 is the right value.

**Fix:** put the per-config r_syn for this case in the appendix (it is already in `rev2_rose_per_config.csv`). Say plainly that MC is a rank statistic that can turn a 0.01 difference into a 0.7 swing.

### M4. You apply suite uncertainty to MC but not to your own claims

- Two-level CIs are 0.39–1.20 wide. Under them, almost no generator ranking means anything.
- But every headline Δ (−0.240, +0.734, −0.203, −0.147) uses fixed-suite CIs. You don't report whether they survive family resampling.
- The two-level design is unusual. Resampling 7 families with replacement duplicates configs, which creates ties in the Spearman correlation, and allows draws with only 2 families. A reviewer can call it over-conservative.
- "Flips the top generator" (RoSE) and "rank 1 → 3" (MOCHA) compare MCs whose CIs overlap heavily even with the suite fixed.

**Fix:** report paired Δ under the two-level bootstrap (or a leave-one-family-out jackknife) for the 4 headline numbers. Drop the "top generator" claims, or attach uncertainty to them.

### M5. H1 is graded too kindly; hypothesis dates are missing

- **The H1 rule:** PPI++ beats human-only on MOCHA, RoSE and SEAHORSE, with Holm correction.
- **What happened:** RoSE was replaced by SummEval, and Holm was skipped "because summarization deltas lie within MC noise". Skipping a test because it would fail reverses the purpose of pre-specification.
- **Honest outcome:** "Supported on MOCHA; not supported on SummEval or SEAHORSE VI; RoSE not tested." Not "Partial: 6/7 cells".
- **The freeze comes after the data.** `protocol.md` freezes on Dec 16, after almost all results exist. H2 was clearly fixed before its data. H1 and H3 were not; H3 was revised after H2 failed.

**Fix:** in Table A, give the date each hypothesis was written and the date its data was first seen. Otherwise "pre-specified" invites the question "specified when?".

### M6. Section 7 measures the wrong thing

- It reports RMSE of per-config r_hum, but this paper is about metric *rankings*.
- Proxy-only with the worst judge (Llama-3.1-8B, which puts 80% of its scores on one value) gets the best RMSE on summarization: 0.033 vs. 0.080. So the RMSE target rewards getting the overall level right, not the ranking.
- "Proxy-only is brittle" is supported only by a different proxy (char-F1). That is not a rebuttal.
- Stage II is never applied to a synthetic benchmark or to MC.

**Fix, pick one:**

- (a) Re-score §7 by ranking recovery: the Spearman correlation between the estimated and full-pool r_hum vectors, an MC-style target. If the per-config estimates for each draw are saved, this uses cached data.
- (b) Cut §7 to one paragraph plus the appendix, and drop C3.

### M7. Gaps reviewers will find quickly

- **No human has checked a single label.** X10 (50 pairs) is still TBD, in a paper about wrong labels.
- **All collision-heavy data still comes from one SRW release.** Exp B (new generation) is planned but not done. Without it, Main is unlikely.
- **CUS-QA MC may be at a ceiling.** It is 0.895–0.916 for all 6 generators, probably because 12 lexical configs from 3 families rank alike. Say so. Otherwise "MC barely moves despite 69% collisions" reads as a refutation of Finding I.

---

## Reframe (my strongest recommendation)

Your data supports a cleaner claim that needs no causal story: **MC does not detect broken labels.**

- **CUS-QA:** up to 69% of references have collisions, yet MC is 0.895–0.916 for every generator.
- **MOCHA:** the generator with the second-highest collision rate (Qwen3-30B zs, 58.8%) gets the highest MC (0.872).
- **Designed injections:** as labels get worse, MC can move either way.
- **Unrelated choices:** pooling and the choice of metric families move MC by 0.5–0.7.

**Conclusion:** MC cannot certify a synthetic benchmark, so check the labels directly. This is harder to attack than "noise inflates MC", and it fits your title.

---

## 🟡 Writing

1. **The abstract is 250 words with about 40 numbers.** Aim for ≤ 200 words and ≤ 8 numbers.
2. **Overclaiming words:** "structural law", "confirms", "completely blind", "severe", "Crucially" (twice), "doubling top-3 overlap", "flipping the top generator".
3. **Estimator mix-ups:**
   - Table 2 uses Strat-MC for RoSE and MOCHA but Strat-RW-MC for CUS-QA.
   - Table J uses Strat-RW-MC (0.615) for MOCHA Qwen3-30B zs, while the text uses Strat-MC (0.698).
   - Use one estimator per comparison.
4. **The jitter test is trivially true.** Any exact-match rule misses non-exact matches. Give it one sentence, not a finding.
5. **§6, the "audit protocol" (C2), is a 4-item list.** Nothing tests whether it improves decisions. Call it recommendations, or validate it.
6. **"Stratified LOFO is narrower" is shown only for the best case** (Qwen3-30B zs). For the Llama 3.3 generators on RoSE, the stratified LOFO ranges are not narrower in any useful sense.

---

## ⚪ Housekeeping (blocking)

- [ ] `[TODO]` and `[TBD]` still print in the PDF (Appendices A and C). This is a desk-reject risk.
- [ ] Every section's owner line says "D (coordinated team revision, pending human review)", and `tab4-ppi.tex` says "Owner: UNASSIGNED (AI rewrite …)". `AGENTS.md` requires a named human owner per section.
- [ ] **Human read-through.** The whole revision (about 3,500 changed lines) is one AI-assisted commit, and every log entry says "Pending human review". The Ethics section says humans take responsibility for the text, so a human has to actually read all of it.
- [ ] **The Ethics claim about numbers is not accurate.** It says "Every printed number is generated programmatically". The prose numbers in the abstract, intro and sections are typed into the `.tex` files. Either generate them as macros (as you did for Figure 1) or soften the sentence. `AGENTS.md` also forbids hand-typed numbers.
- [ ] **Before any source or code upload,** strip:
  - the `% Owner` comments;
  - `08-multilingual.tex`, which contains names;
  - `docs/`, since the research log contains names;
  - `x10_blind_package_for_Triet.zip`.
- [ ] **PPI++ venue** (*Annals of Applied Statistics*): the earlier review could not confirm it, and the log says it was verified. I did not re-check, so confirm it once more.
- [ ] **Anonymous code link.**

---

## Order of work

| # | Action | Effort | Why |
|---|---|---|---|
| 1 | Rewrite abstract, intro and conclusion around "MC does not detect broken labels"; mark "5 of 6" exploratory; add the mixed-direction result | 1 day | Removes the biggest honesty attack (F2) |
| 2 | Fix the length-law claims (F1) and the row-drop description, plus keep-one variants (M1) | ½ day | Both are factually wrong now |
| 3 | Known-truth simulation for Strat-MC; delete the top-3-overlap argument (F3) | 1 day | Removes the self-contradiction |
| 4 | Two-level Δ CIs for the headline numbers; reword ICC (M2, M4) | ½ day | Uses cached data |
| 5 | H1 wording and hypothesis dates (M5) | 1 h | Integrity |
| 6 | X10 tally with 2 annotators and κ | ½ day | First human evidence on labels |
| 7 | Exp B: new generation, including one anti-collision prompt | 2–4 days | The only realistic route to Main |
| 8 | §7: ranking-recovery target, or cut it (M6) | ½–1 day | Focus |
| 9 | Housekeeping | ½ day | Desk-reject risk |

**If you only do three: #1, #2 and #7.**

**Score estimate (heuristic, not a promise):**

- **Now:** Soundness 3 (2.5 if a reviewer checks the length law), Excitement 2.5, Overall 2.5.
- **After #1–#6:** Overall about 3, a solid Findings paper.
- **Main:** needs #7 to show collisions with other generators or prompts.
