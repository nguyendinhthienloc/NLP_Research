# Tough Review: "When Noise Improves Evaluation: Rethinking Synthetic Meta-Evaluation in NLP"

Reviewed: every section, table and figure in `paper/`, plus `docs/protocol.md` (your pre-registration) and `docs/plan.md`.

## Verdict in one paragraph

The core idea is good and timely: **agreeing with human rankings does not prove a synthetic benchmark is valid.** The reproduction is clean, the provenance is better than most papers, and the injection experiment is clever. **As written, though, I'd expect reviewer scores around 2.5–3.0 out of 5 (borderline Findings, not main track).** The three biggest risks: (1) all the collision evidence comes from **one released dataset from a student-workshop (SRW) paper**, and the well-known benchmarks (DHP, Dual-Perspective) have **0% collisions**; (2) several headline claims count point estimates that **your own pre-registration says you may not report as "MC moved"**; (3) the paper tries to make 4 contributions in 8 pages, so each feels thin and the text is packed with numbers.

> [!IMPORTANT]
> No change can *guarantee* acceptance at an A* venue. Reviewers are noisy. What you can do is remove every easy reason to reject. The list below is ordered by how likely each problem is to get the paper rejected.

---

## 🔴 Fatal-level problems (fix these or expect rejection)

### F1. "This is a bug in one dataset, not a general problem"
- All synthetic MOCHA sets come from **one release** (Eigler et al., ACL 2026 **SRW**). CUS-QA comes from the same group.
- The two established benchmarks you audit show **almost no collisions**: DHP 0–1%, Dual-Perspective 0.0%. RoSE is 0–1% too.
- A reviewer will write: *"Collisions are a quality problem in one weak pipeline. Well-built benchmarks don't have it. Finding I doesn't generalize."*
- Your Limitations section even says: "we re-ran no generator."

**What to do (pick at least one):**
1. **Generate new data.** Re-run perturbation on MOCHA (and one more short-text task) with 2–3 other prompting styles, such as DHP-style and Dual-Perspective-style prompts, plus at least one strong model. Show that collisions still appear in short-text QA. This is the single most valuable addition.
2. **Show the cause.** Plot collision rate against reference length across *all* datasets. If short texts → more collisions, you have a general law ("you can't make 6 distinct severity levels from a 5-word answer"), not a one-dataset bug.
3. Reframe Finding I around **"MC is not monotone in label quality"**, which is general, and treat collisions as one real-world example of that.

### F2. Your claims break your own pre-registration
- `protocol.md` says: *"An inconclusive set is never reported as 'MC moved'."* The H2 result was **1 different, 2 equivalent, 3 inconclusive**.
- But the abstract, intro, Table 1 caption and conclusion all say: *"removing colliding references lowers MC for 2 of 6 and raises it for 4 of 6."* That counts **point estimates** of sets your rule calls inconclusive or equivalent. Section 4.5 itself admits only Qwen3-30B zs has an interval that excludes zero.
- **H3 drifted.** H3 was pre-registered on the **shared clean intersection** (134 refs) at p = 0.3. The pilot **failed** (+0.018). You then ran all 6 generators on **per-generator** clean subsets and now report "H3 holds on Scout fs (+0.109)". A careful reviewer will call this forking paths: one pass out of six after the planned test failed.
- **H1** (PPI++ beats human-only at n = 50 on MOCHA, **RoSE**, SEAHORSE, Holm-corrected) is never reported as a test. The paper uses SummEval instead of RoSE. Holm correction is never mentioned.

**What to do:**
- Rewrite every "2 of 6 / 4 of 6" sentence as: *"Collision filtering changes MC significantly for 1 of 6 generators (Qwen3-30B zs: −0.33); 2 are equivalent and 3 are inconclusive."* That is honest, and it is still a striking result.
- Report H1, H2 and H3 **exactly as pre-registered**, in a small table (hypothesis → rule → outcome). Then label everything else **exploratory**. Log the H3 subset change and the RoSE→SummEval swap as **Protocol Deviations** in `research-log.md` before the Dec 16 freeze.
- Reviewers *reward* honest pre-registration reporting. Right now it looks like quiet cherry-picking, which is far worse.

### F3. The RW-MC "neutralizes noise" result is circular
- In the injection experiment you **copy score vectors**, which creates byte-identical duplicates. RW-MC down-weights references **with byte-identical duplicates**. So RW-MC removes exactly the references you damaged. Of course it "neutralizes the shift" (Figure 2 caption, H3 second clause).
- RW-MC also sits within 0.03 of plain filtering for all 6 generators, so it adds almost nothing over "just drop colliding references".

**What to do:** either (a) inject **near-duplicates or semantic failures** that RW-MC cannot see and report honestly that it fails, or (b) drop the "RW-MC neutralizes" claim and present RW-MC as soft filtering. Don't sell it as a method contribution.

---

## 🟠 Major problems (each one costs you about half a point)

