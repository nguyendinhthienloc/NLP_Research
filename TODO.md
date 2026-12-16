# TODO

## Team proposal · 2026-12-17 · Verify and repair synthetic benchmarks

**Can we restore a meaningful quality difference when two requested severity levels produce the same answer?** Keep the paper focused on three contributions. Show where labels fail, explain why ranking agreement can miss those failures, then test a repair pipeline. The third contribution would replace PPI++ in the main text if the evidence supports it. Team review is pending.

- [ ] **Start with cached outputs.** Reuse MOCHA answers and scores for unchanged items. Keep the Colab judge outputs, PPI++ results and Vietnamese experiments. Existing judge scores on real outputs cannot verify new synthetic pairs.
- [ ] **Build the pipeline.** Generate answers, flag duplicates, then ask an independent verifier to compare randomized answers against the source without seeing their requested levels. Retry failed comparisons with a targeted factual edit. Recheck the result and allow fewer levels when a meaningful distinction is impossible. Log every attempt, rejection and cost.
- [ ] **Agree on the test before new runs.** Set aside unseen sources. Fix the human rubric, decision criteria, budgets and stopping rule. Compare original generation, a distinct-wording prompt, random retry, verification alone and targeted repair at matched cost. Keep the tested metrics out of the verifier.
- [ ] **Validate with blinded readers.** Count confirmed quality differences per 100 original attempts, including failures. Report ties, coverage, cost and whether selected metrics agree better with held-out human ratings. Report all settings, including negative results.
- [ ] **Choose the paper after evaluation.** Promote repair only if readers confirm a meaningful gain over simple retries at comparable cost and the downstream metric-selection results support the claim. Otherwise lead with the reliability audit and report the repair outcome. Preserve H1–H3, deviations and PPI++ undercoverage in the appendix. Keep aggregation and suite sensitivity as diagnostics.

