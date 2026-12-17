# Research & AI Usage Log

Append-only chronological log of research decisions, experiments, findings, pivots, and AI-assisted work. Maintained per [`AGENTS.md`](../AGENTS.md) to ensure reproducibility and transparent AI disclosure under ACL/ARR research conventions.

## Entry Template

```markdown
### YYYY-MM-DD — [Category]: Short title
- **What / Artifacts:** ...
- **Rationale / Alternatives:** ...
- **AI Usage:** None | [Role: coding / debugging / polishing / diagramming / lit-search] — details
- **Verification:** [Gate / build / script check]; [Human-verified by <name> | Pending human review]
```

---

## Log

### 2026-11-28 — Decision: Project scope, protocol, and roles established
- **What / Artifacts:** Initialized repo layout (`paper/`, `slides/`, `docs/plan.md`, `docs/protocol.md`, `notes/baseline-review.md`). Commits `d31e797`–`e1a221b`.
- **Rationale / Alternatives:** Positioned as an empirical meta-evaluation paper (EN/CS audit + VI summarization transfer) rather than a new method paper or full VI QA+MT sweep, to fit the 8-week course timeline and Jan 31 completion target.
- **AI Usage:** Assisted with repository scaffolding, LaTeX template setup, and structuring plan/protocol documents from team decisions.
- **Verification:** Team planning session (Nov 28); human-verified.

### 2026-11-28 — Audit: External review audit of plan and protocol
- **What / Artifacts:** Updated `docs/plan.md` and `docs/protocol.md` (commit `745729f`). Adjusted EN human audit split to 40 Qwen + 10 Llama (power simulation), defined 3-outcome H2 rule, pinned Qwen3-30B-A3B-Instruct-2507 and Gemini 3.5 Flash-Lite, and split conflicting Python dependencies into three locked environments.
- **Rationale / Alternatives:** Addressed statistical power, sparse-metric inflation in stratified `r_syn`, and Gemini 2.5 rerouting risk.
- **AI Usage:** Assisted with power simulations, technical verification of model/environment constraints, and protocol revisions.
- **Verification:** Each audit item independently checked before adoption; human-verified.

### 2026-11-28 — Experiment & Finding: E1 complete (all 28 configs) & headline pivot
- **What / Artifacts:** Recomputed all 28 metric configurations (7 families × 4) on MOCHA validation (`scripts/e1_*.py`, `src/mcaudit/`, `results/e1/summary.md`, `slides/generated/e1_numbers.tex`, `slides/generated/e1_table.tex`). Commit `a4292fd`.
- **Rationale / Alternatives:** Gate G1 passed (`r_hum` within 0.0002 of released values; unfiltered `r_syn` within 0.0005 of paper Table 6). Removing collided references drops Qwen 3 30B zero-shot MC from `0.872` to `0.541` (`ΔMC = -0.331`, 90% CI `[-0.398, -0.233]`), flipping the best generator to Qwen 3 few-shot (`0.807`). Pivoted headline from *"MC can't see label noise"* to *"Label noise can drive MC; MC alone cannot certify a synthetic test set."*
- **AI Usage:** Assisted with E1 scoring/analysis pipeline implementation and LaTeX table generation scripts.
- **Verification:** Gate G1 exact reproduction passed; row-drop (`0.632`) and no-copy (`0.853`) sensitivity checks run; human-verified.

### 2026-11-28 — AI-Assisted: Dec 2 slide updates (names, course, E1 pipeline diagram) and governance rule
- **What / Artifacts:** Updated `slides/slides.tex` with team names (`Loc`, `Triet`, `Khoa`, `Tuan`), course (`Natural Language Processing`), and a TikZ vector diagram of the E1 audit pipeline (`How we tested it: the E1 audit pipeline`) linked directly to `slides/generated/e1_numbers.tex`. Added `AGENTS.md` and initialized `docs/research-log.md`.
- **Rationale / Alternatives:** Used native TikZ + auto-generated LaTeX macros instead of a static raster image so all displayed numbers remain script-backed and match Metropolis typography. Placed governance rule in root `AGENTS.md` for automatic cross-agent discovery.
- **AI Usage:** AI agent edited `slides/slides.tex`, authored the TikZ pipeline figure, compiled the Beamer PDF, and drafted `AGENTS.md` and this log per user request.
- **Verification:** `latexmk` LuaLaTeX build check and visual slide inspection; Pending human review.

