# TODO

Last updated: 2026-12-14 · Branch: `paper-correctness-pass-2026-12-14`
The old completed checklist (X1–X12) is in git history (commit `2276bd5` and earlier).

**Who:** 👤 you · 👥 team · 🤖 an AI agent can do it

---

## 0. Loc's comments (Dec 14) — decide these first

They change the scope of §1, §3 and §5 below. Items marked *on hold* wait for these decisions.

- [ ] 👥 **Rewrite the motivation** with anh Lộc's help. The Dec 14 version is a draft again.
- [ ] 👥 **Is the API run (Exp B) needed?** Decide before the Dec 16 freeze: if it is dropped, do not freeze its pre-registration (§1) and skip §3.
- [ ] 👥 **Generalize another way:** cover more AI tasks, not only QA and summarization. Check first which released synthetic benchmarks with human ratings cover other tasks (e.g. DHP, already audited).
- [ ] 🤖 **Find more related work for the Introduction** (synthetic meta-evaluation, perturbation benchmarks, validity of LLM-as-a-judge). Add only verified entries to `paper/custom.bib`.
- [ ] 🤖 **Survey fixes for LLM-as-a-judge** (what methods suit it, and which ones our audit could recommend).
- [x] 👥 **Drop the Vietnamese dataset** from the **paper** *(decided and done Dec 14; branch `paper-drop-vietnamese-2026-12-14`)* (SEAHORSE VI, §8 and its appendix; the intro also names Vietnamese). *Decided after the meeting (Dec 14): the course report and the slides keep the Vietnamese parts (they count for the course grade).*
- [x] 👥 **Confidence intervals: drop** (anh Cao Hoang Loc, Dec 14). *Done in the paper, Dec 14:* printed 95% CIs removed from text, tables and Figure 1; the `*` marks (CI excludes 0) stay. Not changed: injection bands (Fig. 2/3, Table D), PPI coverage, the report and the slides.

## 1. Before Wednesday, Dec 16 (seminar + protocol freeze)

- [ ] 👥 **Team meeting:** decide the §0 items; if Exp B stays, approve its pre-registration and choose Claude Opus 5.5 or Fable 5.2.
- [ ] 👤 *(on hold: §0 API decision)* **Freeze Exp B:** copy `docs/expb_prereg_draft.md` (from the "Marker" line) into `docs/protocol.md` and commit. The run script refuses paid calls until this is done.
- [ ] 👤 **Rehearse the slides** with `slides/script.md` (about 14 min).
- [ ] 👤 **Ask the teacher** the three questions on slide 18 (models, decoding, priorities).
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
- [ ] 👤 Verify the PPI++ citation (venue and year).
- [ ] 🤖 Fix `paper/latexmkrc` so BibTeX finds its files (same fix as `report/latexmkrc`).
- [ ] 🤖 Build an anonymous archive for submission (no names, `docs/`, `notes/`, owner comments).
- [ ] 👥 Full human read-through of the paper.
- [ ] 👥 Review and merge `paper-correctness-pass-2026-12-14` once the section owners approve.