This proposal leaves the current protocol and the hold on paid generation unchanged. See the [decision log](docs/plan.md#decision-log) and [research log](docs/research-log.md).

---

Last updated: 2026-12-14 · Branch: `paper-correctness-pass-2026-12-14`
The old completed checklist (X1–X12) is in git history (commit `2276bd5` and earlier).

**Who:** 👤 you · 👥 team · 🤖 an AI agent can do it

---

## 0. Loc's comments (Dec 14) — decide these first

They change the scope of §1, §3 and §5 below. Items marked *on hold* wait for these decisions.

- [ ] 👥 **Rewrite the motivation** with anh Lộc's help. The Dec 14 version is a draft again.
- [ ] 👥 **Is the API run (Exp B) needed?** Decide before the Dec 16 freeze: if it is dropped, do not freeze its pre-registration (§1) and skip §3.
- [ ] 👥 **Generalize another way:** cover more AI tasks, not only QA and summarization. Check first which released synthetic benchmarks with human ratings cover other tasks (e.g. DHP, already audited).
- [x] 🤖 **Find more related work for the Introduction.** *Done Dec 14: 41 verified papers in the Drive sheet (#34–74); summary in `notes/lit/llm-judge-lit-review-2026-12-14.md`.*
- [ ] 👤 Check the new sheet rows. *(The 4 the intro uses are already in `paper/custom.bib`.)*
- [x] 👥 **Adopt Hoang Loc's suggested Introduction** after fixing the 5 points in `notes/lit/llm-judge-lit-review-2026-12-14.md` §4. *Done Dec 14 in `01-introduction.tex`; 4 new bib entries.*
- [ ] 👤 Owner D and Hoang Loc: read the new Introduction (AI-adapted, pending human review).
- [x] 🤖 **Survey fixes for LLM-as-a-judge.** *Done Dec 14: 7 families, notes §2. Only the statistical-correction family is in our scope (§7).*
- [x] 👥 **Drop the Vietnamese dataset** from the **paper** *(decided and done Dec 14; branch `paper-drop-vietnamese-2026-12-14`)* (SEAHORSE VI, §8 and its appendix; the intro also names Vietnamese). *Decided after the meeting (Dec 14): the course report and the slides keep the Vietnamese parts (they count for the course grade). Both now say the paper leaves Vietnamese out and that the team ran SEAHORSE VI itself (Dec 14).*
- [x] 👥 **Confidence intervals: drop** (anh Cao Hoang Loc, Dec 14). *Done in the paper, Dec 14:* printed 95% CIs removed from text, tables and Figure 1; the `*` marks (CI excludes 0) stay. Not changed: injection bands (Fig. 2/3, Table D), PPI coverage, the report and the slides.

## 1. Before Wednesday, Dec 16 (seminar + protocol freeze)

- [ ] 👥 **Team meeting:** decide the §0 items; if Exp B stays, approve its pre-registration and choose Claude Opus 5.5 or Fable 5.2.
- [ ] 👤 *(on hold: §0 API decision)* **Freeze Exp B:** copy `docs/expb_prereg_draft.md` (from the "Marker" line) into `docs/protocol.md` and commit. The run script refuses paid calls until this is done.
- [ ] 👤 **Rehearse the slides** with `slides/script.md` (about 14 min).
- [ ] 👤 **Ask the teacher** the three questions on slide 17 (models, decoding, priorities).
- [ ] 👤 **Prepare a Q&A answer:** "Is this only one protocol's problem?" (DHP and Dual-Perspective have ≤ 1% collisions; the problem appears where generators produce short outputs, and MC would not catch it anywhere; Exp B tests other generators).
- [ ] 👤 **Drive cleanup:** delete the old `x10_blind_package_for_Triet.zip`.
- [ ] 👤 **Send Triet** his X10 sheet link and the guide.

## 2. Human label check (X10)

- [ ] 👤 Triet labels his 50 pairs.
- [ ] 👤 You label your 50 pairs, without looking at Triet's.
- [ ] 🤖 Compute agreement (κ) and the tally; fill the `\tbd` in the paper's appendix.
- [ ] 👤 Keep the answer keys local (the repo is public; they are git-ignored).

## 3. Exp B: frontier-model API run *(on hold: §0 API decision)*

- [ ] 👤 Add `ANTHROPIC_API_KEY` and `GEMINI_API_KEY` to `.env`.
- [ ] 👤 Run the dry run, then the 42-call cost pilot (about $0.18, at most $1.84).
- [ ] 👤 Run the main run. The script picks 300 or 150 references by the pre-registered budget rule ($50 cap).
- [ ] 🤖 Score, test HB1/HB2, and add the results to the paper and the report.

## 4. Course report (`report/`)

- [ ] 👤 Add full names and student IDs.
- [ ] 👥 Rewrite the motivation paragraph with anh Lộc (see §0). *(Dec 14 draft is in the report and the paper)*
- [ ] 👤 Read it end to end; check every claim against the results.
- [ ] 👤 Check the course deadline and upload code and data to Drive (links are in §9).

## 5. Paper for ARR (deadline Jan 4, 2027)

### Experiments (cached data, no GPU)

- [ ] 🤖 **Known-truth simulation** for Strat-MC: plant a metric ranking, see which estimator recovers it (about 1 day).
- [ ] 👥 **Decide §7:** rewrite it around the ranking-recovery finding, or cut it to one paragraph.
- [ ] 🤖 If §7 stays: rerun `run_x8_x9_api_ppi.py` to add the ranking score for the 5 judges.
- [ ] 🤖 Optional: CUS-QA ceiling check (do the 12 lexical metrics rank alike?).
- [ ] 🤖 ~~Optional: cluster-aware test for the ICC p-values~~ Drop the ICC p-values (CI decision, §0).

### Writing

- [ ] 👥 **Reframe** title, abstract and intro around "MC misses broken labels" (owner D signs off).
- [ ] 👥 **Write a better motivation** with anh Lộc (see §0). *(Dec 14 draft in the intro)*
- [ ] 🤖 Cut the abstract to ≤ 200 words and ≤ 8 numbers (now 280 words).
- [ ] 🤖 Remove the top-3-overlap argument for Strat-MC (after the simulation).
- [ ] 🤖 Fix the remaining overclaims: "flipping the top generator", "confirmed", "confirms", "vanish completely", "severe".
- [ ] 🤖 Use one estimator per comparison (Table 2 CUS-QA, Table J).
- [ ] 🤖 Shrink the jitter test to one sentence; call §6 "recommendations"; fix the "stratified LOFO is narrower" claim.
- [ ] 🤖 Call the ICC result descriptive, not a mechanism.
- [ ] 🤖 RoSE: add the per-config r_syn table and explain the near-ties.
- [ ] 🤖 Say that CUS-QA MC may be at a ceiling.
- [ ] 👥 Grade H1 honestly and add the date each hypothesis was written (Table A).
- [ ] 🤖 Add the Exp B and X10 results when they exist.

### Housekeeping (desk-reject risks)

- [ ] 🤖 Remove the `[TODO]`/`[TBD]` markers that still print in the PDF.
- [ ] 👥 Name one human owner per section (`% Owner` lines).
- [ ] 🤖 Fix the Ethics claim "every number is generated" (or generate the prose numbers).
- [x] 👤 Verify the PPI++ citation (venue and year). *Checked on Crossref Dec 14: Ann. Appl. Stat. 20(3):2235–2252, 2026, DOI 10.1214/26-AOAS2215; `custom.bib` already matches.*
- [ ] 🤖 Fix `paper/latexmkrc` so BibTeX finds its files (same fix as `report/latexmkrc`).
- [ ] 🤖 Build an anonymous archive for submission (no names, `docs/`, `notes/`, owner comments).
- [ ] 👥 Full human read-through of the paper.
- [ ] 👥 Review and merge `paper-correctness-pass-2026-12-14` once the section owners approve.