### 2026-11-28 — AI-Assisted: Presentation script drafted for Dec 2 talk
- **What / Artifacts:** Created `slides/script.md` — a ~10-minute spoken presentation script (B1-level plain English, exact numbers from `slides/generated/e1_numbers.tex` and `results/e1/`) plus a Q&A cheat sheet aligned with `slides/slides.tex`.
- **Rationale / Alternatives:** Kept wording conversational and accessible for oral delivery while preserving exact methodological precision (e.g., clarifying that E1 reused the baseline's released damaged texts and recomputed the 28-config scoring/MC pipeline).
- **AI Usage:** AI agent drafted `slides/script.md` from verified repo artifacts per user request.
- **Verification:** Cross-checked all numbers against `slides/generated/e1_numbers.tex`, `results/e1/mc.csv`, `results/e1/gate_rsyn.csv`, and `notes/papers/eigler2026-llm-as-a-meta-judge.pdf`; Pending human review.

### 2026-11-28 — AI-Assisted: Verbatim E1 label-noise examples dumped and added to slides
- **What / Artifacts:** Created `scripts/e1_dump_examples.py` to extract verbatim MOCHA validation examples and extreme failure counts (e.g., in Qwen 3 30B zero-shot: 140/1,436 refs with <=3 unique texts/6, 319 L0=Ref verbatim copies, 27 L0=L5 identical pairs) into `results/e1/examples.md`. Added Example 2 (`source_index=531`) to Slide 3 and a dedicated 4-example backup slide (`Backup: verbatim examples of synthetic label noise`) in `slides/slides.tex`; updated `slides/script.md` accordingly.
- **Rationale / Alternatives:** Script-extracted verbatim examples provide concrete, auditable qualitative evidence alongside E1's aggregate MC table without exceeding the 10-minute main slide budget.
- **AI Usage:** AI agent wrote `scripts/e1_dump_examples.py`, updated `slides/slides.tex` and `slides/script.md`, and compiled `slides/build/slides.pdf` per user request.
- **Verification:** Script ran cleanly on `data/interim/e1/synthetic.parquet`; `latexmk` LuaLaTeX build and visual PDF check; Pending human review.

### 2026-11-28 — AI-Assisted: Expanded Slide 3 collision breakdown table
- **What / Artifacts:** Updated Slide 3 (*The crack*) in `slides/slides.tex` to report `2+ same`, `L1=L2` (%), and `L0=L5` (count) per generator from `results/e1/collision_pairs.csv` and `results/e1/examples.md`; rebuilt `slides/build/slides.pdf`.
- **Rationale / Alternatives:** Dropped the less intuitive "$\le 3$ unique texts / 6" column in favor of self-explanatory `L1=L2` and `L0=L5` columns so lecturers immediately grasp both frequency and severity.
- **AI Usage:** AI agent edited `slides/slides.tex` and recompiled `slides/build/slides.pdf` per user request.
- **Verification:** `latexmk` build + visual PDF inspection of page 4; Pending human review.

### 2026-12-08 — AI-Assisted: Mini literature review on LLM-as-a-judge
- **What / Artifacts:** Built a 37-paper reading list on LLM-as-a-judge in six groups (judge methods; biases; judges vs human labels; synthetic perturbation tests; multilingual judges and data; surveys), in the same column format as the team's "Papers by direction" sheet. Files: Google Sheet "Papers: LLM-as-a-judge (literature review)" (Drive id `1C4XgxNEajkXkE-u4ZrFQCqycQp5S2q5tLhkkClm9N2Y`), local copy `notes/llm-judge-papers-2026-12-08.xlsx`, synthesis `notes/llm-judge-lit-review-2026-12-08.md`.
- **Rationale / Alternatives:** Gives the related-work section and H7 (circularity) a checked starting list. Targeted selection, not a systematic search; a full search was not run.
- **AI Usage:** AI agent (Claude) selected the papers, wrote the one-line summaries from abstracts, and drafted the synthesis note (literature search, summarisation). No paper was read in full.
- **Verification:** Titles/years checked with the Semantic Scholar batch API; DOIs checked on Crossref; ICLR venues on OpenReview; CORE ranks on the ICORE2026 portal (all 2026-12-08). Open items listed in the note. Pending human review.

### 2026-12-12 — Decision: Consolidate literature review to Google Sheet only
- **What / Artifacts:** Removed local literature review files `notes/llm-judge-lit-review-2026-12-08.md` and `notes/llm-judge-papers-2026-12-08.xlsx`. Retained Google Sheet `1C4XgxNEajkXkE-u4ZrFQCqycQp5S2q5tLhkkClm9N2Y` as the sole location for the literature review.
- **Rationale / Alternatives:** Avoids local/remote drift and redundant copies of the reading list.
- **AI Usage:** AI agent removed the two local files and logged the change per user instruction.
- **Verification:** Confirmed files removed from `notes/`; Pending human review.

### 2026-12-12 — AI-Assisted: Refined seminar presentation for new course & literature constraints
- **What / Artifacts:** Reorganized and updated `slides/slides.tex` (16 frames total, compiled to `slides/build/slides.pdf`) to satisfy `LM-code_requirements.pdf` Section II (<=20 slides including Title & References; all 9 required seminar sections: Motivation, Problem Description with Scope/I/O/Example, Related Approaches comparing Meta-Judge + DHP + Dual-Perspective, Data, Proposed Method, Experimental & Evaluation Plan, Result Analysis Plan, Future Work, References) and Section III (ACL Short Paper, 4-page main content target). Retained all script-generated E1 macros (`slides/generated/e1_numbers.tex`, `slides/generated/e1_table.tex`).
- **Rationale / Alternatives:** Centered Related Approaches on the 2 highlighted papers (DHP Benchmark, Dual-Perspective) alongside the Meta-Judge baseline per user selection, rather than listing unrelated LLM-judge papers.
- **AI Usage:** AI agent edited `slides/slides.tex` and compiled `slides/build/slides.pdf` per user request.
- **Verification:** `latexmk` LuaLaTeX build exited 0 (16 pages); Pending human review.

### 2026-12-12 — AI-Assisted: Added acronym definitions and CORE-ranked reference slides
- **What / Artifacts:** Updated `slides/slides.tex` (17 pages total in `slides/build/slides.pdf`, <=20 limit) and `slides/script.md` to spell out technical acronyms on first use and split References into two slides with verified ICORE2026 ranks: Slide 15 (5 core papers/benchmarks used: Meta-Judge, DHP Benchmark, Dual-Perspective, MOCHA, SEAHORSE) and Slide 16 (broader CORE A*/A context from the 33-paper review: JuStRank, Multilingual Reliability, Confidence-Driven Inference, Self-Preference, JUDGE-BENCH, TrustJudge, Li et al. survey).
- **AI Usage:** AI agent edited `slides/slides.tex` and `slides/script.md` and recompiled `slides/build/slides.pdf`.
- **Verification:** `latexmk` LuaLaTeX build; Pending human review.

### 2026-12-12 — AI-Assisted: Added NLP & math metric slides (20 pages total) and script pronunciation guide
- **What / Artifacts:** Added 3 slides to `slides/slides.tex` (7c: lexical/surface metrics BLEU, chrF, ROUGE, METEOR; 7d: BERTScore/PhoBERT, BLEURT, COMET, LLM-as-a-Judge; 7e: Spearman $\rho$, $r_{\text{syn}}$, $r_{\text{hum}}$, $\text{MC}$, $\Delta\text{MC}$, Krippendorff's $\alpha$) bringing `slides/build/slides.pdf` to 20 pages total (exact max under `LM-code_requirements.pdf` Section II). Added a pronunciation guide and spoken sections for slides 13–15 to `slides/script.md`. Coloured all 12 cited papers in the Google Sheet (`LLM-as-a-judge` tab: 5 core yellow, 7 context green) via `gsheets` and fixed column overlap on Slide 11.
- **AI Usage:** AI agent edited `slides/slides.tex` and `slides/script.md`, formatted the Google Sheet via `gsheets`, and compiled `slides/build/slides.pdf`.
- **Verification:** `latexmk` LuaLaTeX build + visual inspection of Slide 11; Pending human review.

### 2026-12-12 — AI-Assisted: Reordered slides for beginner-friendly flow and removed E1–E5 jargon
- **What / Artifacts:** Reordered `slides/slides.tex` (20 pages total in `slides/build/slides.pdf`) so the lexical, BERT/neural, and math metric primers appear upfront (Slides 4–6) before Related Approaches, Data, and Audit Results; simplified wording for non-specialist peers; replaced `E1/E4/E5` codes on main slides with plain-English step names. Updated `slides/script.md` to match the 20-slide order while retaining the pronunciation guide.
- **AI Usage:** AI agent edited `slides/slides.tex` and `slides/script.md` and recompiled `slides/build/slides.pdf`.
- **Verification:** `latexmk` LuaLaTeX build exited 0 (20 pages); Pending human review.

### 2026-12-12 — AI-Assisted: Retained baseline framework slide, sharpened flaw critique, removed 4-page paper plan
- **What / Artifacts:** Updated `slides/slides.tex` (20 pages total in `slides/build/slides.pdf`) and `slides/script.md`: restored the dedicated Eigler et al. (2026) framework slide (0–5 damage levels, $\rsyn/\rhum/\MC$ equations, reported results), added a dedicated slide highlighting the 4 baseline flaws alongside DHP & Dual-Perspective, and removed the "4-page ACL Short Paper" / "possible paper baseline" framing in favor of course-project future directions beyond the baseline.
- **AI Usage:** AI agent edited `slides/slides.tex` and `slides/script.md` and recompiled `slides/build/slides.pdf`.
- **Verification:** `latexmk` LuaLaTeX build; Pending human review.


### 2026-12-12 — AI-Assisted: Removed repeated formulas on Slide 4a and early result spoiler on Slide 4b
- **What / Artifacts:** Updated `slides/slides.tex` and `slides/script.md` while keeping the `3c → 4a → 4b` order: replaced the 3 repeated equations ($\rsyn$, $\rhum$, $\MC$) on Slide 4a with a concise 3-step pipeline summary referencing Slide 3c, and removed the early `0.872 → 0.541` result spoiler from Slide 4b so the empirical drop lands on Slides 11–12. Recompiled `slides/build/slides.pdf` (20 pages).
- **Rationale / Alternatives:** Improves presentation pacing and avoids redundant notation across adjacent slides per external slide review feedback.
- **AI Usage:** AI agent edited `slides/slides.tex` and `slides/script.md` and ran `latexmk` per user request.
- **Verification:** `latexmk` LuaLaTeX build exited 0 (20 pages, zero overfull warnings on pages 7–8); Pending human review.


### 2026-12-12 — Pivot & Experiment: Reframed to Rank A/A* Method Paper (Noise-Aware & Debiased Meta-Evaluation) and ran E2–E6
- **What / Artifacts:** Created branch `method-pivot-noise-aware-meta-eval`. Added 4 modular method components in `src/mcaudit/` (`diagnostics.py`, `vi_metrics.py`, `estimators.py`, `ppi_meta.py`) and 5 independent scripts in `scripts/` (`e2_intersection_and_noise.py`, `e3_rw_and_baselines.py`, `e4_ppi_debiasing.py`, `e5_vi_seahorse.py`, `e6_public_audit.py`), generating verified CPU outputs in `results/e2/`, `results/e3/`, `results/e4/`, `results/e5/`, `results/e6/` without touching `scripts/e1_*.py` or `results/e1/`. Refactored `slides/slides.tex` (with a new 4-column TikZ Method pipeline diagram, zero spoilers on Slides 4b and 6, 20 pages compiled to `slides/build/slides.pdf`), `slides/script.md`, `docs/plan.md`, and `docs/protocol.md`.
- **Rationale / Alternatives:** Pivoted from a narrow empirical audit of Eigler et al. (ACL 2026 SRW) to an 80% Statistical Method + 20% Practical Tools paper directly addressing shared gaps of Eigler et al., DHP Benchmark (Findings NAACL 2025), and Dual-Perspective (ACL 2025). Eliminated author-run blind human rating to prevent confirmation bias, replacing it with zero-mismatch Tier 2 PPI few-shot human budget curves on gold benchmarks plus transparent verbatim qualitative error analysis.
- **Key Verified Findings (E2–E6):**
  - *E2 Common Clean Intersection (134/1,436 refs clean across all 6 generators):* Qwen 3 30B zs drops `0.872 -> 0.508` (`Δ = -0.364 [-0.447, -0.196]`), confirming the E1 drop is not a selection-bias artefact.
  - *E2 Controlled Noise Injection (0–60% on clean Llama 3.3 70B fs, n=1,181):* `adjacent_collapse` monotonically inflates median MC (`0.730 -> 0.786 [0.766, 0.802]` at 60%, `Δ = +0.056`), providing causal proof of noise-driven MC inflation.
  - *E3 Tier 1 & Baselines:* `DHP Eff-All (RW)` achieves stable `0.754–0.840` across all 6 generators; `Dual Local-Acc (RW)` removes Qwen-zs spurious inflation (`0.538` vs Qwen-fs `0.743`). Cross-dataset collision audit across 48 baseline files confirms short-QA vs long-summarization taxonomy: MOCHA `39.9%` (17.8–59.7%), CUS-QA `48.5%` (14.3–76.1%), RoSE `0.2%` (0.0–1.0%).
  - *E4 Tier 2 PPI++ (MOCHA real human outputs, N=4,009, R=200):* At `n=100` (2.5% labels) with BLEURT-large proxy, `ppipp` cuts RMSE (`0.065` vs `0.078` human-only and `0.122` proxy-only), improves MC (`0.851` vs `0.730` proxy-only), and narrows 95% CI width (`0.264` vs `0.314`) at `93.3%` coverage.
  - *E5 VI ROUGE Patch:* On tone-corrupted Vietnamese news summaries, default ASCII ROUGE scores `0.958` vs accent-aware `0.533` (`Δ = -0.425`); orthographic variants (`Hòa/Hoà`) normalize to `1.000` (vs `0.833`).
  - *E6 Public Audit CLI:* Self-test passed end-to-end (`results/e6/self_test_audit.csv`).
- **AI Usage:** Multi-agent orchestration (3 parallel subagents for method/experiments, slides/TikZ diagram, and plan/protocol docs) directed by human strategic pivot specification.
- **Verification:** `scripts/e1_*.py` and `results/e1/` verified untouched; all E2–E6 scripts executed cleanly under `uv run --project envs/eval-torch`; `latexmk` LuaLaTeX build exited 0 (20 pages); Pending human review.


### 2026-12-12 — Experiment & Finding: Go/No-Go feasibility pilots (RW-MC exponential/stratified ablation + DHP & Dual-Perspective public audits) and slide refinement
- **What / Artifacts:** Ran two CPU feasibility pilots: (1) `RW-MC` weighting ablation on MOCHA E1 scores showing exponential decay $w_i = e^{-2 n_{\text{dup}}}$ pulls Qwen-zs cleanly from `0.872 -> 0.535` (matching `MC_filt = 0.541`) and lifts Qwen-fs to `0.836`, while **Stratified RW-MC** rescues all 6 generators (Llama 4 Scout `0.211/0.302 -> 0.601/0.638`, Llama 3.3 fs `0.768`); (2) Direct collision audit of public Rank A/A* datasets — `YCWANGVINCE/DHP_Benchmark` (NAACL 2025: `0–1%` collisions across 4 splits, `4%` `eq_ref` on QA due to rule-based edits) and `PKU-ONELab/NLG-DualEval` (ACL 2025: `0.0%` collisions on `SummEval_Global` and `Topicalchat_Global`). Updated `slides/slides.tex` and `slides/script.md` to reflect exponential + Stratified RW-MC, accurate boundary conditions for DHP/Dual-Perspective, and 4-benchmark PPI++ evaluation (MOCHA, Dual-Perspective SummEval/TopicalChat, RoSE, SEAHORSE VI).
- **Rationale / Alternatives:** Avoids overclaiming collisions on rule-based/long-text Rank A/A* benchmarks while strengthening Tier 1 (eliminating cross-reference pooling confound) and expanding Tier 2 PPI++ to 4 multi-task benchmarks at zero cost.
- **AI Usage:** AI agent executed CPU pilot scripts, edited `slides/slides.tex` and `slides/script.md`, and compiled `slides/build/slides.pdf` per user request.
- **Verification:** `latexmk` LuaLaTeX build + visual PDF inspection; Pending human review.


### 2026-12-12 — Experiment & Finding: Real SEAHORSE Vietnamese Pilot (N=4,887) & Dual-Perspective label provenance check
- **What / Artifacts:** Added `scripts/e5_vi_seahorse_pilot.py`, generating `results/e5/seahorse_vi_rouge.csv`, `results/e5/seahorse_vi_ppi.csv`, and `results/e5/seahorse_vi_summary.md` on `mtc/seahorse_dataset_with_articles` (Vietnamese subset: 13,599 raw rows; `N = 4,887` joined non-reference summaries with gold `model=reference` and non-null Q4/Q5 across `2,144` articles). Also verified label provenance of `PKU-ONELab/NLG-DualEval` (`SummEval_Global.json` has exact `{5:300, 4:300, 3:300, 2:300, 1:300}` synthetic counts — not original human labels), so replaced it with original human SummEval (`mteb/summeval`, `N = 1,600`) for Tier 2 PPI++. Updated Slides 4b, 8, 11 accordingly.
- **Key Verified Findings:**
  - *SEAHORSE VI Accent-Aware ROUGE vs Default ASCII `[a-z0-9]` (`N = 4,887`):* Default ASCII ROUGE inflates raw scores by +0.197 on ROUGE-1 (`0.523` vs `0.326`) and +0.099 on ROUGE-L (`0.371` vs `0.272`) by chopping accented syllables into ASCII fragments; Accent-Aware VI ROUGE improves `r_hum` on ROUGE-1 (`0.280 -> 0.310`, `+0.030`) and ROUGE-L (`0.270 -> 0.291`, `+0.021`).
  - *SEAHORSE VI Tier 2 PPI++ (`N = 4,887`, `R = 200`, proxy-human ρ = 0.656):* Strictly beats `human_only` at every budget: at `n = 100`, RMSE drops `0.084 -> 0.065`, MC rises `0.513 -> 0.612`, 95% CI width shrinks `0.362 -> 0.278` (-23%) at `93.3%` coverage.
  - *Original SummEval Tier 2 PPI++ (`N = 1,600`, `R = 200`, proxy-human ρ = 0.601):* At `n = 100`, RMSE drops `0.081 -> 0.068`, MC rises `0.710 -> 0.772`, 95% CI width shrinks `0.368 -> 0.297` (-19%) at `95.3%` coverage.
- **AI Usage:** AI agent implemented and ran the real SEAHORSE VI and SummEval CPU pilots and logged results per user request.
- **Verification:** Script exited 0; decoded double-escaped `\uXXXX` strings verified against real UTF-8 Vietnamese text; Pending human review.


### 2026-12-12 — Experiment & Finding: Chặng 1 complete (MOCHA α ablation, CUS-QA Czech & RoSE Tier 1, SEAHORSE VI 100% zero-leakage PPI++)
- **What / Artifacts:** Added `scripts/e3_alpha_and_cross_dataset.py` (`results/e3/alpha_ablation.csv`, `results/e3/cross_dataset_tier1.csv`, `results/e3/alpha_and_cross_summary.md`) and `scripts/e5_zero_leakage_ppi.py` (`results/e5/seahorse_vi_ppi_zero_leakage.csv`, `results/e5/seahorse_vi_zero_leakage_summary.md`).
- **Key Verified Findings:**
  - *MOCHA $\alpha$ Sensitivity Ablation (28 configs, $\alpha \in \{0.5, 1.0, 2.0, 3.0, 5.0\}$):* Flat across all $\alpha \ge 1.0$ — Qwen3-zs `RW-MC` = `0.535–0.540` (`0.581` at $\alpha=0.5$), Qwen3-fs remains `#1` (`0.807–0.842`), and `Stratified RW-MC` varies by $\le 0.02$ across $\alpha$ for all 6 generators (proving no overfitting to $\alpha=2$).
  - *Cross-Dataset Tier 1 Generalization (12 pure-Python lexical configs vs released `r_hum` in `correlations.zip`):*
    - **CUS-QA (Czech, `28.1%–69.2%` collisions):** `Stratified RW-MC` reaches `0.895–0.944` (Qwen3-fs `#1` at `0.944` vs pooled `0.902`).
    - **RoSE (CNN/DM Summarization, `0.0%–1.0%` collisions):** Pooled `MC_all` collapses on Qwen3-zs (`0.091`) and Qwen3-fs (`0.476`) purely from cross-reference pooling confounding; `Stratified RW-MC` rescues them to **`0.825`** (`+0.734`) and **`0.937`** (`+0.461`), and `DHP Eff-All (RW)` reaches `0.790–0.902`.
  - *SEAHORSE VI 100% Zero-Leakage PPI++ (`N = 4,887`, held-out `char_f1_4` proxy $\rho = 0.313$, `proxy_only` RMSE `0.562`):* Even with a weak lexical proxy where standard `ppi` ($\lambda=1$) hurts vs `human_only` (`0.090` vs `0.085` at $n=100$), `ppipp` strictly beats both `human_only` and `ppi` at every budget $n \in \{20, 50, 100, 200\}$, empirically confirming power-tuning safety.
- **AI Usage:** AI agent implemented and ran both CPU scripts and logged verified outputs per user request.
- **Verification:** Both scripts exited 0; damage-level sign verified against `extra["damage_level"]` in `cus_qa.zip` and `rose.zip`; Pending human review.


### 2026-12-12 — Decision: Replaced PhoBERT with mBERT & XLM-R for Vietnamese BERTScore and added 1-click Colab T4 notebook
- **What / Artifacts:** Created `notebooks/phase2_t4_llm_judge_and_phobert.ipynb` for Colab T4 (16 GB VRAM) scoring of `Qwen/Qwen2.5-7B-Instruct`, `NousResearch/Meta-Llama-3.1-8B-Instruct` (4-bit NF4, ungated), `bert-base-multilingual-cased` (mBERT), and `xlm-roberta-base` (XLM-R). Synchronized `slides/slides.tex`, `slides/script.md`, `paper/sections/07-vietnamese.tex`, `docs/plan.md`, and `docs/protocol.md` to use mBERT & XLM-R instead of PhoBERT.
- **Rationale / Alternatives:** `vinai/phobert-*` is gated on Hugging Face, capped at 256 tokens (truncating long SEAHORSE summaries), and requires manual VnCoreNLP word segmentation; mBERT and XLM-R support 512 tokens, require no manual segmentation, match the baseline's multilingual BERTScore convention, and are 100% open/ungated for reproducibility.
- **AI Usage:** AI agent generated the Colab notebook and synchronized slides, paper scaffold, and docs per user request.
- **Verification:** HF API confirmed ungated status (`gated=False`) for all 4 Phase 2 models; `latexmk` build check on `slides/` and `paper/`; Pending human review.


### 2026-12-12 — Experiment & Finding: Phase 2 Colab T4 complete (real 4-bit LLM Judges Qwen2.5-7B & Llama-3.1-8B + mBERT/XLM-R BERTScore on SummEval & SEAHORSE VI)
- **What / Artifacts:** Pulled all 9 Colab T4 outputs from Google Drive (`NLP_Research_Phase2`) into `results/phase2/`: `ppi_{summeval,seahorse_vi}_{qwen25_7b,llama31_8b}.csv`, `seahorse_vi_bertscore.parquet`, and `judge_{qwen25_7b,llama31_8b}_{summeval,seahorse_vi}.parquet`.
- **Key Verified Findings:**
  - *SEAHORSE VI evaluator `r_hum` (`N = 4,887` BERTScore; `N = 1,500` judges):* `Qwen2.5-7B-Instruct` (`0.370`, 100% parse) leads all metrics; Accent-Aware VI ROUGE-1 (`0.310`) outperforms both `mBERT` (`0.302`) and `XLM-R-base` (`0.282`, mean `0.987` anisotropy); `Llama-3.1-8B-Instruct` (`0.268`, 97.5% parse) exhibits severe leniency/rating-scale collapse (`75–80%` of outputs scored `4` on both SummEval and SEAHORSE VI).
  - *Real LLM-as-a-Judge `PPI++` vs. `PPI` ($\lambda=1$) vs. `proxy_only` (`R = 200`):*
    - `Qwen2.5-7B` `proxy_only` has severe bias (`RMSE = 0.266` on SEAHORSE VI, `0.151` on SummEval).
    - Standard `ppi` ($\lambda=1$) degrades below `human_only` on discrete 1–5 LLM judges (`0.089` vs `0.080` at $n=100$ on SEAHORSE VI; `0.090` vs `0.078` on SummEval).
    - **`ppipp` (adaptive $\hat{\lambda}_k$) strictly beats both `human_only` and `ppi` across $n \in \{50, 100, 200\}$** on both SummEval and SEAHORSE VI (`0.077` vs `0.080` at $n=100$ and `0.050` vs `0.053` at $n=200$ on SEAHORSE VI; `0.075` vs `0.078` at $n=100$ and `0.050` vs `0.052` at $n=200$ on SummEval) with `92.3%–95.5%` empirical 95% CI coverage, and safely shrinks $\hat{\lambda}_k \approx 0.18$ under Llama-3.1-8B's score collapse.
- **AI Usage:** Colab T4 notebook executed by user; AI agent pulled Drive outputs via `gdrive`, analyzed results, and logged findings.
- **Verification:** All 9 files downloaded cleanly to `results/phase2/`; parse rates and correlations verified via script; Pending human review.


### 2026-12-12 — AI-Assisted: Completed review-ready 8-page ACL Method Paper draft (`paper/build/main.pdf`)
- **What / Artifacts:** Drafted all sections (`paper/sections/00-abstract.tex` through `10-ethics.tex`) and updated `paper/custom.bib` and `paper/main.tex` with 100% script-verified numbers from E1–E5 and Phase 2, 4 `booktabs` tables (MOCHA audit/Tier 1, CUS-QA/RoSE generalization, Tier 2 $\PPI$ across MOCHA/SummEval/SEAHORSE VI, and Vietnamese SEAHORSE evaluation), and 2 vector figures (Figure 1: PGFPlots noise injection + $\PPI$ RMSE curves; Figure 2: TikZ 3-component pipeline). Compiled `paper/build/main.pdf` (8 pages, `EXIT=0`).
- **Rationale / Alternatives:** Provides a complete, self-contained ACL-format draft for external/advisor review while preserving all section-owner tags and ACL Responsible NLP AI-disclosure requirements.
- **AI Usage:** AI agent drafted LaTeX prose, tables, and TikZ/PGFPlots figures from verified repo CSVs under human direction.
- **Verification:** `latexmk` LuaLaTeX + BibTeX build exited 0 (8 pages); visual inspection of pages 3–5 via `pdftoppm`; fixed Table 1 right-margin fit and Figure 1 title spacing; Pending human author review and ownership pass.


### 2026-12-13 — Audit, Pivot & Revision: Dual Adversarial Review, Code/Math Fixes, Title Update & Full 10-Page Paper Build
- **Category:** `Audit` | `Pivot` | `AI-Assisted`
- **What / Artifacts:**
  - **Code & Math Fixes (`src/mcaudit/`):**
    - `diagnostics.py`: added unified exponential reliability weight `w_exp = exp(-alpha * n_exact_dup_pairs)` (`alpha=2.0`), `autojunk=False` in `SequenceMatcher`, explicit level lookup for `L0`/`L5`, and empty-input guard.
    - `vi_metrics.py`: fixed uppercase Vietnamese handling, restricted open-syllable tone canonicalization via regex so closed syllables and `qu-` onsets (`toán`, `quý`, `khuỷu`, `buýt`, `huỳnh`) are preserved, and added `None`/`NaN` guards.
    - `estimators.py`: added `per_ref_spearman`, `stratified_rw_r_syn`, `stratified_rw_mc`; unified `bootstrap_rw_and_family` on `w_exp` with paired reference resamples (`paired_sets=True`); fixed constant-column `~1e-16 -> NaN` handling in weighted Spearman; sorted/validated levels in `dhp_discernment` and `dual_perspective_local_acc`; fixed `-0.5` rank offset in `_weighted_wilcoxon_greater`.
    - `ppi_meta.py`: implemented **5-fold cross-fitting** for $\hat{\lambda}_k$ (lifting $n=20$ empirical 95% CI coverage from 85.9–89.8% to 90.2–97.0% across all runs), fixed constant-column `NaN` handling, and clipped estimates/CIs to `[-1, 1]`.
  - **Unified Recomputation (`scripts/recompute_unified_tables.py`):** Generated `results/e3/unified_tier1_mocha.csv`, `results/phase2/ppi_unified_all.csv` (12 real English lexical metrics on SummEval + verified `proxy_rho=0.328/0.291`), `results/e5/seahorse_vi_verified_eval.csv` (both full `N=4,887` and matched `N=1,500`/`1,462`), and `results/e6/public_benchmark_audit.csv`.
  - **Paper, Protocol & Slides Revision:** Adopted new paper title *"When Noise Improves Evaluation: Rethinking Synthetic Metric Validation in NLP"* across `paper/main.tex` and `slides/slides.tex`; fixed Eq. (7) unbiased PPI++ control-variate formula in `paper/sections/05-mc-sensitivity.tex`, `docs/protocol.md`, and `slides/slides.tex`; replaced "strictly outperforms proxy-only" with the honest two-regime framing (sample efficiency on continuous proxies vs. safety under discrete/collapsed 4-bit LLM judges, documenting the Llama-3.1-8B tie-attenuation coincidence `0.033`/`0.037`); added 95% CIs and 7-family `Family-MC` to Table 1 & Appendix B; completed all 6 generators + `Dual_RW` in Table 2 with honest RoSE analysis; fixed Table 3 width, $K$, and SummEval `proxy_rho`; paired Table 4 (`N=4,887` & `N=1,500`) and verified MOCHA `source_index=531`; removed contradictory Appendix C & all `[TODO]`s; completed full BibTeX author lists in `paper/custom.bib`.
- **Rationale / Alternatives:** Addressed all critical findings from internal dual adversarial review (statistical methods & empirical claims) plus external 4-point review without touching E1 reproduction (`scripts/e1_*.py`, `results/e1/mc.csv`). Rejected keeping un-cross-fitted $\hat{\lambda}_k$ (under-covered at $n=20$) and rejected cherry-picking 4 of 6 generators in Table 2.
- **AI Usage:** AI agents performed adversarial review, bug fixing in `src/mcaudit/`, recomputation scripting, LaTeX/BibTeX/slides editing, and visual PDF verification under human direction (including user-approved title change from advisor feedback).
- **Verification:** `scripts/recompute_unified_tables.py` exited 0 with `vi_metrics.py` assertions passing; `latexmk -g` built `paper/build/main.pdf` (10 pages: exact 8-page main body + Limitations/Ethics/References/Appendices A–B, zero `Overfull \hbox`, zero BibTeX/hyperref errors) and `slides/build/slides.pdf` (20 pages, `EXIT=0`); visually inspected all 10 paper pages and updated slides via `pdftoppm`; verified `scripts/e1_*.py` and `results/e1/` untouched. Pending final human review.


### 2026-12-13 — Polish: Sync Cross-Fitted PPI++ RMSE Percentage (14.6%) & Widen Appendix Tables
- **Category:** `Audit` | `AI-Assisted`
- **What / Artifacts:** Synced stale `"up to 16%"` / `"11–15%"` RMSE reduction phrasing in `paper/sections/00-abstract.tex`, `01-introduction.tex`, `06-protocol.tex`, and `08-conclusion.tex` to exact cross-fitted numbers from `results/phase2/ppi_unified_all.csv` (`8–15%`, up to `14.6%` on MOCHA BLEURT-large at $n=200$: `0.0533 -> 0.0455`). Promoted Appendix B Tables 5–7 (`paper/sections/11-appendix.tex`) from single-column `\resizebox` to full-width `table*` (`\footnotesize`) for readability.
- **Rationale / Alternatives:** Caught via follow-up review check: `"up to 16%"` was left over from pre-cross-fitting runs, and single-column `\resizebox` shrank Table 6 font size enough to cause low-res PDF viewers to blur generator names.
- **AI Usage:** AI agent verified exact unrounded percentages from `results/phase2/ppi_unified_all.csv`, edited LaTeX files, rebuilt `paper/build/main.pdf`, and inspected rendered pages.
- **Verification:** `latexmk` exited 0 (11 pages: 8-page main body + Limitations/Ethics/Refs/Appendices, zero `Overfull \hbox`, zero LaTeX warnings). Pending final human review.


### 2026-12-13 — Sync: Google Drive Consolidation (`NLP_MetaEval`), Updated README/Docs/Notebook
- **Category:** `AI-Assisted`
- **What / Artifacts:**
  - Consolidated all Google Drive outputs and `Papers: LLM-as-a-judge (literature review)` into unified folder `NLP_MetaEval` (`https://drive.google.com/drive/folders/1FZddIohJf_7Rpi1NxTMeIKSRpYa7rL-l`) with `main.pdf`, `slides.pdf`, `guide-beginner.md`, Colab T4 notebook, `phase2_colab_raw/`, and `results_tables/`. Documented Drive links (including `NLP_Seminar` Drive Project note) in `README.md`.
  - Updated `README.md`, `docs/guide-beginner.md` (fixed Eq. 7 unbiased formula and honest two-regime PPI++ numbers), `docs/plan.md` (added Phase 2 & submission-ready checkpoint), and `notebooks/phase2_t4_llm_judge_and_phobert.ipynb` (`DRIVE_OUT` updated to `/content/drive/MyDrive/NLP_MetaEval/phase2_colab_raw`). Synced updated `guide-beginner.md` and notebook to Google Drive via `gdrive mutate update`.
- **Rationale / Alternatives:** Ensures zero outdated documentation, equations, or file paths remain anywhere on branch `method-pivot-noise-aware-meta-eval` or Google Drive.
- **AI Usage:** AI agent audited branch docs, updated Markdown/notebook paths, organized Drive folder via `gdrive` CLI, and pushed synced commit.
- **Verification:** `git status` clean, E1 untouched, Drive files updated in place preserving IDs/links. Pending human check.


### 2026-12-13 — Audit & Planning: Review of `revised.pdf` and Creation of `TODO.md` Checklist
- **Category:** `Audit` | `AI-Assisted`
- **What / Artifacts:**
  - Reviewed all 19 pages of `revised.pdf` against the prior draft in `paper/sections/*.tex` (`paper/build/main.pdf`).
  - Created root [`TODO.md`](../TODO.md) cataloging every pending experiment, model run, table cell, and ARR reproducibility marker in `revised.pdf` (`X1`–`X12`, `TODO A/B/C/F/H`, `B2`, checkpoint/API model IDs, package versions, and compute budget), grouped into GPU/API runs, local CPU runs, already-computed table formatting, and provenance/metadata checks.
  - Added a pointer section at the bottom of [`docs/plan.md`](plan.md) linking to `TODO.md`.
- **Rationale / Alternatives:** Keeps `docs/plan.md` concise as the historical/strategic plan while giving the team a single scannable, checkable tracker (`TODO.md`) for executing the remaining `revised.pdf` items in dependency order.
- **AI Usage:** AI agent read `revised.pdf` and `paper/sections/*.tex`, summarized improvements, extracted all `[TBD]`/`[TODO]`/`?.???` items, verified existing `results/` files for `TODO C`/`F`/`H`, and drafted `TODO.md` under human direction.
- **Verification:** Cross-checked all 19 pages of `revised.pdf` against `TODO.md` entries and verified existing files (`results/e1/collision_pairs.csv`, `results/e1/rsyn.csv`, `results/phase2/ppi_unified_all.csv`). Pending human review.


### 2026-12-13 — Experiments & Audits: Completed Local CPU Suite (`X1`–`X6`, `X10`–`X12`), Existing-Data Tables (`TODO C/F/H`), Provenance (`B2`/`TODO B`), and `X7`–`X9` Preparation
- **Category:** `Experiment` | `Audit` | `Finding` | `AI-Assisted`
- **What / Artifacts:**
  - **`X1`–`X3` (`scripts/run_x1_x2_x3.py`, seeds `202612131`–`202612134`):**
    - `results/revised_x/x1_noise_injection_r200.csv`: $R=200$ replicates with 95% bands across all 6 MOCHA generators (clean + 134-ref intersection), 4 mechanisms (`adjacent_collapse`, `adjacent_collapse_rev`, `random_swap`, `verbatim_copy`), and both pooled MC and `RW-MC` ($\alpha=2$). Forward adjacent collapse ($p=0.6$) raises pooled MC on 5/6 generators (Scout fs `+0.192 [+0.153, +0.251]`, Scout zs `+0.131`, Llama 3.3 fs `+0.060`, Qwen3 fs `+0.029`, Llama 3.3 zs `+0.021`; Scout fs exceeds H3 $\ge 0.10$ at $p=0.3$ with `+0.109 [+0.065, +0.152]`), whereas reverse adjacent collapse ($\ell+1 \to \ell$) lowers MC on all 6/6 generators (`−0.045` to `−0.115`, all 95% bands excluding 0). `RW-MC` neutralizes shifts in both directions (all 95% bands include 0).
    - `results/revised_x/x1_random_subset_null.csv`: $R=1,000$ random-subset null confirms Qwen3-30B zs's filtered (`−0.331`, $p=0.001$) and intersection (`−0.364`, $p=0.010$) drops cannot be explained by random subsampling.
    - `results/revised_x/x2_per_family_shifts.csv` & `x2_flipped_pairs.csv`: On Llama 3.3 70B fs ($p=0.6$), forward collapse drops every family unevenly (BLEU `−0.0316`, BERTScore `−0.0191`, BLEURT `−0.0169`, METEOR `−0.0129`, ROUGE `−0.0125`, chrF `−0.0117`, COMET `−0.0079`), flipping `13.3` metric pairs toward $r_{\mathrm{hum}}$ vs. `2.2` away (net `+11.1`, led by BLEU vs. chrF/ROUGE/BERTScore).
    - `results/revised_x/x3_offset_stress_test.csv`: Pure zero-mean Gaussian reference offsets ($s=2.0\times\mathrm{SD}$, $R=100$) inflate pooled MC dramatically (Scout fs `0.302 → 0.824`, Scout zs `0.211 → 0.752`, Llama 3.3 fs `0.678 → 0.826`), while `Strat-MC` exhibits `0.000` drift (empirically verifying Proposition 1).
  - **`X4`, `X11`, `X5`, `X6`, `X12` (`scripts/run_x4_x5_x6_x11_x12.py`, seed `20261205`):**
    - `results/revised_x/x4_x11_ablation_and_rose_cis.csv`: Unified paired bootstrap 95% CIs ($B=1,000$) fill all 5 missing Table 2 ablation cells (MOCHA Qwen3-30B zs `Strat-MC`: `0.698 [0.588, 0.831]`; RoSE Qwen3-30B zs `MC_all`/`RW-MC`: `0.091 [-0.042, 0.287]`, `Strat-MC`/`Strat-RW-MC`: `0.825 [0.580, 0.888]`). On RoSE, 2 of 3 decreases exceed resampling noise: Llama 3.3 fs `−0.203 [−0.378, −0.063]` and Scout fs `−0.147 [−0.238, −0.014]` exclude 0; Llama 3.3 zs `−0.098 [−0.350, +0.315]` includes 0.
    - `results/revised_x/x5_matched_estimand.csv`: Downloaded `Salesforce/rose` (`cnndm.test.acus.aggregated.jsonl`, 500 docs × 12 systems = 6,000 outputs; exact reproduction of released pooled ROUGE-1/2 `diff = 0.00000`, 12-config rank correlation `1.0000`). Matched within-source human Table 20 cells: MOCHA Qwen3-30B zs `0.797` / `0.650`, RoSE Qwen3-30B zs `0.077` / `0.804`, RoSE Llama 3.3 fs `0.769` / `0.552`. All 3 RoSE decreases persist under matched within-source human $r_{\mathrm{hum}}$.
    - `results/revised_x/x6_decision_stability.csv`: Quantifies pairwise agreement, Kendall $\tau_b$, top-$k$ overlap, and top-1/3 picks; shows practitioners select different metrics across estimators (e.g., RoSE Qwen3-30B zs `pooled` picks `ROUGE-2` with `0/3` top-3 human overlap vs. `strat` picking `chrF(6,0)` with `3/3` top-3 overlap).
    - `results/revised_x/x12_ppi_audit.csv`: Verified bitwise zero unlabeled-label leakage; strict in-fold rank refitting differs from weight-only cross-fitting by $\le 0.0022$ RMSE ($n=20$) / $\le 0.0001$ ($n \ge 50$) and $\le 0.67$ pp coverage; empirical max $|\text{bias}| \le 0.017$ for $n \ge 50$ (`0.023–0.051` at $n=20$).
  - **`X10` (`scripts/run_x10_near_duplicates.py`, seed `202612135`):**
    - Audited all 48 baseline files (`results/revised_x/x10_near_duplicates_by_file.csv`, `x10_near_duplicates_summary.csv`). At similarity $\ge 0.90$ (edit distance $\le 0.10$), total exact+near-duplicate reference rates reach `29.8–71.3%` on MOCHA (`2,525` strict near-dup pairs), `29.4–84.8%` on CUS-QA (`6,576` pairs), and `0.8–10.8%` on RoSE (`100` pairs). Generated 50-pair manual review sheet `results/revised_x/x10_manual_sample_50.{csv,md}` (`25` MOCHA, `20` CUS-QA, `5` RoSE; `27/50` adjacent, `3/50` case/punct-only).
  - **Tables & Provenance (`scripts/generate_todo_tables_and_meta.py`):**
    - Generated `todo_c_collision_pairs_matrix.{csv,tex}`, `todo_f_28config_per_metric.csv`, `todo_h_ppi_28cells.csv`, `todo_h_ppi_n50_n200.tex`, `package_versions.csv`, and primary-source `todo_b_baseline_prompts_and_b2_licenses.md` (confirming both `anthonywchen/MOCHA` and `eiglerl/meta-judge` have no `LICENSE` file; copying `generate.py`, `submit_generate.sh`, and `prompts.py`). Pinned HF SHAs for both local judges (`a09a35458c702b33eeacc393d103063234e8bc28` and `d10aef7999a2b5ba950ab3974312feeedbfe0b77`).
  - **`X7`–`X9` Prep (`scripts/prepare_x7_matched_subsets.py`, `run_x7_local_mocha_t4.py`, `run_x7_api_judges.py`, `run_x8_x9_api_ppi.py`):**
    - Built deterministic matched 500-item subsets (`data/interim/x7_matched_500/`, seed `202612137`) and computed partial Table 15 local-judge cells for SummEval and SEAHORSE VI (`results/revised_x/x7_local_matched500_partial.csv`).
- **Rationale / Alternatives:** Completes every reproducible CPU experiment, code audit, existing-data table, and provenance check locally without modifying E1 artifacts, leaving only external GPU/API inference (`X7`–`X9`) and the 50-pair human annotation (`X10`) for the next step.
- **AI Usage:** AI agent wrote and ran all new analysis/audit scripts (`scripts/run_x1_x2_x3.py`, `run_x4_x5_x6_x11_x12.py`, `run_x10_near_duplicates.py`, `generate_todo_tables_and_meta.py`, `prepare_x7_matched_subsets.py`, `run_x7_*.py`, `run_x8_x9_api_ppi.py`), verified primary GitHub/HF sources, and updated `TODO.md` under human direction.
- **Verification:** All scripts exited 0; RoSE human scoring passed exact reproduction gate (`diff = 0.00000` on ROUGE-1/2 vs. released `rose_cnndm_test_hf_corrs.json`); PPI zero-leakage assertion passed; E1 files untouched. Pending human review of `x10_manual_sample_50.md` and execution of `X7`–`X9` Colab T4 + API judge runs.


### 2026-12-13 — Decision: Replace Paid API Judges with 3-Family Open-Weight Judge Suite on L4/A100 (`X7`–`X9`)
- **Category:** `Decision` | `AI-Assisted`
- **What / Artifacts:**
  - Per human direction (2–3 judges from distinct families, zero paid API calls), verified 4 ungated, pure-text `AutoModelForCausalLM` checkpoints with pinned 40-char Hugging Face commit SHAs:
    - `Qwen/Qwen2.5-32B-Instruct` (`5ede1c97bbab6ce5cda5812790b4c0bdf99b18dd`)
    - `unsloth/gemma-2-27b-it-bnb-4bit` (`d90a1933b762d68470a6b61274f80c44b733eda9`)
    - `mistralai/Mistral-Small-24B-Instruct-2501` (`8f4e4ef338fcc155464a42e15580e27a3bc91dd9`, L4 / A100-40GB)
    - `unsloth/Llama-3.3-70B-Instruct-bnb-4bit` (`644fb67263c036423f7bdfa771cc43b3389eab45`, A100-80GB)
  - Created `scripts/run_x7_open_judges_gpu.py` (handles Gemma-2 system-role folding, auto-selects `bf16` vs. 4-bit NF4 by VRAM, skips completed parquets, logs wall-clock GPU seconds to `gpu_run_metadata.csv`) and 1-click Colab notebook `notebooks/x7_open_judges_l4_a100.ipynb`.
  - Updated `scripts/run_x8_x9_api_ppi.py` and `TODO.md` to ingest all open-weight judge tags directly into Table 15 (`X7`), Table 17 (`X8`), and `X9`.
- **Rationale / Alternatives:** Achieves zero API spend (\$0), full checkpoint reproducibility with pinned SHAs, and clean cross-family coverage (Qwen, Gemma, Mistral/Llama) on L4/A100; rejected proprietary API judges (GPT mini, Claude Sonnet, Gemini Flash) per user direction.
- **AI Usage:** AI agent verified Hugging Face model architectures/SHAs, wrote the GPU runner and Colab notebook, and updated `TODO.md` and `run_x8_x9_api_ppi.py` under human direction.
- **Verification:** Live `HfApi` + `config.json` check verified all 4 repos are `gated=False` and standard causal-LM architectures; notebook JSON validated. Pending GPU execution on user's L4/A100.


### 2026-12-13 — Experiment: Completed 5-Family Open-Weight Judge Suite (`X7`–`X9`) on Colab A100-40GB & Handoff Summary
- **Category:** `Experiment` | `Finding` | `AI-Assisted`
- **What / Artifacts:**
  - Provisioned Colab `NVIDIA A100-SXM4-40GB` (`x7-judges`, `transformers 5.24.1`, `kernels 0.18.2`, `bitsandbytes`, `accelerate`) via `google-colab-cli`, uploaded deterministic matched 500-item subsets (`data/interim/x7_matched_500/`, seed `202612137`), executed all 5 distinct model families, downloaded all 11 new parquets + `gpu_run_metadata.csv` to `results/revised_x/x7_judges/`, and terminated the VM (`10.61` compute units used; `$0` API spend; `0.00/hr` active).
  - **`X7` (`results/revised_x/x7_table15_matched500.csv`, 15 cells):**
    - `Qwen/Qwen2.5-7B-Instruct` (4-bit NF4): MOCHA $\rho=0.772$ (`500/500`), SummEval `0.373`, SEAHORSE VI `0.364`.
    - `NousResearch/Meta-Llama-3.1-8B-Instruct` (4-bit NF4): MOCHA `0.628` (`498/500`, modal `39.8%` — no QA collapse), SummEval `0.258` (`80.1%` collapse), SEAHORSE VI `0.266` (`73.5%` collapse).
    - `openai/gpt-oss-20b` (native MXFP4, `max_new_tokens=128`, `reasoning_effort=low`): MOCHA `0.724` (`499/500`), SummEval `0.378` (`476/500`, `4.8%` parse fail), SEAHORSE VI `0.354` (`430/500`, `14.0%` parse fail).
    - `unsloth/gemma-2-27b-it-bnb-4bit` (prequant 4-bit; chosen after `google/gemma-4-26B-A4B-it` MoE OOM'd 40GB under bnb-4bit): MOCHA `0.759`, SummEval `0.477`, SEAHORSE VI `0.460` (`500/500` on all 3).
    - `mistralai/Mistral-Small-24B-Instruct-2501` (4-bit NF4): MOCHA `0.757`, SummEval `0.391`, SEAHORSE VI `0.405` (`500/500` on all 3).
  - **`X8` & `X9` (`results/revised_x/x8_table17_api_ppi.csv`, `x9_reliability_vs_efficiency.csv`, 60 cells each; seed `202612138`, $R=200$):**
    - On MOCHA ($n=100$), power-tuned PPI++ reduces RMSE by `16.7%–28.2%` across all 5 LLM judges (up to `−28.2%` for `Qwen2.5-7B`, `−26.6%` for `Mistral-Small-24B`, `−24.6%` for `Gemma-2-27B`).
    - On SEAHORSE VI ($n=100$), `Gemma-2-27B` achieves `−8.4%` RMSE reduction (`0.069 → 0.063`, `96.4%` coverage), nearly doubling the prior non-MOCHA ceiling (`4.5%`).
    - Across all 15 cells ($n=100$), $\rho(\text{judge }\rho, \text{RMSE reduction \%}) = 0.961$ and $\rho(\text{judge }\rho, \bar{\lambda}) = 0.943$ (within-benchmark: SEAHORSE VI `1.000`, MOCHA `0.900`, SummEval `0.700`).
  - Compiled complete verified handoff report `results/revised_x/HANDOFF_SUMMARY_X1_TO_X12.md` and updated `TODO.md`.
- **Rationale / Alternatives:** Selected 3 completely new open-weight families (`OpenAI gpt-oss-20b`, `Google Gemma-2-27B`, `Mistral-Small-24B`) alongside existing `Qwen2.5-7B` and `Llama-3.1-8B` (5 families total, zero paid API calls). Documented fallback from `gemma-4-26B-A4B-it` (MoE OOM on 40GB A100 under bnb-4bit) to `unsloth/gemma-2-27b-it-bnb-4bit`.
- **AI Usage:** AI agent operated Colab A100 via `colab` CLI, ran `scripts/run_x7_open_judges_gpu.py` and `scripts/run_x8_x9_api_ppi.py`, compiled `HANDOFF_SUMMARY_X1_TO_X12.md`, and updated `TODO.md` under human direction.
- **Verification:** All 11 parquets downloaded and verified non-empty; Colab session confirmed terminated (`Active assignments: 0`, `0.00/hr`); `run_x8_x9_api_ppi.py` exited 0 with clean 15/60-row outputs. Pending human author review and LaTeX integration.


### 2026-12-13 — Paper Sync: Integrated `paper_Tloc` Revised LaTeX Sources & Populated Completed `X1`–`X6`, `X10`–`X12`, `TODO B/C/F/H`, `B2` Results
- **Category:** `AI-Assisted` | `Audit`
- **What / Artifacts:**
  - Replaced `paper/` with the revised LaTeX manuscript sources from `paper_Tloc-20261213T060437Z-1-001.zip` (confirmed `paper_Tloc/build/main.pdf` matched `revised.pdf` byte-for-byte at 335,086 bytes).
  - Created [`scripts/sync_revised_x_to_paper.py`](../scripts/sync_revised_x_to_paper.py) to generate all updated figure data files (`paper/figures/data/fig2_*.dat`, `fig2_meta.tex`, `fig2_x2_families.dat`, `fig3_x3_*.dat`) and LaTeX tables (`tab2-aggregation.tex`, `tabJ-matched.tex`, `tabG-judges-x7.tex`, `tabC-collision-pairs.tex`, `tabC-x10-neardup.tex`, `tabD-x1-replication.tex`, `tabD-x2-per-family.tex`, `tabE-x11-rose-cis.tex`, `tabF-28configs.tex`, `tabH-ppi-n50-n200.tex`, `tabJ-x6-stability.tex`) directly from `results/revised_x/*.csv` with zero hand-typed numbers.
  - Populated Figure 2(a)–(b) (`X1` $R=200$ 95% bands including reverse adjacent collapse + `X2` per-family $\Delta r_{\mathrm{syn}}$ bars) and Figure 3/4 (`X3` reference-offset stress test), and updated prose across `paper/sections/*.tex` (`00-abstract`, `01-introduction`, `03-setup`, `04-finding-noise`, `05-finding-aggregation`, `06-reliable-protocol`, `08-multilingual`, `09-conclusion`, `10-limitations`, `11-ethics`, `12-appendix`).
  - Preserved honest `\tbd`/`\todo`/`\tbdv` markers solely for genuinely pending items: `X7`–`X9` additional judge runs (local SummEval/SEAHORSE VI matched-500 cells filled), `X10` 50-pair manual human verification, final compute budget, and `TODO A` anonymous release link.
- **Rationale / Alternatives:** Brings `paper/` up to the co-researcher's revised ACL structure while immediately integrating every verified local CPU experiment, audit, table, and provenance check in a script-reproducible workflow.
- **AI Usage:** AI agent unpacked and verified the revised LaTeX archive, wrote `scripts/sync_revised_x_to_paper.py`, updated figures/tables/prose, ran `latexmk`, and visually inspected rendered pages via `pdftoppm` under human direction.
- **Verification:** `latexmk` exited 0 (`paper/build/main.pdf`, 21 pages: exact 8-page main body Sections 1–9, Limitations/Ethics/References pp. 9–10, Appendices A–J pp. 11–21; zero `Overfull \hbox`, zero undefined citations/references); visually inspected Pages 4, 5, 6, 8, 9, 14, 15 via `pdftoppm`. Pending human review.


### 2026-12-13 — Final Paper Integration (`X1`–`X12`), Promotion of `paper_Tloc/` to Official `paper/`, and Workspace Cleanup
- **Category:** `Decision` | `AI-Assisted` | `Audit`
- **What / Artifacts:**
  - Populated all verified `X1`–`X12` + `TODO B/C/F/H` + `B2` + metadata results (including the 5-family open-weight Colab A100 judge suite `X7`–`X9`, GPU compute budget `10.61` CU / `\$0` API spend) into the revised manuscript via [`scripts/update_paper_assets.py`](../scripts/update_paper_assets.py) (renamed from `update_paper_tloc_assets.py` and pointed to `paper/`).
  - Updated figures (`paper/figures/fig2-noise.tex`, `fig3-offsets.tex` + `.dat` files in `paper/figures/data/`), tables (`tab2-aggregation.tex`, `tab6-audit-card.tex`, `tabG-judges-x7.tex`, `tabH-ppi-x8.tex`, `tabJ-matched.tex`, `tabC-collision-pairs.tex`, `tabH-ppi-n50-n200.tex`), and sections (`00-abstract.tex` through `12-appendix.tex`).
  - Promoted `paper_Tloc/` to become the official [`paper/`](../paper/) directory (replacing prior `paper/` whose history remains preserved in git).
  - Orchestrated two parallel `flash_lite` maintenance subagents to audit and clean strictly temporary/redundant clutter (~16.6 MB freed): removed `paper_Tloc-20261213T060437Z-1-001.zip`, `Alliance llm-v1.zip`, stale `revised.pdf`, temporary `build/` smoke logs/bundles, and `src/mcaudit/__pycache__` while keeping all research code, data, `results/e1/`, `results/revised_x/`, `docs/`, `notes/`, `notebooks/`, and `slides/` intact.
- **Rationale / Alternatives:** Establishes `paper/` as the single canonical ACL manuscript source with all `X1`–`X12` findings integrated and removes redundant zips/temp logs that risked version confusion during handoff to senior co-author Hoang Loc.
- **AI Usage:** AI agent generated tables/figure `.dat` files via `scripts/update_paper_assets.py`, updated LaTeX prose/figures/tables, visually checked rendered pages via `pdftoppm`, and orchestrated cheap `flash_lite` subagents for folder diffing, promotion, and clutter cleanup under human direction.
- **Verification:** Clean `latexmk -C; latexmk` build inside `paper/` exited `0` (`paper/build/main.pdf`, 21 pages). Verified zero undefined citations/references, zero `Overfull \hbox > 5pt`, zero `\tbdv` placeholders (only 2 explicit human-pending markers remain in `12-appendix.tex`: `TODO A` anonymous release link and `X10` 50-pair manual semantic-equivalence tally), and exact 8.0-page ACL main body via visual PNG inspection (Conclusion ends flush at line 600 on Page 8; Limitations begins at line 601 on Page 9). Pending human author review and `X10` 50-pair manual labeling.


### 2026-12-14 — AI-Assisted Pre-Submission Review of `paper/`
- **Category:** `AI-Assisted` | `Audit`
- **What / Artifacts:** Reviewed all `paper/sections/*.tex`, main tables/figure captions, `docs/protocol.md`, and `docs/plan.md`, saving reviewer-style critiques in `notes/Opus_high_paper_review.md` and `notes/Fable_Report.md`. Key flags: (1) collision evidence rests on one released baseline (SRW) while DHP/Dual-Perspective show ~0% collisions; (2) "lowers MC for 2 of 6 / raises for 4 of 6" counted point estimates of sets classed as inconclusive/equivalent under H2, H3 shifted to per-generator clean subsets, and H1 used SummEval instead of RoSE; (3) exact-copy RW-MC neutralization is circular; (4) title/thesis mismatch, MC metric-suite fragility, composition confound of hard filtering, and rounding/CI convention clashes.
- **Rationale / Alternatives:** Requested by human author to identify rejection risks before the Dec 16 protocol freeze and ACL 2027 ARR (Jan 4, 2027) submission.
- **AI Usage Disclosure:** Critique and analysis by AI assistants; no numbers fabricated; recommendations reviewed and accepted by human author before implementation.
- **Verification:** Cross-checked against paper text, `docs/protocol.md`, and result CSVs. Pending human review.


### 2026-12-14 — Pre-Submission Revision Sprint: New Cached-Data Diagnostics, Protocol Deviations (Pre-Dec 16), and Tight 8-Page Story Rewrite
- **Category:** `Decision` | `Experiment` | `Finding` | `Audit` | `AI-Assisted`
- **What / Artifacts:**
  - **New cached-data analyses (zero reruns of prior experiments)** via [`scripts/run_revision_diagnostics.py`](../scripts/run_revision_diagnostics.py) -> `results/revision/*.csv` and `rev_meta.json`:
    - *Unified paired 95% bootstrap Table 1* (`rev1_unified_table1.csv`, B = 1,000, seed `20261205`, joint synthetic ref + human unit resampling): promotes composition-preserving **row-drop** (all 1,436 MOCHA refs kept) alongside `MC_filt` and `MC_inter`. Only 1/6 MOCHA generators changes reliably beyond resampling noise (`Qwen3-30B zs`: `0.872 -> 0.632`, paired Delta `-0.240 [-0.321, -0.119]`; `MC_filt = 0.541`; `MC_inter = 0.508`); unified `MC_all` CI widths are `0.18–0.27`. Verified `Llama 4 Scout fs/zs` both equaling `0.403394` on `MC_inter` is a genuine discrete Spearman tie (10.1% exact text overlap, distinct 28-config rankings).
    - *Reference-length vs. collision-rate law* (`rev3_length_vs_collisions_48files.csv`, `rev3_mocha_length_bins.csv`): across all 48 baseline files (MOCHA mean 3.79 words, CUS-QA 3.44, RoSE 54.69), mean reference length anti-correlates with exact collisions (`rho = -0.464, p = 0.0009`) and exact-or-near-duplicates (`rho = -0.412`). Within MOCHA (mean over 6 generators), exact collisions fall monotonically from 46.7% (1–3 words, n = 802) to 17.4% (11+ words, n = 24), and clean references are longer than colliding ones on all 6 generators (`Qwen3-30B zs`: 4.69 vs. 3.16 words, `rho = -0.281`).
    - *Metric-suite sensitivity* (`rev2_lofo_suite.csv`, `rev2_twolevel_bootstrap.csv`): MOCHA leave-one-family-out (LOFO) swings pooled MC up to 0.567 (`Llama 4 Scout zs`), dropping BLEU moves `Qwen3-30B fs` from rank 2 to rank 6, dropping reference-free `wmt20-comet-qe-da` (`r_hum = 0.015`) shifts MCs slightly without reordering, and two-level (ref + family) 95% CIs span `0.39–1.20`. RoSE `r_hum` spans `[0.466, 0.705]`, with stratified LOFO narrower than pooled LOFO for `Qwen3-30B zs` (`0.310` vs. `0.571`).
    - *Empirical-pattern injection (Exp A) & near-duplicate RW-MC check* (`rev4_expA_empirical_injection.csv`, R = 200, seed `202612141`): injecting empirical equivalence partitions reproduces inflation on `Llama 4 Scout fs` (`+0.137`) and reverse drop on `Qwen3-30B fs` (`-0.152`), but does not reproduce `Qwen3-30B zs`'s `+0.240` row-drop gap (`+0.001` fwd, `-0.042` rev). Adding `0.02 SD` jitter breaks byte equality (`C_i = 0`) and leaves byte-exact `RW-MC` completely blind (`+0.137`).
    - *Between-reference variance decomposition (Exp D)* (`rev5_expD_variance_cfg.csv`, `rev5_expD_variance_gen.csv`): per-metric between-reference ICC strongly tracks the stratified-minus-pooled `r_syn` gap across 240 generator-config pairs (`rho = 0.576, p < 1e-21`; RoSE `0.512`, MOCHA `0.543`), whereas mean generator ICC alone (`N = 12`) does not predict `|Delta MC|` (`rho = -0.329, p = 0.30`).
  - **Protocol Deviations logged before Dec 16 freeze** (compiled transparently in `rev6_h1_h2_h3_audit.csv` and `paper/tables/tabA-h123-audit.tex`):
    1. *Wording:* Replaced `pre-registered` with `pre-specified in our protocol` throughout the manuscript; reported all three protocol checks (H1, H2, H3) explicitly.
    2. *H1 deviation:* Evaluated on MOCHA, SummEval (replacing RoSE), and SEAHORSE VI; no Holm test applied outside MOCHA because summarization deltas lie within Monte Carlo noise (`|z| < 1.1`).
    3. *H3 deviation:* Pre-specified shared 134-ref intersection at `p = 0.3` did not pass (`0/6`); extended to per-generator clean subsets and reverse direction (`R = 200`), and retired the RW-MC neutralization clause as circular for exact score-copy injection.
  - **Manuscript & asset rewrite** via [`scripts/generate_revision_paper_assets.py`](../scripts/generate_revision_paper_assets.py) (exact `ROUND_HALF_UP` formatting, idempotent regeneration):
    - Retitled paper to *"Agreement Is Not Validity: Label Collisions and Aggregation Distort Synthetic Meta-Evaluation"*.
    - Resolved numerical/rounding/bootstrap inconsistencies (`96.3` -> `96.4`, unified 95% CIs across Fig 1 / Tab 1 / Tab 2, exact `-0.115` reverse collapse and `<= 4.5%` full-pool summarization max `4.46%`, exact Appendix H audit bounds `<= 0.0023` at `n = 20` / `<= 0.026` bias at `n >= 50`, removed stale `R = 50` pilot table, unified generator names across all tables and figures, stripped internal codes `X1`–`X12`, `G1`, `e1/e2`, `todo_*`).
    - Tightened narrative to one A1+A2 story: moved Vietnamese ROUGE to Appendix I, shrunk PPI++ to ~0.6 page (Fig 4 moved to Appendix H, duplicate Table 3 removed), took a clear within-reference stance on Finding II, verified and added 5 citations (`dorner-etal-2025-limits`, `fisch-etal-2024-stratified`, `karpinska-etal-2022-demetr`, `amrhein-etal-2022-aces`, `robinson-1950-ecological`) plus verified PPI++ AoAS DOI (`10.1214/26-AOAS2215`) via Project Euclid.
- **Rationale / Alternatives:** Addresses P0/P1 issues identified in both pre-submission reviews for ACL 2027 ARR (Jan 4, 2027) targeting Main track (Findings floor) without rerunning prior experiments. Remaining Main-track items scheduled for this week: Exp B (300-ref MOCHA generation with Gemini + 1 open model, baseline + anti-collision prompt), 2-annotator X10 check (Triet + Loc), and anonymous code release link.
- **AI Usage Disclosure:** AI agents wrote `scripts/run_revision_diagnostics.py` and `scripts/generate_revision_paper_assets.py`, verified citations via web search, updated figures/tables/prose across `paper/`, ran an independent pre-commit audit subagent (catching 10 must-fix items including binary bytes in this log, non-idempotent `tabJ-matched.tex` replacement, `n = 1` bin in length law, and rounding/bound mismatches), fixed all findings, and compiled `paper/build/main.pdf` under human direction.
- **Verification:** Clean `latexmk` exited `0` (`paper/build/main.pdf`, 22 pages; Conclusion ends cleanly on Page 8; zero `Overfull \hbox`, zero undefined citations/refs, zero BibTeX warnings, zero stray internal codes or author names in PDF; `docs/research-log.md` verified pure UTF-8 with zero control bytes). Only 2 explicit human-pending markers remain in Appendices A & C (anonymous code link and 2-annotator X10 tally). **Pending human review.**


### 2026-12-14 — AI-Assisted Second Pre-Submission Review (post-revision `808a17d`)
- **Category:** `AI-Assisted` | `Audit`
- **What / Artifacts:** Re-reviewed the revised manuscript at `808a17d` (all sections, tables, captions, `results/revision/*.csv`, `scripts/run_revision_diagnostics.py`, `src/mcaudit/collisions.py`). Report saved to `notes/Opus_review_v2_2026-12-14.md`. Key flags: (1) the 48-file length-collision correlation has only 8 distinct length values and loses significance within QA (42 files: rho = -0.20, p = 0.21); generator explains ~83% of QA collision-rate variance; (2) real-data collision effects reliable in 1 of 12 generator-dataset cells, and mixed-direction empirical injection moves MC by at most +0.015; (3) row-drop code removes all rows in a collision group (2,458/8,616 rows for Qwen3-30B zs), so it is not composition-preserving; (4) Strat-MC justified via human top-3 overlap contradicts the paper's thesis; (5) H1 outcome graded too kindly.
- **AI Usage Disclosure:** Critique and read-only recomputation from cached CSVs by an AI assistant; no files in `paper/` or `results/` changed; no experiments run.
- **Verification:** Numbers recomputed with `python -I` from `results/revision/rev3_length_vs_collisions_48files.csv`, `rev2_rose_per_config.csv`, `rev4_expA_empirical_injection.csv`, `rev5_expD_variance_gen.csv`, `rev1_unified_table1.csv`. Pending human review.

---

### 2026-12-14 — Experiment / Audit / AI-Assisted: extra cached-data checks, X10 v2 package, Dec 16 seminar slides

- **What happened / Artifacts:**
  - `scripts/run_revision_extra.py` (new; cached data only, no new generations) → `results/revision/extra_length_generator_qa.csv`, `extra_rowdrop_variants.csv`, `extra_headline_deltas_suite.csv`, `extra_injection_modes.csv`, `extra_summary.json`.
    - Sanity check: the `rowdrop` variant reproduces Table 1 (`rev1_unified_table1.csv`) to max |diff| = 9.0e-17 (same seed 20261205, same rng draw order).
    - Length: within the 42 QA files ρ(mean answer length, collision rate) = −0.199 (p = 0.21); within 36 CUS-QA files ρ = −0.185 (p = 0.28). Generator explains R² = 0.83 of QA-file variance; length group 0.12. The 48-file ρ = −0.464 is driven by QA vs. summarization.
    - Keep-one row-drop (Qwen3-30B zs): keep lowest level → MC 0.611 (Δ −0.261, CI excludes 0); keep highest → 0.867 (Δ −0.005, CI includes 0). Keep-low excludes 0 for 2/6 generators, keep-high for 1/6.
    - Two-level bootstrap (references + metric families; seed 202612143) on headline Δs: only 1/7 excludes 0 (RoSE Qwen3-30B fs strat−pooled, +0.462). MOCHA Qwen3-30B zs row-drop Δ −0.240 → CI [−0.768, 0.053]; RoSE Qwen3-30B zs strat−pooled +0.734 → CI [−0.163, 0.965]. LOFO keeps the sign for 6/7.
  - `scripts/build_x10_v2_package.py` (new) → `results/revised_x/x10_v2/`: two blind annotator sheets (same 50 pairs, independent A/B shuffles, seeds 202612145 / 202612146), a Vietnamese guide with examples drawn from outside the sample, and local unblinding keys (not uploaded). Uploaded the two sheets and guide to Drive folder `NLP_MetaEval`. The old `x10_blind_package_for_Triet.zip` remains on Drive (the connector cannot trash it).
  - `scripts/make_slide_numbers.py` (new) → `slides/generated/rev_numbers.tex`: all slide numbers generated from `results/revision/`, `results/revised_x/`, `results/e3`, `results/e5`, `results/e6`, `results/phase2`.
  - `slides/slides.tex` rebuilt (20 pages, LuaLaTeX build OK) around the thesis "MC misses broken labels"; `slides/script.md` rewritten. Removed earlier claims: "valid 95% CIs" for PPI, "proving/causal", the VI synthetic set, and the judge list (Qwen3-30B/Gemini → the 5 open-weight judges actually run).
- **Rationale & Alternatives:** follows the second review (`notes/Opus_review_v2_2026-12-14.md`) and team decisions of 2026-12-14 (slides first; paper rewrite after Dec 16). The length effect is reframed as "generator is the main driver"; injection results are labeled exploratory.
- **AI Usage Disclosure:** AI (Claude Code) wrote the three scripts, ran them, generated the X10 v2 files, uploaded them, and drafted the slides and speaker script. Humans decided the thesis, the scope, and the X10 design (grilling session, 2026-12-14).
- **Verification:** the row-drop reproduction check passed; every slide number comes from `rev_numbers.tex`; non-generated slide claims (examples, the baseline's reported numbers, the level list, BLEURT as best on MOCHA, L1 = L2 as the most common pair, mBERT/XLM-R use) were checked against `results/e1/examples.md`, `results/e1/rhum.csv`, `results/e1/collision_pairs.csv`, `results/e5/seahorse_vi_verified_eval.csv`, and the previous deck. Uploaded Drive files were read back (50 rows, dropdown column, full texts). **Pending human review.**

---

### 2026-12-14 — Experiment / AI-Assisted: Exp B (frontier-model generation on MOCHA) set up; no API calls made

- **What happened / Artifacts:**
  - `scripts/expb_generate.py` (new): generation for Exp B.
    - Modes: `--dry-run` (no keys, no network), `--pilot` (first 50 sampled references), `--full` (300 references).
    - Uses a stdlib HTTP client, so no new dependencies. Keys are read from the environment or a git-ignored `.env` and are never printed.
    - Resumable append-only cache: `results/expb/raw/<model>.jsonl`, git-ignored by the new `results/expb/.gitignore`.
    - Hard $50 cap: before each call, the script reserves that call's worst case.
    - Refuses real calls until `HEAD:docs/protocol.md` contains the marker `EXPB-PREREG-FROZEN-v1`. Refuses `--full` until the pilot parse check has passed.
  - `scripts/expb_score_and_analyze.py` (new): the analysis.
    - Collision rate with Wilson CI (HB1); exact McNemar test (HB2) plus a sensitivity analysis; near-duplicates at difflib ratio ≥ 0.90 (as X10); collisions by reference word-count bin; MC_all, row-drop and Strat-MC with paired bootstrap CIs (B = 1000, seed 20261217).
    - Reuses `mcaudit` (collisions, stats, store, metrics) and the E1 scorers. Frontier-text scores go to `data/interim/expb/scores/`, never into the E1 store.
  - Outputs written now: `results/expb/sample_300.csv`, `results/expb/dry_run_estimate.csv`, `results/expb/existing_generators_300.csv`, `results/expb/existing_generators_300_length_bins.csv`.
  - `docs/expb_prereg_draft.md` (new): pre-registration draft for the team meeting. Not yet in `docs/protocol.md`.
- **Finding (provider constraints, official docs checked 2026-12-14):** the planned greedy-like decoding (temperature 0, reasoning off, 400 tokens) is not possible on current flagship models.
  - `claude-opus-5-5` and `claude-fable-5-2` reject `thinking: disabled`, and reject non-default `temperature`. In API version 2026-10-21, any temperature value at all is rejected.
  - `gemini-4-carbon` supports thinking levels low, medium and high only, and ignores `temperature`.
  - Draft pins: `claude-opus-5-5` (effort `low`) and `gemini-4-carbon` (`thinking_level` `low`), with provider default sampling and a 2,000-token output cap covering thinking and visible text. These are listed as pre-registered known differences from the greedy baseline.
  - The choice between Opus 5.5 and Fable 5.2 is left to the team.
- **Experiment (existing generators restricted to the 300-reference sample, `numpy.default_rng(20261216)`):**
  - Exact-collision rates are 21.3–63.0%, against 17.8–59.7% on all 1,436 references. Every full-set rate lies inside the 300-reference Wilson 95% CI.
  - On all 1,436 references, the same MC code reproduces `results/e1/mc.csv` exactly (MC_all, row-drop, Strat-MC; difference 0.0).
  - Scoring check: re-scoring 40 E1 texts with all 28 configs matches the E1 store to at most 1.1e-6.
  - An end-to-end mock run (recycled existing texts, in a scratch folder) exercised parsing, HB1/HB2 and the MC delta outputs.
- **Cost estimate (dry run):** input tokens measured from the real prompts at chars/2.5 (Claude) and chars/4 (Gemini).
  - Opus 5.5 + Gemini 4 Carbon, 4,200 calls: typical $16.40 ($11.22 with Claude prompt caching); every call at 400 visible tokens $47.56; with an assumed 1,000 thinking tokens per call $100.40; every call at the 2,000-token cap $181.96.
  - Break-even is about 400 thinking tokens per call on average. Above that, the cap stops the run at a random prefix of the sample, as the draft pre-registers.
- **Rationale & Alternatives:**
  - The baseline prompt bytes are read from the released `extra.full_prompt` field, which records exactly what the baseline sent, instead of being retyped.
  - All calls for one reference are made before moving to the next reference, so an early stop leaves both models with the same random prefix.
  - Rejected alternative: older models that still allow temperature 0 (Opus 4.6, Gemini 2.5 Flash-Lite), because they are not frontier models.
  - Rejected for now: Batch APIs (50% cheaper), because they complicate latency logging and resuming.
- **AI Usage Disclosure:**
  - AI (Claude Code) looked up the provider docs, wrote both scripts and the pre-registration draft, and ran the dry run and the analyses.
  - Humans chose the design: generators, prompt conditions, the 300-reference sample and its seed, HB1/HB2, the $50 cap and the pilot rule.
  - The AI also deleted a partial model download (818 MB) that its own scoring run had started on C:. Model caches now default to the repo's `.cache/`, as `docs/protocol.md` says.
- **Verification:** see the Experiment bullets above. Also verified: the dry run works with no keys, and `--pilot` refuses to run before the freeze.
  - Not verified, because there are no keys: the exact response schema of the Gemini Interactions API (the raw JSON is cached, so the pilot will show it), and real token counts.
  - The Decision Log in `docs/plan.md` has not been updated yet.
  - **Pending human review.**

---

### 2026-12-14 — Decision / AI-Assisted: Exp B design fixed as "flagships + cost pilot"; budget rule and power note added

- **What happened / Artifacts:**
  - The user chose option 1 ("Flagships + pilot"), relayed through the coordinating session: `claude-opus-5-5` (effort `low`) and `gemini-4-carbon` (`thinking_level` `low`). No temperature, top_p or top_k is sent. Output cap 2,000 tokens. Only the visible text is scored, and thinking tokens are logged for each call.
  - `scripts/expb_generate.py` rewritten:
    - `--pilot [N]` cost pilot (about 20 calls per model, reused by the full run). Prints measured input, thinking and visible tokens and the projected cost per model and in total. Writes `results/expb/cost_pilot.csv` and `cost_pilot_decision.json`.
    - Pre-registered budget rule: if the projected cost of 300 references is above $50, run the first 150 references of the same draw order. The $50 cap is never raised, and the hard stop remains.
    - The parse gate (more than 10% failures in the first 50 references → stop) now runs inside `--full`.
    - Keys are read only from `.env`.
  - `scripts/expb_score_and_analyze.py`:
    - `--power` writes `results/expb/power.csv`.
    - `--n-refs 150` gives the existing-generator baseline for 150 references (`results/expb/existing_generators_150*.csv`).
    - The frontier analysis uses the number of references the budget rule chose.
    - Hypotheses with fewer than 100 complete references are labelled "underpowered".
  - `docs/expb_prereg_draft.md`:
    - The decoding is stated as part of the pre-registered design (not a post-freeze deviation), with the reason: the current flagship APIs allow neither temperature control nor thinking off.
    - Adds the budget rule, the parse gate, a power note (§7.1), and cost tables for 150 and 300 references.
- **Findings (script outputs):**
  - **HB1 at n = 150:** needs at least 23 colliding references (15.3%). Power is 0.94 if the true rate is 20%, and 0.49 if it is 15%.
  - **HB2:** needs at least 6 discordant references. Power at n = 150 is 0.79–0.995 across the pre-specified scenarios.
  - **Dry run at 150 references:** typical $8.17; 400-token worst case $23.76; break-even about 996 thinking tokens per call.
  - **Existing generators on the first 150 references:** collision rates 20.7–63.3%, with every full-set rate inside the Wilson CI.
- **Rationale & Alternatives:**
  - Cutting to a prefix of the fixed draw order keeps the analysis set a simple random sample and leaves no analyst choice.
  - Raising the cap was rejected by the user.
- **AI Usage Disclosure:** AI (Claude Code) implemented the scripts, computed the power, and edited the draft. Humans made the design decision. No API calls were made.
- **Verification:**
  - Offline end-to-end test with fake API clients: at 100 thinking tokens per call the rule keeps 300 references ($24.17 spent); at 900 it cuts to 150 ($45.69); at 1,500 the hard stop ends the run at $49.96.
  - Keys are read only from `.env`; an environment variable is ignored.
  - Real calls are refused until the freeze.
  - **Pending human review.**

---

### 2026-12-14 — Decision / AI-Assisted: Exp B budget rule aligned with the user's decision; pilot cost made explicit

- **What happened / Artifacts:**
  - `docs/expb_prereg_draft.md` §6:
    - The number of references (300 if the projection is ≤ $50, else 150) is fixed before the main run and not revisited.
    - The $50 hard stop is a backstop only. If it fires after ≥ 150 references, the analysis uses the first 150. If it fires before 150, the run is reported as incomplete, with no hypothesis verdict. This replaces the earlier "≥ 100 references" rule in this unfrozen draft.
    - Added the cost of the pilot itself, and of the first 50-reference parse-gate block, to step 2.
  - §7.1: added power at plausible values (the existing generators' 300-reference collision rates).
  - `scripts/expb_generate.py --dry-run` now prints the cost of the pilot and of the parse-gate block.
  - `scripts/expb_score_and_analyze.py`: new `analysis_refs()` applies the hard-stop rule. Hypotheses get the outcome "incomplete: no verdict" when fewer than 150 references are complete. `--power` adds the plausible-value rows to `results/expb/power.csv`.
- **Findings (script outputs):**
  - The cost pilot (42 calls) costs $0.18 typical, $0.48 if every call returns 400 visible tokens, $1.02 with an assumed 1,000 thinking tokens per call, and $1.84 if every call hits the cap.
  - The 50-reference parse-gate block (700 calls) costs $2.68 typical. It is the first part of the main run, not of the pilot.
  - Power at n = 150, at the lowest (21.3%) and highest (63.0%) existing-generator collision rates: HB1 0.97 / 1.00; HB2 (rate halved) 0.94 / 1.00.
- **AI Usage Disclosure:** AI (Claude Code) made the edits and computations. The budget rule is the user's decision, relayed by the coordinating session. No API calls were made.
- **Verification:**
  - Mock analysis: 150 complete references give verdicts; 120 complete references give "incomplete: no verdict" for every hypothesis.
  - The fake-client flow test still stops at $49.96.
  - **Pending human review.**

---

### 2026-12-14 — Audit / AI-Assisted: paper correctness pass (Review v2 fixes 1, 3, 4, 6, 7), A100 compute disclosure, slide 18

- **Branch:** `paper-correctness-pass-2026-12-14` (from `method-pivot-noise-aware-meta-eval` at `570ff15`).
- **What happened / Artifacts:**
  - New `scripts/count_rowdrop_coverage.py` → `results/revision/extra_rowdrop_coverage.csv`. **Finding:** the paper said row-drop "keeps all 1,436 references". It does not: for Qwen3-30B zs it drops 2,458 of 8,616 rows, 34 references lose every row, and 81 keep one; 4 of 6 generators lose at least one whole reference (max 34).
  - New `scripts/make_paper_correctness_assets.py` → `paper/figures/data/rev_extra_numbers.tex` (macros `\px...`), `paper/tables/tabK-twolevel-deltas.tex`, `paper/tables/tabL-keepone.tex`. Every new number in the paper comes from these macros.
  - Fix 1 (length law → generator): abstract, intro, §4.1 (heading and paragraph), conclusion, limitations, appendix, Table C caption (also patched in `scripts/generate_revision_paper_assets.py`).
  - Fix 3 (injections exploratory): abstract, intro, §4 title ("Collisions Are Common, but MC Barely Tracks Them"), §4.3 heading and text, conclusion, limitations; mixed-direction result added.
  - Fix 4 (row-drop description): §3, §4.2, §6, Table 1 header/caption (+ generator script), Figure 1 caption and label.
  - Fix 6 (two-level CIs on headline contrasts): abstract, intro, §4.2, §5, conclusion, limitations, new appendix Table K.
  - Fix 7 (keep-one variants): §4.2 sentence and new appendix paragraph + Table L.
  - Compute disclosure (user request): appendix now states no text was generated by us, and that the Colab A100-SXM4-40GB produced 11 of 15 judge × benchmark cells (36 min logged inference, `gpu_run_metadata.csv`); the 4 Qwen2.5-7B/Llama-3.1-8B summarization cells come from earlier T4 runs. The previous text implied all 15 ran on the A100. Same disclosure added to slide 12 and `slides/script.md`.
  - Slides: slide 18 now covers the frontier-model API run (Exp B) and three questions for the teacher (model choice, decoding, priorities).
  - Not done here (deferred by decision): fix 2 (top-3 human-overlap argument for Strat-MC) until the known-truth simulation exists; title/abstract reframe until section owners agree.
- **Rationale & Alternatives:** removes statements contradicted by the repo's own results without changing the paper's structure; the reframe is left to the section owners.
- **AI Usage Disclosure:** AI (Claude Code) wrote both scripts, drafted all text edits, and rebuilt the PDFs; the human user chose the scope (fixes 1, 3, 4, 6, 7) and asked for the compute disclosure and slide 18.
- **Verification:** paper builds with 0 undefined references; main text still ends on page 8 (Limitations starts at the top of page 9); slides 20 pages. Section owners (A, B, D, all) have not reviewed the edits. The T4 origin of the four summarization judge cells rests on the `run_x7_open_judges_gpu.py` docstring ("SummEval & SEAHORSE VI already done") — confirm. **Pending human review.**
- **Build note:** BibTeX could not find `acl_natbib.bst`/`custom.bib` from `build/`; the paper builds with `BIBINPUTS`/`BSTINPUTS` set to `paper/` (`latexmkrc` unchanged).

---

### 2026-12-14 — Finding / Audit: §7 calibration under the ranking-recovery target (Review v2, M6)

- **What happened / Artifacts:** read-only check of `results/phase2/ppi_unified_all.csv`. Its `mc_mean` column is already the ranking-recovery target the review asked for: Spearman between the estimated per-config $r_{\mathrm{hum}}$ vector and the full-pool vector (`src/mcaudit/ppi_meta.py`, `simulate_ppi_budgets`). No new run.
- **Finding:** under this target, a few human labels do not recover the metric ranking on summarization, and PPI++ adds little over human-only anywhere:
  - SummEval, n = 100: proxy-only 0.846 (Llama-3.1-8B) / 0.916 (Qwen2.5-7B) vs. human-only 0.610 / 0.634 vs. PPI++ 0.615 / 0.615.
  - SEAHORSE VI, n = 100: proxy-only 0.588–0.758 vs. human-only 0.501–0.514 vs. PPI++ 0.504–0.514.
  - MOCHA, n = 100: human-only 0.788–0.829 vs. PPI++ 0.794–0.841 (gain ≤ 0.012); BLEURT proxy-only 0.730.
  - At n = 20, human-only and PPI++ are 0.15–0.29 on summarization.
  - This contradicts the current §7 message ("a few human labels help when the proxy is good") under the paper's own ranking focus. The RMSE target hides it.
- **Not covered:** the 5-judge table (`x8_table17_api_ppi.csv`) does not store this score; `scripts/run_x8_x9_api_ppi.py` would need a CPU rerun to add it.
- **AI Usage Disclosure:** AI (Claude Code) located the column in code and tabulated it; interpretation pending the team.
- **Verification:** values printed directly from the CSV with pandas. **Pending human review.**

---

### 2026-12-14 — AI-Assisted: 4-page course report (ACL short paper)

- **What happened / Artifacts:** new `report/` (course final report per `LM-code_requirements.pdf` §III: ACL short-paper template, English, ≤ 4 pages of main content, 9 required sections). `report/main.tex` reuses `paper/acl.sty`, `acl_natbib.bst` and `custom.bib` in place via `report/latexmkrc` (Windows path handling for msys Perl + MiKTeX). New `scripts/make_report_numbers.py` → `report/generated/report_numbers.tex` (macros `\rp...`) and `report/generated/tab_collisions.tex`; all other numbers come from `slides/generated/rev_numbers.tex`, `paper/figures/data/rev_extra_numbers.tex` and `paper/figures/data/fig1_numbers.tex`.
- **Content:** same thesis as the slides ("MC misses broken labels"); includes the keep-one ablation, two-level CIs, exploratory injections, PPI RMSE and ranking-recovery results, the Vietnamese tokenizer study, error analysis, compute statement and an AI-assistance statement. Pending items (X10, Exp B, known-truth simulation) are stated as future work, not results.
- **Build:** 5 PDF pages; sections 1–9 end in the left column of page 4; Limitations, AI Assistance, References and Appendix A (judge prompt) follow. 0 undefined references.
- **Open:** author line uses first names only (full names/IDs to add); the Introduction's motivation paragraph is an AI draft marked in a source comment for the authors to rewrite; PPI++ citation venue/year (rendered as 2026, Annals of Applied Statistics) still unverified (Review v2 housekeeping).
- **AI Usage Disclosure:** AI (Claude Code) drafted the full text, the numbers script and the build setup at the user's request; scope and thesis were set by the user in earlier decisions.
- **Verification:** build check and visual page check; every result number is a generated macro. **Pending human review.**

---

### 2026-12-14 — AI-Assisted: new motivation paragraph (report + paper intro)

- **What happened / Artifacts:** the user wrote a motivation draft (writing exercise); AI critiqued it and, at the user's request, finished it in the user's voice. Inserted into `report/main.tex` and `paper/sections/01-introduction.tex` (replacing the old opening). Collision range comes from new macros `\pxCollMin`/`\pxCollMax` (`scripts/make_paper_correctness_assets.py`); the report uses `\NCollMin`/`\NCollMax`. To keep the paper within 8 pages, cut the $\MCinter$ Scout tie parenthetical (§4.2), the 1--3 word clause in the intro (kept in §4.1), and shortened the intro injection sentence.
- **AI Usage Disclosure:** language polishing and completion of an author-written draft; content and voice approved by the author in chat.
- **Verification:** both PDFs build with 0 undefined references; report sections 1–9 end on page 4; paper main text ends on page 8. Owner D has not signed off on the paper intro. **Pending human review.**

---

### 2026-12-14 — AI-Assisted: visual-first redesign of the Dec 16 seminar slides

- **What happened / Artifacts:** `slides/slides.tex` rebuilt from text and tables to charts and diagrams (still 20 slides, same Section II order); `slides/script.md` rewritten for the new order; `scripts/make_slide_numbers.py` extended (`plot_data()`) to write plain-number plot macros (`\NPDRow*`, `\NScatter*`, `\NTopPair*`, `\NAdjPairShare`, `\NHeatMax`, `\NPpiRho*`) and plot files `slides/generated/{mc_scatter_qz,coll_pairs,ppi_mocha,ppi_sea}.dat` from `results/e1/{rsyn,rhum,collision_pairs}.csv` and `results/phase2/ppi_unified_all.csv`. All 132 existing macros are unchanged (regenerated output diffs by insertions only).
- **Slide changes:** lexical + neural metric tables merged into one "metric spectrum" slide with a 7-family × 4-variant grid; the freed slot became a Vietnamese data slide (4b: ROUGE-1 ASCII vs accent-aware bars + tone-mark graphic, moved from future work). New charts: real 28-config r_syn/r_hum scatter (3b), collision-rate bars + variance-explained + length bars (4c), CUS-QA range box on the paradox scatter (4d), row-drop forest plot + keep-one bars (5b), RoSE pooled-vs-Strat dumbbell + CI-width bars (5c), PPI RMSE-vs-n curves for MOCHA/BLEURT and SEAHORSE VI/Llama-8B incl. proxy-only (6b), level-pair collision heat map (7). New diagrams: intro shortcut pipeline, problem example as "6 labels → 3 texts", damage staircase, dataset cards. Dropped from slides (kept in script or elsewhere in deck): the second "car" collision example, the 4c bullet text, the MOCHA/RoSE result tables (now charts).
- **Rationale & Alternatives:** user asked for less text and more graphs; `LM-code_requirements.pdf` §II also asks for images/diagrams over text. Alternatives rejected: reusing paper figure files directly (paper-specific sizing); showing PPI curves without proxy-only (would hide that proxy-only has the lowest RMSE on SEAHORSE VI, as the paper figure shows).
- **Finding (sanity):** the scatter's own Spearman reproduces MC_all for Qwen3-30B zs (assert in script, |Δ| < 5e-4); L1 = L2 is the most common identical pair for all 6 MOCHA generators; 74% of identical pairs are adjacent levels.
- **AI Usage Disclosure:** AI (Claude Code) chose the slide-by-slide changes, wrote the LaTeX/pgfplots code, the generator extension and the script text, at the user's request ("less text, more graphs"). No new experiments run; no numbers typed by hand (new numbers are generated macros or plotted .dat values; quoted baseline numbers keep their source line).
- **Verification:** `latexmk` builds 20 pages, no missing glyphs; every page rendered and inspected for overlap/overflow; `make_slide_numbers.py` rerun shows no drift in existing macros. **Pending human review** (speakers should rehearse with the new script; slide 6b proxy-only line may prompt questions).

---

### 2026-12-14 — AI-Assisted: plain-language rewrite of the seminar speaker script

- **What happened / Artifacts:** `slides/script.md` rewritten for a general audience at the user's request ("keep it simple; explain every field word; do not assume the audience knows what we know"). Added a plain-English cheat sheet of terms (metric, reference, label, correlation, MC, collision, confidence interval, pooled vs. stratified, proxy, PPI++, tokenizer, pre-register). Spoken text cut from ~2,300 to ~1,900 words (about 13–15 min). Slides unchanged.
- **Content changes:** some detail dropped from the spoken text (e.g., injection ranges −0.060 to +0.015, the −0.240 delta, GPU model names); all remain on the slides. Added one Q&A answer on the slide 16 proxy-only line, based on the paper figure caption (proxy-only has no CI and a fixed RMSE).
- **AI Usage Disclosure:** AI (Claude Code) did the language simplification and trimming; the human user set the audience and style.
- **Verification:** script check: no number appears in the new script that was not already in the previous script (all trace to `slides/generated/rev_numbers.tex`). **Pending human review** (speakers to rehearse and time it).
- **Follow-up (same day):** at the user's request, field terms are kept (generator, collision, label, MC, Strat-MC, row-drop, PPI++, proxy, confidence interval, etc.). Each one is explained in plain words the first time it is spoken and briefly reminded later. The cheat sheet now lists where each term is first explained. Spoken text ≈ 2,080 words (about 14–16 min). There are still no numbers that were not already in the previous script.

---

### 2026-12-14 — AI-Assisted: literature-search keywords on the reference slides

- **What happened / Artifacts:** `slides/slides.tex` gets a `\litsearch` strip at the top of both reference slides (9, 9b): keyword "LLM-as-a-Judge" and venues ACL, NAACL, EMNLP, EACL, NeurIPS, ICLR, TACL. The 9b source line now names the sheet "Papers: LLM-as-a-judge". One sentence added to `slides/script.md` (slides 19–20).
- **Source:** the keyword and the venue list were given by the user ("LLM-as-a-Judge", "ACL, NAACL, ..."). The venue list is limited to venues that appear in the Venue column of the review sheet (tab "LLM-as-a-judge", gid 522720475). The sheet's "How this list was made" tab says the list was a targeted selection, not a systematic search; the slide does not claim otherwise (no counts, dates, or search engines added).
- **AI Usage Disclosure:** AI (Claude Code) read the sheet, wrote the strip and the script sentence. The user chose the keywords.
- **Verification:** build 20 pages; both reference slides rendered and checked for fit. **Pending human review.**

---
### 2026-12-14 — Decision / Pivot (pending): Loc's comments on scope

- **What happened / Artifacts:** Loc gave eight comments on the project. Recorded as §0 of `TODO.md`; the motivation items there are unticked again. No paper, data or code changed.
  1. Rewrite the motivation again; anh Lộc will help.
  2. Reconsider whether the API run (Exp B) is needed.
  3. Generalize the study another way.
  4. For example, cover more AI tasks, not only QA and summarization.
  5. Find more related work for the Introduction.
  6. Look at which solutions suit LLM-as-a-judge.
  7. Possibly drop the Vietnamese dataset.
  8. Reconsider whether CIs are needed, since the samples are large. **Decided:** anh Cao Hoang Loc said to drop them.
- **Rationale & Alternatives:** items 1–7 are open and go to the team before the Dec 16 freeze. Item 8 is decided, but its scope is not: some claims rest on CIs whose width does not shrink with the number of references (metric-family resampling over a few families; "reliably lowers 1 of 6 generators"; Exp B HB1 is a Wilson lower bound at n = 150). The team should list which CIs go before any text changes.
- **AI Usage Disclosure:** AI (Claude Code) recorded the comments in `TODO.md`, this log and `docs/plan.md`, and noted which claims depend on CIs. The comments and the CI decision are human.
- **Verification:** bookkeeping only. **Pending human review.**

---

### 2026-12-14 — Decision / AI-Assisted: printed 95% CIs removed from the paper

- **What happened / Artifacts:** at the user's request (following anh Cao Hoang Loc's decision to drop CIs), the paper no longer prints confidence intervals. No result was recomputed; all point estimates are unchanged.
  - Generators changed: `scripts/generate_revision_paper_assets.py` (Table 1 CI rows removed; Table 2 caption brackets removed; Table F two-level CI column removed) and `scripts/make_paper_correctness_assets.py` (Table K two-level CI column and Table L CI brackets removed). Tables 1, 2, F, K, L regenerated (`tabC-length-law.tex` was also rewritten with only line-ending changes and was restored).
  - Hand edits: abstract, §3, §4, §5, Appendix (bootstrap convention, family table, 2×2 note), `paper/figures/fig1-teaser.tex` (whiskers removed) and `fig1-caption.tex`.
  - Kept: the `*` marks and the words "reliably"/"excludes 0", now explained as "95% CI excludes 0 (intervals not shown)"; §3 states this convention. Also kept: injection simulation bands (Fig. 2, Fig. 3, Table D, Appendix list), PPI interval coverage (§7, Table 4, Fig. 4), LOFO ranges, the §6 recommendation to report CIs, and the pre-specified H2 equivalence wording (Table A).
  - Not changed: `report/` and `slides/`.
- **Rationale & Alternatives:** removing only the printed intervals keeps the evidence behind the "reliable change" claims. Rejected for now: removing the significance marks and "reliably" claims too, which would leave the 1-of-6 and RoSE claims without support. Revisit if the team wants all CI-based statements gone.
- **AI Usage Disclosure:** AI (Claude Code) made the script and text edits and rebuilt the PDF; the decision is human.
- **Verification:** `latexmk` build OK, 0 undefined references; 22 pages; main text and the start of Limitations on page 8 (was 9; Table 1 is shorter). Figure 1 checked visually. **Pending human review** (section owners).

---

### 2026-12-14 — AI-Assisted: slide layout fixes (overlaps, equal boxes, spacing)

- **What happened / Artifacts:** `slides/slides.tex` layout only, at the user's request ("#2, #3 overlap; #4 three boxes not equal; #5 arrows longer; #11 overlapped; #14 more space"). Changes by footer number:
  - #2: wider example cards, and the level-5 quote is now on one line, so it no longer overlaps the level-3/4 card.
  - #3: metric columns are taller (3.5 cm), so the text stays inside. The judge column heading is now "5 LLM judges", with "open-weight:" moved to the model list.
  - #4: the three MC step cards now have the same width and height.
  - #5: the pipeline cards are spaced further apart, so the arrows are longer.
  - #11: the Stage I boxes now have equal height, and the "STAGE I" label is centred above the row, so it no longer touches box 1.
  - #14: the experiment cards are chained with a fixed 0.5 cm gap, and the icons follow their cards.
- **AI Usage Disclosure:** AI (Claude Code) made the TikZ layout edits. No content, numbers or claims changed (one heading reworded, same information).
- **Verification:** `latexmk` builds 20 pages. Slides 2, 3a, 3b, 3c, 5 and 6 were rendered and checked for overlap. **Pending human review.**

---

### 2026-12-14 — AI-Assisted: slide layout fixes, round 2 (#9, #10, #11)

- **What happened / Artifacts:** `slides/slides.tex` layout only, at the user's request.
  - #9 (4c): the left bar chart no longer draws tick marks on its right edge, which had crossed the right column's labels. The two small right-hand charts use a fixed axis width, so their labels stay inside the column.
  - #10 (4d): the legend moved from above the plot (where it ran into the title) to the right column, above the THESIS box (pgfplots `legend to name`). The "Qwen zs" label was moved off its dot.
  - #11 (5): the STAGE I and STAGE II labels are larger (`\small`, bold), and STAGE I is centred over the whole diagram.
- **AI Usage Disclosure:** AI (Claude Code) made the TikZ/pgfplots edits. No numbers or content changed.
- **Verification:** `latexmk` builds 20 pages with no undefined references. Slides 9, 10 and 11 were rendered and checked; a first try that put the legend inside the plot covered a data point and was replaced. **Pending human review.**
- **Follow-up (same day):** the user reported #9 still overlapped. The cause was that the left bar chart's tick labels pushed its plot area past its column, so its right edge crossed the right column. Fix: `scale only axis` with a fixed plot width (0.58 of the column). Re-rendered at 160 dpi; nothing overlaps. **Pending human review.**
- **Follow-up (same day):** at the user's request, the "Full list and links" source line on the last reference slide (9b) was removed. Build: 20 pages.

### 2026-12-14 — Decision: Vietnamese stays in the course report and slides

- **What happened / Artifacts:** after the team meeting, the user decided that `report/` and `slides/` keep their Vietnamese parts (SEAHORSE VI accent-aware ROUGE study; slide 4b and its script lines), because they count for the course grade. Checked: both already contain them; no file content changed. Recorded in `TODO.md` §0 and the `docs/plan.md` decision log.
- **Rationale & Alternatives:** the course grade rewards the multilingual part; whether the ARR paper drops §8 remains a separate item (Loc's comment 7). Rejected: removing Vietnamese from every deliverable.
- **AI Usage Disclosure:** AI (Claude Code) recorded the decision; the decision is human.
- **Verification:** bookkeeping only. **Pending human review.**

---

### 2026-12-14 — Decision / Pivot / AI-Assisted: SEAHORSE VI removed from the paper

- **Decision:** after the team meeting, the user decided to remove the Vietnamese dataset (SEAHORSE VI) from the ARR paper (Loc's comment 7). It stays in the course report and the slides.
- **What happened / Artifacts (branch `paper-drop-vietnamese-2026-12-14`):**
  - New `scripts/make_paper_no_vi_assets.py` writes the calibration tables without SEAHORSE VI (`tab4-ppi`, `tabH-ppi-n20`, `tabH-ppi-n50-n200`, `tabH-ppi-x8`, `tabG-judges-x7`), the 5-row audit card (`tab6`), and `paper/figures/data/novi_numbers.tex` (macros `\nv...`) for every pooled number in §7, Limitations and Appendix H. `paper/tables/make_tables.py` can no longer run (its ledger file is gone), so this script replaces its VI-bearing writers; `scripts/generate_revision_paper_assets.py` no longer writes those tables.
  - `paper/figures/data/make_fig_data.py`: Figure 4(b) now SummEval × Llama-3.1-8B (was SEAHORSE VI); `fig4_seahorse_llama.dat` deleted.
  - Text: §8 is now "Practical Evaluation Recommendations" (label `sec:recommendations`); the Vietnamese appendix section and Table `tab:app-rouge` removed; VI mentions removed from intro motivation, §3, §6, §7, Limitations, Appendix A/H and the negative-results list.
  - Kept on purpose: the pre-specified H1 row in Table A still reports its SEAHORSE VI cells (deleting them would silently change a pre-specified outcome); its caption now says why. Ethics still lists SEAHORSE and its license because Table A uses it. `tab3-judges.tex` and `tab5-vietnamese.tex` remain in the repo but are no longer input.
- **Numbers that changed** (all from the new script): standard PPI loses in all 8 judge cells (was 16); power tuning beats standard PPI in all 16 (was 28); SummEval has 1 loss in 8 cells (was 3 in 20 non-MOCHA cells); coverage below 95% in 12 of 16 cells (was 23 of 28), range still 90.2–97.0%; matched-500 n = 20 coverage 88.5–92.3% (was 88.5–92.8%); alignment pooled over 10 cells 0.952 (was 0.961 over 15), λ̄ correlation 0.964 (was 0.943); audit bias at n = 20 0.026–0.051 (was 0.023–0.051), n ≥ 50 0.018 (was 0.026), strict refit RMSE at n ≥ 50 ≤ 0.0001 (was 0.0002). Reproduced unchanged: MOCHA 8.3–14.6%, matched MOCHA 16.7–28.2%, SummEval max 4.46% (|z| = 1.07 < 1.1, unpaired z from `rmse_sd`, R = 200), matched SummEval ≤ 4.6%, within-benchmark alignment 0.900 / 0.700.
- **Rationale & Alternatives:** tighter A1/A2 story; §8 was the part least connected to it. Rejected: keeping §8 as a short case study.
- **AI Usage Disclosure:** AI (Claude Code) wrote the script, made the text edits and rebuilt the PDF; the decision is human. The H1 handling is an AI proposal for the team to confirm.
- **Verification:** `latexmk` build OK, 0 undefined references; 20 pages (was 22); main text and the start of Limitations on page 8; Figure 4 and Table 4 checked visually; SEAHORSE appears only in Ethics, the bibliography and Table A. **Pending human review** (owners B, C).

---

### 2026-12-14 — AI-Assisted: literature review round 2, Hoang Loc's materials, ACL skills

- **What happened / Artifacts:**
  - 41 papers added to the Drive sheet "Papers: LLM-as-a-judge (literature review)" (rows #34–#74; new groups G = validity of meta-evaluation and synthetic benchmarks, H = fixes for LLM judges) and a provenance note in its "How this list was made" tab. Repo copy: `notes/lit/new_rows_2026-12-14.tsv`; synthesis: `notes/lit/llm-judge-lit-review-2026-12-14.md`. Rows were pasted through the user's Chrome; a re-export of the sheet matched the TSV in all 41 rows.
  - Hoang Loc's suggested Introduction (Google Doc) checked against our results: its numbers match, but five points overstate the paper (exploratory injections as headline, "attribute" to metric-family sensitivity, filtering instead of row-drop, RW-MC as mitigation, PPI++ gain under the RMSE target only). Listed in the notes, §4.
  - AutoMetrics (Ryan et al., ICLR 2026), sent by Hoang Loc as similar work: read from the proceedings PDF; it uses LLM-generated "worse" outputs for construct validity, i.e., our assumption A1. Added to the sheet (#53).
  - PPI++ citation verified on Crossref (closes a housekeeping TODO).
  - 12 `acl-*` skills from brycewang-stanford/Awesome-Journal-Skills (MIT, v1.2.0) copied unchanged into `.claude/skills/` after reading them (no hidden instructions; the pack's `tools/preflight.py` and `resources/` not copied). Source note: `.claude/skills/ACL-SKILLS-SOURCE.md`.
- **Rationale & Alternatives:** Loc's comments 5–6 and Hoang Loc's links. Rejected: arXiv 2606.19544 (withdrawn by arXiv admin). Venues taken only from an arXiv comment are marked "per arXiv".
- **AI Usage Disclosure:** AI (Claude Code) did the literature search, metadata verification (Crossref, ACL Anthology, arXiv API, OpenReview, Semantic Scholar), one-line summaries from abstracts, the intro check and the skill review. No citation was added to `paper/custom.bib`.
- **Verification:** metadata per paper from the sources above; sheet re-export compared cell by cell. **Pending human review** of the new rows and the intro notes.

---

### 2026-12-14 — AI-Assisted: Introduction rewritten from Hoang Loc's suggested version

- **What happened / Artifacts:** `paper/sections/01-introduction.tex` replaced by an adaptation of Hoang Loc's suggested Introduction (Google Doc). Structure kept (evaluator trust → synthetic meta-evaluation → MC's two assumptions → A1 and A2 findings → calibration → contributions). Four entries added to `paper/custom.bib` from ACL Anthology BibTeX: `yang-etal-2026-measuring`, `nimah-etal-2023-nlg`, `ernst-etal-2023-examining`, `xu-etal-2025-progress`. `paper/main.tex` now also inputs the generated `figures/data/fig1_numbers.tex` in the preamble, so the intro uses `\figdMCall`, `\figdMCrow`, `\figdRosePooled`, `\figdRoseStrat`, `\pxMixMin/Max`, `\nvXMochaRed{Min,Max}` instead of typed numbers.
- **Changes from the suggested text (to match Sections 4–7):** (1) the injection result is labelled exploratory with an assumed direction and paired with the direction-free injection range; (2) "we attribute this to unequal noise sensitivity" → "consistent with"; C2 "Mechanistic characterization / formal invariance analysis" dropped; (3) 0.872→0.541 (reference filtering) replaced by row-drop 0.872→0.632 plus the keep-highest-copy result; (4) "reliability weighting" removed from the mitigations (RW-MC is in the appendix as circular); (5) PPI++ result stated as an RMSE reduction with its summarization/under-coverage limits; "across languages" removed (Vietnamese is out of the paper). The previous author-drafted motivation paragraph (Czech/Ukrainian, Qwen3-30B hook) was replaced; "tasks and languages where human judgments are scarce" keeps the motivation.
- **Rationale & Alternatives:** Team asked to adopt Hoang Loc's draft (Loc's comment 1, motivation). Alternative was merging his framing into the old intro; rejected because his structure already covers the old content. Several sentences were shortened to keep the main text within 8 pages.
- **AI Usage Disclosure:** AI (Claude Code) adapted the text, narrowed claims, replaced typed numbers with generated macros, and fetched BibTeX. Human-directed: the decision to adopt the draft; the draft itself is Hoang Loc's.
- **Verification:** latexmk build: 21 pages, 0 undefined references; Conclusion ends on page 8 and Limitations starts on page 8. Remaining typed numbers (14.3–76.1, +0.192, 0.567, 0–1%, 5 of 6) are the same as in the abstract/§4/appendix. **Pending human review** (owner D, Hoang Loc).

---

### 2026-12-14 — Decision / AI-Assisted: main problem renamed to "synthetic data evaluation"

- **What happened / Artifacts:** Pulled Triết's two slide-layout commits (merge of `origin/master`; research-log conflict resolved by keeping both sides). Renamed the main problem from LLM-as-a-judge to **synthetic data evaluation** (is LLM-generated evaluation data valid?):
  - `slides/slides.tex`: subtitle "Synthetic Data Evaluation: High Agreement Can Hide Broken Labels"; problem slide opens with "Problem: synthetic data evaluation"; reference-slide search strip lists the keywords Synthetic Data Evaluation, Meta-Evaluation, LLM-as-a-Judge. `slides/script.md` updated to match (slides 1, 3, references).
  - `report/main.tex`: title "Agreement Is Not Validity: Synthetic Data Evaluation and Broken Labels".
  - `paper/sections/01-introduction.tex`: first paragraph now opens with LLM-generated data replacing human annotation (Long et al., 2024; Gill et al., 2025, both added to `custom.bib` from ACL Anthology BibTeX), and names the problem "synthetic data evaluation". Paper title unchanged.
  - Drive sheet renamed to "Papers: Synthetic data evaluation (literature review)"; main tab renamed "Synthetic data evaluation"; A1 direction text rewritten; provenance note added (row 14 of "How this list was made"). Papers and columns unchanged.
  - `README.md` title and sheet link; `docs/plan.md` Decision Log row.
- **Rationale & Alternatives:** The experiments audit LLM-generated evaluation data and validate classic metrics; LLM judges appear only in §7. Framing the paper as LLM-as-a-judge would promise judge results the paper does not have. Alternative kept open: add LLM judges to the MC metric suite, which would allow a "metrics and LLM judges" claim.
- **AI Usage Disclosure:** AI (Claude Code) made the text edits, fetched BibTeX, and edited the sheet through the user's Chrome. The decision and the name came from the user.
- **Verification:** paper 21 pages, 0 undefined references, Conclusion ends on page 8; slides 20 pages, no new overfull boxes (22 before and after); report 5 pages; the changed slides and report title page were checked visually. Earlier log entries that mention "LLM-as-a-judge" are left as they were (append-only). **Pending human review.**

---

### 2026-12-14 — Decision / AI-Assisted: paper retitled

- **What happened / Artifacts:** `paper/main.tex` title changed from *"Agreement Is Not Validity: Label Collisions and Aggregation Distort Synthetic Meta-Evaluation"* to *"Agreement Is Not Validity: Label Collisions and Aggregation Mislead Synthetic Data Evaluation"*. `docs/plan.md` Decision Log row for the problem rename updated.
- **Rationale & Alternatives:** Follows the rename of the main problem to synthetic data evaluation (previous entry); the user asked to change the title. "Mislead" instead of "Distort": collisions and pooling make the evaluation of the synthetic data (MC) give a misleading verdict. Rejected: a title without the two findings (e.g. "...: Synthetic Data Evaluation for NLG Meta-Evaluation").
- **AI Usage Disclosure:** AI (Claude Code) proposed the wording and edited the file; the decision to retitle came from the user.
- **Verification:** paper builds, 21 pages, 0 undefined references; title shown on page 1. Older notes and log entries keep the old title (history). **Pending human review** of the wording.

---

### 2026-12-14 — AI-Assisted: layout fix for Table 14 overlap in paper build

- **What happened / Artifacts:** Table 14 (`tab:app-twolevel-deltas`) was wider than one column (LaTeX overfull box, 36.8 pt) and printed over the Figure 4 panels on page 17. Wrapped its `tabular` in `\resizebox{\columnwidth}{!}{...}` in both `scripts/make_paper_correctness_assets.py` (generator) and `paper/tables/tabK-twolevel-deltas.tex` (generated output, edited to match the generator so no regeneration was needed). Also added `\allowbreak` inside the long `\texttt` path in `paper/sections/12-appendix.tex` (overfull 61.9 pt). No numbers or text changed.
- **Rationale & Alternatives:** Scaling the table to the column width fixes the overlap without changing its content, labels, or the generator inputs. Rejected: reducing the table text (would change wording of contrast labels) and moving the table to `table*` (would alter the page layout of the appendix).
- **AI Usage Disclosure:** AI (Claude Code) diagnosed the overflow from the LaTeX log, made the two edits, and rebuilt the PDF. The human directed the task.
- **Verification:** Rebuilt with lualatex + bibtex (build dir), 21 pages, 0 undefined references, 0 overfull boxes; page 17 rendered and checked visually: Table 14 no longer overlaps Figure 4. **Pending human review.**

---

### 2026-12-14 — AI-Assisted: overlap fix on slide 12 (5b, preliminary results I)

- **What happened / Artifacts:** On the slide numbered 12/19 (`5b. Preliminary results I`), the grey "* CI excludes 0" note was placed inside the MOCHA forest-plot axis at the bottom right and printed over the Scout zs confidence line. Removed that node from `slides/slides.tex`; the footnote "* 95% paired CI excludes 0." now sits on its own line under the "Only 1 of 6 generators" caption. No numbers or plot data changed.
- **Rationale & Alternatives:** Moving the note out of the plot area fixes the overlap without touching the axis, the plotted intervals, or the generated macros. Rejected: moving the note below the x-axis label (would collide with the axis label) and shrinking the plot (would change the layout of the other slides' figure).
- **AI Usage Disclosure:** AI (Claude Code) found the overlap in the rendered PDF, edited the slide, and rebuilt it with latexmk. The human directed the task.
- **Verification:** latexmk rebuild: 20 slide pages, no new errors; page 12/19 rendered at 220 dpi and checked visually: no overlap. **Pending human review.**

---

### 2026-12-14 — Decision / AI-Assisted: report and slides say the paper drops SEAHORSE VI

- **What happened / Artifacts:** at the user's request, the course deliverables now state the scope difference with the paper, and that the team ran the SEAHORSE VI data itself.
  - `report/main.tex`: new paragraph in Experimental Setup ("Vietnamese data: our runs, course version only"): the team ran accent-aware ROUGE, mBERT/XLM-R BERTScore, the five LLM judges and PPI++ on all SEAHORSE VI summaries; the ARR paper leaves SEAHORSE VI out, so its calibration counts cover 16 settings instead of 28 (12 instead of 23 below 95% coverage). Numbers come from macros: `\rpNSeahorse`, `\NPpiCells`, `\NPpiCovBelow` (existing) and `\nvCells`, `\nvCovBelow` from `paper/figures/data/novi_numbers.tex` (now input by the report).
  - `slides/slides.tex`: one footer line on slide 4b ("Our own runs on SEAHORSE VI ... course version only"). `slides/script.md`: two sentences added to the slide 9 script.
- **Rationale & Alternatives:** the report, slides and paper now differ in scope; saying so in each place makes the difference easy to check and tells the instructor the VI work was actually run. Rejected: leaving the difference unstated.
- **AI Usage Disclosure:** AI (Claude Code) wrote the text and edits; the decision and the wording request are human.
- **Verification:** report `latexmk` OK, 5 pages (main text and Limitations still end on page 4), numbers render as 16/28 and 12/23; slides `latexmk` OK, 20 pages, slide 4b rendered and checked (no overlap). **Pending human review.**

---

### 2026-12-14 — AI-Assisted: script numbering, speakers, and slide overlap fixes

- **What happened / Artifacts:** at the user's request.
  - `slides/script.md`: headings now use the bottom-right slide number (the title slide has none; before, every heading was one higher than the slide), with the frame label in brackets, e.g. "Slide 8 (4b)". The likely-question about "slide 16" now says slide 15; `TODO.md` now says the advice questions are on slide 17.
  - `slides/script.md`: speakers added per section, as the user assigned: sections 1–3 Triet, 4 Khoa, 5–7 Loc, 8–9 Tuan. Each heading names its speaker; the header lists each speaker's slides and summed time. The title slide is given to Triet (first speaker), an assumption to confirm.
  - `slides/slides.tex` (layout only): 3b scatter legend moved to the empty lower-right corner (it covered points); 5c CI panel taller, and the "refs + families" label now sits inside its bar (the two labels were stacked and touched the axis); 7 heat-map cells smaller so the caption clears the page number; 9 and 9b reference tables use tighter rows and a wider third column so they no longer run into the page number.
- **AI Usage Disclosure:** AI (Claude Code) made the edits; the speaker split is the user's. No numbers or claims changed (one label shortened from "references + families" to "refs + families").
- **Verification:** `latexmk` builds 20 pages; all 20 pages rendered and checked; slides 3b, 5c, 7, 9, 9b re-rendered after the fix, no overlaps. **Pending human review.**
- **Follow-up (same day):** the user confirmed that Triet opens with the title slide.

---

### 2026-12-14 — AI-Assisted: slide 16 matched to the paper; Loc's script expanded

- **What happened / Artifacts:** at the user's request ("slide 16 does not match the paper"; "make Loc's part more verbose").
  - `slides/slides.tex`, slide 16 (7, result analysis plan): the quantitative list now follows the paper's analyses, each with its paper section (labels §4.1; row-drop/filtering/keep-one §4.2; pooled vs. Strat-MC and its cause §5; suite §4.2; exploratory injections §4.3; calibration §7). Removed items the paper does not contain: printed paired CIs, "frontier vs. released generators (same 300 refs)" (still future work on slides 14 and 17), and "L0 = L5". Qualitative list now names the paper's cases: level-0 verbatim copies (`\rpVerbatimQZ`, from `report/generated/report_numbers.tex`, now input by the slides), pooled vs. Strat-MC picking different best metrics, one-word answers. Rule now includes pre-specified hypotheses. Heat-map caption shortened.
  - `slides/script.md`: slides 11–16 (Loc) rewritten in more detail: what each audit step is for, how to read each plot, the mechanisms the paper gives (uneven BLEU/COMET loss; ecological fallacy; matched human side), and handover lines. Times: Loc 4 min 25 s → 7 min; total speaking time 15 min 30 s (header updated).
- **AI Usage Disclosure:** AI (Claude Code) drafted the slide text and the script; numbers in the script are those printed on the slides; the request is human.
- **Verification:** `latexmk` builds 20 pages; slide 16 rendered and checked (fits, no overlap). A pgfplots tweak to whiten heat-map labels broke the build and was reverted. Script statements checked against `paper/sections/04`–`07`. **Pending human review** (Loc).

---

### 2026-12-14 — Audit / AI-Assisted: branch `examples-dataset-csv` merged into master

- **What happened / Artifacts:** at the user's request, merged `examples-dataset-csv` into `master` (merge `fb02fde`) and deleted the branch locally and on GitHub, so `master` is again the only branch. The branch held commit `d3d6585` (made in another session): it adds `data/examples/{rose_synthetic_examples,mocha_qa_synthetic_examples,cus_qa_duplicate_examples}.csv` and deletes every file in `paper/tables_csv/`. It also held `9a99ec2`, a duplicate of master's `150798a` (slide 16 / Loc script), which merged with no conflict.
- **Notes:** `scripts/export_paper_tables_csv.py` is still in the repo, so the table CSVs can be regenerated; nothing in the paper, report or slides reads `paper/tables_csv/`. The example CSVs were not written or checked in this session.
- **AI Usage Disclosure:** AI (Claude Code) did the merge, the branch deletion and this entry; the decision to merge is human. The content of `d3d6585` comes from another session.
- **Verification:** merge clean; no file outside the deleted folder and the exporter script refers to `paper/tables_csv/`. Example CSVs: **Pending human review**.

---

### 2026-12-14 — AI-Assisted: spacing on slides 12–13 and bar labels on slide 12

- **What happened / Artifacts:** `slides/slides.tex`: added vertical space above the Takeaway box on slides 12 (5b) and 13 (5c) (`\vspace` 0.25em/0.2em → 1.1em); on slide 12 the bar chart's y-limit was raised from 1.0 to 1.15 (`clip=false`) so the value labels 0.872 and 0.867 sit inside the axis box. No data, numbers or plotted values changed.
- **Rationale & Alternatives:** Raising the axis limit keeps the bars at the same scale and only adds headroom for labels. Rejected: removing the value labels (they carry the reported numbers).
- **AI Usage Disclosure:** AI (Claude Code) edited the slide source and rebuilt with latexmk. The human directed the change.
- **Verification:** latexmk rebuild: 20 pages; slides 12 and 13 rendered at 200 dpi and checked visually. **Pending human review.**

---

### 2026-12-14 — AI-Assisted: potluck and apples-vs-oranges analogies in Loc's script

- **What happened / Artifacts:** `slides/script.md`, Loc's part only (slides 13): added a "potluck" analogy after the ecological-fallacy explanation of pooled MC vs Strat-MC, and an "apples and oranges" analogy after the metric-suite discussion (comparing MC across metric suites; the 0.567 swing). Slide 13 timing raised from ~75 s to ~105 s; Loc's total ~7 min 30 s; speaking total 16 min 00 s. Slides, paper and numbers unchanged.
- **Rationale & Alternatives:** The analogies explain the two points the audience most often misreads (pooling vs within-reference comparison; metric-suite dependence), in plain words as the script style requires. Rejected: putting them on the slides (the user asked for the script only).
- **AI Usage Disclosure:** AI (Claude Code) wrote the analogy text and the timing changes from the existing script. The human directed the content.
- **Verification:** Read against the slide 13 claims in the script (0.091 → 0.825 pooled vs Strat-MC; the 0.567 max swing). **Pending human review** (Loc).

---

### 2026-12-14 — AI-Assisted: "diacritic" wording on the future-work slide; script terms

- **What happened / Artifacts:** `slides/slides.tex` (future-work slide 17/19): "Tone-mark and kinship damage" → "Diacritic (tone-mark) and kinship-term damage". `slides/script.md`: added *Diacritic* and *Kinship term* to the cheat sheet (first explained at slide 17) and explained both terms in Tuan's future-work sentence.
- **Rationale & Alternatives:** Tone marks are diacritics; the term makes the planned error type precise. Rejected: changing the wording of the SEAHORSE slides (not asked).
- **AI Usage Disclosure:** AI (Claude Code) edited the slide and script text and rebuilt the deck. The human directed the change.
- **Verification:** latexmk rebuild: 20 pages; slide 17/19 rendered and checked (text fits). **Pending human review.**

---

### 2026-12-15 — AI-Assisted: Takeaway spacing and hyphen breaks on slides 12, 13, 14

- **What happened / Artifacts:** `slides/slides.tex`: a small gap between the "Takeaway" heading and its text on slides 12 and 13 (`\vspace{0.35em}` in each block); the gap above the slide 12 Takeaway reduced from 1.1em to 0.5em so the box stays on the slide. On slide 14 (6), "lowers" and "recovers" are wrapped in `\mbox` so they do not break at a hyphen.
- **Rationale & Alternatives:** Adds space without moving content above; `\mbox` keeps the words whole. Rejected: shrinking the font (hurts readability).
- **AI Usage Disclosure:** AI (Claude Code) edited the slide source and rebuilt with latexmk. The human directed the change.
- **Verification:** latexmk rebuild: 20 pages; slides 12, 13 and 14 rendered at 150 dpi and checked: text fits, no hyphen breaks on those words. **Pending human review.**


---

### 2026-12-15 — AI-Assisted: added Colab LLM-judge run details to Loc's slide 15 script

- **What happened / Artifacts:** `slides/script.md` (Slide 15 / 6b, Loc's part): added a short paragraph explaining that all five open-weight LLM judges were run on Google Colab at zero API cost—the 7B and 8B summary judges (including the Llama-3.1-8B SEAHORSE VI run shown on the right) on a Colab T4, and the remaining 11 runs (all five judges on MOCHA plus the 20B–27B models on summaries) in 4-bit on a Colab A100 in 36 minutes of inference (~1 GPU hour total). Updated Slide 15 timing from ~70 s to ~80 s (Loc ~7 min 40 s; total speaking time 16 min 10 s). Slides, paper, and numbers unchanged.
- **Rationale & Alternatives:** Slide 11 briefly summarizes total compute, while Slide 15 presents the LLM-judge PPI++ results; mentioning the Colab T4 and A100 runs directly on Slide 15 connects the results to how the team ran them. Rejected: editing `slides/slides.tex` (user requested the presentation script only).
- **AI Usage Disclosure:** AI agent drafted the script addition and updated timings from verified repo artifacts (`results/revised_x/x7_judges/gpu_run_metadata.csv`, `slides/generated/rev_numbers.tex`, `docs/research-log.md`); the human directed the change.
- **Verification:** Cross-checked run counts (11 A100 runs, 5 judge families, 36 min logged inference, T4 origin of the 4 7B/8B summary runs) against `results/revised_x/x7_judges/gpu_run_metadata.csv`, `slides/generated/rev_numbers.tex`, and `docs/research-log.md`. **Pending human review** (Loc).


---

### 2026-12-15 — AI-Assisted: fixed slide 8 legend spacing and added cloud GPU hours to slides 11 and 15

- **What happened / Artifacts:** `slides/slides.tex` rebuilt to `slides/build/slides.pdf` (20 pages):
  - Slide 8 (4b, Vietnamese data): lowered bar-chart height (`0.66\textheight` → `0.58\textheight`) and shifted legend anchor (`at={(0.5,-0.2)}` → `at={(0.5,-0.32)}`) so the two-line x-tick label "Correlation with humans" no longer touches the legend.
  - Slide 11 (5, Method): updated the Compute row to include local RTX 5060 ($\approx$1.5 h) and Colab cloud GPU hours (11 runs on Colab cloud A100-40GB $\approx$1.0 h, 4 summary runs on T4 $\approx$1.5 h; \$0 API), fitting cleanly on two lines.
  - Slide 15 (6b, Calibration): added the Colab cloud GPU summary (`A100 (~1.0 h, 11 runs) + T4 (~1.5 h); $0 API spend`) to the single-line caption above the four stat boxes.
- **Rationale & Alternatives:** Resolves the visual crowding on slide 8 reported by the user and brings the slide deck in line with the verified compute disclosure in `paper/sections/12-appendix.tex` and Loc's updated slide 15 script. Rejected: adding a new box or extra lines on slide 15 (would risk crowding the four stat tiles).
- **AI Usage Disclosure:** AI agent edited `slides/slides.tex`, rebuilt with `latexmk`, and visually inspected rendered PNGs at 180 dpi; the human directed the changes.
- **Verification:** `latexmk` exit 0 (20 pages); rendered pages 9 (slide 8/19), 12 (slide 11/19), and 16 (slide 15/19) inspected visually: clean spacing, zero overlap, no orphan lines. Compute numbers cross-checked against `paper/sections/12-appendix.tex` and `results/revised_x/x7_judges/gpu_run_metadata.csv`. **Pending human review.**


---

### 2026-12-15 — AI-Assisted: rewrote Loc's slide 15 script in plain language without repeating slide text

- **What happened / Artifacts:** `slides/script.md` (Slide 15 / 6b, Loc's part): rewrote the speaker script to clearly explain the purpose of Stage II, which datasets are used (MOCHA, SummEval, SEAHORSE Vietnamese) and that they already contain full human ratings, how the subsampling experiment works (hiding most labels, keeping *n* = 20–200, repeating 200 times), what a proxy is (learned metrics + 5 open-weight LLM judges run on Google Colab), and how PPI++ combines human labels with a proxy while avoiding reading back numbers already printed on the slide. Slides and numbers unchanged.
- **Rationale & Alternatives:** Keeps the spoken delivery simple, intuitive, and complementary to the visual slide rather than reciting stat tiles verbatim.
- **AI Usage Disclosure:** AI agent drafted the rewritten script text; the structure and requirements were specified by the user.
- **Verification:** Checked against `slides/slides.tex` (slide 15 / 6b) to confirm no contradiction and no verbatim repetition of slide stat tiles. **Pending human review** (Loc).


---

### 2026-12-15 — AI-Assisted: tightened Loc's slide 14 script and added plain-English PPI explanation

- **What happened / Artifacts:** `slides/script.md` (Slide 14 / 6, Loc's part): replaced the row-by-row recitation of the slide's table and experiment cards with a concise, plain-English script (~60 s) that explains what **PPI** stands for (**Prediction-Powered Inference**) and how it works, and frames the three remaining experiments around the open questions they answer without repeating slide numbers. Slides and numbers unchanged.
- **Rationale & Alternatives:** Matches the non-repetitive, plain-language style requested for slide 15 and introduces PPI cleanly before slide 15's results.
- **AI Usage Disclosure:** AI agent drafted the revised script text per user request.
- **Verification:** Cross-checked against `slides/slides.tex` (slide 14 / 6) and `slides/script.md` (slide 15 / 6b) for continuity. **Pending human review** (Loc).


---

### 2026-12-15 — AI-Assisted: expanded metric-suite CI explanation in Loc's slide 13 script

- **What happened / Artifacts:** `slides/script.md` (Slide 13 / 5c, Loc's part): expanded the right-panel explanation so the audience understands what the CI widths (`0.18–0.27` vs `0.39–1.20`), `0.567` drop-one swing, and `1/7` surviving contrasts mean—specifically noting that the positive correlation scale is only 1.0 wide, so a CI width of 1.20 spans from "no link" to "strong agreement", showing that with only 7 metric families voting, a single MC score is too noisy to trust. Updated Slide 13 timing (`~105 s` → `~115 s`; Loc `~7 min 50 s`; total `16 min 20 s`). Slides and numbers unchanged.
- **Rationale & Alternatives:** Makes the statistical takeaway of wide two-level CIs immediately intuitive to a non-specialist audience.
- **AI Usage Disclosure:** AI agent drafted the expanded explanation per user request; all numbers match `slides/generated/rev_numbers.tex`.
- **Verification:** Cross-checked numbers (`0.18–0.27`, `0.39–1.20`, `0.567`, `1/7`) against `slides/slides.tex` (slide 13 / 5c) and `slides/generated/rev_numbers.tex`. **Pending human review** (Loc).


---

### 2026-12-15 — AI-Assisted: added XAI comprehensiveness analogy and tightened Loc's slide 11 script

- **What happened / Artifacts:** `slides/script.md` (Slide 11 / 5, Loc's part): added a comparison between the leave-one-family-out suite check and a **comprehensiveness check** in explainable AI faithfulness (removing one piece at a time to see how much the output moves), and tightened the rest of Slide 11 to avoid repeating details already printed in the boxes and Compute row. Updated Slide 11 timing (`~75 s` → `~70 s`; Loc `~7 min 45 s`; total `16 min 15 s`). Slides and numbers unchanged.
- **Rationale & Alternatives:** Connects the suite check to a familiar ML/XAI intuition without conflating directionality (in XAI comprehensiveness a large drop validates the rationale; here a large swing warns that MC depends on the metric list).
- **AI Usage Disclosure:** AI agent drafted the edits per user request.
- **Verification:** Checked against `slides/slides.tex` (slide 11 / 5) for consistency. **Pending human review** (Loc).


---

### 2026-12-15 — AI-Assisted: made slide 13 metric-suite script more concise and added BLEU/COMET ablation examples

- **What happened / Artifacts:** `slides/script.md` (Slide 13 / 5c, Loc's part): reframed the right-panel metric-suite check explicitly as an **ablation study** on the 7-family panel, added concrete verified examples from `results/revision/rev2_lofo_suite.csv` (BLEU and COMET are the only two most-influential families across all 12 MOCHA rows: dropping BLEU lifts Scout zs pooled MC `0.21` → `0.64`; dropping COMET lowers Llama 3.3 zs `0.49` → `0.20`), and tightened the CI and apples-vs-oranges sentences. Slides and numbers unchanged.
- **Rationale & Alternatives:** Makes the metric-suite fragility concrete and beginner-friendly without lengthening the slide's speaking time.
- **AI Usage Disclosure:** AI agent checked `results/revision/rev2_lofo_suite.csv` and drafted the concise rewrite per user request.
- **Verification:** Verified `mc_full`, `mc_no_bleu`, `mc_no_comet`, and `most_influential_family` directly against `results/revision/rev2_lofo_suite.csv`. **Pending human review** (Loc).


---

### 2026-12-15 — AI-Assisted: shrunk slide 13 (removed potluck analogy) and added broken-exam analogy on slide 12

- **What happened / Artifacts:** `slides/script.md` (Loc's part, Slides 12–13):
  - Slide 12 (5b): trimmed printed-number repetition and added a "broken exam" analogy explaining how mislabeled duplicates can *raise* MC (BLEU drops ~4× faster than COMET, sinking to the bottom where humans already rank it, so rankings agree more by accident).
  - Slide 13 (5c): removed the potluck analogy and shrunk both panels so the script explains the ecological fallacy, BLEU/COMET ablation, and >1.0 CI width concisely without reading the slide's numbers out loud.
  - Timing updated: Slide 12 `~80 s` → `~75 s`, Slide 13 `~115 s` → `~80 s` (Loc `~7 min 05 s`; total speaking time `15 min 35 s`). Slides and numbers unchanged.
- **Rationale & Alternatives:** Matches user's preference to put the everyday analogy on *why duplicates can inflate MC* (Slide 12) and keep Slide 13 short, simple, and non-repetitive.
- **AI Usage Disclosure:** AI agent drafted the revised script text per user request.
- **Verification:** Checked against `slides/slides.tex` (slides 12–13) and `results/revision/rev2_lofo_suite.csv`. **Pending human review** (Loc).


---

### 2026-12-15 — AI-Assisted: removed frontier-generator repetition from slide 14 and removed API budget cap from slides 14 & 17

- **What happened / Artifacts:** `slides/slides.tex` rebuilt to `slides/build/slides.pdf` (20 pages) and `slides/script.md` synced:
  - Slide 14 (6, Experimental & evaluation plan): removed the duplicated "Frontier generators" card and `released vs. frontier generators` line (since frontier model choice is still open and covered on Slide 17), replacing the top-right card with `Bootstrap & repeats` (`1,000` paired bootstrap draws with fixed seed, metric-family resampling, `200` PPI++ subsampling repeats) under `Protocol & remaining checks`.
  - Slide 17 (8, Future work) & `slides/script.md` (Slides 14 and 17): removed the `≤ $50` / `50 dollars` API budget mention.
- **Rationale & Alternatives:** Eliminates the verbatim duplication of the frontier-model run between Slides 14 and 17 and drops the budget figure per user request. Kept the `Known-truth simulation` card on Slide 14 pending user confirmation after flagging that it was never logged in `docs/plan.md` or `docs/protocol.md` (originated as a Dec 14 deferred review-v2 note in `docs/research-log.md`).
- **AI Usage Disclosure:** AI agent edited `slides/slides.tex` and `slides/script.md`, rebuilt with `latexmk`, and visually inspected slides 14 and 17 at 180 dpi; the human directed the changes.
- **Verification:** `latexmk` exit 0 (20 pages); rendered pages 15 (slide 14/19) and 18 (slide 17/19) inspected visually: clean spacing, zero overlap. **Pending human review.**


---

### 2026-12-15 — AI-Assisted: removed known-truth simulation from slide 14 (human check only)

- **What happened / Artifacts:** `slides/slides.tex` rebuilt to `slides/build/slides.pdf` (20 pages) and `slides/script.md` updated:
  - Slide 14 (6, Experimental & evaluation plan): removed the `Known-truth simulation` card so the right column concisely shows only `Bootstrap & repeats` (protocol) and `Human check` (the one remaining check).
  - `slides/script.md`: updated Slide 14 and the Q&A answer to frame frontier generators and a controlled simulation as potential future work rather than committed remaining experiments.
- **Rationale & Alternatives:** Aligns Slide 14 with logged project decisions (only the 50-pair human check is a pending committed check; frontier generators and simulation are potential future work).
- **AI Usage Disclosure:** AI agent edited `slides/slides.tex` and `slides/script.md`, rebuilt with `latexmk`, and visually checked Slide 14 at 180 dpi; the human directed the change.
- **Verification:** `latexmk` exit 0 (20 pages); rendered page 15 (slide 14/19) inspected visually: clean, balanced, no overlap. **Pending human review.**


---

### 2026-12-15 — AI-Assisted: removed bootstrap card from slide 14 (human check only)

- **What happened / Artifacts:** `slides/slides.tex` rebuilt to `slides/build/slides.pdf` (20 pages) and `slides/script.md` synced: removed the `Bootstrap & repeats` card from Slide 14 (6, Experimental & evaluation plan) so the right column shows only `Remaining check: Human check`.
- **Rationale & Alternatives:** Keeps Slide 14 minimal and focused per user request.
- **AI Usage Disclosure:** AI agent edited `slides/slides.tex` and `slides/script.md`, rebuilt with `latexmk`, and checked Slide 14 visually at 180 dpi.
- **Verification:** `latexmk` exit 0 (20 pages); rendered page 15 (slide 14/19) verified clean with no overlap. **Pending human review.**


---

### 2026-12-15 — AI-Assisted: compacted and balanced slide 14 layout

- **What happened / Artifacts:** `slides/slides.tex` (Slide 14 / 6) rebuilt to `slides/build/slides.pdf` (20 pages): widened the left table column (`0.47` → `0.58\textwidth`) so rows wrap cleanly, vertically centered both columns (`[c]`), and placed `Compared` and `Remaining check: Human check` as two stacked cards in the right column (`0.39\textwidth`).
- **Rationale & Alternatives:** Eliminates the large empty space on the right after removing the other two cards and fixes the previous `Overfull \vbox` on page 15.
- **AI Usage Disclosure:** AI agent edited `slides/slides.tex`, rebuilt with `latexmk`, and verified page 15 visually at 180 dpi.
- **Verification:** `latexmk` exit 0 (20 pages, zero `Overfull \vbox` on page 15); rendered page 15 inspected visually: balanced, clean, no overlap. **Pending human review.**


---

### 2026-12-15 — AI-Assisted: made slide 16 (7, result analysis plan) and its script more concise

- **What happened / Artifacts:** `slides/slides.tex` rebuilt to `slides/build/slides.pdf` (20 pages) and `slides/script.md` synced:
  - Slide 16 (7): tightened Quantitative from 6 to 4 grouped bullets and Qualitative from 4 to 3 bullets, removing the previous `Overfull \vbox` on page 17.
  - `slides/script.md` (Slide 16 / 7): shortened from ~60 s bullet-by-bullet reading to ~45 s focused on the heatmap, key qualitative examples, and reporting rule.
- **Rationale & Alternatives:** Improves readability and slide breathing room while keeping every paper section and key finding intact.
- **AI Usage Disclosure:** AI agent edited `slides/slides.tex` and `slides/script.md`, rebuilt with `latexmk`, and verified page 17 visually at 180 dpi.
- **Verification:** `latexmk` exit 0 (20 pages, zero `Overfull \vbox` on page 17); rendered page 17 inspected visually: clean, balanced, no overlap. **Pending human review.**


---

### 2026-12-15 — AI-Assisted: clarified dataset vs proxy labels on slide 15 (6b) plot titles

- **What happened / Artifacts:** `slides/slides.tex` (Slide 15 / 6b) rebuilt to `slides/build/slides.pdf` (20 pages): updated the two plot titles from `MOCHA, BLEURT` and `SEAHORSE VI, Llama-3.1-8B judge` to `Data: MOCHA · Proxy: BLEURT` and `Data: SEAHORSE VI · Proxy: Llama-3.1-8B`.
- **Rationale & Alternatives:** Prevents readers from mistaking the proxy metric/model for a second dataset.
- **AI Usage Disclosure:** AI agent edited `slides/slides.tex`, rebuilt with `latexmk`, and verified page 16 visually at 180 dpi.
- **Verification:** `latexmk` exit 0 (20 pages); rendered page 16 inspected visually: crisp alignment, no overlap. **Pending human review.**


---

### 2026-12-15 — AI-Assisted: further shortened slide 16 bullet wording (script kept unchanged)

- **What happened / Artifacts:** `slides/slides.tex` (Slide 16 / 7) rebuilt to `slides/build/slides.pdf` (20 pages): tightened bullet wording in the left column so almost every bullet fits on a single line; `slides/script.md` for Slide 16 left untouched per user request.
- **Rationale & Alternatives:** Makes Slide 16 faster to scan while keeping the fuller spoken explanation in `slides/script.md`.
- **AI Usage Disclosure:** AI agent edited `slides/slides.tex`, rebuilt with `latexmk`, and checked page 17 visually at 180 dpi.
- **Verification:** `latexmk` exit 0 (20 pages, zero `Overfull \vbox` on page 17); rendered page 17 verified clean. **Pending human review.**


---

### 2026-12-15 — AI-Assisted: shortened slide 13 (5c) script to Stats-1 beginner level

- **What happened / Artifacts:** `slides/script.md` (5c / Slide 13, Loc's part): shortened from `~105 s` to `~65 s` (Loc total `~6 min 35 s`, deck total `15 min 05 s`), removing the potluck analogy, jargon (*ecological fallacy*, *two-level resampling*), and printed-decimal recitation, and explaining pooling, 7-family metric ablation (BLEU/COMET), and the >1.0 confidence interval width using only Stats 1 concepts (correlation, average, error bars / 95% CI). Slides and numbers unchanged.
- **Rationale & Alternatives:** Makes Slide 13 accessible to an audience with introductory statistics only while keeping it concise.
- **AI Usage Disclosure:** AI agent drafted the simplified script per user request.
- **Verification:** Checked against `slides/slides.tex` (slide 13 / 5c) and `results/revision/rev2_lofo_suite.csv`. **Pending human review** (Loc).


---

### 2026-12-16 — AI-Assisted: fixed slide 12 center spacing and single-line Takeaway

- **What happened / Artifacts:** `slides/slides.tex` (Slide 12 / 5b) rebuilt to `slides/build/slides.pdf` (20 pages): widened the center gutter (`0.53` + `0.45` → `0.51` + `0.44\textwidth`), shortened the left x-axis label to `ΔMC (row-drop − all rows)`, and tightened the Takeaway wording (`...raise, lower, or barely move it.`) so it fits cleanly on one line.
- **Rationale & Alternatives:** Resolves the tight middle gap and 1-word orphan wrap on the Takeaway line reported by the user.
- **AI Usage Disclosure:** AI agent edited `slides/slides.tex`, rebuilt with `latexmk`, and verified page 13 visually at 180 dpi.
- **Verification:** `latexmk` exit 0 (20 pages); rendered page 13 inspected visually: clean middle gutter, single-line Takeaway, no overlap. **Pending human review.**


---

### 2026-12-16 — AI-Assisted: removed "Question it answers" column on slide 14

- **What happened / Artifacts:** `slides/slides.tex` (Slide 14 / 6) rebuilt to `slides/build/slides.pdf` (20 pages): removed the `Question it answers` column from the left table (`What we measure`, 5 single-line rows at `\footnotesize`) and widened the right-column cards (`text width=5.6cm`) for balanced spacing and zero hyphenation.
- **Rationale & Alternatives:** Avoids a "reading off the slide" effect by keeping only the concise measure names on screen while the speaker explains why each is measured.
- **AI Usage Disclosure:** AI agent edited `slides/slides.tex`, rebuilt with `latexmk`, and verified page 15 visually at 180 dpi.
- **Verification:** `latexmk` exit 0 (20 pages, zero warnings on page 15); rendered page 15 inspected visually: clean, balanced, no overlap. **Pending human review.**


---

### 2026-12-16 — AI-Assisted: added low-budget simulation framing to slide 15 (6b) script and reordered slide headings

- **What happened / Artifacts:** `slides/script.md`:
  - Reordered all 18 slide headings so the section label precedes the slide number (e.g., `## 5c (Slide 13)`).
  - Updated Slide 15 (6b) to explicitly explain that we **simulate** a realistic low-budget future situation by hiding almost all human labels in MOCHA, SummEval, and SEAHORSE VI, keeping only *n* = 20–200, and checking against the full-dataset truth (with the five Colab LLM judges noted).
  - Updated Slide 16 heading to `## 7 (Slide 16) — Result analysis: summary` (note: renaming the matching frame title in `slides/slides.tex` was blocked by a Windows user-mapped file lock and left unchanged for this commit).
- **Rationale & Alternatives:** Clarifies where the human labels come from and why subsampling is used in Stage II.
- **AI Usage Disclosure:** AI agent drafted the script updates per user request.
- **Verification:** Checked against `slides/slides.tex` (slides 13–16) and `results/revised_x/todo_h_ppi_28cells.csv`. **Pending human review** (Loc).

---

### 2026-12-16 — AI-Assisted: checked Introduction citations against the Drive literature-review sheet

- **What happened / Artifacts:** Compared all 18 citation keys in `paper/sections/01-introduction.tex` (incl. the uncommitted P1–P5 outline block) with the 74 papers in the Drive sheet "Papers: Synthetic data evaluation (literature review)", tab `Synthetic data evaluation`. 16 are already in the sheet. Two are not, both added today in outline item P1 (human-annotated meta-evaluation): `fabbri-etal-2021-summeval` (SummEval, TACL 2021) and `liu-etal-2023-revisiting` (RoSE, ACL 2023). Drafted rows #75–#76 in `notes/lit/new_rows_2026-12-16.tsv` (same 10 columns as the sheet). The sheet itself was not edited: no Google Sheets editor connector is available in this session.
- **Rationale & Alternatives:** Keeps the sheet a complete record of what the paper cites. Group `C. Judges vs human labels` chosen to match row #11 (another human-label summarization meta-evaluation paper).
- **AI Usage Disclosure:** AI agent did the comparison, metadata lookup and one-line summaries (from abstracts only, not full papers).
- **Verification:** Titles, authors, venues checked with Semantic Scholar (SummEval DOI 10.1162/tacl_a_00373, TACL vol. 9; RoSE ACL Anthology ID 2023.acl-long.228, DBLP conf/acl). **Pending human review**; rows still to be pasted into the Drive sheet.

---

### 2026-12-16 — AI-Assisted: outline placeholders for motivation, method modules, and findings (reviewer request)

- **What happened / Artifacts:** Per Hoàng Lộc's request (write: motivation = problems of prior methods → what our contributions solve, fully/partly/little; proposed method = each main module and why it is designed that way; findings/insights → contribution to the field), added red outline placeholders directly in LaTeX:
  - `paper/main.tex`: new `outlineph` environment (red, small, breaks across columns); remove all before submission (`grep outlineph`).
  - `paper/sections/01-introduction.tex`: motivation outline, prior approaches P1–P5 each mapped to C1/C2/C3 with a `\tbd{fully/partly/little}` slot, plus "what we do NOT solve".
  - `paper/sections/06-reliable-protocol.tex`: method outline, modules M1–M5 (label integrity, row-drop/keep-one, Strat-MC, LOFO/suite stability, PPI++-style anchoring), each with goal / why / alternatives rejected / evidence slots; injections listed as analysis tools, not protocol modules.
  - `paper/sections/09-conclusion.tex`: findings outline F1–F4 with insight / field gain / scope slots, overall contribution, open problems.
- **Rationale & Alternatives:** Placeholders (not finished prose) so section owners (Intro: D; Sec. 6: B; Conclusion: all) make the claim-strength calls. Draft hints are taken from the current text of Sections 1, 4–7 and the appendix; no new numbers were typed (outlines point to sections instead).
- **AI Usage Disclosure:** AI agent drafted the outline structure and hint text and edited the LaTeX; content decisions (degree of each contribution, design reasons, field claims) are left as `\tbd{}` for humans.
- **Verification:** Clean build with `lualatex` + `bibtex` (22 pages, 0 undefined references/citations); page 2 checked visually. Note: plain `latexmk` exits 12 here because BibTeX run on `build/main` cannot find `custom.bib`/`acl_natbib.bst` (also happens without these edits); running `bibtex main` inside `build/` with `BIBINPUTS=..` works. **Pending human review.**

---

### 2026-12-17 — Decision — Propose a verification and repair pipeline for team review

- **What happened / Artifacts** — Added the proposal to `TODO.md` and the decision table in `docs/plan.md`. The proposed paper would document conflicting labels, explain why meta-correlation can miss them and test a pipeline that verifies the intended quality difference against the source. The verifier would see randomized answers without their requested levels. Failed contrasts would receive a targeted edit and another check, or be marked unresolved.
- **Rationale & Alternatives** — A different string can still express the same answer. Compare against original generation, an anti-duplicate prompt, random retries and verification alone. At matched cost, require blinded human evidence of better contrasts and evaluate metric choice on held-out human ratings. If supported, replace main-text PPI++ with the pipeline. Otherwise keep the audit as the main contribution and report unsuccessful or inconclusive repairs. Adding both methods as headline contributions would split the paper across two research questions.
- **Prior work and protocol** — Retain Colab outputs, judge runs, Vietnamese analyses, PPI++ coverage results and all H1–H3 outcomes. Reuse scores only for matching inputs and configurations. New texts require fresh scoring. No scope pivot has been adopted, no hypotheses or filtering rules changed, and no new runs or API spending were authorized by this proposal. Record any adopted post-freeze protocol change explicitly as a Protocol Deviation.
- **AI Usage Disclosure** — The user requested a concrete pipeline proposal and asked to preserve the value of the Colab work. AI drafted the checklist and summarized the tradeoffs. The authors retain responsibility for the design and final paper.
- **Verification** — Cross-checked the proposal against the existing protocol, experiment backlog and calibration records. Documentation only. No new experiment or model call. Pending human review.

---

### 2026-12-16 — AI-Assisted: added SummEval and RoSE rows to the Drive literature-review sheet

- **What happened / Artifacts:** Follows the entry above. On the user's request, rows #75 (SummEval) and #76 (RoSE) from `notes/lit/new_rows_2026-12-16.tsv` were typed into sheet rows 77–78 of "Papers: Synthetic data evaluation (literature review)", tab `Synthetic data evaluation`, through the user's Chrome (Claude in Chrome). No other cells were changed. The sheet now lists 76 papers.
- **AI Usage Disclosure:** AI agent entered the rows in the browser; content as drafted in the entry above.
- **Verification:** Re-exported the tab as CSV through the Drive connector; both new rows match the TSV cell for cell. **Pending human review** of group, rank and summary wording.

---

### 2026-12-16 — Audit — ACL review of the released-score analyses

- **What happened / Artifacts** — Reviewed the active LaTeX inputs at `2f2ba51`, generated assets, `docs/protocol.md`, E1/E3/E6 and revision, X1–X12 and calibration code paths. Used read-only Python with SciPy 1.16.3, NumPy 2.3.5 and pandas 2.3.3 to independently rank cached MOCHA validation scores and RoSE CNN/DM test tensors. Covered Qwen3-30B, Llama 3.3 70B and Llama 4 Scout, both few-shot and zero-shot. No model inference, changed filters, stochastic runs, paid calls or protocol changes. Inputs retain the original release and score manifest provenance.
- **Rationale & Alternatives** — Check numerical agreement within this repository separately from agreement with the baseline publication. Recommendations in `TODO.md` and `docs/acl-review.md` await author decisions.
- **AI Usage Disclosure** — The authors requested a review. AI inspected code, checked the saved results and ran deterministic rank, duplicate and source-join diagnostics.
- **Verification** — MOCHA G1 passed. Maximum absolute differences were 0.000219 for 28 human correlations and 0.000550 for 168 synthetic correlations. All six pooled and row-drop MCs matched `results/revision/rev1_unified_table1.csv`. All 1,436 reference/question/context triples matched each human and synthetic source set. Independent RoSE pooled and within-reference correlations matched `results/revision/rev2_rose_per_config.csv` to numerical precision. Original bootstrap draws and model scoring were not rerun. Pending human review.

### 2026-12-16 — Finding — unresolved RoSE discrepancy and exploratory metric-selection check

- **What happened / Artifacts** — Compared the RoSE half of [Eigler et al., Table 6](https://aclanthology.org/2026.acl-srw.125.pdf#page=10) against `rev2_rose_per_config.csv` in the published metric order (BLEU, chrF, ROUGE, four configurations each), with few-shot then zero-shot columns for Scout, Llama 3.3 and Qwen. Human values matched to rounding. Of 72 pooled synthetic correlations, 67 differed by more than 0.001, with a maximum of 0.09432 for Llama 3.3 few-shot BLEU-4. Checked all six raw RoSE test JSONL files for level counts, missing predictions and agreement of original scores with requested levels. Each had 500 items per level, no empty predictions and matching levels. Cause unresolved. Treat the RoSE comparison as provisional. The MOCHA G1 rule was not extended to RoSE.
- **Rationale & Alternatives** — A change in MC alone cannot tell us whether the best-scoring metric is useful. Added a descriptive in-sample check of the gap to the highest pooled human correlation using all settings in `results/revised_x/x6_decision_stability.csv`. No change to hypotheses or the original estimates.
- **AI Usage Disclosure** — AI wrote `scripts/review_metric_selection.py`, compared published values and interpreted the exploratory check for author review.
- **Verification** — Ran `python -B scripts/review_metric_selection.py` and checked against an independent CSV join using `results/e1/rhum.csv` and `results/revision/rev2_rose_per_config.csv`. Stratified versus pooled gaps were smaller/equal/larger in 1/5/0 MOCHA and 1/2/3 RoSE settings. Deterministic, no sampling or new model revisions. These counts are descriptive and carry no inferential claim. Pending human review.

### 2026-12-16 — AI-Assisted — literature review and proposed motivation

- **What happened / Artifacts** — Added a prioritized ACL review to `TODO.md`, source-linked notes in `docs/acl-review.md` and an introduction proposal for D and Hoàng Lộc in `docs/motivation-draft.tex`. Checked primary papers on Meta-Judge, DHP, local comparison, grouping, diagnostic tests and prediction-powered evaluation. Used MOCHA validation Qwen zero-shot source 531 and the existing generated keep-low and keep-high macros. Kept the owned sections, team checklist items and protocol intact.
- **Rationale & Alternatives** — Start with a real repeated answer and show the sensitivity to retaining different labels. Keep the proposed framing separate until the section owner reviews it.
- **AI Usage Disclosure** — Human-directed paper critique and motivation request. AI conducted targeted literature searches, checked citations, drafted prose and compiled a local preview. No Drive data were accessed.
- **Verification** — All 45 original citation keys occur in `paper/custom.bib`. Key claims were checked against selected primary sources, not the entire bibliography. LuaLaTeX and BibTeX produced `paper/build/motivation-review/preview.pdf` with the proposed introduction substituted in a disposable copy. Confirmed the example, generated estimates and resolved references. The draft still has outlines in §§6 and 8 and conclusion text on page 9. Pending human review.

---

### 2026-12-16 — AI-Assisted — prior art and research proposal for partial orders

- **What happened / Artifacts** — Added `docs/partial-order-research.md` and linked it from `TODO.md`. Reviewed NLG meta-evaluation, partial ranking and abstention, incomplete preferences, minimax regret, performance bounds, and benchmark robustness via ACL Anthology, arXiv and primary publications. Semantic Scholar search was rate limited. This was a targeted novelty review.
- **Rationale & Alternatives** — The requested feasibility assessment distinguishes a deterministic sensitivity audit from semantic relabeling and a trained preference model. Evaluation design and scope remain proposals. No changes to H1–H3, the protocol, decision log or manuscript.
- **AI Usage Disclosure** — User requested deep research, novelty assessment, implementation and evaluation advice. AI searched sources, drafted the assessment and proposed a blinded, held-out evaluation.
- **Verification** — Linked primary papers for each line of work. No priority claim. Pending human review.

### 2026-12-16 — Experiment — exploratory duplicate-resolution sensitivity on MOCHA validation

- **What happened / Artifacts** — At base `2f2ba51`, ran `python -B scripts/audit_partial_orders.py` against E1 cached validation data (1,436 references per setting, six requested levels, 28 configurations, 4,009 human-rated outputs used for G1 only). Used the released Qwen3-30B, Llama 3.3 70B and Llama 4 Scout zero- and few-shot outputs from `data/raw/meta-judge/mocha.zip` via E1. Existing source checksums and score manifest apply. No new inference, model revisions, random sampling or paid calls. Saved stdout in `results/revision/partial_order_mocha_pilot.csv`.
- **Rationale & Alternatives** — Compare choosing one observed level for each distinct answer against all strict extensions of the interval order. Measure worst-case differences on equal-reference pairwise accuracy, with half credit for metric ties and single-answer references omitted from the distinct-pair score. Added an exploratory worst-case test allowing arbitrary strict orders at a limited number of references. No change to the main analysis.
- **AI Usage Disclosure** — AI designed, coded and ran the deterministic pilot and verification checks for the requested assessment.
- **Verification** — Both MOCHA G1 thresholds passed across all configurations. Compared choice and extension sets against independent enumeration for every nontrivial partition of six positions (203 total including the single-group skip). Tested the unrestricted margin formula against exhaustive permutations for 500 tied-score examples per size 2–6, NumPy seed 20261216. The second run preserved all original pilot fields after adding the stress test. Pending human review.

### 2026-12-16 — Finding — duplicate prevalence and winner sensitivity differ

- **What happened / Artifacts** — In the exploratory pilot, Qwen zero-shot has 844 references with collisions and 142 with more than one ordering. Four settings have a weak winner under every allowed completion. Neither Scout setting has one. The few-shot and zero-shot Llama 3.3 winners can be strictly beaten after freeing 32 and 1 reference orders respectively. Full six-setting outcomes and uncertainty assumptions are recorded in `docs/partial-order-research.md`.
- **Rationale & Alternatives** — These results concern a fixed synthetic pairwise decision. They cannot establish semantic validity, improved human agreement, or robustness of pooled MC.
- **AI Usage Disclosure** — AI interpreted the complete pilot grid for the team.
- **Verification** — Checked both completion sets and all model/prompt settings against the pilot CSV. Pending human review.

---

### 2026-12-16 — AI-Assisted — offline pipeline for reviewing proposed replacements

- **What happened / Artifacts** — The user requested a practical pipeline direction. AI checked related work, drafted `docs/repair-pipeline.md`, and built `scripts/build_repair_demo.py` and `scripts/repair_demo.html`. Local outputs are ignored under `build/repair-demo/` to keep benchmark text out of the distributable template.
- **Rationale & Alternatives** — Demonstrate how a visible duplicate can disappear without restoring a quality difference. Reuse cached pairs without querying models. This is a design proposal with no change to the manuscript, existing annotation study or protocol.
- **AI Usage Disclosure** — Human-directed ideation. AI drafted the implementation, evidence summary and test plan. No human judgments were collected.
- **Verification** — Simulated all 24 card interactions and JSON export in Node with a mock DOM, covering all four responses and distinct sources. No visual browser inspection. Pending human review.

### 2026-12-16 — Experiment — availability of alternative adjacent MOCHA pairs

- **What happened / Artifacts** — Ran `python -B scripts/build_repair_demo.py` on E1 MOCHA validation at base `2f2ba51`, 1,436 sources, Qwen3-30B, Llama 3.3 70B and Llama 4 Scout, zero- and few-shot released outputs. Same E1 archive and revisions, no new inference. All adjacent pairs counted deterministically. Seed 20261216 controls only practice deck sampling and display order. Source 531 is the fixed opening example. Results in `build/repair-demo/counts.csv`.
- **Rationale & Alternatives** — Prefer an alternate prompt, then another model for the entire pair. Select by text inequality without consulting scores. This tests candidate availability and does not judge severity.
- **AI Usage Disclosure** — AI ran and interpreted the exploratory audit. No paid calls or model training.
- **Verification** — Checked grid completeness, matching context, question and reference, and adjacent pair counts against `results/e1/collision_pairs.csv`. Of 43,080 source-setting comparisons, 4,427 were identical. Of those, 2,761 had a different pair under the other prompt, 1,654 required another model and 12 stayed unresolved. No MC or human validation claims. Pending human review.

---

### 2026-12-17 — AI-Assisted — Separate the paper review from the team checklist

- **What happened / Artifacts** — Moved the reviewer checklist and detailed paper edits to `docs/acl-review.md`. Shortened `TODO.md` and updated the checklist link in `docs/plan.md`.
- **Rationale & Alternatives** — Keep the team's immediate tasks easy to scan while retaining the evidence and technical advice in the review. The repair proposal remains open and paid runs remain on hold.
- **AI Usage Disclosure** — The user requested the separation and plain wording. AI reorganized and edited the documents.
- **Verification** — Checked local links and the nine review actions against the previous checklist. No change to the protocol, manuscript or results. Pending human review.

---

### 2026-12-17 — AI-Assisted — Standardize review names and refresh the project guide

- **What happened / Artifacts** — Updated the README, checklist, team plan, Vietnamese guide and draft status. The review formerly at `docs/acl-review.md` is now [Astra v1](../notes/Astra_review_v1_2026-12-16.md). Fable and Astra follow the Opus filename pattern. The three PDFs moved from `notes/papers/` to `references/`. The [plan](plan.md) links to the earlier schedule and Triet's baseline review at `572f6db`. The earlier December 16 entries above were appended from the local research notes after the published December 17 decision.
- **Rationale & Alternatives** — Keep one active checklist. Preserve earlier decisions and point readers to historical material without presenting the old deadlines or build claims as current. Include the previously logged scripts, demo template and aggregate pilot CSV referenced by the review and proposals. The generated deck stays local.
- **AI Usage Disclosure** — The user requested consistent names, documentation cleanup and publication. AI organized the files, updated the text and checked the staged changes.
- **Verification** — Checked local links against the Git index, compared the PDF contents and decision rows, verified the prior log remains an unchanged prefix and parsed the supporting Python scripts. No new experiment or change to the manuscript or protocol. Pending human review.

---

### 2026-12-17 — AI-Assisted — Organize the ACL review skills

- **What happened / Artifacts** — Indexed the twelve existing project checklists under `.agents/skills/` in `AGENTS.md` by review task. Read the experiments, reproducibility and review-process guides for this review.
- **Rationale & Alternatives** — Keep skill folders discoverable under their existing names. Use the guides for questions to check against evidence. Venue dates and policy claims need current confirmation.
- **AI Usage Disclosure** — The user requested regular ACL reviews and a versioned skill set. AI grouped the existing files and added directions for future reviews.
- **Verification** — Checked the twelve folder names against skill metadata and inspected the file list. No study or protocol change. Pending human review.

---

### 2026-12-17 — Audit — Recheck apparent numerical contradictions

- **What happened / Artifacts** — At base `2d3cc50`, traced MOCHA Qwen zero-shot in `results/e1/mc.csv`, `results/e2/intersection_mc.csv`, `results/revision/extra_rowdrop_variants.csv` and X5. Ran both modes of `scripts/check_rose_scores.py` on Eigler et al. Table 6 and RoSE CNNDM test. Saved `results/revision/rose_scorer_check.csv` and [Astra v2](../notes/Astra_review_v2_2026-12-17.md). The six released settings are Llama 4 Scout, Llama 3.3 70B and Qwen3 30B, each few-shot and zero-shot. No new model or sampling. Upstream revisions unverified. The local rose.zip SHA-256 is `06dd8ebbb1bfba55630b745dc3f1008868e26dfa2876cc5090077d22c1887513`.
- **Rationale & Alternatives** — Separate different filtering populations from differences in scorers or source data. Rescore the same 18,000 rows with the local pipeline and cached Evaluate BLEU (13a), SacreBLEU 2.4.3 and rouge-score 0.1.2. Keep the original paper cache intact.
- **AI Usage Disclosure** — The user requested a recheck. AI inspected the paper, release files and code, wrote the offline comparison and interpreted the output.
- **Verification** — All 500 six-level groups per setting were complete. Original, processed and explicit damage labels agreed. Both local correlation columns matched the saved results within 1e-10 for every setting. Human correlations matched Table 6 to rounding. No rerun of G1 or change to the protocol. Pending human review.

### 2026-12-17 — Finding — Local reproduction and external agreement are separate questions

- **What happened / Artifacts** — MOCHA MC values 0.632, 0.541 and 0.508 correspond to dropping colliding rows, filtering whole references and using a shared clean intersection. On RoSE, 67 of 72 local synthetic cells and 66 library cells differed from Table 6 by more than 0.001. Llama 3.3 few-shot BLEU-4 moved from 0.303 to 0.276 versus 0.209 published.
- **Rationale & Alternatives** — A scorer change alone did not reconcile the values. The Qwen zero-shot increase survives, but the pooled winner depends on the scorer. Exact upstream files, exclusions and software versions remain open. Treat the comparison as a local sensitivity result.
- **AI Usage Disclosure** — AI summarized the numerical audit for the authors.
- **Verification** — Checked the extracted table against the PDF layout, reviewed all six settings and checked for corresponding generated test records in the local correlations archive. No evidence of fabrication from these differences. Pending human review.

### 2026-12-17 — Experiment — Reuse the Colab judges on original MOCHA answers

- **What happened / Artifacts** — `python -B scripts/repair_pilot.py` joined the saved MOCHA validation X7 subset (seed 202612137) to E1 and the five local judge files by ID. See `results/revision/repair_judges.csv` and `results/revised_x/x7_judges/gpu_run_metadata.csv` for IDs and precision. Qwen/Qwen2.5-7B-Instruct, NousResearch/Meta-Llama-3.1-8B-Instruct, unsloth/gemma-2-27b-it-bnb-4bit, mistralai/Mistral-Small-24B-Instruct-2501 and openai/gpt-oss-20b were reused as saved. Model revisions were not independently verified.
- **Rationale & Alternatives** — Check within-question decisions on already scored answers before considering a judge for repairs. No old score was assigned to a new comparison.
- **AI Usage Disclosure** — The user requested a no-spend start. AI wrote and ran the audit.
- **Verification** — All five valid counts and Spearman correlations reproduced X7 within 1e-12. The 500 items covered 433 questions, with 70 within-question pairs and 18 human ties. The remaining 52 include 14–19 judge ties per model. Descriptive only, some answers recur. Pending human review.

### 2026-12-17 — Decision — Develop cached substitutions before any generation

- **What happened / Artifacts** — Started a separate exploratory pilot on MOCHA validation, documented in `docs/plan.md`, `docs/repair-pipeline.md` and `TODO.md`. Keep one original answer or replace the whole pair with the same model's alternate prompt. Include original distinct pairs as controls. No new model calls or authorized paid experiment.
- **Rationale & Alternatives** — Test whether the procedure supports independent judgments before trying targeted rewrites. A changed string alone provides no semantic evidence. This is development work outside the frozen tests. No new confirmatory claim, change to H1–H3 or adoption of a new section 7.
- **AI Usage Disclosure** — The user directed the pilot. AI proposed the sampling and evaluation procedure and prepared the code and documentation.
- **Verification** — Reviewed scope against the existing proposal. Pending human review.

### 2026-12-17 — Experiment — Offline blind review rehearsal

- **What happened / Artifacts** — Built `scripts/repair_pilot.py` using the grid in `scripts/build_repair_demo.py` and `scripts/repair_demo.html`. Seed 20261217, demo seed 20261216, MOCHA validation, the same six generator/prompt settings as E1. No new inference. The initial source-ID exclusion left 968 sources, 3,054 repeated adjacent pairs, 1,895 single and 1,916 whole-pair candidates (1,053 different alternatives in common).
- **Rationale & Alternatives** — Multiple source IDs can share a passage or question. Before collecting any responses, also excluded exact passage and question matches to the blocked X7, demo and X10 reference groups. Balanced the two candidate arms and one control arm across all six settings. The final development pool has 202 sources and 536 repeated pairs. There were 337 single replacements and 348 whole-pair candidates, including 212 with both available and different. See `results/revision/repair_availability.csv`. The reader decks and key stay under ignored `build/repair-pilot/`.
- **AI Usage Disclosure** — AI wrote, ran and checked the sampler, interface and response decoder. Test choices were simulated for software testing only.
- **Verification** — Rechecked adjacent collision counts, deck hash stability, source uniqueness, hidden fields, side reversal, missing/duplicate responses and invalid choices. Both tests in `scripts/test_repair_pilot.py` passed. A Node smoke test advanced through both decks without feedback. No human judgments or repair success estimates. Pending human review.

---

### 2026-12-17 — Audit — Run the original RoSE lexical evaluation on CPU

- **What happened / Artifacts** — After pushing 4dc3d36 and 53f46ff, checked out eiglerl/meta-judge at b320b0ba822d2ad4f3105d8c612a6ccc488e6fb5 under ignored build/rose-original. Ran scripts/rose_upstream.py in envs/eval-torch with --smoke, then --workers 3, then --summarize on the completed score files. See results/revision/rose_upstream.csv. RoSE CNNDM test, 500 sources × six levels for each combination of Llama 4 Scout, Llama 3.3 70B and Qwen3 30B with zero/few-shot prompts. Fixed released outputs, no sampling, no new model calls. Generator revisions beyond the release are unknown.
- **Rationale & Alternatives** — Run the authors' ProcessedDataset.load, eval_dataset, hf_metrics wrappers and hf_metrics_corr directly. Use the default batch size 32, no length filter and negative damage as in Eq. 2. No 28-metric claim. Disabled CUDA and provided import placeholders for unused BLEURT, COMET and BERTScore. Initial Windows torch import and device checks failed before scoring. Importing torch first and setting CUDA_VISIBLE_DEVICES to -1 resolved both.
- **AI Usage Disclosure** — The user requested an original-code test. AI inspected the release, wrote the runner, executed the CPU jobs and checked the results.
- **Verification** — Clean source revision, matching Git blob IDs fb89215072945071938cb219976a12a0f1cb7793 (rose.zip) and 0d31b7ca678821d496526d15010bc70b781bd25e (correlations.zip), matching Evaluate module hashes for BLEU, chrF and ROUGE. CPU smoke and full run passed, all six complete 3,000-row sets and labels checked. Pending human review.

### 2026-12-17 — Finding — Separate upstream reproduction from the published table

- **What happened / Artifacts** — The 72 lexical correlations matched the prior library rerun to within 5e-11. 66 differed from the rounded paper values by more than 0.001. The Llama 3.3 few-shot BLEU-4 result was 0.275812 versus 0.209 published. Updated notes/Astra_review_v2_2026-12-17.md.
- **Rationale & Alternatives** — The default upstream code on released files does not resolve the discrepancy. An exploratory sweep of the optional maximum prediction length could not fit all four ROUGE rows within 0.001 in any setting. No fitted cutoff was adopted. Avoid claiming exact replication. Preserve the local aggregation sensitivity comparison.
- **AI Usage Disclosure** — AI compared the Table 6 extraction and library outputs against the original CPU run.
- **Verification** — Repeated the cutoff check from raw upstream scores after an initial screen on the cached ROUGE scores. Smallest maximum error across settings and cutoffs exceeded 0.008. The original paper-time environment and inputs remain unconfirmed. Pending human review.

### 2026-12-17 — Decision — Test blind correction as the third contribution

- **What happened / Artifacts** — Prioritized the method in TODO.md and docs/plan.md. Revised docs/motivation-draft.tex and docs/repair-pipeline.md around failed comparisons, sensitivity to labels and verification by independent correction. The owned manuscript and protocol are unchanged.
- **Rationale & Alternatives** — A reader seeing both answers can copy the difference. Assign each version to a different reader, require passage evidence and allow uncertainty. Preserve blind pair judgments and held-out metric selection as independent outcomes before claiming an improvement. Calibration remains in the current manuscript until the authors decide.
- **AI Usage Disclosure** — The user asked to strengthen the third contribution. AI used the ACL topic-selection and writing guides, checked earlier round-trip QA filtering and factual correction work, and drafted the proposal. Priority unverified.
- **Verification** — Compared the framing with Figure 1 and the existing research plan. This is exploratory work after the freeze, without changes to the registered tests. Pending human review.

### 2026-12-17 — Experiment — Generate blind correction packets on MOCHA development data

- **What happened / Artifacts** — Ran python -B scripts/repair_by_correction.py. Used the same six E1 MOCHA validation generator/prompt settings and X7 checks as the earlier offline pilot. Excluded exposed questions and passages including the 36-pair pilot (seed 20261217). Packet assignment seed 20261218. No paid calls or new inference. See results/revision/repair_correction_counts.csv and scripts/correction_editor.html.
- **Rationale & Alternatives** — On 104 remaining sources, the first strict one-word rule proposed only three of 212 repeated comparisons, all from one passage. A substitution of disc for frisbee illustrates a potential paraphrase. After inspecting this development result, added a short-span fallback requiring overlap with the passage or reference. This exploratory change added 32 proposals and left 177 abstentions. Keep both counts and require a fresh evaluation before any performance claim.
- **AI Usage Disclosure** — AI implemented candidate selection, private editor forms and response checks. No real reader decisions were supplied or simulated as research results.
- **Verification** — 22 distinct passages, one version per editor. Four Python tests passed including the prior 36-pair deck and negative checks on quotes, missing IDs and reused forms. Node smoke-tested both new forms with temporary test choices. Generated texts, keys and individual responses stay under ignored build/. No semantic success rate established. Pending human review.

---

### 2026-12-17 — AI-Assisted — Draw the repair pipeline and organize documentation

- **What happened / Artifacts** — Added the Mermaid flowchart to docs/repair-pipeline.md. The four active documents are the pipeline, plan, protocol and this log, renamed from docs/research-log.md. Moved the Colab guide to notebooks/e1_colab.md and the course guide to report/guide-beginner.md. Moved the motivation draft, partial-order study, paused experiment draft and earlier repair exercises to notes/. Updated links, instructions and the E1 bundle script.
- **Rationale & Alternatives** — Keep the working method easy to find while preserving earlier drafts and pilot instructions. The diagram separates the current blind reader exercise from the proposed automated verification and downstream evaluation. No protocol or results changed.
- **AI Usage Disclosure** — The user requested the diagram, document cleanup and uppercase log name. AI drew the flowchart, organized the files and checked references.
- **Verification** — Checked case-sensitive local links, parsed the Mermaid flowchart syntax and built a temporary E1 archive containing the relocated guide. Preserved the previous log content byte for byte before this entry. Pending human review.

### 2026-12-17 — Audit — Check the RoSE aggregation comparison across scorers

- **What happened / Artifacts** — Recomputed Spearman MC for both aggregation methods and both implementations from results/revision/rose_scorer_check.csv with SciPy. Compared all six zero-shot and few-shot settings of Qwen3-30B, Llama 3.3 70B and Llama 4 Scout on the released RoSE CNN/DailyMail test split against rev2_rose_per_config.csv, rose_upstream.csv, build/rose-table6.json and results/revised_x/x4_x11_ablation_and_rose_cis.csv. Checked x5_matched_estimand.csv and results/revision/extra_headline_deltas_suite.csv. Fixed outputs from the preceding audit at upstream b320b0b, no new sampling, inference or bootstrap.
- **Rationale & Alternatives** — Separate agreement with the released code from agreement with the published table. Check the direction of the change and the leading setting under each implementation.
- **AI Usage Disclosure** — The user requested a judgment on reproducibility. AI recomputed the correlations and checked the saved intervals and rankings.
- **Verification** — All local MC values matched the aggregation table inputs. All 72 library pooled correlations matched the upstream rerun at saved precision. Human correlations matched Table 6 to rounding, while 66 synthetic correlations differed by more than 0.001. Qwen zero-shot rose from 0.091 to 0.825 locally and from 0.245 to 0.860 with the libraries. The local family-resampled interval includes zero. Pending human review.

### 2026-12-17 — AI-Assisted — Clarify the RoSE evidence in the abstract and Section 5

- **What happened / Artifacts** — Revised paper/sections/00-abstract.tex and 05-finding-aggregation.tex. Updated scripts/generate_revision_paper_assets.py and regenerated paper/figures/data/fig1_numbers.tex and paper/tables/tab2-aggregation.tex. Closed the RoSE wording task in TODO.md and kept the reading list open.
- **Rationale & Alternatives** — Lead with aggregation sensitivity on released summaries. Identify the implementation behind the pooled leader and limit the library comparison to point estimates. No protocol, experimental or data changes.
- **AI Usage Disclosure** — The user directed the edits and checklist update. AI revised prose, generated the library values and checked the sources.
- **Verification** — Regeneration produced byte-identical files on repeat. Checked TeX delimiters, macro definitions, labels, citation keys and Qwen zero-shot top-three overlap. PDF build unverified. MiKTeX was unavailable in the sandbox, automatic review could not authorize an external build and offline Tectonic lacked cache access. Pending human review.

### 2026-12-17 — Decision — Screen proposed C3 comparisons locally

- **What happened / Artifacts** — Starting from ad41855, added scripts/c3_auto.py and scripts/c3_verify.py, shared the development split with scripts/repair_by_correction.py and updated docs/repair-pipeline.md and docs/plan.md. Use a fixed local model to inspect the original and proposed answer in separate contexts. Require preservation of the original, exact restoration after case and whitespace normalization and a valid sentence citation for each. Keep uncertainty, malformed replies and failures in the denominator.
- **Rationale & Alternatives** — Reuse saved generators without new Colab costs. Compare to taking the intact next-level answer under the other prompt, on the very same attempts. C3 searches several levels and favors edits that are easy to reverse. This is a development diagnostic with unequal search budgets. Neither a valid sentence number nor a repeated decision by the same model establishes human validity. The verifier shares a model family with one generator. No changes to frozen tests, the main paper claim or the paid-run hold.
- **AI Usage Disclosure** — The user requested an automated pipeline. AI implemented the runner, prompt, constructed checks, tests and documentation and selected the small local verifier for this pilot.
- **Verification** — Reviewed the three input fields and the separation of the answer key, human forms, verifier calls and E1 lookup. Pending human review.

### 2026-12-17 — Audit — Identify what the C3 editor actually changes

- **What happened / Artifacts** — Rebuilt MOCHA validation inputs from cached E1 and X7, using the pilot seeds 20261217 for sample selection and 20261218 for the two reader forms. Preserved the demo, X7, X10 and 36-pair exercise exclusions. Checked all six zero-shot and few-shot settings of Llama 4 Scout, Llama 3.3 70B and Qwen3-30B. Compared each proposal verbatim with its donor and all stored generator answers for the same source before inference.
- **Rationale & Alternatives** — A short change to the repeated answer may simply select an existing sentence. Separate these cases from new text and look up complete E1 scores only after screening. A score on a similar answer cannot stand in for a missing score.
- **AI Usage Disclosure** — AI compared cached answers and audit keys, implemented the origin breakdown, and added synthetic regression tests in scripts/test_c3_auto.py.
- **Verification** — All 212 attempts on 104 eligible sources and all 44 private IDs and assignments matched the existing exercise. Of 35 proposals on 22 sources, 33 exactly matched the donor and two were new to the source. There were 29 distinct source and answer pairs. Of 130 intact alternatives, 17 shared an attempt with C3 and seven were identical to C3 on that attempt. The verifier needs 53 unique prompts for C3 alone and 241 with the baseline. All 14 unit tests passed, including intentional failures on synthetic fixtures. No new generator inference, G1 rerun or human responses. Pending human review.

### 2026-12-17 — Experiment — First automatic C3 check failed the controls

- **What happened / Artifacts** — Ran envs/eval-torch/.venv/Scripts/python.exe -B scripts/c3_auto.py --device cuda --batch-size 4 on the MOCHA validation split above. Used Qwen/Qwen2.5-1.5B-Instruct revision 989aa7980e4cf806f80c7fef2b1adb7bc71aa306, weights SHA-256 dd924a11b4c220f385b51ffa522daea7c9f3d850e31b162bb5661df483c6d3ee, seed 20261217, greedy decoding up to 96 new tokens, RTX 5060 Laptop GPU, bfloat16, Python 3.11.18, PyTorch 2.11.0+cu128, Transformers 4.57.6. Ran eight constructed controls and 241 distinct single-answer prompts covering all six generator settings. No Colab or paid inference.
- **Rationale & Alternatives** — Diagnose feasibility and verifier errors. Continued with the development inputs for error analysis despite the failed checks. These results cannot validate an edit, rank methods or support a paper claim.
- **AI Usage Disclosure** — AI ran local inference, inspected diagnostics and implemented a parser correction and cache-only replay. The user requested automation. No reader responses were supplied or simulated in the experiment.
- **Verification** — Weight checksum passed. The initial integer-only parser rejected quoted sentence keys. Zero of eight controls passed and every proposed pair had at least one invalid response. Preserved the first summaries privately in build/c3-auto/integer-only. After inspecting outputs, accepted canonical decimal JSON keys alongside integer indices and replayed the same batches without changing the prompt or restoration rule. One of eight controls passed and zero of four supported answers were kept. On C3, 177 attempts had no proposal, 21 had invalid responses and 14 had the original corrected. Intact retries had 82, 105 and 25 respectively. Neither screen passed any pair. In 70 C3 answer checks, 37 requested a correction without a change and two failed the schema. See results/revision/c3_auto.csv, c3_controls.csv and c3_score_coverage.csv. All 28 E1 scores were available for both sides of 33 C3 and 130 retry proposals. G1 was not rerun. Pending human review.

### 2026-12-17 — Audit — Demonstrations did not resolve the verifier failure

- **What happened / Artifacts** — Ran scripts/c3_auto.py --device cuda --batch-size 4 --check-examples with the same local snapshot, environment, seed and decoding settings. Added three fictional demonstrations and a short-answer instruction after seeing the original controls. Reused the eight constructed inputs only. Recorded results/revision/c3_controls_examples.csv and updated TODO.md and docs/repair-pipeline.md.
- **Rationale & Alternatives** — Check whether showing the required answer format could reduce needless rewrites before any further benchmark runs. The diagnostic is exploratory and uses previously seen checks. A future test should separate support judgments from corrections and include fresh controls.
- **AI Usage Disclosure** — AI wrote the demonstrations, ran the diagnostic, checked the aggregate files and documented limitations. No changes to the frozen protocol or manuscript claims.
- **Verification** — Three of eight passed, including only one of four correct answers. No second MOCHA inference or human validation. The original prompt remains the sole source of automatic MOCHA decisions. Replaying it reproduced all 73 checked files byte for byte. Verified the denominators for all six settings, 44 private form IDs, 152 local links, git diff --check and 14 unit tests. Pending human review.
