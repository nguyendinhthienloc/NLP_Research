# Agreement Is Not Validity: Synthetic Data Evaluation for NLG Metric Meta-Evaluation

> **Main problem (renamed 2026-12-14): synthetic data evaluation**: is LLM-generated evaluation data valid evidence for validating metrics and LLM judges? LLM-as-a-judge is context, not the main problem.

ACL long-paper draft, slides, reproducible audit scripts, and `mcaudit` Python toolkit for **Noise-Aware and Debiased Meta-Evaluation** across English, Czech, Slovak, Ukrainian, and Vietnamese.

- **Active branch:** `method-pivot-noise-aware-meta-eval`
- **Google Drive (All Outputs & Literature Review):**
  - Unified Drive folder: [`NLP_MetaEval`](https://drive.google.com/drive/folders/1FZddIohJf_7Rpi1NxTMeIKSRpYa7rL-l) (`main.pdf`, `slides.pdf`, `guide-beginner.md`, Colab T4 notebook, `phase2_colab_raw/`, `results_tables/`, and Literature Review sheet)
  - Literature Review Sheet (inside `NLP_MetaEval`): [`Papers: Synthetic data evaluation (literature review)`](https://docs.google.com/spreadsheets/d/1C4XgxNEajkXkE-u4ZrFQCqycQp5S2q5tLhkkClm9N2Y/edit?usp=drivesdk)
  - Course Drive Project: [`NLP_Seminar`](https://drive.google.com/drive/project/1jY6r_O8v9lnLsjXDe9CMtFf3LwcXdjQ) *(add `NLP_MetaEval` via Drive UI; Drive v3 API returns `parentNotAFolder` for `application/vnd.google-apps.project`)*

## Key Documents

- [`docs/guide-beginner.md`](docs/guide-beginner.md): plain-Vietnamese guide to the entire project, math, and Q&A.
- [`docs/plan.md`](docs/plan.md): decisions, timeline, roles, and Phase 1–2 checkpoints.
- [`docs/protocol.md`](docs/protocol.md): definitions, hypotheses, equations, and statistical procedures.
- [`docs/research-log.md`](docs/research-log.md): append-only research, audit, and AI-disclosure log (per [`AGENTS.md`](AGENTS.md)).

## Repository Layout

| Path | What | Build / Run |
|---|---|---|
| `src/mcaudit/` | Core library: `diagnostics.py` ($w_i = e^{-\alpha n_{\mathrm{dup}}}$), `estimators.py` (`RW-MC`, `Stratified-RW-MC`, `Family-MC`, adapted DHP/Dual), `ppi_meta.py` (5-fold cross-fitted `PPI++`), `vi_metrics.py` (syllable-safe accent-aware VI ROUGE) | Imported by `scripts/` |
| `scripts/e1_*.py` | Exact baseline reproduction & MOCHA collision audit (Gate G1 verified: $\|\Delta r_{\mathrm{hum}}\| \le 0.00022$, $\|\Delta r_{\mathrm{syn}}\| \le 0.00055$) | `uv run --project envs/eval-torch python -I scripts/e1_analyze.py` |
| `scripts/e2..e6_*.py` | Common clean intersection & 0–60% noise injection (`e2`), Tier 1 ablations & CUS-QA/RoSE (`e3`), MOCHA PPI++ (`e4`), SEAHORSE VI (`e5`), DHP & Dual-Perspective public audits (`e6`) | `uv run --project envs/eval-torch python -I scripts/<name>.py` |
| `scripts/recompute_unified_tables.py` | Single-source recomputation of all paper tables & cross-fitted PPI++ CSVs | `uv run --project envs/eval-torch python -I scripts/recompute_unified_tables.py` |
| `notebooks/phase2_t4_llm_judge_and_phobert.ipynb` | Colab T4 (16 GB) notebook for 4-bit LLM-as-a-Judge (`Qwen2.5-7B-Instruct`, `Llama-3.1-8B-Instruct`) + mBERT/XLM-R BERTScore | Run on Google Colab T4 (outputs saved to `MyDrive/NLP_MetaEval/phase2_colab_raw`) |
| `results/` | Script-generated CSVs & summaries (`e1/`–`e6/`, `phase2/ppi_unified_all.csv`) | Read-only source of truth for paper/slides |
| `paper/main.tex` | ACL long-paper draft (8-page main body + Limitations/Ethics/Refs/Appendices A–B); sections in `paper/sections/` | `cd paper; latexmk` → `paper/build/main.pdf` |
| `paper/custom.bib` | Verified BibTeX references (16 entries, full author lists & venues) | Used by `paper/main.tex` |
| `slides/slides.tex` | 20-slide presentation (Beamer, Metropolis, 16:9) + `slides/script.md` | `cd slides; latexmk` → `slides/build/slides.pdf` |
| `notes/` | ACL formatting guide, Triet's baseline review (`baseline-review.md`), reference papers | |

Both LaTeX builds use LuaLaTeX through each folder's `latexmkrc`, so Vietnamese text renders cleanly.
Requirements: MiKTeX or TeX Live with `latexmk` and Perl. Clean with `latexmk -C`.

## Current Verified Status (2026-12-13)

- **E1 Reproduction:** Untouched and Gate G1 verified (`results/e1/mc.csv`).
- **Tier 1 (`RW-MC`, `Stratified-RW-MC`, `Family-MC`, adapted `DHP_RW`/`Dual_RW`):** Unified on $w_i = e^{-2 n_{\mathrm{dup}}}$ with 1,000-rep paired cluster bootstrap CIs (`results/e3/unified_tier1_mocha.csv`, `results/e3/cross_dataset_tier1.csv`).
- **Tier 2 (`PPI++`):** 5-fold cross-fitted across MOCHA, SummEval (12 real EN lexical metrics), and Vietnamese SEAHORSE (`Qwen2.5-7B-Instruct`, `Llama-3.1-8B-Instruct`, `char_f1_4`) in `results/phase2/ppi_unified_all.csv` — achieves 90.2–97.0% 95% CI coverage everywhere, cuts RMSE by 8–15% (up to 14.6%) on strong continuous proxies, and prevents variance blow-up under discrete/collapsed 4-bit LLM judges.
- **Vietnamese ROUGE Patch:** Verified on $N=4{,}887$ real SEAHORSE VI summaries (`results/e5/seahorse_vi_verified_eval.csv`), eliminating `+0.197` ASCII inflation and improving $r_{\mathrm{hum}}$ on ROUGE-1 (`+0.030`) and ROUGE-L (`+0.021`).
- **Builds:** `paper/build/main.pdf` (11 pages: 8-page main body + Limitations/Ethics/References/Appendices A–B, 0 warnings/overfulls) and `slides/build/slides.pdf` (20 pages) both build cleanly.

## Conventions

- Follow [`AGENTS.md`](AGENTS.md): log all substantive research/code/decision changes in `docs/research-log.md`.
- Each paper section file names its owner on line 1. Edit only your own section, or coordinate first.
- Numbers in the paper and slides come strictly from scripts in `scripts/` or `src/`, never typed by hand from memory.
- Agents may assist with engineering, formatting, and prose polishing; human authors verify every claim and number, and AI use is disclosed.
- Commit messages carry **no** AI-tool attribution lines.