### M1. The title says the opposite of your claim
- Title: *"When Noise Improves Evaluation."* Abstract: *"noise can raise the score, **not** the validity."*
- Also, reverse collapse **lowers** MC on all 6 generators. So noise doesn't "improve" anything; it moves MC in a direction you can't predict.
- **Fix:** something like *"Agreement Is Not Validity: Label Noise and Aggregation Distort Synthetic Meta-Evaluation"* or *"Meta-Correlation Is Not Monotone in Label Quality."*

### M2. "Higher agreement with humans is bad?" needs a sharper argument
A reviewer will ask: *if noise makes the synthetic ranking closer to the human ranking, why is that a problem?* Your mechanism (Section 4.6) shows noise hurts BLEU most, and humans already rank BLEU low. So noise "helps" by luck of alignment.
- **Say this clearly in one sentence early on:** MC is used to *certify* a benchmark before using it where humans don't exist. If worse labels can produce higher MC, MC cannot certify anything.
- **Make the mechanism predictive:** from family sensitivity plus the human ranking, predict the *sign* of ΔMC for each generator and direction *before* you look at it, then check. Right now the "mechanism" is a post-hoc story for one generator.
- **Which direction are real collisions?** You say forward/reverse "explains why real collisions move MC both ways", but you never show that real collisions are a mix of forward and reverse. Classify real colliding pairs (does the shared text look like the level-ℓ edit or the level-ℓ+1 edit?) and test whether the mix predicts each generator's ΔMC.

### M3. MC itself is a fragile statistic, and that may explain a lot
- MC is a Spearman correlation over **28 configurations that are really 7 families** (4 near-copies each). On RoSE and CUS-QA it's **12 lexical configs ≈ 3 families**. Intervals are 0.18–0.29 wide.
- A reviewer may say: *"Your 'distortions' are what you get from correlating 12 almost collinear numbers."* RoSE pooled MC = 0.091 has CI [−0.04, 0.29].
- **Fix:** (a) run the random-subset null for **all 6 generators**, not just Qwen3-30B zs; (b) add a **family-cluster bootstrap over metric configurations**; (c) show headline results still hold at family level, or say clearly where they don't.

### M4. Finding II (pooled vs. stratified) is half-known, and you don't say what to do
- You concede "aggregation sensitivity is not new" (Gao et al. 2025). This is the classic **ecological fallacy / Simpson's paradox** (Robinson 1950), and it isn't cited.
- Proposition 1 ("monotone maps preserve ranks") is trivial. Calling it a "Formal Sanity Property" with a proof invites "the theory is trivial" comments. Make it a one-line remark.
- You say again and again *"neither estimand is correct"*, *"not a correction"*, *"no external reference value."* Then a practitioner learns nothing. **Take a position:** synthetic benchmarks ask *"can the metric separate severity levels of the same reference?"*, so the within-reference estimand matches the design. Back it with your decision-level result (RoSE: stratified picks chrF, 3/3 top-3 human overlap; pooled picks ROUGE-2, 0/3), extended to **all generators and datasets with CIs**.

### M5. Section 7 (PPI calibration) feels like a different paper
- Gains are small: **≤4.5% outside MOCHA, inside Monte Carlo noise** (your Appendix J says |z| < 1.1).
- **Proxy-only, with zero human labels, beats your method by about 2.4×** with Llama-3.1-8B (0.033 vs. 0.080 RMSE). A reviewer will notice that first.
- Coverage is **below 95% in 23 of 28 cells** (down to 90.2%), and the Spearman adaptation has no theory.
- "Judge quality governs efficiency, ρ = 0.961" over 15 cells is what PPI theory already predicts (variance reduction grows with proxy correlation). It's not a new finding.
- Judges are 4-bit 7B–27B open models with human correlation 0.27–0.48. In 2027 reviewers will ask: *where's a frontier judge?*

**Options:** (a) **cut it** to half a page plus appendix and use the space for F1/M2 (my recommendation), or (b) strengthen it properly: compare to stronger baselines (bias-corrected proxy, stratified PPI, bootstrap PPI), fix coverage, add one strong judge, and connect it to synthetic benchmarks. For example, use PPI to estimate **MC itself** (the actual target of this paper), not each metric's ρ_hum.

### M6. The Vietnamese section is filler
- It is one tokenizer comparison, Δρ = +0.030, no intervals, and the paper itself calls it "not a contribution".
- It has nothing to do with *synthetic* meta-evaluation. Your own plan had a better version: **H8, tone-mark perturbations as synthetic severity levels**. That ties directly to the paper's theme.
- **Fix:** run the H8 version (synthetic tone-mark damage, with CIs) or move it fully to the appendix.

### M7. Missing human validation of labels
- The `\tbd{X10 manual check}` is still pending. The paper's whole point is "labels may be wrong", yet no human ever looked at a label.
- **Fix (cheap, high value):** have 2 people (ideally not authors) label 150–200 sampled perturbations: *is the requested severity realized?* Report agreement (κ) and the share of invalid labels **beyond** exact collisions. This turns "collisions are a lower bound" from a guess into a measured fact.

---

