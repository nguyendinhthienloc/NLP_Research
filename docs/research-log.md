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