## 🟡 Writing and presentation (easy wins)

1. **Too many numbers.** The abstract has 25+ numbers; most sentences carry 4–8. Rule: **one headline number per claim** in abstract and intro; everything else goes to tables.
2. **Too many estimators.** MC_all, MC_filt, MC_inter, RW-MC, Strat-MC, Strat-RW-MC, Family-MC, DHP_RW, Dual_RW. Keep 3 in the main text (pooled, filtered, stratified). Move the rest to the appendix.
3. **Too much hedging.** "not a test", "consistent with", "sensitivity analyses, not corrections", "we claim no new framework", "not a validated instrument", "within the released sets and tested combinations". One honest scope paragraph is enough. Constant hedging tells reviewers you don't believe your own results.
4. **Contributions contradict the text.** C3 promises mitigations that "establish their benefits"; Section 6 says they're "sensitivity analyses, not corrections." Pick one.
5. **"H3" shows up in Section 4 with no explanation.** Define your hypotheses in the main text or don't mention them.
6. **Two versions of the injection experiment.** Main text: R = 200, 95% bands, all 6 generators (+0.060). Appendix D.1/D.3 and Table D: R = 50, 90% bands, one generator (+0.056). Delete the old pilot or label it clearly.
7. **Inconsistent numbers across sections.** Abstract "≤4.5% on SummEval" vs. Section 7 "SummEval gains reach 4.4–4.6%". The −0.331 change uses a 90% interval "from a separate bootstrap run" while everything else is 95%. Unify.
8. **Figure 1(b) is "illustrative, its bars are real".** Confusing. Make it either a real plot or a clearly labeled toy.
9. **Judge prompt mismatch.** The judge compares candidate vs. "reference meaning" (truncated to 1,200 characters), but SummEval/SEAHORSE human scores measure other things (e.g., SEAHORSE Q4/Q5). Say which human score is the target and why the prompt fits it.

## 🟡 Related work gaps (verify each before citing)
- Ecological fallacy / Simpson's paradox: Robinson (1950); Simpson (1951). This is exactly your pooled-vs-stratified issue.
- Perturbation / challenge sets for metrics: **DEMETR** (Karpinska et al., EMNLP 2022), **ACES** (Amrhein et al., WMT 2022).
- Item-grouped segment-level correlation in the **WMT Metrics shared tasks** (WMT23 onward). This is common practice that matches your "stratified" estimand.
- The **learning-with-noisy-labels** literature, so a reader sees you know the ML side.
- Construct validity / measurement in NLP evaluation, beyond the one Xiao et al. citation.

Related Work is currently about 10 citations. A* reviewers expect a broader, more confident positioning.

---

## ⚪ Housekeeping before submission
- [ ] `\todo{A: anonymous code and data release link}` in Appendix A.
- [ ] `\tbd{X10 manual check}` in Appendix C.
- [ ] Table/figure files say **"Owner: UNASSIGNED (AI rewrite, pending human owner)"**. `AGENTS.md` requires a human owner per section.
- [ ] The research log's last entries are **"Pending human review"**. The ethics statement says a human must clear the AI rewrite before submission.
- [ ] 4 `VERIFY` notes in `custom.bib` (including a venue/year question for PPI++).
- [ ] One overfull hbox (4.25pt) in the build log.
- [ ] Log the H3 subset change and the H1 dataset swap as Protocol Deviations **before the Dec 16 freeze**.

---

## What I would do, in order

| # | Action | Effort | Impact |
|---|--------|--------|--------|
| 1 | Rewrite claims to match pre-registration (F2); add H1–H3 outcome table; log deviations | 1 day | Avoids an integrity-based reject |
| 2 | New title + one-sentence thesis "MC is not monotone in label quality" (M1, M2) | ½ day | Clearer story, stronger first impression |
| 3 | Collision rate vs. text length across all datasets (F1.2) | 1 day | Turns a dataset bug into a general law |
| 4 | Re-generate perturbations with 2–3 other pipelines/models on short-text QA (F1.1) | 1–2 weeks | **Biggest acceptance boost** |
| 5 | Human label-validity audit, 150–200 items, 2 annotators, κ (M7) | 3–5 days | Grounds the whole paper in human evidence |
| 6 | Fix circular RW-MC test; null + family-cluster bootstrap for all generators (F3, M3) | 2–3 days | Removes easy statistical attacks |
| 7 | Predict ΔMC sign from the mechanism, then test it; classify real collision direction (M2) | 3–4 days | Makes "mechanistic evidence" real |
| 8 | Shrink PPI and Vietnamese sections; use the space for 3–7 (M5, M6) | 1–2 days | Focus = higher scores |
| 9 | Writing cleanup: numbers, notation, hedges, related work (Writing list) | 2–3 days | Readability |
| 10 | Housekeeping checklist | ½ day | Avoids desk-reject risks |

If you can only do three things: **#1, #3 + #4, and #5.** Together they answer the questions reviewers are most likely to ask: *"Is this general?"*, *"Is this honest?"* and *"Did any human check the labels?"*
